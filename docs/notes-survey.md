# Notes survey — `notes/` (Phase 0 discovery)

_Read-only survey of all 36 files in `notes/`. Source of truth for parsing, date, owner and dedup rules in later phases._

## 1. Inventory (36 files)
| Class | Count | Files |
|---|---|---|
| Valid meeting notes | 30 | every `2026-*.md` except the 3 below |
| Valid, with warnings | 1 | `2026-09-23-standup.md` (no attendees) |
| Malformed `.md` | 4 | `2026-09-09-notes-final-v2.md`, `2026-10-03-sales-pipeline.md`, `scratch.md`, `untitled.md` |
| Not `.md` | 1 | `2026-09-19-offsite-draft.txt` |

The filename date always matches the header date where both exist. Two dates have two files each: 2026-09-09 (one is empty) and 2026-09-30 (offsite + standup).

## 2. Header formats
**Title**
- `# Meeting: <title>` (most files). The title can itself contain a colon: `# Meeting: Incident review: billing double-charge` (09-21). Split on the first `Meeting:` only.
- YAML front matter `title: Team standup` (09-16, 09-30-standup).
- Filename slug ≠ title: `2026-10-05-onboarding-retro.md` is titled "Onboarding flow checkpoint". The header wins.

**Date**
| Format | Example | Files |
|---|---|---|
| ISO `Date: YYYY-MM-DD` | `Date: 2026-09-01` | most |
| `D Month YYYY` | `Date: 9 September 2026` | 09-09-qa-standup |
| `Weekday, D Month YYYY` | `Date: Monday, 14 September 2026` | 09-14 (weekday matches the date) |
| YAML `date: YYYY-MM-DD` | `date: 2026-09-16` | 09-16, 09-30-standup |
| Unparseable free text | `Date: sometime last week` | 10-03 → malformed |
| Missing | — | untitled.md → malformed |

**Attendees**
| Format | Example | Files |
|---|---|---|
| `Attendees: A B, C D, …` (full names, comma-separated) | `Attendees: Priya Nair, Rahul Mehta, …` | most |
| YAML flow list | `attendees: [Anita Desai, Lena Fischer, Meera Iyer]` | 09-16, 09-30-standup |
| Missing | — | 09-23-standup (warning), untitled.md |

No emails appear anywhere in the corpus. Every attendee is a "First Last" full name.

## 3. Action-item line formats
| Variant | Example | File:line |
|---|---|---|
| `- [ ]` open | `- [ ] Priya to send the revised quote to Acme by Friday` | 09-01:9 |
| `- [x]` done | `- [x] Rahul to set up the staging environment` | 09-08:12 |
| `- [X]` done (uppercase) | `- [X] Karan to approve the Q4 cloud spend` | 10-02:9 |
| `* [ ]` bullet | `* [ ] Lena to run the customer survey, results due 15 October` | 09-30-offsite:11, 10-02:10 |
| `+ [ ]` bullet | `+ [ ] Sam to propose the on-call rotation by mid-October` | 09-30-offsite:12, 10-02:11 |
| Indented / nested | `  - [ ] Karan to validate targets against the budget by Oct 5th` | 09-30-offsite:10 |
| `@mention:` owner | `- [ ] @anita: audit colour contrast on the dashboard by Mon` | 09-18:11 |
| Markdown table row | `\| Anita \| Refresh the brand kit \| 2026-10-09 \|` (cols Owner/Action/Due) | 09-30-offsite:20-22 |
| `ACTION:` prefix, no checkbox | `ACTION: Karan to circulate the offsite summary tomorrow` | 09-30-offsite:24 |
| Items outside `## Action items` | under `## Morning…` / `## Afternoon…` | 09-30-offsite:9-18 |
| CRLF line endings | whole file | 10-02 |
| Unicode em dash inside task | `…to Acme — by Friday`, `…by 10% — proposal by 2026-10-09` | 09-08:9, 10-02:10 |

**Owner/task split:** every checkbox item uses `<Owner> to <task>`. The only exception is the `@anita:` colon form.

**Decoys that must NOT become items:**
- A checkbox inside a blockquote: `> - [ ] Karan to refund affected customers by Friday` (09-21:9). The note says explicitly that this is not an agreed action. The real item is on line 17 and has no due date.
- A checkbox inside a fenced code block: `- [ ] Owner to remediate finding by <date>` (10-09:10).
- A checkbox inside an HTML comment: `<!-- - [ ] Sam to buy hardware tokens … -->` (10-09:13).

