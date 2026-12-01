# actiontrack

CLI that ingests markdown meeting notes from `notes/`, tracks the action items in SQLite, and drafts follow-up emails as **Gmail drafts for human review**. It never sends email.
Specs: [`specs/requirements.md`](specs/requirements.md) · [`specs/design.md`](specs/design.md) · [`specs/tasks.md`](specs/tasks.md) · Corpus survey and approved decisions: [`docs/notes-survey.md`](docs/notes-survey.md)

## SDD rule (non-negotiable)
- No code without an approved spec AND a task in `specs/tasks.md`. If no task exists, add one (with requirement IDs) and get approval first.
- Implement one task at a time with TDD: red → green → refactor → verify → tick → commit.
- When behaviour changes, update `requirements.md` / `design.md` **before** the code, and tell the user.
- Ambiguity → write the assumption in the spec and flag it. Never guess silently.
- Stop at every phase gate and wait for approval.

## Commands
| Purpose | Command |
|---|---|
| Setup | `uv sync` |
| Run | `uv run actiontrack <ingest\|list\|done\|followup\|show\|reopen\|stats\|export> …` |
| Test | `uv run pytest` (coverage: `uv run pytest --cov=actiontrack --cov-report=term-missing`) |
| Lint | `uv run ruff check . && uv run ruff format --check .` |
| Types | `uv run mypy src` |

Global options: `--db PATH` / `ACTIONTRACK_DB` (default `.actiontrack/actiontrack.db`), `--today YYYY-MM-DD` / `ACTIONTRACK_TODAY`.

## Architecture (`src/actiontrack/`)
- `cli.py`: Typer app. Thin layer: parse args, call services, render via `report.py`, map errors to exit codes.
- `config.py`: resolves DB path, today, people.yaml path, and dedup threshold from flags → env → defaults.
- `models.py`: Pydantic v2 models (`ActionItem`, `SourceRef`, `Meeting`, `IngestReport`, enums).
- `parser.py`: markdown note → `Meeting` + raw items + malformed reasons. Deterministic rules only.
- `dates.py`: due-phrase extraction and resolution against the **meeting** date. Pure functions.
- `people.py`: roster from attendees + `people.yaml`. Owner resolution → resolved / ambiguous / unassigned.
- `dedup.py`: task normalisation, fingerprint, rapidfuzz match, merge rules.
- `store.py`: SQLite schema, migrations, CRUD, audit log. The only module that touches the DB.
- `email_drafts.py`: groups an owner's open/overdue items and renders subject and body from a template.
- `gmail_mcp.py`: MCP client wrapper with a draft-only allowlist and the send guard.
- `report.py`: Rich tables and the ingest report. JSON/CSV/MD output.
- `ingest.py`: orchestrates parse → roster → resolve → dedup → store; builds `IngestReport`.
- `queries.py`: pure filters, sorting and stats for `list` / `stats` / `followup --all`.
- `llm_assist.py`: optional `--llm-assist` (`LineInterpreter` protocol, verbatim validation). Off by default.

## Hard rules
- **NEVER send email.** The app may call only the allowlisted draft tool (`draft_email` on the local Gmail MCP server, see `docs/gmail-mcp-setup.md`). `gmail_mcp.py` raises `ForbiddenToolError` for any other tool, especially anything matching `send|reply|forward|filter`. This applies to Claude Code too: never invoke a Gmail send, reply or forward tool.
- **Enforced by settings:** `.claude/settings.json` `permissions.deny` blocks the Gmail send, reply, forward and filter tools (claude.ai connector plus a local server registered as `gmail` or `gmail-local`). Never remove or weaken these rules. If a new Gmail server or tool is added, add its send-like tools to the deny list in the same change.
- **Deterministic code only** for dates, owner resolution, status, overdue, dedup, and storage. An LLM is never used for these. The optional `--llm-assist` sees only lines the rules could not parse, and its output is Pydantic-validated.
- **Overdue is computed at query time** (`status == open and due_date < today`). Never store it.
- **Never invent data.** Missing or unclear owner, date, or email → `unassigned` / `ambiguous` / `unresolved` / empty To, plus a warning. Never use a filename date as a meeting date (D3). Never turn a start or event date into a deadline (D2).
- **Never crash on bad input.** Collect per-file errors in `IngestReport`. Exit 0 unless `--strict`.
- **"Today" is injectable.** Never call `date.today()` outside `config.py`.
- **`notes/` is read-only.** Never modify, move, or delete files there.
- **No secrets in the repo.** Use `.env` (gitignored) + `.env.example`.

## Approved decisions (source: `docs/notes-survey.md` §11)
- **D1, multiple owners** (`Anita & Rahul to …`): split into one item per owner. Items split from one line share a `group_id`, and `show` lists the linked items.
- **D2, start/event dates** (`from 9 Oct`, `for Saturday 10 Oct`, `for November`): not deadlines. Set `due_date = null`, keep `due_raw`, set `due_status = unresolved`, and add a warning.
- **D3, unparseable or missing meeting date**: skip the file as malformed. A filename date may appear in the report as a hint only; it is never used.
- **D4, no attendee list**: parse with a prominent warning (file + "no attendee list"). Match owners against the global roster only when exactly one person matches, otherwise `ambiguous`. The report lists the owners matched via other notes.

## Conventions
- Python 3.12 (pinned via `uv python pin 3.12`; `requires-python = ">=3.12"`), type hints everywhere, `mypy --strict` on `src/`.
- Small pure functions. Pass dependencies (DB connection, today, MCP client) explicitly. No global or module-level mutable state.
- Errors: domain exceptions in `models.py`, mapped to exit codes in `cli.py` (table in `specs/design.md`).
- Tests mirror modules (`tests/test_<module>.py`). Fixtures are minimal copies of real notes in `tests/fixtures/notes/`.
- Conventional Commits (`feat:`, `fix:`, `test:`, `docs:`, `refactor:`, `chore:`). Reference the task/requirement, e.g. `feat(dates): resolve weekday phrases (T12, R7)`.

## Definition of Done (per task)
1. Tests written first and passing: `uv run pytest`.
2. Coverage ≥ 85% on `src/`.
3. `ruff check`, `ruff format --check`, and `mypy src` are clean.
4. Spec and README updated if behaviour or usage changed.
5. Task checkbox ticked in `specs/tasks.md`.
6. One Conventional Commit.

## Skills (`.claude/skills/`)
- `sdd-workflow`: how we work, and templates for new requirements or change requests.
- `meeting-note-parsing`: note formats, item patterns, decoys, malformed reason codes.
- `due-date-resolution`: due-phrase rule table and test cases.
- `owner-resolution-and-dedup`: attendee/people.yaml resolution, name collisions, dedup algorithm.
- `gmail-draft-safety`: draft-only allowlist, send guard, dry-run, fake MCP client.
- `testing-conventions`: fixtures, frozen today, golden files, fake MCP server, coverage.
