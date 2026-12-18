---
name: evolve
description: Audits the bx toolkit against upstream Anthropic changes — new Claude Code releases, official-docs best practices, and a discovery search for official pages not yet pinned — since the last run's watermark. Reports breakage/best-practice/opportunity findings with citations; --fix applies them behind a per-finding diff gate. Use when Anthropic ships a new Claude Code version, when built-ins change or collide, periodically (monthly) to keep skills current, or when asking "are my skills up to date with the latest capabilities".
disable-model-invocation: true
effort: high
allowed-tools: Read, Grep, Glob, Edit, Write, Bash(git:*), Bash(python:*), Bash(python3:*), Agent
argument-hint: "[--full] [--fix] [--no-community]"
---

# /bx:evolve — Upstream-Watch Audit for the bx Plugin

This skill watches upstream Anthropic sources — claude-code releases, official docs, and a discovery search for official pages not yet pinned — and audits the `bx` plugin against what has changed since the last run's watermark. It surfaces breakage (upstream invalidated something bx says or does), best-practice (guidance changed for something bx does), and opportunity (new capability maps to a recorded pain point) findings with mandatory citations, then applies approved changes behind a per-finding diff gate when `--fix` is passed.

**Run-in-repo precondition.** This skill only makes sense in the claude-config repo. Before doing any other work, confirm that both `bx/` and `docs/upstream/` exist in the working directory via Glob. If either is absent, say so clearly and exit — do not attempt to recreate them or continue.

---

## Step 0 — Load State + Build Capability Inventory

### 0.1 — Load state

Read `docs/upstream/state.json`. The canonical shape, all validation rules, and the null-seed form are defined in `bx/skills/evolve/references/state-schema.md` — defer to that file entirely; do NOT restate its mechanics here. If the file is missing (first-ever run), recreate the null seed from state-schema's normative shape via Write and treat this run as `--full`.

### 0.2 — Build capability inventory

The inventory is **pinned**: `bx/skills/evolve/capabilities.json`, generated deterministically by `bx/skills/evolve/scripts/build-capabilities.py` from `bx/**`, `README.md` and `workflow.md`. It is the vocabulary of `affected_capability` — a lane may only name a string from it (or `bx:pain/<id>`), which is what keeps `finding_id` stable across runs. Until bx 2.12.0 this step rebuilt the list by Grep every run and the lanes worded strings freehand, so the same finding re-entered under new ids and the Step 3.4 `source_url` match had to forgive it.

Read the file; its `capabilities` array is the `capability_inventory` for Step 2 and its `inventory_hash` feeds Step 1.5. Then check it against the live tree:

```
python -I bx/skills/evolve/scripts/build-capabilities.py --check
```

Exit 0 means pinned equals live. Exit 1 prints `added_live_only` / `removed_pinned_only`: the file is stale — a skill, key, tool, built-in reference, idiom or hook event changed since it was written. **The run still uses the pinned file** (the lanes need one vocabulary, and a mid-run regeneration would move the baseline under the Step 3.4 match), reports the drift in the Step 0.4 line and the report footer, and under `--fix` offers the regeneration as a synthetic item (`fix-mode-evolve.md`, *Inventory drift*). Outside `--fix`, the user regenerates with `--write` and commits the file; a `bx/**` change that alters the inventory should regenerate it in the same commit.

The four categories the script derives, for the record (the script is the owner; do not re-derive by hand): **(a)** every frontmatter key in a SKILL.md or agent file → `bx:<owner>/<key>`, and every tool those keys name → `bx:<owner>/tool:<Tool>`; **(b)** backticked built-in slash commands → `bx:<owner>/builtin:<command>`; **(c)** a fixed table of harness idioms (agent dispatch, `!` injection, `bin/` helpers, no-env-persistence, allowed-tools enumeration, SessionStart, plugin-root and skill-dir variables, the model-invocation flag, rewind/checkpoints, AskUserQuestion, the task tracker) → `bx:<owner>/idiom:<name>`; **(d)** every event in `bx/hooks/hooks.json` → `bx:hooks/<Event>`. `<owner>` is the skill or agent name, `plugin` for `bx/scripts` and the manifest, `docs` for README.md and workflow.md.