**Not present in the corpus** (the spec still handles them; test fixtures will be synthetic): `-[ ]` with no space, numbered `1. [ ]`, `**bold**` owners, the `Owner: task` colon form (other than `@anita:`), email owners, full-name owners in item lines.

## 4. Due-date phrasings found
| Phrase | Example (file) |
|---|---|
| `by <Weekday>` | by Friday (many), by Thursday, by Monday, by Wednesday, by Tuesday |
| abbreviated weekday | by Wed (09-08), by Mon (09-18) |
| `by next <Weekday>` | by next Tuesday (10-05) |
| `by tomorrow` | 09-02, 09-10, 10-06, 10-07, 10-14 |
| bare `tomorrow` (no "by") | circulate the offsite summary tomorrow (09-30-offsite) |
| `by EOD` | 10-08, 10-10 |
| `by EOD tomorrow` | 09-21 |
| `by end of next week` | 09-03 |
| `by end of month` | 09-14 |
| `by mid-October` | 09-30-offsite (vague; proposed `unresolved`) |
| ISO | by 2026-09-08, by 2026-10-16, … |
| `D Mon` | by 10 Sep, 18 Sep, 25 Sep, 2 Oct, 7 Oct, 9 Oct, 12 Oct, 15 Oct, 23 Oct |
| `Weekday D Mon` | by Wed 16 Sep (09-14, consistent) |
| `Mon Dth` ordinal | by Oct 3rd, by Oct 5th (09-30-offsite) |
| `due D Month` | results due 15 October (09-30-offsite) |
| `on <ISO>` | demo the portal to Acme on 2026-10-14 (10-06) |
| `from <D Mon>` | freeze invoice edits from 9 Oct (09-29, 10-08) → start date, **not** a deadline (D2) |
| `for <Weekday D Mon>` | schedule cutover for Saturday 10 Oct (09-29; 2026-10-10 is a Saturday) → event date, **not** a deadline (D2) |
| `for <Month>` | schedule the QBR for November (10-14) → event date, **not** a deadline (D2) |
| event-relative | before cutover (09-03), before the next review (09-18) |
| table Due column | 2026-10-09 (09-30-offsite) |
| none | many (e.g. "Sam to share the VPN guide") |

**False-positive traps for due extraction:**
- `cut cloud costs by 10% — proposal by 2026-10-09`: "by 10%" is not a date.
- `pull Acme's usage report for the last 6 months by tomorrow`
- `verify invoice totals for the first 50 invoices by Wednesday`
- `collect 5 customer quotes`

**Not present:** bare `next week`, `EOW`, numeric `15/03` (so no DD/MM vs MM/DD case), long-form `March 15`, `Q2`, `ASAP`. Dates without a year (`10 Sep`, `Oct 3rd`) take the year from the meeting date. None of them crosses a year boundary in this corpus.

## 5. Owner patterns
| Pattern | Example | Proposed handling |
|---|---|---|
| First name only | `Karan to …` | resolve against attendees |
| First name + last initial | `Priya N.`, `Priya S.` | resolve by initial |
| `@lowercase` mention | `@anita:` | case-insensitive first name |
| Two owners | `Anita & Rahul to agree on the component API` (09-18) | split into one item per owner, shared `group_id` (D1) |
| Owner + helper | `Lena (with Priya) to collect user feedback` (09-18) | owner = Lena; helper recorded, not owner |
| Group | `Everyone to …` (09-18, 09-30), `Team to decide on the launch date` (10-01) | `unassigned`, keep owner_raw |
| Placeholder | `TBD to write the design-system changelog` (09-18), `Someone to update the CRM notes` (09-10) | `unassigned` |
| Table column | `\| Anita \|` | first name |
| No owner | only in skipped files (`- [ ] Book the venue` in .txt) and the code-block decoy | `unassigned` |
| Full name / email | not present | — |

## 6. People (9) and first-name collisions
Anita Desai · Karan Joshi · Lena Fischer · Meera Iyer · Sam Okafor · **Priya Nair** · **Priya Shah** · **Rahul Mehta** · **Rahul Verma**

| Collision | Meetings where both attend | Bare-name items there → `ambiguous` |
|---|---|---|
| Priya Nair / Priya Shah | 09-17, 09-29, 09-30-offsite, 10-08 | 09-17:9 "Priya to sign off the cutover checklist", 09-30-offsite:16 "Priya to own the hiring plan", 10-08:9 "Priya to circulate the go/no-go summary" |
| Rahul Mehta / Rahul Verma | 09-30-offsite, 10-07 | 09-30-offsite:17 "Rahul to prepare the architecture overview" (the note itself says "unclear which Rahul"), 10-07:9 "Rahul to review Anita's PR" |
| No attendee list | 09-23 | "Rahul to rebase…" → ambiguous (2 Rahuls in the roster); "Sam to rotate…" → see Q11 |

