# actiontrack: requirements

Status: **approved for implementation** (autonomous mode, decision log #19). IDs are stable: tasks (`specs/tasks.md`) and tests reference them.
Corpus facts come from `docs/notes-survey.md`. Rule details live in `.claude/skills/*` and `specs/design.md`.

Notation: EARS. `M` = meeting date. "today" = the injectable query date (`--today` / `ACTIONTRACK_TODAY`, default the system date).

---

## 1. Ingest

### R1: Scan a folder of notes
**Story:** As a team lead, I want to point actiontrack at `notes/`, so that every meeting note is read in one run.
- WHEN the user runs `actiontrack ingest <folder>` THE SYSTEM SHALL read every regular, non-hidden file directly inside `<folder>` (non-recursive), in filename order.
- THE SYSTEM SHALL parse files with a `.md` extension (case-insensitive) as meeting notes.
- IF a file is not `.md` THEN THE SYSTEM SHALL list it in the report as skipped with code `NOT_MARKDOWN` (severity info) and not parse it.
- IF `<folder>` does not exist or is not a directory THEN THE SYSTEM SHALL print an error and exit with code 2.
- THE SYSTEM SHALL never modify, move or delete any file in `<folder>`.

### R2: Parse the meeting header
- THE SYSTEM SHALL read the title from `# Meeting: <title>` (splitting on the first `Meeting:` only), a plain `# <title>`, or front matter `title:`.
- THE SYSTEM SHALL read the date from `Date: …` or front matter `date:` in the formats `YYYY-MM-DD`, `D Month YYYY`, `D Mon YYYY`, `Weekday, D Month YYYY`, `Month D, YYYY`.
- THE SYSTEM SHALL read attendees from `Attendees: a, b, c` or a front matter list.
- WHEN a weekday is given with the date and does not match it THE SYSTEM SHALL use the date and add warning `DATE_WEEKDAY_MISMATCH`.
- IF the title is missing THEN THE SYSTEM SHALL ingest the note with warning `MISSING_TITLE`.

### R3: Recognise action-item lines
- THE SYSTEM SHALL treat as action items, anywhere in the note outside exclusion zones (R4):
  - checkbox lines `- [ ]`, `* [ ]`, `+ [ ]`, `1. [ ]`, `-[ ]`, at any indentation, with marks ` `, `x`, `X`;
  - `ACTION: <text>` lines;
  - rows of a Markdown table whose header contains `Owner` and `Action` or `Task` (optional `Due`, `Status`).
- WHEN the mark is `x` or `X` (or a table Status is `done`/`x`) THE SYSTEM SHALL record that occurrence as checked.
- Nested checkbox lines SHALL be independent items.
- IF a checkbox line has no text THEN THE SYSTEM SHALL add warning `EMPTY_ITEM` and create no item.

### R4: Ignore decoy lines
- THE SYSTEM SHALL NOT create items from lines inside blockquotes (`>`), fenced code blocks (```` ``` ````/`~~~`), HTML comments (`<!-- … -->`, multi-line), or front matter.
- *Examples:* `2026-09-21-incident-review.md:9` (blockquote) and `2026-10-09-security-review.md:10,13` (code, comment) produce no items.

### R5: Split owner and task
- THE SYSTEM SHALL split `<Owner> to <task>`, `@handle: <task>` and `<Owner>: <task>` into `owner_raw` and task text, using the owner grammar in `design.md` §4.
- IF no owner pattern matches THEN THE SYSTEM SHALL set `owner_raw = null` (→ unassigned) and keep the whole text as the task. It SHALL never infer an owner from the task text.

### R6: Store each item
- THE SYSTEM SHALL store each item with: `id` (`AT-0001`…), `fingerprint`, `group_id`, `owner_raw`, `owner`, `owner_email`, `owner_status`, `owner_candidates`, `collaborators`, `task`, `due_raw`, `due_date`, `due_status`, `status`, `source_files` (file, meeting date, line, raw line, checked), `first_seen`, `last_seen`, `completed_at`, `completed_by`.
- WHEN the DB path is given by `--db` or `ACTIONTRACK_DB` THE SYSTEM SHALL use it; otherwise `.actiontrack/actiontrack.db` (created if missing).

## 2. Due dates (deterministic, relative to the meeting date)

### R7: Resolve due phrases against the meeting date
- THE SYSTEM SHALL resolve relative due phrases against **M**, never today, using the rule table in `.claude/skills/due-date-resolution/SKILL.md`. In summary:
  - `by <Weekday>` = first such weekday on or after M, the same day if M is that weekday (**P1**)
  - `by next <Weekday>` = that weekday in the following Mon–Sun week (**P2**)
  - `next week` / `end of next week` = Friday of the following week (**P2**)
  - `tomorrow` = M+1; `today`/`EOD` = M; `EOD tomorrow` = M+1; `EOW` = Friday on or after M
  - `end of month` = last day of M's month; `end of next month`; `end of Qn`
  - explicit dates in ISO, `D Mon`, `Mon Dth`, with optional weekday and year
- WHEN an explicit date has no year THE SYSTEM SHALL use M's year, or the next year if that date is more than 90 days before M (**P3**).
- WHEN a numeric date `a/b[/y]` can be read only one way (one part > 12, or both equal) THE SYSTEM SHALL resolve it (`15/03` → 15 March). WHEN both parts are ≤ 12 and different THE SYSTEM SHALL leave it unresolved with warning `AMBIGUOUS_NUMERIC_DATE` (**P3**).
- WHEN `on <date>` or `due <date>` is used THE SYSTEM SHALL treat the date as the due date (**P4**).
- THE SYSTEM SHALL remove the due phrase from the stored task text.
- WHEN a resolved due date is earlier than M THE SYSTEM SHALL keep it and add warning `DUE_BEFORE_MEETING`.

### R8: Start and event dates are not deadlines (D2)
- WHEN the phrase is `from <date>` (start date) or `for <date|Month>` (event date) THE SYSTEM SHALL set `due_date = null`, keep `due_raw`, set `due_status = unresolved`, and add warning `START_OR_EVENT_DATE`.

### R9: Missing or unresolvable due dates
- WHEN a task has no due phrase THE SYSTEM SHALL set `due_status = none` and `due_raw = null`.
- WHEN a phrase is recognised but cannot be resolved (`mid-October`, `ASAP`, `Q2`, `before cutover`, invalid dates) THE SYSTEM SHALL set `due_date = null`, keep `due_raw`, set `due_status = unresolved`, and add a warning (`UNRESOLVED_DUE`, `EVENT_RELATIVE_DUE`, `INVALID_DUE_DATE`).
- THE SYSTEM SHALL never invent a due date.

## 3. Owners

### R10: Resolve owners against attendees and the people directory
- THE SYSTEM SHALL build a roster from the attendees of every successfully parsed note in the run, previously stored people, and `people.yaml` (R39), before resolving any owner.
- THE SYSTEM SHALL resolve, in order: email → exact full name → people.yaml alias → first name + last initial → first name. Matches are scoped to the meeting's attendees, falling back to the roster.
- WHEN exactly one person matches THE SYSTEM SHALL set `owner_status = resolved`, `owner` = full name, `owner_email` from people.yaml (or null).

### R11: Same-first-name collisions
- WHEN more than one person matches a bare first name in scope THE SYSTEM SHALL set `owner_status = ambiguous`, `owner` = the name as written, and `owner_candidates` = all matching full names (sorted). It SHALL never pick one.
- *Example:* `2026-09-17` "Priya to sign off the cutover checklist" with Priya Nair and Priya Shah attending → ambiguous [Priya Nair, Priya Shah]. "Priya N." in `2026-09-29` → Priya Nair.

### R12: Multiple owners (D1)
- WHEN `owner_raw` names several people (`A & B`, `A and B`, `A, B`) THE SYSTEM SHALL create one item per owner with the same task text, and give all of them the same `group_id`.
- WHEN `owner_raw` has the form `A (with B)` THE SYSTEM SHALL make A the owner and record B in `collaborators` only.

### R13: Group words and placeholders
- WHEN `owner_raw` is missing or is a group word or placeholder (`Everyone`, `Everybody`, `Team`, `All`, `TBD`, `TBA`, `Someone`, `Somebody`, `None`) THE SYSTEM SHALL set `owner = "unassigned"`, `owner_status = unassigned`, and keep `owner_raw`.

### R14: Unknown owners (P5, justified extension)
- WHEN `owner_raw` matches no one in the roster THE SYSTEM SHALL set `owner_status = unknown`, `owner` = the name as written, and add warning `UNKNOWN_OWNER`.
- *Justification:* the brief defines `resolved | ambiguous | unassigned`. A name like "Bob" that matches nobody is not resolved (no person is known), not ambiguous (there are no candidates) and not unassigned (someone *was* named). Mapping it onto any of the three would either invent a resolution or discard a stated owner, which breaks "never invent data". `unknown` keeps the fact visible and filterable (`list --owner unknown`). Approved by the user (decision log #13).

### R15: Notes without an attendee list (D4)
- WHEN a note has no attendee list THE SYSTEM SHALL ingest it, add a prominent warning `MISSING_ATTENDEES` ("no attendee list"), and resolve owners against the global roster only when exactly one person matches (otherwise ambiguous).
- THE SYSTEM SHALL list in the ingest report every owner matched via the roster for such notes, e.g. `Sam → Sam Okafor (via other notes)`.

## 4. Dedup, status, idempotency

### R16: Duplicates across meetings
- WHEN an item with the same owner key appears in several meetings and either the fingerprint of its normalised task matches or `token_sort_ratio ≥ threshold` (default 88, `--dedup-threshold`) (**P6**) THE SYSTEM SHALL store it once and append every occurrence to `source_files`.
- On merge THE SYSTEM SHALL keep the earliest `first_seen`, update `last_seen`, and take the due date from the most recent occurrence with a resolved due date.
- Ambiguous items SHALL NOT merge with resolved ones. A probable match SHALL be reported as `POSSIBLE_DUPLICATE`.

### R17: Completion from notes
- WHEN an occurrence is checked (`[x]`/`[X]`) THE SYSTEM SHALL set the item `status = done`, `completed_by = note`, `completed_at` = that meeting date, and write an audit entry.
- WHEN an open occurrence appears in a meeting after the item was completed THE SYSTEM SHALL keep it done and add warning `REAPPEARED_AFTER_DONE` (**P8**).
- THE SYSTEM SHALL NOT overwrite a status set via the CLI (`done`/`reopen`) when re-ingesting already-known sources (**P8**).

### R18: Idempotent ingest
- WHEN the same folder is ingested again with no file changes THE SYSTEM SHALL create no new items, add no sources, change no status, and report `new=0, merged=0, updated=0`.

## 5. Malformed input and reporting

### R19: Malformed notes are skipped, never fatal
- IF a file is empty (`EMPTY_FILE`), not valid UTF-8 or contains NUL bytes (`UNREADABLE_ENCODING`), unreadable (`READ_ERROR`), has broken front matter (`MALFORMED_FRONT_MATTER`), has no date (`MISSING_DATE`) or an unparseable date (`INVALID_DATE`) THEN THE SYSTEM SHALL skip it, record file + code + reason in the report, and continue.
- WHEN skipping for `MISSING_DATE`/`INVALID_DATE` and the filename starts with `YYYY-MM-DD` THE SYSTEM SHALL show it as a hint only and never use it (**D3**).
- THE SYSTEM SHALL never crash because of note content.

### R20: Ingest report
- WHEN ingest finishes THE SYSTEM SHALL print a report with: files scanned / parsed / skipped (each with file, code, reason, hint), items new / merged / updated / unchanged, warnings (file:line, code, message), D4 roster matches, and elapsed time.
- WHERE `--json` is given THE SYSTEM SHALL print the report as JSON.

### R21: Strict mode
- WHERE `--strict` is given, IF any file was skipped for a reason other than `NOT_MARKDOWN` THEN THE SYSTEM SHALL exit with code 6 after storing what parsed. Without `--strict` the exit code is 0.

### R22: Ingest since a date
- WHERE `--since YYYY-MM-DD` is given THE SYSTEM SHALL ingest only notes whose meeting date is on or after that date, and report the number filtered out.

## 6. Querying and status changes

### R23: List items
- WHEN the user runs `actiontrack list` THE SYSTEM SHALL print a table with ID, owner (with ambiguity or unknown marker), task, due (date or raw phrase), status (`open`, `OVERDUE`, `done`) and source count. Sorted by due date (no-date last), then ID.

### R24: Combinable filters
- `--owner <name>` SHALL match items owned by the person the name resolves to (same resolver, global roster). `--owner unassigned|ambiguous|unknown` SHALL filter by owner status. An ambiguous name SHALL exit 3 with candidates; an unknown name SHALL exit 4.
- `--status open` SHALL match status open (overdue included); `done` status done; `overdue` open AND due date < today.
- `--due-before YYYY-MM-DD` SHALL match items with a due date strictly before the given date.
- WHEN several filters are given THE SYSTEM SHALL apply all of them (AND).

### R25: Overdue is computed at query time
- THE SYSTEM SHALL compute overdue as `status == open AND due_date IS NOT NULL AND due_date < today`, and never store it. An item due today is not overdue.

### R26: Mark done
- WHEN the user runs `actiontrack done <id>` THE SYSTEM SHALL set `status = done`, `completed_by = cli`, `completed_at = today`, and write an audit entry.
- IF the item is already done THEN THE SYSTEM SHALL say so and exit 0 without changes. IF the id does not exist THEN THE SYSTEM SHALL exit 4.

## 7. Follow-up drafts (never send)

### R27: Draft one email per owner
- WHEN the user runs `actiontrack followup <owner>` THE SYSTEM SHALL build one email covering that owner's open (including overdue) items, show a preview, and create a **Gmail draft** through the Gmail MCP server.
- IF the owner has no open items THEN THE SYSTEM SHALL say so, create nothing, and exit 0.

### R28: Order and content
- THE SYSTEM SHALL list overdue items first, then items by due date, then items with no or unresolved due date. Each line shows ID, task, due and source meeting.

### R29: Recipient
- THE SYSTEM SHALL take the recipient email from `people.yaml`. IF there is none THEN THE SYSTEM SHALL create the draft with an empty To and warn `NO_RECIPIENT_EMAIL`. It SHALL never guess an address.

### R30: Never send (hard guard)
- THE SYSTEM SHALL only ever call the allowlisted draft tool (`draft_email`; `create_draft` alias).
- IF any code path requests another tool, or a name matching `send|reply|forward|filter|delete|trash|modify` THEN THE SYSTEM SHALL raise `ForbiddenToolError` before contacting the server and exit with code 7.
- THE SYSTEM SHALL not allow configuration to add tools to the allowlist.

### R31: Dry run
- WHERE `--dry-run` is given THE SYSTEM SHALL print the draft(s) and SHALL NOT start or contact the Gmail MCP server.

### R32: Confirmation
- THE SYSTEM SHALL ask for confirmation before creating each draft unless `--yes` is given. IF the user declines, or input is not interactive and `--yes` is absent, THEN THE SYSTEM SHALL create nothing and exit 1.

### R33: Ambiguous or unknown recipient owner
- IF `<owner>` is ambiguous THEN THE SYSTEM SHALL exit 3 and list the candidates, asking for the full name, e.g. `followup Priya` → "Priya Nair, Priya Shah".
- IF `<owner>` matches nobody THEN THE SYSTEM SHALL exit 4.

## 8. Enhancements

### R34: `show <id>`
- THE SYSTEM SHALL print all fields of an item, all sources (file, meeting date, line, raw line, checked), linked items with the same `group_id`, and its audit history. Unknown id → exit 4.

### R35: `reopen <id>`
- THE SYSTEM SHALL set a done item back to open, clear `completed_at`/`completed_by`, and write an audit entry. An already-open item → message, exit 0.

### R36: `stats`
- THE SYSTEM SHALL print counts by owner and status (open, overdue, done), totals, the overdue count, counts by owner status and due status, and the oldest open item (earliest `first_seen`). `--json` supported.

### R37: `export`
- WHERE `export --format csv|json|md [--output FILE]` THE SYSTEM SHALL write all items (with computed overdue and semicolon-joined sources) in that format to stdout or the file. Unsupported format → exit 2.

### R38: `list --json`
- WHERE `--json` is given THE SYSTEM SHALL print the filtered items as a JSON array (dates ISO, `overdue` boolean included).

### R39: `people.yaml` directory
- WHERE `--people FILE` / `ACTIONTRACK_PEOPLE` / `./people.yaml` exists THE SYSTEM SHALL load people (name, email, aliases) to resolve owners and emails.
- IF the file is invalid THEN THE SYSTEM SHALL exit 2 with the reason and load none of it.

### R40: Injectable today
- WHERE `--today YYYY-MM-DD` or `ACTIONTRACK_TODAY` is given THE SYSTEM SHALL use it for overdue, `done` timestamps and drafts. An invalid value → exit 2.

### R41: `followup --all`
- WHERE `--all` is given THE SYSTEM SHALL prepare one draft per resolved owner with open items, with confirmation per draft (or `--yes`), and list skipped ambiguous, unknown and unassigned items. Still drafts only.

### R42: Custom template
- WHERE `--template FILE` is given THE SYSTEM SHALL render subject and body from it (`string.Template`; first line `Subject: …`, a blank line, then the body). Unknown placeholders → exit 2.

### R43: Overdue highlighted in the email
- THE SYSTEM SHALL mark overdue items in the email (`[OVERDUE, N days]`) and put them in their own section.

### R44: Audit log
- THE SYSTEM SHALL record every status change (create-as-done, done, reopen, note completion) with item id, timestamp, actor (`cli`/`note`), old and new status, and detail (e.g. source file). `show` displays it.

### R45: Optional LLM assist (off by default)
- WHERE `--llm-assist` is given THE SYSTEM SHALL send **only** the lines the rules could not parse (candidate checkbox lines rejected by the strict pattern, and items with no owner found) to Claude through a `LineInterpreter` protocol, and accept the answer only if it validates against a Pydantic schema AND every returned owner and due phrase is a verbatim substring of the original line. Accepted owners and due phrases go through the same deterministic resolvers.
- THE SYSTEM SHALL never use an LLM for dates, owner resolution, status, overdue, dedup or storage.
- IF the API key or package is missing, or the call fails THEN THE SYSTEM SHALL warn `LLM_ASSIST_UNAVAILABLE` and continue rules-only.

### R46: Gmail MCP configuration (Option A)
- THE SYSTEM SHALL start the Gmail MCP server from `ACTIONTRACK_GMAIL_MCP_COMMAND`/`_ARGS` (`.env` supported) over stdio, pass through `GMAIL_OAUTH_PATH`/`GMAIL_CREDENTIALS_PATH`, and strip `GMAIL_MCP_TOOL_PREFIX`.
- IF the server cannot start, lacks the draft tool, or returns an error THEN THE SYSTEM SHALL exit 5 with a clear message and never fall back to another tool.

---

## 9. Non-functional requirements
| ID | Requirement |
|---|---|
| N1 | **Never crash on input.** Per-file errors are collected. Unexpected internal errors print a one-line message (traceback only with `ACTIONTRACK_DEBUG=1`) and exit 70. |
| N2 | **Deterministic.** Same files + same today + same people.yaml → same items, IDs, output. No LLM in core logic. No `date.today()` outside `config.py`. |
| N3 | **Idempotent ingest** (R18). |
| N4 | **Performance.** Ingesting the 36-file sample folder takes < 2 s on a laptop (tested). |
| N5 | **Clear errors.** Every error names the file/ID/value and what to do next. |
| N6 | **Exit codes** per `design.md` §9 (0 ok, 1 aborted, 2 usage/config, 3 ambiguous, 4 not found, 5 Gmail, 6 strict, 7 forbidden tool, 70 internal). |
| N7 | **No secrets** in the repo. `.env`, OAuth files and tokens are gitignored; `.env.example` documents the keys. |
| N8 | **`notes/` read-only.** |
| N9 | **Quality gates.** pytest green, coverage ≥ 85% on `src/`, ruff check + format clean, mypy strict clean. |
| N10 | **Safety in tooling.** `.claude/settings.json` denies Gmail send/reply/forward/filter tools for Claude Code. |

---

## 10. Assumptions and decisions (all approved or logged)
| Ref | Decision | Source |
|---|---|---|
| D1 | Multiple owners → one item per owner, shared `group_id`; `show` lists linked items | user, log #1 |
| D2 | `from <date>` (start) and `for <date>` (event) are not deadlines → `due_date=null`, `due_raw` kept, `unresolved`, warning | **user correction**, log #2 |
| D3 | Unparseable/missing meeting date → skip; filename date shown as a hint only | user, log #3 |
| D4 | No attendee list → parse + prominent warning; roster match only if unique; report lists roster matches | user, log #4 |
| P1 | `by <Weekday>` on or after M, same day if equal | log #9 |
| P2 | `next week` = Friday of following week; `by next Tuesday` on a Monday = Tuesday of the following week | log #10 |
| P3 | Year roll after 90 days; only truly ambiguous numeric dates (both ≤ 12, different) unresolved; `15/03` resolves | **user clarification**, log #11 |
| P4 | `on <date>` = due date | log #12 |
| P5 | `owner_status = unknown` (R14) | log #13 |
| P6 | `token_sort_ratio ≥ 88` | log #14 |
| P7 | PyYAML, `string.Template`, `anthropic` optional extra `[llm]` | log #15 |
| P8 | CLI status never overwritten by re-ingest; open after `[x]` stays done + warning | log #16 |
| G1 | Gmail **Option A**: app is its own MCP client → local `@artymclabin/gmail-mcp@1.2.4`, tool `draft_email`. Option B (session connector) is a documented fallback only | user, log #7, #18 |
| G2 | Claude Code deny rules for Gmail send/reply/forward/filter tools | user, log #8 |
| E1 | Python 3.12 pinned via uv | user, log #17 |
| A1 | Hidden files (`.DS_Store`, …) in the notes folder are ignored silently; subfolders are not scanned | Claude (autonomous) |
| A2 | Checkbox/ACTION/table items are ingested anywhere in a note, not only under `## Action items` (09-30 offsite has real items in other sections) | Claude, survey Q4 |
| A3 | `--status open` includes overdue items (overdue is a subset of open) | Claude (autonomous) |
| A4 | `--due-before` is strict (`<`); items without a due date never match | Claude (autonomous) |
| A5 | Ingest orchestration lives in `ingest.py`, pure list/stats queries in `queries.py`, and the LLM fallback in `llm_assist.py` (three modules beyond the brief's list, to keep `cli.py` thin) | Claude (autonomous) |
| A9 | Interactivity for `followup` confirmation = `sys.stdin.isatty()` (injectable). Without a TTY and without `--yes`, nothing is created (exit 1) instead of waiting (gap found in Phase 5) | Claude (autonomous) |
| A6 | `--llm-assist` uses model `claude-opus-5-5` with structured outputs (`messages.parse`, Pydantic), effort `low`, server-side refusal fallback `"default"` | Claude (autonomous; per Claude API skill defaults) |
| A7 | `done` timestamp = injected today; audit timestamps = injected clock (UTC) | Claude (autonomous) |
| A8 | `.env` is read by a minimal built-in parser (no extra dependency); real environment variables win | Claude (autonomous) |

### Open questions (non-blocking)
- Should a later *disambiguated* line (e.g. "Priya N. to …") auto-resolve an earlier ambiguous item with the same task? Current behaviour: no auto-merge; reported as `POSSIBLE_DUPLICATE`.
- Recipient emails: the notes contain none. A real `people.yaml` must be supplied by the team (an example with `example.com` addresses ships for tests only).
