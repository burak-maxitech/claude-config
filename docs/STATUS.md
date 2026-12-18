# Project Status

> Session state for `/bx:resume`. Instructions live in [CLAUDE.md](../CLAUDE.md).

Last Updated: 2026-12-17 (Session 73 cont.) — bx 2.22.1 pushed after the first real `/bx:evolve` run; GSC re-authed; `/bx:seo` gap review recorded

## Current Status

| Area | Status |
|------|--------|
| Skills (12) | Complete — `/bx:parallel` added S71 (bx 2.21.0); `/bx:clean` content-reviewed and extended with seven categories S63 (bx 2.13.0; 60/60 on fixtures) and run for real S64 on maxitech-concierge (Python; 6 defects → 2.13.1) and horowell (Next.js; 10 defects → 2.13.2); `/bx:save --full` run three times on the reordered sweep (S62 ×2, S63); `/bx:evolve` 2.12.x run four times S62; `/bx:tests` run for real S65 on horowell + maxitech-concierge (29 defects; 2.13.3 safety, 2.14.0 scripts + reduction lane + suite-verified `--fix`), and its first acted-on output fixed S66 (2.14.1, 2.15.0); only `/bx:health` never run |
| Subagents (20) | Complete — `arch-robustness` added S58 |
| Plugin packaging (`bx`) | **v2.22.1** pushed (`d524987`), 2.22.0 installed (S73: 2.22.1 `/bx:evolve --fix` pass: wait-for-background-agents wording in five skills, four allowlist rows, inventory at 461; S72: 2.21.1 `/bx:evolve` probe fix, 2.22.0 `consolidate.py`; S71: 2.20.0 `/bx:seo` crawler-delivery probe, 2.21.0 `/bx:parallel`; S70: 2.18.0 `/bx:save` size budget + `/bx:resume` section reads; 2.19.0 refined budgets + hook cap). Refresh is `/plugin marketplace update burak-tools` + shell `claude plugin update bx` + `/reload-plugins`. Version-bump guard: `scripts/check-plugin-version-bump.sh`, `.githooks/pre-push` (enabled on this clone), CI workflow. Symlink retirement still pending |
| Doc schema v2 | Complete — shipped S56; this repo migrated |
| Startup scripts | Complete — S55 live gate passed and fix wave shipped in `7ed079a` (2026-08-17), recorded S61 |
| Cross-platform setup | Complete |
| GitHub sync | Complete — main pushed through v2.22.1 (S73, `d524987`) |
| Documentation | Complete — schema v2 |

## Completed

All 12 skills, 20 subagents, cross-platform setup, and documentation system are complete.

See [completed-work.md](completed-work.md) for full checklist.

**`/seo-review` hardened across 4 improvement groups + 15 code-review fixes (S35, 2026-05-26).** Same-day continuation of S34 burakarik.com dogfood. User ran the skill with new `known-bad-urls.txt`; orchestrator wrote a 396-line `_inspect_batch.py` into `.seo-data/gsc/` (third disk-write boundary violation across S31 cont.² + S34 + S35) + only inspected 50 of 100 pasted URLs. Shipped 4 groups + ran `/code-review` extra-high effort surfacing 15 findings, then fixed all 15 same-session (+1105/-71 LOC across 7 files, uncommitted). **Group A:** new `inspect-batch` helper subcommand (parallel HTTP via ThreadPoolExecutor + per-URL cache + atomic write + 429/5xx retry); broader disk-write boundary rule forbidding ALL orchestrator-written scripts under `.seo-data/gsc/`. **Group B:** subagent-skip rule codified (new Step 4.5) with 4 gating conditions + audit-trail marking + `--force-dispatch` escape hatch. **Group C:** cache TTL split — sa-* stays 24h, ui-* becomes 7d (coverageState is weeks-stable; fixes the 0/197 cache-hit problem from S34). **Group D:** finding lifecycle infrastructure — `finding-history.json` (run_count tracker with same-commit guard + ESCALATE marker at run_count>=3) + `watchpoints.json` (auto-emitted on `code_changed_since_gsc_window=true` + 21-day recheck + 90-day evict). Three new helper subcommands. **Top correctness fixes:** `head -1 sa-q2-*.json` race → deterministic hash recomputation; DST off-by-one via `time.mktime` → `datetime.date.fromisoformat()`; null-metric TypeError; operator precedence in `classify_transition`; bare `.tmp` race → PID suffix; 20-worker rate-limit burst → 6 workers + retries.

## In Progress

