# AI usage

How Claude Code (Opus 5.5), Spec-Driven Development, `CLAUDE.md` and project skills were used to build `actiontrack`. The decision log is updated at every phase gate. The narrative sections (key prompts, corrections, lessons learned) are completed in Phase 6.

## Decision log
| # | Date | Phase | Decision | Proposed by | Outcome |
|---|---|---|---|---|---|
| 1 | 2026-12-01 | 0 | **D1:** multiple owners (`Anita & Rahul`) are split into one item per owner | Claude | **Approved, with an addition:** items split from one line share a `group_id`, shown by `show` |
| 2 | 2026-12-01 | 0 | **D2:** due-date prepositions. Claude proposed `from <date>` → due = that date, and `for <date>` → `due_status=none` | Claude | **Changed by user:** `from` is a *start* date and `for` is an *event* date. Neither is a deadline: `due_date=null`, keep `due_raw`, `due_status=unresolved`, add a warning. Never infer a deadline from a start or event date |
| 3 | 2026-12-01 | 0 | **D3:** an unparseable or missing meeting date → skip the file as malformed, with no filename fallback | Claude | **Approved, with an addition:** the skip report shows the filename date as a hint only; it is never used |
| 4 | 2026-12-01 | 0 | **D4:** a note with no attendee list is parsed with a warning; owners are matched via the global roster only when unique | Claude | **Approved, with additions:** the warning must be clearly visible (file + "no attendee list"), and the report lists which owners were matched via other notes |
| 5 | 2026-12-01 | 1 | `CLAUDE.md` content | Claude | **Approved.** User asked to confirm it contains never-send, D1–D4, commands and DoD. D1–D4 were missing as a section and were added before commit |
| 6 | 2026-12-01 | 1 | `notes/` committed to git as read-only input (tests and graders need the same files) | User | Done (`e2ae97e`) |
| 7 | 2026-12-01 | 1 | **Gmail Option A** (primary): the app is its own MCP client and launches a separate local Gmail MCP server with its own Google login, configured via `.env`. **Option B** (draft via Claude's session connector) is a documented fallback only; if used, it must be declared in README and this file | User | Chosen. Research: [`@artymclabin/gmail-mcp@1.2.4`](https://github.com/ArtyMcLabin/Gmail-MCP-Server) (maintained fork; upstream GongRzhe archived 2026-03-03). Allowlisted tool `draft_email`. Setup in `docs/gmail-mcp-setup.md` |
| 8 | 2026-12-01 | 1 | **Send blocking:** `.claude/settings.json` denies every Gmail send, reply, forward (and forward-capable filter) tool for this project | User | Done (`550d900`). Takes effect immediately: the connector's send/reply/forward tools disappeared from the session |
| 9 | 2026-12-01 | 2 | **P1:** `by <Weekday>` = first such weekday on or after the meeting date (same day if equal) | Claude | Approved |
| 10 | 2026-12-01 | 2 | **P2:** `next week` / `end of next week` = Friday of the following Mon–Sun week; `by next Tuesday` on a Monday = Tuesday of the following week (10-05 → 10-13) | Claude | Approved. Both rules go in the README assumptions |
| 11 | 2026-12-01 | 2 | **P3:** year-less dates roll to next year only if more than 90 days before the meeting; numeric dates with both parts ≤ 12 → unresolved | Claude | **Approved with clarification by user:** only *truly* ambiguous numeric dates (both ≤ 12 and different, e.g. 04/05) are unresolved. Unambiguous ones (15/03 → 15 March) resolve normally. Test both |
| 12 | 2026-12-01 | 2 | **P4:** `on <date>` = due date (the task happens that day) | Claude | Approved |
| 13 | 2026-12-01 | 2 | **P5:** 4th `owner_status = unknown` for names matching nobody | Claude | Approved. Documented in requirements.md as a justified extension of the brief's three statuses |
| 14 | 2026-12-01 | 2 | **P6:** dedup scorer `rapidfuzz.fuzz.token_sort_ratio` ≥ 88 | Claude | Approved |
| 15 | 2026-12-01 | 2 | **P7:** stack additions: `PyYAML`; `string.Template` instead of Jinja2; `anthropic` as optional extra `[llm]` | Claude | Approved |
| 16 | 2026-12-01 | 2 | **P8:** a CLI status change is never overwritten by re-ingest; a later open line after `[x]` stays done + warning | Claude | Approved |
| 17 | 2026-12-01 | 2 | **Python 3.12** pinned via uv (`requires-python = ">=3.12"`); the machine has 3.15.1, which is too new for some wheels | User | Done |
| 18 | 2026-12-01 | 2 | **Gmail server verification:** `@artymclabin/gmail-mcp@1.2.4` exists, published 2026-11-01 (30 days, > 14), and `draft_email` is its draft tool (source inspected: `drafts.create` only) | User asked; Claude verified | Confirmed. No change to version or tool name. Added: strip `GMAIL_MCP_TOOL_PREFIX` from the server environment |
| 19 | 2026-12-01 | 2→6 | **Autonomous mode:** the user asked Claude to run Phases 3–6 without gates, record every decision here and in the specs, and stop only if truly blocked | User | Phases 3–6 decisions below are Claude's own, logged for review |
| 20 | 2026-12-01 | 2 | uv: Homebrew install hung for 15+ minutes; switched to the official installer (allowed by the user as the fallback). uv 0.13.10, Python 3.12.16 | Claude | Done |
| 21 | 2026-12-01 | 3 | Specs written with assumptions A1–A8 (hidden files ignored, items read outside `## Action items`, `--status open` includes overdue, strict `--due-before`, extra modules, LLM model/effort, `.env` parser) | Claude (autonomous) | Logged in `specs/requirements.md` §10 |
| 22 | 2026-12-01 | 4 | Dates tests split into 3 files (relative / explicit / extract) so each task has its own commit; `queries.py` added for pure list/stats logic (A5) | Claude (autonomous) | Specs updated |
| 23 | 2026-12-01 | 4 | `followup` session factory and interactivity are injected via the Typer context object (no global state), so tests use a fake MCP session | Claude (autonomous) | Implemented |
| 24 | 2026-12-01 | 4 | `--llm-assist` uses `claude-opus-5-5` + `messages.parse` (Pydantic structured output), effort `low`, server-side refusal fallback `"default"`; every suggestion must appear verbatim in the line | Claude (autonomous, per Claude API skill defaults) | Implemented, tested with a fake; never called during this build |
| 25 | 2026-12-01 | 5 | **Spec gap found:** `followup` without `--yes` waited forever on a non-TTY stdin. Fixed to exit 1 (R32, A9) | Found by running the sample script | `e2013f1` |
| 26 | 2026-12-01 | 5 | Real Gmail draft **not** run: no Google login on the machine. Option B (session connector) deliberately **not** used; one-command login documented | Claude, per user instruction | Pending the user's login |
| 27 | 2026-12-01 | 5 | Four NFRs lacked dedicated tests (N1 parser crash, N6 exit 70, N7, N10) → `tests/test_hygiene.py` | Traceability review | Fixed |

## Findings worth recording
- **No drafts-only OAuth scope exists.** `gmail.compose` permits sending too, so the never-send guarantee must live in our code (allowlist + guard + tests), not in Google's permissions. *(Phase 1 research)*
- **`token_set_ratio` is a trap for dedup:** it scores "update crm notes" vs "update acme account notes" at 85.7. `token_sort_ratio` keeps every real near-miss below 70. *(Phase 2, measured on the real corpus)*
- **The Gmail MCP package was verified from its tarball**, not just its README: `draft_email` → `gmail.users.drafts.create`; `GMAIL_MCP_TOOL_PREFIX` renames tools (so we strip it). *(Phase 2)*

## How the tooling was used

### Spec-Driven Development with phase gates
| Phase | Output | Human gate |
|---|---|---|
| 0 Discovery | `docs/notes-survey.md`: every format, phrasing, owner pattern, person, duplicate and malformed file in the 36 notes | Approved with 4 decisions (D1–D4); **D2 changed** by the user |
| 1 Memory | `CLAUDE.md`: purpose, SDD rule, commands, architecture, hard rules, DoD, decisions | User asked to print it and verify 4 items; the D1–D4 section was missing and added before commit |
| 2 Skills | six `.claude/skills/*/SKILL.md` grounded in real notes and measured fuzzy scores | Approved P1–P8; **P3 clarified** by the user |
| 3–6 | specs → TDD implementation (27 tasks, one commit each) → verification → docs | User switched to **autonomous mode** (decision #19); every later decision is logged above |

### CLAUDE.md as persistent memory
`CLAUDE.md` held the rules that must survive context resets: never send email (with the exact deny rules), deterministic core, injectable today, `notes/` read-only, the approved decisions D1–D4, and the Definition of Done. Implementation choices were checked against it (e.g. "no `date.today()` outside `config.py`" shaped the clock injection; "never invent data" drove the `unknown` owner status and the empty-To behaviour).

### Project skills
Each skill was written from the Phase 0 survey and used as the working reference for its tasks:
- `meeting-note-parsing`: expected item counts per real file (e.g. the offsite note yields 9) became test assertions.
- `due-date-resolution`: its 25 real + 13 boundary cases became `tests/test_dates_*.py` almost verbatim.
- `owner-resolution-and-dedup`: worked examples became parametrised tests; the measured fuzzy scores fixed the scorer choice.
- `gmail-draft-safety`: the five-layer design and the seven required tests were implemented as specified.
- `testing-conventions`: fixture map, frozen today 2026-10-15, golden files, fake MCP session.
- `sdd-workflow`: the loop used for all 27 tasks (red → green → refactor → gates → tick → commit).

### Key prompts (abridged)
1. The original brief: roles, phases, gates, requirements, edge cases, stack, guardrails.
2. "Phase 1 approved. Before committing, print the full contents of CLAUDE.md … confirm it includes the never-send Gmail rule, the four approved decisions, the commands, and the Definition of Done. If anything is missing, fix it first." *(This caught the missing D1–D4 section.)*
3. "Gmail design: use Option A … Research a Gmail MCP server … Keep Option B … only as a documented fallback."
4. "Add deny rules in .claude/settings.json that block every Gmail send, reply and forward tool."
5. "Verify that @artymclabin/gmail-mcp@1.2.4 exists on npm, is older than 14 days, and that draft_email is its draft tool."
6. "From now on work AUTONOMOUSLY through Phases 3, 4, 5 and 6 … record every decision … only stop if something is truly blocked."

### What the human reviewed or corrected
- **D2 (substantive correction):** Claude proposed `from 9 Oct` → due 9 Oct. The user ruled that start and event dates are never deadlines: `unresolved` + warning.
- **P3 (clarification):** only *truly* ambiguous numeric dates are unresolved; `15/03` must resolve. Tests for both were required.
- **D1, D3, D4 additions:** `group_id` for split items, the filename date as a hint only, and a *prominent* D4 warning listing roster matches.
- **CLAUDE.md completeness check** before the first commit.
- **Supply-chain check** of the Gmail MCP package (version age, tool name).
- **Python 3.12 pin** instead of the machine's 3.15.
- **Option A over Option B** for Gmail, and the requirement to disclose Option B if it is ever used.

### Deviations from strict TDD (honest log)
- T8: explicit-date tests passed on the first run because the T7 resolver already handled them. They were kept as regression tests and committed as `test(dates): …`.
- T4–T6 and T10–T11 were built incrementally in the same modules. Each increment's tests were run red first (import or assertion failures), except where noted.

## Lessons learned
- **Read the data before designing.** The survey found most traps up front: blockquote/code/comment decoys, `by 10%`, CRLF, a Saturday meeting, two Priyas and two Rahuls. Those became fixtures before any code existed.
- **Measure, don't assume.** Running `rapidfuzz` on the real near-misses changed the scorer choice. Inspecting the npm tarball confirmed the draft tool and exposed the tool-prefix risk.
- **Human gates catch semantic errors that tests can't.** The D2 correction was a product judgement, not a bug a test would have found.
- **Running the real CLI end to end finds what unit tests miss.** The non-TTY hang appeared only when scripting the sample run.
- **Safety needs layers.** Google's scopes can't express "drafts only", so the guarantee is code (allowlist + guarded session + single call site), tests (fake session that offers send tools) and tooling config (Claude Code deny rules).
- **Autonomy works best with a decision log.** Every choice made without a gate is recorded here and in the specs for later review.
