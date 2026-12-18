#!/usr/bin/env python3
"""consolidate.py — /bx:evolve Step 3 (consolidate, hash, decision-log filter) and Step 6
(watermark advance) as code.

The lanes return findings; the orchestrator saves them to one JSON file and runs this
script. It removes sentinels, merges same-source and cross-lane duplicates, computes
`finding_id` and `source_content_hash`, matches every finding against the decision log
(exact id, then source_url, then pain id), applies the branch for the stored decision,
appends new `open` entries, advances the watermark, validates the result with
check-state.py and, with --write, replaces docs/upstream/state.json in one step.

Rules are owned by SKILL.md Step 3 / Step 6 and references/state-schema.md; this file
implements them. Keep the three in step.

Usage (from the repo root):
    python -I bx/skills/evolve/scripts/consolidate.py \
        --state docs/upstream/state.json \
        --lanes docs/upstream/.run/lanes.json \
        --inventory-file bx/skills/evolve/capabilities.json \
        [--pain-file docs/upstream/pain-points.json] \
        [--probe docs/upstream/.run/probe.json] \
        [--today YYYY-MM-DD] [--full] [--write] [--out <result.json>]

Without --write nothing on disk changes (a dry run). Prints one JSON object.
Exit 0 = done. Exit 2 = unreadable or malformed input. Exit 3 = the new state failed
validation; state.json is left exactly as it was.

Lanes file shape — one object per lane; a lane that was not dispatched is
`{"lane_status": "current"}` or `{"lane_status": "skipped"}`:
    {
      "changelog": {"lane_status": "ok", "findings": [...], "newest_version_seen": "2.1.320",
                    "gap_after": null, "gap_before": null, "gap_closed": false,
                    "allowlist_candidates": [...]},
      "docs":      {"lane_status": "ok", "findings": [...], "pages_failed": [],
                    "allowlist_candidates": [...]},
      "community": {"lane_status": "ok", "findings": [], "allowlist_candidates": [...]},
      "orchestrator": {"allowlist_candidates": [...]}        # optional
    }
"""
import argparse
import datetime
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unicodedata

SENTINEL = "0" * 40
LANES = ["changelog", "docs", "community"]
AUTHORITY = {"changelog": 3, "docs": 2, "community": 1}
SEVERITY = {"high": 3, "medium": 2, "low": 1}
CLASSES = ["breakage", "best_practice", "opportunity"]
LANE_STATUSES = {"ok", "degraded", "unavailable", "skipped", "current"}
CAPABILITY = re.compile(r"^bx:[a-z0-9-]+/[A-Za-z0-9:/_.-]+$")
SEMVER = re.compile(r"^\d+\.\d+\.\d+$")
WATERMARK_KEYS = ["last_changelog_version", "docs_checked_at", "community_checked_at",
                  "changelog_gap", "docs_pages", "inventory_hash"]
LEGACY_KEYS = ["finding_id", "decision", "date", "source_url", "affected_capability",
               "source_content_hash", "class", "title", "note"]
EDIT_KEYS = ["proposed_edit", "affected_files", "source_excerpt", "citation"]
ENTRY_KEYS = LEGACY_KEYS + EDIT_KEYS
BADGES = {
    "re_raised_applied": "[re-raised — source changed since application]",
    "re_raised_rejected": "[re-raised — source changed since rejection]",
}


class InputError(Exception):
    pass


# --- normative algorithms (state-schema.md) ---------------------------------

def canonical_url(url):
    m = re.match(r"^([a-zA-Z][a-zA-Z0-9+.-]*://)([^/?#]+)(.*)$", url)
    if not m:
        return url
    scheme, host, rest = m.group(1).lower(), m.group(2).lower(), m.group(3)
    rest = rest.split("#", 1)[0]
    path, _, query = rest.partition("?")
    if len(path) > 1 and path.endswith("/"):
        path = path[:-1]
    if query:
        query = "&".join(p for p in query.split("&") if not p.lower().startswith("utm_"))
    return scheme + host + path + ("?" + query if query else "")


def finding_id(url, capability):
    return hashlib.sha1((url + "|" + capability).encode("utf-8")).hexdigest()


def source_content_hash(text):
    if not isinstance(text, str) or not text.strip():
        return SENTINEL
    collapsed = re.sub(r"[ \t\n\r]+", " ", unicodedata.normalize("NFC", text).strip())
    return hashlib.sha1(collapsed.encode("utf-8")).hexdigest()


