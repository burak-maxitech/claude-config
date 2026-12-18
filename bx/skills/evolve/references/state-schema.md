# Upstream Watch State — Schema + Update Mechanics

Loaded by the orchestrator at the start of every `/bx:evolve` run. Defines the canonical shape of `docs/upstream/state.json`, the lifecycle rules governing each field, and the exact procedure for reading and writing the file. **This file owns the read/write procedure — `SKILL.md` must reference this file rather than restate the mechanics.** All examples below are normative — the orchestrator compares live state against these shapes when validating a read.

All dates and timestamps in this schema are UTC ISO format: `YYYY-MM-DD`.

---

## Watermark object

The watermark records the furthest upstream point checked on the most recent completed run. A null value means "never checked" — the first run performs a full audit regardless of how far back the changelog goes.

```json
{
  "watermark": {
    "last_changelog_version": "2.1.170",
    "docs_checked_at": "2026-06-09",
    "community_checked_at": "2026-06-09",
    "changelog_gap": null,
    "docs_pages": {
      "https://code.claude.com/docs/en/hooks": { "hash": "f3e50ab36bf5…", "scanned": "2026-10-21" }
    },
    "inventory_hash": "9c1d…"
  }
}
```

### Field definitions

| Field | Type | Meaning |
|---|---|---|
| `last_changelog_version` | string or null | The **unprefixed** claude-code version string (e.g. `"2.1.170"`) of the highest changelog entry processed in the last run. Release tags carry a leading `v` (e.g. `v2.1.170`) which is stripped before storing or comparing — the normalization rule is defined in `bx/skills/evolve/references/scan-changelog.md`. On the next run, only entries tagged AFTER this version are fetched. "After" is defined as release order returned by `gh release list` (newest-first tag order); CHANGELOG.md document order is the fallback when `gh` is unavailable. Null on first run → fetch the full changelog. |
| `docs_checked_at` | ISO date string or null | The date (YYYY-MM-DD) the Anthropic docs pages were last fetched and scanned. Advances ONLY if the docs lane ran this run (lane_status ok or degraded). A lane that was skipped or unavailable keeps its previous timestamp so the missed range is re-checked next run. Null on first run. |
| `community_checked_at` | ISO date string or null | The date (YYYY-MM-DD) the community lane (bounded WebSearch over community content) last ran. Advances ONLY if the community lane ran this run (lane_status ok or degraded). Skipped via `--no-community` or unavailable → keeps its previous timestamp. Null on first run. |
| `changelog_gap` | object or null | Null when the changelog lane's fetched window reached the watermark anchor on the last run. Otherwise `{"after": "<anchor version>", "before": "<oldest version seen>", "recorded": "YYYY-MM-DD"}`: the releases strictly between `after` and `before` were never scanned. Set, cleared and rendered per `scan-changelog.md` Step 1 and `SKILL.md` Step 6; this file owns only the shape. |
| `docs_pages` | object | One entry per allowlisted docs page the docs lane has fully evaluated, keyed by canonical URL: `{"hash": <40-hex sha1 of the page's markdown rendering, site preamble stripped and whitespace normalized>, "scanned": "YYYY-MM-DD"}`. Probed before dispatch by `bx/skills/evolve/scripts/docs-page-hashes.py` (read-only); written at Step 6 for pages the lane fetched successfully this run, kept for unchanged pages, left as they were for pages that failed (so they are re-scanned next run). `{}` means no page has been hashed yet — the next run scans every page. Pages removed from the allowlist keep their entry harmlessly; the probe only reports allowlisted URLs. |
| `inventory_hash` | string or null | sha1 of the sorted, de-duplicated capability inventory (Step 0.2) at the last run whose docs lane was `ok` or `current`. When the live inventory's hash differs, the docs lane re-reads every page regardless of page hashes — the comparison baseline changed, not the pages. Null until the first 2.12.0 run completes. |

### Why the watermark matters

