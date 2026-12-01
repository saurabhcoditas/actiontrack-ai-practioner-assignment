# actiontrack: design

Requirements: `specs/requirements.md` (R-IDs). Rules in depth: `.claude/skills/*`.

## 1. Architecture

```mermaid
flowchart LR
    subgraph CLI["cli.py (Typer)"]
        I[ingest] & L[list] & D[done/reopen] & S[show/stats/export] & F[followup]
    end
    CFG[config.py<br/>db, today, people, .env] --> CLI
    I --> ING[ingest.py]
    ING --> P[parser.py] --> DT[dates.py]
    ING --> PE[people.py]
    ING --> DD[dedup.py]
    ING -.optional.-> LLM[llm_assist.py<br/>LineInterpreter]
    ING --> ST[(store.py<br/>SQLite)]
    L & D & S --> ST
    F --> ST
    F --> ED[email_drafts.py]
    F --> GM[gmail_mcp.py<br/>allowlist + guard]
    GM -- stdio MCP --> GS[[local Gmail MCP server<br/>@artymclabin/gmail-mcp@1.2.4]]
    GS -- drafts.create --> GMAIL[(Gmail Drafts)]
    CLI --> R[report.py<br/>Rich / JSON / CSV / MD]
    M[models.py<br/>Pydantic + errors] -.-> ING & ST & ED & GM & R
```

| Module | Responsibility | Pure? |
|---|---|---|
| `models.py` | Pydantic models, enums, domain exceptions with exit codes | yes |
| `config.py` | Settings from flags → env → `.env` → defaults. **Only place that reads the clock** | — |
| `parser.py` | file → `ParsedNote` or `Issue` (skip). Header, exclusion zones, item lines, owner/task split | yes |
| `dates.py` | `extract_due(text, M) -> DueResult`, `is_overdue` | yes |
| `people.py` | `load_people_yaml`, `build_roster`, `split_owners`, `resolve_owner` | yes |
| `dedup.py` | `normalize_task`, `owner_key`, `fingerprint`, `find_match` | yes |
| `ingest.py` | Orchestrates parse → roster → resolve → dedup → store, builds `IngestReport` | no (DB) |
| `queries.py` | Owner/status/due filters, sorting, stats | yes |
| `llm_assist.py` | `LineInterpreter` protocol, `AnthropicLineInterpreter`, validation | no (network) |
| `store.py` | Schema, migrations, item CRUD, sources, people, audit | no (DB) |
| `email_drafts.py` | Group/order an owner's items, render template → `EmailDraft` | yes |
| `gmail_mcp.py` | `ensure_allowed`, `GmailDraftClient`, stdio session factory | no (MCP) |
| `report.py` | Rich tables, ingest report, JSON/CSV/MD serialisation | yes (given a Console) |
| `cli.py` | Typer commands, error → exit code mapping | — |

## 2. Data flow per command
- **ingest:** list files → `parser.parse_file` each (Issue → `report.skipped`) → `--since` filter → roster = attendees ∪ DB people ∪ people.yaml → sort notes by (date, file) → per raw item: `dates.extract_due` → `people.split_owners` → per owner `resolve_owner` → `dedup.find_match` against the in-memory index of DB items → insert/merge (sources, due, status, audit) → upsert meetings and people → commit **one transaction** → `report.render_ingest`.
- **list:** load items → filter (owner via resolver, status with overdue at query time, due-before) → sort → table or JSON.
- **done / reopen:** load item (404 → exit 4) → change status → audit → commit.
- **show / stats / export:** read-only queries + rendering.
- **followup:** resolve owner (ambiguous → 3, unknown → 4) → open items → `email_drafts.render` → preview → `--dry-run`? stop : confirm → `gmail_mcp.create_drafts(drafts, session_factory)` → print draft ids ("not sent").

