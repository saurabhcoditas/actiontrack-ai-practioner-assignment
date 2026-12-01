---
name: meeting-note-parsing
description: Use when working on parser.py, the ingest command, malformed-file handling, or test fixtures for notes. It lists every header and action-item format in notes/, the extraction rules, the decoy lines that must be ignored, and the malformed/warning reason codes with messages.
---

# Meeting-note parsing

Source of truth for formats: `docs/notes-survey.md`. Parsing is **deterministic rules only**. `--llm-assist` (off by default) may only see lines these rules could not parse.

## Pipeline per file
1. **Pre-checks, in order.** The first failure skips the file with that code:
   - extension not `.md` → `NOT_MARKDOWN` (info)
   - OS error → `READ_ERROR`
   - 0 bytes / whitespace only → `EMPTY_FILE`
   - not valid UTF-8, or contains NUL → `UNREADABLE_ENCODING`
2. **Normalise.** Decode UTF-8 (strip BOM), convert `\r\n`/`\r` → `\n` (`2026-10-02-finance-sync.md` is CRLF), NFKC. Keep **original 1-based line numbers**.
3. **Header.** YAML front matter if the file starts with `---`, else `Key: value` lines before the first `## ` heading.
4. **Exclusion zones.** Mark lines that must never produce items.
5. **Items.** Collect checkbox lines, `ACTION:` lines and table rows from all non-excluded lines (not only under `## Action items`).
6. Return `ParsedNote(meeting, raw_items, warnings)` or `Skipped(file, code, message, hint)`.

## Header rules
| Field | Accepted forms (real examples) | Rule |
|---|---|---|
| title | `# Meeting: Quote portal kickoff` · `# Meeting: Incident review: billing double-charge` · front matter `title: Team standup` | Split on the **first** `Meeting:`. Missing → warning `MISSING_TITLE`, `title=None` |
| date | `Date: 2026-09-01` · `Date: 9 September 2026` · `Date: Monday, 14 September 2026` · front matter `date: 2026-09-16` | Explicit formats only: `%Y-%m-%d`, `%d %B %Y`, `%d %b %Y`, `%A, %d %B %Y`, `%A %d %B %Y`, `%B %d, %Y`. **Never** `dateutil.parser(fuzzy=True)`. If a weekday is given and it is wrong → warning `DATE_WEEKDAY_MISMATCH` (date still used) |
| attendees | `Attendees: Priya Nair, Rahul Mehta, …` · front matter `attendees: [Anita Desai, Lena Fischer, Meera Iyer]` | Split on `,`, trim, drop empties, keep order, dedupe |

- Missing date → skip `MISSING_DATE`. Unparseable date (`Date: sometime last week`) → skip `INVALID_DATE`. **D3:** include `hint="filename suggests 2026-10-03"` if the filename starts with `YYYY-MM-DD`. Never use the hint.
- Missing attendees (`2026-09-23-standup.md`) → **parse** with prominent warning `MISSING_ATTENDEES` (D4).
- Header date ≠ filename date → warning `DATE_FILENAME_MISMATCH` (header wins). This never happens in the current corpus.
- Front matter opened but not closed, or not `key: value` → skip `MALFORMED_FRONT_MATTER`.