Without it, every run would re-evaluate the entire changelog from the beginning. Most of the time the orchestrator would reach the same "already applied" or "already rejected" verdict for each entry — wasting tokens and obscuring the genuinely new findings the user needs to act on. The watermark makes runs incremental: only changes since the last run reach the report.

The watermark advances at the END of every run (Step 6), not the beginning. Advancing at the start would mean a partial failure (network error mid-run, skill crash) marks entries as checked when they were never fully evaluated.

Each `*_checked_at` field advances ONLY if that source class was actually checked this run (lane_status ok or degraded). A lane that was skipped (`--no-community`) or unavailable keeps its previous timestamp so the missed range is re-checked next run.

### Null-seed shape (first-run / recovery)

When `docs/upstream/state.json` is missing (first-ever run or corrupted), Step 0 recreates it from this normative null-seed shape via Write, then treats the run as `--full`:

```json
{
  "watermark": {
    "last_changelog_version": null,
    "docs_checked_at": null,
    "community_checked_at": null,
    "changelog_gap": null,
    "docs_pages": {},
    "inventory_hash": null
  },
  "decisions": []
}
```

This is the committed initial file shape and the recovery form — both are identical. Every field that appears in a non-seed state.json is populated by the skill during its first successful run.

---

## Decision entry schema

Each entry in the `decisions` array represents one actionable finding that has been evaluated. An entry is created when a finding is first surfaced (as `open`) and updated in-place when a verdict is reached. The `decisions` array never has duplicate `finding_id` values — every verdict (applied/rejected/deferred) overwrites the existing entry in place; a second entry for the same `finding_id` is never appended.

```json
{
  "decisions": [
    {
      "finding_id": "a3f2c1b9e4d07f8a6c2e1b3d5f7a9c0e12345678",
      "decision": "applied",
      "date": "2026-06-09",
      "source_url": "https://code.claude.com/docs/en/skills",
      "affected_capability": "bx:seo/allowed-tools",
      "source_content_hash": "7f83b1657ff1fc53b92dc18148a1d65dfc2d4b1d",
      "class": "breakage",
      "title": "`allowed-tools` entry missing for Bash helper",
      "note": "Added allowed-tools entry for new Bash helper per claude-code 1.7.0 release notes.",
      "proposed_edit": "bx/skills/seo/SKILL.md allowed-tools: add `Bash(gsc-parse-helper.py *)`",
      "affected_files": ["bx/skills/seo/SKILL.md"],
      "source_excerpt": "### Permissions
Skills may now grant Bash helpers by exact command prefix …",
      "citation": "https://code.claude.com/docs/en/skills#permissions · v1.7.0 release notes"
    },
    {
      "finding_id": "b9c4e2f1a0d5b7c3e6f8a2d4b6c8e0f2a4b6c8e0",
      "decision": "rejected",
      "date": "2026-06-08",
      "source_url": "https://code.claude.com/docs/en/hooks",
      "affected_capability": "bx:save/session-start",
      "source_content_hash": "da39a3ee5e6b4b0d3255bfef95601890afd80709",
      "class": "best_practice",
      "title": "Session-start hook pattern differs from bx approach",
      "note": "The suggested hook runs on every session-start; bx already handles this via session-start-context scripts."
    },
    {
      "finding_id": "c1d5e9f3b7a2c6d0e4f8a3b7c1d5e9f3b7a2c6d0",
      "decision": "open",
      "date": "2026-06-09",
      "source_url": "https://code.claude.com/docs/en/settings",
      "affected_capability": "bx:clean/allowed-tools",
      "source_content_hash": "9e107d9d372bb6826bd81d3542a419d6a3b1c5d2",
      "class": "best_practice",
      "title": "allowed-tools pattern syntax update for /bx:clean",
      "note": null,
      "proposed_edit": "`Bash(find:*)` → `Bash(find *)` in bx/skills/clean/SKILL.md and the three cleanup agents",
      "affected_files": ["bx/skills/clean/SKILL.md", "bx/agents/cleanup-files-code.md", "bx/agents/cleanup-deps-config.md", "bx/agents/cleanup-styles-tests.md"],
      "source_excerpt": "### Tool permission patterns
Use a space before the wildcard …",
      "citation": "https://code.claude.com/docs/en/settings#permissions"
    },
    {
      "finding_id": "d2e6f0a4b8c2e6f0a4b8c2e6f0a4b8c2e6f0a4b8",
      "decision": "deferred",
      "date": "2026-06-09",
      "source_url": "https://code.claude.com/docs/en/hooks",
      "affected_capability": "bx:health/hooks-rework",
      "source_content_hash": "1f8ac10f23c5b5bc1167bda84b833e5c057a77d7",
      "class": "opportunity",
      "title": "Hooks rework could simplify /bx:health session orientation",
      "note": "Hooks rework is high-effort; revisit after /bx:webdesign dogfood is complete."
    }
  ]
}
```

