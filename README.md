# actiontrack

**Meeting-note action items → tracked items → Gmail drafts for human review. Never sends email.**

Team meeting notes pile up as Markdown files in `notes/`, and action items get lost. `actiontrack` reads those notes, extracts every action item (owner, task, due date resolved against the *meeting* date), tracks items across meetings without duplicates, and drafts follow-up emails as **Gmail drafts** for a human to review and send.

Built with Spec-Driven Development: [`specs/requirements.md`](specs/requirements.md) (R1–R46, N1–N10), [`specs/design.md`](specs/design.md), [`specs/tasks.md`](specs/tasks.md). Requirement → test traceability: [`docs/traceability.md`](docs/traceability.md). Real output: [`docs/sample-run.md`](docs/sample-run.md).

> **Status of the real Gmail draft run: pending the maintainer's one-time Google login.** Everything else is verified (325+ tests, 96% coverage). The login is a single command; see [Gmail MCP configuration](#gmail-mcp-configuration-option-a).

---

## Contents
- [Setup](#setup)
- [Gmail MCP configuration (Option A)](#gmail-mcp-configuration-option-a)
- [Usage and sample output](#usage-and-sample-output)
- [Design decisions](#design-decisions)
- [Assumptions](#assumptions)
- [Edge-case handling](#edge-case-handling)
- [Where AI is (and is not) used](#where-ai-is-and-is-not-used)
- [Exit codes](#exit-codes)
- [Development](#development)
- [Known limitations](#known-limitations)
- [Future work](#future-work)

## Setup
Requirements: [uv](https://docs.astral.sh/uv/) (Python 3.12 is installed and pinned by uv), and Node.js ≥ 18 only for real Gmail drafts.

```bash
uv sync                      # creates .venv with Python 3.12 and all dependencies
uv run actiontrack --help
cp .env.example .env         # optional: DB path, frozen today, Gmail server settings
cp people.example.yaml people.yaml   # optional: real names, aliases and emails
```

Optional `--llm-assist` support: `uv sync --extra llm` (installs `anthropic`) and set `ANTHROPIC_API_KEY`.

Global options (before the command): `--db PATH` (env `ACTIONTRACK_DB`, default `.actiontrack/actiontrack.db`), `--today YYYY-MM-DD` (env `ACTIONTRACK_TODAY`), `--people FILE` (env `ACTIONTRACK_PEOPLE`, default `./people.yaml` if present).

## Gmail MCP configuration (Option A)
`actiontrack` is its **own MCP client** (official `mcp` Python SDK). It launches a local Gmail MCP server, [`@artymclabin/gmail-mcp@1.2.4`](https://github.com/ArtyMcLabin/Gmail-MCP-Server), over stdio, using that server's own Google login. Full details, including the verified tool list: [`docs/gmail-mcp-setup.md`](docs/gmail-mcp-setup.md).

1. Google Cloud Console: enable the **Gmail API** and create an **OAuth client ID** of type *Desktop app*. Save the JSON as `~/.gmail-mcp/gcp-oauth.keys.json`.
2. One-time login (opens a browser; tokens go to `~/.gmail-mcp/credentials.json`, outside the repo):
   ```bash
   npx -y @artymclabin/gmail-mcp@1.2.4 auth --scopes=gmail.compose
   ```
3. (Optional) override the server command and credential paths in `.env` (see `.env.example`).

**Safety:** the app may call only `draft_email`. A hard-coded allowlist plus a guard that wraps the MCP session raise `ForbiddenToolError` (exit 7) for anything else, especially `send_email`, `reply_all`, `send_draft` and `create_filter`, *before* the server is contacted. Google has no drafts-only scope (`gmail.compose` can send), so this guarantee lives in code and tests. Claude Code is separately blocked from Gmail send/reply/forward tools by `.claude/settings.json`.

Option B (creating the draft through a Claude Code session connector) is documented as a fallback only and **was not used**.

## Usage and sample output
All output below is real (from [`docs/sample-run.md`](docs/sample-run.md), with `--today 2026-10-15` frozen so overdue is meaningful).

### `ingest <folder>`
```console
$ uv run actiontrack ingest notes/
Ingest report for notes
Files: 36 scanned · 31 parsed · 5 skipped · 0 filtered by --since
Items: 93 new · 23 merged · 20 updated · 0 unchanged (43 ms)
Skipped files
│ 2026-09-09-notes-final-v2.md │ EMPTY_FILE          │ file is empty                                 │
│ 2026-09-19-offsite-draft.txt │ NOT_MARKDOWN        │ not a .md file; ignored                       │
│ 2026-10-03-sales-pipeline.md │ INVALID_DATE        │ cannot parse meeting date 'sometime last week' │ filename suggests 2026-10-03; shown as a hint only, not used (D3)
│ scratch.md                   │ UNREADABLE_ENCODING │ not valid UTF-8 text (binary or corrupted)    │
│ untitled.md                  │ MISSING_DATE        │ no meeting date found                         │
╭─────────────────────────────────── ⚠ No attendee list ────────────────────────────────────╮
│ • 2026-09-23-standup.md: no attendee list                                                 │
│ Owners matched via other notes (D4):                                                      │
│   - 2026-09-23-standup.md: Rahul → ambiguous [Rahul Mehta, Rahul Verma] (via other notes) │
│   - 2026-09-23-standup.md: Sam → Sam Okafor (via other notes)                             │
╰───────────────────────────────────────────────────────────────────────────────────────────╯
Warnings (13)  … AMBIGUOUS_OWNER, START_OR_EVENT_DATE, EVENT_RELATIVE_DUE, UNRESOLVED_DUE (file:line each)
```
Options: `--since YYYY-MM-DD`, `--strict` (exit 6 if malformed files were skipped), `--dedup-threshold N`, `--llm-assist`, `--json`. Re-running is idempotent: `0 new · 0 merged · 0 updated · 116 unchanged`.

### `list` (filters combine)
```console
$ uv run actiontrack list --owner "Rahul Verma" --status overdue
│ ID      │ Owner       │ Task                                     │ Due        │ Status  │ Src │
│ AT-0008 │ Rahul Verma │ review the schema mapping doc            │ 2026-09-07 │ OVERDUE │   2 │
│ AT-0036 │ Rahul Verma │ add idempotency keys to the payment call │ 2026-09-25 │ OVERDUE │   1 │
│ AT-0021 │ Rahul Verma │ estimate the SSO work                    │ 2026-09-28 │ OVERDUE │   2 │
│ AT-0043 │ Rahul Verma │ fix the top three critical bugs          │ 2026-10-02 │ OVERDUE │   1 │
│ AT-0079 │ Rahul Verma │ patch the outdated express dependency    │ 2026-10-12 │ OVERDUE │   1 │
│ AT-0068 │ Rahul Verma │ start SSO spike                          │ 2026-10-13 │ OVERDUE │   1 │
6 item(s) · today = 2026-10-15
Note: 3 ambiguous item(s) may also belong to Rahul Verma: AT-0040, AT-0056, AT-0074 (not assigned; see `actiontrack show <id>`).

$ uv run actiontrack list --owner Priya
Error: "Priya" is ambiguous: Priya Nair, Priya Shah. Use the full name, e.g. "Priya Nair".     (exit 3)
```
Filters: `--owner NAME` (full name, `Priya N.`, alias, email, or `unassigned` / `ambiguous` / `unknown`), `--status open|done|overdue`, `--due-before YYYY-MM-DD`, `--json`.

### `done <id>` / `reopen <id>`
```console
$ uv run actiontrack done AT-0003
AT-0003 marked done: share first wireframes
$ uv run actiontrack reopen AT-0003
AT-0003 reopened: share first wireframes
```

### `show <id>`
```console
$ uv run actiontrack show AT-0001
│ AT-0001  send the revised quote to Acme                                     │
│ Owner: Priya Nair [resolved] · written as 'Priya' · email -                 │
│ Due: 2026-09-11 [resolved] · phrase 'by Friday'                             │
│ Status: done · completed 2026-09-15 by note                                 │
Sources (3)
│ 2026-09-01 │ 2026-09-01-quote-portal-kickoff.md:9 │   │ - [ ] Priya to send the revised quote to Acme by Friday  │
│ 2026-09-08 │ 2026-09-08-quote-portal-weekly.md:9  │   │ - [ ] Priya N. to send revised quote to Acme — by Friday │
│ 2026-09-15 │ 2026-09-15-quote-portal-weekly.md:9  │ x │ - [x] Priya to send the revised quote to Acme            │
Audit log
│ … │ note │ done │ open → done │ checked in 2026-09-15-quote-portal-weekly.md:9 │
```

### `stats`
```console
$ uv run actiontrack stats
Items: 93 · Open: 80 · Overdue: 51 · Done: 13 (today = 2026-10-15)
… per-owner table (open / overdue / done / total), ambiguous and unassigned rows shown separately …
Owner status: ambiguous 6, resolved 82, unassigned 5 · Due status: none 17, resolved 70, unresolved 6
Oldest open item: AT-0003 (Anita Desai): share first wireframes; first seen 2026-09-01, 44 days ago
```

### `export --format csv|json|md [--output FILE]`
```console
$ uv run actiontrack export --format md | head -3
| ID | Owner | Task | Due | Status | Sources |
|---|---|---|---|---|---|
| AT-0001 | Priya Nair | send the revised quote to Acme | 2026-09-11 | done | 2026-09-01-quote-portal-kickoff.md:9; 2026-09-08-quote-portal-weekly.md:9; 2026-09-15-quote-portal-weekly.md:9 |
```

### `followup <owner>` / `followup --all`
```console
$ uv run actiontrack --people people.example.yaml followup "Meera Iyer" --dry-run
╭─────────────────────── Draft for Meera Iyer (not sent) ───────────────────────╮
│ To: meera.iyer@example.com                                                    │
│ Subject: Follow-up: 7 open action item(s) from our meetings                   │
│ Hi Meera,                                                                     │
│ Overdue (5):                                                                  │
│ - [AT-0026] Update the pipeline sheet (due 2026-09-18) [OVERDUE, 27 days] …   │
│ …                                                                             │
│ No due date (2):                                                              │
│ - [AT-0012] Ask Acme for their procurement contact …                          │
╰───────────────────────────────────────────────────────────────────────────────╯
Dry run: 1 draft(s) shown; Gmail was not contacted.

$ uv run actiontrack followup Priya --dry-run
Error: "Priya" is ambiguous: Priya Nair, Priya Shah. Use the full name, e.g. "Priya Nair".     (exit 3)
```
Options: `--dry-run` (never starts the Gmail server), `--yes` (skip confirmation; without a TTY and without `--yes`, nothing is created, exit 1), `--all` (one draft per resolved owner; ambiguous/unassigned items are listed as skipped), `--template FILE` (`Subject: …`, a blank line, then the body; placeholders `$first_name $full_name $count $overdue_count $today $overdue_section $upcoming_section $nodue_section`). Without an email in `people.yaml`, the draft is created with an empty To and a `NO_RECIPIENT_EMAIL` warning. Emails are never guessed.

Real draft (after the Google login): `uv run actiontrack --people people.yaml followup "Meera Iyer"`. Confirm, then check Gmail → **Drafts**. *(Pending the maintainer's login; see `docs/sample-run.md` §6.)*

## Design decisions
- **Deterministic core.** Parsing, due dates, owner resolution, dedup, status, overdue and storage are plain, pure-ish Python with exhaustive tests. An LLM is never used for them.
- **Dates resolve against the meeting date**, never today. "Today" is only used at query time (overdue) and is injectable (`--today`), so every test is deterministic.
- **Overdue is computed, never stored** (`open AND due_date < today`; due today is not overdue).
- **Never guess people.** Same-first-name collisions become `ambiguous` with candidates; `followup`/`list` refuse ambiguous names (exit 3) and ask for the full name.
- **Dedup** = same owner key AND (same fingerprint of the normalised task OR `rapidfuzz.token_sort_ratio ≥ 88`). `token_set_ratio` was rejected because it scores the near-miss "update CRM notes" vs "update Acme account notes" at 85.7.
- **Idempotent ingest**: sources are keyed by (item, file, line). Re-ingesting changes nothing.
- **SQLite with `PRAGMA user_version` migrations**, one transaction per ingest, and an audit log for every status change.
- **Gmail: defence in depth.** Allowlist, guarded session, single call site, fake-session tests, and Claude Code deny rules.
- Architecture, data model, schema and exit codes: [`specs/design.md`](specs/design.md).

## Assumptions
Approved decisions (full list with sources in `specs/requirements.md` §10 and `docs/AI_USAGE.md`):
- **D1** `Anita & Rahul to …` → one item per owner, sharing a `group_id` (`show` lists linked items). `Lena (with Priya)` → owner Lena, Priya recorded as collaborator.
- **D2** `from 9 Oct` (start date) and `for Saturday 10 Oct` / `for November` (event date) are **not deadlines**: no due date, phrase kept, `unresolved`, warning.
- **D3** Notes with a missing or unparseable meeting date are skipped. The filename date is shown only as a hint and never used.
- **D4** Notes without an attendee list are parsed with a prominent warning. Owners match the global roster only when exactly one person fits.
- **P1** `by Friday` = the first Friday on or after the meeting date, or **the same day** if the meeting is on a Friday.
- **P2** **`next week` = Friday of the following (Mon–Sun) week.** **`by next Tuesday` said on a Monday = Tuesday of the following week** (Mon 2026-10-05 → Tue 2026-10-13, not 10-06). `end of next week` = Friday of the following week; `EOW` = Friday on or after the meeting.
- **P3** Year-less dates use the meeting's year, rolling to next year only if more than 90 days in the past. Numeric dates resolve when only one reading is possible (`15/03` → 15 March); truly ambiguous ones (`04/05`) stay unresolved.
- **P4** `on <date>` is a due date (the task happens that day).
- **P5** A fourth owner status, `unknown`, for names that match nobody (justified extension; see R14).
- **P8** CLI `done`/`reopen` are never overwritten by re-ingesting known sources; an item reappearing open after `[x]` stays done with a warning.
- Other: `EOD`/`today` = meeting date; `tomorrow` = meeting + 1; `end of month` = last day of the meeting's month; `mid-October`, `ASAP`, bare `Q2` and `before <event>` are unresolved. Items are read anywhere in a note, not only under `## Action items`. Hidden files are ignored.

## Edge-case handling
| Case (real example) | Behaviour |
|---|---|
| Same item in 3 meetings (`send the revised quote to Acme`: 09-01, 09-08, 09-15) | 1 item, 3 sources, earliest `first_seen`, most recent explicit due; re-ingest adds nothing |
| `[x]`/`[X]` in a later meeting | item done, `completed_by=note`, audited |
| No owner / `TBD` / `Everyone` / `Team` / `Someone` | `owner=unassigned`, original word kept in `owner_raw` |
| No due date / unparseable due | `due_status=none` / `unresolved` with `due_raw` kept and a warning |
| Two Priyas, two Rahuls | full name, last initial (`Priya N.`), alias or email resolve; bare `Priya` with both present → `ambiguous` + candidates; `followup Priya` → exit 3 |
| Decoy checkboxes in blockquotes, code fences, HTML comments | ignored |
| Malformed files (empty, binary, no header, bad date, `.txt`) | skipped with code + reason, exit 0 (`--strict` → 6) |
| CRLF, `*`/`+` bullets, nesting, `ACTION:` lines, Owner/Action/Due tables, front matter | parsed |
| `by 10% — proposal by 2026-10-09` | due = 2026-10-09 (`by 10%` is not a date) |

## Where AI is (and is not) used
| Area | LLM? | Why |
|---|---|---|
| Dates, owner resolution, dedup, status, overdue, storage | **Never** | Must be deterministic, testable and auditable. A wrong date or owner silently misleads people |
| Lines the rules cannot parse | **Optional** `--llm-assist`, off by default | Free-form phrasing is where rules run out. Only those lines are sent to Claude (`claude-opus-5-5`, structured output validated by Pydantic). Every proposed owner, task word and due phrase must appear **verbatim** in the line, or it is rejected. Accepted values then go through the same deterministic resolvers. Each assisted line is flagged `LLM_ASSISTED` in the report |
| Email text | No | Plain `string.Template`, so output is predictable and reviewable |
| Building the tool | Yes | Claude Code with SDD, `CLAUDE.md` and project skills. See [`docs/AI_USAGE.md`](docs/AI_USAGE.md) |

## Exit codes
`0` ok · `1` aborted (declined / non-interactive without `--yes`) · `2` usage or config error · `3` ambiguous owner · `4` not found · `5` Gmail MCP error · `6` `--strict` with malformed files · `7` forbidden Gmail tool requested · `70` internal error (`ACTIONTRACK_DEBUG=1` for a traceback).

## Development
```bash
uv run pytest                                   # 325+ tests
uv run pytest --cov=actiontrack --cov-report=term-missing   # 96% coverage (gate: 85%)
uv run ruff check . && uv run ruff format --check .
uv run mypy src                                 # strict
UPDATE_GOLDEN=1 uv run pytest -k golden         # regenerate golden files, then review the diff
```
CI (`.github/workflows/ci.yml`) runs ruff, mypy and pytest with coverage on every push and PR. Project conventions for contributors and for Claude Code: [`CLAUDE.md`](CLAUDE.md) and `.claude/skills/`.

## Known limitations
- **No emails in the notes.** Recipients come only from `people.yaml`; `people.example.yaml` contains placeholders.
- The real Gmail draft run needs the maintainer's Google OAuth login (not automatable). Until then `followup` without `--dry-run` exits 5 with a clear message.
- Google's `gmail.compose` scope technically allows sending; actiontrack's guarantee is enforced in code and tests, not by Google.
- Ambiguous items are never auto-resolved, even when a later note names the person (`POSSIBLE_DUPLICATE` warning only).
- Relative phrases like "next Tuesday" follow fixed rules (P2) that some readers may interpret differently.
- English-language notes and date words only.

## Future work
- `assign <id> <person>` to resolve ambiguous items by hand (audited).
- Merge an ambiguous item into its disambiguated twin on confirmation.
- Per-team templates and HTML email bodies.
- Watch mode / scheduled ingest, and a Slack digest (drafts only).
- Locale-aware date words.