def one_line(text, limit=120):
    line = re.sub(r"\s+", " ", str(text or "")).strip()
    return line if len(line) <= limit else line[:limit - 1].rstrip() + "…"


def version_key(version):
    return tuple(int(p) for p in version.split("."))


# --- input ------------------------------------------------------------------

def load_json(path, what):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, json.JSONDecodeError) as exc:
        raise InputError(f"cannot read {what} {path}: {exc}")


def load_inventory(path):
    data = load_json(path, "inventory")
    items = data.get("capabilities", data.get("capability_inventory")) if isinstance(data, dict) else data
    if not isinstance(items, list):
        raise InputError(f"{path} has no `capabilities` list")
    return set(items)


def load_pain_ids(path):
    """Active registry ids. A missing registry means no pain point is known."""
    if not path or not os.path.exists(path):
        return set()
    data = load_json(path, "pain registry")
    return {p["id"] for p in data.get("pain_points", []) if p.get("status") == "active"}


def candidate_url(item):
    if isinstance(item, dict):
        return str(item.get("url", "")), str(item.get("reason", ""))
    text = str(item)
    for sep in (" — ", " - "):
        if sep in text:
            url, reason = text.split(sep, 1)
            return url.strip(), reason.strip()
    return text.strip(), ""


def check_finding(f):
    """Reason a lane finding cannot be processed, or None."""
    if f.get("class") not in CLASSES:
        return f"class {f.get('class')!r} is not one of {CLASSES}"
    if not isinstance(f.get("source_url"), str) or not f["source_url"].startswith("http"):
        return "source_url missing"
    cap = f.get("affected_capability")
    if not isinstance(cap, str) or not CAPABILITY.match(cap.strip()):
        return f"affected_capability {cap!r} is not a bx capability string"
    files = f.get("affected_files")
    if not isinstance(files, list) or not files or not all(isinstance(p, str) for p in files):
        return "affected_files is empty (lane-contract §3 forbids it)"
    if f.get("severity") not in SEVERITY:
        return f"severity {f.get('severity')!r} is not low/medium/high"
    if not isinstance(f.get("certainty"), (int, float)):
        return "certainty is not a number"
    return None


def collect(lanes_doc):
    """Step 3.1 — statuses, sentinels out, findings tagged with their lane, candidates."""
    statuses, unavailable, findings, malformed, candidates = {}, {}, [], [], {}
    for lane in LANES:
        block = lanes_doc.get(lane) or {"lane_status": "skipped"}
        status = block.get("lane_status")
        if status not in LANE_STATUSES:
            raise InputError(f"lane {lane}: lane_status {status!r} is not one of {sorted(LANE_STATUSES)}")
        for f in block.get("findings") or []:
            if str(f.get("finding_id") or "").startswith("lane-unavailable-"):
                status = "unavailable"
                unavailable[lane] = f.get("upstream_delta")
                continue
            reason = check_finding(f)
            if reason:
                malformed.append({"lane": lane, "reason": reason,
                                  "upstream_delta": one_line(f.get("upstream_delta"))})
                continue
            f = dict(f)
            f["lane"] = lane
            f["source_url"] = canonical_url(f["source_url"])
            f["affected_capability"] = f["affected_capability"].strip()
            f["absorbed"] = []
            findings.append(f)
        statuses[lane] = status
    if any(s == "unavailable" for s in statuses.values()):
        findings = [f for f in findings if statuses[f["lane"]] != "unavailable"]
    for source in LANES + ["orchestrator"]:
        for item in (lanes_doc.get(source) or {}).get("allowlist_candidates") or []:
            url, reason = candidate_url(item)
            if url:
                candidates.setdefault(canonical_url(url), {"url": canonical_url(url), "reason": reason,
                                                           "found_by": source})
    return statuses, unavailable, findings, malformed, list(candidates.values())


# --- Step 3.2 / 3.5 — merge before hashing ----------------------------------

def strength(f):
    return (AUTHORITY[f["lane"]], SEVERITY[f["severity"]] * float(f["certainty"]))


