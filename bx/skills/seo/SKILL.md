---
name: seo
description: Audits a web project for SEO and Generative Engine Optimization (GEO). Fetches current best practices every run, probes sitemap URL health, and optionally ingests Google Search Console data via API. Score `/100` headline + top-3 priorities, tracked in `docs/seo-history.md`.
when_to_use: When user mentions SEO audit, GEO audit, Generative Engine Optimization, AI search optimization, llms.txt, structured data / JSON-LD, sitemap health, Google Search Console, GSC, search performance, AI citability, or "make this site rank better". Web projects only — rejects non-web repos silently. Distinct from generic code-review skills (no SEO awareness) and from `/bx:arch` (code structure, not SEO).
disable-model-invocation: true
allowed-tools: Read, Write, Grep, Glob, Edit, WebSearch, WebFetch, AskUserQuestion, Bash(printenv:*), Bash(git:*), Bash(find:*), Bash(wc:*), Bash(grep:*), Bash(sed:*), Bash(cat:*), Bash(head:*), Bash(gcloud:*), Bash(curl:*), Bash(gsc-parse-helper:*), Bash(mkdir:*), Bash(ls:*), Bash(mktemp:*), Bash(printf:*), Bash(rm:*), Bash(echo:*), Bash(date:*), Bash(sha1sum:*), Bash(shasum:*), Bash(cut:*), Bash(sort:*), Bash(tail:*), Bash(python:*), Agent, mcp__plugin_playwright_playwright__browser_navigate, mcp__plugin_playwright_playwright__browser_evaluate, mcp__plugin_playwright_playwright__browser_close
effort: high
argument-hint: "[path] [--plan] [--fix] [--url <deployed-url>] [--profile] [--no-ask] [--no-cache] [--force-dispatch]"
---

# SEO Review — Repo-Wide SEO + Generative Engine Optimization Audit

Audit a web project for SEO and Generative Engine Optimization (GEO — optimizing for AI search like ChatGPT, Perplexity, Claude, Google AI Overviews) health. The field evolves fast, so this skill **fetches current best practices fresh on every run** rather than relying on bundled static guidance.

This skill is web-projects-only. Step 0 detects web-project state and exits silently on non-web repos — there's nothing to do.

Distinct from existing review skills:

- **`/code-review`** / **`/bx:review`** — diff/commit scope, no SEO awareness
- **`/bx:arch`** — code structure, not SEO
- **`/bx:tests`** — test suite health, not SEO
- **`/bx:health`** — routing advisor; routes to `/bx:seo` when web project detected
- **`/bx:seo` (this)** — repo-wide SEO + GEO audit with live sitemap URL health check

---

## Step 0 — Detect Web Project + Stack

**Run all detection probes in a single parallel turn** — the `Read` + `Glob` calls for the config files below are independent and should fire together, not sequentially.

Reject non-web repos silently. A repo is "web" if **any** of these signals are present:

**Frontend frameworks** (check `package.json` dependencies + devDependencies):
- Next.js (`next`), Nuxt (`nuxt`), Astro (`astro`), Remix (`@remix-run/*`), Gatsby (`gatsby`)
- React + a routing/SSR signal (`react-router`, `react-router-dom`), Vue (`vue`), Svelte/SvelteKit (`svelte`, `@sveltejs/kit`), Angular (`@angular/core`), Solid (`solid-js`)

**Static HTML / generators:**
- `index.html` at repo root or in `public/` / `static/` / `dist/`
- `_config.yml` (Jekyll), `config.toml` + `content/` (Hugo), `eleventy.config.{js,cjs}` (11ty)

**Server-rendered backends:**
- `pyproject.toml` / `requirements*.txt` with Django (`django`), Flask (`flask`), FastAPI (`fastapi`), Starlette (`starlette`) **AND** a `templates/` directory or `static/` directory
- `Gemfile` with Rails (`rails`) **AND** `app/views/`
- `composer.json` with Symfony (`symfony/*`), Laravel (`laravel/framework`) **AND** `resources/views/` or `templates/`
- `pom.xml` / `build.gradle` with Spring Boot Web (`spring-boot-starter-web`) **AND** `templates/` or `static/`
- `.NET` (`*.csproj` with `Microsoft.AspNetCore`)

If none match: output

> Not a web project (no frontend framework, static HTML, or server-rendered templates detected). /bx:seo only audits web projects. Exiting.

and stop the skill cleanly.

**Otherwise, print the detected stack in one line.** The line includes the GSC-mode summary computed in Step 1.6 (one of two outcomes: API enabled, or heuristic-only). Examples:

> Detected: Next.js 14 app-router project, TypeScript, with sitemap.xml at /public/sitemap.xml and i18n via next-i18next. Mode: heuristic + GSC (Search Console API — 194 URLs inspected, 3 perf queries). Use `--url <base>` for live HTML diff and sitemap URL probe.

> Detected: Hugo static site, no i18n. Mode: heuristic (no GSC data — see one-time setup banner above to enable GSC API).

**Detect i18n** for the hreflang scan: `next-i18next`, `nuxt-i18n`, `react-i18next`, `vue-i18n`, `@formatjs/intl`, `i18next`, `next-international` deps, or multi-locale folder structure (`pages/en/`, `pages/fr/`, etc.).

---

## Step 0.5 — Site Profile Intake (ask the user what no API can tell us)

The Search Console API exposes only Search Analytics, Sitemaps, Sites and URL Inspection. Manual actions, security issues, the Generative AI performance report, the Search generative AI setting, the branded filter, Core Web Vitals and Links reports are **UI-only**, and business context (goals, money pages, brand terms, markets, AI-crawler intent, YMYL status, migrations) is in no API at all. An audit without them ranks by impressions instead of value and judges robots.txt without knowing intent. **Ask; don't guess.**

Read `references/site-profile.md` (schema, interview, effect table) and `.seo-data/site-profile.yaml` in one parallel turn, plus `Bash: printenv CRUX_API_KEY >/dev/null 2>&1 && echo CRUX_KEY:set || echo CRUX_KEY:unset` (never echo the value).

1. **Decide what to ask** per the staleness table in `site-profile.md`: missing durable keys, durable keys past 180 days (one confirmation question), volatile Search Console facts past 28 days.
2. **Skip asking** when `--no-ask`, `--plan` or `--fix` is in `$ARGUMENTS`, or AskUserQuestion is unavailable/denied. Missing keys become `unknown`; footer: `Site profile: <N> keys unknown — run /bx:seo --profile to answer them.` Never block the audit.
3. **`--profile`** → run the full interview with current values offered as `(current)` options.
4. **Interview** with AskUserQuestion (≤4 questions per call, options pre-filled from Step 0 detections and marked `(detected)`), in the call order `site-profile.md` defines: Call 1 audit shape → Call 2 ranking targets → Call 3 Search Console UI facts + exports + CrUX key → Call 3b AI delivery and measurement (2.20.0: `cdn` with the detected provider pre-filled, `bing_verified`, `analytics_ai_channel` — asked only for missing or stale keys, skipped when none are) → optional Call 4. These three are **volatile** keys (28-day staleness like the Search Console facts). A profile written before 2.20.0 lacks them: treat them as **missing** (asked once in Call 3b), not stale.
5. **Write** `.seo-data/site-profile.yaml` (flat keys, no secrets) and print the one-line save notice. If the user chose `private: yes`, add the file inside the `# /bx:seo managed` `.gitignore` block.
6. **Stash** `site_profile` for Step 1 (site-type query), Step 3.3 (CrUX), Step 5 (shared context) and Step 6.6 (ranking).

**Blocking facts.** If `manual_actions` or `security_issues` is `yes:<type>`, print immediately: `⚠ Search Console reports a <type>. On-page fixes can't recover traffic Google is suppressing — resolve it in Search Console → Security & Manual actions first, then request review.` The audit still runs; Step 6.6 forces this to priority 1.

---

## Step 1 — Fetch Current Best Practices

**New pattern not in other skills.** SEO/GEO best practices drift fast (Google adjusts SERP rendering, AI providers shift citation algorithms). Fetch fresh, in-session.

Run in a **single parallel turn** (multiple WebSearch + WebFetch tool calls together):