Disambiguated by last initial: 09-08 `Priya N.`, 09-29 `Priya S.` / `Priya N.`, 10-08 `Priya N.`. Everywhere else, only one Priya or one Rahul attends, so the bare name resolves. Example: 09-17 "Rahul to review the schema mapping doc" → Rahul Verma.

## 7. Duplicates across files (same resolved owner + same task)
| # | Owner | Task | Occurrences (status, due phrase) |
|---|---|---|---|
| 1 | Priya Nair | send revised quote to Acme | 09-01 open "by Friday"; 09-08 open "Priya N.… by Friday"; 09-15 **[x]** → 3 sources, done |
| 2 | Rahul Mehta | set up staging environment | 09-01 open "by 2026-09-08"; 09-08 **[x]** |
| 3 | Anita Desai | share updated wireframes | 09-15, 09-22 open "by Thursday". 09-01 "share **first** wireframes" is a borderline fuzzy match (Q13) |
| 4 | Sam Okafor | confirm cloud budget with finance | 09-01 open; 09-15 open "by Friday"; 09-22 **[x]** → 3 sources |
| 5 | Karan Joshi | export last quarter invoices | 09-03 "by 10 Sep"; 09-17 **[x]** |
| 6 | Rahul Verma | review schema mapping doc | 09-03 "by Monday"; 09-17 no due → keep the earlier explicit due |
| 7 | Meera Iyer | book renewal call with Acme's CTO | 09-10; 09-28 "by Wednesday"; 10-14 **[x]** → 3 sources |
| 8 | Anita Desai | finalise welcome-email copy | 09-14 "by Wed 16 Sep"; 09-24 "by Friday"; 10-05 **[x]** → 3 sources |
| 9 | Priya Shah | write acceptance tests for signup flow | 09-14 "by 18 Sep"; 09-24 **[x]** |
| 10 | Rahul Verma | estimate (the) SSO work | 09-14 none; 09-24 "by Monday" |
| 11 | Lena Fischer | collect 5 customer quotes for landing page | 09-14 "end of month"; 09-24 "by 2 Oct" |
| 12 | Rahul Mehta | fix the pagination bug | 09-15 none; 09-22 "by Wednesday" |
| 13 | Meera Iyer | send Acme the procurement form | 09-22 "by 2026-09-25"; 10-01 **[x]** |
| 14 | Karan Joshi | approve Q4 cloud spend | 09-30-standup "by 2026-10-02"; 10-02 **[X]** |
| 15 | Karan Joshi | freeze invoice edits from 9 Oct | 09-29, 10-08 (identical, open) |
| 16 | Priya Nair | notify customers about maintenance window | 09-29 "by 2026-10-05"; 10-08 **[x]** |
| 17 | Rahul Mehta | deploy beta to staging | 10-01 "by Friday"; 10-06 "by tomorrow"; 10-13 **[x]** → 3 sources |
| 18 | Priya Nair | prepare renewal one-pager | 09-28 "by Friday"; 10-14 none |

**Near-misses that must NOT merge:**
- Lena "pull usage report" (09-10) vs "share usage report with Meera" (09-28)
- Lena "collect customer quotes" vs "publish the customer quotes" (10-05)
- Meera "ask Acme for procurement contact" (09-08) vs "send procurement form"
- Sam "confirm cloud budget" vs Karan "approve Q4 cloud spend" (different owners)
- Anita "finalise welcome copy" vs Priya Shah "review welcome email for accessibility"
- "Someone to update the CRM notes" (unassigned) vs Lena "update the Acme account notes"
- The 09-21 blockquote decoy vs the real Karan refund item

**Items first seen already done** (stored with `completed_by=note`): 10-09 "[x] Karan to revoke access for the two ex-contractors", 10-10 "[x] Lena to update the Acme account notes".

