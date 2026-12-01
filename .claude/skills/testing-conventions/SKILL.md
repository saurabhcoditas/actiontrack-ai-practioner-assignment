---
name: testing-conventions
description: Use when writing or changing any test in actiontrack, adding fixtures, updating golden files, or checking coverage. It covers the fixture layout (minimal copies of real notes), frozen "today", CliRunner and golden-file tests, the fake MCP session, and the coverage targets.
---

# Testing conventions

## Layout
```
tests/
  conftest.py              # shared fixtures (below)
  fixtures/
    notes/                 # minimal copies of real edge cases; one concern per file
    notes_dupes/           # 3 meetings with the same item (+ [x] in the last)
    people.yaml            # two Priyas/Rahuls with aliases and example.com emails
  golden/                  # expected CLI output (*.txt, *.json)
  fakes.py                 # FakeMcpSession, failing factory
  test_parser.py  test_dates.py  test_people.py  test_dedup.py  test_store.py
  test_email_drafts.py  test_gmail_mcp.py
  test_cli_ingest.py  test_cli_list.py  test_cli_done.py  test_cli_followup.py  ...
```

## Fixtures from real notes (copy the relevant lines verbatim; trim the rest)
| Fixture file | Source | Proves |
|---|---|---|
| `basic_iso.md` | 2026-09-01-quote-portal-kickoff.md | happy path, ISO date |
| `long_date.md` / `weekday_date.md` | 09-09-qa-standup / 09-14-onboarding | `9 September 2026`, `Monday, 14 September 2026` |
| `front_matter.md` | 09-16-standup | YAML header + list attendees |
| `crlf_mixed_bullets.md` | 10-02-finance-sync (**keep CRLF bytes**) | CRLF, `[X]`, `*`, `+`, em dash, "by 10%" |
| `offsite_messy.md` | 09-30-q4-offsite | nested, table, `ACTION:`, items outside section, two Priyas/Rahuls |
| `decoy_blockquote.md` | 09-21-incident-review | blockquote ignored |
| `decoy_code_comment.md` | 10-09-security-review | fenced code + HTML comment ignored |
| `no_attendees.md` | 09-23-standup | D4 warning + roster matching |
| `design_review.md` | 09-18-design-review | `@anita:`, `&` (D1), `(with Priya)`, Everyone/TBD |
| `start_event_dates.md` | 09-29-billing-cutover-planning | D2 `from`/`for`, `Priya S.`/`Priya N.` |
| `malformed/empty.md` | 09-09-notes-final-v2 | EMPTY_FILE |
| `malformed/binary.md` | scratch.md (copy bytes) | UNREADABLE_ENCODING |
| `malformed/no_header.md` | untitled.md | MISSING_DATE |
| `malformed/bad_date.md` | 10-03-sales-pipeline | INVALID_DATE + filename hint |
| `malformed/not_markdown.txt` | 09-19-offsite-draft.txt | NOT_MARKDOWN |
| `notes_dupes/*` | 09-01, 09-08, 09-15 quote-portal | 3 sources → 1 item, `[x]` → done, re-ingest idempotent |

Add `.gitattributes`: `tests/fixtures/** -text` and `notes/** -text` so CRLF and binary bytes survive git on any OS. Never read fixtures from `notes/` in unit tests; one end-to-end test may ingest `notes/` read-only.

## conftest essentials
```python
TODAY = date(2026, 10, 15)          # frozen; realistic mix of overdue/not overdue

@pytest.fixture
def db_path(tmp_path) -> Path: return tmp_path / "at.db"     # never the default .actiontrack/

@pytest.fixture
def run(db_path):                   # CliRunner wrapper; always passes --db and --today
    def _run(*args, input=None):
        return CliRunner().invoke(app, ["--db", str(db_path), "--today", TODAY.isoformat(), *args],
                                  input=input, env={"COLUMNS": "120", "NO_COLOR": "1", "TERM": "dumb"})
    return _run
```
- Pass "today" explicitly (`--today`, `ACTIONTRACK_TODAY`, or a function argument). No `freezegun`. Never let a test depend on the real date.
- Each test gets its own `tmp_path` DB; no shared state between tests.
- Assert exit codes **and** content.

## Golden files
- CLI output is compared to `tests/golden/<name>.txt` after normalising `tmp_path` → `<TMP>`.
- Regenerate deliberately with `UPDATE_GOLDEN=1 uv run pytest -k golden`, then **review the diff** before committing.
- JSON outputs (`list --json`, `export --format json`) are compared as parsed JSON, not text.

## Fake MCP
`tests/fakes.py::FakeMcpSession` records `(tool, args)`. It advertises send tools too, to prove we ignore them. `failing_factory()` raises if called (dry-run proof). See the `gmail-draft-safety` skill for the required tests. No test ever touches the network or real Gmail.

## Fake LLM (`--llm-assist`)
`FakeLineInterpreter` implements the `Protocol` and returns canned JSON, including one invalid payload to prove Pydantic rejection. No API key is needed in tests.

## Required edge-case tests (map them to R-IDs in `specs/tasks.md`)
- Same item in 3 meetings → 1 item, 3 sources. Second ingest → `new=0, merged=0`.
- `[x]` in a later meeting → done, `completed_by=note`.
- No owner → `unassigned`. No due → `due_status=none`. "by mid-October" → `unresolved` with `due_raw` kept.
- Two Priyas: `Priya N.` / full name / email / alias resolve; bare `Priya` with both present → `ambiguous` with both candidates. `followup Priya` → exit 3 listing both.
- Each malformed fixture → skipped, listed in the report with code + reason, exit 0. With `--strict` → non-zero.
- Relative dates across week, month and year boundaries (table in `due-date-resolution`).
- Overdue computed with frozen today (due 2026-10-14 → overdue; due 2026-10-15 → not).
- Gmail: no non-allowlisted tool is ever called; the guard raises.

## Coverage and speed
- `uv run pytest --cov=actiontrack --cov-report=term-missing --cov-fail-under=85`
- Targets: **≥ 85% overall**; **≥ 95%** for `dates.py`, `dedup.py`, `people.py`, `gmail_mcp.py` (guard paths 100%).
- Performance test: ingest of the 36-file `notes/` folder < 2 s (marked `@pytest.mark.perf`, run in CI).
- Unit tests must not sleep, use the network, or write outside `tmp_path`.