## 3. Data model
```python
class OwnerStatus(StrEnum): RESOLVED, AMBIGUOUS, UNASSIGNED, UNKNOWN   # UNKNOWN = R14/P5
class DueStatus(StrEnum):   RESOLVED, NONE, UNRESOLVED
class Status(StrEnum):      OPEN, DONE
class CompletedBy(StrEnum): CLI, NOTE

class SourceRef(BaseModel):  file: str; meeting_date: date; line: int; raw_line: str; checked: bool
class Meeting(BaseModel):    file: str; date: date; title: str | None; attendees: list[str]
class ActionItem(BaseModel):
    id: str                      # "AT-0001", assigned once, never reused
    fingerprint: str             # sha256(owner_key + "\n" + normalised task)[:16]
    group_id: str | None         # D1: shared by items split from one line ("G-<sha8(file:line)>")
    owner_raw: str | None; owner: str; owner_email: str | None
    owner_status: OwnerStatus; owner_candidates: list[str]; collaborators: list[str]
    task: str; due_raw: str | None; due_date: date | None; due_status: DueStatus
    status: Status; source_files: list[SourceRef]
    first_seen: date; last_seen: date
    completed_at: date | None; completed_by: CompletedBy | None
    def is_overdue(self, today: date) -> bool   # R25, never stored
class Issue(BaseModel):  file: str; code: str; message: str; line: int | None; hint: str | None; severity: "error"|"warning"|"info"
class IngestReport(BaseModel):
    files_scanned, files_parsed, files_filtered: int; skipped: list[Issue]; warnings: list[Issue]
    items_new, items_merged, items_updated, items_unchanged: int; roster_matches: list[str]; elapsed_ms: int
class AuditEntry(BaseModel): item_id, at: datetime, actor, action, old_status, new_status, detail
```

## 4. Parsing strategy (deterministic first)
Full rules: `.claude/skills/meeting-note-parsing/SKILL.md`.
1. Pre-checks: extension → read → empty → NUL/UTF-8. Normalise CRLF, BOM, NFKC; keep original line numbers.
2. Header: front matter via `yaml.safe_load` (errors → `MALFORMED_FRONT_MATTER`), else `Key: value` lines before the first `## `. Dates via explicit `strptime` formats only.
3. Exclusion zones: blockquote, fenced code, HTML comment (multi-line), front matter.
4. Item lines: checkbox regex `^\s*([-*+]|\d+[.)])\s*\[([ xX])\]\s+(\S.*)$`, `ACTION:` regex, Owner/Action table.
5. Owner split, owner grammar: up to 5 tokens from `@handle | email | Capitalised word | initial "N." | & | and`, optional `(with X)`, followed by ` to `. Then `@handle:` / `Owner:` forms. Else no owner.

**Where AI is used, and where it deliberately is not:**
| Area | LLM? | Why |
|---|---|---|
| Header, dates, due resolution, owner resolution, dedup, status, overdue, storage | **Never** | Must be deterministic, testable and auditable; errors here silently corrupt deadlines or blame the wrong person |
| Lines the rules could not parse | **Optional** `--llm-assist`, off by default | Free-form phrasing is where rules run out. The LLM only *proposes* `owner_raw`, task and due phrase. Each must be a verbatim substring of the line (no invention) and then goes through the same deterministic resolvers |
| Building actiontrack | Claude Code with SDD, CLAUDE.md and skills | see `docs/AI_USAGE.md` |

`llm_assist.py`:
```python
class LineSuggestion(BaseModel): line: int; owner_raw: str | None; task: str; due_phrase: str | None
class LineSuggestions(BaseModel): items: list[LineSuggestion]
class LineInterpreter(Protocol):
    def interpret(self, lines: Sequence[tuple[int, str]], meeting_date: date) -> list[LineSuggestion]: ...
class AnthropicLineInterpreter:   # client.messages.parse(model="claude-opus-5-5", output_format=LineSuggestions,
                                  #   output_config={"effort": "low"}, server-side fallback "default")
def validate_suggestions(lines, suggestions) -> tuple[list[LineSuggestion], list[Issue]]  # substring checks
```
Tests use `FakeLineInterpreter`. `anthropic` is the optional extra `actiontrack[llm]`.