**WebSearch queries (4-6, parallel):**
- `"SEO best practices <current year> Google Search Central updates"`
- `"site:developers.google.com/search/blog <current year>"` (Google's own announcements first — core updates, spam policies, rich-result retirements)
- `"schema.org rich results JSON-LD changes <current year>"`
- `"Core Web Vitals thresholds <current year>"`
- `"AI search citation patterns ChatGPT Perplexity Claude <current year>"`
- One stack-specific query if applicable, e.g. `"Next.js app router SEO metadata <current year>"` or `"Astro SEO best practices <current year>"`
- One site-type query from `site_profile.site_type` (Step 0.5), e.g. `"ecommerce product structured data Merchant Center <current year>"`, `"local business SEO Google Business Profile <current year>"`. Skip when `unknown`.

Substitute the literal current year — never a hard-coded one. `<current year>` is the year of the brief's fetch date (`<YYYY-MM-DD>` below), so every query in one run uses the same year.

**Primary sources outrank everything else in the brief.** Google's [AI optimization guide](https://developers.google.com/search/docs/fundamentals/ai-optimization-guide) (2026-05-15) states Search does not use llms.txt, and needs no special schema, "chunking" or AEO/GEO tricks for AI features. When a secondary source (SEO blog, GEO vendor) contradicts a Google, OpenAI, Anthropic or Perplexity doc, the brief keeps the first-party position and notes the conflict. Always fetch the [Search Central documentation updates](https://developers.google.com/search/updates) page — it is the dated changelog of every doc change, and the fastest way to see what was retired since the last run.

**WebFetch (run in the SAME parallel turn as the WebSearch queries — the curated URLs in `references/best-practices-sources.md` are stable and don't need WebSearch results to fire):**
- Authoritative pages: Google Search Central docs, web.dev/learn/seo, schema.org type definitions for likely page types
- Google's AI optimization guide + "AI features and your website" (first-party AI-search guidance; supersedes GEO folklore)
- Recent Anthropic/OpenAI/Perplexity guidance on citation behavior

A second round of WebFetch on highest-signal WebSearch results is optional and only worth a follow-up turn when the curated URLs returned thin content.

**Ranking-update windows (one Bash call in the SAME parallel turn — 2.20.0).** Google core and spam updates move traffic on sites that changed nothing, so GSC trends and watchpoint verdicts must know when one was rolling out. The helper fetches the Google Search Status Dashboard incident feed (`https://status.search.google.com/incidents.json`, Ranking entries, about 12 months), merges it into a 7-day cache that keeps older history (site-independent), and falls back to the cache when offline:

```bash
mkdir -p .seo-data/cache 2>/dev/null; UW_OUT=$(mktemp -t seo-update-windows-XXXXXX.json); PYTHONIOENCODING=utf-8 PYTHONUTF8=1 gsc-parse-helper update-windows --cache .seo-data/cache/ranking-updates.json --max-age-days 7 --out "$UW_OUT"; echo "UPDATE_WINDOWS_OUT:$UW_OUT"; cat "$UW_OUT"; rm -f "$UW_OUT"
```

Stash the JSON as `update_windows` (`{status, source, updates:[{name, kind, start, end}]}`). Consumers: `seo-gsc-insights` (Step 5 — annotates `content_decay`, `ai_overview_compression` and `brand_query_anomaly` with `update_overlap`), the orchestrator-emitted `deindex_regression` (Step 1.6.13.4) and the watchpoint verdicts (Step 1.6.14). All exist only when `gsc_mode: enabled`; in heuristic-only mode the result is discarded and gets no footer line. `status: unavailable` (offline, no cache) → `update_overlap: null` (unknown — never `[]`) everywhere, footer: `Ranking-update overlay unavailable: <reason>.` Otherwise footer (per `references/report-template.md`): `Ranking-update overlay: <N> Google updates on record (source: <status-dashboard | cache, age Nd>); <M> findings and <W> watchpoints overlap.`

**Crawler table changes (2.20.0).** When `site_profile.ai_policy` is set (not `unknown`) or Step 3.5 will run (a base URL resolves), also WebFetch the vendor crawler pages listed in `references/best-practices-sources.md` (OpenAI, Anthropic, Perplexity, Google common crawlers, Meta, and any others listed there) in this same turn. Compare their user-agent tokens and purposes with the bot groups in `references/site-profile.md` and record differences — new tokens, renamed tokens, a bot moved between search / user / training / ads — in the brief's "Crawler table changes" subsection. `geo-generative` and the Step 3.5 reading use it; an unlisted new token is reported, never silently added to the probe.

**Summarize into a structured in-session "best-practices brief" (~50 lines max):**

```
## Best-Practices Brief (fetched <YYYY-MM-DD>)

### Google / web.dev
- <bullet 1 with URL>
- <bullet 2 with URL>

### Schema.org / Rich Results
- <bullet>

### Generative Engine Optimization
- <bullet>
- <bullet>

### Stack-specific (<framework>)
- <bullet>

### Crawler table changes (vendor crawler pages; omit when not fetched)
- <vendor>: <token> <added | renamed from X | moved search → training | unchanged> (<URL>)

### Weight adjustments suggested
- Generative Engine readiness: +3 (this week's guidance emphasizes AI citation)
- Performance signals: -2 (corresponding decrement)
- Sum delta: 0
```

The brief gets passed **verbatim** to all 3 subagents as shared context. Subagents prefer the brief over their embedded heuristics when the brief diverges.

**Weight-adjustment validation gate.** Before passing weight adjustments to subagents, validate: each |delta| ≤ 5, sum of deltas = 0. If the brief proposes deltas that violate either rule, cap individual deltas to ±5 and rebalance by scaling the opposing deltas proportionally so the sum remains 0. Note any capping in the report footer.

If WebSearch/WebFetch fail or return nothing useful (rare, but possible on flaky network), fall back to a one-line note "best-practices fetch failed — proceeding with embedded heuristics only" and continue. Mark the report footer accordingly.

---

## Parallel-batch note for Steps 1.5 + 1.6

Steps 1.5 (git scan) and 1.6 (GSC API ingestion when configured, else heuristic-only) have **independent tool calls** that should fire in a **single parallel turn** — not back-to-back sequentially. In one tool-use block, batch:

**Turn 1 — Detection + optimistic Reads:**
- `git rev-parse --is-shallow-repository` (Step 1.5.1)
- `git log --since="35 days ago" --name-status ...` (Step 1.5.3)
- `Glob .seo-data/gsc/config.yaml` (Step 1.6.1 config presence)
- `Glob .seo-data/gsc/README.md` (Step 1.6.5 idempotency)
- `Read .gitignore` (Step 1.6.5 idempotency)
- `Read references/gsc-setup-readme-template.md` (fire optimistically; discard if README already exists)
- `Read references/gsc-ingestion.md` (always needed when API is configured — covers API ingestion contract + 18 sub-dim catalog including sub-dim 14 `deindex_regression`, sub-dims 17–18 and the `update_overlap` annotation)
- `Read .seo-data/gsc/config.yaml` (optimistic; if file doesn't exist the tool errors silently — interpret as `api_configured = false`)
- `Read references/gsc-api-queries.md` (optimistic; only used when API activates — reading early avoids an extra Read in Turn 2)
- `Read references/gsc-api-schema.md` (optimistic; reference for API response parsing)
- `Read references/gsc-cache.md` (optimistic; cache wrapper template + TTL policy used by Turn 2 dispatch)
- `Bash: mkdir -p .seo-data/gsc/cache .seo-data/gsc/snapshots 2>/dev/null; find .seo-data/gsc/cache -type f -name 'sa-*' -mtime +7 -delete 2>/dev/null; find .seo-data/gsc/cache -type f -name 'ui-*' -mtime +14 -delete 2>/dev/null; find .seo-data/gsc/cache -type f ! -name 'sa-*' ! -name 'ui-*' -mtime +7 -delete 2>/dev/null; ls .seo-data/gsc/cache 2>/dev/null | wc -l; ls .seo-data/gsc/snapshots 2>/dev/null | wc -l` (cache + snapshot dir setup + **two-tier cache prune** (sa-* at 7d, ui-* at 14d — matches the per-prefix TTL with slack; see `references/gsc-cache.md` "Eviction policy") + janitorial prune for orphaned `.tmp.$$` files + counts of remaining entries. **Snapshots are never pruned here** — retention runs inside `snapshot-write`, only after a new snapshot has been written (Step 1.6.13.1). A prune at run start deleted a planned month-old baseline in S68, before an auth failure meant no replacement was written — produces `<N>` for the footer cache stats line and `<M>` for the snapshot count. `mkdir` here is load-bearing — the Turn 2 wrapper assumes both dirs exist and does NOT recreate them per call. See `references/gsc-cache.md` "TTL policy" for the per-prefix split rationale (24h for sa-*, 7d for ui-* — codified after S34 burakarik6 dogfood scored 0/197 cache hits) and `references/gsc-ingestion.md` "Hard rules" for the snapshot retention rationale.)
- `Glob **/sitemap.xml` + `Glob **/sitemap_index.xml` (repo-local sitemap detection — the **fallback** source only. Search paths: repo root, `public/`, `static/`, `dist/`, `out/`, `_site/`. The **primary** sitemap source is the LIVE site, resolved in Step 1.6.6a (GSC `sitemaps.list` → robots.txt → `<base>/sitemap.xml`) — that's what catches generated/dynamic sitemaps a repo glob can't see. This glob result is used only when no live source resolves, e.g. a truly static site or an offline run with no base URL.)
- `Read .seo-data/gsc/known-bad-urls.txt` (optimistic — the file is user-authored and may not exist; Read errors silently on missing file → `user_supplied_urls` stays empty. When present, parsed in Step 1.6.6's Pre-Turn-2 step into the URL Inspection user-supplied slice — see `references/gsc-api-queries.md` "URL Inspection — selection algorithm" 4-slice mix.)
- `Bash: ls .seo-data/gsc/snapshots 2>/dev/null | sort | tail -1` (find most recent prior snapshot — used by Step 1.6.13.2 regression diff. Empty stdout means "first run for this property", in which case Step 1.6.13 emits no findings and footer-notes the activation.)
- `Glob .seo-data/gsc/exports/*.csv` (user-dropped Search Console UI exports the API cannot provide — Generative AI report, Core Web Vitals, Links. Parsed in Step 1.6.15. Empty result → nothing to parse.)
- `Glob .seo-data/bing/exports/*.csv` (user-dropped Bing Webmaster Tools AI Performance exports — citations, cited pages, grounding queries. Parsed in Step 1.6.15 via `gsc-parse-helper bing-exports`. Empty result → nothing to parse.)
- `Read .seo-data/gsc/finding-history.json` (optimistic — file is skill-auto-managed under Group D finding-lifecycle infra; absent on first run. When present, the orchestrator parses `{<hash>: {run_count, first_seen_date, ...}}` and passes the map to Step 7 report rendering so findings with `run_count >= 3` get an escalation hint appended to their `recommended_action`. See Step 6.8 for the write-back step.)
- `Read .seo-data/gsc/watchpoints.json` (optimistic — same as above. When present, the orchestrator invokes `gsc-parse-helper watchpoint-check` AFTER Q2 cache lands in Turn 2a (since the check needs the current Q2 pages digest for metric comparison) — see **Step 1.6.14** below for the invocation block. Stash the helper output for Step 7 banner rendering.)
- `Bash: gcloud --version 2>&1` (gcloud SDK install detection — informational only; the helper mints tokens with Python stdlib, so gcloud is a fallback, not a requirement)
- `Bash: SITES_OUT=$(mktemp); if _CREDS=$(gsc-parse-helper auth-token 2>/dev/null); then TOKEN=$(printf '%s' "$_CREDS" | sed -n 1p); QUOTA_PROJECT=$(printf '%s' "$_CREDS" | sed -n 2p); HTTP_STATUS=$(curl -s -o "$SITES_OUT" -w '%{http_code}' -H "Authorization: Bearer $TOKEN" -H "x-goog-user-project: $QUOTA_PROJECT" "https://www.googleapis.com/webmasters/v3/sites"); echo "AUTH_TOKEN_OK:1"; echo "QUOTA_PROJECT:$QUOTA_PROJECT"; echo "HTTP_STATUS:$HTTP_STATUS"; cat "$SITES_OUT"; else echo "AUTH_TOKEN_OK:0"; echo "AUTH_REASON:$(printf '%s' "$_CREDS" | sed -n 's/^AUTH_ERROR://p' | head -1)"; printf '%s\n' "$_CREDS" | grep '^AUTH_DETAIL:' | head -1; echo "HTTP_STATUS:000"; fi; rm -f "$SITES_OUT"` (combined auth probe in one Bash invocation. It mints credentials **via the helper exactly as Turn 2 will** — `gsc-parse-helper auth-token` resolves `config.yaml adc_credentials_path` → synced file → default gcloud ADC, then mints a token with stdlib — so the probe and the data fetch always agree on which credential file is used. Then it calls sites.list to confirm the token authenticates AND the property is verified. Orchestrator parses `AUTH_TOKEN_OK:`, `QUOTA_PROJECT:`, `HTTP_STATUS:`, the JSON body, and — on failure — `AUTH_REASON:` (one of `no_credentials` / `unreadable` / `wrong_type` / `mint_failed` / `quota_missing`, emitted by `auth-token` as `AUTH_ERROR:<reason>` on stdout) so the orchestrator picks the right remediation in Step 1.6.3 instead of a generic message. **The token is captured into shell vars and never echoed** — it never enters the model transcript; `AUTH_REASON` is a non-secret reason token. The `x-goog-user-project` header bills quota to the user-controlled project; without it calls return 403 SERVICE_DISABLED. Minting the token in the SAME Bash call that uses it is mandatory: shell state does NOT persist across Bash tool calls, so a token can never be carried from one call to another.)

Only the **post-tool aggregation** (parsing git log, parsing config.yaml, resolving API or heuristic mode, parsing sites.list response) runs sequentially.

**Turn 2 — Data ingestion** (only fires when API is active; skipped in heuristic-only mode):
- **Turn 2a — Performance**: 3 parallel `Bash: curl ...` calls for Q1+Q2+Q3 from `gsc-api-queries.md`, plus one parallel `Bash: gsc-parse-helper sa-trends ...` call (cannibalization + content decay — Step 1.6.6)
- **Turn 2b — Indexing**: a **single `Bash: gsc-parse-helper inspect-batch ...` invocation** inspecting up to 200 URLs (the helper parallelizes internally — see Step 1.6.6 Turn 2b). URL selection algorithm (per `gsc-api-queries.md`): top 80 by impressions from Q3's `url_impressions_map` + 20 git-changed paths from Step 1.5 + the shared 100-slot bucket (user-supplied `known-bad-urls.txt` + sitemap-orphan URLs not in `url_impressions_map`, sorted document order; deterministic for snapshot regression diff). Dedup precedence: impressions > git > user-supplied > sitemap-orphan. Turn 2b runs after Turn 2a since URL selection depends on Q3's `url_impressions_map`.

Without explicit batching, the orchestrator would run ~15+ sequential tool turns for Steps 1.5+1.6. With batching: 3 turns total (Turn 1 detection + Turn 2a Performance + Turn 2b Inspection).

In heuristic-only mode, Step 1.6 finishes after Turn 1 (no data to ingest).

---

## Step 1.5 — SEO-Relevant Change Scan (last 35 days)

Scan git history for SEO-relevant code changes in the last 35 days — roughly the typical Google recrawl + position-stabilization cycle. Produces a ~30-line digest of recent commits + renames + touched files. Used by `seo-gsc-insights` to annotate findings with `code_changed_since_gsc_window`, and by `--plan` Phase 1 to detect routing-rename + 404-cluster co-occurrence (bulk-redirect signal).

**Critical context:** GSC's reports reflect Google's view of the site at crawl time, which can lag the actual codebase by 4-5 weeks. Without this scan, the skill would confidently recommend "add meta description to /pricing" while the user's commit history shows they added it 18 days ago. The annotation lets the recommendation become "may already be fixed — wait for next GSC cycle or request indexing manually."

### 1.5.1 — Detect git history depth

Run `git rev-parse --is-shallow-repository`. If the answer is `true`, set `git_history_shallow: true` in shared context, log to footer `"git history shallow — change-awareness annotations skipped"`, and skip to Step 1.6.

### 1.5.2 — Build SEO-relevant pathspec set

Combine **universal patterns** (always applied) with **stack-specific patterns** derived from Step 0 framework detection.

**Universal patterns** (every project):
- `**/robots.txt`, `**/sitemap.{xml,ts,js,tsx,jsx,mjs}`, `**/llms.txt`
- `vercel.json`, `netlify.toml`, `_redirects`
- `**/metadata.{ts,js,tsx,jsx}`
- `**/[Hh]ead*.{tsx,jsx,ts,js,vue,svelte,astro}`
- `**/[Ll]ayout*.{tsx,jsx,ts,js,vue,svelte,astro}`

**Stack-specific overlays** (apply when Step 0 detected the framework):

| Stack | Pathspecs |
|---|---|
| Next.js app-router | `app/**/page.{tsx,jsx,ts,js}`, `app/**/layout.{tsx,jsx,ts,js}`, `app/sitemap.{ts,js}`, `app/robots.{ts,js}`, `next.config.{js,ts,mjs}` |
| Next.js pages-router | `pages/**/*.{tsx,jsx,ts,js,md,mdx}`, `next.config.{js,ts,mjs}` |
| Nuxt | `pages/**/*.vue`, `layouts/**/*.vue`, `nuxt.config.{js,ts}` |
| Astro | `src/pages/**/*.{astro,mdx,md,html}`, `src/layouts/**/*.astro`, `astro.config.{mjs,ts,js}` |
| Remix | `app/routes/**/*.{tsx,jsx,ts,js,md,mdx}`, `app/root.{tsx,jsx,ts,js}` |
| SvelteKit | `src/routes/**/+page*.svelte`, `src/routes/**/+layout*.svelte`, `svelte.config.{js,ts}` |
| Vue/Vite | `src/pages/**/*.vue`, `vite.config.{js,ts}` |
| Gatsby | `src/pages/**/*.{js,jsx,ts,tsx}`, `gatsby-config.{js,ts}`, `gatsby-node.{js,ts}` |
| Jekyll | `_layouts/**/*.html`, `_includes/**/*.html`, `_config.yml`, `**/*.md` |
| Hugo | `layouts/**/*.html`, `content/**/*.md`, `config.toml`, `hugo.{toml,yaml,yml}` |
| 11ty | `**/*.{njk,liquid,hbs}`, `**/*.11ty.js`, `eleventy.config.{js,cjs}`, `.eleventy.js` |
| Rails | `app/views/**/*.{erb,haml,slim}`, `config/routes.rb` |
| Django | `**/templates/**/*.html`, `**/urls.py` |
| Flask/FastAPI | `**/templates/**/*.{html,jinja,jinja2}`, `**/routes.py`, `**/main.py` |
| Laravel | `resources/views/**/*.blade.php`, `routes/web.php` |
| Spring Boot | `**/templates/**/*.html`, `**/*Controller.java`, `**/*Controller.kt` |
| .NET | `**/Views/**/*.cshtml`, `**/Pages/**/*.cshtml`, `**/Program.cs`, `**/Startup.cs` |
| Static HTML | `**/*.html` |

If Step 0 detected an unrecognized stack OR no specific framework (e.g., raw static HTML in `public/`), use universal patterns only.

### 1.5.3 — Run git scan

Execute a **single** git log call:

```
git log --since="35 days ago" --name-status --pretty=format:"<<<COMMIT>>>%n%H|%ci|%s" -- <pathspec1> <pathspec2> ...
```

The `<<<COMMIT>>>` separator makes parsing unambiguous. Output structure per commit:

```
<<<COMMIT>>>
abc1234567|2026-04-22 12:34:56 -0700|fix: add meta description to /pricing
M	src/app/pricing/page.tsx
M	app/metadata.ts

<<<COMMIT>>>
ghi7894561|2026-04-10 14:22:11 -0700|chore: restructure blog routing
R100	src/content/posts/foo.md	src/app/blog/foo/page.tsx
R100	src/content/posts/bar.md	src/app/blog/bar/page.tsx
M	next.config.js
M	public/sitemap.xml
```

Cap the output to the first **200 commits** by splitting on `<<<COMMIT>>>` and slicing.

### 1.5.4 — Parse + aggregate

Walk the commit blocks. For each:

1. First line after `<<<COMMIT>>>` is `<hash>|<iso-date>|<subject>` — parse.
2. Subsequent lines are `<status>\t<path>[\t<new-path>]`:
   - `M`, `A`, `D` → modified/added/deleted, single path
   - `R<percent>`, `C<percent>` → rename/copy with old + new paths (rename score is the percent match)

Aggregate:

- `file_commits: {path → [(hash, date, subject), ...]}` — for the touched-files list
- `renames: [(old_path, new_path, hash, date, subject), ...]` — for rename detection (high signal for 404 generation)

### 1.5.5 — Output: SEO-Relevant Changes Digest

Build a structured digest (~30 lines max). Truncate per category if needed; cluster aggressive renames:

```
## Recent SEO-Relevant Changes (last 35 days, N commits across M files)

### Touched files (top 10 by commit count)
- src/app/pricing/page.tsx: 3 commits, latest 2026-04-22 ("add meta description")
- public/sitemap.xml: 2 commits, latest 2026-04-15 ("regen sitemap after route rename")
- next.config.js: 2 commits, latest 2026-04-10 ("restructure blog routing")
[…]

### Renames detected (high signal for 404 generation)
- src/content/posts/* → src/app/blog/* on 2026-04-10 (12 files, commit ghi7894, "restructure blog routing")
[…]

### Routing config changes
- next.config.js (3 commits, latest 2026-04-10): redirect rules touched
[…]
```

Cluster renames: when ≥3 renames share a prefix pattern (e.g., all `src/content/posts/foo.md → src/app/blog/foo/page.tsx`-style mappings), report as a single cluster `src/content/posts/* → src/app/blog/*` with file count, not per-file.

If the scan returned zero commits in window, render `## Recent SEO-Relevant Changes (last 35 days)\n\nNo SEO-relevant changes in the window.` — short, single block.

### 1.5.6 — Pass to all dispatched subagents (Step 5 shared context)

Append to the Step 5 base shared-context block (after the GSC section from 1.6):

```
Git history scan: 35d window, <N> commits across <M> files. Shallow: false.

Digest:
<the 30-line digest from 1.5.5>

(Renames + touched files map also passed as a structured object for 
seo-gsc-insights cross-reference logic.)
```

Subagents use this in two ways:
- **`seo-gsc-insights`** — primary consumer. For each GSC finding, scan the digest for matching paths (e.g., if a `not_found_404` finding affects `/blog/2023/foo`, look for a rename touching `src/content/posts/2023/` or similar). Set `code_changed_since_gsc_window: true` when matched; lower certainty to 0.4; rewrite recommendation to acknowledge the recent change.
- **Other 3 subagents** — informational. May note "this finding is on a recently-touched file" but don't change scoring.

### 1.5.7 — Footer addition

Append to Step 5's footer:

```
Git history scan: 35d, <N> SEO-relevant commits across <M> files. Shallow: <true | false>.
```

When shallow: `Git history scan: skipped (shallow clone — change-awareness annotations off).`

---

## Step 1.6 — GSC API Ingestion (binary dispatcher)

GSC data is ingested via the **Search Console API**: `searchanalytics.query` for Performance signal, `urlInspection.index.inspect` per-URL for Indexing signal. Configuration is a single key (`site_url`) in `.seo-data/gsc/config.yaml`. When not configured or unreachable, the skill runs heuristic-only.

Four reference files cover the implementation:
- `references/gsc-ingestion.md` — digest shapes, **18 sub-dim** finding catalog (incl. sub-dim 14 `deindex_regression` for snapshot-diff early warning), `coverageState` → 9-reason lookup, setup banner, `.gitignore` auto-append rules
- `references/gsc-api-schema.md` — Search Console API endpoint inventory, auth/scope, quota model, `coverageState`/`pageFetchState` enums
- `references/gsc-api-queries.md` — 3 parametrized `curl` templates (Q1/Q2/Q3) + URL Inspection per-URL template + URL selection algorithm + lookup table
- `references/gsc-cache.md` — split-TTL response cache for `searchanalytics.query` (24h on `sa-*`) and `urlInspection.index.inspect` (7d on `ui-*` — coverageState is weeks-stable). Cache wrapper bash template (atomic write, skip-cache-on-non-200, stat portability) for Turn 2a Search Analytics; Turn 2b URL Inspection cache is helper-resident in `gsc-parse-helper inspect-batch`. `--no-cache` bypass behavior. Two-tier eviction policy (sa-* at 7d, ui-* at 14d). Footer line format.

### Mode resolution (binary)

| Mode | Condition | User-facing |
|---|---|---|
| **API enabled** | `config.yaml.site_url` set + a credential resolves (helper mints a token — gcloud NOT required) + sites.list probe returns 200 with `site_url` in `siteEntry` | Step 0 line shows API mode. Findings include `[gsc]`-prefixed traffic-weighted priorities. |
| **Heuristic-only** | any of: config.yaml missing / `site_url` empty / no credential resolves / probe fails | Step 0 line shows heuristic mode. Section 1 banner if it's a first encounter. |

When API is configured but a runtime call fails: **NO silent CSV fallback** — print the error to footer, skip that signal, never block. Indexing and Performance signals fail independently (e.g., URL Inspection quota exhaustion doesn't disable Search Analytics).

### 1.6.1 — Detection (Turn 1, joins Step 1.5's parallel batch)

All GSC-related tool calls listed in the "Parallel-batch note" above fire in Turn 1 alongside Step 1.5. After the batch returns, parse the results into:

| Variable | Source | True/false condition |
|---|---|---|
| `config_yaml_present` | Read `.seo-data/gsc/config.yaml` | Read succeeded (non-error result) |
| `gcloud_cli_installed` | `gcloud --version` exit + stdout | stdout contains version string (regex `\d+\.\d+\.\d+`) — informational only (not gating; the helper mints via stdlib) |
| `adc_authenticated` | combined probe `AUTH_TOKEN_OK:` line | `AUTH_TOKEN_OK:1` (the helper resolved a credential and minted a token; `:0` means no credential found) |
| `adc_quota_project` | combined probe `QUOTA_PROJECT:` line | the string after `QUOTA_PROJECT:` (only emitted when auth succeeded; if the quota project is missing, `auth-token` fails with `AUTH_REASON:quota_missing` instead). NOT reused for Turn 2 — each call re-mints. |
| `auth_failure_reason` | combined probe `AUTH_REASON:` line (present only when `AUTH_TOKEN_OK:0`) | one of `no_credentials` / `unreadable` / `wrong_type` / `token_revoked` / `reauth_required` / `client_invalid` / `network` / `mint_failed` / `quota_missing` — drives the specific Step 1.6.3 remediation. Empty/absent when auth succeeded. |
| `auth_failure_detail` | combined probe `AUTH_DETAIL:` line (optional, only on a mint failure) | Google's error code + description (e.g. `HTTP 400 invalid_grant: Token has been expired or revoked.`) or the OS network error. Not a secret. Quote it verbatim in the remediation message so the user sees the real cause, not a guess. |
| `api_probe_succeeded` | combined probe `HTTP_STATUS:` line + body | `HTTP_STATUS:200` present AND body parses as JSON containing `siteEntry` array |
| `api_probe_response` | same | full JSON body — used in 1.6.3 to check `site_url` membership |

### 1.6.2 — Parse config.yaml and resolve `api_configured`

When `config_yaml_present`, parse the file's content (already Read in Turn 1) via line-by-line walk:

1. Reject nested keys: any line matching `^\s+[a-z_]+:` (leading whitespace before key) → emit `Config error: nested keys not supported in .seo-data/gsc/config.yaml — use flat top-level keys only.` and set `api_configured = false`. Skip rest of parse.
2. Extract flat keys: lines matching `^([a-z_]+):\s*(.*)$`. Build `config: {key: value, ...}`.
3. Warn on unknown keys (not in `{site_url, lookback_days, adc_credentials_path, quota_project, site_base_url, sitemap_url}`): log `Config warning: unknown key '<X>' — ignored.`
4. Default `lookback_days = 90` when omitted. Validate range [7, 365] when present.
5. `api_configured = config.site_url is present AND non-empty after trimming`
6. **`adc_credentials_path`** (optional) — path to an ADC `application_default_credentials.json`. Point it at a file in a synced folder (Drive/OneDrive/Dropbox) so every machine authenticates from the same credential without a per-machine login → "configure once, all machines". The helper reads this key directly (no orchestrator action needed beyond not warning on it); `~` and `$VARS` are expanded. When omitted, the helper falls back to gcloud's default ADC path.
7. **`quota_project`** (optional) — overrides the `x-goog-user-project` billing project. When omitted, the helper uses the credential file's `quota_project_id`.
8. **`site_base_url`** (optional) — the deployed base URL (e.g. `https://example.com`) used to fetch the LIVE sitemap + robots.txt. When omitted, the base is taken from `--url <base>`, else derived from `site_url` (`sc-domain:example.com` → `https://example.com`; a URL-prefix property is used as-is). Set this only when the property is `sc-domain:` and you need a specific scheme/host, or GSC is off and you aren't passing `--url`.
9. **`sitemap_url`** (optional) — explicit sitemap URL, bypassing discovery. Use for non-standard locations (CDN-hosted, gzipped, split). When omitted, the sitemap is discovered (Step 1.6.6a).

### 1.6.3 — Resolve `api_active` and mode

```
api_active = api_configured
           AND adc_authenticated            # AUTH_TOKEN_OK:1 — helper minted a token
           AND adc_quota_project is non-empty
           AND api_probe_succeeded
           AND <config.site_url appears in api_probe_response.siteEntry[*].siteUrl>
           AND <matched entry's permissionLevel != "siteUnverifiedUser">

gsc_mode = "enabled" if api_active else "disabled"
```

`gcloud_cli_installed` is **not** a gating condition — the helper mints tokens with Python stdlib from the ADC file, so gcloud need not be installed (it's only used as a fallback when the credential file isn't an `authorized_user` file).

**Probe failure handling** — when `api_configured == true` but `api_active == false`:
- When `AUTH_TOKEN_OK:0`, the token never minted — pick the message from `auth_failure_reason` (the probe's `AUTH_REASON:` line). Each reason has ONE correct fix; do NOT collapse them to a generic "no credentials" message:
  - `quota_missing` → `GSC quota project not set. Add "quota_project: <your-gcp-project>" to .seo-data/gsc/config.yaml, OR run "gcloud auth application-default set-quota-project <your-gcp-project>". Also ensure "gcloud services enable searchconsole.googleapis.com --project=<your-gcp-project>" has been run. Required to bill quota — without it calls return 403 SERVICE_DISABLED.`
  - `wrong_type` → `Your configured credential file is a service-account key. /bx:seo needs an authorized_user ADC file — run "gcloud auth application-default login --scopes=https://www.googleapis.com/auth/webmasters.readonly,https://www.googleapis.com/auth/cloud-platform". (Service accounts can't be added to GSC — open Google bug; authenticate as yourself.)`
  - `unreadable` → `Your configured adc_credentials_path is missing, unreadable, or incomplete on this machine. Check the path resolves here (is the synced Drive/OneDrive/Dropbox folder mounted?), or re-create the credential with "gcloud auth application-default login --scopes=...".`
  - `token_revoked` → `Google rejected the stored refresh token (<auth_failure_detail>). It was revoked, expired, or replaced by a newer login (Google caps live refresh tokens per client, and a password change revokes them). Re-auth with "gcloud auth application-default login --scopes=https://www.googleapis.com/auth/webmasters.readonly,https://www.googleapis.com/auth/cloud-platform" and re-copy the file to adc_credentials_path if you use one.`
  - `reauth_required` → `Google requires a fresh sign-in (<auth_failure_detail>) — a Workspace session-control policy expires these logins on a schedule, so this will recur. Re-auth with the same command as token_revoked.`
  - `client_invalid` → `The credential file names an OAuth client Google no longer accepts (<auth_failure_detail>). Re-create it with the gcloud login command above.`
  - `network` → `Could not reach Google's token endpoint (<auth_failure_detail>) after 3 attempts. The login is probably fine — do NOT re-auth. Check the connection/VPN/proxy and re-run /bx:seo.`
  - `mint_failed` (unclassified) → `Token mint failed (<auth_failure_detail>). Re-auth with "gcloud auth application-default login --scopes=..." and re-sync the credential file if you use adc_credentials_path.`
  - For every mint failure, add one line on baseline state so the user knows nothing was lost: `Index Coverage snapshots: <M> kept; none pruned (pruning only follows a successful write).` (`<M>` is Turn 1's snapshot count.)
  - `no_credentials` (or `AUTH_REASON` empty) → `No GSC credentials found. Either set "adc_credentials_path" in .seo-data/gsc/config.yaml (point it at an application_default_credentials.json — e.g. one in a synced Drive/OneDrive/Dropbox folder, for multi-machine use), OR run "gcloud auth application-default login --scopes=https://www.googleapis.com/auth/webmasters.readonly,https://www.googleapis.com/auth/cloud-platform". NOTE: use ADC (login as yourself), NOT a service account.`
- When `AUTH_TOKEN_OK:1` but `HTTP_STATUS` is an error, parse `error.code` + `error.status` per gsc-api-schema.md:
  - HTTP 401 → `Search Console API auth failed: 401 UNAUTHENTICATED. Re-run "gcloud auth application-default login" with the --scopes flag above (scope likely insufficient).`
  - HTTP 403 + error body mentions "SERVICE_DISABLED" or "quota project" → `Search Console API not enabled on quota project '<adc_quota_project>'. Run "gcloud services enable searchconsole.googleapis.com --project=<adc_quota_project>".`
  - HTTP 403 (other) → `Search Console API access denied: 403 PERMISSION_DENIED. The configured site_url '<X>' isn't accessible by your Google account. Verify property ownership in GSC > Settings.`
  - HTTP 200 but `site_url` not in `siteEntry` → `site_url '<X>' not in your verified GSC properties. Check the exact format at https://search.google.com/search-console > Settings.`
- Fall through to heuristic-only mode for this run.

### 1.6.4 — Heuristic-only fast-path (gsc_mode == "disabled")

When `gsc_mode == "disabled"`:

1. Check sentinel `.seo-data/.gsc-banner-shown`. If **absent**: emit the setup banner (see `gsc-ingestion.md` "Setup banner — Search Console API"). Touch the sentinel.
2. Set `gsc_mode_summary = "heuristic-only"` for Step 0's detected line.
3. Stash `section_1_banner = "⚠ No GSC data — code-only review. Recommendations cannot be traffic-prioritized. See .seo-data/gsc/README.md to enable GSC API audit."` for Section 1 rendering.
4. Skip to Step 2 (Mode Dispatch). No data ingestion needed.

### 1.6.5 — README + .gitignore (idempotent — runs whenever config.yaml exists)

If `.seo-data/gsc/config.yaml` exists (`api_configured == true` OR partial config detected):

**README**: if `.seo-data/gsc/README.md` is absent (from Turn 1 Glob), write the template's content block from `references/gsc-setup-readme-template.md` (extract between `## Template content (begin)` and `## Template content (end)` markers, inner-fenced block). If README exists, discard the optimistic template Read.

**.gitignore**: from the Turn 1 `Read .gitignore` result, Grep for sentinel start marker `# /bx:seo managed`. If absent, append:

```
# /bx:seo managed — do not edit between markers
.seo-data/gsc/
.seo-data/bing/
.seo-data/cache/
.seo-data/.gsc-banner-shown
# /end /bx:seo managed
```

The block covers `config.yaml` (which contains `site_url` — non-secret but property-identifying), the Bing exports (`.seo-data/bing/exports/` — same privacy class as the GSC exports) and the site-independent ranking-update cache (`.seo-data/cache/`). If `.gitignore` doesn't exist, create it with the sentinel block. Print `Added .seo-data/gsc/ to .gitignore (sentinel-marked block).` on first append; silent thereafter.

**Existing block missing a 2.20.0 line.** If the start marker is present but the block lacks `.seo-data/bing/` or `.seo-data/cache/`, insert the missing line(s) directly above `# /end /bx:seo managed` (Edit, never rewrite the block) and print `Added <path> to the /bx:seo block in .gitignore.` once.

**Bing exports without a GSC config.** This sub-step otherwise runs only when `config.yaml` exists; it also runs when Turn 1's `Glob .seo-data/bing/exports/*.csv` found files, so a Bing-only user's exports are ignored by git too. No README is written for `.seo-data/bing/` — like `.seo-data/gsc/exports/`, the folder is user-created and explained by the Step 0.5 interview (`references/site-profile.md`).

### 1.6.6 — Data ingestion (Turn 2)

Only fires when `api_active == true`. Skipped in heuristic-only mode.

#### 1.6.6a — Sitemap discovery + materialization

**Prefer the LIVE sitemap, not a repo-local file.** Modern frameworks generate the sitemap (Next.js `app/sitemap.ts`, CMS/DB-driven, build-time output) so a repo glob finds nothing or a stale copy — which silently empties the sitemap-orphan slice (sub-dim 14 deindex detection) and the URL-health probe. Resolve the sitemap from the deployed site instead.

**Step 1 — resolve the base URL** (first that yields a value):
1. `--url <base>` argument.
2. `config.yaml site_base_url`.
3. Derive from `config.yaml site_url`: `sc-domain:example.com` → `https://example.com`; a URL-prefix property (`https://example.com/`) → use as-is (strip trailing slash).
4. None → no base; live discovery is limited to an explicit `sitemap_url`.

**Step 2 — resolve the sitemap URL** (first that yields a value):
1. `config.yaml sitemap_url` (explicit override) → use directly.
2. **GSC `sitemaps.list`** (when `api_active`) — most authoritative. Run `gsc-parse-helper sitemaps-list "<site_url>"`; it prints submitted sitemaps as `<path>|<type>|<submitted_count>`. Pick the entry whose host matches the base URL (or the first `sitemap`-type entry). Non-fatal: `sitemaps_found:0` / error → fall through.
3. **`robots.txt` `Sitemap:` directive** — `WebFetch <base>/robots.txt` (or `curl`), take the first `Sitemap:` line's URL.
4. **Conventional** — `<base>/sitemap.xml`, then `<base>/sitemap_index.xml`.
5. **Repo-local fallback** — Turn 1's `Glob **/sitemap.xml` result (the old behavior; covers truly static sites + offline runs with no base).

**Step 3 — materialize (after Turn 2a, so Q3 is available for the orphan slice).** Once Q3's cache file exists, call the helper once:

```bash
gsc-parse-helper sitemap-urls "<resolved_sitemap_url>" "<base_or_->" "$TMPFILE_SITEMAP" "<q3_cache_file>" 100
```

It writes ALL `<loc>` URLs (deduped, document order; sitemapindex + `.gz` + relative-URL aware) to `$TMPFILE_SITEMAP` (a `mktemp` file — kept out of the model context), and prints `sitemap_urls:<N>`, `source:<url>`, `is_index:<0|1>`, then up to 100 sitemap-orphan URLs (in the sitemap but NOT in Q3's `url_impressions_map`) under `--- orphans ---`. Capture:
- `sitemap_url_count = N` and `$TMPFILE_SITEMAP` path → for Step 3.2 URL probe + the footer.
- the `--- orphans ---` list (≤100) → the Turn 2b sitemap-orphan slice (replaces the old in-context set computation).

When the repo-local fallback was used (no base, static file): pass the local path as `<resolved_sitemap_url>` — the helper reads `file://`? No — for a local file, skip the helper and use the legacy `Read`-parse path. (Helper fetch is for `http(s)` URLs.)

If no sitemap resolves at all: `sitemap_url_count = 0`, orphan slice is skipped, and the footer states **explicitly** `Sitemap: none discovered (tried sitemap_url / GSC sitemaps.list / robots.txt / <base>/sitemap.xml / repo glob) — orphan slice + URL probe skipped` (NOT a silent skip).

**Pre-Turn-2 known-bad-urls parse.** If Turn 1's optimistic `Read .seo-data/gsc/known-bad-urls.txt` returned content (file exists, non-empty after stripping), parse it line-by-line:

- Split on newlines
- Trim leading/trailing whitespace per line
- Skip lines that are blank OR start with `#` (comment lines)
- Validate each remaining line looks like a URL (`http://` or `https://` prefix — silently drop lines that don't, with a footer note `Skipped N lines from known-bad-urls.txt that didn't look like URLs`)
- Deduplicate (preserve first-occurrence order)
- Take first 100 entries (cap — raised from 50 after the S34 burakarik6 dogfood surfaced ~100-URL paste sizes from GSC validation-failed emails; 100 fits the shared 100-slot bucket cleanly, letting a user with a hot deindex incident paste up to 100 URLs and consume the entire user/orphan bucket without splitting across runs)

**If file content exceeds the 100-entry cap**, emit a top-level banner in the report's Suggested Next Actions section (NOT just a footer note): `⚠ known-bad-urls.txt has <N> URLs; only the first 100 were inspected this run. To process the remaining <N-100>, either re-run /bx:seo after removing the inspected URLs from the file, OR wait a day and re-run (URL Inspection daily quota is 2,000/property — 100/run leaves 1,900 headroom for other usage).` The banner makes the partial coverage explicitly visible — buried in the footer it's easy for the user to miss.

Result: `user_supplied_urls` list, in shared context. Used by Turn 2b URL selection as the 4th URL Inspection slice — see `references/gsc-api-queries.md` "URL Inspection — selection algorithm" 4-slice mix. If the file is absent or all lines are blank/comments, `user_supplied_urls` stays empty; sitemap-orphan claims the full 100-slot bucket in Turn 2b.

**Token minting (NOT reused across calls).** There is no "token cache in shared context." Shell state does **not** persist across Bash tool calls, and the token is never surfaced to the orchestrator anyway — so a token minted in Turn 1 cannot be carried into Turn 2. **Every API-hitting Bash call mints its own token, in-call, via `gsc-parse-helper`:**

- **Turn 2a (Search Analytics curl):** the `gsc-cache.md` cache wrapper runs `gsc-parse-helper auth-token` in its cache-miss branch, captures the token + quota project into shell vars (never echoed), and uses them in the same call. Cache hits mint nothing.
- **Turn 2b (URL Inspection):** `gsc-parse-helper inspect-batch` mints internally via `resolve_credentials()` — the token never leaves the Python process.

Both resolve the same credential (env → `config.yaml adc_credentials_path` → default ADC path) and mint with stdlib (no gcloud spawn, no `jq`). Minting is free and fast (a refresh-token grant), so re-minting per call costs nothing against API quota.

**Every Turn 2 curl call MUST include both headers:** `Authorization: Bearer $TOKEN` AND `x-goog-user-project: $QUOTA_PROJECT`. Omitting the quota-project header returns 403 SERVICE_DISABLED even when auth is otherwise valid.

**Cache-aware dispatch.** Each curl call wraps in the cache pattern from `references/gsc-cache.md` "Cache wrapper" — 24h TTL, atomic write, skip-cache-on-non-200. The wrapper checks `.seo-data/gsc/cache/<prefix>-<hash>.json` and returns the cached body on hit (printing `CACHE_STATUS:HIT` as first line), else issues a fresh curl and writes the response atomically on HTTP 200 (printing `CACHE_STATUS:MISS http=<code>`). The orchestrator parses the first line for footer stats and treats the rest of stdout as the JSON body. **Cache bypass:** when `$ARGUMENTS` includes `--no-cache`, set `NO_CACHE=1` in the per-call environment before invocation — the wrapper skips the lookup but still writes fresh responses to cache.

**Turn 2a — Performance (3 parallel cache-or-curl calls)** for Q1 (queries digest) + Q2 (pages digest) + Q3 (`url_impressions_map`), using templates from `references/gsc-api-queries.md`. Per-call substitutions: `<<LOOKBACK_DAYS>>`, URL-encoded `site_url` (`:` → `%3A`, `/` → `%2F` per `gsc-api-schema.md`), and the per-Q cache filename prefix (`sa-q1`/`sa-q2`/`sa-q3`). Each call uses the `references/gsc-cache.md` "Cache wrapper" bash block — fully shown there, NOT inlined here. The fresh-path curl inside the wrapper is:

```
curl -s -w '%{http_code}' -o "$TMP" -X POST \
  -H "Authorization: Bearer $TOKEN" \
  -H "x-goog-user-project: $QUOTA_PROJECT" \
  -H "Content-Type: application/json" \
  -d '<JSON_BODY>' \
  "https://www.googleapis.com/webmasters/v3/sites/<SITE_URL_ENCODED>/searchAnalytics/query"
```

**Same turn — trends (one helper call, in parallel with Q1–Q3).** Q1–Q3 each have one dimension and one window, so they can't show two pages competing for one query or a page losing clicks over months. The helper makes those 6 Search Analytics calls itself (query×page over the lookback window, three 28-day page windows ending at the same `endDate`, and — 2.20.0 — query×page for the newest and previous 28-day windows, for the AI-Overview segmentation), mints its own token, and caches each response for 24h as `sa-trend-*.json` in the same cache directory (evicted with the other `sa-*` files):

```bash
ST=$(mktemp -t seo-sa-trends-XXXXXX.json); PYTHONIOENCODING=utf-8 PYTHONUTF8=1 gsc-parse-helper sa-trends .seo-data/gsc/cache "<SITE_URL_RAW>" "<CURRENT_DATE>" <LOOKBACK_DAYS literal> "<site_profile.brand_terms, comma-separated, or empty>" --out "$ST"; echo "--- sa-trends json ---"; cat "$ST"; rm -f "$ST"
```

`--no-cache` → prefix `NO_CACHE=1`. Output: `sa_trend_calls:` with 6 statuses (`hit` / `miss` / `error:<code>`), then `--- cannibalization ---` and `--- content decay ---` sections (top 20 each), plus (2.20.0, in the `--out` JSON) `ctr_segments` (CTR and position now vs previous for AI-Overview-prone queries — question-form or ≥ 6 words — vs the rest) and `ai_overview_compression` (pages whose CTR fell ≥ 20% while position held and most impressions are AIO-prone). Both go to `seo-gsc-insights` in Step 5; they turn what would read as `ctr_loss` into the info-only `ai_overview_compression` finding instead of "rewrite the title" advice. Exit 4 / `AUTH_ERROR:` → footer-note `Trends skipped (<reason>)` and continue; an `error:` status skips only the signal that call fed. These feed sub-dims 15 (`cannibalization`) and 16 (`content_decay`) in `gsc-ingestion.md`. Footer: `Trends: <N> cannibalized queries, <M> decaying pages (sa-trend cache <hits>/6).`

**Turn 2b — URL Inspection (single helper invocation, internally parallel)** — fires after Turn 2a since URL selection uses Q3's output. Compute the URL inspection budget per `gsc-api-queries.md` "URL Inspection — selection algorithm" (top 80 by impressions from Q3 + 20 git-changed paths from Step 1.5 resolved via `page_type_map` + shared 100-slot bucket of user-supplied URLs from `.seo-data/gsc/known-bad-urls.txt` (up to 100) + **sitemap-orphan URLs from the `--- orphans ---` list emitted by Step 1.6.6a's `sitemap-urls` call** (already filtered to sitemap entries not in `url_impressions_map`, in document order; filling whatever the user-supplied slice doesn't claim); dedup precedence impressions > git > user-supplied > sitemap-orphan; hard cap 200). The orphan list is now computed by the helper from the LIVE sitemap (Step 1.6.6a) — not from a repo-local file — so it is non-empty for generated/dynamic sitemaps.

**Canonical dispatch path: single Bash invocation of `gsc-parse-helper inspect-batch`.** The helper handles parallel HTTP via `ThreadPoolExecutor` (6 workers + 3-retry exponential backoff on 429/5xx — lowered from 20 after the S35 code-review found 20 workers burst well past GSC's per-property rate limit), per-URL cache check (7d TTL on `ui-*.json` files since `coverageState` is weeks-stable — see `gsc-cache.md` "TTL policy" for the split-TTL rationale), atomic write via `.tmp` + `os.replace`, and never-cache-non-200. Per-URL cache files match `gsc-cache.md`'s key strategy exactly (`ui-<sha1(site_url|inspection_url)>.json`) — so partial cache hits across runs interoperate cleanly.

```bash
# 1. Write the resolved URL list to system temp — NEVER under .seo-data/gsc/
#    (disk-write boundary; see "Helper script" subsection below).
TMPFILE_URLS=$(mktemp -t gsc-inspect-urls-XXXXXX.txt)
printf '%s\n' "${URL_LIST[@]}" > "$TMPFILE_URLS"

# 2. Dispatch — single Bash call, helper parallelizes internally.
#    The helper mints its own token via resolve_credentials() (config.yaml
#    adc_credentials_path → synced file → default ADC), so NO token is passed
#    in — it never leaves the helper process.
NO_CACHE="${NO_CACHE:-0}" \
PYTHONIOENCODING=utf-8 PYTHONUTF8=1 \
gsc-parse-helper inspect-batch \
  .seo-data/gsc/cache \
  "$CONFIG_SITE_URL" \
  "$TMPFILE_URLS"
INSPECT_RC=$?

rm -f "$TMPFILE_URLS"
echo "INSPECT_EXIT:$INSPECT_RC"
```

**Failure handling — do NOT read a credential failure as "zero findings."** If `inspect-batch` exits non-zero (`INSPECT_EXIT` ≠ 0) OR its stdout contains a line `inspect_batch_error:<reason>` (instead of `total_attempted:<N>`), the URL Inspection signal **failed** for this run — it did NOT find zero indexed pages. Treat it as a skipped signal: footer-note `URL Inspection failed (<reason>) — indexing findings (incl. sub-dim 14 deindex_regression) unavailable this run`, surface the matching Step 1.6.3 remediation for `<reason>` (any reason in the Step 1.6.1 `auth_failure_reason` list; quote the `AUTH_DETAIL:` line when present), and do NOT emit sub-dim 1-9/14 findings or write a snapshot from an empty cache. Performance (Turn 2a) and heuristic findings are unaffected. (A genuine zero-result run prints `total_attempted:0` with exit 0 — distinct from this failure marker.)

**Helper output** (machine-parseable, parsed by the orchestrator for footer + Step 1.6.7 cluster aggregation):

```
total_attempted:194
cache_hits:152
cache_misses:42
http_errors:0
--- cluster_counts ---
  submitted_indexed: 104
  not_found_404: 48
  discovered_not_indexed: 17
  ...
--- errors ---           # only when http_errors > 0
  <url>|http=429|<error body excerpt>
  ...
```

The full per-URL cluster classification (with `pageFetchState` joint key per `gsc-api-queries.md` lookup table) happens in Step 1.6.7 via the existing `clusters` subcommand walking `ui-*.json` cache files. The helper's `cluster_counts` preview is `coverageState`-only — sufficient for the footer summary but NOT a replacement for the full classification pass.

**Why a helper subcommand and not N parallel Bash curl calls.** S31 cont.² + S34 dogfoods both surfaced the same failure mode: orchestrators wrote ad-hoc Python scripts (`_parse_clusters.py`, `_inspect_batch.py`) into `.seo-data/gsc/` to bundle the dispatch (perceived as "more efficient than 200 parallel bash invocations" — true, but disk-write-boundary-violating). Shipping the dispatch as a canonical helper subcommand closes the spec-shaped hole that improvisation kept filling. See "Helper script" subsection below for the broader rule.

**Note:** `siteUrl` in the URL Inspection request body is a **raw field** (no URL encoding) — distinct from Search Analytics where it's a path param. The helper handles this internally; orchestrator just passes `$CONFIG_SITE_URL` as the second argument.

**Per-call cache stats capture (Turn 2a Search Analytics only).** For each Q1/Q2/Q3 call, record `cache_status: hit | miss` from the cache wrapper's first-line output (the wrapper emits no age field — `CACHE_STATUS:HIT` or `CACHE_STATUS:MISS http=<code>`; see `gsc-cache.md` "Cache wrapper"). Aggregate into `{cache_hits, cache_misses, miss_call_tags: [<q-tag>...]}` for the Step 1.6.12 footer line.

**Aggregate cache stats capture (Turn 2b URL Inspection).** The `inspect-batch` helper emits batch-aggregate stats only — no per-URL CACHE_STATUS markers — because per-URL cache decisions happen inside the helper's `ThreadPoolExecutor` workers and aren't surfaced individually (a deliberate trade-off when the helper replaced the prior N-parallel-Bash-curl dispatch — see SKILL.md Step 1.6.6 Turn 2b for the rationale). Parse `cache_hits:N / cache_misses:M / http_errors:E / total_attempted:T` from the helper's stdout and feed those four scalars into the same Step 1.6.12 footer line. `miss_call_tags` is **N/A for URL Inspection** — the footer renders the aggregate count without per-URL tags for this signal (a `miss_call_tags` line for URL Inspection would have to list potentially hundreds of URLs and isn't useful at that scale). _code-review finding #13._

Quota tracking (both tiers): cache hits don't count against the 2,000/day URL Inspection quota — only `cache_misses` consume quota.

Step 1.6 total: 3 turns max (Turn 1 detection + Turn 2a Performance + Turn 2b Inspection). Heuristic-only mode finishes after Turn 1. Full-cache-hit run (all 203 calls served from cache) consumes zero API quota and shaves several seconds off wall time.

### 1.6.7 — Parse outputs into digests

After Turn 2 returns, walk results per `references/gsc-ingestion.md` "API ingestion → Digest shape":

**Search Analytics output (Q1+Q2+Q3)**:
- API returns numeric fields as **native JSON numbers** (no cast needed).
- Map API row fields → digest field names: `keys[0]` → `query` (Q1) or `url` (Q2/Q3); `impressions` / `clicks` / `ctr` / `position` passthrough.
- Apply client-side filters: Q1 keeps `impressions >= 100 AND position BETWEEN 5.0 AND 20.0`; Q2 keeps `impressions >= 10`. Sort by impressions desc, take top 50.
- Q3's full result becomes `url_impressions_map`. **Silent truncation at rowLimit=25000** for sites with >25k URLs (documented in `gsc-api-schema.md`).
- **Cap-hit capture**: for each of Q1/Q2/Q3, record `rows_received` (len of `rows` array) and `rowLimit_requested` (what the call sent). Stash as `{q1: {received, limit}, q2: {...}, q3: {...}}` for Step 1.6.12 footer rendering. Cap-hit = `received == limit`, surfaces as a truncation warning. False-positive case (sample size genuinely equals limit) is accepted — the warning is "likely truncated", actionable as a follow-up pagination probe, not a hard error.

**URL Inspection output**:
- Walk each `inspectionResult.indexStatusResult`, apply the `coverageState` + `pageFetchState` joint lookup table from `gsc-api-queries.md` to assign each URL to a sub-dim 2-9 cluster (or "no finding" / "Other" bucket).
- Carry per-URL diagnostic fields (`lastCrawlTime`, `googleCanonical`, `userCanonical`, `crawledAs`, `indexingState`, `robotsTxtState`) into `evidence` for cluster findings.

**Failure modes** (all log to footer, never block):
- API call returns 4xx/5xx → parse `error.code` + `error.status` per `gsc-api-schema.md`; that signal skipped
- URL Inspection 429/5xx → `inspect-batch` retries each affected URL up to 3× with exponential backoff internally; URLs that exhaust retries surface under the helper's `--- errors ---` section — count succeeded vs errored in footer (no global batch abort)
- API schema drift (unmapped `coverageState`) → "Other" bucket, footer note

Track `total_count` per cluster source. API path: `total_count` = inspected-URL-count (not site-wide). Sub-dim 1 (`indexing_coverage` site-wide aggregate) is NOT emitted in API-only mode — surface as info-only footer instead.

### 1.6.8 — Build cross-subagent maps

After all parsing complete:

- **page_type_map**: `{url → page_type}` over the union of URLs from:
  - Top-50 URLs from Q2 Pages digest (NOT Q3's uncapped map)
  - Inspected URLs from URL Inspection batch
  - Sitemap URLs (Step 3.2)
  Classification per `gsc-ingestion.md` "page_type_map sources".
- **url_impressions_map**: `{url → impressions}` from Q3's output. Passed to all subagents for `traffic_weight` lookups in Step 6 ranking.

### 1.6.9 — Freshness annotation (API path is real-time)

Set `freshness_summary` to a static footer line:

```
GSC API path: real-time view of GSC's pipeline (typically ~2-day lag from real-world events).
```

No per-source freshness check needed — the API returns the live state of GSC.

### 1.6.10 — Compute mode summary fragment (consumed by Step 0)

| `gsc_mode` | Step 0 fragment example |
|---|---|
| `enabled` | `Mode: heuristic + GSC (Search Console API — 194 URLs inspected, 3 perf queries)` |
| `disabled` | `Mode: heuristic (no GSC data — see one-time setup banner above)` |

### 1.6.11 — Pass to all dispatched subagents (Step 5 shared context)

The orchestrator's Step 5 shared-context block (passed to all subagents) gains a GSC section:

```
GSC Mode: <enabled | disabled>

When gsc_mode == "enabled":
- Source: Search Console API (site_url=<x>, lookback_days=<N>)
- Performance: queries digest <top-50 records>; pages digest <top-50 records>
- Indexing: <up to 9 sub-dim clusters from URL Inspection>, each with total_count + affected_urls + per-URL evidence
- page_type_map: {<url>: <page_type>, ...}
- url_impressions_map: {<url>: <impressions>, ...}   ← used for traffic_weight lookups
- Trends: the `sa-trends` cannibalization + content decay sections verbatim (≤ 40 lines; omit when skipped)
- URL Inspection: inspected=<N>/<budget>, with diagnostic breakdown
- API call failures: [{endpoint, http_status, error_status}, ...] (omit when none)

When gsc_mode == "disabled":
- gsc_mode: disabled
- (no further fields — subagents have no action to take on the specific blocker; the audit reason lives in Step 1.6.12 footer instead)
```

**Primary consumer:** `seo-gsc-insights` subagent (dispatched as 4th parallel Agent call in Step 5 when `gsc_mode: enabled`). Other 3 subagents use `url_impressions_map` for traffic_weight when ranking their own findings.

### 1.6.12 — Footer addition

Append to Step 5's footer (after the Step 1.5.7 git-history line):

```
GSC mode: <enabled | disabled>. <source detail when enabled>
<freshness line — "real-time view of GSC's ~2-day-lagged pipeline" when enabled; absent when disabled>
<URL Inspection status when api active — "Inspected N/M URLs; quota remaining ~Y/2000 today">
<GSC API cache when api active — see "Cache stats line" below>
<Search Analytics rows when api active — "Search Analytics rows: Q1 <N1>/<L1>, Q2 <N2>/<L2>, Q3 <N3>/<L3> (rowLimit cap). ✓ no truncation" OR "⚠ Q<X> hit rowLimit cap — likely truncated; consider raising rowLimit or paginating with startRow for fuller coverage. Q3 cap-hit affects url_impressions_map completeness → URLs outside top-25k get traffic_weight=1.0 fallback in Step 6.6 ranking">
<API call failures, if any — one line per failed call with HTTP status + error_status>
```

**Cache stats line — canonical example** (full variant set in `references/gsc-cache.md` "Footer line" — full-hit / partial-hit / full-miss / bypass forms):

```
GSC API cache: 83/103 hits (split TTL: 24h on sa-*, 7d on ui-*; 20 fresh calls — typically new URLs from this run's git scan). Use --no-cache to force refresh.
```

**Search Analytics row line — examples:**

Healthy (no truncation):
```
Search Analytics rows: Q1 1304/25000, Q2 1304/25000, Q3 1304/25000 (rowLimit cap). ✓ no truncation.
```

Suspicious (orchestrator improvised to API default of 1000, OR site has exactly 1000 unique queries):
```
Search Analytics rows: Q1 1000/1000, Q2 1000/1000, Q3 1304/25000 (rowLimit cap). ⚠ Q1+Q2 hit rowLimit cap — likely truncated. If site has ≤1000 unique queries/pages this is genuine; otherwise raise rowLimit in the request body or paginate with startRow.
```

Truncated url_impressions_map (large site):
```
Search Analytics rows: Q1 18400/25000, Q2 25000/25000, Q3 25000/25000 (rowLimit cap). ⚠ Q2+Q3 hit rowLimit cap — likely truncated. Q3 truncation affects url_impressions_map completeness → URLs outside top-25k by impressions get traffic_weight=1.0 fallback in Step 6.6 ranking (rankings still work but lose some traffic-prioritization signal). Pagination via startRow not yet implemented; revisit when a dogfood surfaces this on a real site.
```

In heuristic-only mode, render only: `GSC mode: disabled. Reason: <blocker from 1.6.3>.` — the Section 1 banner carries the user-facing call to action; the footer line is a machine-readable audit record. No cache stats line in heuristic-only mode (nothing to cache).

Quota tracking is approximate (the API doesn't expose a precise counter — back-of-envelope: `2000/day per property minus cache_misses this run`). Cache hits do NOT consume quota and should not be counted toward the daily total.

### 1.6.13 — Snapshot write + regression diff (sub-dim 14 emission)

Only fires when `api_active == true` AND Turn 2b URL Inspection produced ≥1 result. The early-warning loop that catches deindex events before Google emails the user. See `references/gsc-ingestion.md` sub-dim 14 (`deindex_regression`) for the finding shape and transition table.

#### 1.6.13.1 — Write current run's snapshot

After Turn 2b parsing completes (Step 1.6.7's URL Inspection output walk), the orchestrator has the cache directory full of `ui-<hash>.json` files for this run. Write a snapshot via the helper:

```bash
RUN_TIMESTAMP=$(date -u +%Y-%m-%dT%H%M%S)
COMMIT_SHA7=$(git rev-parse --short HEAD 2>/dev/null || echo "no-git")
SNAPSHOT_PATH=".seo-data/gsc/snapshots/${RUN_TIMESTAMP}-${COMMIT_SHA7}.json"

PYTHONIOENCODING=utf-8 PYTHONUTF8=1 gsc-parse-helper \
  snapshot-write \
  .seo-data/gsc/cache \
  "$RUN_TIMESTAMP" \
  "$COMMIT_SHA7" \
  "$CONFIG_SITE_URL" \
  "$SNAPSHOT_PATH"
```

The helper reads the `ui-*.json` entries for **this run's URLs only** (the `last-inspect-run.json` manifest `inspect-batch` writes into the cache dir; without a manifest it falls back to every cached `ui-*` file), extracts `{inspectionUrl: coverageState}` pairs, wraps with metadata (`run_timestamp`, `commit_sha`, `site_url`, `inspection_count`), and writes atomically. Schema documented in `references/gsc-parse-helper.py` `snapshot-write` subcommand.

**Retention runs here, and only here.** After a successful write the helper applies the retention rule: the newest 5 snapshots are always kept, and older ones are removed once their filename date is more than 180 days old. It prints `snapshots_pruned:<n>` and `snapshots_retained:<m>` for the footer. A run that never reaches this step (auth failure, heuristic-only mode, inspection failure) deletes nothing.

Failure handling: if the helper exits non-zero (`snapshot_write_failed:no_inspections_in_cache`, or a write permission failure), footer-note `Snapshot write failed: <reason>. Regression detection skipped this run; subsequent runs will compare against the prior snapshot.` and continue. Never block. An empty snapshot is refused on purpose: it would become the next run's baseline and hide every regression.

#### 1.6.13.2 — Find previous snapshot

Turn 1's batch already produced the most-recent prior snapshot filename (via `ls .seo-data/gsc/snapshots | sort | tail -1`). After Step 1.6.13.1 wrote the new snapshot, the orchestrator now picks the **second-most-recent** entry to use as the prior snapshot for diffing. From shared context:

```
PREV_SNAPSHOT_FILE = <output of: ls .seo-data/gsc/snapshots | sort | tail -2 | head -1>
```

When `PREV_SNAPSHOT_FILE` is empty (this is the first snapshot ever written for the property): set `regression_mode = "first_run"`, skip Step 1.6.13.3, emit footer line `Index Coverage snapshots: first run for this property. Regression detection activates on next /bx:seo run.` and proceed to Step 2.

When `PREV_SNAPSHOT_FILE` equals current snapshot's filename (orchestrator just wrote a new snapshot AND it's the only file): same first-run handling — Turn 1's `ls | sort | tail -1` ran BEFORE the new snapshot was written, so a second-most-recent file genuinely doesn't exist.

#### 1.6.13.3 — Run regression diff

```bash
PYTHONIOENCODING=utf-8 PYTHONUTF8=1 gsc-parse-helper \
  regression \
  "$SNAPSHOT_PATH" \
  ".seo-data/gsc/snapshots/$PREV_SNAPSHOT_FILE"
```

The helper emits machine-parseable output:

```
transitions_total:<N>
critical_transitions:<count of indexed → 5xx>
high_transitions:<count of other negative transitions>
recoveries:<count of not-indexed → indexed>
no_change_count:<count of URLs unchanged>
previous_run_date:<YYYY-MM-DD>
previous_commit:<sha7>
current_commit:<sha7>
--- transitions ---
<url>|<prev_state>|<current_state>|<transition_class>
...
--- path_clusters ---
<prefix>|<count>
...
--- count_deltas ---
<coverage_state>|<previous_count>|<current_count>|<delta>
...
```

**What counts as indexed.** `Submitted and indexed` AND the indexed-with-caveat states (`Indexed, not submitted in sitemap`, `Indexed, though blocked by robots.txt` — the `indexed_info` cluster). A URL moving between them is not a transition: dropping a page from the sitemap does not deindex it.

#### 1.6.13.4 — Emit sub-dim 14 finding (when transitions detected)

When `transitions_total > 0`, the orchestrator constructs a sub-dim 14 finding per `references/gsc-ingestion.md` sub-dim 14 entry (severity, certainty, evidence schema, recommended_action tiers). Cross-link to related findings in this run's pool:

- When `Page with redirect` transitions present → cross-link to sub-dim 5 (`redirect_hygiene`) finding (the locale-prefix-cluster diagnosis is in sub-dim 5)
- When `Not found (404)` transitions present → cross-link to sub-dim 4 (`not_found_404`) finding
- When `Server error (5xx)` transitions present → cross-link to sub-dim 9 (`server_errors`) finding

Path-cluster evidence: when `path_clusters` output has ≥1 entry, include in evidence + run git-correlation against Step 1.5's digest (for each cluster prefix, scan touched-files list for paths matching the prefix when resolved via `page_type_map`; attach matching commits as `git_correlation` evidence, max 3 commits per cluster).

**Update overlap (2.20.0).** The orchestrator computes `update_overlap` for this finding itself (the subagent never sees it), over the window from `previous_run_date` to today, with the cached history Step 1 refreshed:

```bash
UO=$(mktemp -t seo-uw-overlap-XXXXXX.json); PYTHONIOENCODING=utf-8 PYTHONUTF8=1 gsc-parse-helper update-windows --cache .seo-data/cache/ranking-updates.json --overlap "<previous_run_date>,<RUN_DATE>" --out "$UO"; cat "$UO"; rm -f "$UO"
```

Set `update_overlap` from the result's `overlap.update_overlap` list (`null` when Step 1's `update_windows` was unavailable — unknown, not `[]`). When it holds a `core` or `spam` update **and** the transitions are quality-class (to crawled/discovered – currently not indexed), add the sub-dim 14 note from `gsc-ingestion.md` to `recommended_action` (the update may be Google's reassessment — weigh `git_correlation` before reverting anything). **Never soften 5xx, 404 or redirect transitions on this ground** — they are mechanical, and an update does not explain them. `evidence` gains `Window overlaps Google <name> (<start> – <end|ongoing>)` either way.

The finding is added directly to the findings pool used by Step 6 ranking. Source: `"gsc"`. `score_impact: 0` (Step 6.0a enforcement applies as for all GSC findings).

#### 1.6.13.5 — Inflection-point footer lines (independent of finding emission)

When prior snapshot exists, render footer lines for the top-3 reason-category count deltas. Walk `count_deltas` from helper output, take top 3 by absolute delta:

```
Page-with-redirect count: 838 (delta +47 since previous run on 2026-05-13 [commit 5a441d1]). ⚠ Climbing fast — consider running /bx:seo with --plan to triage.
Crawled-not-indexed count: 142 (delta -8 since previous run). Improving.
Not-found-404 count: 23 (delta 0 since previous run). Stable.
```

Warning threshold (⚠): absolute delta ≥ 20 URLs OR relative delta ≥ 10% of prior count. Below threshold: render without warning.

Recovery footer line (when `recoveries > 0`):

```
Index Coverage recoveries: <N> URLs returned to an indexed state since previous run. ✓
```

Snapshot stats footer line (always rendered when prior snapshot exists):

```
Index Coverage snapshots: 1 written (.seo-data/gsc/snapshots/<filename>); <snapshots_retained> retained, <snapshots_pruned> pruned (newest 5 always kept, others after 180 days); compared against <previous filename>.
```

#### 1.6.13.6 — Same-commit dedup interaction

If the same-commit dedup rule in Step 7 (history append) skips writing a new `docs/seo-history.md` row because the previous run was on the same commit, the snapshot is **still written** (Step 1.6.13.1 doesn't dedup by commit — every run writes its own snapshot). Regression diff in Step 1.6.13.3 compares against the prior snapshot regardless of commit. This is correct: the snapshot is a coverage-state observation at a point in time, not a score audit. Same-commit reruns can still show drift if GSC's pipeline crawled new state between the two runs.

### 1.6.14 — Watchpoint check (Group D — phase-applied recheck banners)

Fires when `api_active == true` AND `.seo-data/gsc/watchpoints.json` is non-empty (parsed in Turn 1's optimistic Read). Must run AFTER Turn 2a so Q2 pages digest is available for metric comparison.

```bash
RUN_DATE=$(date -u +%Y-%m-%d)
# Q2 cache filename: deterministically derived from the Q2 cache key inputs
# (see references/gsc-cache.md "Cache key strategy → Search Analytics").
# DO NOT use `ls sa-q2-*.json | head -1` — multiple sa-q2 files accumulate
# (cache key includes endDate, shifts daily; sa-* eviction at 7d) and `ls`
# sorts by sha1 filename, picking a random old file rather than today's.
# _code-review finding #1._
#
# LOOKBACK_DAYS: the orchestrator MUST substitute the literal value parsed
# from config.yaml in Step 1.6.2 (default 90) before invoking this block.
# Do NOT rely on a `${LOOKBACK_DAYS:-90}` env default — shell state does not
# persist across Bash tool calls (the same impossibility that broke token
# reuse pre-S39), so an env var exported in Turn 2a is gone here. A literal
# mismatch with Turn 2a's value makes the recomputed hash miss Turn 2a's
# actual cache file and every watchpoint silently resolves as no_data.
LOOKBACK_DAYS=<literal lookback_days from Step 1.6.2 config parse, e.g. 90>
END_DATE=$(date -u +%Y-%m-%d)
START_DATE=$(date -u -d "${LOOKBACK_DAYS} days ago" +%Y-%m-%d 2>/dev/null || \
             python -c "import datetime; print((datetime.date.today() - datetime.timedelta(days=${LOOKBACK_DAYS})).isoformat())")
Q2_KEY="${CONFIG_SITE_URL}|${END_DATE}|${START_DATE}|page|25000|web"
Q2_HASH=$(printf '%s' "$Q2_KEY" | sha1sum | cut -d' ' -f1)
Q2_CACHE_FILE=".seo-data/gsc/cache/sa-q2-${Q2_HASH}.json"

PYTHONIOENCODING=utf-8 PYTHONUTF8=1 gsc-parse-helper \
  watchpoint-check \
  .seo-data/gsc/watchpoints.json \
  "$Q2_CACHE_FILE" \
  "$RUN_DATE"
```

(The `date -u -d "N days ago"` form is GNU-find specific; the `python -c` fallback covers BSD/macOS where `-d` semantics differ. `sha1sum` is portable; on macOS use `shasum` if `sha1sum` is unavailable: `printf '%s' "$Q2_KEY" | shasum | cut -d' ' -f1`.)

The helper:
- Auto-evicts watchpoints older than 90 days (writes the trimmed file back).
- For each remaining watchpoint past its `expected_recheck_date`, compares baseline metric (impressions/ctr/position from the apply-time finding) against current Q2 data for the same URL.
- Emits machine-parseable `due` records with `status ∈ {improved, unchanged, regressed, no_data}` (see helper docstring).

**Orchestrator behavior**:
- Parse `watchpoints_active`, `watchpoints_due`, `watchpoints_evicted` for the footer line.
- Stash `due` records for Step 7 banner rendering (one banner per `due` watchpoint in Suggested Next Actions — see Step 7 "Watchpoint banner format").
- When `watchpoints_due == 0`, no banners; footer-line still emits the active count.

**Update-window annotation (2.20.0).** A core or spam update can move a watched URL with no change on the site, so a verdict measured across a rollout says nothing about the fix. When `watchpoints_due > 0` and Step 1's `update_windows.status` is not `unavailable`, run one Bash call that checks every due watchpoint's measurement window — from its apply date to `RUN_DATE` — against the cached update history (Step 1 just refreshed it, so this is offline):

```bash
# One line per due watchpoint, literal dates substituted (no shell loop — keep every
# command a plain allowed-tools match). Repeat the line for watchpoint 2, 3, ...
UO=$(mktemp -t seo-uw-overlap-XXXXXX.json); PYTHONIOENCODING=utf-8 PYTHONUTF8=1 gsc-parse-helper update-windows --cache .seo-data/cache/ranking-updates.json --overlap "<apply_date_1>,<RUN_DATE>" --out "$UO"; echo "OVERLAP_WINDOW:<apply_date_1>,<RUN_DATE>"; cat "$UO"; rm -f "$UO"
```

Set `update_overlap` on each due record from the result's `overlap.update_overlap` list (empty list when none overlap). Verdict rule:
- `regressed` or `unchanged` with a non-empty `update_overlap` → the verdict becomes **`inconclusive`** and the banner says `inconclusive — overlaps <update names>`, never "fix failed" or "backfired". The metric moved (or didn't) during a rollout; re-check on a run whose window is clear of it.
- `improved` with a non-empty `update_overlap` → keep `improved`, add `(overlaps <update names> — part of the gain may be the update)`.
- `no_data` is unchanged; append the overlap names when present.
- `update_windows` unavailable → verdicts stand as the helper returned them; the footer line below adds `update overlap not checked`.

The watchpoint itself is not evicted or rewritten by this — the annotation lives only in this run's banners and footer.

**No-prior-watchpoints case**: file absent or empty `watchpoints` array. Helper emits `watchpoints_active:0 / watchpoints_due:0 / watchpoints_evicted:0` and exits cleanly. Orchestrator skips Step 7 banner rendering for watchpoints.

**Footer line** (always rendered when api_active):

```
Watchpoints: 3 active (1 due this run, evaluated against Q2 pages digest); 0 evicted (90-day rotation).
```

With an overlap: `Watchpoints: 3 active (2 due this run; 1 inconclusive — overlaps <update name>); 0 evicted (90-day rotation).`

### 1.6.15 — User-supplied Search Console exports (UI-only reports)

Runs whenever Turn 1's `Glob .seo-data/gsc/exports/*.csv` found files — independent of `gsc_mode` (a user without API access can still export from the UI). Step 0.5 asks for these; this step consumes them.

Identify each CSV by its header row (read only the first 60 lines of each file — exports can be large):

| Export | Recognised by | Digest passed to subagents (≤15 lines each) |
|---|---|---|
| Generative AI performance report → Pages | a page/URL column + an impressions column, and the file name or header mentions "AI" / "Generative" | top 15 pages by AI impressions; flag any `money_pages` absent from the list; total AI impressions. Impressions only — the report has no clicks. |
| Core Web Vitals report (mobile/desktop) | columns naming LCP / INP / CLS and a status (Poor / Needs improvement / Good) | URL groups in Poor and Needs-improvement per metric, with example URL and URL count |
| Links report (top linked pages / top linking sites) | "Linking sites" or "Incoming links" columns | top 10 linked pages, top 10 linking sites; `money_pages` with zero external links |

Pass the digests to `seo-gsc-insights` (AI + Links) and `seo-technical` (CWV) as an `Exports:` block. Findings derived from them carry `source: "gsc"` and `score_impact: 0`, like all GSC-side signals. A file that matches no recognised header → footer: `Export <name> not recognised — skipped.` Export older than 60 days (file mtime) → use it, and footer-note its age.

Footer line: `Exports: <N> parsed (<kinds>), <M> skipped.` Omit when no exports exist.

**Bing Webmaster Tools AI Performance exports (2.20.0).** Bing's AI Performance report is the only first-party dashboard that counts citations (as of 2026-11; public preview), so it is the first real "were we cited" number the audit can track run over run. Runs whenever Turn 1's `Glob .seo-data/bing/exports/*.csv` found files — independent of `gsc_mode`. Header names vary between export versions, so parsing goes through the helper, not a header-row Read:

```bash
BX=$(mktemp -t seo-bing-exports-XXXXXX.json); PYTHONIOENCODING=utf-8 PYTHONUTF8=1 gsc-parse-helper bing-exports --dir .seo-data/bing/exports --out "$BX"; cat "$BX"; rm -f "$BX"
```

Output `{status, files, pages:[{url, citations}], queries:[{query, citations}], total_citations, period}`. Build a **Bing digest** (≤ 15 lines): period, total citations, top 10 cited pages, top 5 grounding queries, and any `money_pages` with zero citations. With `gsc_mode: enabled`, pass it to `seo-gsc-insights` (Step 5), which emits the info-only `bing_ai_citations` finding (sub-dim 18; `source: "gsc"`, `score_impact: 0`). With `gsc_mode: disabled`, the orchestrator emits that finding itself in Step 6.0.5. `status: "absent"` or no rows → no digest. Same 60-day age rule as the GSC exports. The folder's `.gitignore` coverage is handled in Step 1.6.5.

Footer line: `Bing exports: <N> files parsed, <total> citations over <period>.` Omit when the folder is empty or absent. When `site_profile.bing_verified` is `yes` but no exports exist, add instead: `Bing exports: none (drop Bing Webmaster Tools AI Performance CSVs into .seo-data/bing/exports/ to track AI citations).`

---

## Ingestion conventions (cross-cutting, applies to Step 1.6 + Step 3.2)

Three rules the orchestrator must follow when ingesting external data. Surfaced from S30 dogfood (the first end-to-end run): the model improvised in three ways that the original spec under-specified.

### Disk-write boundary

`.seo-data/gsc/` is reserved for **user configuration + skill-auto-generated content only**:

- `config.yaml` (user-authored)
- `known-bad-urls.txt` (user-authored — optional; one URL per line, `#` comments allowed; up to 100 inspected per run as the 4th URL Inspection slice — see `references/gsc-api-queries.md` "URL Inspection — selection algorithm". Use this to paste specific problem URLs from GSC's "Not found (404)" / "Page with redirect" / "Validation failed" coverage exports that aren't in current sitemap/impressions/git. **Critical caveat:** sitemap-orphan slice only catches deindexed URLs that are STILL in your sitemap. If your codebase actively rotates deindexed URLs out of `sitemap.xml` (the right thing to do!), sitemap-orphan misses them — those need to be pasted into `known-bad-urls.txt` explicitly. The "404-only, redirects dropped" guidance from S34 cont. assumed in-sitemap redirects; revise per workflow.)
- `README.md` (skill-auto-written on first detection)
- `cache/` (skill-auto-managed; **TTL'd API response cache** — see `references/gsc-cache.md`)
- `snapshots/` (skill-auto-managed; **coverage-state history** (newest 5 always kept, older ones pruned after 180 days, only after a successful write) for sub-dim 14 regression detection — see `references/gsc-ingestion.md` sub-dim 14 + SKILL.md Step 1.6.13)
- `finding-history.json` (skill-auto-managed; **per-finding run_count tracker** for Group D stale-finding escalation — written by `gsc-parse-helper history-update` after Step 6 score consolidation. When a finding's `run_count >= 3` and the underlying location/sub_dim hasn't changed, the orchestrator appends an escalation hint to `recommended_action` urging external action or severity reassessment. See Step 6.8 for the integration. Auto-evicted entries: none — the file grows slowly (~1 entry per persistent finding) and stable findings ARE the signal worth keeping.)
- `watchpoints.json` (skill-auto-managed; **phase-applied watchpoints** auto-emitted when a finding has `code_changed_since_gsc_window=true` — see `gsc-parse-helper watchpoint-emit`. At Step 1.6 Turn 1, watchpoints past their `expected_recheck_date` (applied + 21 days, typical GSC pipeline lag) are checked via `watchpoint-check`; status delta surfaces as a top-level banner in Suggested Next Actions. Auto-evicted after 90 days to prevent unbounded growth.)
- `.gsc-banner-shown` (sentinel — sits in `.seo-data/` not `.seo-data/gsc/`)

Two siblings of `.seo-data/gsc/` follow the same rules (2.20.0): `.seo-data/bing/exports/` is user-supplied CSVs only (read, never written), and `.seo-data/cache/ranking-updates.json` is the one file `gsc-parse-helper update-windows` writes there (site-independent, 7-day refresh, safe to delete). Nothing else is written under either.

The `cache/` subdirectory is the only sanctioned location for persisted API responses. The orchestrator owns its lifecycle (creates on Turn 1, writes via atomic mv in Turn 2, prunes entries >7d at the start of each run). Cache content is reproducible from the API on demand — safe to delete manually.

**Never write raw API responses, parsed JSON, intermediate inspection results, or any other ephemeral data anywhere else under `.seo-data/gsc/`.** When the orchestrator needs short-lived parsing scratch space (e.g., decoding a 200KB JSON body that doesn't belong in cache), write to **system temp** instead:

```
TMPFILE=$(mktemp -t gsc-q1-XXXXXX.json)
curl ... > "$TMPFILE"
# parse...
rm -f "$TMPFILE"
```

`mktemp` resolves to `/tmp/` or `$TMPDIR` on Unix and `%TEMP%` on Windows (via MSYS/git-bash). The temp file is discarded after parsing. The `.seo-data/gsc/` folder stays minimal so users can read it as their config-only space.

### JSON parser fallback chain

The skill doesn't require any specific parser to be installed. Preferred order:

1. **`jq`** — best ergonomics for filters, BUT not on PATH in claude-code's Bash on Windows + many Linux containers
2. **`python`** — invoke via the shipped helper script (see "Helper script" below), NOT via inline heredocs. **Windows note:** prefer `python` over `python3` — on Windows, `python3` frequently resolves to the Microsoft Store install stub which exits non-zero with "Python was not found" output
3. **`python3`** — fallback after `python`
4. **Bash core (`grep -oE` + `sed -E`)** — portable for shallow JSON (top-level string fields), regex extraction only

Detection pattern:

```
PY=$(command -v python 2>/dev/null || command -v python3 2>/dev/null || true)
JQ=$(command -v jq 2>/dev/null || true)
[ -n "$JQ" ] && JSON_PARSER="jq" \
  || { [ -n "$PY" ] && JSON_PARSER="$PY" \
  || { echo "ERR: install jq or python for GSC JSON parsing"; exit 1; }; }
```

Surface the chosen parser in the footer's debug line when ingesting GSC data.

#### UTF-8 enforcement on every Python invocation

**Critical (S31 dogfood fix).** Python 3 on Windows defaults `open()` to charmap encoding, which crashes on UTF-8 content like Turkish characters or the GSC prompt-injection garbage queries (`"do not update memories..."`). The dogfood's Q1 parse died with `UnicodeDecodeError` and cancelled parallel Q2/Q3 calls.

**Two enforcement layers (use both — belt-and-suspenders):**

1. **Env vars on every Python invocation** — preserve across `python -c`, heredocs (if used), and helper scripts. Even when the script declares `encoding='utf-8'` explicitly, stdin/stdout pipes still inherit the charmap default without these:

```bash
PYTHONIOENCODING=utf-8 PYTHONUTF8=1 python <script_or_args>
```

2. **Explicit `encoding='utf-8'` on every `open()` inside Python code.** The shipped helper script (`gsc-parse-helper.py`) does this; if you write any other Python that reads cache JSON, mirror the pattern. Never rely on the platform default.

Same class of bug as the S30 `jq`-missing fix — the spec under-specified a platform-dependent default. Codified after S31 caught it.

#### Helper script (don't inline Python heredocs, don't write orchestrator scripts into `.seo-data/gsc/`)

**S31 cont.² dogfood lesson.** Across one run the orchestrator wrote 5+ different inline Python invocations (Q1 parse, Q2 parse, Q3 parse, CTR opportunities, cluster aggregation), each with different bash quoting/escaping strategies. One heredoc failed with `unexpected EOF` (single quotes inside `<<'PY'` block). The fallback was to write `_parse_clusters.py` into `.seo-data/gsc/cache/` — **violating the disk-write boundary** (cache dir is response-JSON-only).

**S34 burakarik6 dogfood lesson (worse instance).** Orchestrator wrote a 396-line `_inspect_batch.py` into `.seo-data/gsc/` to bundle URL Inspection's parallel-curl dispatch + cache-write + snapshot-write into one script (motivated by the perception that 180+ parallel Bash curl calls would be "more efficient than 180 parallel bash calls"). Same root cause: spec under-specified an in-orchestrator implementation, model improvised disk-write. Boundary violation was larger this time (396 lines vs prior ~50).

**Rule (broader than just JSON parsing):** The orchestrator must NEVER write Python, JavaScript, shell, or any other script into `.seo-data/gsc/` for ANY purpose. This includes (non-exhaustive): JSON parsers, parallel-dispatch helpers, snapshot writers, cache eviction helpers, brand-name extractors, one-off analysis scripts. Applies regardless of script size, purpose, or whether it's auto-deleted after use. `.seo-data/gsc/` is the user's config-only workspace; we never leak skill-internal implementation there.

**Canonical paths for orchestrator logic:**

| Need | Canonical path | NOT this |
|---|---|---|
| GSC JSON parsing (Q1/Q2/Q3, clusters, CTR, brand, snapshot, regression) | `gsc-parse-helper` command subcommands (see invocation block below) | Inline Python heredocs, `_parse_*.py` scripts in `.seo-data/gsc/` |
| URL Inspection dispatch (Turn 2b) | Single Bash invocation of `gsc-parse-helper inspect-batch` (internally parallel; see Step 1.6.6 Turn 2b) | Per-URL `Bash: curl` loops, `_inspect_batch.py`, or any other orchestrator-written dispatch script |
| Ephemeral scratch parsing (>200KB JSON that doesn't belong in cache) | `mktemp`-style system temp (`mktemp -t gsc-XXXXXX.json`) | Any file under `.seo-data/gsc/` |

**If the helper script doesn't have a subcommand you need:** treat that as a skill-improvement signal, not a license to inline. Surface in the report footer (`gsc-parse-helper.py missing subcommand <X> — used <fallback approach>; file follow-up to extend the helper`) and proceed with the closest approximation that respects the boundary. Future helper extension is preferable to repeated boundary violations. (URL Inspection batch dispatch is NOT an example of this anymore — `inspect-batch` shipped in S35 and is the only sanctioned Turn 2b path; never fall back to per-URL curl loops for it.)

**Helper invocation:** GSC JSON parsing MUST go through the shipped helper, invoked as the bare `gsc-parse-helper` command (the plugin's `bin/` directory is auto-added to PATH while `bx` is enabled). Invoke with subcommand args:

```bash
PYTHONIOENCODING=utf-8 PYTHONUTF8=1 gsc-parse-helper q1 .seo-data/gsc/cache/sa-q1-<hash>.json
PYTHONIOENCODING=utf-8 PYTHONUTF8=1 gsc-parse-helper q2 .seo-data/gsc/cache/sa-q2-<hash>.json
PYTHONIOENCODING=utf-8 PYTHONUTF8=1 gsc-parse-helper q3 .seo-data/gsc/cache/sa-q3-<hash>.json
PYTHONIOENCODING=utf-8 PYTHONUTF8=1 gsc-parse-helper ctr .seo-data/gsc/cache/sa-q2-<hash>.json
PYTHONIOENCODING=utf-8 PYTHONUTF8=1 gsc-parse-helper clusters .seo-data/gsc/cache
PYTHONIOENCODING=utf-8 PYTHONUTF8=1 gsc-parse-helper brand .seo-data/gsc/cache/sa-q1-<hash>.json "Burak Arık"
```

`gsc-parse-helper` is a launcher shipped in the plugin's `bin/` directory, which Claude Code adds to the Bash tool's PATH while the `bx` plugin is enabled (Claude Code 2.1.91+). The launcher resolves its own location, locates the real `references/gsc-parse-helper.py`, picks a working Python 3 interpreter (prefers `python` over the Windows `python3` Store stub), and execs it — so it works cross-platform and CWD-independent, whether the user runs `/bx:seo` from the repo root or any sub-directory of the target project. (Do NOT use `${CLAUDE_PLUGIN_ROOT}` in Bash commands — it is not exported to the Bash tool environment. `${CLAUDE_SKILL_DIR}` IS a real substitution, but Claude Code expands it only in a skill's rendered markdown and in `allowed-tools` Bash rules (v2.1.129+) — it is not a shell variable, so a command that reaches the shell with it unexpanded gets an empty string. Assuming shell expansion was the S33-introduced bug that silently disabled the entire GSC path until S39.)

If the helper script itself is missing (skill install integrity issue): emit a footer error `gsc-parse-helper.py not found at <path> — GSC parsing aborted, falling back to heuristic-only mode` and continue without GSC findings.

### Budget utilization expectation

When the spec defines a budget (URL Inspection cap = 200, sitemap probe cap = 100), the orchestrator **MUST attempt to fill the budget** when candidates are available. The cap is the ceiling, not the target.

**Common failure mode (S30 dogfood):** orchestrator used 40 URLs for URL Inspection and 13 URLs for sitemap probe despite having 1,304 URLs in the impressions map and 2,895 URLs in the sitemap. The under-utilization wasted ~60% of the diagnostic value of the run.

Rules:
- **Take the literal top-N** by the spec's sort key (impressions desc for URL Inspection, document order or `<priority>` desc for sitemap probe). Apply no additional minimum thresholds, "quality" filters, or "key URLs only" subjective trims.
- If the candidate pool is smaller than the budget (e.g., only 30 URLs have any impressions), take all available and surface the actual count.
- If genuine constraints reduce the budget (quota near-exhaustion, candidate pool actually smaller), surface the REASON in the budget log line.
- "Conservative because the model is uncertain" is NOT a valid reason to under-shoot. Take the full budget; the per-URL findings carry their own certainty.

Footer must include actual / budget counts:
```
URL Inspection: 194/200 attempted (top 80 by impressions + 17 git-resolved + 100 sitemap-orphan; dedup removed 3); 193/194 succeeded; quota remaining ~1807/2000.
Sitemap URL probe: 100/100 attempted (top 100 by document order from 2,895 total sitemap entries); 98/100 succeeded (2 timeouts).
```

---

## Step 2 — Mode Dispatch

Interpret `$ARGUMENTS`:

| Argument | Effect |
|----------|--------|
| (none) | Default review-only: produce report and stop |
| path (e.g. `src/pages/`) | Scope to that path |
| `--plan` | After report, emit phased rewrite brief (read `references/plan-mode-seo.md`) |
| `--fix` | After report, apply strict-allowlist mechanical fixes with per-finding diff preview (read `references/fix-allowlist.md`) |
| `--url <deployed-url>` | Live HTML fetch for SSR/SSG checks, the page audit (Step 3.4) and the AI-crawler delivery probe (Step 3.5), AND synthesizes sitemap URL probe bases when sitemap URLs are relative |
| `--no-cache` | Bypass the GSC API response cache (24h TTL for sa-* / 7d TTL for ui-*). Forces fresh `searchanalytics.query` + `urlInspection.index.inspect` calls. Fresh responses are still written to cache for next run. Use when iterating on a fix and you need Google's current view, or when you suspect cached data is wrong. See `references/gsc-cache.md` for TTL policy + manual cache management. |
| `--force-dispatch` | Always run the 3 codebase-scanning subagents even when Step 4.5's gating logic would skip them. Use when validating a refactor, taking a second-opinion run, or after updating subagent reference files. Default is "skip when zero non-doc commits since prior snapshot" — see Step 4.5. |

| `--profile` | Re-run the full site-profile interview (Step 0.5) with current answers pre-selected, save, then audit. Use after a business change (new market, new money pages, AI-policy decision). |
| `--no-ask` | Never ask questions this run (CI, scripted or unattended runs). Missing profile keys become `unknown`; the footer lists how many. |

`--plan` and `--fix` are mutually exclusive. If both supplied: "Pick one — `--plan` emits a brief, `--fix` applies edits."

`--no-cache` is compatible with all other flags. No-op when `gsc_mode: disabled` (nothing to cache).

`--force-dispatch` is compatible with all other flags. No-op when Step 4.5 gating would have run full dispatch anyway (the flag is harmless but the footer notes when it was a no-op so the user remembers).

---

## Step 3 — Live HTTP Work (Orchestrator-Only)

**Subagents never make network calls.** All HTTP work happens here.

### 3.1 Single deployed URL (if `--url <base>` provided)

`WebFetch` the URL with a prompt like "Return the full rendered HTML and document the final URL after any redirects." Capture the rendered HTML excerpt. Pass to `seo-technical` and `seo-content` (skip `geo-generative` — it gets the structured raw-HTML records from Step 3.4 instead of an excerpt).

`WebFetch` does **not** execute JavaScript, so this excerpt is not proof of what a rendering crawler sees — Step 3.4 owns the raw-vs-rendered comparison.

### 3.2 Sitemap URL Health Probe

Runs whenever a sitemap URL list is available (live-discovered or repo-local) with absolute URLs.

1. **Source the URL list:**
   - **Preferred — `$TMPFILE_SITEMAP` from Step 1.6.6a** (the live-fetched sitemap). When it exists, read the first 100 lines (the cap below) directly — already absolute, deduped, document order. No re-fetch, no Read of a huge XML.
   - **Heuristic-only mode (Step 1.6 didn't run) but a base URL is resolvable** (`--url`, `site_base_url`, or derivable): run the same discovery as Step 1.6.6a Step 2 (robots.txt directive → `<base>/sitemap.xml` → `sitemap_index.xml`) and materialize via `gsc-parse-helper sitemap-urls "<url>" "<base>" "$TMPFILE_SITEMAP"` (omit the Q3/orphan args — heuristic mode has no impressions map). Then read it.
   - **Repo-local fallback** (no base, static site): legacy path — `Glob`/`Read` a local `sitemap.xml` (`public/`, `static/`, `dist/`, `out/`, `_site/`); follow `sitemap_index.xml` children (cap 5). Use only when no live source resolves.
2. **URL list resolution:**
   - Live-fetched URLs are already absolute. For the repo-local fallback: absolute → use as-is; relative AND `--url <base>` → synthesize `<base>` + path; relative AND no base → **skip the probe**, footer-note "URL probe skipped — repo sitemap has relative URLs; re-run with `--url <base>` or set `site_base_url`."
3. **Cap at top 100 URLs** by document order (or by `<priority>` descending if present). The cap is the ceiling, not the target — **take the literal top 100** (or all available if fewer). Do not under-sample to a "representative subset" or skip URLs based on perceived non-importance. See "Ingestion conventions → Budget utilization" for the contract.
4. **Probe each URL in a single parallel turn** — multiple `WebFetch` calls in one tool-use block with a minimal prompt:
   > "Report the HTTP status code, final URL after any redirects, redirect chain hop count, and response time in seconds. Do not return page content."
5. **Collect results** into structured records: `{url, status, redirect_hops, response_seconds}`. Classify response time into buckets: `fast` (<1s), `medium` (1-3s), `slow` (>3s).
6. **Pass results to `seo-technical`** as shared context.

**Score-impact rules** (enforced by `seo-technical` per its hard rules):

| Status / signal | Severity | Score impact per URL |
|---|---|---|
| 404 | high | 1-3 (scales with count) |
| 410 | medium | 1-2 |
| 403 | high | 1-3 |
| 5xx | high | 2-3 |
| redirect chain >1 hop | medium | 0.5-1 |
| response_bucket: slow | low | 0.25 (Performance dim) |
| WebFetch error (network failure) | low | 0 — record but don't penalize |

**Total URL-health deduction is capped at 5 points** (out of Technical SEO's 25). A fully broken sitemap doesn't zero out Technical SEO.

### 3.3 Real-user Core Web Vitals (CrUX API)

The GSC API has no Core Web Vitals endpoint, and the sitemap probe's response time is a lab number from one location. Field data comes from the free [CrUX API](https://developer.chrome.com/docs/crux/api) — p75 LCP, INP, CLS and TTFB over 28 days of real Chrome users.

Runs when Step 0.5 found `CRUX_KEY:set` and a base URL resolves (`--url`, `site_base_url`, or derived from `site_url`). Otherwise skip, and footer: `Field CWV: skipped (no CRUX_API_KEY — see /bx:seo --profile).`

1. Write a targets file to system temp (never under `.seo-data/gsc/`): `origin <base>`, then `url <u>` for each `money_pages` entry (absolute), then the top URLs by impressions from `url_impressions_map` — 25 lines max in total.
2. One call: `PYTHONIOENCODING=utf-8 PYTHONUTF8=1 gsc-parse-helper crux "$TARGETS"`. The helper reads the key from the environment and never prints it.
3. Pass the `--- crux records ---` lines to `seo-technical` as `Field CWV:`. A record rated `poor` is a **real** performance problem (field data beats every static signal); `no_data` means too little Chrome traffic — not a defect, never penalise it.

When field data exists, `seo-technical` scores `response_time` from TTFB p75 instead of the probe buckets, and adds field LCP/INP/CLS findings under `image_perf` / `font_script_perf` by likely cause. Footer: `Field CWV: origin phone LCP <v>ms (<rate>), INP <v>ms (<rate>), CLS <v> (<rate>); <N> URLs with data.`

### 3.4 Page audit — raw HTML, rendered HTML, size, back-button hijacking

Runs whenever a base URL resolves (same rule as 3.3). It answers three questions the sitemap probe can't: is the content in the HTML a non-rendering crawler receives (most AI crawlers don't run JavaScript), is the HTML under Googlebot's 2 MB limit, and does an inline script hijack the back button (a Google spam policy).

1. **Targets** — write to system temp (never under `.seo-data/gsc/`), one URL per line, 25 max, deduped: the base URL, every `money_pages` entry (absolute), then top URLs by impressions from `url_impressions_map`, then sitemap URLs in document order (one per distinct first path segment, so each template is covered).
2. **Raw pass** — one call, no credentials, internally parallel. `--out` (2.20.0) also writes the full records as JSON (`{"status":"ok","pages":[...]}`) for `geo-generative`; the text output is unchanged:
   ```bash
   PA=$(mktemp -t seo-page-audit-XXXXXX.json); PYTHONIOENCODING=utf-8 PYTHONUTF8=1 gsc-parse-helper page-audit "$TARGETS" --out "$PA"; echo "--- page audit json ---"; cat "$PA"; rm -f "$PA"
   ```
   Output: `pages_audited:N`, `--- page audit records ---` (one line per URL: `bytes`, `over_2mb`, `title`, `canonical`, `robots`, `x_robots`, `h1`, `jsonld`, `words`, `empty_root`, `history_calls`, `popstate`, `hijack_suspect`), then `over_2mb_count`, `thin_raw_count`, `hijack_suspect_count`. `status=error:ssl` is almost always the local Python's certificate store, not the site — footer-note it, never report it as a site defect.

   **2.20.0 fields** (per page, in the JSON records; the text line keeps `jsonld=<n>`, which is `jsonld_count` in JSON): `jsonld` — the parsed blocks with their type and key fields (`name`, `headline`, `author`, `datePublished`, `dateModified`, `price`, `priceCurrency`, `address`, `telephone`), `jsonld_parse_errors`, `robots_meta`, `canonical`, `visible_dates`, `main_text_chars`, and `schema_visible_checks` (each schema value tested against the visible raw text). These are what a non-rendering AI crawler receives, so they go to `geo-generative` too (Step 5) — the input for `schema_visible_mismatch` and `geo_raw_html_gap`.
3. **Rendered pass (optional — only when a Playwright MCP is available** in this session, e.g. `mcp__plugin_playwright_playwright__browser_navigate` + `browser_evaluate`; never install one). For the base URL plus up to 4 records where `words` < 200 or `empty_root=yes` (money pages first): navigate, then evaluate
   ```js
   () => ({ title: document.title, canonical: document.querySelector('link[rel=canonical]')?.href || '', h1: document.querySelectorAll('h1').length, jsonld: document.querySelectorAll('script[type="application/ld+json"]').length, words: (document.body?.innerText || '').split(/\s+/).filter(Boolean).length })
   ```
   and record `Rendered: url=<u> title=<yes|no> canonical=<href|none> h1=<n> jsonld=<n> words=<n>`. No Playwright → skip; `seo-technical` judges from raw records + stack (its sub-scan 12 says how).

   **Raw-vs-rendered comparison (2.20.0).** Google documents that a `noindex` or canonical added or changed by JavaScript is unreliable, and non-Google AI crawlers never see rendered-only content. For each page rendered above, save both versions to system temp and let the helper diff them — never compare the HTML in context:
   - First, one Bash call: `mktemp -d -t seo-render-XXXXXX` → note the literal directory path `<RDIR>` (shell state does not persist, so later calls use the literal).
   - Raw copy, one Bash call for all pages: `curl -sL --max-time 15 -o "<RDIR>/raw-<i>.html" "<url_i>"` per page.
   - Rendered copy, per page after its navigate: `browser_evaluate` with `function: () => document.documentElement.outerHTML` and `filename: "<RDIR>/rendered-<i>.html"` (the result is written to the file, not returned into context). On Windows the Playwright MCP is a native process and does not understand git-bash paths like `/tmp/seo-render-x`: pass `filename` the Windows form of `<RDIR>` (git-bash `/tmp/...` is `%TEMP%\...`) and keep the git-bash form for the curl and helper calls. If the MCP rejects an absolute `filename`, skip render-compare for the run and footer-note `render-compare skipped (Playwright could not save to temp)` — never save the HTML inside the repo.
   - Compare, one Bash call for all pages:
     ```bash
     PYTHONIOENCODING=utf-8 PYTHONUTF8=1 gsc-parse-helper render-compare --raw "<RDIR>/raw-<i>.html" --rendered "<RDIR>/rendered-<i>.html" --url "<url_i>" --out "<RDIR>/cmp-<i>.json"; cat "<RDIR>/cmp-<i>.json"
     ```
     (repeat per page in the same call), then `rm -rf "<RDIR>"`.
   - Each result: `{url, raw:{robots_meta, canonical, jsonld_count, main_text_chars}, rendered:{...}, rendered_only_directive, directive_changes, raw_html_gap:{jsonld, main_content}}`. Stash the list as `render_compare`.

   Close the browser when done.
4. Pass the records to `seo-technical` as `Page audit:` (raw text lines + any `Rendered:` lines) and to `geo-generative` as `Page audit:` (the JSON `pages` records verbatim, with the 2.20.0 fields). Pass `render_compare` to both as `Render compare:` — `seo-technical` owns `rendered_only_directive`, `geo-generative` owns `geo_raw_html_gap`. Footer: `Page audit: <N> pages (<R> rendered, <C> compared); <over> over 2 MB; <thin> thin in raw HTML; <hijack> back-button-hijack suspects; <D> rendered-only directives; <G> raw-HTML gaps.` When no base URL resolves: `Page audit: skipped (no base URL — pass --url or set site_base_url).`

### 3.5 AI-crawler delivery probe

robots.txt says what a site *declares*; a CDN or WAF in front of it decides what each AI crawler is *served*. Google tells sites to allow crawling "in robots.txt and at the CDN or hosting layer", and OpenAI asks for its IP ranges to be allowed as well. A bot challenged by Cloudflare or Vercel while robots.txt allows it is invisible to that engine. This step fetches as each AI user agent and compares against a browser control. Like all Step 3 work it is orchestrator-only HTTP — subagents stay offline and receive the result.

Runs whenever a base URL resolves (same rule as 3.3). No base URL → skip, pass `Bot probe: skipped (no base URL)` to `geo-generative`, footer: `AI-crawler probe: skipped (no base URL — pass --url or set site_base_url).` (plus the Step 6.0.5 `Bot probe skipped:` line).

1. **Pages** — at most 5, absolute, deduped: `money_pages` first, then top URLs by impressions from `url_impressions_map`, then the Step 3.4 targets in their order. The base URL is always probed in addition.
2. **IndexNow key (optional)** — look for a key file the site already ships: `Glob {public,static,dist,out,_site}/*.txt`, keep names matching 8–128 letters, digits or dashes, `Read` each (one line) and keep the one whose content equals its file name without `.txt`. No match → `Grep -i indexnow` across the scope for a key literal. Still none → omit `--indexnow-key`; `seo-technical` then judges `indexnow_missing` from source alone.
3. **Probe** — one call, internally parallel (single GET per URL × UA, 10 s timeout, no retries):
   ```bash
   BP=$(mktemp -t seo-bot-probe-XXXXXX.json); PYTHONIOENCODING=utf-8 PYTHONUTF8=1 gsc-parse-helper bot-probe --base-url "<base>" --pages "<url1>,<url2>,..." [--indexnow-key "<K>"] --out "$BP"; cat "$BP"; rm -f "$BP"
   ```
   Output: `fetches`, `per_bot` (`ok | blocked | challenged | differs | unreachable` with evidence), `cdn_waf_suspect`, `robots` (Content-Signal lines, `__usage_ai-training` groups, Content-Usage, per-bot allow/disallow from the live robots.txt), `policy_conflicts`, `utm_survival` (does `?utm_source=chatgpt.com` survive the site's redirects) and `indexnow` (only with a key). `status: "unavailable"` → pass `Bot probe: skipped (<reason>)`; Step 6.0.5 applies the rubric's bot-probe-skipped redistribution (delivered 0/0, declared cap 4) and prints its footer line — delivery is never inferred from robots.txt.
4. **Pass on** (Step 5): the whole JSON to `geo-generative` as `Bot probe:` (it owns `cdn_waf_block`, `ai_policy_conflict` and both `ai_bot_access_*` sub-dims, judged against `site_profile.ai_policy` and `site_profile.cdn`). If the JSON is over ~200 lines, drop the `fetches` rows of bots whose `per_bot` verdict is `ok` — `per_bot` keeps the evidence. `utm_survival` and `indexnow` go to `seo-technical` as `UTM survival:` and `IndexNow:` (it owns `utm_stripped` and `indexnow_missing`).

A blocked or challenged spoofed user agent is not proof that the real crawler is blocked: a WAF that verifies bot IPs rejects a spoofed UA the same way. Hence the certainty cap on `cdn_waf_block` in Step 6.0 and the instruction in its recommended action to confirm in the CDN dashboard against the vendor's published IP list.

Footer: `AI-crawler probe: <B> bots × <P> pages; <k> ok, <b> blocked, <c> challenged, <d> differs; CDN/WAF suspects: <list|none>; policy conflicts: <n>; utm_source <kept|stripped>; IndexNow key <ok|missing|not checked>.`

---

## Step 4 — Scope Selection

If a path argument was given, scope subagents to that path (only page-template / layout / content files under it). Else apply the standard tier from repo size (read `bx:arch/references/scale-strategy.md` for the formula). For SEO, default cap is files containing HTML-emitting code: page components, layout files, MDX/markdown content, templates.

---

## Step 4.5 — Codebase-Scan Subagent Skip Rule

**Codified after the S34 burakarik6 dogfood** caught the orchestrator improvising a "skip the 3 codebase subagents because nothing changed since last run" decision. The decision was correct (zero non-doc commits since Session 71, two days prior), but the report carried Session 71's per-dim deductions forward as if freshly computed — leaving no audit trail. This section makes the rule explicit + adds the audit-trail requirements that were the actual gap.

### 4.5.1 — Gating conditions (ALL must hold; any failure → full dispatch)

1. **GSC mode is enabled** AND a prior snapshot exists at `.seo-data/gsc/snapshots/*` (computed in Step 1.6.13.2). Without a prior snapshot, there's no baseline to inherit per-dim deductions from — full dispatch required.
2. **Zero code commits in window** affecting the Step 4 scope. Compute via:

```bash
# <PRIOR_SHA> is the commit_sha embedded in the most-recent prior snapshot filename
# (parsed in Step 1.6.13.2).
CODE_COMMITS=$(git log "${PRIOR_SHA}..HEAD" --pretty=format:"%H" -- \
  $(printf '%s ' "${SCOPE_PATHS[@]}") \
  ':(exclude)docs/*' ':(exclude)*.md' ':(exclude)CLAUDE.md' ':(exclude)README.md' \
  ':(exclude)*.txt' 2>/dev/null | wc -l)
```

The `:(exclude)` pathspecs strip pure-doc / pure-config commits that don't affect any subagent's source-scan output. If `CODE_COMMITS == 0`, gating condition 2 holds.

3. **`--force-dispatch` flag NOT in `$ARGUMENTS`.** The flag is the user's escape hatch — "I want a fresh codebase scan even though the gating logic says inherit." Useful for: validating a refactor didn't regress something subtle, sanity-checking after a long absence, second-opinion runs.
4. **`--plan` and `--fix` flags NOT in `$ARGUMENTS`.** Plan + fix modes need the freshest per-finding data possible — they're action-oriented, not audit-oriented. Always full dispatch.

When ALL 4 conditions hold → set `dispatch_mode = "skip_codebase_subagents"` and proceed to Step 4.5.2. Otherwise → set `dispatch_mode = "full"` and skip directly to Step 5.

### 4.5.2 — What runs vs what's inherited (when `dispatch_mode == "skip_codebase_subagents"`)

| Component | Status this run | Source |
|---|---|---|
| Subagent 1 (`seo-technical`) | **SKIPPED** | Per-dim deductions inherited from prior snapshot's run |
| Subagent 2 (`seo-content`) | **SKIPPED** | Per-dim deductions inherited from prior snapshot's run |
| Subagent 3 (`geo-generative`) | **SKIPPED** | Per-dim deductions inherited from prior snapshot's run |
| Subagent 4 (`seo-gsc-insights`) | **RUNS** | GSC data is fresh every run — never inherit |
| Sub-dim 14 (`deindex_regression`) | **RUNS** | Orchestrator-emitted (Step 1.6.13) — always |
| Sitemap URL probe (Step 3.2) | **RUNS** | Cheap and freshness-sensitive |
| URL Inspection (Step 1.6.6) | **RUNS** | Cache-protected; covered by Step 1.6.6 anyway |
| Best-practices brief (Step 1) | **RUNS** | Spec drift is independent of code changes |
| `sa-trends` incl. `ctr_segments` + `ai_overview_compression` (Step 1.6.6, 2.17.0 / 2.20.0) | **RUNS** | GSC data; feeds `seo-gsc-insights`, which always runs |
| Ranking-update windows (Step 1, 2.20.0) | **RUNS** | Cached 7 days; feeds `seo-gsc-insights` and the watchpoint `update_overlap` annotation |
| Bing AI exports digest (Step 1.6.15, 2.20.0) | **RUNS** | Local CSVs; feeds `seo-gsc-insights` |
| Field CWV (Step 3.3) | **SKIPPED** | Its only consumer is `seo-technical`; performance deductions are inherited. Footer: `Field CWV: inherited (subagent dispatch skipped)` |
| Page audit raw pass + rendered pass + render-compare (Step 3.4, 2.17.0 / 2.20.0) | **SKIPPED** | Consumers are `seo-technical`, `seo-content` and `geo-generative` — all skipped; their rendering, spam-policy and raw-HTML-gap deductions are inherited. A hijack or rendered-only directive that reaches production without a repo commit (CMS, tag manager) is caught only by a `--force-dispatch` run, which the footer recommends. |
| AI-crawler delivery probe (Step 3.5, 2.20.0) | **RUNS, reported only** | A CDN/WAF toggle changes without any repo commit, so the probe is the one live check worth running fresh. Its result is not scored this run (`ai_bot_access_delivered` is inherited with the rest of Generative Engine); when `per_bot` shows a `blocked` / `challenged` bot or `cdn_waf_suspect` is non-empty, print it in Suggested Next Actions as `⚠ AI-crawler probe: <bots> <blocked|challenged> at the CDN/WAF — score inherited; run /bx:seo --force-dispatch to re-score.` |

**Inheritance source: `docs/seo-history.md`.** Read the row matching `<PRIOR_SHA>` (via the embedded `<!-- commit:abc1234 -->` comment) — it carries the score + top-3 priorities. Those two pieces drive the inherited render. Per-dimension deductions are NOT line-by-line preserved across runs; the inherited report shows totals plus the inheritance markers (see 4.5.3) without re-quoting prior breakdown text. To see prior breakdowns verbatim, the user either consults the saved prior report or re-runs with `--force-dispatch`.

**Design trade-off (explicit).** We could persist per-dim breakdown JSON alongside each snapshot to enable line-by-line inheritance, but that adds new disk-write surface, a new helper subcommand, and a new failure mode (breakdown-file-missing). For the current dogfood pressure (same-commit-with-doc-changes reruns), score + top-3 priorities is enough: the score is comparable, the priorities don't change without code changes. If a future dogfood shows a need for verbatim per-dim breakdown preservation across runs, escalate to a `breakdown-write` helper subcommand then.

### 4.5.3 — Audit-trail requirements (critical — closes the S34 gap)

When inheritance is used, the report's Section 2 score table per-dimension rows MUST be visibly marked. Acceptable forms:

```
| Technical SEO | 21 | 25 | (inherited from 76cdef9 [2026-05-24]) <breakdown line> |
| On-Page SEO   | 16 | 25 | (inherited from 76cdef9 [2026-05-24]) <breakdown line> |
| ...           |    |    |                                                        |
```

Each inherited row's per-dim breakdown text begins with `(inherited from <sha7> [<date>])` followed by the breakdown — no exceptions, even when the breakdown text is identical to the prior run.

**Findings list:** every finding inherited from the prior run carries `source_status: "inherited"`. Findings from `seo-gsc-insights` (Step 5) carry `source_status: "fresh"`. The report doesn't visually distinguish them in the table, but the JSON dump (when emitted) includes the field so downstream tooling can tell.

**Footer line** (always when `dispatch_mode == "skip_codebase_subagents"`):

```
Subagent dispatch: skipped (zero code commits affecting scope since 76cdef9 [2026-05-24, 3 days ago]). Per-dim breakdowns + heuristic findings inherited from that run; GSC + sub-dim 14 + URL probe + AI-crawler probe (reported, not scored) refreshed this run; page audit + field CWV not run. Run /bx:seo --force-dispatch to re-scan the codebase.
```

**`docs/seo-history.md` row:** append `[inherited]` suffix to the priorities column so the history is auditable:

```
| 2026-05-27 | 65 | [inherited] [gsc] smartphone CTR catastrophe; [gsc] sister-article CTR opps; [gsc] 48 NEW 404s from known-bad-urls.txt | <!-- commit:76cdef9 inherited_from:5a441d1 -->
```

The `inherited_from:<prior_sha>` HTML comment makes the inheritance chain machine-parseable for future audits. Same-commit dedup (Step 7) still applies — if `HEAD == <PRIOR_SHA>`, no row is appended (the prior row is the canonical record).

### 4.5.4 — Full-dispatch escape hatch

`--force-dispatch` always runs the 3 codebase subagents regardless of gating. Use cases:
- Validating a refactor didn't regress something subtle
- Sanity check after a long absence (>2 weeks since last run on the property)
- Second-opinion run when methodology variance is suspected
- After updating subagent reference files in `references/scan-*.md` (the gating measures source commits, not skill-config commits)

When `--force-dispatch` is passed, the footer reads:

```
Subagent dispatch: full (--force-dispatch override; gating would have permitted skip — zero code commits since <PRIOR_SHA>).
```

This makes the override visible so the user remembers why their run took longer.

---

## Step 5 — Parallel Subagent Dispatch

Launch subagents in a **single turn**. The dispatch count depends on `dispatch_mode` from Step 4.5:

| `dispatch_mode` | `gsc_mode` | Subagents dispatched | Count |
|---|---|---|---|
| `full` | `disabled` | seo-technical + seo-content + geo-generative | 3 |
| `full` | `enabled` | seo-technical + seo-content + geo-generative + seo-gsc-insights | 4 |
| `skip_codebase_subagents` | `enabled` | seo-gsc-insights only | 1 |
| `skip_codebase_subagents` | `disabled` | (never reached — Step 4.5 gating requires `gsc_mode: enabled`) | — |

Mirror `/bx:tests` Step 4 for the parallel-Agent dispatch pattern. When `dispatch_mode == "skip_codebase_subagents"`, fire only the single `seo-gsc-insights` Agent call — there's nothing to parallelize with.

For each subagent, read its corresponding reference file (`references/scan-technical.md`, `references/scan-content.md`, `references/scan-geo.md`, and `references/gsc-ingestion.md` for the 4th when enabled) and pass the contents in the task prompt along with shared context.

### Shared context — base block passed to all subagents:

```
Detected stack: <from Step 0>
i18n detected: true | false (with config file path if true)
Best-practices brief (fetched <date>):
<verbatim 50-line brief from Step 1>

Weight adjustments (validated in Step 1: |each| ≤ 5, sum = 0):
{"structured_data": -2, "generative_engine": +3, "performance": -1, ...}

Scope file list: <paths>

# Site profile (Step 0.5 — user-supplied facts no API exposes)
Site profile: <the flat keys from .seo-data/site-profile.yaml, one per line; `unknown` = use default behaviour, never assume yes>
Apply per references/site-profile.md "How each answer changes the audit" — e.g. judge ai_bot_access_declared (robots.txt, Content-Signal, Content-Usage) and ai_bot_access_delivered (Step 3.5 bot probe) against ai_policy, hreflang against markets, raise eeat severity when ymyl != no.

# GSC + git context

GSC Mode: enabled | disabled
[When enabled: full GSC block per Step 1.6.11 spec — source, digests, page_type_map, url_impressions_map, inspection budget. When disabled: just `gsc_mode: disabled` — no further fields; orchestrator-side reason audit lives in footer, subagents don't need it.]

Git history scan: 35d window, <N> commits across <M> files. Shallow: <true|false>.
[Recent SEO-Relevant Changes digest from Step 1.5.5, ~30 lines]

# Output expectations

Findings format: structured JSON-like blocks per the scan-*.md reference.
Each finding includes dimension, sub_dimension, location, title, severity, certainty,
effort_estimate, score_impact, is_fix_eligible, recommended_action, evidence.
GSC findings (from seo-gsc-insights) additionally include the 8 GSC-specific fields
per rubric.md "Per-finding output shape — GSC additions" (source, impressions, etc.).
Return raw findings only — do NOT format a final report.
```

### Per-subagent additions (do NOT include these in agents that don't consume them):

- **`seo-technical` only** — also pass the **Sitemap URL probe results** (full record list), the **Rendered HTML excerpt** if `--url` was provided, `Page audit:` (Step 3.4), `Render compare:` (Step 3.4 — for `rendered_only_directive`), `UTM survival:` and `IndexNow:` (Step 3.5 — for `utm_stripped` and `indexnow_missing`), `Field CWV:` (Step 3.3) and the CWV digest from `Exports:` (Step 1.6.15) — each, or its skip-reason line.
- **`seo-content` only** — also pass the **Rendered HTML excerpt** if `--url` was provided, and the `Page audit:` records' `url`/`words` pairs (raw word counts per URL). Do NOT pass probe results (it doesn't use them).
- **`geo-generative`** (2.20.0 — no longer base-block-only) — also pass `Page audit:` as the **full per-page records** (not counts — Step 3.4 raw records with the 2.20.0 fields: JSON-LD blocks and key fields, `jsonld_parse_errors`, `schema_visible_checks`, `robots_meta`, `canonical`, `visible_dates`, `main_text_chars`), `Render compare:` (Step 3.4 — for `geo_raw_html_gap`) and `Bot probe:` (Step 3.5 JSON — for `ai_bot_access_declared` / `ai_bot_access_delivered`, `cdn_waf_block`, `ai_policy_conflict`). Each, or its skip-reason line. Still no sitemap probe results and no WebFetch HTML excerpt (it doesn't use them). These are what non-Google AI crawlers actually receive; without them geo-generative judges templates only, at lowered certainty.
- **`seo-gsc-insights`** (only when `gsc_mode: enabled`) — the base block (GSC + git digests are already in it), plus: the AI-performance and Links digests from `Exports:`; the Sitemap URL list from Step 3.2 (so the agent can compute `traffic_orphan` findings — sitemap URLs not appearing in the Q3 `url_impressions_map`); `CTR segments:` (`sa-trends` `ctr_segments` + `ai_overview_compression`, ≤ 15 lines — for `ai_overview_compression` and the AIO caveat on `ctr_loss`); `Ranking updates:` (Step 1 `update_windows.updates` whose `[start, end]` falls inside the widest finding window — the larger of `lookback_days` and the content-decay span, which reaches back about 84 days (three 28-day windows) — one line each `<name> | <kind> | <start> → <end|ongoing>`, or `unavailable (<reason>)`; for the `update_overlap` field on `content_decay`, `ai_overview_compression` and `brand_query_anomaly`); and `Bing AI:` (Step 1.6.15 Bing digest, when present — for `bing_ai_citations`).

### Agent 1: seo-technical
Read `references/scan-technical.md`, dispatch `seo-technical` with the file + shared context. Owns Technical SEO (25) + Performance signals (10) = 35 points. Consumes sitemap probe results.

### Agent 2: seo-content
Read `references/scan-content.md`, dispatch `seo-content` with the file + shared context. Owns On-Page SEO (25 points). Uses rendered HTML if provided.

### Agent 3: geo-generative
Read `references/scan-geo.md`, dispatch `geo-generative` with the file + shared context. Owns Structured Data (20) + Generative Engine (20) = 40 points. Reads source plus the live raw-HTML page-audit records, render-compare and bot-probe results passed above (no WebFetch HTML excerpt).

### Agent 4: seo-gsc-insights (only when `gsc_mode: enabled`)
Read `references/gsc-ingestion.md` (the same reference used by the orchestrator in Step 1.6 — the "Finding-type catalog" section is the agent's spec, and the "Update-window overlap annotation" section is passed with it) and dispatch `seo-gsc-insights` with the reference content + shared context + sitemap URL list. Owns `gsc_insights` dimension with **18 sub-dims** and **0 score allocation** (informational only). All findings emit `source: "gsc"` and `score_impact: 0`. **Note:** the subagent emits sub-dims 1-13 and 15-17 from API output and sub-dim 18 (`bing_ai_citations`) from the Bing digest, and sets `update_overlap` on `content_decay`, `ai_overview_compression` and `brand_query_anomaly`; sub-dim 14 (`deindex_regression`) is orchestrator-emitted in Step 1.6.13 from snapshot diff and added directly to the findings pool — the subagent never sees regression transitions in its input.

When `gsc_mode: disabled`, do not dispatch the 4th agent — only dispatch 3.

---

## Step 6 — Consolidate + Score

After all subagents have reported (3 by default, 4 when GSC mode enabled; in interactive sessions they start in the background and arrive as separate notifications, so wait for the last one):

### 6.0 — GSC consolidation passes (only when `gsc_mode: enabled`)

When a 4th `seo-gsc-insights` subagent was dispatched, run these four passes **before** the existing aggregation. Each is a no-op under `gsc_mode: disabled` (no source-tagged findings to act on), so the order of operations stays the same regardless of mode.

**a) Score-impact enforcement.** For every finding with `source == "gsc"`, force `score_impact = 0`. Single point of enforcement per `references/rubric.md` "Score-impact invariant" — the subagent may emit non-zero by mistake; orchestrator overrides. Heuristic findings (`source == "heuristic"`) are untouched.

**b) URL dedup pass.** Build a normalized-URL index of probe `url_health` findings: `{normalize(url) → probe_finding}` where `normalize` lowercases + strips trailing slash. Then walk GSC `not_found_404` and `redirect_hygiene` findings; lookup each by `normalize(its_url)`. On match:
- Drop the GSC finding from the findings list.
- Add to the probe finding's record: `gsc_corroborated: true`, plus carry `gsc_recent_commits: [...]` from the GSC finding's `recent_commits` field when present.
- Sub-dim attribution stays with the probe finding — `technical_seo.url_health` is the source of the non-zero score_impact, so dedup never loses score signal.

**c) gsc_findings count.** Aggregate `gsc_findings_count = count of findings where source == "gsc"` (post-dedup). Stash for the footer's subtotal-check addendum.

**d) Update-window annotation check (2.20.0).** For `content_decay`, `ai_overview_compression` and `brand_query_anomaly` findings, make sure `update_overlap` is set: if the subagent left it out and `update_windows` is available, compute it from the finding's data window (per `gsc-ingestion.md` "Update-window overlap annotation") with the same `update-windows --overlap` call Step 1.6.14 uses; `null` when unavailable. (`deindex_regression` already has it from Step 1.6.13.4.) A non-empty `update_overlap` with a `core` or `spam` update adds `(overlaps <update names> — may be the update, not the site)` to the finding's title and keeps git-change attribution from claiming the drop.

### 6.0.5 — 2.20.0 finding invariants (every run, any `gsc_mode`)

Enforced here, once, whatever the subagents emitted:

- **Info-only ids.** Force `score_impact = 0` on every finding whose id or sub-dim is `ai_overview_compression` or `bing_ai_citations`, in addition to the `source == "gsc"` rule in 6.0 a) and the existing info-only `llms_txt` rule in `references/rubric.md`. They are measurements of the AI-search environment, not defects of the site.
- **`cdn_waf_block` certainty cap.** A spoofed user agent cannot prove what the real, IP-verified crawler is served. Cap `certainty` at **0.5**; allow up to **0.6** only when the finding's evidence shows that both the control and the bot UA were fetched for the same URL and a challenge marker (`challenge: true` with a `challenge_marker`) was recorded for the bot. Never render it as "confirmed" or "blocked" without "likely"; its `recommended_action` must point to the CDN/WAF dashboard and the vendor's published IP list. The Step 6.7 drop rule does not remove it at 0.5 (the rule drops only `certainty < 0.5`).
- **Generative Engine `ai_bot_access` split.** Score the two halves separately per `references/rubric.md`: `ai_bot_access_declared` (2 — robots.txt, Content-Signal, `__usage_ai-training` group and Content-Usage consistent with `site_profile.ai_policy`) and `ai_bot_access_delivered` (2 — Step 3.5 bot-probe). (Under a Step 4.5 skip the whole dimension is inherited and this split is not recomputed.) **Bot-probe-skipped redistribution** (`rubric.md`): when the probe did not run (no base URL) or returned `status: unavailable`, `ai_bot_access_delivered` is **0/0** and its 2 points move to `ai_bot_access_declared` (**cap 4** — the pre-2.20.0 allocation, so a source-only run stays comparable with older rows). Never infer delivery from robots.txt. Footer: `Bot probe skipped: <reason> — ai_bot_access judged from robots.txt only (4 pts).` A finding still tagged with the pre-2.20.0 sub-dim `ai_bot_access` is mapped to `ai_bot_access_declared`.
- **`semantic_content` keeps its id** (it now means "extractable facts" — `rubric.md`); findings carry a `finding_id` field (`keyword_stuffing`, `schema_visible_mismatch`, …) distinct from the sub-dim. Match the info-only and cap rules above on `finding_id` when present, else on the sub-dim.
- **No double deduction for a JS-changed noindex.** A `rendered_only_directive` finding (seo-technical, from render-compare) and a sub-scan 6 indexability `noindex` finding on the same normalized URL describe one defect: keep the one with the higher `score_impact`, drop the other's deduction (set its `score_impact = 0`) and add `cross_ref` to the kept one.
- **`geo_raw_html_gap` merges into rendering.** `geo_raw_html_gap` carries `score_impact: 0` and `cross_ref: technical_seo.rendering` (`rubric.md`). Merge it by normalized URL with seo-technical's `rendering` finding for the same page: one finding in the report, the technical one keeps the points, the GEO evidence (which JSON-LD, dates or main content are missing from raw HTML) is appended to its `evidence`. A `geo_raw_html_gap` with no technical counterpart stays as its own info finding. It never consumes `ai_bot_access_delivered`.
- **Bing cross-links.** When a `bing_ai_citations` finding exists, append to its `cross_link_findings` every same-run `geo_raw_html_gap`, `schema_visible_mismatch` or `cdn_waf_block` finding whose location is a page the Bing digest lists as cited or a `money_pages` entry (`gsc-ingestion.md` sub-dim 18) — the subagent cannot see geo-generative's output.
- **Bing without GSC.** When `gsc_mode: disabled` (no `seo-gsc-insights` dispatch) and Step 1.6.15 produced a Bing digest, the orchestrator emits the `bing_ai_citations` finding itself here, by the sub-dim 18 rules in `gsc-ingestion.md` (`source: "gsc"`, `origin: "bing_webmaster"`, `score_impact: 0`), before the cross-link pass above. Step 7 then renders the Section 3 Bing-only variant (heading, info line and the Bing sub-block only — `report-template.md`).

### 6.1 — Aggregate + clamp sub-dimension deductions

Each subagent returns a `sub_dimension_breakdown` map of deductions keyed by sub-dim name. For each sub-dim, **clamp at the sub-dim max** per `references/rubric.md`: `clamped[sub_dim] = min(raw[sub_dim], sub_dim_max)`. The dimension total is then `adjusted_dimension_max - sum(clamped sub_dim deductions)`, floored at 0. Single point of clamp enforcement — subagents may emit raw sums larger than a sub-dim cap (multiple findings in the same sub-dim), and the rubric is canonical here. If a subagent's emitted dimension_total disagrees with the recomputed one, prefer the recomputed value and flag the divergence in the footer.

**Skip the `gsc_insights` dimension** in this pass — it has no score allocation (Phase 0 contract). Its sub-dim breakdown is structural-only and reported in the new Section 3 (`references/report-template.md`).

### 6.2 — Apply weight adjustments

From Step 1's brief (max ±5 per dim, sum delta 0). E.g., if brief bumped Generative Engine +3, `adjusted_dimension_max` becomes 23 and the deduction-from-max is computed against the new max. Sub-dim caps used in 6.1 are the **base** caps from `rubric.md` and are not rescaled by weight adjustments. Weight adjustments never touch `gsc_insights` (no score).

### 6.3 — Verify total = 100

Print a `subtotal_check: <a>+<b>+<c>+<d>+<e>=<total>` line in the footer so any arithmetic drift is visible. When GSC mode is enabled, append `| gsc_findings: <count> (info-only, 0 score impact)` to the same line — visible audit that GSC findings ran without contributing to the score.

### 6.4 — Compute total score

`total = sum(dimension_scores)` across the 5 scoring dimensions (Technical SEO, On-Page, Structured Data, Generative Engine, Performance). `gsc_insights` is excluded by construction.

### 6.5 — Read `docs/seo-history.md`

If it exists, find the most recent entry. Compute `delta = today_score - previous_score`. (History row format with `[gsc]` prefix on GSC-sourced priorities — see 6.6 and the rubric.)

### 6.6 — Rank improvement opportunities

The ranking formula expands when GSC mode is enabled. Reference: `rubric.md` "Traffic-weighted ranking".

**Effort weights** (unchanged): trivial 1, small 2, medium 4, large 8.

```
effective_impact (heuristic) = score_impact
effective_impact (gsc)       = log10(impressions + 1)

traffic_weight (URL in url_impressions_map) = max(1.0, log10(url_impressions + 1))
traffic_weight (URL not in map / no GSC)     = 1.0

rank_score = effective_impact × certainty × traffic_weight / effort_weight
```

**Business weight (Step 0.5 site profile):** multiply `rank_score` by `1.5` when the finding's resolved URL is in `site_profile.money_pages` (prefix match on path). A money page that is not indexed, `noindex`, missing from the sitemap, or 4xx/5xx in the probe is raised to **high** severity before ranking.

**Forced priority 1:** when `site_profile.manual_actions` or `security_issues` is `yes:<type>`, the first top-3 slot is `Resolve the <type> in Search Console (Security & Manual actions), then request review` regardless of rank scores; the other two slots follow the formula.

**Forced priority 1 — spam policy:** a `technical_seo.spam_policy` finding (back-button hijacking) with `certainty ≥ 0.7` takes the first slot the same way: `Remove the back-button hijack in <location> — a spam-policy violation can demote the whole site`. Manual action / security issue goes first when both apply.

**URL resolution for traffic_weight:**
- If the finding's `location` IS a URL → look it up directly in `url_impressions_map` from Step 1.6.
- If `location` is a source file path (e.g., `src/app/layout.tsx:14`) → derive the page URL from the filename via the same page-path heuristics used by `page_type_map` (Step 1.6), then look up.
- No match → `traffic_weight = 1.0`.

**Heuristic-only behavior preserved:** when `gsc_mode: disabled`, `effective_impact == score_impact`, `traffic_weight == 1.0` everywhere, formula collapses to the legacy `score_impact × certainty / effort_weight`. Score history stays comparable across runs.

**Top-3 for headline:** sort all findings (heuristic + GSC, post-dedup) by `rank_score` descending. Take top 3. GSC findings can land in headline because their `rank_score` is non-zero (via the `log10(impressions+1)` effective_impact path).

**[gsc] prefix on history row:** when a top-3 priority string for `docs/seo-history.md` comes from a GSC finding (`source == "gsc"`), prepend `[gsc]` to that priority's short string at history-write time (Step 7 docs/seo-history.md append).

### 6.7 — Drop low-confidence noise

Drop findings with `certainty < 0.5` AND `score_impact < 1` unless `is_fix_eligible: true` (fix-eligible findings surface even at lower confidence so the user can review the diff). **The drop rule applies only to `source == "heuristic"` findings.** GSC findings (`source == "gsc"`) are always retained — including those with `code_changed_since_gsc_window: true` whose certainty was lowered to 0.4 by the agent, since "may already be fixed; re-check next cycle" is exactly the annotation worth surfacing. The filter targets noisy heuristic guesses, not GSC ground-truth signal.

### 6.8 — Finding lifecycle update (Group D)

Fires only when `gsc_mode == "enabled"` (heuristic-only mode doesn't run the GSC infra these files live alongside). Updates `finding-history.json` (run-counter increments + stale-finding escalation source) and emits watchpoints for phase-applied findings.

**Step 6.8.1 — Write findings to JSONL temp**. After Step 6.7's filter drops noise, serialize the surviving findings to a newline-delimited JSON tempfile (NOT under `.seo-data/gsc/` — disk-write boundary):

```bash
FINDINGS_JSONL=$(mktemp -t gsc-findings-XXXXXX.jsonl)
# Orchestrator writes one finding per line:
# {"sub_dim":"wikidata_sameAs","location":"Wikidata Q139820111","title":"...",
#  "url":"...","source":"heuristic","impressions":...,"ctr":...,"position":...,
#  "code_changed_since_gsc_window":false,"update_overlap":["<update name>"]}
```

`update_overlap` (2.20.0) is written only when non-empty (Step 6.0 d / the subagent). It rides along in the JSONL so the escalation note below can use it; the helpers key findings by `sub_dim` + `location` only, so the field never changes a finding's identity, and a helper that does not read it ignores it.

The orchestrator builds the JSONL via direct Bash redirection from the in-memory findings list — no inline Python. If the orchestrator's findings list is held in a structured form that doesn't trivially serialize to JSONL via Bash, fall back to: write each finding's minimal fields (`sub_dim`, `location`, `title`, optional `url`+`source`+`impressions`+`ctr`+`position`+`code_changed_since_gsc_window`) one per line.

**Step 6.8.2 — Update finding-history** (must check exit status before proceeding to 6.8.3 — _code-review finding #10_):

```bash
RUN_DATE=$(date -u +%Y-%m-%d)
COMMIT_SHA7=$(git rev-parse --short HEAD 2>/dev/null || echo "no-git")

if ! PYTHONIOENCODING=utf-8 PYTHONUTF8=1 gsc-parse-helper \
    history-update \
    "$FINDINGS_JSONL" \
    .seo-data/gsc/finding-history.json \
    "$COMMIT_SHA7" \
    "$RUN_DATE"; then
  echo "WARN: history-update failed; skipping 6.8.3 watchpoint-emit to avoid inconsistent state."
  rm -f "$FINDINGS_JSONL"
  # Skip 6.8.3 + 6.8.4 — return to Step 7 with no escalation hints + no new watchpoints.
fi
```

If history-update succeeds, the helper has already printed its results to stdout BEFORE attempting the write (per the helper's print-before-write contract — _code-review finding #9_), so partial-failure observability is preserved: even if the write step fails, the orchestrator has the per-finding run_counts and can render escalation hints in Step 7 from stdout.

Helper output includes per-finding `<hash>|<run_count>|<sub_dim>|<location>|<first_seen_date>[ ESCALATE]` lines. The orchestrator builds a `{finding_hash: {run_count, first_seen, escalate}}` map for Step 7 rendering. Findings tagged ` ESCALATE` (run_count ≥ 3) get an appended escalation hint in their `recommended_action`:

```
[Stale-finding escalation] This finding has appeared in 3+ consecutive runs without resolution. Three options: (a) schedule the external action this finding requires (most stale findings are external — Wikidata edits, GSC manual removals, third-party platform changes); (b) downgrade severity to acknowledge the user-side blocker (e.g., "deprioritized — waiting on upstream"); (c) if the finding is no longer relevant, document the rationale in CLAUDE.md so future runs don't re-surface it.
```

**Update overlap and escalation (2.20.0).** When an `ESCALATE` finding carries a non-empty `update_overlap`, append to the escalation hint: `Note: this finding's window overlaps <update names>; part of the persistence may be the update, not the site — re-check once a run's window is clear of it.` Watchpoint verdicts inside an update window are handled in Step 1.6.14 (`inconclusive — overlaps <update>`), never reported as a failed fix.

**Step 6.8.3 — Emit watchpoints for phase-applied findings** (only runs if 6.8.2 succeeded):

```bash
if ! PYTHONIOENCODING=utf-8 PYTHONUTF8=1 gsc-parse-helper \
    watchpoint-emit \
    "$FINDINGS_JSONL" \
    .seo-data/gsc/watchpoints.json \
    "$COMMIT_SHA7" \
    "$RUN_DATE"; then
  echo "WARN: watchpoint-emit failed; existing watchpoints.json is unchanged."
  # Proceed to 6.8.4 cleanup regardless — failure here just means no new watchpoints.
fi
```

The helper auto-emits a watchpoint for each finding with `code_changed_since_gsc_window=true` — these are exactly the findings that Step 1.5 already identified as "may already be fixed; re-check next cycle." The watchpoint captures the baseline metric so Step 1.6.14 (next run's watchpoint-check) can compare current vs baseline. Dedup by finding hash prevents duplicate watchpoints on the same finding.

**Step 6.8.4 — Cleanup**:

```bash
rm -f "$FINDINGS_JSONL"
```

Footer line additions (rendered in Step 7 footer alongside cache + snapshot stats):

```
Finding history: 47 tracked total; 12 fresh this run; 5 escalated (run_count ≥ 3).
Watchpoints emitted this run: 2 (auto-watch on findings with code_changed_since_gsc_window=true).
```

When `gsc_mode == "disabled"`, all of Step 6.8 is skipped — finding-history + watchpoints both live under `.seo-data/gsc/` infra. In heuristic-only mode there's no `code_changed_since_gsc_window` signal to drive watchpoint emission anyway.

---

## Step 7 — Output

Read `references/report-template.md` for exact formatting. The shape:

**Section 0 — Single headline** (first line of report):

> **SEO/GEO score: 72/100 (Δ +8 since 2026-04-30)** — Top 3 opportunities: missing meta descriptions (12 pages); no Article JSON-LD on blog posts; broken /products/v1 (404).

If no `docs/seo-history.md` exists yet, drop the delta clause: `**SEO/GEO score: 72/100** — Top 3 opportunities: ...`.

**Sections 1-5** per `references/report-template.md`.

**2.20.0 report blocks** (each per `report-template.md`, rendered only when it has data):
- Section 2, Generative Engine → **AI crawler delivery** — from the Step 3.5 `bot-probe` `per_bot` verdicts plus its `robots` block (Content-Signal, `__usage_ai-training`, Content-Usage, per-bot allow/disallow) and `policy_conflicts`. Omitted when the probe was skipped (the footer says why).
- Section 2, Structured Data → **Schema vs visible text** — from `schema_visible_mismatch` findings (page-audit `schema_visible_checks`).
- Section 3 → **AI Overview compression** (sub-dim 17), **Ranking-update windows** (every finding or due watchpoint with a non-empty `update_overlap`, including `inconclusive` watchpoints; one "overlay unavailable" line when `update_overlap` is `null`), and **Bing AI citations** (sub-dim 18). With `gsc_mode: disabled` and a `bing_ai_citations` finding, render Section 3 as the Bing-only variant (heading, info line, Bing sub-block).
- Footer — the 2.20.0 lines owned by this file: `AI-crawler probe:` (3.5), `Bot probe skipped:` (6.0.5), the extended `Page audit:` line (3.4), `Bing exports:` (1.6.15), `Ranking-update overlay:` / `Ranking-update overlay unavailable:` (Step 1), `AIO segmentation:` (1.6.6, GSC mode), and the watchpoint overlap variant (1.6.14).

**Section 0 delta clause (2.20.0).** On the run that appends `<!-- methodology:2.20.0 -->` (see "Methodology marker (2.20.0)" below), the headline's delta clause gains `(scoring changed — AI-bot access judged on delivery as well as robots.txt; GEO checks read the live raw HTML)`, the same way the 2.16.0 clause works.

### Append to docs/seo-history.md

**Only in default review-only mode.** Skip the history append entirely when `--plan` or `--fix` is in `$ARGUMENTS` — those are follow-ups to a recent audit, not new audits; writing duplicate score rows pollutes the history with no information gain.

**Same-commit dedup (S31 dogfood fix).** Before appending, check whether a previous run on the same `last_commit_sha` already wrote an entry. The skill's score has known methodology variance (the same codebase scored 60 → 48 → 40 → 55 across 4 runs on a single day in the S31 dogfood — last commit was docs-only). Writing 4 rows with different scores misleads the delta column and accumulates noise.

Detection + handling:

1. **Capture `current_commit_sha`** at run start via `git -C <repo> rev-parse HEAD` (orchestrator runs this in Step 0 or 1.5 batch).
2. **Embed the sha as an HTML comment** on every appended row so future runs can match: `| YYYY-MM-DD | <score> | <priorities> | <!-- commit:abc1234 -->`
3. **Read the last row of `docs/seo-history.md`** (just the tail, not full file) and grep for `<!-- commit:<sha7>` matching `current_commit_sha[:7]`.
4. **If matched** (previous run was on the same commit):
   - **Skip the append entirely.** Do NOT overwrite the existing row — preserving the first run's data is more honest than picking a "winner" between methodology-variant scores.
   - Report to the user instead:
     > "⚠ Score history not appended — last commit (`abc1234`) already has an entry in `docs/seo-history.md` from <date>. The skill's score has known methodology variance across runs on identical codebases; preserving the first run's data is more honest than appending variant scores. Make a code change before the next `/bx:seo` run to log new progress, or run `/bx:seo --plan` / `--fix` to act on the existing audit."
   - Also drop the delta clause from the headline (rendered at Step 7 first line): show `**SEO/GEO score: 55/100** — Top 3 opportunities: ...` without the `(Δ +X)` part, since "delta vs same-commit run" is misleading.
5. **If NOT matched** (new code since last entry, OR no previous entries at all) → proceed with normal append.

**Methodology-variance disclaimer in headline.** When same-commit dedup triggers AND the user explicitly forces a re-run anyway (re-running `/bx:seo` is allowed for second opinions), the report's Section 0 headline gains a one-line disclaimer:

> `**SEO/GEO score: 55/100** — Top 3 opportunities: ... | ⚠ same-commit re-run (previous score: 40); score variance is methodology-driven, not codebase change.`

In default mode (first run on this commit), after the dedup check passes, render or create `docs/seo-history.md`:

If file doesn't exist, create with header:
```markdown
# SEO/GEO Score History

> Auto-managed by `/bx:seo`. Append-only, never delete entries. Each row captures the score + top-3 priorities so progress is visible across runs.
> **Same-commit dedup:** only one entry per `last_commit_sha`. Re-runs on the same commit are silently skipped — score has known methodology variance that would misrepresent as code-driven delta.

| Date | Score | Top-3 priorities |
|------|-------|------------------|
```

Append row (with embedded commit sha):
```
| 2026-05-14 | 72 | Missing meta descriptions (12 pages); No Article JSON-LD on blog; Broken URL /products/v1 (404) | <!-- commit:abc1234 -->
```

The `<!-- commit:abc1234 -->` HTML comment is invisible in the rendered Markdown table but parseable by the next run's dedup check.

**Methodology marker (2.16.0).** If no existing row contains `<!-- methodology:2.16.0 -->`, append ` <!-- methodology:2.16.0 -->` after the commit comment on this run's row, and add `(scoring changed — llms.txt no longer scored)` to the Section 0 delta clause. The marker tells future readers that Generative Engine scores before and after this row aren't comparable (see `rubric.md` "Methodology change").

**Methodology marker (2.17.0).** Same rule with `<!-- methodology:2.17.0 -->` and the delta clause `(scoring changed — rendering check added, URL health 8 → 5, performance follows field data)`. When both markers are missing (the first run since before 2.16.0), append both and join the two clauses with `; `.

**Methodology marker (2.20.0).** Same rule with `<!-- methodology:2.20.0 -->` and the delta clause `(scoring changed — AI-bot access judged on delivery as well as robots.txt; GEO checks read the live raw HTML)`. Any combination of missing markers is appended in version order, clauses joined with `; `.

**Rules for the history file:**
- Create if missing — never assume it exists.
- Append-only — never delete or rewrite past entries.
- Each row always has all 3 columns. If fewer than 3 priorities surfaced, use "-" placeholders.
- Date is `YYYY-MM-DD`.
- This file is in-repo and git-tracked deliberately — the user can see history across machines / commits / team members.
- One row per `last_commit_sha`. Same-commit re-runs are silently skipped per the dedup rule above.

### Watchpoint banner format (Group D)

When Step 1.6.14's `watchpoint-check` produced `due` records, render one banner per due watchpoint at the **top of the "Suggested Next Actions" section** (above the skill-chain suggestions). Banner format depends on `status`:

**status: improved** (CTR / position moved favorably ≥10%)

```
📈 Watchpoint hit — improved. Phase applied 2026-05-24 (commit 76cdef9) targeted /en/article/smartphone-vs-mirrorless-2026 CTR.
   Baseline: ctr=0.28% / pos=4.65 / 58k imp.   Current: ctr=1.10% / pos=4.20 / 62k imp.
   Status: improved (CTR +293%). Consider removing the watchpoint by re-running /bx:seo --force-dispatch after pushing further fixes, or accept and move on.
```

**status: regressed** (CTR / position moved unfavorably ≥10%)

```
📉 Watchpoint hit — REGRESSED. Phase applied 2026-05-24 (commit 76cdef9) targeted /en/article/smartphone-vs-mirrorless-2026 CTR.
   Baseline: ctr=0.28% / pos=4.65 / 58k imp.   Current: ctr=0.22% / pos=5.10 / 60k imp.
   Status: regressed (CTR -21%). The applied change may have backfired — review commit 76cdef9's diff against this URL's current rendered title/meta.
```

**status: unchanged** (within ±10% of baseline)

```
📊 Watchpoint hit — no movement yet. Phase applied 2026-05-24 (commit 76cdef9) targeted /en/article/smartphone-vs-mirrorless-2026 CTR.
   Baseline: ctr=0.28% / pos=4.65 / 58k imp.   Current: ctr=0.30% / pos=4.55 / 59k imp.
   Status: unchanged (within ±10% of baseline). GSC pipeline lag is typically 2-3 weeks — re-check on the next run after 2026-06-15 if movement matters.
```

**status: no_data** (URL not in Q2 pages digest this run — usually impressions dropped below Q2's threshold)

```
🔍 Watchpoint hit — no current data. Phase applied 2026-05-24 (commit 76cdef9) targeted /en/article/smartphone-vs-mirrorless-2026 CTR.
   Baseline: ctr=0.28% / pos=4.65 / 58k imp.   Current: URL not in Q2 pages digest (impressions likely below 10/lookback floor).
   Status: no_data. URL may be deindexed, lost ranking entirely, or below Q2's impressions threshold — check sub-dim 14 (deindex_regression) if any.
```

**status: inconclusive** (2.20.0 — set by Step 1.6.14 when a `regressed` or `unchanged` verdict's window overlaps a ranking update)

```
⏸ Watchpoint hit — inconclusive. Phase applied <apply date> (commit <sha7>) targeted <url> CTR.
   Baseline: ctr=<b> / pos=<b> / <b> imp.   Current: ctr=<c> / pos=<c> / <c> imp.
   Status: inconclusive — overlaps <update names> (<start> → <end|ongoing>). A ranking update moved results during the measurement window, so this says nothing about the fix. Re-check on a run whose window is clear of the update.
```

An `improved` or `no_data` banner whose window overlaps an update keeps its form and gains the overlap note from Step 1.6.14 on its Status line.

Banners are info-only — they don't affect the score (consistent with the `score_impact:0` invariant on all GSC-side signals).

### Mode-specific tail

- `--plan` → read `references/plan-mode-seo.md` and emit 6-phase brief. Hand the brief builder, besides the findings, the inputs Phase 6 items 6.4–6.7 test (2.20.0): `cdn_waf_suspects` (Step 3.5 `cdn_waf_suspect` list, empty when the probe was skipped), whether `indexnow_missing` was reported, `utm_survival.kept`, and `site_profile.analytics_ai_channel`, `site_profile.bing_verified` and `site_profile.cdn`. A missing input means the item is skipped, never assumed.
- `--fix` → walk findings where `is_fix_eligible: true` per `references/fix-allowlist.md`; per-finding diff preview gate; end with `/rewind` reminder. Allowlist **#12 IndexNow key-file scaffold** (2.20.0) comes from an `indexnow_missing` finding with `is_fix_eligible: true`: the gate preview shows the placeholder file plus the allowlist's three manual steps, it never writes a real key or wires the ping, and its score recovery is **+0** (a placeholder key does not change the score — `indexnow_missing` is info/low).

---

## Step 8 — Closing

If default mode, end with:

> Run `/bx:seo --plan` to convert top findings into a phased rewrite brief, or `/bx:seo --fix` for safe-allowlist mechanical fixes (placeholders + TODO markers, never fabricated copy). Run `/bx:seo --url https://your-domain.com` to add live HTML diff, sitemap URL probe and the AI-crawler delivery probe.

---

## Quick Reference

| Want... | Use... |
|---------|--------|
| Per-commit / diff quality (quick / thorough) | `/code-review` / `/bx:review` |
| Dead code, unused deps | `/bx:clean` |
| Repo-wide architecture audit | `/bx:arch` |
| Repo-wide test suite audit | `/bx:tests` |
| **Repo-wide SEO + GEO audit (web only)** | **`/bx:seo` (this)** |
| Plan a SEO/GEO improvement effort | `/bx:seo --plan` |
| Apply safe SEO scaffolds | `/bx:seo --fix` |
| Live HTML diff + sitemap URL probe | `/bx:seo --url <base>` |
| Check what each AI crawler is actually served (CDN/WAF blocks, robots/Content-Signal conflicts, utm_source survival, IndexNow key) | `/bx:seo --url <base>` (or `site_base_url` in config.yaml) — Step 3.5 |
| Find JS-added noindex/canonical and content AI crawlers can't see | `/bx:seo --url <base>` with a Playwright MCP enabled — Step 3.4 render-compare |
| Track Bing AI citations | Export AI Performance from Bing Webmaster Tools into `.seo-data/bing/exports/` — Step 1.6.15 |
| Tell an AI Overview CTR squeeze or a Google update from a site regression | GSC API enabled (`.seo-data/gsc/config.yaml`) — `sa-trends` segments + ranking-update windows |
| Update business context (goals, money pages, markets, AI policy) | `/bx:seo --profile` |
| Unattended run, no questions | `/bx:seo --no-ask` |
| Not sure where to start | `/bx:health` |