def absorb(kept, other, union_files):
    if union_files:
        for path in other["affected_files"]:
            if path not in kept["affected_files"]:
                kept["affected_files"].append(path)
        cites = [c.strip() for c in str(kept.get("citation") or "").split(" · ") if c.strip()]
        for cite in str(other.get("citation") or "").split(" · "):
            if cite.strip() and cite.strip() not in cites:
                cites.append(cite.strip())
        kept["citation"] = " · ".join(cites) or None
    cap = other["affected_capability"]
    if cap.startswith("bx:pain/") and cap != kept["affected_capability"]:
        note = f"(also addresses {cap})"
        if note not in str(kept.get("upstream_delta") or ""):
            kept["upstream_delta"] = f"{kept.get('upstream_delta') or ''} {note}".strip()
    kept["absorbed"].append({k: other.get(k) for k in
                             ("lane", "affected_capability", "upstream_delta", "proposed_edit",
                              "citation", "affected_files")})
    kept["absorbed"].extend(other["absorbed"])


def same_source_dedup(findings):
    """Same class, same canonical source_url, intersecting affected_files -> one finding."""
    groups, collapses = {}, 0
    for f in findings:
        groups.setdefault((f["class"], f["source_url"], f.get("tier") == "community"), []).append(f)
    out = []
    for members in groups.values():
        clusters = []
        for f in members:
            hit = [c for c in clusters if any(set(f["affected_files"]) & set(m["affected_files"]) for m in c)]
            merged = [f]
            for c in hit:
                merged.extend(c)
                clusters.remove(c)
            clusters.append(merged)
        for cluster in clusters:
            cluster.sort(key=lambda f: findings.index(f))
            kept = max(cluster, key=strength)
            for other in cluster:
                if other is not kept:
                    absorb(kept, other, union_files=True)
                    collapses += 1
            out.append(kept)
    out.sort(key=lambda f: findings.index(f))
    return out, collapses


def cross_lane_dedup(findings):
    """A changelog and a docs finding for the same capability and class are one upstream
    change: keep the changelog finding, carry the docs citation into the detail block."""
    merges, out = 0, []
    by_key = {}
    for f in findings:
        if f["lane"] == "changelog" and f.get("tier") != "community":
            by_key.setdefault((f["affected_capability"], f["class"]), f)
    for f in findings:
        kept = by_key.get((f["affected_capability"], f["class"]))
        if f["lane"] == "docs" and f.get("tier") != "community" and kept is not None:
            absorb(kept, f, union_files=False)
            merges += 1
        else:
            out.append(f)
    return out, merges


# --- Step 3.4 — decision log ------------------------------------------------

def ordered(entry):
    return {k: entry[k] for k in ENTRY_KEYS}


def fill_missing_edit(entry, live):
    """A legacy 9-key entry gains the four edit fields; a null one is filled. Never overwrites."""
    for key in EDIT_KEYS:
        if key not in entry or entry[key] is None or (key == "affected_files" and not entry[key]):
            entry[key] = live[key]


def refresh_edit(entry, live):
    for key in EDIT_KEYS:
        entry[key] = live[key]


def lookup(live, decisions, warnings):
    """Returns (index, how) with how in exact | source_url | pain_id, or (None, None).

    `decisions` is the log as it stood before this run. An entry appended this run is
    never a source_url or pain-id target: two new findings from one release are two
    findings, not one finding under two names."""
    for i, e in enumerate(decisions):
        if e["finding_id"] == live["finding_id"]:
            return i, "exact"
    files = set(live["affected_files"])
    hits = []
    for i, e in enumerate(decisions):
        if e["source_url"] != live["source_url"]:
            continue
        overlap = len(files & set(e.get("affected_files") or []))
        if overlap or (not e.get("affected_files") and e["class"] == live["class"]):
            hits.append((-overlap, e["class"] != live["class"], i))
    if hits:
        hits.sort()
        if len(hits) > 1:
            warnings.append(f"{live['finding_id'][:8]}: {len(hits)} stored entries share {live['source_url']}; "
                            f"took {decisions[hits[0][2]]['finding_id'][:8]} (most shared files, then same class, "
                            "then log order)")
        return hits[0][2], "source_url"
    cap = live["affected_capability"]
    if cap.startswith("bx:pain/"):
        hits = [(e["decision"] not in ("open", "deferred"), tuple(-int(p) for p in e["date"].split("-")), i)
                for i, e in enumerate(decisions) if e["affected_capability"] == cap]
        if hits:
            hits.sort()
            return hits[0][2], "pain_id"
    return None, None