### Field definitions

| Field | Type | Required | Meaning |
|---|---|---|---|
| `finding_id` | string (40-char hex SHA-1) | yes | Stable identifier for this finding. Computed as `sha1(source_url + "\|" + affected_capability)` where `source_url` is the canonicalized URL of the upstream source page (see canonicalization rule below) and `affected_capability` is a short normalized string identifying the bx feature area (e.g. `"bx:seo/allowed-tools"`, `"bx:save/agent-model"`). The same finding_id is produced on every run from the same source + capability pair — this is what prevents duplicates and lets the orchestrator match a live finding to its stored verdict. |
| `decision` | enum string | yes | Current verdict: `open` (surfaced, not yet acted on), `applied` (fix merged into the bx plugin), `rejected` (evaluated and deliberately skipped), or `deferred` (will apply later; re-raised on every run until changed). |
| `date` | ISO date string (YYYY-MM-DD) | yes | Date the entry was created or last transitioned to a new verdict. Set to today on creation; updated to today when any verdict (applied/rejected) overwrites `open`. Exception: deferred re-surfacing (Rule 5) keeps the original deferral date — `date` is NOT updated on re-surface, only on a subsequent verdict change. |
| `source_url` | string | yes | The canonicalized URL of the upstream source page that drove this finding (see canonicalization rule below). Makes `finding_id` recomputable from stored state and makes the log self-describing. |
| `affected_capability` | string | yes | The capability string used in the `finding_id` computation (e.g. `"bx:seo/allowed-tools"`). Makes `finding_id` recomputable from stored state without re-running the hash logic over free-text fields. |
| `source_content_hash` | string (40-char hex SHA-1) | yes | Normalized SHA-1 of the specific upstream section text that drove this finding (the cited paragraph or bullet, not the whole page). Used by the trigger-based re-raise rules for `rejected` and `deferred` entries — see Rules 3 and 5. |
| `class` | enum string | yes | The finding's class at its last surfacing: `breakage`, `best_practice`, or `opportunity`. Always non-null for stored entries — `lane-unavailable-*` sentinels are never written to the `decisions` array (they are lane-health reports, not actionable findings), so every stored entry has a non-null class. **Why stored:** carried-forward findings must be renderable in the report's Section 4 from state alone — without a stored class the orchestrator cannot label entries no lane re-emitted this run. |
| `title` | string | yes | The finding's one-line title at its last surfacing (e.g. `` "`allowed-tools` glob syntax changed" ``). Always non-null for stored entries — same reason as `class`: sentinels never enter the `decisions` array. **Why stored:** same reason as `class` — Section 4 rendering requires it without a live lane re-emit. |
| `note` | string or null | yes (nullable) | Human-readable explanation of the verdict — a one-liner covering what was done or why it was skipped. The key must always be present; the value may be null (use null, not absent key). |
| `proposed_edit` | string or null | yes (nullable) | The lane finding's `proposed_edit` at the entry's last surfacing — prose plus concrete `old → new` where the lane gave one. **Why stored:** a Section 4 carried-forward entry is fix-eligible only from state (no lane re-emitted it), so the edit must live here. Kept verbatim on transition to `applied`/`rejected` as history. |
| `affected_files` | array of strings | yes (may be empty) | Repo-relative paths from the lane finding's `affected_files` (Grep-populated, sibling echoes included). Empty only on non-`open` entries or legacy entries. `--fix` re-greps these before offering a carried-forward entry (`fix-mode-evolve.md`). |
| `source_excerpt` | string or null | yes (nullable) | The lane's verbatim heading-bounded extract — the hash input. Stored so a carried-forward entry's `source_content_hash` is explainable and re-computable without a fetch. |
| `citation` | string or null | yes (nullable) | The lane finding's `citation` string (release URL and/or doc URL with anchor). Rendered in Section 4 and the fix gate. |