**Historical archives out of scope:** `docs/key-decisions.md`, `docs/session-history.md`, and CLAUDE.md history sections are records of past state per repo convention. The script does not read them, and nothing in the inventory comes from them.

### 0.3 — Pain points (registry-backed)

Read CLAUDE.md `## Known Issues / Blockers` and `docs/STATUS.md` `## Next Steps` (doc schema v2 moved Next Steps there in S56; on a repo without `docs/STATUS.md`, read CLAUDE.md's `## Next Steps` instead). Read `docs/upstream/pain-points.json` if it exists (missing → start from an empty registry). Derive each item's lead and match it to the registry exactly as `bx/skills/evolve/references/state-schema.md`'s **Pain registry** section prescribes — that section owns the lead rule, the significant-word rule, the three-step match and the retire rule; do not improvise a slug. Keep the updated registry in context: it is written at Step 3.1, beside the lane output, never here.

The `pain_point_list` for Step 2 is the list of active registry entries as `{id, text}`. A finding that addresses a pain point is surfaced even without a direct capability-inventory match, and its `affected_capability` is `bx:pain/<id>` with the id copied verbatim.

### 0.4 — Detection summary

End Step 0 with a one-line summary to the user, e.g.:

> Loaded state: changelog watermark 2.1.170 · docs 2026-06-09 · community 2026-06-09. Inventory: 435 pinned capabilities (no drift | drift: +3 −1, regenerate with `--write`); pain registry 6 active / 2 retired (1 new this run). 3 open findings in decision log.

---

## Step 1 — Mode Dispatch

Interpret `$ARGUMENTS`:

| Flag | Effect |
|---|---|
| *(none)* | Default delta run: research changes since the watermark, emit report, stop. |
| `--full` | Treat all watermark fields as null FOR THIS RUN only — the stored `state.json` is untouched until the end-of-run watermark advance (Step 6). Triggers a full re-audit as if running for the first time, and closes any recorded `changelog_gap` (the user asked for a fresh baseline). |
| `--fix` | Run the full report (Steps 2–4), then execute the per-finding diff gate (Step 5). |
| `--no-community` | Skip lane 3 (`upstream-community`, the official-source discovery feed). Lane 3's `community_checked_at` watermark field keeps its previous value per state-schema Rule 4 — the missed range re-checks on the next run. |

`--full --fix` is a valid combination. No other flags are recognized; if an unrecognized flag is present, say so and exit.

### 1.5 — Lane freshness check

A lane whose watermark already equals its head has nothing to scan, and dispatching it anyway costs the full read (S61: a `--fix` run minutes after a delta run re-fetched 15 docs pages, ~180k tokens, to re-emit stored entries). Before Step 2, decide per lane — skipped under `--full`, which always dispatches all three:

- **changelog** — run `git ls-remote --tags --refs https://github.com/anthropics/claude-code` and take the highest `v<semver>` tag, `v` stripped (numeric compare per component, never string order). The lane is **current** when that version equals `last_changelog_version` AND `changelog_gap` is null. A failed or empty `ls-remote` means dispatch normally — the lane has its own fallbacks and must not be skipped on a guess.
- **docs** — probe the allowlist's page hashes, from the repo root:

  ```
  python -I bx/skills/evolve/scripts/docs-page-hashes.py --state docs/upstream/state.json --allowlist bx/skills/evolve/references/scan-docs.md --inventory-file bx/skills/evolve/capabilities.json --out docs/upstream/.run/probe.json
  ```

  (add `--full` under `--full`). `--out` saves the same JSON it prints, for Step 3's script. It reads every allowlisted page's markdown rendering into a hash — none of it into context — and prints `pages_to_scan`: changed pages, pages with no stored hash, pages whose probe failed, or every page when `inventory_changed` is true. The lane is **current** when `pages_to_scan` is empty. Keep the printed `pages`, `inventory_hash` and counts for Step 2's context block, Step 6 and the report. A probe that fails outright (non-zero exit, no JSON) means dispatch the lane with every allowlisted page — exactly as before 2.12.0.
- **community** — current when `community_checked_at` is today's date (`--no-community` still wins: that is `skipped`, not `current`). Since 2.12.0 this lane is a discovery feed (`scan-community.md`): it emits no findings, only `allowlist_candidates`.

A current lane is not dispatched. Record `lane_status: current` for it; Step 3 treats it as having returned no findings, Step 6 leaves its watermark field unchanged (it already equals the head), and the report renders it per `report-template.md`. Carried-forward entries are unaffected — `--fix` gates them from stored state, so a run with all three lanes current is a pure fix pass. State this in the Step 0.4 line when it applies, e.g. `Lanes current: docs, community (checked today); changelog head 2.1.306 = watermark.`

---

## Step 2 — Parallel Lane Dispatch

Launch all three lane agents in a single turn (three Agent calls in one message). Set `subagent_type` to the dedicated agent name for each — **never generic subagents** (the S43 rule: skill-specific agents carry the baked-in scanning instructions and the declared tool lists; a generic subagent runs on the orchestrator's model and skips both. Note that Claude Code does not enforce command specifiers such as `Bash(gh:*)` on agent `tools:` lists — verified 2026-10-20, an agent declared with `Bash(gh:*)` ran `echo` and `git` — so the lists document intent and the read-only discipline is enforced by the scan instructions, not by the harness):

- Agent call 1: `subagent_type: upstream-changelog`
- Agent call 2: `subagent_type: upstream-docs`
- Agent call 3: `subagent_type: upstream-community` (omit when `--no-community`)

Omit the Agent call for any lane Step 1.5 marked `current`.

For each Agent call, include the following shared context block verbatim, then instruct the agent as described below:

```
Watermark: last_changelog_version=<value|null> · docs_checked_at=<value|null> · community_checked_at=<value|null>
changelog_gap: <null, or {after, before} copied from state — the changelog lane paginates to `after` to close it>
capability_inventory: <the list from Step 0.2>
pain_point_list: <the active {id, text} entries from Step 0.3 — findings that address one set affected_capability to bx:pain/<id>, id verbatim>
pages_to_scan: <docs lane only — the URL list Step 1.5's probe printed, or every allowlisted URL when the probe failed or under --full>
Repo root: the working directory. Grep scope for affected_files: bx/, README.md, workflow.md.
Output: structured JSON-shaped findings per the schema in your scan instructions. finding_id: null and source_excerpt as specified — the orchestrator computes all hashes. Do NOT format a report.
```

Instruct each agent to **first Read** its own scan reference file (`upstream-changelog` → `bx/skills/evolve/references/scan-changelog.md`; `upstream-docs` → `bx/skills/evolve/references/scan-docs.md`; `upstream-community` → `bx/skills/evolve/references/scan-community.md`), **then Read `bx/skills/evolve/references/lane-contract.md` in full** (the named owner of what the lanes share — inputs, filter, `affected_files`, schema, sentinel, `lane_status`, hard rules, footer keys; the scan files cite it and do not restate it), and then Read the following named sections of `bx/skills/evolve/references/state-schema.md`: "source_url canonicalization (normative)", "affected_capability normalization" (within the finding_id computation section), and the "`bx:pain/<id>` convention" paragraph (lanes copy the id they were given; the **Pain registry** section itself is orchestrator-only and need not be read by lanes). These files live at repo-root-relative paths; the run-in-repo precondition guarantees CWD = repo root. The agent follows the scan file exactly — it is canonical. Do NOT inline the content of these files in the task prompt.

**`--no-community`:** omit the Agent call for `upstream-community` entirely. Record `lane_status: skipped` for that lane in the report footer.

**`--full`:** pass `last_changelog_version=null`, `docs_checked_at=null`, `community_checked_at=null` in the shared context block, overriding the stored values. The stored `state.json` is untouched at this point.

**Agent tool lists declare intent; they are not enforced below the tool level.** A `Bash(gh:*)` entry gives the agent all of Bash (verified 2026-10-20), so the scan instructions are the real boundary: do not ask agents to run anything beyond them. The orchestrator owns all state reads and writes; agents return raw findings only.

---

## Step 3 — Consolidate (one script run)

After every dispatched lane has reported (in interactive sessions lanes start in the background and arrive as separate notifications; wait for the last one), consolidation is a single run of `bx/skills/evolve/scripts/consolidate.py`. Until bx 2.22.0 this step was prose the orchestrator carried out by hand: a dedup pass, two hashes per finding, a three-level lookup against the decision log and six decision branches. It is deterministic work on JSON, a hand-join was already needed once (S61), and this repo's experience is that prose rules of this kind do not converge across reruns. **Do not redo any of it by hand, and do not edit `docs/upstream/state.json` yourself in this step.** 3.3 lists the rules so the result can be read and the script reviewed.

### 3.1 — Save the lane output

Write `docs/upstream/.run/lanes.json` with the Write tool (the folder is git-ignored; the file is this run's input and stays there for debugging). One object per lane:

```json
{
  "changelog": {"lane_status": "ok", "findings": [], "newest_version_seen": "2.1.320",
                "gap_after": null, "gap_before": null, "gap_closed": false, "allowlist_candidates": []},
  "docs":      {"lane_status": "ok", "findings": [], "pages_failed": [], "allowlist_candidates": []},
  "community": {"lane_status": "ok", "findings": [], "allowlist_candidates": []},
  "orchestrator": {"allowlist_candidates": []}
}
```

- Copy each lane's findings **verbatim**, every field, a `lane-unavailable-*` sentinel included. Do not drop, merge, reword or pre-filter a finding: the script counts what it removes, and a finding removed here is counted nowhere.
- Copy the footer keys shown, with the lane's own values. `allowlist_candidates` entries stay as the lane wrote them (`<url> — <reason>`).
- A lane Step 1.5 marked current is `{"lane_status": "current"}`; a lane skipped by `--no-community` is `{"lane_status": "skipped"}`.
- `orchestrator.allowlist_candidates` holds any official page you fetched yourself outside the pinned allowlist during this run (the S53 lesson: most Tier-1 value came from exactly such pages, and a candidate that lives only in a scan note is never acted on).

In the same turn, write the updated pain registry from Step 0.3 to `docs/upstream/pain-points.json` (shape and key order: state-schema's **Pain registry** section). The script reads the active ids from it and validates the new state against it, so it must be on disk first.

### 3.2 — Run the script

```
python -I bx/skills/evolve/scripts/consolidate.py --state docs/upstream/state.json --lanes docs/upstream/.run/lanes.json --inventory-file bx/skills/evolve/capabilities.json --pain-file docs/upstream/pain-points.json --probe docs/upstream/.run/probe.json --out docs/upstream/.run/result.json --write
```

Leave `--probe …` out when Step 1.5's probe failed outright or did not run; add `--full` under `--full`. The script prints the result and saves it to `result.json`. Its exit code decides what happens next:

- **0** — `docs/upstream/state.json` now holds this run's decision log **and** its advanced watermark (Checkpoints 1 and 3 of state-schema's Update mechanics, in one validated, atomic write). Go to Step 4.
- **3** — the new state failed `check-state.py`. Nothing was written. Report `validation.output` verbatim as a validation failure, render the report from the result with a line saying state was not saved, and stop before Step 5.
- **2** — the lanes file or another input is malformed; `error` says what. Fix the lanes file and run again. Never work around it by editing state.

### 3.3 — The rules the script implements

In this order. Counts named here are keys of the result's `filters` object.

1. **Sentinels leave first.** A `lane-unavailable-*` finding sets its lane to `unavailable`, its `upstream_delta` goes to `unavailable_detail` for the report's Section 1 row, and every other finding from that lane is dropped. Nothing later sees a sentinel.
2. **Malformed findings are set aside**, never stored: a class outside the three, no `source_url`, a capability that is not a `bx:` string, empty `affected_files`, a bad severity or certainty. They are listed in `malformed_findings` with the reason.
3. **Same-source dedup** (`same_source_collapses`). Findings with the same class and canonical `source_url` whose `affected_files` intersect are one finding. Kept: the higher-authority lane (changelog > docs > community), then the higher `severity_weight × certainty` (high 3, medium 2, low 1). The kept finding takes the union of the files and the distinct citations joined by ` · `; when an absorbed finding was a `bx:pain/<id>`, `(also addresses bx:pain/<id>)` is appended to the kept `upstream_delta`. Same URL with a different class, or with disjoint files, stays separate. A community-tier finding never merges into an official one.
4. **Cross-lane corroboration** (`cross_lane_merges`). A docs finding with the same `affected_capability` and class as a changelog finding is absorbed into it; the docs finding's delta, citation and files go to the result's `absorbed` list for the detail block, and the stored entry keeps the changelog finding's files and citation.
5. **Hashes.** `finding_id` and `source_content_hash` per state-schema's normative snippets. A finding with no usable `source_excerpt` gets the sentinel hash and is never treated as "source changed".
6. **Lookup in the decision log as it stood before this run**, first hit wins:
   - the exact `finding_id`;
   - else a stored entry with the same canonical `source_url` whose `affected_files` intersect the live finding's; a stored entry with no files matches on the URL alone when the classes are equal (`matched_by_source_url`). With several candidates: most shared files, then same class, then log order, and the choice is written to `warnings`;
   - else, for a `bx:pain/<id>` finding, a stored entry with that same capability under any URL (`matched_by_pain_id`). Preferred: an `open` or `deferred` entry, then the newest date. The stored id, URL and hash are kept, the hashes are not compared (a different release is not "the source changed"), and the live URL is appended to the stored `citation`.

   An entry appended earlier in the same run is never a `source_url` or pain-id target. Two live findings that reach the same stored entry surface once (`same_entry_repeats`).
7. **Relevance.** A finding that matched nothing and whose capability is neither in the pinned inventory nor `bx:pain/<an active registry id>` is dropped (`relevance_dropped`, listed in `relevance_dropped`). A matched finding is relevant by its match.
8. **Branch on the stored decision:**

   | Stored | Source hash | Result |
   |---|---|---|
   | `applied` | unchanged, or either hash is the sentinel | suppressed (`applied_suppressed`); a sentinel hash becomes the live hash (`applied_sentinel_refreshed`), a null excerpt and a legacy 9-key entry are filled from the live finding; `decision`, `date`, `note` untouched |
   | `applied` | changed | surfaced, `[re-raised — source changed since application]` (`applied_reraised`); `decision → open`, new hash, `date → today`, `note → "was applied: " + old note`, `title` and the four edit fields from the live finding; `class` kept |
   | `rejected` | unchanged or sentinel | suppressed (`rejected_suppressed`) |
   | `rejected` | changed | surfaced, `[re-raised — source changed since rejection]` (`rejected_reraised`); `decision → open`, new hash, `date → today` |
   | `deferred` | any | surfaced, `[deferred <stored date>]`; a changed hash is stored and reported as `source_changed`; `date` is never touched |
   | `open` | any | surfaced as it is; null edit fields are filled, a stored edit is kept and the live one is in `live_proposed_edit` |
   | none | — | a new `open` entry: `title` is `upstream_delta` on one line, 120 chars at most |

9. **Carried forward.** Every stored `open` or `deferred` entry no lane re-emitted is listed in `carried_forward` with `edit: stored | legacy`.
10. **Watermark.** Step 6's rules, applied to the lane statuses and the probe file.

### 3.4 — What is still yours to judge

- **A capability finding and a stored pain-id entry about the same concern** are not joined by the script, even when their files coincide. If you see one, say so in the footer; do not edit state to join them.
- **A cross-lane merge is mechanical** (same capability, same class). Read each surfaced finding's `absorbed` list: when the absorbed delta describes a different upstream change from the kept one, say so in that finding's detail block so the second claim is not hidden.
- **`warnings`, `malformed_findings` and `relevance_dropped`** are rendered in the report footer whenever they are non-empty. They are how a lane's mistake stays visible.

---

## Step 4 — Report

Read `bx/skills/evolve/references/report-template.md` and render exactly as specified there. Do not improvise the report structure; report-template.md owns every section, the headline format, the empty-state rows, and the footer shape.

**Render from the Step 3 result, not from memory of the lanes.** `docs/upstream/.run/result.json` carries everything Sections 0, 2 and 4 and the footer need: `headline` (the three class counts), `surfaced` (ranked per class, with `badge`, `source_changed`, `absorbed`), `carried_forward`, `filters` (the six "Decision-log filters" lines map to `rejected_suppressed`, `rejected_reraised`, `applied_suppressed` with `applied_sentinel_refreshed`, `applied_reraised`, `matched_by_source_url`, `same_source_collapses`; add a line for `matched_by_pain_id`, `cross_lane_merges`, `relevance_dropped` or `same_entry_repeats` when it is above 0), `watermark.before` / `watermark.after`, `open_entries_written`, `allowlist_candidates`, `lanes` and `unavailable_detail`. Lane-side numbers the script does not see (releases scanned, pages fetched, `discarded_findings`, `releases_digest`, `scan_note`) still come from the lane footers.

**The decision log is already written.** Step 3's script wrote the new and re-raised entries and the watermark before this step, so report and state agree (Checkpoints 1 and 3). Do not write `docs/upstream/state.json` here.

**Section 3** renders the community lane's discovery result — its `allowlist_candidates`, with reasons — not findings. Nothing from that lane is written to the decision log; a candidate that is accepted in `--fix` becomes an allowlist row, and the docs lane evaluates the page next run. (A `tier: community` finding, should one ever arrive, is likewise never written.)

---

## Step 5 — Mode Tail

### If `--fix` in $ARGUMENTS:

Read `bx/skills/evolve/references/fix-mode-evolve.md` and run the gate flow exactly as specified there. fix-mode-evolve.md owns: eligibility rules, the pre-pass summary format, the per-finding display format, verdicts (y/n/skip/abort), Edit-tool edge cases, and the post-pass summary.

**Read `docs/upstream/state.json` again before the pass:** Step 3's script rewrote it, and the Step 0 copy in your context is stale. The gate works from that fresh copy.

**Checkpoint 2** — write state per `bx/skills/evolve/references/state-schema.md`'s Update Mechanics (it owns the contents and procedure). This is the only state write the orchestrator makes by hand.

### Default (no `--fix`):

End with one closing line:

> Run `/bx:evolve --fix` to act on up to N fix-eligible findings (M open in total, K legacy display-only, D deferred). The pass re-greps each carried-forward one first and reports any it closes as already done or sets aside.

N, M, K and D are the result's `fix_counts`: `eligible`, `open`, `legacy`, `deferred`. N = `open` entries (this run's and carried-forward) with a stored `proposed_edit` and non-empty `affected_files`; M = all `open` entries; K = `open` entries without a stored edit (pre-2.11.0 legacy); D = `deferred` entries. N is an upper bound computed from stored fields alone; the `--fix` pre-pass (`fix-mode-evolve.md`) may auto-close stale entries or set aside prose-only edits, and says so. The line never claims `--fix` can reach an entry it cannot — legacy and deferred entries are named, not folded into N.

---

## Step 6 — Watermark Advance

The watermark advances in EVERY run (default or `--fix`), per state-schema Rule 4. Since bx 2.22.0 Step 3's script applies the rules below and writes the result with the decision log, so there is nothing to do here by hand; the rules stay listed because the report renders their outcome and the script is reviewed against them. The lane statuses are final once the lanes return, which is why the advance can be written before the `--fix` pass: every undecided finding is already stored as `open`, so an aborted pass loses nothing.

- `last_changelog_version` ← changelog lane's `newest_version_seen` (only if changelog `lane_status` is `ok` or `degraded`).
- `changelog_gap` ← set to `{"after": <gap_after>, "before": <gap_before>, "recorded": <today>}` when the lane reports `gap_after` non-null (a fresh gap, or a recorded one that is still open — `recorded` keeps the original date in that case); set to `null` when the lane reports `gap_closed: true`; otherwise unchanged — in particular an `unavailable` or `skipped` changelog lane leaves a recorded gap exactly as it was, and the report keeps showing it. These values, like the watermark fields, are known once the lanes return (Step 3), so Step 4's report renders the values Step 6 will write. The watermark still advances past a gap — that is deliberate: the gap object, not a frozen watermark, is what keeps the unscanned range visible (a frozen watermark would re-scan the same 50 releases forever after a yanked tag). Section 1 renders the gap on every run until it is `null`.
- `docs_checked_at` ← today's date (only if docs `lane_status` is `ok` or `degraded`).
- `community_checked_at` ← today's date (only if community `lane_status` is `ok` or `degraded`). A `--no-community` run leaves this field unchanged.
- A lane marked `current` at Step 1.5 leaves its field unchanged: the stored value already equals the head, which is why it was not dispatched.
- `docs_pages` ← for each page the probe reported: `unchanged` → keep the stored entry; fetched by the lane this run and not in its `pages_failed` → `{"hash": <probe hash>, "scanned": <today>}`; in `pages_failed`, or not probed → keep the stored entry (absent stays absent), so the page is scanned again next run. When the docs lane was `current`, every probed page is `unchanged` and the map is unchanged too.
- `inventory_hash` ← the probe's `inventory_hash` when the docs lane is `ok` or `current`; otherwise unchanged. A `degraded` run keeps the old value on purpose: the pages that failed were never compared against the new inventory, and a stale inventory hash makes the next run re-read every page, which is the safe over-scan.

**Checkpoint 3** is part of Step 3's write. A run whose script exited 3 advanced nothing: say so in the report and leave the watermark alone.

---

## What This Skill Is NOT

- **Not a generic web-research tool.** `deep-research` exists for that. This skill's web access is bounded (pinned URL allowlist for docs, 3-query / 5-fetch cap for the community discovery feed, `gh` + one fallback for changelog) and always filtered through the pinned capability inventory + pain-point relevance gate. The community lane evaluates no community advice: it only looks for official pages and maintainer posts the allowlist lacks.
- **Not a skill-quality reviewer.** Reviewing skill correctness, internal consistency, and step completeness is the S42 content-review treatment, invoked via skill-creator. This skill only watches upstream sources — it cannot detect skill logic bugs that have no upstream correlate.
- **Not for repos other than claude-config.** The capability inventory is built from `bx/` and the operational docs in this repo. Running it in a different repo would produce an empty inventory and zero findings.
- **Not a replacement for reading release notes when something is actively broken.** This is a periodic audit tool, not an incident response tool. If a Claude Code update broke something right now, read the release notes directly rather than waiting for a periodic run.

---

## Quick Reference

| Want... | Use... |
|---|---|
| Toolkit feels outdated — audit against upstream | `/bx:evolve` |
| Apply findings from the last report | `/bx:evolve --fix` |
| Full re-audit ignoring watermark | `/bx:evolve --full` |
| Fast pass without the discovery search | `/bx:evolve --no-community` |
| Audit skill quality and internal correctness | skill-creator content review |
| Which skill to run next in a work repo | `/bx:health` |

---

$ARGUMENTS