def consolidate(state, lanes_doc, inventory, pain_ids, today):
    statuses, unavailable, findings, malformed, candidates = collect(lanes_doc)
    findings, collapses = same_source_dedup(findings)
    findings, cross_merges = cross_lane_dedup(findings)

    for f in findings:
        f["finding_id"] = finding_id(f["source_url"], f["affected_capability"])
        f["source_content_hash"] = source_content_hash(f.get("source_excerpt"))
        for key in ("proposed_edit", "citation", "source_excerpt"):
            f[key] = f.get(key) if isinstance(f.get(key), str) else None

    decisions = [dict(e) for e in state.get("decisions", [])]
    stored_count = len(decisions)
    counts = {k: 0 for k in ("rejected_suppressed", "rejected_reraised", "applied_suppressed",
                             "applied_sentinel_refreshed", "applied_reraised", "matched_by_source_url",
                             "matched_by_pain_id", "same_source_collapses", "cross_lane_merges",
                             "relevance_dropped", "same_entry_repeats")}
    counts["same_source_collapses"] = collapses
    counts["cross_lane_merges"] = cross_merges
    warnings, surfaced, dropped, touched, opened = [], [], [], set(), 0

    for live in findings:
        idx, how = lookup(live, decisions[:stored_count], warnings)
        if idx is None:
            idx = next((i for i, e in enumerate(decisions) if e["finding_id"] == live["finding_id"]), None)
            how = "exact" if idx is not None else None
        cap = live["affected_capability"]
        if idx is None:
            relevant = cap in inventory or (cap.startswith("bx:pain/") and cap[len("bx:pain/"):] in pain_ids)
            if not relevant:
                counts["relevance_dropped"] += 1
                dropped.append({"lane": live["lane"], "affected_capability": cap,
                                "upstream_delta": one_line(live.get("upstream_delta"))})
                continue
            entry = {"finding_id": live["finding_id"], "decision": "open", "date": today,
                     "source_url": live["source_url"], "affected_capability": cap,
                     "source_content_hash": live["source_content_hash"], "class": live["class"],
                     "title": one_line(live.get("upstream_delta")), "note": None}
            refresh_edit(entry, live)
            decisions.append(ordered(entry))
            touched.add(live["finding_id"])
            opened += 1
            surfaced.append(surface(live, entry, "new", None, False))
            continue

        entry = decisions[idx]
        if how == "source_url":
            counts["matched_by_source_url"] += 1
        elif how == "pain_id":
            counts["matched_by_pain_id"] += 1
            cites = [c.strip() for c in str(entry.get("citation") or "").split(" · ") if c.strip()]
            if live["source_url"] not in cites:
                entry["citation"] = " · ".join(cites + [live["source_url"]])
        if entry["finding_id"] in touched:
            counts["same_entry_repeats"] += 1
            for row in surfaced:
                if row["finding_id"] == entry["finding_id"]:
                    row["also_emitted"].append(one_line(live.get("upstream_delta")))
            continue
        touched.add(entry["finding_id"])

        stored_hash, live_hash = entry["source_content_hash"], live["source_content_hash"]
        comparable = how != "pain_id" and SENTINEL not in (stored_hash, live_hash)
        changed = comparable and stored_hash != live_hash
        if how != "pain_id" and stored_hash == SENTINEL and live_hash != SENTINEL:
            entry["source_content_hash"] = live_hash
            if entry["decision"] == "applied":
                counts["applied_sentinel_refreshed"] += 1
        decision = entry["decision"]

        if decision in ("applied", "rejected") and not changed:
            counts[decision + "_suppressed"] += 1
            fill_missing_edit(entry, live)
        elif decision == "applied":
            counts["applied_reraised"] += 1
            opened += 1
            entry.update(decision="open", source_content_hash=live_hash, date=today,
                         note="was applied: " + str(entry.get("note") or ""),
                         title=one_line(live.get("upstream_delta")))
            refresh_edit(entry, live)
            surfaced.append(surface(live, entry, "re_raised_applied", how, True))
        elif decision == "rejected":
            counts["rejected_reraised"] += 1
            opened += 1
            entry.update(decision="open", source_content_hash=live_hash, date=today)
            fill_missing_edit(entry, live)
            surfaced.append(surface(live, entry, "re_raised_rejected", how, True))
        else:  # open or deferred, re-emitted this run
            if decision == "deferred" and changed:
                entry["source_content_hash"] = live_hash
            fill_missing_edit(entry, live)
            surfaced.append(surface(live, entry, decision, how, changed))
        decisions[idx] = ordered(entry)

    rank(surfaced)
    carried = [{"finding_id": e["finding_id"], "date": e["date"], "class": e["class"], "title": e["title"],
                "decision": e["decision"],
                "edit": "stored" if e.get("proposed_edit") and e.get("affected_files") else "legacy"}
               for e in decisions if e["decision"] in ("open", "deferred") and e["finding_id"] not in touched]
    open_entries = [e for e in decisions if e["decision"] == "open"]
    eligible = [e for e in open_entries if e.get("proposed_edit") and e.get("affected_files")]
    return {
        "decisions": decisions,
        "lanes": statuses,
        "unavailable_detail": unavailable,
        "surfaced": surfaced,
        "headline": {c: sum(1 for s in surfaced if s["class"] == c) for c in CLASSES},
        "carried_forward": carried,
        "filters": counts,
        "relevance_dropped": dropped,
        "malformed_findings": malformed,
        "allowlist_candidates": candidates,
        "open_entries_written": opened,
        "fix_counts": {"eligible": len(eligible), "open": len(open_entries),
                       "legacy": len(open_entries) - len(eligible),
                       "deferred": sum(1 for e in decisions if e["decision"] == "deferred")},
        "warnings": warnings,
    }