**Legacy entries (written before bx 2.11.0)** carry only the first nine keys. The validator warns on them and never fails; they are display-only in `--fix` until a lane re-emits them or the one-time triage fills the four fields. New or updated entries always carry all thirteen keys, in schema order.

**The sentinel hash `0000000000000000000000000000000000000000`** stands for "no comparable source text stored". It is written when a lane returned no usable `source_excerpt` (the five pre-2.11.0 entries were backfilled with it). Rules 3, 5 and 6 treat the sentinel as *never compared*: a live re-emit stores the live hash and proceeds as if the stored and live hashes were equal — never as "source changed". An empty string is not a valid hash and the validator rejects it.

### finding_id computation (normative)

Computed by the ORCHESTRATOR at consolidation time, not by lane agents. Lane agents return `source_excerpt` (the verbatim heading-bounded extract), `source_url`, and `affected_capability`, and set `finding_id: null`. The orchestrator runs the snippet below via `Bash(python:*)` to produce the final `finding_id`.

```python
import hashlib
finding_id = hashlib.sha1(
    (source_url + "|" + affected_capability).encode("utf-8")
).hexdigest()
```

The `affected_capability` string must be normalized before hashing: `bx:<owner>/<area>` with forward-slash separators, no trailing slash, no spaces; `<owner>` is lowercase, `<area>` is lowercase except the pinned `tool:<Tool>` form, which keeps the tool's own case (`bx:webdesign/tool:TaskStop`), and may carry one `:` category prefix (`tool:`, `builtin:`, `idiom:`). Example: `"bx:seo/allowed-tools"` not `"bx:seo / Allowed Tools"`. (The validator's pattern is `^bx:[a-z0-9-]+/[A-Za-z0-9:/_.-]+$`; before 2.12.0 it rejected `:` and uppercase — found by running the first 2.12.0 state write.) Since bx 2.12.0 a lane does not compose the string at all: it is one of the pinned `bx/skills/evolve/capabilities.json` entries, copied verbatim (lane-contract.md §1), so this rule describes a form every entry already satisfies and binds only legacy entries written before the pin.

**Pain-point findings — `bx:pain/<id>` convention:** when a finding addresses a known pain point from the `pain_point_list` rather than a specific capability in the `capability_inventory`, set `affected_capability` to `bx:pain/<id>`, where `<id>` is the registry id the orchestrator passed alongside the pain point's text (see **Pain registry** below). Lanes never derive the id from the text and never invent one: a pain point arrives as `{id, text}` and the id is copied verbatim. **Why:** before bx 2.11.0 the id was a kebab-case slug of the pain-point prose, so every rewording of a Known Issue produced a new `finding_id` for the same concern (eight stored slugs covered five concerns). Apply the same normalization (lowercase, no trailing slash, no spaces) before hashing — a valid id already satisfies it.

### Pain registry — `docs/upstream/pain-points.json` (normative)

The registry gives every pain point a stable id that survives rewording. `/bx:evolve` is its only writer (Step 0.3 rebuilds it in-context, Checkpoint 1 writes it); `/bx:save` and every other skill leave it alone. It is created on the first 2.11.0 run and committed with `state.json`.

