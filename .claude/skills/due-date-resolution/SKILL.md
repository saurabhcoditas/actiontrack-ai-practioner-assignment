---
name: due-date-resolution
description: Use when working on dates.py, due-phrase extraction or resolution, overdue logic, or date-related tests. It has the full rule table for resolving relative due phrases against the MEETING date, the start/event-date rule (D2), the unresolvable cases, and a test-case table built from real notes.
---

# Due-date resolution

**Anchor = the meeting date (`M`), never today.** "Today" is used only at query time for overdue (`status == open and due_date < today`). Everything here is pure, deterministic code in `dates.py`. No LLM.

Output for each task line:
```
DueResult(due_raw: str | None, due_date: date | None,
          due_status: "resolved" | "none" | "unresolved", warnings: list[str])
```
- No due phrase → `due_raw=None`, `due_status=none`.
- Phrase found and resolved → `resolved`.
- Phrase found but not a deadline, or not resolvable → `due_date=None`, `due_raw` kept, `unresolved` + warning.

## Extraction
Search the task text for the **last** due marker followed by a valid date expression:
```
\b(by|due|on|before|from|for)\s+<DATE_EXPR>   |   \b(EOD tomorrow|EOD|EOW|tomorrow|today|ASAP)\b
```
`<DATE_EXPR>` must match the date grammar below. That is what rejects false positives:
| Text | Why it is not a due phrase |
|---|---|
| `cut cloud costs by 10% — proposal by 2026-10-09` | `by 10%` isn't a date → the due date is `2026-10-09` |
| `pull Acme's usage report for the last 6 months by tomorrow` | `for the last 6 months` isn't a date → due = tomorrow |
| `verify invoice totals for the first 50 invoices by Wednesday` | → due = Wednesday |

Remove the matched phrase (plus a dangling `—`, `-`, `,`, `results`) from the task text before storing and dedup: `run the customer survey, results due 15 October` → task `run the customer survey`.

## Rule table (chosen rules)
| Phrase | Rule | Example (M → due) |
|---|---|---|
| `by <Weekday>` (`Friday`, `Fri`, `Wed`, `Mon`, …) | First date **on or after** M with that weekday. **Same day if M is that weekday** | Tue 2026-09-01 "by Friday" → 2026-09-04 · Fri 2026-09-18 "by Friday" → 2026-09-18 |
| `by next <Weekday>` | That weekday in the **following** Mon–Sun week | Mon 2026-10-05 "by next Tuesday" → 2026-10-13 (not 10-06) |
| `tomorrow` / `by tomorrow` | M + 1 | 2026-09-02 → 2026-09-03 |
| `today`, `EOD`, `by EOD` | M | 2026-10-08 → 2026-10-08 |
| `EOD tomorrow` | M + 1 | 2026-09-21 → 2026-09-22 |
| `EOW`, `end of (the) week` | Friday on or after M | Wed 2026-09-16 → 2026-09-18 |
| `next week`, `by next week`, `end of next week` | **Friday** of the following Mon–Sun week | Thu 2026-09-03 → 2026-09-11 |
| `end of month`, `EOM` | Last day of M's month | 2026-09-14 → 2026-09-30 |
| `end of next month` | Last day of the following month | 2026-12-10 → 2027-01-31 |
| `end of Qn`, `by end of Qn` | Last day of quarter n in M's year; next year if already past | 2026-09-14 "end of Q4" → 2026-12-31 |
| ISO `YYYY-MM-DD` | as is | "by 2026-09-08" → 2026-09-08 |
| `D Mon[th] [YYYY]`, `Mon[th] D[st/nd/rd/th] [YYYY]`, optional weekday prefix | Explicit. Missing year → M's year, or **M's year + 1 if that date is more than 90 days before M** | "by 10 Sep" (M 2026-09-03) → 2026-09-10 · "by Oct 3rd" → 2026-10-03 · M 2026-12-28 "by 5 Jan" → 2027-01-05 |
| weekday + date disagree | Explicit date wins + warning `DUE_WEEKDAY_MISMATCH` | "Wed 16 Sep" (2026) is consistent, no warning |
| numeric `D/M[/YYYY]` | If first > 12 → DD/MM. If second > 12 → MM/DD. If both ≤ 12 and different → **unresolved** `AMBIGUOUS_NUMERIC_DATE` | "15/03" → 03-15 · "03/15" → 03-15 · "04/05" → unresolved |
| `due <date>`, `on <date>` | Explicit date is the due date (`on`: the task itself happens that day) | "demo the portal to Acme on 2026-10-14" → 2026-10-14 |
| **D2:** `from <date>` (start date), `for <date\|Month>` (event date) | **Not a deadline.** `due_date=None`, `due_raw` kept, `unresolved`, warning `START_OR_EVENT_DATE` | "freeze invoice edits from 9 Oct" · "schedule cutover for Saturday 10 Oct" · "schedule the QBR for November" |
| `before <event>` | unresolved, warning `EVENT_RELATIVE_DUE` | "before cutover", "before the next review" |
| `mid-<Month>`, `early/late <Month>`, bare `Qn`, `ASAP`, `soon`, `next sprint` | unresolved, warning `UNRESOLVED_DUE` | "by mid-October", "ASAP", "Q2" |
| none | `due_status=none` | "Sam to share the VPN guide" |

