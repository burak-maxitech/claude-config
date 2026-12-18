#!/usr/bin/env python3
"""Tests for consolidate.py (/bx:evolve Step 3 and Step 6 as code).

Run from the repo root:
    python -I -m unittest discover -s bx/skills/evolve/tests -p "test_*.py"

The phase-2 fixture beside this file is the Step 3 rehearsal written for bx 2.11.0; its
expected.md is the outcome a careful reader of SKILL.md reaches by hand. The first test
class holds the script to that outcome.
"""
import contextlib
import copy
import importlib.util
import io
import json
import os
import shutil
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SPEC = importlib.util.spec_from_file_location(
    "consolidate", os.path.join(HERE, "..", "scripts", "consolidate.py"))
con = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(con)

PHASE2 = os.path.join(HERE, "fixtures", "phase2")
TODAY = "2026-10-20"
REL = "https://github.com/anthropics/claude-code/releases/tag/v{}".format
DOC = "https://code.claude.com/docs/en/{}".format


def load(name):
    with open(os.path.join(PHASE2, name), encoding="utf-8") as fh:
        return json.load(fh)


def finding(url, cap, cls="best_practice", sev="medium", cert=0.8, files=("bx/skills/save/SKILL.md",),
            delta="something changed", edit="old -> new", excerpt="### Heading\nBody."):
    return {"finding_id": None, "class": cls, "tier": "official", "severity": sev, "certainty": cert,
            "affected_files": list(files), "upstream_delta": delta, "proposed_edit": edit,
            "citation": url, "source_url": url, "affected_capability": cap, "source_excerpt": excerpt}


def entry(decision, url, cap, excerpt="### Heading\nBody.", cls="best_practice", date="2026-10-01",
          files=("bx/skills/save/SKILL.md",), note="a note", edit="old -> new"):
    return {"finding_id": con.finding_id(url, cap), "decision": decision, "date": date, "source_url": url,
            "affected_capability": cap,
            "source_content_hash": con.source_content_hash(excerpt) if excerpt else con.SENTINEL,
            "class": cls, "title": "stored title", "note": note, "proposed_edit": edit,
            "affected_files": list(files), "source_excerpt": excerpt, "citation": url}


def state_of(*entries, **watermark):
    wm = {"last_changelog_version": "2.1.299", "docs_checked_at": "2026-10-01",
          "community_checked_at": "2026-10-01", "changelog_gap": None, "docs_pages": {},
          "inventory_hash": None}
    wm.update(watermark)
    return {"watermark": wm, "decisions": list(entries)}


def lanes_of(changelog_findings=(), docs_findings=(), **extra):
    doc = {"changelog": {"lane_status": "ok", "findings": list(changelog_findings), "newest_version_seen": "2.1.305"},
           "docs": {"lane_status": "ok", "findings": list(docs_findings)},
           "community": {"lane_status": "skipped", "findings": []}}
    for lane, fields in extra.items():
        doc.setdefault(lane, {}).update(fields)
    return doc


def run(state, lanes, inventory=(), pain=()):
    return con.consolidate(copy.deepcopy(state), lanes, set(inventory), set(pain), TODAY)


def by_cap(result, cap):
    return next(e for e in result["decisions"] if e["affected_capability"] == cap)