```json
{
  "pain_points": [
    {
      "id": "plugin-cache-staleness",
      "text": "Plugin-versioning sharp edge (S54)",
      "source": "claude-md",
      "status": "active",
      "aliases": ["plugin-cache-staleness-after-every-push-activation-gap"],
      "first_seen": "2026-06-10",
      "last_seen": "2026-10-20"
    }
  ]
}
```

| Field | Meaning |
|---|---|
| `id` | Stable kebab-case identifier (`[a-z0-9-]+`, ≤40 chars). Never changed, never reused, never deleted. |
| `text` | The pain point's current lead text as read this run (≤160 chars, markers stripped). Updated whenever the lead changes; the id does not. |
| `source` | `claude-md` (CLAUDE.md `## Known Issues / Blockers`) or `status-md` (`docs/STATUS.md` `## Next Steps`). Updated if the item moves. |
| `status` | `active` — the lead was found this run; `retired` — it was not (the issue was resolved, archived or dropped). A retired id reactivates if its lead reappears. |
| `aliases` | Earlier ids or pre-2.11.0 slugs that denote the same concern. Unique across the whole registry; an alias is never also an id. Used only by matching and by the validator's rewrite check. |
| `first_seen` / `last_seen` | ISO dates of the first and most recent run that found the lead. |

**Sources and leads.** A pain point is an entry of CLAUDE.md's `## Known Issues / Blockers` (entry and lead exactly as `save/references/mode-update.md` Part 1.7 defines them — a bold phrase or a top-level bullet; the `> Archived issues:` and `> Session state:` blocks are not entries) or a numbered item of `docs/STATUS.md`'s `## Next Steps`. The **lead** is the bold phrase when the item opens with one, otherwise the text before the first ` — ` or `. `. `text` is the lead with `**`, list markers and the trailing `:`/`.` removed.

**Significant words** are the lead's lowercase tokens — runs of letters and digits joined by `-`, `.` or `:` — with at least four alphanumerics, possessive `'s` dropped, excluding `this that with from into when then than they have been will skill skills still after before`. Code spans count as words (`start-claude.ps1` → `start-claude.ps1`, `/bx:arch` → `bx:arch`).

**Matching, in order, for each lead read this run:**
1. An active or retired entry whose `text`'s significant words share at least **K** with the lead's first six significant words → that entry (update `text`, `source`, `last_seen`; set `active`). K is three, or the lead's whole significant-word count when that is smaller: a two-word lead such as `Dogfood /bx:health` matches on both words, and a one-word lead on its one word (found by running 2.12.0 — the fixed three let two short leads spawn duplicate ids of entries they matched exactly).
2. Else an entry one of whose `aliases`, read as words split on `-`, shares at least K with those six → that entry, same updates.
3. Else a new entry: `id` = the first four significant words, each reduced to `[a-z0-9-]`, joined by `-`, dropping trailing words that would push the id past 40 chars (on collision append `-2`, `-3`, …); `aliases: []`, `first_seen = last_seen = today`, `active`.

Two leads may not match the same entry in one run: if they do, the second lead gets a new entry and the orchestrator notes the near-duplicate in the report footer. After all leads are processed, every entry not matched this run becomes `retired` (its `last_seen` unchanged). Nothing is ever removed.

**Hand-off to the lanes.** `pain_point_list` in the Step 2 context block is the list of **active** entries as `{id, text}` objects in registry order. A lane's pain-point finding sets `affected_capability: bx:pain/<id>` with the id copied verbatim. The validator rejects a `bx:pain/<x>` whose `<x>` is an alias or unknown, so a stored entry must always point at an id — the one-time 2.11.0 migration rewrote the pre-registry slugs to ids and recomputed their `finding_id`s.

### source_url canonicalization (normative)

Applied to `source_url` before hashing into `finding_id` and before storing the field:

- Lowercase the scheme and host (e.g. `HTTPS://Code.Claude.com` → `https://code.claude.com`).
- Strip any `#fragment` component.
- Strip a single trailing slash from the path (e.g. `/docs/en/hooks/` → `/docs/en/hooks`).
- Drop any `utm_*` query parameters; keep all other query parameters verbatim.

