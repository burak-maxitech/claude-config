# My Claude Code Workflow

> Personal guide for using Claude Code effectively with my custom command system.

---

## Quick Reference

| Phase | Command | Purpose |
|-------|---------|---------|
| **Start Session** | `/bx:resume` | Get up to speed, see what's next |
| **Not Sure Where to Start** | `/bx:health` | 30-sec routing advisor — reads repo state, recommends a skill sequence (read-only) |
| **Plan Feature** | `/bx:plan` | Interview before building |
| **During Development** | `/code-review` (quick) or `/bx:review` (thorough) | Review code quality |
| **During Development** | `/bx:clean` | Find dead code & cruft |
| **Architecture Audit** | `/bx:arch` | Six-dimension repo audit — complexity (cyclomatic + cognitive), SOLID/design, refactors, over-engineering, robustness (thread safety / error safety / scalability), performance. Opens with the top 3 architectural themes |
| **Test Suite Audit** | `/bx:tests` | Repo-wide test health — coverage gaps on critical paths + smells (T01a–T06) + the reduction lane (test-only dead code, consolidation). Triple headline. |
| **SEO + GEO Audit** | `/bx:seo` | Repo-wide SEO + Generative Engine Optimization audit for web projects. Fetches current best practices every run. Probes sitemap URL health. **Optional GSC integration via Search Console API** (Performance via `searchanalytics.query` + per-URL Indexing via `urlInspection.index.inspect`). Configure `.seo-data/gsc/config.yaml` `site_url:` after `gcloud auth application-default login`. Score `/100` tracked over time. |
| **Visual Re-skin** | `/bx:webdesign` | Re-skin an existing web project's visual design via Google Stitch (MCP). Web projects only. Requires one-time Stitch MCP + `stitch-skills` setup. Works on a dedicated `webdesign/<date>` branch. |
| **End Session** | `/bx:save` | Save progress & context |

---

## Daily Workflow

### Quick Start

```bash
cc my-project    # launch directly
cc               # interactive project picker
```