class Phase2Fixture(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.state = load("state.json")
        cls.result = con.consolidate(copy.deepcopy(cls.state), load("lane-output.json"),
                                     set(load("inputs.json")["capability_inventory"]), set(), TODAY)

    def test_footer_counts(self):
        f = self.result["filters"]
        self.assertEqual((f["rejected_suppressed"], f["rejected_reraised"]), (1, 0))
        self.assertEqual((f["applied_suppressed"], f["applied_sentinel_refreshed"], f["applied_reraised"]), (3, 1, 1))
        self.assertEqual((f["matched_by_source_url"], f["same_source_collapses"]), (1, 1))
        self.assertEqual(f["relevance_dropped"], 0)

    def test_headline_and_open_entries(self):
        self.assertEqual(self.result["headline"], {"breakage": 1, "best_practice": 1, "opportunity": 2})
        self.assertEqual(self.result["open_entries_written"], 4)
        self.assertEqual(len(self.result["decisions"]), 8)
        ids = [e["finding_id"] for e in self.result["decisions"]]
        self.assertEqual(len(ids), len(set(ids)))

    def test_same_source_collapse_keeps_the_stronger_finding(self):
        merged = by_cap(self.result, "bx:evolve/changelog-window")
        self.assertEqual(merged["affected_files"],
                         ["bx/skills/evolve/references/scan-changelog.md", "bx/skills/evolve/SKILL.md"])
        self.assertEqual(merged["citation"], REL("2.1.304"))
        self.assertTrue(merged["title"].endswith("(also addresses bx:pain/changelog-window-gap)"))
        self.assertFalse(any(e["affected_capability"].startswith("bx:pain/") for e in self.result["decisions"]))

    def test_applied_entry_whose_source_changed_is_reopened(self):
        e = by_cap(self.result, "bx:save/session-start-hook")
        self.assertEqual((e["decision"], e["date"], e["class"]), ("open", TODAY, "best_practice"))
        self.assertEqual(e["note"], "was applied: hooks.json already lists startup|resume|clear")
        self.assertEqual(e["title"], "SessionStart gained a compact matcher")
        self.assertEqual(e["proposed_edit"], "matcher: startup|resume|clear|compact")
        row = next(s for s in self.result["surfaced"] if s["finding_id"] == e["finding_id"])
        self.assertEqual(row["badge"], "[re-raised — source changed since application]")

    def test_sentinel_hash_is_replaced_without_reopening(self):
        e = by_cap(self.result, "bx:plan/task-tools")
        self.assertEqual(e["decision"], "applied")
        self.assertNotEqual(e["source_content_hash"], con.SENTINEL)
        self.assertTrue(e["source_excerpt"].startswith("### 2.1.302"))

    def test_legacy_entry_is_matched_by_source_url_and_upgraded(self):
        e = by_cap(self.result, "bx:skills/task-tracker-tools")
        self.assertEqual(list(e.keys()), con.ENTRY_KEYS)
        self.assertEqual((e["decision"], e["date"], e["note"]), ("applied", "2026-08-24", "task-tools.md created S58"))
        self.assertFalse(any(d["affected_capability"] == "bx:skills/task-tracker-tools-v2"
                             for d in self.result["decisions"]))

    def test_the_written_state_validates(self):
        wm = con.advance_watermark(self.state, load("lane-output.json"), self.result["lanes"], None, TODAY,
                                   False, [])
        ok, output = con.validate({"watermark": wm, "decisions": self.result["decisions"]}, None)
        self.assertTrue(ok, output)
        self.assertNotIn("legacy 9-key", output)


class DecisionBranches(unittest.TestCase):
    CAP = "bx:save/allowed-tools"

    def test_rejected_unchanged_is_suppressed(self):
        r = run(state_of(entry("rejected", REL("2.1.300"), self.CAP)),
                lanes_of([finding(REL("2.1.300"), self.CAP)]), [self.CAP])
        self.assertEqual((r["surfaced"], r["filters"]["rejected_suppressed"]), ([], 1))
        self.assertEqual(r["decisions"][0]["decision"], "rejected")

    def test_rejected_changed_is_reopened(self):
        r = run(state_of(entry("rejected", REL("2.1.300"), self.CAP)),
                lanes_of([finding(REL("2.1.300"), self.CAP, excerpt="### Heading\nRewritten.")]), [self.CAP])
        e = r["decisions"][0]
        self.assertEqual((e["decision"], e["date"], e["note"]), ("open", TODAY, "a note"))
        self.assertEqual(e["source_content_hash"], con.source_content_hash("### Heading\nRewritten."))
        self.assertEqual(r["surfaced"][0]["badge"], "[re-raised — source changed since rejection]")
        self.assertEqual(r["open_entries_written"], 1)

    def test_a_finding_without_an_excerpt_never_reopens_anything(self):
        r = run(state_of(entry("rejected", REL("2.1.300"), self.CAP)),
                lanes_of([finding(REL("2.1.300"), self.CAP, excerpt=None)]), [self.CAP])
        self.assertEqual(r["decisions"][0]["decision"], "rejected")
        self.assertNotEqual(r["decisions"][0]["source_content_hash"], con.SENTINEL)

    def test_deferred_keeps_its_date_and_reports_a_changed_source(self):
        r = run(state_of(entry("deferred", DOC("hooks"), self.CAP, date="2026-09-01")),
                lanes_of(docs_findings=[finding(DOC("hooks"), self.CAP, excerpt="### Heading\nRewritten.")]), [self.CAP])
        e, row = r["decisions"][0], r["surfaced"][0]
        self.assertEqual((e["decision"], e["date"]), ("deferred", "2026-09-01"))
        self.assertEqual(e["source_content_hash"], con.source_content_hash("### Heading\nRewritten."))
        self.assertEqual((row["badge"], row["source_changed"]), ("[deferred 2026-09-01]", True))
        self.assertEqual(r["open_entries_written"], 0)

    def test_open_entry_re_emitted_is_surfaced_not_duplicated(self):
        r = run(state_of(entry("open", DOC("hooks"), self.CAP)),
                lanes_of(docs_findings=[finding(DOC("hooks"), self.CAP)]), [self.CAP])
        self.assertEqual((len(r["decisions"]), len(r["surfaced"]), r["carried_forward"]), (1, 1, []))
        self.assertEqual(r["surfaced"][0]["outcome"], "open")

    def test_open_and_deferred_entries_no_lane_re_emitted_are_carried_forward(self):
        legacy = entry("open", REL("2.1.250"), "bx:arch/model", edit=None, files=())
        r = run(state_of(entry("open", DOC("hooks"), self.CAP), legacy,
                         entry("deferred", DOC("skills"), "bx:plan/effort"),
                         entry("applied", DOC("memory"), "bx:save/model")), lanes_of(), [self.CAP])
        self.assertEqual([c["edit"] for c in r["carried_forward"]], ["stored", "legacy", "stored"])
        self.assertEqual(r["fix_counts"], {"eligible": 1, "open": 2, "legacy": 1, "deferred": 1})

    def test_unknown_capability_is_dropped_unless_it_matches_a_stored_entry(self):
        r = run(state_of(), lanes_of([finding(REL("2.1.300"), "bx:made/up")]), [self.CAP])
        self.assertEqual((r["decisions"], r["filters"]["relevance_dropped"]), ([], 1))

    def test_pain_finding_needs_an_active_registry_id(self):
        live = finding(REL("2.1.300"), "bx:pain/plugin-cache", cls="opportunity")
        self.assertEqual(run(state_of(), lanes_of([live]))["filters"]["relevance_dropped"], 1)
        self.assertEqual(len(run(state_of(), lanes_of([live]), pain=["plugin-cache"])["decisions"]), 1)


class Lookups(unittest.TestCase):
    def test_pain_id_match_joins_a_later_release_to_the_stored_entry(self):
        stored = entry("open", REL("2.1.183"), "bx:pain/rollback-confirm", cls="opportunity", edit=None)
        live = finding(REL("2.1.304"), "bx:pain/rollback-confirm", cls="opportunity", edit="ask first",
                       excerpt="### 2.1.304\nDifferent text.")
        r = run(state_of(stored), lanes_of([live]), pain=["rollback-confirm"])
        e = r["decisions"][0]
        self.assertEqual(len(r["decisions"]), 1)
        self.assertEqual((e["finding_id"], e["source_url"], e["source_content_hash"]),
                         (stored["finding_id"], stored["source_url"], stored["source_content_hash"]))
        self.assertEqual(e["citation"], REL("2.1.183") + " · " + REL("2.1.304"))
        self.assertEqual(e["proposed_edit"], "ask first")
        self.assertEqual(r["filters"]["matched_by_pain_id"], 1)

    def test_pain_id_match_on_an_applied_entry_is_suppressed(self):
        stored = entry("applied", REL("2.1.183"), "bx:pain/rollback-confirm", cls="opportunity")
        live = finding(REL("2.1.304"), "bx:pain/rollback-confirm", cls="opportunity", excerpt="### other")
        r = run(state_of(stored), lanes_of([live]), pain=["rollback-confirm"])
        self.assertEqual((r["surfaced"], r["decisions"][0]["decision"]), ([], "applied"))

    def test_source_url_tie_goes_to_the_entry_sharing_most_files(self):
        url = REL("2.1.300")
        one = entry("rejected", url, "bx:save/first", files=("bx/a.md",))
        two = entry("applied", url, "bx:save/second", files=("bx/a.md", "bx/b.md"))
        live = finding(url, "bx:save/reworded", files=("bx/a.md", "bx/b.md"))
        r = run(state_of(one, two), lanes_of([live]), ["bx:save/reworded"])
        self.assertEqual(r["filters"]["applied_suppressed"], 1)
        self.assertEqual(r["filters"]["rejected_suppressed"], 0)
        self.assertEqual(len(r["warnings"]), 1)

    def test_source_url_match_needs_shared_files_when_the_stored_entry_has_files(self):
        stored = entry("applied", REL("2.1.300"), "bx:save/first", files=("bx/a.md",))
        live = finding(REL("2.1.300"), "bx:save/other", files=("bx/z.md",))
        r = run(state_of(stored), lanes_of([live]), ["bx:save/other"])
        self.assertEqual((len(r["decisions"]), r["filters"]["matched_by_source_url"]), (2, 0))

    def test_two_live_findings_reaching_one_stored_entry_surface_once(self):
        stored = entry("open", REL("2.1.300"), "bx:save/first", files=("bx/a.md",))
        lives = [finding(REL("2.1.300"), "bx:save/first", files=("bx/a.md",)),
                 finding(REL("2.1.300"), "bx:save/reworded", cls="breakage", files=("bx/a.md",))]
        r = run(state_of(stored), lanes_of(lives), ["bx:save/first"])
        self.assertEqual((len(r["decisions"]), len(r["surfaced"]), r["filters"]["same_entry_repeats"]), (1, 1, 1))


class Merging(unittest.TestCase):
    def test_same_url_different_class_stays_separate(self):
        url = REL("2.1.300")
        r = run(state_of(), lanes_of([finding(url, "bx:save/a", cls="breakage"),
                                      finding(url, "bx:save/b", cls="opportunity")]), ["bx:save/a", "bx:save/b"])
        self.assertEqual((len(r["decisions"]), r["filters"]["same_source_collapses"]), (2, 0))

    def test_same_url_disjoint_files_stays_separate(self):
        url = REL("2.1.300")
        r = run(state_of(), lanes_of([finding(url, "bx:save/a", files=("bx/a.md",)),
                                      finding(url, "bx:save/b", files=("bx/b.md",))]), ["bx:save/a", "bx:save/b"])
        self.assertEqual(len(r["decisions"]), 2)

    def test_changelog_and_docs_on_one_capability_keep_the_changelog_finding(self):
        cap = "bx:save/allowed-tools"
        r = run(state_of(), lanes_of([finding(REL("2.1.300"), cap)],
                                     [finding(DOC("skills"), cap, delta="docs say the same")]), [cap])
        self.assertEqual((len(r["decisions"]), r["filters"]["cross_lane_merges"]), (1, 1))
        self.assertEqual(r["decisions"][0]["source_url"], REL("2.1.300"))
        self.assertEqual(r["surfaced"][0]["absorbed"][0]["citation"], DOC("skills"))

    def test_sentinel_marks_the_lane_unavailable_and_is_never_stored(self):
        sentinel = {"finding_id": "lane-unavailable-docs", "class": None, "upstream_delta": "HTTP 503 | timeout"}
        r = run(state_of(), lanes_of(docs_findings=[sentinel]))
        self.assertEqual((r["lanes"]["docs"], r["decisions"]), ("unavailable", []))
        self.assertEqual(r["unavailable_detail"]["docs"], "HTTP 503 | timeout")

    def test_malformed_finding_is_reported_and_not_stored(self):
        bad = finding(REL("2.1.300"), "bx:save/a", files=())
        r = run(state_of(), lanes_of([bad]), ["bx:save/a"])
        self.assertEqual((r["decisions"], len(r["malformed_findings"])), ([], 1))

    def test_candidates_are_merged_by_canonical_url(self):
        lanes = lanes_of()
        lanes["changelog"]["allowlist_candidates"] = [DOC("statusline") + "/ — owns the statusLine contract"]
        lanes["community"]["allowlist_candidates"] = [{"url": DOC("statusline") + "#top", "reason": "again"}]
        r = run(state_of(), lanes)
        self.assertEqual([(c["url"], c["found_by"]) for c in r["allowlist_candidates"]],
                         [(DOC("statusline"), "changelog")])


class Watermark(unittest.TestCase):
    PROBE = {"inventory_hash": "a" * 40, "pages_to_scan": [DOC("hooks"), DOC("skills")],
             "pages": [{"url": DOC("hooks"), "status": "changed", "hash": "b" * 40},
                       {"url": DOC("skills"), "status": "new", "hash": "c" * 40},
                       {"url": DOC("memory"), "status": "unchanged", "hash": "d" * 40}]}
    STORED = {DOC("hooks"): {"hash": "0" * 39 + "1", "scanned": "2026-10-01"},
              DOC("memory"): {"hash": "d" * 40, "scanned": "2026-10-01"}}

    def advance(self, lanes, statuses, probe=None, full=False, **watermark):
        return con.advance_watermark(state_of(**watermark), lanes, statuses, probe, TODAY, full, [])

    def test_only_lanes_that_ran_advance(self):
        wm = self.advance(lanes_of(), {"changelog": "ok", "docs": "unavailable", "community": "skipped"})
        self.assertEqual((wm["last_changelog_version"], wm["docs_checked_at"], wm["community_checked_at"]),
                         ("2.1.305", "2026-10-01", "2026-10-01"))

    def test_current_lanes_keep_their_values_but_take_the_inventory_hash(self):
        wm = self.advance(lanes_of(), {"changelog": "current", "docs": "current", "community": "current"},
                          probe=self.PROBE, docs_pages=self.STORED)
        self.assertEqual((wm["last_changelog_version"], wm["docs_checked_at"]), ("2.1.299", "2026-10-01"))
        self.assertEqual((wm["docs_pages"], wm["inventory_hash"]), (self.STORED, "a" * 40))

    def test_scanned_pages_store_the_probe_hash_and_failed_pages_do_not(self):
        lanes = lanes_of(docs={"lane_status": "degraded", "findings": [], "pages_failed": [DOC("skills")]})
        wm = self.advance(lanes, {"changelog": "ok", "docs": "degraded", "community": "skipped"},
                          probe=self.PROBE, docs_pages=self.STORED)
        self.assertEqual(wm["docs_pages"][DOC("hooks")], {"hash": "b" * 40, "scanned": TODAY})
        self.assertNotIn(DOC("skills"), wm["docs_pages"])
        self.assertEqual(wm["docs_pages"][DOC("memory")], self.STORED[DOC("memory")])
        self.assertIsNone(wm["inventory_hash"])

    def test_gap_is_recorded_kept_and_closed(self):
        statuses = {"changelog": "degraded", "docs": "skipped", "community": "skipped"}
        opened = self.advance(lanes_of(changelog={"gap_after": "2.1.299", "gap_before": "v2.1.340"}), statuses)
        self.assertEqual(opened["changelog_gap"], {"after": "2.1.299", "before": "2.1.340", "recorded": TODAY})
        gap = {"after": "2.1.299", "before": "2.1.340", "recorded": "2026-09-01"}
        still = self.advance(lanes_of(changelog={"gap_after": "2.1.299", "gap_before": "2.1.320"}), statuses,
                             changelog_gap=gap)
        self.assertEqual(still["changelog_gap"], {"after": "2.1.299", "before": "2.1.320", "recorded": "2026-09-01"})
        self.assertIsNone(self.advance(lanes_of(changelog={"gap_closed": True}), statuses,
                                       changelog_gap=gap)["changelog_gap"])
        down = {"changelog": "unavailable", "docs": "skipped", "community": "skipped"}
        self.assertEqual(self.advance(lanes_of(), down, changelog_gap=gap)["changelog_gap"], gap)
        self.assertIsNone(self.advance(lanes_of(), statuses, full=True, changelog_gap=gap)["changelog_gap"])

    def test_the_watermark_never_moves_backwards(self):
        wm = self.advance(lanes_of(changelog={"newest_version_seen": "2.1.99"}),
                          {"changelog": "ok", "docs": "skipped", "community": "skipped"})
        self.assertEqual(wm["last_changelog_version"], "2.1.299")


class CommandLine(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="bx-evolve-test-")
        self.addCleanup(shutil.rmtree, self.dir, ignore_errors=True)

    def path(self, name, obj):
        target = os.path.join(self.dir, name)
        with open(target, "w", encoding="utf-8") as fh:
            json.dump(obj, fh)
        return target

    def call(self, state, lanes, *flags):
        state_path = self.path("state.json", state)
        argv = ["--state", state_path, "--lanes", self.path("lanes.json", lanes), "--inventory-file",
                self.path("inv.json", {"capabilities": ["bx:save/a"]}), "--today", TODAY, *flags]
        out = io.StringIO()
        out.reconfigure = lambda **_: None
        with contextlib.redirect_stdout(out):
            code = con.main(argv)
        with open(state_path, encoding="utf-8") as fh:
            return code, json.loads(out.getvalue()), fh.read()

    def test_a_dry_run_changes_nothing(self):
        state = state_of()
        code, result, on_disk = self.call(state, lanes_of([finding(REL("2.1.300"), "bx:save/a")]))
        self.assertEqual((code, result["written"], json.loads(on_disk)), (0, False, state))
        self.assertEqual(result["open_entries_written"], 1)

    def test_write_replaces_the_state_in_schema_order(self):
        code, result, on_disk = self.call(state_of(), lanes_of([finding(REL("2.1.300"), "bx:save/a")]), "--write")
        written = json.loads(on_disk)
        self.assertEqual((code, result["written"]), (0, True))
        self.assertEqual(list(written["watermark"].keys()), con.WATERMARK_KEYS)
        self.assertEqual(list(written["decisions"][0].keys()), con.ENTRY_KEYS)
        self.assertEqual(written["watermark"]["last_changelog_version"], "2.1.305")
        self.assertFalse(os.path.exists(os.path.join(self.dir, "state.json.tmp")))

    def test_a_state_that_fails_validation_is_not_written(self):
        broken = state_of(entry("applied", REL("2.1.1"), "bx:save/a"))
        broken["decisions"][0]["source_content_hash"] = "abc"
        code, result, on_disk = self.call(broken, lanes_of(), "--write")
        self.assertEqual((code, result["written"], json.loads(on_disk)), (3, False, broken))
        self.assertIn("source_content_hash", result["validation"]["output"])

    def test_an_unknown_lane_status_is_refused(self):
        code, result, _ = self.call(state_of(), {"changelog": {"lane_status": "fine"}}, "--write")
        self.assertEqual(code, 2)
        self.assertIn("lane_status", result["error"])


if __name__ == "__main__":
    unittest.main()