### source_content_hash normalization (normative)

Computed by the ORCHESTRATOR at consolidation time by applying the function below to the lane agent's `source_excerpt` field. Lane agents return the raw verbatim extract as `source_excerpt` and do not compute hashes (they have no hashing tool). The orchestrator runs this snippet via `Bash(python:*)`.

Without normalization, CRLF/wrapping/rendering differences between fetches would spuriously re-raise every rejected finding on re-check.

```python
import hashlib, unicodedata, re

def source_content_hash(text: str) -> str:
    normalized = unicodedata.normalize("NFC", text)
    stripped = normalized.strip()
    collapsed = re.sub(r"[ \t\n\r]+", " ", stripped)
    return hashlib.sha1(collapsed.encode("utf-8")).hexdigest()
```

---

## Lifecycle rules

These rules are invariants — the orchestrator must not deviate from them. Each rule is stated with its reason because the reason is the guard against well-intentioned improvisation that breaks the contract.

### Rule 1: New actionable findings are written as `open` at the Step-4 checkpoint

When the orchestrator identifies a finding that has no existing `finding_id` entry in `decisions`, it writes a new entry with `decision: "open"` at the Step-4 checkpoint (the first state write of every run, covering new `open` entries + re-raise transitions, written before the report is rendered). **Why:** findings survive watermark advances. Because every undecided finding persists as an `open` entry and re-surfaces in every report until the user reaches a verdict, the watermark can safely advance at the end of every run — there is no risk of a finding disappearing between runs just because the watermark moved past its source version. A crash between the checkpoint write and Step 5 leaves state current; re-running re-surfaces findings from state rather than re-announcing them as new.

### Rule 2: Every verdict overwrites the entry in place

Every verdict — `applied`, `rejected`, or `deferred` — overwrites the existing entry in place. The orchestrator updates `decision`, `date` (to today, except deferred re-surfacing per Rule 5), `source_content_hash` if the content was re-fetched, and `note`. It does NOT append a new entry. **Why:** one `finding_id` → one entry is a hard invariant. Appending would create duplicates that the dedup logic would have to resolve at read time, making the schema order-dependent and fragile. Overwriting in-place keeps the array flat and lookup O(n) with a simple find-by-id.

When `--fix` mode is active and the user approves a fix: `decision` → `applied`, `date` → today, `note` → description of what was changed.

When the user rejects a finding: `decision` → `rejected`, `date` → today, `note` → reason.

When the user defers a finding: `decision` → `deferred`, `date` → today (the original deferral date, preserved by Rule 5 on subsequent re-surfaces), `note` → reason.

### Rule 3: `rejected` findings use trigger-based re-raise — never proactive re-fetch

A `rejected` finding is re-raised ONLY when a current run's lane emits a finding whose `finding_id` matches the stored `rejected` entry. The orchestrator does NOT proactively fetch stored `source_url` values to check whether rejected entries have changed. Sources behind the watermark that no lane re-surfaces are never re-checked — if the source never reappears in a run's output, there is nothing to re-litigate.

**Trigger mechanics:** when a live finding matches a `rejected` entry's `finding_id`, compare the live finding's `source_content_hash` (computed from the freshly fetched content using the normalization function above) to the stored `source_content_hash`:

- **Hash unchanged:** the source section is the same as when rejected. Suppress the finding from the report; count it in the report footer as "N rejected (unchanged, suppressed)".
- **Hash changed:** the source section has been rewritten — the old rejection no longer applies. Surface the finding badged `[re-raised — source changed since rejection]`. Update the stored entry: `decision` → `open`, `source_content_hash` → new hash, `date` → today.

**Why trigger-based:** proactive re-fetching every rejected URL on every run would consume tokens and quota proportional to the decision log size, not the delta since the last run. The whole point of the decision log is to make runs incremental. A rejection is a claim about a specific piece of guidance; if the guidance never reappears in the current scan, the rejection still stands.