Resolved date before M (e.g. a restated item "by 10 Sep" in a 09-17 meeting) → keep it, warning `DUE_BEFORE_MEETING`.

## Test cases (real lines; put these in `tests/test_dates.py`)
| Meeting (weekday) | Phrase | Expected |
|---|---|---|
| 2026-09-01 Tue | by Friday | 2026-09-04 |
| 2026-09-01 Tue | by Thursday | 2026-09-03 |
| 2026-09-03 Thu | by Monday | 2026-09-07 |
| 2026-09-03 Thu | by end of next week | 2026-09-11 |
| 2026-09-03 Thu | by 10 Sep | 2026-09-10 |
| 2026-09-08 Tue | `— by Friday` (em dash) | 2026-09-11 |
| 2026-09-09 Wed | by Friday | 2026-09-11 |
| 2026-09-14 Mon | by Wed 16 Sep | 2026-09-16 |
| 2026-09-14 Mon | by end of month | 2026-09-30 |
| 2026-09-18 Fri | by Mon | 2026-09-21 |
| 2026-09-18 Fri | before the next review | unresolved |
| 2026-09-21 Mon | by EOD tomorrow | 2026-09-22 |
| 2026-09-29 Tue | from 9 Oct | unresolved (D2) |
| 2026-09-29 Tue | for Saturday 10 Oct | unresolved (D2) |
| 2026-09-30 Wed | by Oct 3rd | 2026-10-03 |
| 2026-09-30 Wed | results due 15 October | 2026-10-15 |
| 2026-09-30 Wed | by mid-October | unresolved |
| 2026-09-30 Wed | tomorrow (no "by") | 2026-10-01 |
| 2026-10-02 Fri | by 10% — proposal by 2026-10-09 | 2026-10-09 |
| 2026-10-02 Fri | by Wednesday | 2026-10-07 |
| 2026-10-05 Mon | by next Tuesday | 2026-10-13 |
| 2026-10-06 Tue | on 2026-10-14 | 2026-10-14 |
| 2026-10-08 Thu | by EOD | 2026-10-08 |
| 2026-10-10 **Sat** | by Tuesday | 2026-10-13 (note: this meeting is on a Saturday) |
| 2026-10-14 Wed | for November | unresolved (D2) |

**Synthetic boundary cases:**
| M | Phrase | Expected |
|---|---|---|
| 2026-09-18 Fri | by Friday | 2026-09-18 (same day) |
| 2026-09-30 Wed | tomorrow | 2026-10-01 (month boundary) |
| 2026-12-28 Mon | by Friday | 2027-01-01 (year boundary) |
| 2026-12-31 Thu | next week | 2027-01-08 |
| 2026-12-28 Mon | by 5 Jan | 2027-01-05 (year roll) |
| 2028-02-10 Thu | end of month | 2028-02-29 (leap year) |
| any | 04/05 | unresolved, AMBIGUOUS_NUMERIC_DATE (both parts ≤ 12, P3) |
| 2026-09-10 | by 15/03 | 2027-03-15 (unambiguous DD/MM; year rolls) |
| 2026-09-10 | by 03/15 | 2027-03-15 (unambiguous MM/DD) |
| 2026-09-10 | by 25/09/2026 | 2026-09-25 |
| 2026-09-10 | by 05/05 | 2027-05-05 (both parts equal, so only one reading) |
| 2026-09-10 | by 13/13 | unresolved, INVALID_DUE_DATE |
| any | ASAP | unresolved |

## Overdue (query time)
`is_overdue(item, today) = item.status == "open" and item.due_date is not None and item.due_date < today`. Due today is **not** overdue. Never stored. Tests freeze today (`--today 2026-10-15`).

## Never
- Use `datetime.date.today()` here, or `dateutil.parser.parse(..., fuzzy=True)`.
- Turn a start or event date into a deadline (D2), or guess DD/MM vs MM/DD.
- Drop `due_raw` when resolution fails.