**`/bx:evolve` 2.21.1 + 2.22.0 — shipped S72, first real run S73.** 2.21.1: `docs-page-hashes.py` strips the site preamble before hashing. 2.22.0: `scripts/consolidate.py` does Step 3 (dedup, hashes, decision-log match, new entries) and Step 6 (watermark) in one validated, atomic write; SKILL.md Step 3 saves lane output to the git-ignored `docs/upstream/.run/` and runs it; 43 tests (`python -I -m unittest discover -s bx/skills/evolve/tests -p "test_*.py"`). **Ran S73:** a delta run (32 releases, 25 pages, 5 findings, 5 allowlist candidates) and a `--fix` pass (4 applied, 4 allowlist rows, bx 2.22.1); `capabilities.json` regenerated to 461. **Owed:** the two mis-joined matches and candidate persistence (Next Steps 4).

**`/bx:parallel` 2.21.0 — shipped (S71).** Several sessions on one repo each get a worktree or branch `s/<ref>`; `main` moves only through a locked, fast-forward-only land; `/bx:save` gains a Parallel Path and `--no-land`. `bx/skills/parallel/` (SKILL.md, `scripts/parallel.sh`, `tests/`); spec `docs/superpowers/specs/2026-11-20-bx-parallel-design.md`. **Owed:** a recorded real run of the Parallel Path and `land` here; the leftover worktree `claude-config-bx-parallel` and branch `feat/bx-parallel` are merged and can go.

**`/bx:seo` 2.20.0 — shipped, full skill unrun (S71).** AI-bot delivery probe, raw-HTML GEO checks, evidence-graded GEO scoring, AI-aware GSC reading with update windows, Bing/IndexNow. Source research is untracked in `reports/` and `research_notes/`. **Owed:** the end-to-end run on burakarik.com (Next Steps 1).

**`/bx:save` size budget 2.18.0 — shipped and rehearsed (S70).** Part 7 plans an over-budget file from the total down (CLAUDE.md 10k, STATUS.md 15k), with one consent table; `scripts/size-budget.sh` and `scripts/archive-lines.sh` do the measuring and the moves; fixture `fx-size-budget`. Blind rehearsals passed (16.4k / 20.3k → 7.9k / 12.7k, repeat runs no-ops) and this repo's S70 save was the first real run. 2.19.0 refined the numbers from a research pass: CLAUDE.md 12k / 10k, a 25k guide for everything loaded at session start, the hook capped at 3k, rule reasons kept unless chosen. Horowell has since run it for real (its S324, S345 cont., S349). **Owed:** read that history for how the skip, choose and optional branches behaved, and the unrun branches listed in CLAUDE.md's Known Issues.

**`/bx:tests` upkeep — 2.13.3, 2.14.0 (S65), 2.14.1 + 2.15.0 (S66) shipped.** S66 fixed the nine problems from horowell S257's use of a `--plan` brief: resumable saved runs + anchors + type-check gate + test-support files (2.14.1); `indirect` status, SQL/private twins, `matcher_variants`, `siblings`, worthwhile headline, `js_extent` generic fix (2.15.0). Spec: `docs/superpowers/specs/2026-10-26-bx-tests-upkeep-design.md` (33 problems, decisions D1–D6, acceptance controls from both repos). 2.13.3: assertion definition in one place, T01a/T01b split, gated suite-verified `--fix`, `coverage_negatives` + `coverage_partial` in the dispatch block, agents reduced to citations. 2.14.0: committed scripts (`test_bodies.py`, `leverage.py`, `references.py`), accuracy fixes, reduction lane (`life_support`, `consolidate`, growth trend), `/bx:clean` ownership split.

- **6 more items** → [next-steps-backlog.md](next-steps-backlog.md)

## Next Steps