### Rule 4: Each watermark timestamp advances only if its lane ran this run

After all findings have been written to state (Rule 1) and any `--fix` verdicts applied (Rule 2), the orchestrator updates the watermark fields at Step 6: `last_changelog_version` to the highest tag processed. `docs_checked_at` advances to today ONLY if the docs lane ran this run (lane_status ok or degraded). `community_checked_at` advances to today ONLY if the community lane ran this run. A lane that was skipped (`--no-community`) or unavailable keeps its previous timestamp, ensuring the missed range is re-checked on the next run. A lane marked `current` (SKILL.md Step 1.5: the stored value already equals the lane's head, so it was not dispatched) also keeps its value — there is no missed range, and nothing to advance to. `docs_pages` and `inventory_hash` follow the docs lane's status by the rules in SKILL.md Step 6: page hashes are stored only for pages fetched successfully, and the inventory hash advances only on `ok` or `current`.

**Why:** advancing at the end, not the beginning, means a failed or partial run leaves the watermark at the last fully-completed run's value. Per-lane tracking means a `--no-community` run does not falsely claim community sources were checked.

### Rule 5: `deferred` findings re-surface on every run until explicitly decided

A `deferred` entry re-surfaces in every report badged `[deferred <original date>]`. The stored `date` keeps the original deferral date and is NOT updated on re-surfacing. **Why:** deferred entries are the user's "I'll handle this later" signal; hiding them would lose track of pending work.

**Trigger mechanics for content change:** if a current run's lane emits a live finding whose `finding_id` matches a `deferred` entry AND the live finding's `source_content_hash` differs from the stored one, update the stored `source_content_hash` to the new hash and note "source changed since deferral" in the report alongside the `[deferred <original date>]` badge. The `date` field still keeps the original deferral date.

Any later verdict (applied/rejected) overwrites the `deferred` entry per Rule 2 — the entry transitions fully to the new verdict.

### Rule 6: `applied` findings use the same trigger-based re-raise as `rejected`

An `applied` entry is never proactively re-fetched (Rule 3's reasoning applies unchanged). When a current run's lane re-emits a finding whose `finding_id` — or, failing an exact match, whose `source_url` plus overlapping `affected_files` (`SKILL.md` Step 3.4) — matches a stored `applied` entry, compare hashes:

- **Hash unchanged, or stored hash is the sentinel:** suppress; footer counts "N applied (unchanged, suppressed)". Refresh what is missing from the live finding: a sentinel hash becomes the live hash (so the next comparison is real), a null `source_excerpt` becomes the live excerpt, and a legacy 9-key entry gains `proposed_edit`, `affected_files`, `source_excerpt`, `citation`. `decision`, `date` and `note` are untouched. These refreshes are Checkpoint-1 writes.
- **Hash changed:** surface badged `[re-raised — source changed since application]`. Update the stored entry: `decision` → `open`, `source_content_hash` → new hash, `date` → today, `note` → `"was applied: "` + the previous note, `title` → the live finding's one-line `upstream_delta` (the new text is why it re-raised), and refresh `proposed_edit`, `affected_files`, `source_excerpt`, `citation` from the live finding. `class` keeps its stored value.

**Why:** the docs lane is stateless and re-reads every allowlisted page on every run, so every applied docs finding re-emits forever. Without this rule those re-emits land in no branch at all — the pre-2.11.0 defect that let a v2.1.233 finding re-enter the log beside its own applied twin under a different capability string.

---

## Update mechanics

The entire file is rewritten at exactly three sanctioned checkpoints per run. No appending, no shell-based in-place edits, no `jq` streaming writes that assume a particular shell environment, and no per-finding mid-pass writes. Since bx 2.22.0 Checkpoints 1 and 3 are one write made by `bx/skills/evolve/scripts/consolidate.py` (SKILL.md Step 3): a single process reads the file, applies the lifecycle rules, validates the result with `check-state.py` in a throwaway folder and replaces the file atomically, or leaves it untouched when validation fails. Checkpoint 2 is still the orchestrator's own Read-modify-Write, and it re-reads the file first. This file owns this procedure — `SKILL.md` must reference here rather than restate it.

**Three-checkpoint rule:**

1. **Checkpoint 1 — end of Step 4** (new `open` entries, re-raise transitions, Rule-5 deferred hash updates, Rule-6 refreshes of applied entries, and the pain-registry write): written before the report is rendered so report and state agree. This is the only *decision-log* write in default-mode runs (the Checkpoint-3 watermark write still happens at Step 6).
2. **Checkpoint 2 — end of the `--fix` pass, OR immediately on abort**: one write covering all verdicts of the pass. Record verdicts in-context as the pass proceeds; do not write after each verdict.
3. **Checkpoint 3 — Step 6 watermark advance**: the watermark-field update write, made together with Checkpoint 1 by the script in every run since 2.22.0. Before 2.22.0 it could be merged with the nearest prior checkpoint — Checkpoint 2 in `--fix` runs, or Checkpoint 1 in default runs (lane statuses are known by Step 3, so the watermark values are already final at the CP1 write) — write both together in a single Write call.

**Canonical procedure (the script follows it for Checkpoints 1 and 3; the orchestrator follows it by hand for Checkpoint 2, starting from a fresh Read):**

1. **Read** `docs/upstream/state.json` via the Read tool at the start of the run (Step 0). Deserialize into an in-context object.
2. **Modify** the in-context object as findings are evaluated and verdicts recorded throughout the run. Do not write between checkpoints.
3. **Validate** the modified object before writing: confirm the `decisions` array has no duplicate `finding_id` values; confirm all required fields are present on every entry in schema order (legacy 9-key entries are exempt from the four 2.11.0 fields — they warn, never fail); confirm `decision` values are in the allowed enum set; confirm `finding_id` and `source_content_hash` are 40 lowercase hex characters (the sentinel counts; `""` does not); confirm each `finding_id` equals `sha1(source_url|affected_capability)`; confirm every `bx:pain/<id>` capability names an `id` (not an alias) in `docs/upstream/pain-points.json` when that file exists — a missing registry is a warning, not a failure (pre-2.11.0 state; Step 0.3 creates the file on the next run that reaches Checkpoint 1). These checks are mechanical: run `python -I bx/skills/evolve/tests/check-state.py .` after the Write and treat a non-zero exit as a validation failure to report (the pre-write in-context check and the post-write script must agree). **On ANY validation failure, do NOT write the file.** Report the validation failure in the run output and leave `state.json` untouched so the previous valid state is preserved.
4. **Write** the validated object back to `docs/upstream/state.json` via the Write tool, serialized as pretty-printed JSON (2-space indent, keys in schema order). The Write tool is an atomic overwrite — no temp file needed.

**Why no shell-based writes:** this rules out writes spread over several shell calls, not the script: `consolidate.py` reads, validates and replaces the file inside one process. Shell state does not persist across Bash tool calls in Claude Code. A `jq` command that reads from a file in one Bash call and writes in another has no guaranteed consistency if the run interleaves tool calls. The Read-modify-in-context-Write pattern keeps the entire state transition inside a single logical unit the orchestrator controls, with no shell state assumptions.

**Why no appending:** appending a new JSON object to a `.json` file produces invalid JSON. Appending NDJSON-style would require a reader that handles both empty-array `[]` and NDJSON format. The canonical format is a single valid JSON document; rewriting the whole file keeps the format simple and the reader trivial.

**Schema order for serialization** (use this key order for readability):

```
state.json root:
  watermark:
    last_changelog_version
    docs_checked_at
    community_checked_at
    changelog_gap
    docs_pages
    inventory_hash
  decisions: [
    finding_id
    decision
    date
    source_url
    affected_capability
    source_content_hash
    class
    title
    note
    proposed_edit
    affected_files
    source_excerpt
    citation
  ]
```