## Exclusion zones (decoys; real examples)
| Zone | Example | Detection |
|---|---|---|
| Blockquote | `> - [ ] Karan to refund affected customers by Friday` (09-21:9) | line starts with optional spaces + `>` |
| Fenced code | ```` ``` ```` … `- [ ] Owner to remediate finding by <date>` … ```` ``` ```` (10-09:8-11) | toggle on lines starting with ```` ``` ```` or `~~~` |
| HTML comment | `<!-- - [ ] Sam to buy hardware tokens … -->` (10-09:13) | everything between `<!--` and `-->`, multi-line aware |
| Front matter | lines between the opening and closing `---` | — |

## Action-item line patterns
Checkbox regex (after exclusion):
```
^(?P<indent>[ \t]*)(?P<bullet>[-*+]|\d+[.)])[ \t]*\[(?P<mark>[ xX])\][ \t]+(?P<text>\S.*)$
```
| Variant | Real example | Result |
|---|---|---|
| `- [ ]` | `- [ ] Rahul to set up the staging environment by 2026-09-08` | open |
| `- [x]` / `- [X]` | `- [X] Karan to approve the Q4 cloud spend` (10-02) | done (`completed_by=note`) |
| `* [ ]` / `+ [ ]` | `+ [ ] Sam to propose the on-call rotation by mid-October` | open |
| nested | `  - [ ] Karan to validate targets against the budget by Oct 5th` | independent item (indent ignored) |
| `-[ ]`, `1. [ ]` | not in corpus, still supported | synthetic fixtures |
| `ACTION:` | `ACTION: Karan to circulate the offsite summary tomorrow` | open item; regex `^\s*ACTION:\s*(?P<text>\S.*)$` (case-insensitive) |
| table | `\| Anita \| Refresh the brand kit \| 2026-10-09 \|` under header `\| Owner \| Action \| Due \|` | header must contain `Owner` and `Action`/`Task`; `Due` optional; a `Status` col of `done`/`x` → done. Skip the `\|---\|` separator |
| empty text | `- [ ]` | warning `EMPTY_ITEM`, no item |

## Owner / task split (on `text`)
Strip markdown emphasis (`**`, `__`, `` ` ``) first. Try in order:
1. `@handle:` form → `@anita: audit colour contrast…` → owner_raw `@anita`.
2. `<owner> to <task>` with a **lazy** owner match whose owner segment fits the owner grammar (≤ 5 tokens; capitalised words, initials like `N.`, `@handle`, `&`, `and`, `(with X)`, group words, emails):
   - `Priya N. to send revised quote to Acme — by Friday` → `Priya N.` / `send revised quote to Acme — by Friday`
   - `Lena (with Priya) to collect user feedback…` → `Lena (with Priya)` / …
   - `Anita & Rahul to agree on the component API by Wednesday` → `Anita & Rahul` / … (split later, D1)
3. `<Owner>: <task>` (capitalised owner).
4. Otherwise owner_raw = `None`, task = whole text. Never guess an owner from the task text.

Then hand the task to `dates.extract_due()` (see `due-date-resolution`) and the owner to `people.resolve()` (see `owner-resolution-and-dedup`). Keep the original line text in `SourceRef.raw_line`.

## Reason codes
**Skip (file not ingested):**
| Code | Message template |
|---|---|
| `NOT_MARKDOWN` | `not a .md file; ignored` (severity info) |
| `READ_ERROR` | `cannot read file: {error}` |
| `EMPTY_FILE` | `file is empty` |
| `UNREADABLE_ENCODING` | `not valid UTF-8 text (binary or corrupted)` |
| `MALFORMED_FRONT_MATTER` | `front matter is not closed or not key: value` |
| `MISSING_DATE` | `no meeting date found{hint}` |
| `INVALID_DATE` | `cannot parse meeting date '{raw}'{hint}` |

**Warnings (file ingested):** `MISSING_ATTENDEES` ("no attendee list", shown prominently), `MISSING_TITLE`, `NO_ACTION_ITEMS`, `DATE_WEEKDAY_MISMATCH`, `DATE_FILENAME_MISMATCH`, `EMPTY_ITEM`. Date and owner warnings are defined in their own skills.

## Expected results on the real corpus
- Skipped: `2026-09-09-notes-final-v2.md` (EMPTY_FILE), `scratch.md` (UNREADABLE_ENCODING), `untitled.md` (MISSING_DATE), `2026-10-03-sales-pipeline.md` (INVALID_DATE, hint 2026-10-03), `2026-09-19-offsite-draft.txt` (NOT_MARKDOWN).
- `2026-09-30-q4-offsite.md` yields **9** item lines: 7 checkboxes (lines 9, 10 nested, 11, 12, 16, 17, 18), 1 table row (22) and 1 `ACTION:` (24).
- `2026-09-21-incident-review.md` yields 4 items. The blockquote refund line is not one of them.
- `2026-10-09-security-review.md` yields 4 items. The code-block and comment lines are not among them.

## Never
- Crash on a file: catch per file, record `Skipped`, continue.
- Modify anything in `notes/`.
- Infer a meeting date from the filename or file mtime.