def surface(live, entry, outcome, how, source_changed):
    badge = BADGES.get(outcome)
    if outcome == "deferred":
        badge = f"[deferred {entry['date']}]"
    return {
        "finding_id": entry["finding_id"], "class": entry["class"], "lane": live["lane"],
        "severity": live["severity"], "certainty": float(live["certainty"]),
        "title": entry["title"], "outcome": outcome, "badge": badge, "matched_by": how,
        "source_changed": bool(source_changed), "affected_capability": entry["affected_capability"],
        "affected_files": entry.get("affected_files") or live["affected_files"],
        "upstream_delta": live.get("upstream_delta"), "proposed_edit": entry.get("proposed_edit"),
        "live_proposed_edit": live.get("proposed_edit"), "citation": entry.get("citation"),
        "absorbed": live["absorbed"], "also_emitted": [], "rank": None,
    }


def rank(surfaced):
    surfaced.sort(key=lambda s: (CLASSES.index(s["class"]), -SEVERITY[s["severity"]], -s["certainty"]))
    position = {}
    for row in surfaced:
        position[row["class"]] = position.get(row["class"], 0) + 1
        row["rank"] = position[row["class"]]


# --- Step 6 — watermark -----------------------------------------------------

def advance_watermark(state, lanes_doc, statuses, probe, today, full, warnings):
    old = state.get("watermark", {})
    wm = {k: old.get(k) for k in WATERMARK_KEYS}
    wm["docs_pages"] = dict(old.get("docs_pages") or {})

    ran = lambda lane: statuses.get(lane) in ("ok", "degraded")
    changelog = lanes_doc.get("changelog") or {}
    if ran("changelog"):
        newest = changelog.get("newest_version_seen")
        if isinstance(newest, str) and SEMVER.match(newest.lstrip("v")):
            newest = newest.lstrip("v")
            stored = wm["last_changelog_version"]
            if stored and SEMVER.match(stored) and version_key(newest) < version_key(stored) and not full:
                warnings.append(f"changelog lane reported {newest}, older than the watermark {stored}; kept {stored}")
            else:
                wm["last_changelog_version"] = newest
        elif newest is not None:
            warnings.append(f"newest_version_seen {newest!r} is not a version; changelog watermark kept")
        if changelog.get("gap_after"):
            recorded = (old.get("changelog_gap") or {}).get("recorded") or today
            wm["changelog_gap"] = {"after": str(changelog["gap_after"]).lstrip("v"),
                                   "before": str(changelog.get("gap_before") or "").lstrip("v"),
                                   "recorded": recorded}
        elif changelog.get("gap_closed") or full:
            wm["changelog_gap"] = None
    if ran("docs"):
        wm["docs_checked_at"] = today
    if ran("community"):
        wm["community_checked_at"] = today

    if probe:
        docs = lanes_doc.get("docs") or {}
        failed = {canonical_url(u) for u in docs.get("pages_failed") or []}
        to_scan = set(probe.get("pages_to_scan") or [])
        if ran("docs"):
            for page in probe.get("pages") or []:
                url = page.get("url")
                if url in to_scan and url not in failed and page.get("hash"):
                    wm["docs_pages"][url] = {"hash": page["hash"], "scanned": today}
        if statuses.get("docs") in ("ok", "current") and probe.get("inventory_hash"):
            wm["inventory_hash"] = probe["inventory_hash"]
    elif ran("docs"):
        warnings.append("no probe file given: docs_pages and inventory_hash kept, so the next run reads every page")
    return wm