> No `cc` alias? See [README.md](README.md#quick-start) for one-time setup.

**What the script does (5 steps):**
1. Pulls latest claude-config (syncs the `bx` plugin source across machines)
2. (Legacy symlink check — superseded by `claude plugin update bx` once the plugin is installed)
3. Navigates to project and pulls latest changes
4. Checks for Claude Code updates
5. Launches Claude Code (tip: run `/bx:resume` to get up to speed)

**What `/bx:resume` does:**
- Checks auto-memory for stable project facts already in context
- Reads `docs/STATUS.md` (session state) + the docs/ listing in parallel — CLAUDE.md is auto-loaded and never re-read (schema v2)
- Runs all git commands in parallel (log, diff, status)
- Shows current status + recommends next task
- Hydrates a live task list from the state file using TaskCreate

### Manual Steps (what the script does under the hood)

<details>
<summary>Mac</summary>

```bash
# 1. Pull latest commands (in case you updated from another machine)
cd ~/Development/projects/claude-config && git pull && cd -

# 2. Ensure the bx plugin is current (after first-time /plugin install bx@burak-tools)
#    /plugin marketplace update burak-tools   (inside Claude Code), then from a shell: claude plugin update bx, then /reload-plugins

# 3. Navigate to project
cd ~/projects/[project-name]

# 4. (Optional) Pull latest project changes
git pull

# 5. Check for Claude updates
claude update

# 6. Launch Claude Code
claude

# 7. Get up to speed
/bx:resume
```

</details>

<details>
<summary>Windows (PowerShell)</summary>

```powershell
# 1. Pull latest commands (in case you updated from another machine)
cd C:\Development\projects\claude-config; git pull; cd -

# 2. Ensure the bx plugin is current (after first-time /plugin install bx@burak-tools)
#    /plugin marketplace update burak-tools   (inside Claude Code), then from a shell: claude plugin update bx, then /reload-plugins

# 3. Navigate to project
cd C:\Development\projects\[project-name]

# 4. (Optional) Pull latest project changes
git pull

# 5. Check for Claude updates
claude update

# 6. Launch Claude Code
claude

# 7. Get up to speed
/bx:resume
```

</details>

---

### During Development

#### Adding a New Feature

```bash
# 1. First, add feature to PRD
"Add a new feature section to the PRD for [feature name]: [brief description]"

# 2. Then plan it with interview
/bx:plan docs/[project]-prd.md

# Or if you have a separate feature doc:
/bx:plan docs/new-feature-spec.md
```

**What `/bx:plan` does:**
- Checks auto-memory, then reads all docs in parallel
- Auto-detects if greenfield or existing project
- Asks 3-4 questions at a time, covers all edge cases
- Enters Plan Mode → writes formal implementation plan → requires approval via ExitPlanMode
- Hydrates approved plan into live tasks with TaskCreate (with dependencies)
- Updates CLAUDE.md with decisions

#### Code Quality Checks

Two review skills are available — pick the right tier for the job:

- **`/code-review`** (built-in, lightweight) — quick diff scan for correctness bugs at a chosen effort level (low/medium/high/max). Supports `--comment` to post findings as inline PR comments. Use this as the daily driver.
- **`/bx:review`** (custom, thorough) — senior-engineer review with codebase-convention scanning, severity-ranked findings, mandatory `file:line` references. Supports `--security` (OWASP), `--verify` (run tests/lint), `--fix` (auto-fix simple findings), `--last-commit`. Reach for this when the diff is non-trivial or touches risky areas.
- **`/code-review ultra`** (built-in, cloud) — multi-agent cloud fleet with independent verification for high-risk pre-merge (auth, payments, migrations).

```bash
# Quick review of uncommitted changes (default - most common)
/code-review

# Thorough review of specific files
/bx:review src/services/gmail_service.py

# Thorough review of staged changes before commit
/bx:review --staged

# Thorough review of a pull request
/bx:review 123

# Find dead code and cleanup opportunities (parallel scan)
/bx:clean

# Focus on specific area or category
/bx:clean src/services/
/bx:clean --deps --code
```

**What `/bx:review` does:**
- Auto-detects review target (uncommitted changes, staged, PR, or specified files)
- Scans codebase conventions before reviewing (error handling, naming, imports, test patterns)
- Checks correctness, security, performance, maintainability
- Outputs severity summary (Critical/Important/Suggestions count) with mandatory `file:line` references
- Flags convention violations against project patterns

**What `/bx:clean` does:**
- Scans multiple categories in parallel using subagents
- Produces a summary dashboard (item counts, removable lines, risk levels)
- Lists "Quick Wins" for zero-risk bulk deletions
- Categorizes findings by safety (Safe to Delete / Likely Safe / Needs Investigation)
- Supports filters (`--code`, `--deps`, `--css`, `--tests`, `--aggressive`)

---

### Mid-Session Context Hygiene

Long sessions bloat the context window with tool results, scan outputs, and early exploration that's no longer load-bearing. `/compact` rewrites the conversation into a terse summary while preserving loaded CLAUDE.md, which lets a long session keep going without token exhaustion.

**Run `/compact` proactively — earlier rather than later.** Once the context bar is visibly consumed and the main task ahead is well-defined, compacting immediately is cheaper than waiting until the context is full. A useful form is `/compact focus on <next task>` — Claude keeps the carry-forward summary pointed at what's about to happen next.

This generalizes the compact hints already emitted by `/bx:resume` and `/bx:save`. Those two skills suggest compacting after their own substantial work; the same habit applies mid-session whenever a chunk of context (failed approach, large file read, long grep) is no longer needed.

Project-root `CLAUDE.md` survives compaction — Claude re-reads it from disk after `/compact` — so project-wide context is not lost. Nested CLAUDE.md files in subdirectories reload lazily the next time Claude reads a file there. Instructions given only in conversation (not in any CLAUDE.md) may not survive: put anything you want to persist into CLAUDE.md or a `.claude/rules/` file.

---

### Ending a Session

```bash
# Save your progress
/bx:save

# Commit your project work
git add .
git commit -m "feat: [description]"
git push

# If Claude modified any commands or workflow, sync those too
cd ~/Development/projects/claude-config
git status
# If changes exist:
git add .
git commit -m "Updated [what changed]"
git push
cd -
```

**What `/bx:save` does:** drains the live task list, updates CLAUDE.md + `docs/STATUS.md` +
the session archive via the `save-writer` subagent, and offers the one-time schema migration
on pre-v2 repos. The full breakdown — including what `--full` adds — lives in
[Command Reference → /bx:save](#bxsave); this section doesn't repeat it.

---

## Command Reference

### /bx:resume

**When:** Start of every session

**Usage:**
- `/bx:resume` - Standard summary (parallel doc reads + git scan)
- `/bx:resume deep` - Verbose mode (includes full session history from archive, complete file tree, all env vars)

**Features:**
- Checks auto-memory for pre-loaded project context
- Reads the state file + docs listing and runs all git commands in parallel (2 turns total); never re-reads the auto-loaded CLAUDE.md
- Hydrates the state file's tasks (`docs/STATUS.md` in schema v2) into the live tracker via TaskCreate

**Output:** Status summary + recommended next task + live task list

---

### /bx:plan

**When:** Before building any new feature

**Usage:**
```bash
/bx:plan                           # Interactive, asks what you're building
/bx:plan docs/feature-spec.md      # Uses specific plan file
```

**Modes:**
- **GREENFIELD** - Full architecture interview (new projects)
- **EXISTING** - Integration-focused interview (adding to existing code)

**Flow:** Interview → EnterPlanMode → implementation plan → ExitPlanMode (approval) → TaskCreate (hydrate tasks) → begin coding

**Output:** Exhaustive requirements gathered, formal plan approved, live task list created

---

### /bx:save

**When:** End of every session (or after major milestones)

**Modes:**
- **CREATE** - Generates all docs from scratch (emits schema v2 directly)
- **REFACTOR** - Splits monolithic README into the v2 structure
- **MIGRATE** - One-time v1→v2 migration (consented; state moves to `docs/STATUS.md`), then falls through to UPDATE
- **UPDATE** - Refreshes existing documentation

**Updates (fast path):**
- Drains live task list back into `docs/STATUS.md` (completed → Completed, pending → Next Steps)
- CLAUDE.md - `Last Updated`, Key Decisions, Known Issues (instructions only)
- `docs/STATUS.md` - status table, in progress, next steps, last-session block
- Appends the detailed session entry to `docs/session-history.md`

**`--full` adds:** README + docs/*.md sync, auto-memory contradiction pruning, session/decision rollups, the size budget (CLAUDE.md over 12k or `docs/STATUS.md` over 15k is planned from the file total down and shown as one consent table: apply all / choose / skip), archive rotation (>100k → `docs/archive/`, the next-steps backlog included). **Flags:** `--silent` (zero prompts, safe defaults), `--skip-migrate`, `--skip-rotation`, `--skip-commit`.

---

### /bx:review

**When:** Before committing, or to check specific code, when you want more rigor than the built-in `/code-review` (which is fine for routine diffs but does not run a pre-review codebase-convention scan — since v2.1.328 it reports only bugs and CLAUDE.md-rule violations on most models, with cleanup findings moved to `/simplify`, while `/bx:review` samples the codebase's actual patterns — and cannot run `--security`/`--verify`/`--fix`).

**Usage:**
```bash
/bx:review                             # Review uncommitted changes (default)
/bx:review src/file.py                 # Review specific file
/bx:review src/services/               # Review directory
/bx:review 123                         # Review PR #123 via gh
/bx:review --staged                    # Review only staged changes
/bx:review --last-commit               # Review the last commit
/bx:review --security                  # Add OWASP Top 10 deep-dive
/bx:review --verify                    # Also run tests/lint to validate findings
/bx:review --fix                       # Auto-fix simple findings (unused imports, formatting)
```

**Features:**
- Auto-detects review target from arguments
- Scans codebase conventions first (error handling, naming, imports, test patterns)
- Flags convention violations alongside standard issues
- Every finding includes mandatory `file_path:line_number` reference

**Checks:**
- Correctness & bugs
- Security vulnerabilities
- Performance issues
- Maintainability & convention consistency
- Error handling
- Test coverage gaps

**Output:** Severity summary table (counts) → Critical / Important / Suggestions / Convention Violations / What's Good

**Tiering:** built-in `/simplify` (quality cleanup) → built-in `/code-review` (quick bug scan) → `/bx:review` (this, thorough) → `/code-review ultra` (cloud, pre-merge). Pick the rung that matches the risk of the diff. The arrows are a risk ladder, not a strict sequence — since v2.1.218 the built-in `/code-review` runs in the background, so its findings can land after you've moved on.

---

### /bx:arch

**When:** First-time exploring an unfamiliar repo, quarterly architecture health check, or before proposing a major refactor

**Usage:**
```bash
/bx:arch                     # Default review-only report
/bx:arch src/api/            # Scope to a path
/bx:arch --plan              # Also emit a phased refactor brief with /bx:plan hand-offs
/bx:arch --fix               # Apply mechanical refactors with per-finding diff preview
/bx:arch --map               # Heavier architecture-map section with full module-dep ASCII graph
/bx:arch --full-scan         # Force full scan even on >500-file repos
```

**Three guardrails distinguish this from "apply GoF patterns" tools:**
1. **Refactor catalog over GoF patterns.** The catalog (split per prefix under `references/catalog-*.md`, shared rules in `catalog-rules.md`) leans toward complexity-reducing techniques (guard clauses, pure-function extraction, flag-argument removal, discriminated unions, table-lookup dispatch). Patterns appear only when the *problem* matches.
2. **Reads intended architecture first.** Step 1 reads CLAUDE.md, README.md, `docs/architecture/`, and ADRs to summarize what the project's architecture is *supposed* to be. Findings that conflict with documented decisions are surfaced separately for user confirmation, not applied automatically.
3. **CCN delta sanity gate.** Each finding includes `ccn_current` (from detected linter) and `ccn_projected`. Findings whose projected ≥ current are filtered before report.

**Decomposition:** Five parallel Sonnet subagents — `arch-structure` (complexity, coupling, layering, `D` design principles), `arch-refactors` (catalog-driven complexity reduction), `arch-performance` (high-precision categories only), `arch-simplification` (over-engineering / almost-dead code, reports `lines_deletable`), `arch-robustness` (`C` concurrency / `E` error safety / `X` scalability).

**Top-line metric:** Report opens with **Code we can delete: N lines across M files** so "least amount of code possible" is the first signal. Quick-wins phase puts simplification deletions ahead of refactors.

**Scale tiers:** <100 files = full scan, 100-500 = bounded, >500 = smart sampling (LOC × churn × import fan-in priority) + drill-down on hotspots.

**Output:** Architecture Map → Findings (Structure / Refactors / Performance, ranked) → Documented-Decision Conflicts (separate, requires confirmation) → Suggested Next Actions (chained skill recommendations + copy-pasteable `/bx:plan` snippets).

**`--fix` is restricted to single-file, non-API-breaking refactors.** Anything cross-file or API-touching auto-routes to `--plan` instead. Each edit is gated by per-finding diff preview. To undo, run `/rewind` (or `Esc Esc` on an empty prompt) — it reverts the whole turn's batch, since checkpoints are per user prompt, not per edit.

**Useful chain:** `/bx:clean` → `/bx:arch` → `/bx:arch --plan` → `/bx:plan` per phase.

---

### /bx:clean

**When:** Periodic maintenance, before major releases

**Usage:**
```bash
/bx:clean                            # Full codebase scan (parallel agents)
/bx:clean src/                       # Specific directory
/bx:clean --code                     # Dead code only
/bx:clean --deps                     # Unused dependencies only
/bx:clean --vulns                    # Add CVE scan (npm audit / pip-audit / cargo audit per stack); report-only
/bx:clean --css                      # Unused CSS only
/bx:clean --tests                    # Test cleanup only
/bx:clean --files                    # Unused files only
/bx:clean --aggressive               # Move "Likely Safe" into "Safe to Delete"
/bx:clean --dry-run                  # Impact table of what --fix would remove; changes nothing
/bx:clean --fix                      # Apply quick wins on a cleanup/<date> branch; confirm the rest
/bx:clean src/ --code --deps         # Combined: scoped + filtered
```

**Features:**
- Launches parallel subagents to scan multiple categories simultaneously
- Produces a summary dashboard (item counts, removable lines, risk levels)
- Lists "Quick Wins" for zero-risk bulk-approvable deletions

**Finds:**
- Unused files and dead code — including unused exports, unused type definitions, orphaned assets (images, fonts, SVGs nothing references) and trivial directories
- Unused CSS classes
- Unused dependencies, plus lockfile drift (entries the manifest dropped, two lockfiles side by side)
- Vulnerable dependencies (CVEs) — *only when `--vulns` is passed*
- Obsolete patterns, including hard-coded feature flags that have not changed in six months
- Configuration cruft, including dead i18n keys and dead config keys
- Stale tests

**Vulnerability scanning (`--vulns`):** opt-in only. Runs the audit command appropriate to the detected stack — `npm audit` / `yarn audit` / `pnpm audit` for Node, `pip-audit` (or `safety check`) for Python, `cargo audit` for Rust, `composer audit` for PHP, `govulncheck` for Go, `bundle audit` for Ruby. Findings include CVE ID, severity, fixed version, and a fix command. **Never auto-applied by `--fix`** — version bumps can break the app, so you run the fix command yourself after reviewing.

**Output:** Summary dashboard → Quick Wins → Safe to Delete / Likely Safe / Needs Investigation

---

### /bx:tests

**When:** Repo-wide test suite audit — what isn't tested that matters, which tests can go, and which tests should be one table test, in a single report. Complements diff-scoped `/bx:review` §7 (or built-in `/code-review`) and artifact-level `cleanup-styles-tests` §7.

**Usage:**
```bash
/bx:tests                             # Default review-only report
/bx:tests src/auth/                   # Scope to a path
/bx:tests --plan                      # Phased brief with /bx:plan hand-offs (anchors, never bare cluster ids)
/bx:tests --fix                       # Suite-verified reductions on a branch: T01a no-op tests, test-only dead code, mechanical merges
/bx:tests --coverage                  # Read existing coverage reports; never auto-runs the tool
/bx:tests --full-scan                 # Force full scan even on >500-file repos
```

**Design choices:**
1. **Scripts measure, scanners judge.** `skills/tests/scripts/run.py` computes every number (test bodies, leverage, references, consolidation clusters) and saves the run to `<repo>/.bx/tests/<date>/` (git-excluded) so a plan stays resumable; three Sonnet subagents (`test-coverage` / `test-quality` / `test-economics`) judge the output.
2. **Triple headline.** `Coverage gaps in critical code` · `Tests we can delete` · `Tests we can consolidate: K merges worth doing (saves S lines; all clusters N → M)`. A symbol reached only through an unmocked caller is `indirect`, not a gap.
3. **`--fix` is a reducer, guarded by counts.** Each item must change the case count by exactly what it removed (a merge leaves it unchanged) and must not raise the type-error count over the baseline; a failing item reverts its own snapshot. Everything else routes to `--plan`.

**Smell catalog** (`references/test-smell-catalog.md`): T01a no-op (deletable), T01b implicit no-raise (rewrite, never delete), T02 weak assertion, T03 implementation-coupled, T04 mystery guest, T06 name/assertion mismatch. An assertion is anything that fails the test on a regression, mock verification included.

**Non-overlap with `/bx:clean`:** `/bx:tests` does **not** flag orphaned test files, >3mo skipped tests, unused helpers, or stale snapshots — `cleanup-styles-tests` §7 owns those. `/bx:clean` hands test-only production symbols to `/bx:tests` (`life_support`).

**Scale tiers:** <100 files = full, 100-500 = bounded, >500 = smart sample (reuses `bx:arch/references/scale-strategy.md`).

**Useful chain:** `/bx:clean` (deletes orphaned test artifacts) → `/bx:tests` (audits what remains) → `/bx:tests --plan` → `/bx:plan` per phase. Or post-ship: `/bx:tests` → `/bx:review --security` on the critical-path gaps it surfaces.

---

### /bx:seo

**When:** Repo-wide SEO and Generative Engine Optimization audit. Web projects only (rejects non-web repos silently). Use frequently on web projects — SEO/GEO is high-leverage and the field evolves rapidly, so fresh-fetched best practices each run keep recommendations current.

**Usage:**
```bash
/bx:seo                              # Default report (heuristic + sitemap URL probe)
/bx:seo src/pages/                   # Scope to a path
/bx:seo --plan                       # Phased improvement brief with /bx:plan snippets per phase
/bx:seo --fix                        # Apply strict-allowlist mechanical scaffolds (never fabricates content)
/bx:seo --url https://example.com    # Live HTML diff + synthesizes sitemap URL probe bases when sitemap has relative URLs
```

**Three deliberate design choices:**
1. **Fetches current best practices fresh every run** via `WebSearch` + `WebFetch` from 4 source categories (Google Search Central + web.dev, Schema.org + JSON-LD docs, GEO sources including llms.txt spec + Anthropic/OpenAI/Perplexity guidance, third-party authority blogs Moz/Ahrefs/SEJ). SEO/GEO field evolves fast — embedded static guidance ages instantly. The fetched ~50-line brief is passed verbatim to all 3 subagents as their primary source of truth.
2. **Probes sitemap URLs for HTTP health.** Locates `sitemap.xml`/`sitemap_index.xml` locally, parses URLs, caps at top 100 by document order or `<priority>` desc, probes in parallel via `WebFetch`. Classifies 4xx/5xx/redirect-chains-greater-than-1-hop/slow-responses. **Total URL-health score impact capped at 5 points** (was 8 before 2.17.0) out of Technical SEO's 25 — a fully broken sitemap doesn't zero out the dimension. All HTTP work runs in the orchestrator; subagents never make network calls. **2.17.0** adds a raw-HTML page audit (up to 25 URLs: content missing without JavaScript, the 2 MB Googlebot limit, back-button hijacking as a forced priority-1 finding), an optional Playwright rendered pass, and GSC cannibalization + content-decay findings from `sa-trends`.
3. **`--fix` mode never fabricates content.** Every allowlist-eligible fix inserts a placeholder + TODO comment (missing viewport meta, canonical scaffold, robots.txt template, sitemap.xml stub, OG/Twitter Card templates, JSON-LD scaffolds with required-field placeholders, llms.txt scaffold). Titles, descriptions, alt text, JSON-LD values — these require human judgment and route to `--plan` instead. Per-finding diff gate; summary surfaces the TODO markers needing real values.

**Decomposition:** Three parallel Sonnet subagents by default — `seo-technical` (crawlability, canonicals, mobile, hreflang, redirect config, perf signals, **sitemap URL health**), `seo-content` (titles, metas, headings, alt text, OG/Twitter Cards, internal linking), `geo-generative` (JSON-LD coverage, schema validation, llms.txt, E-E-A-T, semantic content patterns, AI-bot crawl access). **Plus a 4th `seo-gsc-insights` subagent when `config.yaml.site_url` is set and ADC is authenticated** (12 info-only sub-dims covering page-indexing reasons via URL Inspection clusters, CTR opportunities, position-band query opportunities, traffic orphans).

**Rubric:** 5 weighted dimensions summing to 100 (Technical SEO 25 / On-Page SEO 25 / Structured Data 20 / Generative Engine 20 / Performance 10). Fetched best practices may tune weights ±5 per dimension per run; sum delta always 0. Score breakdown by dimension + sub-dimension shown in the report. **GSC findings carry `score_impact: 0`** — orchestrator enforces this at consolidation. The score stays purely heuristic so `docs/seo-history.md` is comparable across runs whether GSC API is configured or not.

**GSC mode (opt-in, API-based):** single setup, two endpoints, binary activation:

1. Install gcloud SDK and run `gcloud auth application-default login --scopes=https://www.googleapis.com/auth/webmasters.readonly,https://www.googleapis.com/auth/cloud-platform`
2. Create `.seo-data/gsc/config.yaml` with `site_url: sc-domain:example.com` (or your URL-prefix property)
3. Re-run `/bx:seo`. Step 1.6 dispatches 3 parallel `curl searchanalytics.query` calls (queries digest + pages digest + url_impressions_map) followed by up to 100 parallel `curl urlInspection.index.inspect` calls (URL selection: top 80 by impressions + 20 git-changed). All within the 2,000/day per-property quota.

Mode resolution is binary: **enabled** (API reachable) or **heuristic-only** (no config, gcloud missing, ADC unauthenticated, or API probe fails — Section 1 banner fires once). The folder is auto-`.gitignore`'d on first detection (config.yaml included — non-secret but property-identifying). Setup banner is one-time + sentinel-gated. New report Section 3 surfaces indexing coverage from URL Inspection sample, top-impact GSC findings, CTR opportunities, position-band query opportunities, traffic orphans. **35-day git-history scan** annotates findings with `code_changed_since_gsc_window` when recent commits match affected paths — closes the 4-5 week GSC reporting-lag gap (recommendations no longer say "fix X" when commit abc123 already added it 18 days ago). Routing-rename + 404-cluster co-occurrence produces a `/bx:plan` bulk-redirect snippet (in `--plan` Phase 1).

**Score history:** Tracked in-repo at `docs/seo-history.md` (auto-created on first run, append-only). Each row = date + score + top-3 priorities (with `[gsc]` prefix on GSC-sourced priorities so readers see why a row's priorities shifted between runs). Delta from previous score shown in the headline when history exists. The file is git-tracked so progress is visible across machines / commits / team members.

**Output:** Single-headline score `/100` (with Δ when history present) + top-3 highest-impact opportunities (`[gsc]`-prefixed when GSC-sourced; unified rank includes traffic_weight × log10(impressions+1)). Section 1 detected-context + score breakdown. Section 2 findings per dimension. **Section 3 GSC Insights** (only when GSC mode enabled). Section 4 score-history table (when present). Section 5 next actions. Section 6 footer disclosure (sources fetched, sitemap probe results, GSC API call summary + URL Inspection budget, git-history-window status, subtotal-check arithmetic).

**Useful chain:** post-ship → `/bx:clean` (delete dead pages) → `/bx:seo` (audit what remains) → `/bx:seo --plan` → `/bx:plan` per phase. Or ambient improvement → `/bx:seo --fix` for safe scaffolds, then `/bx:seo --plan` for the rest. **Re-run after shipping major content/routing changes** → `/bx:seo` to confirm GSC has caught up (API is daily-fresh; no re-export step needed; GSC pipeline lag ~2 days).

---

### /bx:webdesign

**When:** You want to re-skin an existing web project's visual design — freshen the palette, typography, spacing, or component look — while preserving all business logic and functionality. Web projects only (rejects non-web repos). **Refactor-only (v1):** the skill restyles existing pages in place; it never raw-replaces working components, removes features, or rewrites JavaScript. Use when the codebase is functionally solid but visually dated, or when you want a full design-language refresh.

**One-time setup (per machine):**
1. Install the **Stitch MCP server** — Google's design-generation backend (follow Google's Stitch MCP install guide; adds a `stitch` MCP tool group).
2. Install the **`stitch-skills` plugin** inside Claude Code — provides Stitch-aware slash commands used internally by this skill.

Once installed, no further setup is needed across sessions.

**Usage:**
```bash
/bx:webdesign                  # Auto-detects current phase from .webdesign/state.json and continues
                                # (run it repeatedly — it advances through all 3 phases automatically)
/bx:webdesign status           # Print current phase + per-page progress table; take no action
/bx:webdesign page <name>      # Re-run/force a single page in Phase 3 (e.g. retry a failed page)
/bx:webdesign --force-setup    # Re-show the one-time Stitch setup banner; always stops after banner
```

The skill **auto-advances through phases and is fully resumable** — there is no flag to run a specific phase in isolation. Run `/bx:webdesign` repeatedly to move forward; it picks up exactly where it left off.

**Three resumable phases:**
1. **Extract & Stage** — Inventories the existing visual layer: color palette, typography scale, spacing tokens, component list. Creates `.webdesign/state.json`, per-page briefs under `.webdesign/briefs/<page>.md`, and baseline screenshots under `.webdesign/before/`.
2. **Design & Review** — Drives Google Stitch (via the Stitch MCP) to generate visual proposals based on the briefs. Presents proposals for your approval before writing any code. Nothing is changed until you approve. Ends with `phase = review_pending` so designs are **never auto-injected** without your visual review.
3. **Inject & Verify** — Restyles each page's markup and classes in place to match the new design, while preserving every handler, API call, route, piece of state, and the real content/assets — Stitch's placeholder text/images are discarded; only its visual design is adopted. Verifies each page with build/typecheck/test + Playwright behavior check before committing it. A failed page is rolled back and skipped (retry later with `page <name>`).

**Branch discipline:** always works on a dedicated `webdesign/<date>` branch (e.g. `webdesign/2026-06-06`), created automatically at Phase 1. The main branch is never touched until you merge manually after a full review. This makes the re-skin reversible at any point.

**Design guardrails:**
- **Web projects + refactor only.** Non-web repos and greenfield projects exit cleanly.
- **Restyle in place, never raw-replace.** Every page is restyled by adopting Stitch's class list, spacing, typography, and color tokens into the existing markup — logic, handlers, routes, state variables, real copy, and existing assets are all preserved. Stitch placeholder text and stock images are discarded.
- **No auto-injection of unreviewed designs.** Phase 2 always ends with `phase = review_pending` and stops; Phase 3 only starts after your explicit approval.
- **All commits on the `webdesign/<date>` branch.** No commits to `main` or any other branch.
- **Per-page verification before commit.** Each page passes build/typecheck/test + Playwright behavior check (asserting the brief's "Functionality to PRESERVE" list) + before/after screenshots before its commit lands. A failing page is rolled back and skipped.

**Output:** Phase 1 → `.webdesign/state.json` + per-page briefs + before-screenshots. Phase 2 → Stitch proposal(s) presented for approval. Phase 3 → per-page verified commits + final report (verified / manual / failed counts).

**Useful chain:** `/bx:seo` (confirm indexability) → `/bx:webdesign` (visual refresh) → `/bx:review` (check the styling diff before merge).

---

### /bx:health

**When:** You have time and want to do *something*, but you're not sure which of the other skills to reach for. Read-only routing call — never invokes anything.

**Usage:**
```bash
/bx:health
```

No flags. No arguments. Always read-only.

**What it inspects (single parallel turn):**
- `git status --porcelain` — uncommitted file count
- `git log --oneline -10` and `git log -1 --format=%cr` — recent activity
- `git rev-parse --abbrev-ref HEAD` and ahead/behind counts
- `gh pr view` — open PR for current branch (if any)
- `CLAUDE.md` — `Current Status`, `In Progress`, `Next Steps`, `Last Updated`

**State buckets it routes between:**

| Bucket | Signal | Recommended starting skill |
|---|---|---|
| **A. Pre-commit cleanup** | Uncommitted changes on a feature branch | `/code-review` → `/bx:review` |
| **B. Pre-merge verification** | Clean tree, open PR | `/bx:review --security` |
| **C. Post-ship audit** | Clean tree on main, recent ship | `/bx:clean` |
| **D. Orient + audit** | Long since last commit, or no `CLAUDE.md` | `/bx:resume deep` |
| **E. Ambient improvement** | Clean tree, no urgent task | `/bx:arch` |

**Output:** ~10-line report — state summary, bucket name, recommended flow, one alternative flow with a "use this if…" qualifier, optional notes (≤2 bullets).

**What it never does:** invoke skills, edit files, hydrate tasks, run tests, or generate a plan. It is a 30-second routing call before you commit to a flow.

---

### /bx:evolve

**When:** After Anthropic ships a notable Claude Code release, or monthly — keeps the bx plugin aligned with upstream changes. **Run in the claude-config repo** (this skill is claude-config maintenance, not a target-repo code-health pass).

**Usage:**
```bash
/bx:evolve                 # Research upstream changes since watermark → report with citations
/bx:evolve --fix           # Apply approved findings behind per-finding diff gates
/bx:evolve --full          # Ignore the watermark — from-scratch audit (the S33 treatment)
/bx:evolve --no-community  # Skip the discovery search for unpinned official pages
```

**Flow:**
1. Reads `docs/upstream/state.json` for the committed watermark date.
2. Dispatches up to three parallel Sonnet subagents (`upstream-changelog`, `upstream-docs`, `upstream-community`) to research Anthropic changes since the watermark — skipping any lane whose watermark already equals its head, and sending the docs lane only the pages whose content hash changed.
3. Gates each finding against the bx plugin's capability inventory — surfaces gaps, not noise.
4. Renders a cited report of actionable findings (new features to adopt, deprecated patterns to retire, docs drift to fix).
5. `--fix` walks you through each finding with a per-finding diff preview before applying.
6. Updates the watermark in `docs/upstream/state.json` on completion.

**Output:** Cited findings report (new capabilities / deprecated patterns / doc drift) → recommended actions → watermark update.

**Cadence:** Run after any Anthropic Claude Code release that looks non-trivial, or monthly at minimum. Pair with `/bx:save` afterward to record what was applied.

---

## Workflow Scenarios

### Scenario 1: Starting a New Project

```bash
# 1. Create project folder
mkdir ~/projects/new-project
cd ~/projects/new-project
git init

# 2. Create initial docs
# (manually create README.md with basic description)

# 3. Launch Claude
claude

# 4. Generate full documentation
/bx:save

# 5. Plan the first feature
/bx:plan

# 6. Build it!

# 7. End session
/bx:save
```

---

### Scenario 2: Continuing Existing Project

```bash
# 1. Navigate & launch
cd ~/projects/existing-project
claude update
claude

# 2. Get context
/bx:resume

# 3. Continue recommended task (or pick your own)

# 4. Periodic code review (quick built-in or /bx:review for thorough)
/code-review [files you modified]

# 5. End session
/bx:save
```

---

### Scenario 3: Adding a Feature to Existing Project

```bash
# 1. Start session
/bx:resume

# 2. Add feature to PRD
"Add a new feature section to the PRD: [Feature Name]
- Purpose: [what it does]
- Requirements: [key requirements]
- Integration: [what it touches]"

# 3. Plan the feature
/bx:plan docs/[project]-prd.md

# 4. Build it

# 5. Review before committing (quick built-in or /bx:review for thorough)
/code-review [new files]

# 6. End session
/bx:save
```

---

### Scenario 4: Maintenance / Tech Debt Session

```bash
# 1. Start session
/bx:resume

# 2. Find cleanup opportunities
/bx:clean

# 3. Review and fix issues

# 4. Verify changes (quick built-in or /bx:review for thorough)
/code-review [modified files]

# 5. End session
/bx:save
```

---

### Scenario 5: First Time in an Unfamiliar Repo / Architecture Health Check

```bash
# 1. Start session
/bx:resume

# 2. Strip the easy stuff first (dead code is noise for architecture review)
/bx:clean

# 3. Repo-wide architecture audit
/bx:arch

# 4. Repo-wide test suite audit (if the project has tests)
/bx:tests

# 5. Convert top architecture findings into a phased refactor brief
/bx:arch --plan

# 6. Drop each phase into a fresh /bx:plan session as you tackle it
#    (the brief is self-contained — paste and go)

# 7. End session
/bx:save
```

For mechanical refactors only (single-file, non-API-breaking) you can skip step 5 and run `/bx:arch --fix` directly — it gates per finding with a diff preview. Anything cross-file or API-touching gets auto-routed to `--plan` regardless. Similarly, `/bx:tests --fix` walks T01 (assertion-free) deletions with per-finding diff preview.

### Scenario 6: Not Sure Which Skill to Run

When you have time but no clear plan — uncommitted changes you might commit, a recently-shipped repo you might audit, or a stale repo you haven't touched in weeks — start with the routing advisor:

```bash
/bx:health
```

It reads `git status`, the current branch, recent commits, `CLAUDE.md` `In Progress` / `Next Steps`, and any open PR (via `gh`). Then it classifies the state into one of five buckets and prints a short report:

```
State:    7 uncommitted files · feature/auth · 2h since last commit
Branch:   feature/auth (3 ahead of main, 0 behind)
Context:  CLAUDE.md In Progress = "session refresh flow"
PR:       no open PR

Bucket:   A — Pre-commit cleanup

Recommended flow:
  /code-review → /bx:review → /bx:review --verify → commit → /bx:save

Alternative: if this touches auth/payments/migrations
  /code-review → /bx:review --security → /bx:review --verify → commit → push → /code-review ultra <PR#> → merge → /bx:save
```

The buckets cover: pre-commit cleanup, pre-merge verification, post-ship audit, orient + audit (unfamiliar repo), and ambient improvement. **The advisor never invokes anything** — read the flow, then run it yourself.

It's useful when you'd otherwise stare at the prompt for 30 seconds wondering whether to reach for `/code-review`, `/bx:review`, `/bx:clean`, or `/bx:arch`.

---

### Scenario 7: Two Sessions on One Repo

```bash
# 1. In either session
/bx:parallel
# Each other session is asked once, in its own window - answer yes there.
# Each gets its own worktree/branch; peers can message each other.

# 2. Work normally in each session
/bx:save              # saves on the session's branch, then lands onto main under the lock
/bx:save --no-land    # save only; land later with /bx:parallel land

# 3. When done
/bx:parallel status   # who is in, who holds the lock, which worktrees are safe to remove
/bx:parallel off
```

If a save stops with "saved on branch, not landed", the message names the cause:

- **lock held** by a peer's land (under `--silent`, after 2 minutes of retries): run `/bx:save` again once it is done.
- **main is checked out** in another folder: free it there (the save offers `git switch --detach` when no member works in that folder), then run `/bx:save` again. The save checks this before it writes the docs or the version, so only your code commit is on the branch.
- **not a fast-forward** (`main` moved after the catch-up): run `/bx:save` again; it catches up first.

In the rare case `main` is taken or moves after the save's check, the docs are already committed: the stop message says whether to land with `/bx:parallel land` or, when the docs commit carries a version bump, to drop it and save again.
- **lock lost** (a peer broke it as dead, or a user force-released it): commit or undo the uncommitted edits the message names, then run `/bx:save` again.

After `/bx:save --no-land`, expect the later land to conflict on `CLAUDE.md` and `docs/STATUS.md`: the `--no-land` docs commit rewrote their `Last Updated` lines, and any save a peer lands in the meantime edits the same lines. When the conflict names only docs files, drop this branch's `docs: S<n> save (parallel)` commit (`git rebase --onto <sha>^ <sha>`) and run `/bx:save` to write the docs again on top of `main` and land.

---

## Documentation Structure

Every project should have:

```
project/
├── README.md                  # Public overview, setup guide
├── CLAUDE.md                  # Always-loaded instructions (schema v2: overview, decisions, blockers)
└── docs/
    ├── STATUS.md              # Session state — read on demand by /bx:resume (auto-managed)
    ├── [project]-prd.md       # Full specifications
    ├── session-history.md     # Archived sessions (auto-managed by /bx:save)
    └── [other docs].md        # Supporting documentation
```

Additionally, Claude Code maintains auto-memory at:
```
~/.claude/projects/<project-path>/memory/
├── MEMORY.md                  # Stable project facts (auto-synced by /bx:save)
└── [topic].md                 # Detailed topic notes (optional)
```

| File | Purpose | Updated |
|------|---------|---------|
| **README.md** | Quick start, public docs | When features ship |
| **CLAUDE.md** | Always-loaded AI instructions (overview, decisions, blockers) | When instructions change |
| **docs/STATUS.md** | Session state (status, in progress, next steps, last session) | Every session by `/bx:save` |
| **docs/*.md** | Detailed specs, PRD | When requirements change |
| **docs/session-history.md** | Archived session logs (one-liners past the 5 newest) | Automatically by `/bx:save` |
| **auto-memory MEMORY.md** | Claude's own corrections and learnings | When Claude learns something non-derivable |

---

## Tips & Best Practices

### Do's

- Always start with `/bx:resume`
- Always end with `/bx:save`
- Plan features before building (`/bx:plan`)
- Review code before committing (`/code-review` quick or `/bx:review` thorough)
- Keep CLAUDE.md updated - it's your project memory
- Commit frequently with descriptive messages

### Don'ts

- Don't skip `/bx:resume` - context matters
- Don't forget `/bx:save` - you'll lose session context
- Don't start coding without planning complex features
- Don't let CLAUDE.md get stale
- Don't ignore code review suggestions

### Recurring tasks: `/loop`

Claude Code ships a built-in `/loop` skill for running a prompt or slash command on a recurring interval within the current session. Handy for polling a long-running process or running a periodic sanity check without manually re-triggering.

```bash
/loop 5m /bx:clean --dry-run   # dry-run cleanup every 5 minutes
/loop 2m "check deploy status"     # poll a deploy every 2 minutes
/loop /bx:review                 # omit interval — model self-paces
```

Two important caveats: `/loop` is **session-scoped** — it dies when the Claude Code session closes — and recurring jobs run for **up to 30 days** (7 before v2.1.330) while the session stays open; Claude says when they end. Don't use it as a replacement for a real cron job or scheduled remote agent (see `/schedule` for persistent scheduling).

**Partially confirmed caveat — smoke-test `/loop` before relying on it.** Ten of the twelve `bx` skills set `disable-model-invocation: true` (`/bx:plan` and `/bx:save` are model-invocable, so Claude can run them itself). Anthropic's code-review docs now state this outright for scheduled tasks: "`/code-review` is marked `disable-model-invocation`, so if you set it as a scheduled task's prompt, Claude reads it as plain text instead of running the review" — for `/schedule`-style scheduled tasks this is documented behavior, not speculation. Whether `/loop` (session-scoped, a different mechanism) shares it is still unverified — but if `/loop /bx:review` or `/loop /bx:clean --dry-run` appears to do nothing, that flag is the first thing to check. Since v2.1.325 there is a second cause: `/loop` and scheduled tasks ask before running a skill that declares `allowed-tools` or hooks, which every `bx` skill does. An unattended loop stops at that prompt unless `Skill(<name>)` for the skill is in `permissions.allow`.

**Do not build a custom `/loop` skill in this repo.** The built-in already covers this use case; re-implementing it in the `bx` plugin would be waste.

### Reducing permission prompts: `/fewer-permission-prompts`

When a bx skill triggers unexpected permission prompts (an `allowed-tools` list missing a command — the recurring S42/S45 lesson), the built-in `/fewer-permission-prompts` skill is the first diagnostic: it scans your session transcripts for common read-only Bash and MCP tool calls and adds a prioritized allowlist to the project's `.claude/settings.json`. Fix the skill's `allowed-tools` for the long term; use the generated allowlist to stop the prompts immediately and on machines where the plugin update hasn't landed yet.

### Guarding subagent model routing: `Agent(model:…)` deny rules

All 19 bx agents pin `model: sonnet` in frontmatter, but a misdispatch can still spawn one on Opus (the S43 bug). Claude Code 2.1.178 added `Tool(param:value)` permission syntax, so a deny rule in `.claude/settings.json` is a partial permission-layer backstop on top of the frontmatter:

```json
"deny": ["Agent(model:opus)", "Agent(model:haiku)"]
```

**Know its limit before relying on it.** Parameter rules only match a parameter the caller actually sends — per the permissions docs, "a parameter the model omits is never matched." The S43 bug was a *generic* subagent dispatched with no `model` param at all, inheriting the orchestrator's Opus; a deny rule would **not** have fired on it. It catches an explicit `model: opus` misdispatch, not an omitted-model inherit. Two further caveats: the value is compared against the literal input before normalization (the alias `opus` matches, a full model ID does not), and parameter rules work in `deny`/`ask` only, never `allow`. The durable guard remains the frontmatter `model:` line plus dispatching agents by name.

---

## New Machine Setup

See [README.md](README.md#setup-on-a-new-machine) for clone, plugin-install, and sync instructions.

---

## Keyboard Shortcuts & Tips

```bash
# Quick navigation
cd ~/projects && ls              # See all projects
cd ~/projects/[tab]              # Tab completion

# Git shortcuts
git status                       # What's changed
git diff                         # See changes
git log --oneline -5             # Recent commits

# Claude
claude update                    # Check for updates
claude                           # Launch
Ctrl+C                           # Exit Claude
```

---

## Troubleshooting

| Issue | Solution |
|-------|----------|
| Claude doesn't know project context | Run `/bx:resume` first |
| Lost track of what was done | Check `docs/STATUS.md` (last session) or `docs/session-history.md` for older sessions |
| Starting fresh on old project | Run `/bx:save` to rebuild context |
| Too many questions in `/bx:plan` | Say "let's skip that" or "good enough" |
| `/bx:clean` too aggressive | Only delete "Safe to Delete" items, or avoid `--aggressive` flag |
| `/bx:review` reviewing too much | Use `--staged` or specify files instead of running with no args |
| Auto-memory out of date | Run `/bx:save` — it syncs stable facts automatically |
| Docs growing too big | `/bx:save --full` rolls up old sessions/decisions, shrinks oversized sections, and rotates >100k history archives into `docs/archive/` volumes |

---

## My Custom Commands Location

Commands live in the `bx/` plugin directory of the repo:
```
~/Development/projects/claude-config/
├── bx/                      # The installable plugin
│   ├── .claude-plugin/plugin.json   # Manifest (semver = update cache key)
│   ├── agents/              # 20 subagents → bx:<agent>
│   ├── hooks/ + scripts/    # SessionStart orientation hook
│   └── skills/              # 12 skills → /bx:<name> (each: SKILL.md + references/)
├── .claude/scripts/         # cc launchers (start-claude.{sh,ps1}) — not plugin components
├── Workflow.md              # This file
└── README.md                # Full repository layout lives here
```

GitHub repo: `burak-maxitech/claude-config` (public)

Installed as the `bx` plugin via the `burak-tools` marketplace (`/plugin install bx@burak-tools`). Skills invoke as `/bx:<name>`.

---

## Version History

| Date | Changes |
|------|---------|
| Jan 2025 | Initial workflow created |
| | Added three-file documentation system (README, CLAUDE.md, docs/) |
| | Merged bx:plan and bx:plan-addon commands |
| | Integrated code-review and bx:clean |
| | Set up GitHub sync across machines |
| Feb 2026 | Optimized all commands for Claude Opus 4.6 capabilities |
| | `/bx:resume` — parallel doc reads, parallel git scans, auto-memory awareness, task hydration |
| | `/bx:save` — task list drain, session history archiving, auto-memory sync |
| | `/bx:plan` — parallel context loading, Plan Mode integration, task hydration from plan |
| | `/code-review` — git-aware diffing (uncommitted/staged/PR/last-commit), convention detection, enforced file:line refs |
| | `/bx:clean` — parallel subagent scanning, summary dashboard, Quick Wins, scope filters (--code/--deps/--css/--aggressive) |
| | Added `docs/session-history.md` auto-archiving across all commands |
| | Added auto-memory integration across all commands |
| | Added TaskCreate/TaskUpdate live task tracking across workflow |
| Mar 2026 | Added startup scripts (`start-claude.sh`, `start-claude.ps1`) to automate session startup |
| | Replaced manual 8-step startup with single-command script (5 automated steps); shows tip to run `/bx:resume` |
| Apr 2026 | Aligned with Opus 4.7 release (CC 2.1.111): added `effort: high` frontmatter to `/code-review` and `/bx:plan` for stronger reasoning on review/synthesis work |
| | Documented when to reach for built-in `/code-review ultra` (high-risk pre-merge) vs custom `/code-review` (daily driver) in README |
| Aug 2026 | **`/bx:arch` review depth v2 + five first-run dogfoods** (bx v2.3.0–v2.8.0): catalog 23 → 54 entries adding OO/SOLID (`D`), concurrency (`C`), error safety (`E`) and scalability (`X`); cognitive complexity measured alongside cyclomatic; fifth scanner `arch-robustness`; calibrated finding contract (`finding-rubrics.md`); report opens with the top 3 architectural themes. Dogfooded end-to-end for the first time — the run found four defects six blind-rehearsal waves could not, because rehearsals feed scanners synthetic findings. `/bx:evolve`'s first full run likewise exposed a missing filter branch, and `claude plugin validate --strict` joined `/bx:save` Part 8, closing the S37 install-smoke-test leftover. `/bx:tests` then halted at Step 0 having resolved the repo's stack from a planted eval fixture — fixed by a shared `scan-exclusions.md` owner that both `/bx:arch` and `/bx:tests` read (governing stack *detection*, not just file scope), plus blast-radius severity and three-state `coverage_negatives`. Every skill run for the first time produced defects; none were findable by review. |
| Aug 2026 | **Doc schema v2** (bx v2.0.0–v2.1.0): CLAUDE.md keeps always-loaded instructions; session state moves to `docs/STATUS.md` (read on demand); `## Architecture Summary` → `docs/architecture.md`. `/bx:save` gained MIGRATE mode (consented one-time migration, verified by `assert-doc-schema.sh`), the `doc-migrator` subagent (19th agent), archive-read scalability fixes (no path grows with project age), and Part 7.7 archive rotation (>100k history archives rotate byte-verbatim into `docs/archive/` volumes). `/bx:resume` reads both layouts and never re-reads the auto-loaded CLAUDE.md. |
| May 2026 | New `/bx:arch` skill — repo-wide complexity + refactor + perf + over-engineering audit, distinct from diff-scoped reviewers. Three guardrails: catalog-driven complexity-reducing refactors (not GoF pattern-mongering), reads intended architecture from CLAUDE.md/ADRs first, CCN delta sanity gate. **Four parallel subagents** (`arch-structure`, `arch-refactors`, `arch-performance`, `arch-simplification`). 4th dimension added mid-session after honest audit against user's three real goals (optimized / maintainable / least-code-possible) found `least-code-possible` was under-served — refactor catalog *trades* complexity, doesn't delete it. `arch-simplification` targets sub-file over-engineering: single-impl interfaces, pass-through wrappers, defensive code for impossible states, unread config, near-duplicates. Reports `lines_deletable` as top-line metric. |
| | New `/bx:health` skill — read-only routing advisor. Reads `git status`, branch, recent commits, `CLAUDE.md` `In Progress`/`Next Steps`, open PR; classifies repo state into one of five buckets (pre-commit cleanup / pre-merge verification / post-ship audit / orient + audit / ambient improvement); prints a ~10-line report with one recommended skill flow + one alternative. Never invokes anything, never edits files. Solves "I have time but I'm not sure which skill to reach for next." |
| | New `/bx:tests` skill — repo-wide test suite audit. Closes the biggest code-health gap surfaced in Session 23's audit (existing skills only covered diff-scoped or artifact-level test concerns). Three parallel Sonnet subagents (`test-coverage` / `test-quality` / `test-economics`). T01-T05 smell catalog. **Twin headline metric** so both directions (missing coverage on critical paths + wasteful/redundant tests) are equally visible. `--fix` restricted to T01 (assertion-free — provably safe deletion); everything else routes to `--plan`. `--coverage` opt-in for reading existing coverage reports (jest/vitest/pytest-cov/cargo-tarpaulin/go cover); never auto-invokes the tool. Defers entirely to `cleanup-styles-tests` §7 for orphans / >3mo skips / unused helpers / stale snapshots — non-overlap is deliberate. |
| | New `/bx:seo` skill — repo-wide SEO + Generative Engine Optimization audit for web projects (rejects non-web silently). Three parallel Sonnet subagents (`seo-technical` / `seo-content` / `geo-generative`). **Fetches current best practices fresh every run** via WebSearch + WebFetch (4 source categories: Google Search Central + web.dev / Schema.org + JSON-LD / GEO sources + llms.txt spec / third-party authority blogs) — SEO/GEO evolves fast; embedded static guidance ages instantly. **Probes sitemap URLs for HTTP health** (4xx/5xx/redirect-chains/slow-responses; orchestrator-only HTTP, 100-URL cap, 8-point score-impact cap so a fully broken sitemap can't zero out Technical SEO). Single headline: score `/100` + top-3 opportunities + delta vs previous run when `docs/seo-history.md` exists. **`--fix` strict allowlist never fabricates content** — only inserts placeholders + TODO comments for the 11 eligible patterns (viewport, canonical, robots.txt, sitemap.xml stub, OG/Twitter scaffolds, JSON-LD scaffolds, llms.txt, decorative alt="", img dimensions from context, lazy-loading). `--url <deployed-url>` adds live HTML diff for SSR/runtime-rendered issues. Rubric: Technical SEO 25 / On-Page 25 / Structured Data 20 / Generative Engine 20 / Performance 10, with ±5-per-dim weight tuning from the fetched brief. |
| | **`/bx:seo` v2: Google Search Console CSV ingestion + git-history awareness** (subagents 13→14). Closes the gap surfaced by dogfooding v1 — static signals can't tell which pages get impressions, which queries rank at position 5-20, or which pages Google crawled-but-didn't-index. User exports CSVs from GSC and drops them in `.seo-data/gsc/{performance,indexing}/` (auto-gitignored on first detection). Skill ingests 13 canonical CSVs (queries, pages, indexing summary + all 9 per-reason indexing CSVs), emits 12 sub-dim info-only findings via new `seo-gsc-insights` 4th parallel subagent. **Score stays /100 purely heuristic** (`score_impact:0` enforced agent-side and orchestrator-side — single point of enforcement) so `docs/seo-history.md` is comparable across runs whether CSVs present or not. **35-day git-history scan** (universal patterns + stack-specific overlays for 17 frameworks) annotates findings with `code_changed_since_gsc_window: true` when recent commits match affected paths — closes the 4-5 week GSC reporting-lag (recommendations no longer say "fix X" when commit abc123 already added it 18 days ago). **Routing-rename + 404-cluster co-occurrence** produces a `/bx:plan` bulk-redirect snippet (in `--plan` Phase 1, renamed from "Broken URL Triage" to "Indexing & Crawl Hygiene"). New report Section 3 "GSC Insights". Headline top-3 reranks by `traffic_weight × certainty × effective_impact / effort_weight` (heuristic + GSC findings ranked together). Sentinel-gated one-time setup banner when no CSVs present. Auto-generated `.seo-data/gsc/README.md` walks user through GSC export paths. Freshness policy: warn >30 days, never block. |
| | **`/bx:seo` v3 (superseded — 3-path hybrid; BigQuery + CSV + heuristic) → simplified same session to v3.x API-only.** v3 shipped a 4-state matrix mixing BigQuery Bulk Data Export (Performance) + CSV exports (Page Indexing — CSV-only by Google product limit) + heuristic fallback. Same-session honest assessment found the skill had become "the most complicated skill of this repo" (user's framing) with marginal value: BigQuery only covered Performance, the more valuable Indexing + Experience signals lived elsewhere. Simplification cut BQ + CSV paths entirely; allowed-tools dropped `Bash(bq:*)`. See follow-up row for the surviving design. |
| | **`/bx:seo` v3.x: Search Console API as canonical, single-path GSC integration** (subagent count unchanged, allowed-tools += `Bash(gcloud:*), Bash(curl:*)`). Single auth (gcloud ADC with `webmasters.readonly` scope) + single config key (`site_url:` in `.seo-data/gsc/config.yaml`) + two API endpoints (`searchanalytics.query` for Performance + `urlInspection.index.inspect` for per-URL Indexing) covers both signals through one interface. Binary mode: API-enabled or heuristic-only. URL Inspection selection algorithm picks 100 URLs/run (top 80 by impressions from Q3's `url_impressions_map` + 20 git-changed paths resolved via `page_type_map`) — well under the 2,000/day per-property quota. `coverageState` + `pageFetchState` joint lookup table maps API responses to the existing 9-reason cluster catalog (sub-dims 2-9 preserved); Performance Q1/Q2 feed sub-dims 10-12. 3 reference files: `gsc-api-schema.md` (3 endpoints + auth + quota + enums), `gsc-api-queries.md` (3 parametrized curl templates + URL selection + lookup table), `gsc-ingestion.md` (digest contract + 12 sub-dim finding catalog, simplified to API-only). Setup walkthrough: `gcloud auth application-default login --scopes=...,...` + `set-quota-project` + `config.yaml.site_url`. Active probe via `GET /webmasters/v3/sites` catches scope/permission issues upfront. No silent fallback when API configured + fails — print error, skip signal, never block. Net: 12 reference files → 9 (3 BigQuery files deleted); SKILL.md ~350 lines simpler; setup banner collapsed from 3 paths to 1. Score `/100` stays purely heuristic via `score_impact:0` invariant. |

---

*Last updated: August 2026*