## 5. Due dates
Full rule table and test cases: `.claude/skills/due-date-resolution/SKILL.md` (P1–P4, D2). `extract_due` finds the **last** marker (`by|due|on|before|from|for`) followed by a valid date expression, or a standalone token (`EOD tomorrow|EOD|EOW|tomorrow|today|ASAP`), resolves it against M, and strips it from the task.

## 6. Owner resolution and dedup
Full algorithm and worked examples: `.claude/skills/owner-resolution-and-dedup/SKILL.md`.
- **Normalise:** NFKC, lowercase, drop apostrophes, punctuation → space, drop fillers `{the,a,an,to,for,of,with,on,in,about,please,our,their,all,any}`.
- **owner_key:** resolved → full name; unassigned → `unassigned`; ambiguous → `ambiguous:<cands>:<raw>`; unknown → `unknown:<raw>`.
- **Match:** same owner_key AND (fingerprint equal OR `token_sort_ratio ≥ 88`). Highest score, then lowest id.
- **Merge:** add source if `(file,line)` is new (idempotency); `first_seen=min`, `last_seen=max`; due from the most recent occurrence with a resolved due (else keep; an unresolved phrase fills only an empty due); checked occurrence → done/note (never over a CLI-set status for known sources); open after done → `REAPPEARED_AFTER_DONE`.
- Occurrences are processed in (meeting date, file, line) order, so `completed_at` is the earliest checked meeting.

## 7. SQLite schema and migrations
`PRAGMA user_version` holds the schema version. `store.migrate(conn)` applies every migration whose number is greater than the current version, in order, in a transaction. Adding a migration = append to `MIGRATIONS`. `PRAGMA foreign_keys=ON`.
```sql
-- v1
CREATE TABLE items (
  id TEXT PRIMARY KEY, seq INTEGER NOT NULL UNIQUE,
  fingerprint TEXT NOT NULL, owner_key TEXT NOT NULL, norm_task TEXT NOT NULL, group_id TEXT,
  owner_raw TEXT, owner TEXT NOT NULL, owner_email TEXT, owner_status TEXT NOT NULL,
  owner_candidates TEXT NOT NULL DEFAULT '[]', collaborators TEXT NOT NULL DEFAULT '[]',
  task TEXT NOT NULL, due_raw TEXT, due_date TEXT, due_status TEXT NOT NULL, due_source_date TEXT,
  status TEXT NOT NULL, status_source TEXT NOT NULL DEFAULT 'note',
  first_seen TEXT NOT NULL, last_seen TEXT NOT NULL, completed_at TEXT, completed_by TEXT);
CREATE INDEX ix_items_owner_key ON items(owner_key);
CREATE TABLE sources (
  item_id TEXT NOT NULL REFERENCES items(id) ON DELETE CASCADE, file TEXT NOT NULL,
  meeting_date TEXT NOT NULL, line INTEGER NOT NULL, raw_line TEXT NOT NULL, checked INTEGER NOT NULL,
  PRIMARY KEY (item_id, file, line));
CREATE TABLE meetings (file TEXT PRIMARY KEY, date TEXT NOT NULL, title TEXT, attendees TEXT NOT NULL);
CREATE TABLE people (name TEXT PRIMARY KEY);
CREATE TABLE audit_log (
  id INTEGER PRIMARY KEY AUTOINCREMENT, item_id TEXT NOT NULL REFERENCES items(id) ON DELETE CASCADE,
  at TEXT NOT NULL, actor TEXT NOT NULL, action TEXT NOT NULL,
  old_status TEXT, new_status TEXT NOT NULL, detail TEXT);
```