1. **Read horowell's `--full` history for size-budget defects** — the first real over-budget runs already happened there (five rules files written, archives rotated); its CLAUDE.md is 19.4k / 12k with only standing rules left, and bx has no per-project budget override. Fix what the history shows. GSC was re-authed S73 (2026-12-17; neither `burakarik6` nor `horowell` sets `adc_credentials_path`). Then run `/bx:seo` from a session opened in `C:\Development\projects\burakarik6` — first end-to-end run of 2.15.3 snapshot retention, the 2.16.0 site-profile intake + CrUX field CWV, the 2.17.0 page audit, Playwright rendered pass and `sa-trends`, and the 2.20.0 bot probe, raw-HTML GEO checks and update windows (helper commands were run live; the full skill was not). Expect one cannibalized query ("signs of ai in travel photography", two articles 51/49). Optional: `--baseline <date>` to pick the comparison snapshot. The first `/bx:save` on the installed 2.15.1+ confirms the default path never opens `mode-update-full.md`. Then run `/bx:tests` once on horowell with the installed `test-*` agents (never exercised); then `/bx:tests --fix` on a horowell branch for one mechanical JS merge once the other session's edits there are committed — this is the first run of the 2.14.1 type-check baseline and anchor gates.
2. **`/bx:clean` rerun** to confirm the new "Test-only symbols — see /bx:tests" block (D6) replaces the S240-style test-only dead-code items.
3. **maxitech-concierge follow-ups (in that repo):** add tests for `SlackService.verify_request` (the only auth on `POST /slack/interactions`, zero tests) and a regression test for `820c2076`; move `build_reply_all_recipients`'s 5 tests to the live `build_reply_recipients` and delete the dead method. 2.14.0 also found three mechanical merges there (C007, C014 in the S65 clone).
4. **`/bx:evolve` follow-ups from the first 2.22.0 run (S73):** stop a `source_url` match re-raising an applied entry for an unrelated finding (`9ee52ef3`) and a pain-id match hiding a new delta under an old deferred title (`0ed1e605`); let lanes read `capabilities.json` themselves; verify the `/plugin` "Update now" action live. Then: trim SKILL.md (30k, much of it history), pre-filter the changelog lane with a script, persist `allowlist_candidates` into `--fix`, and show "N releases past the evolve watermark" in `/bx:resume`. The preamble strip and the `source_url` tie-break shipped in 2.21.1 / 2.22.0.
5. **Doc tiering Phase 2** (`.claude/rules/` tier, spec D4–D6) — unblocked S62; edit stored on deferred finding `5b91feb3`. Plus the deferred minors listed in `## In Progress`.
6. **Doc-schema v2 fixture verification** — the six deferred live `/bx:save` fixture runs plus the post-merge minors batch.
7. **/simplify follow-up: move Part 7.7 rotation into its own sibling Part** (with S59 D4's Part 7.9); blind rehearsal before shipping. Also from S70: stop `/bx:resume` Step 6 reading two schema files on every resume, let `/bx:resume` show the always-loaded total, and give `save-writer` a cheap way to report file sizes.
8. **Resume the `/bx:webdesign` kaanarik run past review**; verify finding `dadac845` live.
9. **`/bx:seo` deferred items:** 2 MB/back-button eval fixtures, crawler-table refresh, Preferred Sources. From the S73 gap review against `reports/SEO and GEO best practices 2026.md` (2.20.0 shipped its top five): uncrawlable and empty-anchor link checks, `startRow` pagination past 25k rows, near-duplicate content, agent/scoring eval fixtures, and opt-in prompt-panel and server-log modes; consider moving Step 1.6 / Step 6 prose into the helper (SKILL.md is 159 KB). Bing/IndexNow, update windows and the site-profile tables shipped in 2.20.0.
10. **Dogfood `/bx:health`**; then the `/bx:clean` untested paths (`--dry-run`, `--fix`, directory scope), the plugin-eval design `69ef485d`, S37 symlink retirement, and S58 concurrency regression tests + the 12 exclusion-list restatements.

## Session History

> Full history: [session-history.md](session-history.md)

### Last Session (Session 73 cont.) - 2026-12-17
- First real `/bx:evolve` on 2.22.0: `consolidate.py` took agent-written lane output, exited 0 and wrote a valid state. 32 releases (2.1.312 → 2.1.352) and all 25 docs pages scanned; 4 best-practice findings, 1 opportunity, 5 allowlist candidates. `capabilities.json` regenerated first (435 → 461).
- `--fix` pass: 4 findings applied across 7 files; 4 allowlist rows added to `scan-docs.md`, `plugin-dependencies` declined. Decision log: 44 applied, 14 rejected, 5 deferred, 1 open.
- Defects the run showed: a `source_url` match re-raised applied `9ee52ef3` for an unrelated finding; a pain-id match stored a new delta under deferred `0ed1e605`'s old title; `--fix` does not persist the prior run's allowlist candidates.
- bx 2.22.1 committed and pushed (`d524987`); the installed plugin is still 2.22.0 until `claude plugin update bx`.
- `/bx:seo` reviewed against the research report: 2.20.0 covers its top five and the owed fixes; the remaining gaps are in Next Steps 9. GSC ADC re-authed; the end-to-end run is owed from the `burakarik6` repo.
