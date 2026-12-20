# Claude Config

**Burak's personal Claude Code toolkit**, packaged as the **`bx` plugin** — 12 custom skills, 20 subagents, cross-platform startup scripts, and a workflow guide, installed from this repo's own `burak-tools` marketplace.

The plugin bundles a full engineering workflow into namespaced `/bx:*` slash commands:

- **Session continuity** — `/bx:resume` (get up to speed) and `/bx:save` (save progress + docs) bookend each working session.
- **Code review & audits** — `/bx:review` (senior-engineer review), `/bx:arch` (architecture), `/bx:tests` (test suite), `/bx:clean` (dead code & cruft).
- **Web** — `/bx:seo` (SEO + GEO audit) and `/bx:webdesign` (visual re-skin via Google Stitch).
- **Planning & meta** — `/bx:plan` (feature interview), `/bx:health` (routing advisor), `/bx:evolve` (keeps the toolkit current with Anthropic releases).

**Install once and every `/bx:*` command works in all your Claude Code sessions, on any repo** — see [Setup](#setup-on-a-new-machine). Joining a team that already uses `bx`? You only need Step 1.

## Setup on a New Machine

> **Joining a team that uses `bx`? You only need Step 1.** The repo is public, so there's no GitHub access grant to request — run the three commands below in Claude Code and every `/bx:*` skill is available in all sessions, on any repo, with no local clone. Steps 2–3 (clone + `cc` launcher) are only for people who want to *edit* the skills or use the project picker.

The toolkit is a Claude Code **plugin** (`bx`) installed from this repo's GitHub marketplace — no symlinks, cross-platform, skills namespaced `/bx:<name>`. The optional `cc` launcher (numbered project picker → plugin refresh → launch) lives *inside* the repo, so **clone the repo if you want `cc`** (steps 2–3).

### 1. Install the plugin (required)

Inside Claude Code:

```
/plugin marketplace add burak-maxitech/claude-config
/plugin install bx@burak-tools
/bx:health      # verify — should list every /bx:* skill
```

The repo is **public**, so the marketplace clones with no auth or access grant — anyone with these commands gets every `/bx:*` skill in all sessions, no local clone needed. (If it's ever switched back to private, the same commands still work for anyone with read access — the marketplace clones using your existing GitHub auth, same as `git push`.)

### 2. Clone the repo (only if you want the `cc` launcher or to edit skills)

```bash
# Mac/Linux
git clone https://github.com/burak-maxitech/claude-config.git ~/Development/projects/claude-config
```

```powershell
# Windows
git clone https://github.com/burak-maxitech/claude-config.git C:\Development\projects\claude-config
```

### 3. Add the `cc` launcher alias

```bash
# Mac/Linux — run once, then: source ~/.zshrc
chmod +x ~/Development/projects/claude-config/.claude/scripts/start-claude.sh
echo 'alias cc="~/Development/projects/claude-config/.claude/scripts/start-claude.sh"' >> ~/.zshrc
```

```powershell
# Windows — run once, then restart PowerShell
Unblock-File "C:\Development\projects\claude-config\.claude\scripts\start-claude.ps1"
Add-Content $PROFILE 'function cc { & "C:\Development\projects\claude-config\.claude\scripts\start-claude.ps1" @args }'
```

The Windows launcher runs on both PowerShell 7 (`pwsh`) and the built-in Windows PowerShell 5.1.

For a Linux container on a NAS with projects mounted at `/workspace`, clone this
repo at `/workspace/claude-config` and add the following alias to the container
user's `~/.bashrc`:

```bash
alias cc='CC_GIT_ONLY=1 CC_GIT_FF_ONLY=1 bash /workspace/claude-config/.claude/scripts/start-claude.sh'
```

The Bash launcher defaults to the directory containing the `claude-config`
checkout; set `CC_PROJECTS_ROOT` to override it. `CC_GIT_ONLY=1` limits the
picker to Git projects, and `CC_GIT_FF_ONLY=1` prevents automatic merge commits
while syncing them. Both options are off by default. The launcher uses `claude
update` for native installations and checks/updates the active npm-global
Claude Code package through npm instead. Configure npm's global prefix to a
user-writable, persistent directory in a container (e.g. `npm config set prefix
"$HOME/.local"` with `$HOME/.local/bin` on `PATH`). No local script copy is needed.

Then start any session with:

```bash
cc               # numbered picker — "Which project do you want to work on today?"
cc my-project    # launch a project directly
```

`cc` refreshes the `bx` plugin from the marketplace, opens (and pulls) your chosen project, checks for Claude Code updates, and launches Claude Code.

Each session is launched **named after the project and color-coded**, so parallel sessions stay distinguishable: the project name shows on the prompt bar, in the `/resume` picker, and in the terminal tab title, and the prompt bar takes a per-project color. Colors are assigned automatically on a project's first launch and remembered in `~/.claude/cc-session-colors` (a plain `name=color` file — delete it to reshuffle every project). `/color` supports eight colors, so past eight projects colors start repeating; the name is what stays unique.

**Parallel sessions.** Names keep sessions apart on screen; `/bx:parallel` keeps them apart on disk. Run it once in any one session when you want two or more on the same repo: each peer is asked once, in its own session, and a relayed approval is never acted on. Every session gets its own worktree (under `.claude/worktrees/`, ignored through `.git/info/exclude`) or branch, and `/bx:save` ends with a locked land onto `main`. The lock frees itself when its owner leaves or after 900 s without a refresh.

### Updating to the latest version

**Everyone** — to pull the latest skills after they change, run inside Claude Code:

```
/plugin marketplace update burak-tools    # inside Claude Code — refreshes the marketplace clone
```

```bash
claude plugin update bx                   # from a shell — `update` has no /plugin session form
```

then `/reload-plugins` inside Claude Code (or `/reload-skills` when only SKILL.md files changed; hooks, agents and `.mcp.json` need the full reload).

Updates are on-demand; the plugin is explicitly versioned (semver in `bx/.claude-plugin/plugin.json`, history in [`CHANGELOG.md`](CHANGELOG.md)), and the `version` field is the update cache key — `claude plugin update bx` installs a new version whenever it has been bumped, and a pushed commit that doesn't bump it is not offered as an update. Typing `/plugin update bx` inside a session does nothing useful: an unrecognized word after `/plugin` just opens the Discover tab. (If you use the `cc` launcher, it runs this refresh automatically on every launch — so you can skip these commands.) Claude Code 2.1.216 made skills and commands edited *during* a session appear in the slash menu without a restart — but that covers in-place edits to files already loaded, not pulling a new commit from the marketplace, so the commands above are still how you pick up someone else's changes.

**Contributors only** — if you edited skills in a local clone: bump `version` in `bx/.claude-plugin/plugin.json` and add a [`CHANGELOG.md`](CHANGELOG.md) entry (the version is the update cache key — pushing without a bump means `claude plugin update` reports "already at the latest version" and nobody receives the change; `/bx:save`'s commit step does the bump for you, and since v2.6.0 also runs `claude plugin validate ./bx --strict --json` at the same checkpoint so a manifest or frontmatter problem surfaces before the push rather than at install time), then `git commit` → `git push` and run the commands above to pick up your own change.

<details>
<summary><strong>Migrating an existing machine from the old symlink setup</strong> — click to expand. <em>Only relevant if you used this repo before it became a plugin (you have <code>~/.claude/skills</code> symlinked into a clone). New teammates: skip this entirely.</em></summary>

<br>

If a machine already has the old symlinked skills (`~/.claude/skills` + `~/.claude/agents` pointing into this repo) **and** an existing clone, migrate **in this order** — not the fresh-machine steps above:

**1. Install the plugin** (Claude Code) — gives you `/bx:*` immediately, independent of the symlinks:

```
/plugin marketplace add burak-maxitech/claude-config
/plugin install bx@burak-tools
```

**2. Update the existing clone** (don't re-clone — `git clone` fails on a non-empty dir):

```bash
# Mac/Linux
cd ~/Development/projects/claude-config && git pull
```

```powershell
# Windows
cd C:\Development\projects\claude-config; git pull
```

`.claude/settings.local.json` is machine-local and **no longer tracked** (it's now gitignored — each machine keeps its own). On the *first* pull after this change, git removes the old tracked copy; to keep your machine's permission grants, stash first: `git stash` → `git pull` → `git stash pop` (it returns as an ignored local file and never conflicts again). Don't care about the old grants? Just let it go — Claude Code rebuilds the file as you approve permissions.

**3. Remove the now-dangling old symlinks** (`git pull` deleted their target `.claude/skills`):

```bash
# Mac/Linux — only removes if it's a symlink
[ -L ~/.claude/skills ] && rm ~/.claude/skills
[ -L ~/.claude/agents ] && rm ~/.claude/agents
```

```powershell
# Windows — robust: tolerates dangling links + removes directory symlinks cleanly
foreach ($p in "$env:USERPROFILE\.claude\skills","$env:USERPROFILE\.claude\agents") {
  $i = Get-Item $p -Force -ErrorAction SilentlyContinue
  if ($i -and $i.LinkType -eq 'SymbolicLink') { cmd /c rmdir "$p"; Write-Host "removed symlink: $p" }
}
```

**4. Restart Claude Code.** Verify with `/bx:health`; the old `/bx-*` names should be gone, leaving only the namespaced `/bx:*` skills.

</details>

## Editing the skills (contributors only)

> **Just using the `/bx:*` skills? You can ignore this section** — you never need a clone or push access. To get newer skills, see [Updating to the latest version](#updating-to-the-latest-version) above.

If you cloned the repo (Step 2) and changed a skill, publish it:
```bash
cd ~/Development/projects/claude-config   # wherever you cloned it
git add .
git commit -m "Updated [what changed]"
git push
```

On other machines, pull the latest source:
```bash
cd ~/Development/projects/claude-config
git pull
```

Then refresh your install with the two `/plugin …` commands from [Updating](#updating-to-the-latest-version).

**Version-bump guard.** A change under `bx/` that doesn't bump `version` in `bx/.claude-plugin/plugin.json` reaches no user. `/bx:save` enforces the bump at its commit checkpoint; for commits made by hand, two guards run the same check (`scripts/check-plugin-version-bump.sh`):

- **Locally, opt-in:** run `git config core.hooksPath .githooks` once per clone. A push to `main` that changes `bx/` without a bump is then blocked, with the changed files listed. `git push --no-verify` bypasses it for one push.
- **On GitHub:** the `plugin version bump` workflow runs the check on every pull request and push to `main`.

## Commands

| Command | Purpose | Format |
|---------|---------|--------|
| `/bx:resume` | Start session - get up to speed | Skill |
| `/bx:parallel` | Run several sessions on one repo without them damaging each other. Run once, in any one session: it finds the others via `ListAgents`, and each session moves into its own worktree or branch only after **its own user** says yes there. `main` then moves only through `land` (rebase + fast-forward under a lock; `/bx:save` lands automatically, `--no-land` skips it, and the version bump + CHANGELOG entry are written under that lock). Sessions message each other with `SendMessage`; `status`, `off`, `join`, `unlock --force`. Shared state lives in the git common dir, so nothing is committed on anyone's branch. | Skill |
| `/bx:plan` | Interview before building features | Skill |
| `/bx:review` | Thorough senior-engineer code review (in-session, with `--security`/`--verify`/`--fix`/`--last-commit`). Slots between built-in `/code-review` (quick) and `/code-review ultra` (cloud, pre-merge). | Skill |
| `/bx:clean` | Find dead code & cruft (parallel subagents): unused files, exports, types, assets and dirs; dead code and CSS; unused deps and lockfile drift; stale flags, dead i18n/config keys, stale tests. Adds CVE scanning with `--vulns` (runs `npm audit` / `pip-audit` / `cargo audit` / equivalents per detected stack; report-only, never auto-fixed). | Skill |
| `/bx:arch` | Repo-wide architecture audit across **six dimensions** — complexity (cyclomatic **and** cognitive), OO/SOLID design principles, catalog-cited refactors, over-engineering, **robustness** (thread safety, error safety, scalability), and performance. Opens with the **top 3 architectural themes**, not a flat list. 54 catalog entries, 5 parallel subagents, with `--plan`/`--fix`/`--map`/`--full-scan` | Skill |
| `/bx:tests` | Repo-wide test suite audit that can also **shrink** a suite — missing coverage on critical paths, wasteful tests, production code kept alive only by its tests (`life_support`), and tests that should be one table test (`consolidate`), in a single report. **Triple headline** (`Coverage gaps in critical code: X lines | Tests we can delete: Y lines | Tests we can consolidate: K merges worth doing (saves S lines; all clusters N → M)`); a symbol reached only through an unmocked caller is `indirect`, not a gap. Runs save to `<repo>/.bx/tests/<date>/` so `--plan` briefs stay resumable. Committed stdlib scripts (`skills/tests/scripts/`) measure every number; 3 parallel subagents (`test-coverage` / `test-quality` / `test-economics`) judge. T-smell catalog (T01a/T01b/T02/T03/T04/T06), with `--plan` / `--fix` (suite-verified reductions on a branch: no-op tests, test-only dead code, mechanical merges, each with a count check) / `--coverage` (opt-in report reading) / `--full-scan`. Defers to `/bx:clean` for orphaned test files / stale snapshots / >3mo skips. | Skill |
| `/bx:seo` | Repo-wide SEO + Generative Engine Optimization audit for **web projects only** (rejects non-web repos silently). **Fetches current best practices fresh every run** via WebSearch + WebFetch (4 source categories: Google Search Central+web.dev, Schema.org+JSON-LD, GEO sources, third-party authority blogs). **Discovers + probes the live sitemap** (GSC `sitemaps.list` → robots.txt → `<base>/sitemap.xml` — not a repo-local file, so framework-generated sitemaps are covered) for 4xx/5xx/redirect-chains/slow-responses (cap 100 URLs; score-impact capped at 8 points). **Optional GSC integration via Search Console API** — auth **as yourself** via gcloud ADC (`webmasters.readonly` scope; **not** a service account) + `.seo-data/gsc/config.yaml` (`site_url:` required; optional `lookback_days`, `quota_project`, `adc_credentials_path` for multi-machine, `site_base_url`/`sitemap_url`) + three endpoints (`searchanalytics.query` Performance + `urlInspection.index.inspect` per-URL Indexing + `sitemaps.list` discovery). Binary mode: API-enabled or heuristic-only fallback (see [Enabling GSC](#enabling-gsc-for-bxseo-optional) below). 35-day git-history overlap flags "may already be fixed" findings against the GSC reporting lag. **Score stays /100** (purely heuristic) so `docs/seo-history.md` is comparable across runs regardless of GSC availability. 3 parallel subagents (4 when GSC API enabled: `seo-technical` / `seo-content` / `geo-generative` / `seo-gsc-insights`). Single headline: **score /100 (Δ since last run) + top-3 highest-impact opportunities**. Score tracked over time in `docs/seo-history.md`. Flags: `--plan` / `--fix` (strict allowlist, never fabricates content — only inserts TODO placeholders) / `--url <deployed-url>` (live HTML diff). | Skill |
| `/bx:webdesign` | Re-skin an existing web project's visual design via Google Stitch (MCP), preserving functionality (refactor; web-only). Drives 3 resumable phases — Extract & Stage (palette/typography/component inventory), Design & Review (Stitch-generated proposals, user approval), Inject & Verify (restyle markup in place preserving logic + content, verify no behavior breakage). Requires one-time setup: Stitch MCP server + Google's `stitch-skills` plugin. Works on a dedicated `webdesign/<date>` branch so the main branch is never destabilized. **Refactor-only (v1):** restyles each page's markup and classes in place — never raw-replaces working components or business logic. Web projects only. | Skill |
| `/bx:evolve` | Upstream-watch audit for the **claude-config repo itself** — researches Anthropic changes (Claude Code releases, official docs, plus a discovery search for official pages not yet pinned) since a committed watermark, gates findings against the bx plugin's pinned capability inventory, and reports with citations. `--fix` applies approved findings behind per-finding diff gates. Run after Anthropic ships a notable Claude Code release, or monthly. | Skill |
| `/bx:health` | Routing advisor — looks at `git status`, branch, recent commits, `CLAUDE.md`, open PR, then suggests which skills to run in what order. **Read-only, never invokes anything.** Use when unsure where to start. | Skill |
| `/bx:save` | End session - save progress. Fast by default (task drain + CLAUDE.md/`docs/STATUS.md`/session-history update via the `save-writer` subagent + commit); `--full` adds the README/docs sync + rollups + the size budget (CLAUDE.md 12k, `docs/STATUS.md` 15k; one consent table per run) + archive rotation (>100k history archives rotate into `docs/archive/` volumes); `--silent` runs zero-prompt (auto-commits with the suggested message, safe-default on all consents). The first run on a pre-v2 repo offers the one-time schema migration (see [Documentation layout](#documentation-layout-schema-v2)). | Skill |

**Skills** are directories in `bx/skills/` (each `SKILL.md` + a `references/` folder) that use YAML frontmatter for tool permissions and can dispatch subagents. Installed via the plugin, they invoke as `/bx:<name>`.

> **The review ladder — pick the rung that matches the risk.** Naming churned twice: on 2026-05-23 Anthropic renamed built-in `/simplify` → `/code-review` (so this repo's custom `code-review` was renamed to `/bx:review` to dodge the collision); since then Anthropic **reinstated `/simplify`** as a separate built-in and folded the old `/ultrareview` cloud pass into `/code-review ultra`; and as of v2.1.223 bare `/review` is an **alias of built-in `/code-review`** — typing `/review` gets the quick built-in scan, *not* this repo's `/bx:review`. Current ladder, lightest → heaviest:
>
> 1. **`/simplify`** (built-in) — quality-only pass on changed code (reuse, simplification, altitude); **applies fixes**. Does *not* hunt for bugs. Cheapest cleanup of what you just wrote.
> 2. **`/code-review [effort]`** (built-in, fast) — correctness bugs and CLAUDE.md violations (since v2.1.328, on most models, cleanups are `/simplify`'s job) at a chosen effort (`low`/`medium`/`high`/`max` — lower efforts report only what the review is most confident in, higher ones cast a wider net and admit less certain findings). `--comment` posts inline PR comments; `--fix` applies findings. Since v2.1.218 it runs as a **background subagent**: findings arrive asynchronously instead of filling the conversation, so a chained `/code-review` may still be in flight when the next command starts. **Daily driver.**
> 3. **`/bx:review`** (this repo's custom skill, thorough) — senior-engineer review with codebase-convention scanning, severity-ranked findings, mandatory `file:line` references, and a required concrete failure scenario behind every Critical/Important finding (the "verification bar" — anything that can't name one is downgraded to a Suggestion). Supports `--security` (OWASP Top 10), `--verify` (run tests/lint to validate), `--fix` (auto-fix simple findings), `--last-commit`. **Reach for when the diff is non-trivial or touches risky areas.**
> 4. **`/code-review ultra`** (built-in, cloud) — the `ultra` effort runs a multi-agent cloud fleet with independent verification (roughly 15–25 min; free runs, then ~$5–$25 per review as usage credits). **High-risk pre-merge only** (auth rewrites, payment flows, database migrations). *(`/ultrareview` is an alias.)*

> **Picking among the review/audit skills.** All operate on different scopes:
>
> | Skill | Scope | When |
> |-------|-------|------|
> | `/simplify` | changed code | quality-only cleanup, applies fixes — no bug-hunting (built-in) |
> | `/code-review` | diff or commit | quick correctness scan, daily driver (built-in) |
> | `/bx:review` | diff or commit | thorough senior-engineer review with `--security`/`--verify`/`--fix` (custom) |
> | `/code-review ultra` | PR (cloud) | high-risk pre-merge verification (auth, payments, migrations) |
> | `/bx:clean` | whole repo | deletion-focused — whole unused files, unused deps, stale config |
> | `/bx:arch` | whole repo | six-dimension architecture audit — complexity (cyclomatic + cognitive), SOLID/design principles, refactors, over-engineering, robustness (races, missing timeouts, unbounded queries), performance. Leads with the top 3 architectural themes. |
> | `/bx:tests` | whole repo, test suite focus | test suite audit — coverage gaps on critical paths + test smells + the reduction lane (test-only dead code, consolidation) + suite economics (snapshot bloat, flakiness, ratio extremes, growth trend). Reports a triple headline (coverage gap LOC, deletable LOC, consolidation N → M). |
> | `/bx:seo` | whole web repo, SEO + GEO focus | SEO + Generative Engine Optimization audit. Fetches current best practices each run. Discovers + probes the live sitemap (GSC `sitemaps.list` → robots.txt → conventional). **Optional GSC integration via Search Console API** — authenticate **as yourself** with gcloud ADC (not a service account), set `site_url:` in `.seo-data/gsc/config.yaml` (+ optional `adc_credentials_path` for multi-machine). Three endpoints (Search Analytics + URL Inspection + `sitemaps.list`) cover Performance, Indexing, and sitemap discovery. Binary mode: API-enabled or heuristic-only. See [Enabling GSC for `/bx:seo`](#enabling-gsc-for-bxseo-optional) below. 35-day git-history overlap to flag "may already be fixed" findings against the GSC reporting lag. Single score `/100` headline + top-3 priorities. Tracked over time in `docs/seo-history.md` (comparable across runs whether GSC API is configured or not — score stays purely heuristic). Web projects only — rejects others silently. |
> | `/bx:webdesign` | whole web repo, visual layer only | Re-skin an existing web project's visual design via Google Stitch (MCP). Refactor-only — restyles each page's markup and classes in place (preserving handlers, routes, state, real content/assets), never raw-replaces working components or business logic. 3 resumable phases (Extract & Stage → Design & Review → Inject & Verify) on a dedicated `webdesign/<date>` branch. Requires one-time Stitch MCP + `stitch-skills` plugin setup. Web projects only. |
> | `/bx:evolve` | claude-config repo only | Upstream-watch audit — researches Anthropic changes since a committed watermark, gates findings against the bx plugin inventory, reports with citations. `--fix` applies behind per-finding diff gates. Run in the claude-config repo after notable Claude Code releases or monthly. |
>
> Useful chain on an unfamiliar repo: `/bx:clean` → `/bx:arch` → `/bx:tests` → (if web) `/bx:seo` → `/bx:arch --plan` → `/bx:plan` per phase.
>
> Not sure where to start? `/bx:health` reads your repo state and suggests which of these skills to run in what order. It's a 30-second routing call, not a review.

## Enabling GSC for /bx:seo (optional)

`/bx:seo` works with **no setup** in heuristic-only mode. To add traffic- and index-aware findings (and sub-dim 14 deindex detection) from Google Search Console, do this **once** (per machine — or once total, see multi-machine):

1. **Authenticate as yourself** with gcloud ADC — **not** a service account (Google currently blocks adding service accounts to GSC, and the personal-Gmail bypass needs Google Workspace):
   ```bash
   gcloud auth application-default login \
     --scopes=https://www.googleapis.com/auth/webmasters.readonly,https://www.googleapis.com/auth/cloud-platform
   gcloud services enable searchconsole.googleapis.com --project=<your-gcp-project>
   gcloud auth application-default set-quota-project <your-gcp-project>
   ```
2. **Point the skill at your verified property** — create `.seo-data/gsc/config.yaml` in the project you're auditing:
   ```yaml
   site_url: sc-domain:example.com   # or https://example.com/ for a URL-prefix property
   # optional: lookback_days, quota_project, site_base_url, sitemap_url
   ```
3. **Run `/bx:seo`.** The first run auto-writes a full setup + troubleshooting guide to `.seo-data/gsc/README.md` in that project. The sitemap is discovered from the **live site** (GSC `sitemaps.list` → robots.txt → `<base>/sitemap.xml`), so framework-generated sitemaps work without a committed `sitemap.xml`.

**Multi-machine — configure once, run everywhere:** the ADC credential is a portable refresh token. Run step 1 once, drop the resulting `application_default_credentials.json` in a synced folder (Drive / OneDrive / Dropbox), and set `adc_credentials_path: ~/Dropbox/bx-seo/adc.json` in `config.yaml`. Every machine then authenticates from that one file — no per-machine browser login, and gcloud need not even be installed. (It's a secret — keep it in private synced storage, never in a repo.)

> The token is minted in-process with Python stdlib (no `google-auth` dependency); GSC stays heuristic-only and never blocks if auth isn't configured. Full per-error troubleshooting lives in the auto-generated `.seo-data/gsc/README.md`.

## Subagents

The `bx/agents/` folder contains 20 subagent definitions used by skills (namespaced `bx:<agent>` once installed). These run on Sonnet for cost efficiency and declare scoped tool lists. The lists restrict *which tools* an agent has; Claude Code does not enforce command specifiers such as `Bash(find:*)` on agents (verified 2026-10-20 — an agent declared with `Bash(gh:*)` ran other commands), so the read-only discipline inside Bash is prompt-enforced by each agent's scan instructions. Skills dispatch them automatically via the Agent tool (renamed from Task in 2.1.63), and you can also reference them by name in `@`-mention typeahead inside the REPL (added in Claude Code 2.1.89).

| Agent | Used By | Purpose |
|-------|---------|---------|
| `cleanup-files-code` | `/bx:clean` | Scans for unused files and dead code |
| `cleanup-deps-config` | `/bx:clean` | Scans for unused deps and config cruft |
| `cleanup-styles-tests` | `/bx:clean` | Scans for unused CSS and stale tests |
| `arch-structure` | `/bx:arch` | Cyclomatic **and** cognitive complexity hotspots, coupling, layering violations (documented or inferred from the codebase's own dominant import direction), circular deps, and the `D` design-principle catalog (LSP/ISP/DIP, Law of Demeter, anemic domain model, feature envy, primitive obsession, god class) |
| `arch-refactors` | `/bx:arch` | Catalog-driven complexity-reducing refactor opportunities (cites entry IDs) |
| `arch-performance` | `/bx:arch` | High-precision performance findings (N+1, sync I/O in async, accidental O(n²), hot-loop invariants) |
| `arch-simplification` | `/bx:arch` | Over-engineering / almost-dead code at sub-file granularity — single-impl interfaces, pass-through wrappers, defensive code for impossible states, unread config, near-duplicates. Reports `lines_deletable`. Hard-suppresses S01 at Dependency Inversion boundaries and S06 at trust boundaries, reporting the counts. |
| `arch-robustness` | `/bx:arch` | Concurrency and thread safety (`C`), error safety and resource lifecycle (`E`), architectural scalability (`X`) — races and TOCTOU, locks held across await, floating async work, swallowed exceptions, missing timeouts and retries, unreleased resources, unbounded result sets, missing backpressure |
| `test-coverage` | `/bx:tests` | Judges `references.py` / `leverage.py` output: symbols ranked by security density × churn × path-resolved fan-in; a symbol tests only mock is a gap. Reads coverage reports when `--coverage` opted in. Reports bug-fixes-without-regression-tests from the last 200 commits. |
| `test-quality` | `/bx:tests` | Judges `test_bodies.py` rows against the smell catalog (T01a no-op / T01b no-raise / T02 weak / T03 mock-coupled / T04 mystery guest / T06 name mismatch). The script's assertion definition (mock verification, throwing queries and project helpers count) is the T01 false-positive guard. |
| `test-economics` | `/bx:tests` | The reduction lane — `life_support` (test-only production symbols, with a successor when one exists) and `consolidate` (merge clusters from `consolidate.py`) — plus snapshot-heavy suites, flakiness, test:code ratio per module and the growth trend. Reports `deletable_lines` only for snapshot and life-support reductions. |
| `seo-technical` | `/bx:seo` | Technical SEO (25 pts) + Performance signals (10 pts): crawlability (robots.txt + sitemap.xml), canonicals, mobile viewport, hreflang, indexability, redirect config, image/font/script perf. Consumes orchestrator-passed sitemap URL probe results (4xx/5xx/redirect-chains/slow); score impact capped at 5 points (2.17.0) so a fully broken sitemap can't zero out the dimension. No network access — orchestrator owns all HTTP. |
| `seo-content` | `/bx:seo` | On-Page SEO (25 pts): titles, meta descriptions, headings hierarchy, image alt text, OpenGraph + Twitter Cards, internal linking, content depth signals. Strict no-fabrication rule on `--fix` — only inserts TODO placeholders. |
| `geo-generative` | `/bx:seo` | Structured Data (20 pts) + Generative Engine readiness (20 pts): Schema.org JSON-LD coverage + rich-result eligibility, llms.txt presence + format, E-E-A-T signals (author bios, dates, citations), semantic content patterns (topic sentences, list/table structure, question-headings), AI-bot crawl access (GPTBot/ClaudeBot/PerplexityBot/etc.). Fetched best-practices brief is primary source of truth (GEO evolves fast); `brief_divergence` field surfaces when heuristic disagrees. |
| `seo-gsc-insights` | `/bx:seo` (only when GSC API mode enabled) | Ingests orchestrator-parsed Google Search Console **API** digests (Search Analytics queries/pages + per-URL Inspection coverage clusters) + 35-day git-history change digest. Emits **13** sub-dim info-only findings (`indexing_coverage`, `crawled_not_indexed`, `discovered_not_indexed`, `not_found_404` with routing-rename match for bulk-redirect detection, `redirect_hygiene`, `canonical_conflict`, `blocked_access`, `soft_404`, `server_errors`, `ctr_opportunity`, `position_band_opportunity`, `traffic_orphan`, `brand_query_anomaly`); a **14th** (`deindex_regression`) is orchestrator-emitted from run-over-run sitemap-coverage snapshot diffs. `score_impact: 0` enforced agent-side AND orchestrator-side — GSC enriches recommendations, never the /100 score. Annotates each finding with `code_changed_since_gsc_window` (lowers certainty to 0.4 + rewrites recommendation when matched commit detected). |
| `save-writer` | `/bx:save` | Applies session-save documentation edits off the main thread — writes CLAUDE.md / `docs/STATUS.md` and appends to the session-history / completed-work / key-decisions archives via anchored tail reads (never full-archive reads) from a structured update packet composed by the orchestrator. Not a scanner. |
| `doc-migrator` | `/bx:save` (MIGRATE mode) | Performs the one-time doc schema v1→v2 migration — moves the five state sections from CLAUDE.md into `docs/STATUS.md` and the architecture tree into `docs/architecture.md`, byte-verbatim with a removal gate per section. No Bash; the orchestrator owns git and verifies with `assert-doc-schema.sh` before committing. |
| `upstream-changelog` | `/bx:evolve` | Researches claude-code releases/CHANGELOG since the committed watermark version. Extracts new built-in commands, tool changes, hook additions, permission-model updates, and deprecations relevant to the bx plugin. |
| `upstream-community` | `/bx:evolve` | Bounded discovery search (max 3 queries / 5 fetches) for official Claude Code pages and `anthropics/*` maintainer posts not yet on the docs allowlist. Returns allowlist candidates, never findings (since 2.12.0). |
| `upstream-docs` | `/bx:evolve` | Fetches a pinned allowlist of official Claude Code doc pages (code.claude.com) every run and compares guidance against the plugin's capability inventory. Extracts changed defaults and updated guidance on skills, agents, hooks, settings. |

## Optional: SessionStart hook for auto-orientation

The repo ships `bx/scripts/session-start-context.sh` — a cheap (<1s) read-only script that emits project orientation (capped at 3,000 chars, status rows cut to 200) as system context at the start of every Claude Code session, before the user's first prompt. It eliminates the need to type `/bx:resume` for routine starts (deep orientation still works via the explicit slash command).

**What it emits:**
- Branch + uncommitted-file count + age of last commit
- 5 most recent commit subjects
- `docs/STATUS.md` (or `CLAUDE.md` on the pre-v2 layout) `## Current Status` table + `Last Updated` line
- Stale-doc warning if commits are newer than the status file by >2 days
- Open-PR title/number (best-effort via `gh`)

**Silent fallbacks:** emits nothing if outside a git repo; emits less when `gh` or the status file (`docs/STATUS.md`/`CLAUDE.md`) is missing.

### Install (per-project)

Add to the target project's `.claude/settings.json`:

```jsonc
{
  "hooks": {
    "SessionStart": [
      {
        "matcher": "startup|resume|clear",
        "hooks": [
          {
            "type": "command",
            "command": "~/Development/projects/claude-config/bx/scripts/session-start-context.sh",
            "timeout": 3
          }
        ]
      }
    ]
  }
}
```

The plugin hook (`bx/hooks/hooks.json`) wires the `.sh`, which also runs on Windows through Git Bash (Claude Code's default hook shell there). There is no PowerShell variant: `hooks.json` has no per-OS command field, so a Windows machine without Git Bash is out of scope for the hook (the former `.ps1` twin was removed 2026-09-08).

### Install (global, all projects)

Add the same block to `~/.claude/settings.json`. The script is silent on non-repo dirs, so it stays out of the way for one-off chats.

### Why a hook *and* `/bx:resume`

The hook gets you oriented for *free* on every session start. `/bx:resume` does the deeper work the hook deliberately skips: reads the rest of `docs/STATUS.md` section by section (it does not re-read what the hook injected), prints one size-budget line, runs the health-check ladder in `deep` mode, hydrates the task tracker via `TaskCreate`. Use the hook for routine starts; reach for `/bx:resume` when returning to a project after a long absence or when you want the live task list.

If `disableSkillShellExecution: true` is set, the hook still runs (it's a hook, not a skill's shell injection) — but skill-internal `` !`<cmd>` `` blocks (e.g., in `/bx:health`) won't. That setting is independently warned about by the `start-claude` scripts.

## Interop with Claude Code 2.1 features

These skills ship as the `bx` plugin, installed from this repo's own marketplace (see [Setup](#setup-on-a-new-machine)). They coexist happily with other installed marketplace plugins.

A few harness-level features worth knowing about when using these skills:

- **Gating destructive `--fix` runs in CI.** `bx:clean --fix` and `bx:review --fix` are intentionally not self-gating (see the note in each SKILL.md). If you run them headlessly via `claude -p` and want an external approval step, configure a `PreToolUse` hook in `~/.claude/settings.json` scoped via the `if` field (added in 2.1.85) to the patterns you want to guard — e.g. `"if": "Bash(rm:*)"` or `"if": "Edit(*)"` — and return `"permissionDecision": "defer"`. The session exits with `stop_reason: "tool_deferred"`; resume via `claude -p --resume <session-id>`. Note: `defer` only works when the turn makes a single tool call — useful for a `rm` guard, not for orchestrating a multi-step `--fix` run. See [hooks docs](https://code.claude.com/docs/en/hooks) for the full decision flow and the `if` field spec.
- **Auto mode compatibility** (requires 2.1.83+; Max/Team/Enterprise/API plan; Opus 4.6/4.7 or Sonnet 4.6; not available on Pro). Auto mode (`defaultMode: "auto"`) uses a classifier to auto-approve actions without prompts. On entering auto mode, broad allow rules like `Bash(*)` or `Bash(python*)` are dropped, but narrow patterns like `Bash(npm test)` carry over. The 5 skills in this repo all declare narrow `allowed-tools` (`Bash(git:*)`, `Bash(npm:*)`, `Bash(find:*)`, etc.), so `--fix`, `--verify`, and `deep` all work under auto mode. If the classifier denies something unexpectedly, configure a `PermissionDenied` hook (added 2.1.89) that returns `{"retry": true}` to tell the model it may retry. See [permission modes](https://code.claude.com/docs/en/permission-modes) for the full spec.
- **`disableSkillShellExecution`** (added 2.1.91). Hardens the harness by blocking inline shell from skills and slash commands. **Do not enable this here** — `bx:clean --fix`, `bx:review --verify`, and `bx:resume deep` all depend on shell execution and will break. Leave OFF. (The `start-claude` scripts warn if this flag is on in `~/.claude/settings.json`.)
- **Plugin `bin/` on PATH** (added 2.1.91). If you install a marketplace plugin that ships `bin/check` or `bin/test`, `bx:resume deep` picks it up automatically in the health check detection ladder.
- **MCP `maxResultSizeChars`** (added 2.1.91). If a future `bx:review` run hits an MCP-backed file reader that truncates, the MCP server can set `_meta["anthropic/maxResultSizeChars"]` up to 500K per tool to return fuller context in one call.
- **MCP server setup.** Add servers via `claude mcp add --transport {http|sse|stdio} <name> <target>`. Three scopes are available: **local** (default, personal-to-this-project, stored in `~/.claude.json`), **project** (team-shared via `.mcp.json` at repo root), and **user** (all your projects, stored in `~/.claude.json`). Project scope is the one to use when a server should travel with the repo. Tool-search deferral keeps context cost low even with multiple servers, so the practical ceiling is tool-menu clarity and permission-prompt volume, not token budget. See the [MCP docs](https://code.claude.com/docs/en/mcp) for transport-specific setup.

## Repository Layout

```
claude-config/                         # marketplace repo
├── .claude-plugin/
│   └── marketplace.json               # "burak-tools" marketplace catalog
├── bx/                                # the installable `bx` plugin
│   ├── .claude-plugin/
│   │   └── plugin.json                # plugin manifest (skills invoke as /bx:<name>)
│   ├── agents/                        # 20 subagents (Sonnet-routed) → bx:<agent>
│   │   ├── arch-performance.md
│   │   ├── arch-robustness.md
│   │   ├── arch-refactors.md
│   │   ├── arch-simplification.md
│   │   ├── arch-structure.md
│   │   ├── cleanup-deps-config.md
│   │   ├── cleanup-files-code.md
│   │   ├── cleanup-styles-tests.md
│   │   ├── doc-migrator.md
│   │   ├── geo-generative.md
│   │   ├── save-writer.md
│   │   ├── seo-content.md
│   │   ├── seo-gsc-insights.md
│   │   ├── seo-technical.md
│   │   ├── test-coverage.md
│   │   ├── test-economics.md
│   │   ├── test-quality.md
│   │   ├── upstream-changelog.md
│   │   ├── upstream-community.md
│   │   └── upstream-docs.md
│   ├── hooks/
│   │   └── hooks.json                 # SessionStart project-orientation injection
│   ├── scripts/
│   │   └── session-start-context.sh   # SessionStart hook (bash; runs on Windows via Git Bash)
│   └── skills/                        # 12 skills → /bx:<name> (each: SKILL.md + references/)
│       ├── arch/                      # /bx:arch      — repo-wide architecture audit
│       ├── clean/                     # /bx:clean     — codebase cleanup audit
│       │   └── evals/                 # regression suite: 3 evals, planted-hit/trap fixtures (node, python)
│       ├── evolve/                    # /bx:evolve    — upstream-watch: audit toolkit against latest Anthropic changes
│       │   ├── capabilities.json      # pinned capability inventory (generated; 2.12.0)
│       │   ├── scripts/               # build-capabilities.py, docs-page-hashes.py
│       │   └── tests/                 # check-state.py validator + fixtures
│       ├── health/                    # /bx:health    — skill-routing advisor
│       ├── plan/                      # /bx:plan      — feature planning interview
│       ├── resume/                    # /bx:resume    — resume a dev session
│       ├── review/                    # /bx:review    — senior-engineer code review
│       ├── save/                      # /bx:save      — session save + docs management
│       ├── seo/                       # /bx:seo       — SEO + GEO audit
│       ├── tests/                     # /bx:tests     — test-suite audit
│       └── webdesign/                 # /bx:webdesign — visual re-skin via Google Stitch MCP
├── .claude/
│   ├── scripts/                       # Launchers (not plugin components)
│   │   ├── start-claude.sh            # Mac/Linux launcher
│   │   ├── start-claude.ps1           # Windows launcher (PowerShell)
│   │   ├── session-color.sh           # Sticky per-project session color (bash)
│   │   ├── session-color.ps1          # Sticky per-project session color (PowerShell)
│   │   └── tests/                     # Allocator test suites (no test framework needed)
│   └── settings.local.json            # Local Claude Code settings
├── docs/                              # Reference files (overflow from CLAUDE.md)
│   ├── STATUS.md                      # Session state (schema v2) — read on demand by /bx:resume
│   ├── architecture.md                # Architecture detail (schema v2)
│   ├── completed-work.md
│   ├── key-decisions.md
│   ├── known-issues.md                # Issues moved out of CLAUDE.md (created on demand)
│   ├── modernization-roadmap.md
│   ├── session-history.md
│   ├── archive/                       # Rotated archive volumes (<name>-<K>.md)
│   ├── superpowers/                   # Specs + plans (dated planning records)
│   └── upstream/                      # /bx:evolve watermark, decision log, pain registry
├── .githooks/pre-push                 # Opt-in version-bump guard (git config core.hooksPath .githooks)
├── .github/workflows/                 # `plugin version bump` CI check
├── scripts/check-plugin-version-bump.sh
├── .gitignore
├── CLAUDE.md                          # AI session context
├── README.md                          # This file
└── workflow.md                        # Personal workflow guide
```

## Documentation

| File | Purpose |
|------|---------|
| [README.md](README.md) | Public overview, setup instructions (this file) |
| [CLAUDE.md](CLAUDE.md) | AI session context — overview, key decisions, known issues (schema v2; see below) |
| [Workflow.md](Workflow.md) | Detailed personal workflow guide |
| [docs/](docs/) | Reference files (session state, session history, decisions, completed work) |
| [NAS Plex launcher](docs/nas-plex-launcher.md) | Optional DSM-host `cc` wrapper with idle-only Plex stop and coordinated restore |

See `Workflow.md` for full usage guide.

### Documentation layout (schema v2)

`CLAUDE.md` holds instructions Claude should have in every session — overview, key
decisions, known blockers. It is loaded in full on every session, so it stays small.

`docs/STATUS.md` holds session state — current status, in progress, next steps, last
session. `/bx:resume` reads it on demand; it is not auto-loaded.

#### Every file: purpose, who writes it, who reads it

| File | Purpose | `/bx:save` writes | `/bx:resume` reads |
|------|---------|-------------------|--------------------|
| `CLAUDE.md` | Always-loaded instructions: `## Project Overview`, `## Key Decisions` (newest ~20 rows as one-liners), `## Known Issues / Blockers`, `## Environment Variables` (only when populated), plus the schema marker and a pointer to STATUS.md. Target ~7k chars — it is paid for on every request of every session. | Every save: the `Last Updated` line, new Key Decision rows, Known Issues changes (resolved issues move to `docs/known-issues.md`). On `--full`, rows past 20 move out to `docs/key-decisions.md`, and, only when CLAUDE.md is over its 12k soft cap and you consent, a Known Issues section over 4000 chars is shrunk, resolved entries first. | **Never re-read.** Claude Code auto-loads it at session start (and after `/compact`); re-reading would double-pay ~7k tokens for nothing. |
| `docs/STATUS.md` | Session state: `## Current Status` (status table), `## Completed` (one-line summary + link), `## In Progress`, `## Next Steps`, `## Session History` (the last session only, ≤5 bullets). Target ~10k chars. | Every save: all five sections plus its own `Last Updated` (the staleness signal follows the state, so the two files' dates deliberately diverge). | **The primary read, every resume.** The SessionStart hook also extracts its `Current Status` table for the free orientation banner. |
| `docs/session-history.md` | Append-only archive of every session ever. Entries older than the 5 newest are compressed to one-liners with commit hashes — the full prose stays recoverable in git history. | Appends the detailed session entry each save (via an anchored tail read, never a full-file read); `--full` compresses newly-aged entries. | `deep` mode only. |
| `docs/completed-work.md` | Append-only checklist of everything ever finished. | Appends `- [x]` items from the task drain. | `deep` mode only. |
| `docs/key-decisions.md` | The full decision log — every decision with its complete rationale. CLAUDE.md's table keeps only the newest ~20 as one-liners; this file keeps everything, forever. | Appends each new decision row; `--full` also moves CLAUDE.md's overflow rows here. | `deep` mode only. |
| `docs/known-issues.md` | Every issue that has left CLAUDE.md's Known Issues: resolved ones as history, and open ones moved under size pressure (each still summarized and linked in CLAUDE.md). Created on demand. | Appends each issue the session resolved, archive first, removal second; `--full` also moves entries when CLAUDE.md is over its 12k size budget and you consent (never under `--silent`): resolved issues leave, open ones keep a one-line summary, and standing rules keep their lead sentence while the reason moves here. | **Never automatically — not even in `deep` mode.** Grep it when chasing an old issue. |
| `docs/architecture.md` | Architecture detail (directory tree, component roles) moved out of CLAUDE.md by the v2 migration. | Created once by the migration; synced on `--full` when the structure changed. | `deep` mode only. |
| `docs/archive/` | Rotated volumes (`<name>-<K>.md`). When a history archive exceeds 100k chars, `--full` offers to move its oldest entries here **byte-verbatim**, leaving the live file at ≤50k with the newest content in place. No volume-count cap — prune manually with `git rm` if you ever want to (content survives in git history). | `--full` only, first time with consent. | **Never — not even in `deep` mode.** Volumes are grep-on-demand history; no automatic path reads them, so they cost nothing at runtime. |
| Auto-memory `MEMORY.md` (outside the repo, under `~/.claude/projects/<project>/memory/`) | Claude's own corrections-and-learnings layer, auto-loaded into every session (first 200 lines / 25KB). | `--full` prunes entries the session proved wrong and checks the size budget; it never syncs facts derivable from the repo. | Auto-loaded; resume only checks it is present. |

This table is a reader's map, not the contract: the canonical schema definition lives at
[`bx/skills/save/references/doc-schema.md`](bx/skills/save/references/doc-schema.md), and
the rollup windows and rotation thresholds are owned by
[`bx/skills/save/references/mode-update-full.md`](bx/skills/save/references/mode-update-full.md).
Where they disagree, those files win.

**The flow in one breath:** a session starts with CLAUDE.md and auto-memory loaded for free and `/bx:resume` reading `docs/STATUS.md`; it ends with `/bx:save` composing an update packet from the conversation and the `save-writer` subagent writing CLAUDE.md + `docs/STATUS.md` and appending to the three history archives — via anchored tail reads, so no read path grows with the project's age. `--full` adds the README/docs sync, the rollups, and archive rotation.

Repos created before v2.0.0 keep working. The first `/bx:save` after updating detects the
old layout and offers to migrate: it needs a clean working tree, asks before changing
anything, and lands the move as a single commit you can `git revert`. Decline and it asks
again next time; `--skip-migrate` skips it for that run (the next save offers again).

**Working across machines:** if you migrate a repo on one machine and then open it on
another whose `bx` plugin is still on 1.x, the old skill will not find the sections it
expects. It degrades safely — `save-writer` refuses to guess at a missing anchor and reports
a warning instead of writing to the wrong place — but that session's save will be
incomplete. Update the plugin (`claude plugin update bx` from a shell, then `/reload-plugins`) on the second machine. The `cc` launcher
does this automatically on every launch.