## 8. Follow-up design
- **Selection:** items with `owner == <resolved name>` and `status == open`.
- **Order (R28):** overdue (oldest due first) → due ≥ today by date → no/unresolved due (by first_seen).
- **Template (R42/R43):** `string.Template`. Default:
  ```
  Subject: Follow-up: $count open action item(s) from our meetings
  
  Hi $first_name,
  
  Here is a summary of your open action items from recent meetings.
  $overdue_section$upcoming_section$nodue_section
  Please reply with any updates, or let me know if something should be reassigned or closed.
  
  Thanks!
  ```
  Placeholders: `$first_name $full_name $count $overdue_count $today $overdue_section $upcoming_section $nodue_section`. Lines look like `- [AT-0004] Send the revised quote to Acme (due 2026-09-11) [OVERDUE, 34 days], from 2026-09-08 Quote portal weekly`.
- **Recipient (R29):** `owner_email` (people.yaml) → To; else `[]` + `NO_RECIPIENT_EMAIL` warning.
- **MCP (R30/R46):** `open_stdio_session(settings)` → `mcp.client.stdio.stdio_client(StdioServerParameters(command, args, env))` → `ClientSession.initialize()` → `GmailDraftClient(session, tool).create_draft(draft)`. `ensure_allowed` runs in `__init__` and before every call. `list_tools()` must contain the tool, else `DraftToolUnavailableError` (exit 5). The env passed to the server strips `GMAIL_MCP_TOOL_PREFIX`.
- **Preview + confirm (R31/R32):** Rich panel with To/Subject/Body. `--dry-run` returns before the session factory is ever called. `typer.confirm` unless `--yes`; non-TTY without `--yes` → exit 1.
- **Option B fallback** (documented only, `docs/gmail-mcp-setup.md`): draft via the Claude Code session connector `create_draft`. Never called by app code. Must be declared in README + AI_USAGE if used.

## 9. Errors and exit codes
| Code | Meaning | Raised by / example |
|---|---|---|
| 0 | Success (including "nothing to do", idempotent done/reopen) | — |
| 1 | Aborted by user (declined confirmation, non-interactive without `--yes`) | followup |
| 2 | Usage or config error (bad date flag, missing folder, invalid people.yaml or template, bad export format) | `ConfigError`, Typer usage |
| 3 | Ambiguous owner | `AmbiguousOwnerError` (lists candidates) |
| 4 | Not found (item id, owner name) | `ItemNotFoundError`, `UnknownOwnerError` |
| 5 | Gmail MCP failure (server start, tool missing, draft error) | `GmailError` |
| 6 | `--strict` and malformed files were skipped | ingest |
| 7 | Forbidden Gmail tool requested (safety guard) | `ForbiddenToolError` |
| 70 | Unexpected internal error (message only; traceback with `ACTIONTRACK_DEBUG=1`) | catch-all |

All domain errors subclass `ActionTrackError(exit_code: int)`. `cli.py` maps them in one place.

## 10. Configuration
| Setting | Flag | Env | Default |
|---|---|---|---|
| DB path | `--db` | `ACTIONTRACK_DB` | `.actiontrack/actiontrack.db` |
| Today | `--today` | `ACTIONTRACK_TODAY` | system date |
| People | `--people` | `ACTIONTRACK_PEOPLE` | `./people.yaml` if it exists |
| Dedup threshold | `ingest --dedup-threshold` | `ACTIONTRACK_DEDUP_THRESHOLD` | 88 |
| Gmail server | — | `ACTIONTRACK_GMAIL_MCP_COMMAND` / `_ARGS` | `npx` / `-y @artymclabin/gmail-mcp@1.2.4` |
| Draft tool | — | `ACTIONTRACK_GMAIL_DRAFT_TOOL` | `draft_email` (must be allowlisted) |
| .env file | — | `ACTIONTRACK_ENV_FILE` | `./.env` |

## 11. Testing
See `.claude/skills/testing-conventions/SKILL.md`. Frozen today `2026-10-15`, `tmp_path` DBs, `CliRunner`, golden files, `FakeMcpSession`, `FakeLineInterpreter`, perf test < 2 s.
