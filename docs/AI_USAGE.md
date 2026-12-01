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

## Findings worth recording
- **No drafts-only OAuth scope exists.** `gmail.compose` permits sending too, so the never-send guarantee must live in our code (allowlist + guard + tests), not in Google's permissions. *(Phase 1 research)*

## How the tooling was used *(Phase 6)*
- SDD phases and gates: …
- CLAUDE.md as persistent memory: …
- Skills: …
- Key prompts: …
- What the human reviewed or corrected: see the decision log (#2 was a substantive correction).
- Lessons learned: …
