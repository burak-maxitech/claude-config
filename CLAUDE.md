<!-- bx-doc-schema: 2 -->
# CLAUDE.md

Last Updated: 2026-12-17 (Session 73 cont.) — bx 2.22.1 pushed after the first real `/bx:evolve` run; GSC re-authed; `/bx:seo` gap review recorded

## Project Overview

**claude-config** — Personal Claude Code configuration repo containing custom skills, subagents, and workflow documentation.

- **Repo:** [burak-maxitech/claude-config](https://github.com/burak-maxitech/claude-config) (public — went public S49 for easier teammate plugin install)
- **README.md** — Public overview, setup instructions, command reference
- **Workflow.md** — Detailed personal workflow guide (daily workflow, scenarios, tips)
- **docs/** — Reference files (session history, key decisions, completed work)

## Key Decisions

| Decision | Rationale |
|----------|-----------|
| A brief must survive its own first edit: name tests by anchor and runs by saved folder, never by line or temp-dir cluster id (S66, 2026-10-28) | Horowell S257 could resume a plan only from another session's scratchpad, and line numbers went stale after the first merge. (v2.14.1) |
| Coverage through an unmocked caller is `indirect`, not a gap — and a caller whose test mocks the symbol's module does not count (S66) | Mock-only and untested statuses flagged functions that were well tested through another export (maxitech 81 → 20). (v2.15.0) |
| `/bx:save` loads `--full` instructions only on `--full`, and finds the session's commits from the last commit that wrote `docs/STATUS.md` (S67, 2026-10-28) | The everyday save read 75 KB of instructions to use 28 KB of them. A `Last Updated` date cutoff re-counted the earlier saves' commits whenever a day had more than one save (S65: three saves on 10-26). (v2.15.1) |
| `/bx:seo` snapshot retention runs only after a successful write; a baseline is never pruned at run start (S68, 2026-11-02) | Pruning before the auth probe lost the baseline on a monthly cadence; the newest 5 are always kept, others go after 180 days. (v2.15.3) |
| `/bx:seo` page fetching for rendering checks happens in the helper as raw HTML; a browser render is optional; a spam-policy violation forces priority 1 instead of costing points (S69, 2026-11-06) | AI crawlers see raw HTML, and a policy breach risks a manual action whatever the score. (v2.17.0) |
| Size control works from the file total down, and a shrinker triggers on what a section contains, never on a sentinel link (S70, 2026-11-20) | Horowell sat over both caps for 40 saves: every per-section threshold passed, and a link froze a section for good. (v2.18.0) |
| An archive move is made by line number through a script, and a line the archive already holds is skipped (S70) | Each trim re-archived whole sections (horowell's backlog reached 441k) and retyped text drifts. `archive-lines.sh` copies byte for byte and de-duplicates; `size-budget.sh` is the one place the budget numbers are code. (v2.18.0) |
| Budget everything loaded at session start, not CLAUDE.md alone; a rule keeps its reason unless the user chooses otherwise (S70, 2026-11-20) | Anthropic's guidance is in lines and a 2026 study found no adherence effect from file size, while horowell's MEMORY.md and hook block outweighed its CLAUDE.md. CLAUDE.md is 12k / 10k, the total is reported against 25k, the hook is capped at 3k. (v2.19.0) |
| In parallel mode `main` moves only under the land lock, fast-forward only, and the version bump and CHANGELOG entry are written under that lock (S71, 2026-11-20) | Sessions sharing one folder committed each other's half-done edits and took the same session number; every session bumps the same `version` line, so a bump made outside the lock conflicts with the first peer that lands. (v2.21.0) |
| `/bx:seo` judges AI-crawler access by what is served, and scores GEO only on signals that survived replication (S71, 2026-11-20) | Vendors require the allow at the CDN/WAF layer as well as robots.txt, and no major non-Google AI crawler runs JavaScript; controlled GEO replications mostly failed, so llms.txt and schema are never scored for citation lift. (v2.20.0) |
| `/bx:evolve` consolidation and the watermark advance are a script that validates before it writes; the orchestrator only saves lane output verbatim and reads the result (S72, 2026-12-17) | Step 3 was a dedup, two hashes, a three-level lookup and six branches carried out by hand, and S61 already needed a hand-join. A state that fails `check-state.py` is never written. (v2.22.0) |

> Full decision log: [docs/key-decisions.md](docs/key-decisions.md)

## Known Issues / Blockers

**Plugin-versioning sharp edge (S54):** a `bx/**` push without a `plugin.json` version bump never reaches users, and the update is shell-only. → [docs/known-issues.md](docs/known-issues.md)

**Upstream decision log: 1 open, 5 deferred** in `docs/upstream/state.json`; the open plugin-eval item `69ef485d` needs new files and an external run, outside `--fix` scope. → [docs/known-issues.md](docs/known-issues.md)

**`/bx:arch` v2 shipped without meeting its own acceptance bar (S58).** Six blind-rehearsal waves ran against the rewritten surfaces; the S56 ≤2 ambiguity bar was not reached (Step 5 15→12→11, report template 24→18→12, scan+rubrics 12→12) and v2.3.0 shipped on the severity curve instead. The residual is formatting conventions and named judgment calls, recorded in the spec's acceptance section rather than waived. **The end-to-end dogfood has since run** (v2.4.0) and found four further defects the rehearsals could not reach.

**bx 2.12.x: four real `/bx:evolve` runs found three defects (fixed in 2.12.1) and left four paths text-only (S62, 2026-10-21).** Still text-only: the lane-contract changelog path, `--check` drift and `--fix` regeneration, `allowlist_candidates` carry-over, and the probe's full re-read on inventory change. **2.22.0 (S72, 2026-12-17):** Step 3 and the watermark advance are `consolidate.py`, ran for real S73 (delta run + `--fix`): exit 0, state valid. Two matches joined unrelated concerns (a `source_url` match re-raised applied `9ee52ef3`; a pain-id match put a new delta under deferred `0ed1e605`), and `--fix` had to be handed the prior run's allowlist candidates by hand → [docs/known-issues.md](docs/known-issues.md)

**`/bx:clean` has run on two real repos (S64, 2026-10-23).** Two report-only runs on real code: maxitech-concierge (Python) found 6 defects, fixed in 2.13.1, and horowell (Next.js 16, 1,780 files) found 10, fixed in 2.13.2. The horowell set: `export_only` split from `unused_export`; measured extents; tsc pinned with `--incremental false`; code-only references; a pinned local-use `git grep` command; and the exclusion rule in `scan-exclusions.md` changed so exclusion removes candidates, not evidence. Prose rules did not converge across reruns, so two rules became orchestrator logic or exact commands. My own first command version produced about 48 false `safe` types and was caught by a spot-check. Still never executed: the directory-scope rule, `--dry-run`, `--fix`, and the styles-tests and deps-config scanners after the 2.13.2 edits. Scanners still put notes into findings blocks (cosmetic). Two leftovers from a late rerun: test-only line extents are sometimes wrong (`18-19` for a function whose 14-line doc comment was claimed included; one `lines: unknown` on a Drizzle table), which `--dry-run` would show; and very long De-export output overflows despite the 50-line cap (list cut off, total estimated).

**`/bx:tests` 2.15.0: scripts verified, agents and `--fix` gates still unrun (S66, 2026-10-28).** S66 acted on a first real `--plan` output (horowell S257, 9 problems); 2.14.1 + 2.15.0 fix all nine in the scripts and were run on horowell (pre-S257 clone `e9986d99`) and maxitech. Still never executed: the scanner prose for `indirect` re-checks, SQL twins and siblings, and the 2.14.1 `--fix` type-check + anchor gates. Earlier (S65): Committed scripts (`bx/skills/tests/scripts/`) now measure every number; eight scanner runs on horowell + maxitech passed every spec acceptance control, and `--fix` ran on a throwaway maxitech clone (210 → 207 cases as computed; a row-dropping merge stayed green and only the count check reverted it). Never executed: the three `test-*` agent definitions (runs used general-purpose agents reading the scan files; cache at 2.13.2), a JS/vitest merge under `--fix` (horowell has 89 mechanical clusters but another session was editing it), and the shell/PowerShell dialects beyond fixtures.
**bx 2.18.0 size budget: rehearsed on a fixture, one real run, most branches unrun (S70, 2026-11-20).** Blind agents ran Part 7 on `fx-size-budget` and this repo's S70 save moved 7 Key Decisions rows. Never executed: folding items past the 10/5 caps, the choose and skip branches and the skip counter, backlog rotation, and the standing-rule, Project Overview and Environment Variables shrinkers on a real repo. 2.19.0 added three more text-only paths: the Key Decisions shorten step, the optional reason strip under Choose, and Part 4.2 at 12k. Horowell has since run it for real several times (its S324, S345 cont., S349); on 2026-12-17 it measured 19.4k / 12k with only standing rules, doc links and env names left, and 14.4k / 15k.

**bx 2.20.0 and 2.21.0 shipped without an end-to-end run (S71, 2026-11-20).** `/bx:seo` 2.20.0: helper subcommands are unit-tested (58 tests) and `bot-probe`, `update-windows` and `page-audit --out` were smoke-run on burakarik.com, but the full skill (agents, scoring, report blocks, `--plan` items) has not run. `/bx:parallel` 2.21.0: `parallel.sh` is covered by `tests/test-parallel.sh` and a two-session spike; the `/bx:save` Parallel Path and `land` under a real held lock have no recorded run in this repo.

> Archived issues: [docs/known-issues.md](docs/known-issues.md)

> Session state: [docs/STATUS.md](docs/STATUS.md)
