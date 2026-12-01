---
name: sdd-workflow
description: Use BEFORE writing or changing any code in actiontrack, when picking up the next task, when the user asks for a new feature or behaviour change, or when implementation reveals a spec gap. Defines the requirements → design → tasks → TDD → verify → tick → commit loop, phase gates, and templates for new requirements and change requests.
---

# SDD workflow for actiontrack

## The loop (one task at a time)
1. **Pick** the first unticked task in `specs/tasks.md`. Read its requirement IDs (`R…`) in `specs/requirements.md` and the relevant `specs/design.md` section.
   - No task for what you're about to do? **Stop.** Add one (template below) and get approval.
2. **Red:** write the failing tests named in the task first (unit tests, plus `CliRunner` tests for commands). Run `uv run pytest -x path/to/test` and confirm it fails *for the right reason*.
3. **Green:** write the minimum code to pass. No speculative features.
4. **Refactor:** keep functions small and pure; no globals; type hints everywhere.
5. **Verify** (all must pass):
   ```bash
   uv run pytest --cov=actiontrack --cov-report=term-missing   # ≥ 85% on src/
   uv run ruff check . && uv run ruff format --check .
   uv run mypy src
   ```
6. **Tick** the task checkbox in `specs/tasks.md`. Update README and spec if usage or behaviour changed.
7. **Commit** with one Conventional Commit referencing task + requirement:
   `feat(dates): resolve "by <weekday>" against meeting date (T12, R7)`
8. After every 3–4 tasks, **pause** and give the user a short progress summary.

## Phase gates
Phases: 0 survey → 1 CLAUDE.md → 2 skills → 3 specs → 4 implementation → 5 verification → 6 docs.
At every gate:
- Stop and summarise what was produced.
- Append every approved or changed decision to the decision log in `docs/AI_USAGE.md`.
- Wait for explicit approval before starting the next phase.

## Spec-gap rule
If code reveals something the spec doesn't cover (e.g. a note format not in `docs/notes-survey.md`):
1. Stop coding.
2. Update `requirements.md` (new/changed R-ID + EARS criteria) and `design.md`.
3. Add or adjust the task.
4. Tell the user what changed and why. Continue only after approval if behaviour visible to the user changes.

## EARS cheat-sheet
| Type | Form |
|---|---|
| Ubiquitous | THE SYSTEM SHALL … |
| Event | WHEN <trigger> THE SYSTEM SHALL … |
| State | WHILE <state> THE SYSTEM SHALL … |
| Unwanted | IF <condition> THEN THE SYSTEM SHALL … |
| Optional | WHERE <feature enabled> THE SYSTEM SHALL … |

Example (real data): *WHEN a note line is `- [ ] Priya to sign off the cutover checklist by Monday` AND both Priya Nair and Priya Shah attend, THE SYSTEM SHALL store the item with `owner_status=ambiguous` and `owner_candidates=["Priya Nair","Priya Shah"]`.*

## Template: new requirement
```markdown
### R<next>: <short title>
**Story:** As a <role>, I want <capability>, so that <benefit>.
**Acceptance (EARS):**
- WHEN … THE SYSTEM SHALL …
- IF … THEN THE SYSTEM SHALL …
**Examples:** <real lines from notes/ with expected result>
**Out of scope:** …
**Assumptions:** … (flagged to user: yes/no)
```

## Template: change request
```markdown
### CR-<n>: <title>  (date, requested by)
**Current behaviour:** … (R-IDs affected)
**Requested behaviour:** …
**Reason:** …
**Spec changes:** requirements.md R…, design.md §…
**Tasks added/changed:** T…
**Tests added/changed:** …
**Decision log:** docs/AI_USAGE.md #…
```

## Template: task line (`specs/tasks.md`)
```markdown
- [ ] T<n> <imperative title>. Reqs: R3, R7. Tests: `tests/test_dates.py::test_by_weekday_same_day`, `tests/test_cli_ingest.py::test_report_lists_malformed`
```

## Never
- Code without a task. Tick a task with failing tests, lint or type errors.
- Change approved decisions D1–D4 (see `CLAUDE.md`) without a change request.
- Batch several tasks into one commit.