## 8. Malformed / skipped files
| File | Code (proposed) | Exact reason |
|---|---|---|
| `2026-09-09-notes-final-v2.md` | `EMPTY_FILE` | 0 bytes |
| `scratch.md` | `UNREADABLE_ENCODING` | Not valid UTF-8: NUL/control bytes, an embedded PNG signature, raw 0x80–0xFF bytes. `file` reports `data` |
| `untitled.md` | `MISSING_DATE` (+ `MISSING_TITLE`, `MISSING_ATTENDEES`) | No header at all, only 2 checkbox lines and "no header, no date, no attendees". Its items are not ingested |
| `2026-10-03-sales-pipeline.md` | `INVALID_DATE` | `Date: sometime last week` cannot be parsed. Relative due dates ("by Friday") have no anchor. Filename date (2026-10-03) is shown in the report as a hint only; never used (D3) |
| `2026-09-19-offsite-draft.txt` | `NOT_MARKDOWN` (info) | Wrong extension, and it says "Not a meeting note". Reported as skipped so nothing disappears silently |

**Valid but tricky** (must parse, not skip): 09-23 (no attendees → prominent warning `MISSING_ATTENDEES`, D4), 10-02 (CRLF, `[X]`, `*`/`+`, em dash), 09-30-offsite (long, mixed bullets, nested, table, `ACTION:`, items outside the section), 09-21/10-09 (decoys), 09-16/09-30-standup (YAML front matter), 09-18 (`@mention`, `&`, `(with …)`, Everyone/TBD).

## 9. Other observations
- With real today = 2026-12-01, every dated open item will be overdue. Verification should also use a frozen `--today` (e.g. 2026-10-15) to show a realistic mix.
- There are no emails in the corpus, so `followup` will create drafts with an empty To unless `people.yaml` supplies addresses.

## 10. Assumptions & open questions
_Items 1, 3, 8, 10 and 11 are superseded by the **Decisions** section below; other items stand as proposed defaults to be confirmed in `specs/requirements.md`._
1. **Missing attendees** (09-23) → parse with a warning; it is not malformed.
2. **Non-`.md` files** → listed in the report as skipped with `NOT_MARKDOWN`, not silently ignored.
3. **Unparseable or missing header date** → malformed; no filename-date fallback.
4. **Checkbox lines outside `## Action items`** → ingested (09-30 has real ones). Blockquote, fenced-code and HTML-comment lines are always excluded.
5. **`ACTION:` lines and Owner/Action/Due table rows** → ingested as open items.
6. **Nested sub-items** → independent items.
7. **`X (with Y)`** → owner X; Y kept as a collaborator note, not an owner.
8. **`Anita & Rahul`** → proposed: split into one item per owner (same task text), so each appears in their own followup.
9. **Everyone/Team/TBD/Someone/none** → `unassigned`; `owner_raw` keeps the original word.
10. **Due prepositions** → `by`, `due`, `on`, `before <date>`, and bare `tomorrow`/`EOD` mark a due date. `from <date>` and `for <date|Month>` → see D2. `by mid-October` and `before <event>` → `unresolved`.
11. **Owner not on the attendee list** (09-23 "Sam") → resolve against the global roster only if exactly one match; otherwise `ambiguous`.
12. **Emails** → none in the notes; `people.yaml` is the only source.
13. **Fuzzy borderline**: "share first wireframes" vs "share updated wireframes". At threshold 88 these probably won't merge, which I believe is correct (different deliverables).

## 11. Decisions (approved 2026-12-01)
These are final. They are carried into the "Assumptions" section of `specs/requirements.md` in Phase 3.

| ID | Topic | Decision |
|---|---|---|
| **D1** | Multiple owners on one line (`Anita & Rahul to …`) | Split into one item per owner with the same task text. All items split from one source line share a `group_id`, and `show` displays the linked items. |
| **D2** | Start/event dates (`from 9 Oct`, `for Saturday 10 Oct`, `for November`) | These are **not** deadlines. `due_date = null`, `due_raw` keeps the phrase, `due_status = unresolved`, and a warning is added to the ingest report. Never infer a deadline from a start or event date. |
| **D3** | Unparseable or missing header date (`2026-10-03-sales-pipeline.md`, `untitled.md`) | Skip the file as malformed (`INVALID_DATE` / `MISSING_DATE`). The skip report may show a date found in the filename **as a hint only**; it is never used. |
| **D4** | Note with no attendee list (`2026-09-23-standup.md`) | Parse it. Emit a clearly visible warning in the ingest report (file + "no attendee list"). Owners are matched against the global roster only when exactly one person matches, otherwise `ambiguous`. The report lists which owners were matched via other notes (e.g. "Sam → Sam Okafor"; "Rahul → ambiguous: Rahul Mehta, Rahul Verma"). |