# --- validate and write -----------------------------------------------------

def validate(new_state, pain_file):
    """Run check-state.py on the candidate state in a throwaway root. Returns (ok, output)."""
    checker = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tests", "check-state.py")
    root = tempfile.mkdtemp(prefix="bx-evolve-")
    try:
        target = os.path.join(root, "docs", "upstream")
        os.makedirs(target)
        with open(os.path.join(target, "state.json"), "w", encoding="utf-8", newline="") as fh:
            fh.write(serialize(new_state))
        if pain_file and os.path.exists(pain_file):
            shutil.copy(pain_file, os.path.join(target, "pain-points.json"))
        env = dict(os.environ, PYTHONUTF8="1")
        proc = subprocess.run([sys.executable, "-I", checker, root], capture_output=True, text=True,
                              encoding="utf-8", env=env)
        return proc.returncode == 0, (proc.stdout + proc.stderr).strip()
    finally:
        shutil.rmtree(root, ignore_errors=True)


def serialize(state):
    return json.dumps(state, indent=2, ensure_ascii=False) + "\n"


def write_atomic(path, text):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="") as fh:
        fh.write(text)
    os.replace(tmp, path)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--state", required=True)
    ap.add_argument("--lanes", required=True)
    ap.add_argument("--inventory-file", required=True)
    ap.add_argument("--pain-file")
    ap.add_argument("--probe")
    ap.add_argument("--today")
    ap.add_argument("--full", action="store_true")
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--out")
    args = ap.parse_args(argv)

    today = args.today or datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d")
    try:
        if not re.match(r"^\d{4}-\d{2}-\d{2}$", today):
            raise InputError(f"--today {today!r} is not YYYY-MM-DD")
        state = load_json(args.state, "state")
        lanes_doc = load_json(args.lanes, "lanes file")
        if not isinstance(lanes_doc, dict):
            raise InputError("lanes file must be an object keyed by lane")
        inventory = load_inventory(args.inventory_file)
        pain_ids = load_pain_ids(args.pain_file)
        probe = load_json(args.probe, "probe output") if args.probe else None
        result = consolidate(state, lanes_doc, inventory, pain_ids, today)
    except InputError as exc:
        print(json.dumps({"error": str(exc)}, ensure_ascii=False))
        return 2

    old_wm = state.get("watermark", {})
    new_wm = advance_watermark(state, lanes_doc, result["lanes"], probe, today, args.full, result["warnings"])
    new_state = {"watermark": new_wm, "decisions": result.pop("decisions")}
    ok, report = validate(new_state, args.pain_file)

    result["today"] = today
    result["watermark"] = {"before": {k: old_wm.get(k) for k in WATERMARK_KEYS if k != "docs_pages"},
                           "after": {k: v for k, v in new_wm.items() if k != "docs_pages"},
                           "docs_pages_stored": sum(1 for u, e in new_wm["docs_pages"].items()
                                                    if (old_wm.get("docs_pages") or {}).get(u) != e)}
    result["decisions_total"] = len(new_state["decisions"])
    result["validation"] = {"ok": ok, "output": report}
    result["written"] = False
    if ok and args.write:
        write_atomic(args.state, serialize(new_state))
        result["written"] = True

    text = json.dumps(result, indent=2, ensure_ascii=False)
    if args.out:
        with open(args.out, "w", encoding="utf-8", newline="") as fh:
            fh.write(text + "\n")
    sys.stdout.reconfigure(encoding="utf-8")
    print(text)
    return 0 if ok else 3


if __name__ == "__main__":
    sys.exit(main())
