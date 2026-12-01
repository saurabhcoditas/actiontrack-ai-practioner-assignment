# Sample run (Phase 5 verification)

Real output captured by running the commands below against the real `notes/` folder.
Environment: `ACTIONTRACK_DB=.actiontrack/sample-run.db`, `ACTIONTRACK_TODAY=2026-10-15` (frozen today, so overdue is meaningful;
the real date of the run was 2026-12-01). `people.example.yaml` holds **placeholder** example.com addresses (the notes contain no emails).
Generated on 2026-12-01T12:33Z from commit `e2013f1`.

## 1. Ingest
### Ingest the real folder

```console
$ uv run actiontrack ingest notes/
Ingest report for notes
Files: 36 scanned · 31 parsed · 5 skipped · 0 filtered by --since
Items: 93 new · 23 merged · 20 updated · 0 unchanged (43 ms)
Skipped files                                                                                                                                         
┏━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┓
┃ File                         ┃ Code                ┃ Reason                                        ┃ Hint                                          ┃
┡━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┩
│ 2026-09-09-notes-final-v2.md │ EMPTY_FILE          │ file is empty                                 │                                               │
│ 2026-09-19-offsite-draft.txt │ NOT_MARKDOWN        │ not a .md file; ignored                       │                                               │
│ 2026-10-03-sales-pipeline.md │ INVALID_DATE        │ cannot parse meeting date 'sometime last      │ filename suggests 2026-10-03; shown as a hint │
│                              │                     │ week'                                         │ only, not used (D3)                           │
│ scratch.md                   │ UNREADABLE_ENCODING │ not valid UTF-8 text (binary or corrupted)    │                                               │
│ untitled.md                  │ MISSING_DATE        │ no meeting date found                         │                                               │
└──────────────────────────────┴─────────────────────┴───────────────────────────────────────────────┴───────────────────────────────────────────────┘
╭─────────────────────────────────── ⚠ No attendee list ────────────────────────────────────╮
│ • 2026-09-23-standup.md: no attendee list                                                 │
│ Owners matched via other notes (D4):                                                      │
│   - 2026-09-23-standup.md: Rahul → ambiguous [Rahul Mehta, Rahul Verma] (via other notes) │
│   - 2026-09-23-standup.md: Sam → Sam Okafor (via other notes)                             │
╰───────────────────────────────────────────────────────────────────────────────────────────╯
Warnings (13)                                                                                                                                         
┏━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┓
┃ Where                                     ┃ Code                ┃ Message                                                                          ┃
┡━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┩
│ 2026-09-03-billing-migration-sync.md:12   │ EVENT_RELATIVE_DUE  │ 'before cutover' depends on an event, not a date                                 │
│ 2026-09-17-billing-migration-sync.md:9    │ AMBIGUOUS_OWNER     │ 'Priya' could be Priya Nair, Priya Shah; not guessed                             │
│ 2026-09-18-design-review.md:14            │ EVENT_RELATIVE_DUE  │ 'before the next review' depends on an event, not a date                         │
│ 2026-09-23-standup.md:8                   │ AMBIGUOUS_OWNER     │ 'Rahul' could be Rahul Mehta, Rahul Verma; not guessed                           │
│ 2026-09-29-billing-cutover-planning.md:11 │ START_OR_EVENT_DATE │ 'for Saturday 10 Oct' is a start or event date, not a deadline; no due date set  │
│                                           │                     │ (D2)                                                                             │
│ 2026-09-29-billing-cutover-planning.md:12 │ START_OR_EVENT_DATE │ 'from 9 Oct' is a start or event date, not a deadline; no due date set (D2)      │
│ 2026-09-30-q4-offsite.md:12               │ UNRESOLVED_DUE      │ 'mid-October' is too vague to resolve to a date                                  │
│ 2026-09-30-q4-offsite.md:16               │ AMBIGUOUS_OWNER     │ 'Priya' could be Priya Nair, Priya Shah; not guessed                             │
│ 2026-09-30-q4-offsite.md:17               │ AMBIGUOUS_OWNER     │ 'Rahul' could be Rahul Mehta, Rahul Verma; not guessed                           │
│ 2026-10-07-standup.md:9                   │ AMBIGUOUS_OWNER     │ 'Rahul' could be Rahul Mehta, Rahul Verma; not guessed                           │
│ 2026-10-08-billing-go-no-go.md:9          │ AMBIGUOUS_OWNER     │ 'Priya' could be Priya Nair, Priya Shah; not guessed                             │
│ 2026-10-08-billing-go-no-go.md:11         │ START_OR_EVENT_DATE │ 'from 9 Oct' is a start or event date, not a deadline; no due date set (D2)      │
│ 2026-10-14-acme-renewal-wrapup.md:10      │ START_OR_EVENT_DATE │ 'for November' is a start or event date, not a deadline; no due date set (D2)    │
└───────────────────────────────────────────┴─────────────────────┴──────────────────────────────────────────────────────────────────────────────────┘
[exit code: 0]
```

### Re-ingest (idempotent: 0 new / 0 merged / 0 updated)

```console
$ uv run actiontrack ingest notes/
Ingest report for notes
Files: 36 scanned · 31 parsed · 5 skipped · 0 filtered by --since
Items: 0 new · 0 merged · 0 updated · 116 unchanged (30 ms)
Skipped files                                                                                                                                         
┏━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┓
┃ File                         ┃ Code                ┃ Reason                                        ┃ Hint                                          ┃
┡━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┩
│ 2026-09-09-notes-final-v2.md │ EMPTY_FILE          │ file is empty                                 │                                               │
│ 2026-09-19-offsite-draft.txt │ NOT_MARKDOWN        │ not a .md file; ignored                       │                                               │
│ 2026-10-03-sales-pipeline.md │ INVALID_DATE        │ cannot parse meeting date 'sometime last      │ filename suggests 2026-10-03; shown as a hint │
│                              │                     │ week'                                         │ only, not used (D3)                           │
│ scratch.md                   │ UNREADABLE_ENCODING │ not valid UTF-8 text (binary or corrupted)    │                                               │
│ untitled.md                  │ MISSING_DATE        │ no meeting date found                         │                                               │
└──────────────────────────────┴─────────────────────┴───────────────────────────────────────────────┴───────────────────────────────────────────────┘
╭─────────────────────────────────── ⚠ No attendee list ────────────────────────────────────╮
│ • 2026-09-23-standup.md: no attendee list                                                 │
│ Owners matched via other notes (D4):                                                      │
│   - 2026-09-23-standup.md: Rahul → ambiguous [Rahul Mehta, Rahul Verma] (via other notes) │
│   - 2026-09-23-standup.md: Sam → Sam Okafor (via other notes)                             │
╰───────────────────────────────────────────────────────────────────────────────────────────╯
Warnings (13)                                                                                                                                         
┏━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┓
┃ Where                                     ┃ Code                ┃ Message                                                                          ┃
┡━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┩
│ 2026-09-03-billing-migration-sync.md:12   │ EVENT_RELATIVE_DUE  │ 'before cutover' depends on an event, not a date                                 │
│ 2026-09-17-billing-migration-sync.md:9    │ AMBIGUOUS_OWNER     │ 'Priya' could be Priya Nair, Priya Shah; not guessed                             │
│ 2026-09-18-design-review.md:14            │ EVENT_RELATIVE_DUE  │ 'before the next review' depends on an event, not a date                         │
│ 2026-09-23-standup.md:8                   │ AMBIGUOUS_OWNER     │ 'Rahul' could be Rahul Mehta, Rahul Verma; not guessed                           │
│ 2026-09-29-billing-cutover-planning.md:11 │ START_OR_EVENT_DATE │ 'for Saturday 10 Oct' is a start or event date, not a deadline; no due date set  │
│                                           │                     │ (D2)                                                                             │
│ 2026-09-29-billing-cutover-planning.md:12 │ START_OR_EVENT_DATE │ 'from 9 Oct' is a start or event date, not a deadline; no due date set (D2)      │
│ 2026-09-30-q4-offsite.md:12               │ UNRESOLVED_DUE      │ 'mid-October' is too vague to resolve to a date                                  │
│ 2026-09-30-q4-offsite.md:16               │ AMBIGUOUS_OWNER     │ 'Priya' could be Priya Nair, Priya Shah; not guessed                             │
│ 2026-09-30-q4-offsite.md:17               │ AMBIGUOUS_OWNER     │ 'Rahul' could be Rahul Mehta, Rahul Verma; not guessed                           │
│ 2026-10-07-standup.md:9                   │ AMBIGUOUS_OWNER     │ 'Rahul' could be Rahul Mehta, Rahul Verma; not guessed                           │
│ 2026-10-08-billing-go-no-go.md:9          │ AMBIGUOUS_OWNER     │ 'Priya' could be Priya Nair, Priya Shah; not guessed                             │
│ 2026-10-08-billing-go-no-go.md:11         │ START_OR_EVENT_DATE │ 'from 9 Oct' is a start or event date, not a deadline; no due date set (D2)      │
│ 2026-10-14-acme-renewal-wrapup.md:10      │ START_OR_EVENT_DATE │ 'for November' is a start or event date, not a deadline; no due date set (D2)    │
└───────────────────────────────────────────┴─────────────────────┴──────────────────────────────────────────────────────────────────────────────────┘
[exit code: 0]
```

### Strict mode exits 6 because malformed files were skipped

```console
$ uv run actiontrack ingest --strict notes/
Ingest report for notes
Files: 36 scanned · 31 parsed · 5 skipped · 0 filtered by --since
Items: 0 new · 0 merged · 0 updated · 116 unchanged (46 ms)
Skipped files                                                                                                                                         
┏━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┓
┃ File                         ┃ Code                ┃ Reason                                        ┃ Hint                                          ┃
┡━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┩
│ 2026-09-09-notes-final-v2.md │ EMPTY_FILE          │ file is empty                                 │                                               │
│ 2026-09-19-offsite-draft.txt │ NOT_MARKDOWN        │ not a .md file; ignored                       │                                               │
│ 2026-10-03-sales-pipeline.md │ INVALID_DATE        │ cannot parse meeting date 'sometime last      │ filename suggests 2026-10-03; shown as a hint │
│                              │                     │ week'                                         │ only, not used (D3)                           │
│ scratch.md                   │ UNREADABLE_ENCODING │ not valid UTF-8 text (binary or corrupted)    │                                               │
│ untitled.md                  │ MISSING_DATE        │ no meeting date found                         │                                               │
└──────────────────────────────┴─────────────────────┴───────────────────────────────────────────────┴───────────────────────────────────────────────┘
╭─────────────────────────────────── ⚠ No attendee list ────────────────────────────────────╮
│ • 2026-09-23-standup.md: no attendee list                                                 │
│ Owners matched via other notes (D4):                                                      │
│   - 2026-09-23-standup.md: Rahul → ambiguous [Rahul Mehta, Rahul Verma] (via other notes) │
│   - 2026-09-23-standup.md: Sam → Sam Okafor (via other notes)                             │
╰───────────────────────────────────────────────────────────────────────────────────────────╯
Warnings (13)                                                                                                                                         
┏━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┓
┃ Where                                     ┃ Code                ┃ Message                                                                          ┃
┡━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┩
│ 2026-09-03-billing-migration-sync.md:12   │ EVENT_RELATIVE_DUE  │ 'before cutover' depends on an event, not a date                                 │
│ 2026-09-17-billing-migration-sync.md:9    │ AMBIGUOUS_OWNER     │ 'Priya' could be Priya Nair, Priya Shah; not guessed                             │
│ 2026-09-18-design-review.md:14            │ EVENT_RELATIVE_DUE  │ 'before the next review' depends on an event, not a date                         │
│ 2026-09-23-standup.md:8                   │ AMBIGUOUS_OWNER     │ 'Rahul' could be Rahul Mehta, Rahul Verma; not guessed                           │
│ 2026-09-29-billing-cutover-planning.md:11 │ START_OR_EVENT_DATE │ 'for Saturday 10 Oct' is a start or event date, not a deadline; no due date set  │
│                                           │                     │ (D2)                                                                             │
│ 2026-09-29-billing-cutover-planning.md:12 │ START_OR_EVENT_DATE │ 'from 9 Oct' is a start or event date, not a deadline; no due date set (D2)      │
│ 2026-09-30-q4-offsite.md:12               │ UNRESOLVED_DUE      │ 'mid-October' is too vague to resolve to a date                                  │
│ 2026-09-30-q4-offsite.md:16               │ AMBIGUOUS_OWNER     │ 'Priya' could be Priya Nair, Priya Shah; not guessed                             │
│ 2026-09-30-q4-offsite.md:17               │ AMBIGUOUS_OWNER     │ 'Rahul' could be Rahul Mehta, Rahul Verma; not guessed                           │
│ 2026-10-07-standup.md:9                   │ AMBIGUOUS_OWNER     │ 'Rahul' could be Rahul Mehta, Rahul Verma; not guessed                           │
│ 2026-10-08-billing-go-no-go.md:9          │ AMBIGUOUS_OWNER     │ 'Priya' could be Priya Nair, Priya Shah; not guessed                             │
│ 2026-10-08-billing-go-no-go.md:11         │ START_OR_EVENT_DATE │ 'from 9 Oct' is a start or event date, not a deadline; no due date set (D2)      │
│ 2026-10-14-acme-renewal-wrapup.md:10      │ START_OR_EVENT_DATE │ 'for November' is a start or event date, not a deadline; no due date set (D2)    │
└───────────────────────────────────────────┴─────────────────────┴──────────────────────────────────────────────────────────────────────────────────┘
Error: --strict: 4 malformed file(s) skipped (2026-09-09-notes-final-v2.md, 2026-10-03-sales-pipeline.md, scratch.md, untitled.md).
[exit code: 6]
```

### --since only ingests notes on/after a date (JSON report, abbreviated with jq)

```console
$ bash -c uv run actiontrack ingest --since 2026-10-01 --json notes/ | jq '{files_scanned, files_parsed, files_filtered, items_new, items_merged, items_unchanged}'
{
  "files_scanned": 36,
  "files_parsed": 11,
  "files_filtered": 20,
  "items_new": 0,
  "items_merged": 0,
  "items_unchanged": 41
}
[exit code: 0]
```

## 2. list: every filter and combinations
### All items

```console
$ uv run actiontrack list
┏━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━┳━━━━━┓
┃ ID      ┃ Owner                                        ┃ Task                                         ┃ Due                        ┃ Status  ┃ Src ┃
┡━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━╇━━━━━┩
│ AT-0003 │ Anita Desai                                  │ share first wireframes                       │ 2026-09-03                 │ OVERDUE │   1 │
│ AT-0005 │ Rahul Mehta                                  │ open the repo access request                 │ 2026-09-03                 │ OVERDUE │   1 │
│ AT-0008 │ Rahul Verma                                  │ review the schema mapping doc                │ 2026-09-07                 │ OVERDUE │   2 │
│ AT-0002 │ Rahul Mehta                                  │ set up the staging environment               │ 2026-09-08                 │ done    │   2 │
│ AT-0011 │ Rahul Mehta                                  │ finish login screen                          │ 2026-09-09                 │ OVERDUE │   1 │
│ AT-0007 │ Karan Joshi                                  │ export last quarter invoices                 │ 2026-09-10                 │ done    │   2 │
│ AT-0001 │ Priya Nair                                   │ send the revised quote to Acme               │ 2026-09-11                 │ done    │   3 │
│ AT-0009 │ Priya Shah                                   │ draft the test plan for invoice rounding     │ 2026-09-11                 │ OVERDUE │   1 │
│ AT-0013 │ Karan Joshi                                  │ send the vendor invoice list                 │ 2026-09-11                 │ OVERDUE │   1 │
│ AT-0015 │ Lena Fischer                                 │ pull Acme's usage report for the last 6      │ 2026-09-11                 │ OVERDUE │   1 │
│         │                                              │ months                                       │                            │         │     │
│ AT-0016 │ Karan Joshi                                  │ confirm discount ceiling with the CFO        │ 2026-09-14                 │ OVERDUE │   1 │
│ AT-0004 │ Sam Okafor                                   │ confirm cloud budget with finance            │ 2026-09-18                 │ done    │   3 │
│ AT-0020 │ Priya Shah                                   │ write acceptance tests for the signup flow   │ 2026-09-18                 │ done    │   2 │
│ AT-0026 │ Meera Iyer                                   │ update the pipeline sheet                    │ 2026-09-18                 │ OVERDUE │   1 │
│ AT-0025 │ Lena Fischer                                 │ draft the case study outline                 │ 2026-09-21                 │ OVERDUE │   1 │
│ AT-0027 │ Priya (ambiguous: Priya Nair / Priya Shah)   │ sign off the cutover checklist               │ 2026-09-21                 │ OVERDUE │   1 │
│ AT-0029 │ Anita Desai                                  │ audit colour contrast on the dashboard       │ 2026-09-21                 │ OVERDUE │   1 │
│ AT-0028 │ Sam Okafor                                   │ run the dry-run migration on staging         │ 2026-09-22                 │ OVERDUE │   1 │
│ AT-0035 │ Sam Okafor                                   │ write the postmortem                         │ 2026-09-22                 │ OVERDUE │   1 │
│ AT-0024 │ Rahul Mehta                                  │ fix the pagination bug                       │ 2026-09-23                 │ OVERDUE │   2 │
│ AT-0030 │ Anita Desai                                  │ agree on the component API                   │ 2026-09-23                 │ OVERDUE │   1 │
│ AT-0031 │ Rahul Mehta                                  │ agree on the component API                   │ 2026-09-23                 │ OVERDUE │   1 │
│ AT-0023 │ Anita Desai                                  │ share updated wireframes                     │ 2026-09-24                 │ OVERDUE │   2 │
│ AT-0040 │ Rahul (ambiguous: Rahul Mehta / Rahul Verma) │ rebase the feature branch                    │ 2026-09-24                 │ OVERDUE │   1 │
│ AT-0019 │ Anita Desai                                  │ finalise the welcome-email copy              │ 2026-09-25                 │ done    │   3 │
│ AT-0032 │ Lena Fischer                                 │ collect user feedback on the prototype       │ 2026-09-25                 │ OVERDUE │   1 │
│ AT-0036 │ Rahul Verma                                  │ add idempotency keys to the payment call     │ 2026-09-25                 │ OVERDUE │   1 │
│ AT-0037 │ Priya Shah                                   │ add a regression test for double charge      │ 2026-09-25                 │ OVERDUE │   1 │
│ AT-0039 │ Meera Iyer                                   │ send Acme the procurement form               │ 2026-09-25                 │ done    │   2 │
│ AT-0021 │ Rahul Verma                                  │ estimate the SSO work                        │ 2026-09-28                 │ OVERDUE │   2 │
│ AT-0042 │ Priya Shah                                   │ triage the open bug list                     │ 2026-09-28                 │ OVERDUE │   1 │
│ AT-0017 │ Meera Iyer                                   │ book the renewal call with Acme's CTO        │ 2026-09-30                 │ done    │   3 │
│ AT-0044 │ Karan Joshi                                  │ send Acme the revised pricing sheet          │ 2026-10-01                 │ OVERDUE │   1 │
│ AT-0047 │ Priya Shah                                   │ run the invoice rounding tests               │ 2026-10-01                 │ OVERDUE │   1 │
│ AT-0059 │ Karan Joshi                                  │ circulate the offsite summary                │ 2026-10-01                 │ OVERDUE │   1 │
│ AT-0022 │ Lena Fischer                                 │ collect 5 customer quotes for the landing    │ 2026-10-02                 │ OVERDUE │   2 │
│         │                                              │ page                                         │                            │         │     │
│ AT-0043 │ Rahul Verma                                  │ fix the top three critical bugs              │ 2026-10-02                 │ OVERDUE │   1 │
│ AT-0046 │ Priya Nair                                   │ prepare the renewal one-pager                │ 2026-10-02                 │ OVERDUE │   2 │
│ AT-0056 │ Rahul (ambiguous: Rahul Mehta / Rahul Verma) │ prepare the architecture overview            │ 2026-10-02                 │ OVERDUE │   1 │
│ AT-0060 │ Karan Joshi                                  │ approve the Q4 cloud spend                   │ 2026-10-02                 │ done    │   2 │
│ AT-0061 │ Priya Nair                                   │ share the Q4 roadmap draft                   │ 2026-10-02                 │ OVERDUE │   1 │
│ AT-0051 │ Meera Iyer                                   │ finalise the Q4 sales targets                │ 2026-10-03                 │ OVERDUE │   1 │
│ AT-0048 │ Priya Nair                                   │ notify customers about the maintenance       │ 2026-10-05                 │ done    │   2 │
│         │                                              │ window                                       │                            │         │     │
│ AT-0052 │ Karan Joshi                                  │ validate targets against the budget          │ 2026-10-05                 │ OVERDUE │   1 │
│ AT-0063 │ Anita Desai                                  │ hand over final designs to dev               │ 2026-10-06                 │ OVERDUE │   1 │
│ AT-0057 │ unassigned (Everyone)                        │ submit their Q4 goals                        │ 2026-10-07                 │ OVERDUE │   1 │
│ AT-0062 │ Rahul Mehta                                  │ deploy the beta to staging                   │ 2026-10-07                 │ done    │   3 │
│ AT-0066 │ Meera Iyer                                   │ share the Q4 pipeline forecast               │ 2026-10-07                 │ OVERDUE │   1 │
│ AT-0073 │ Priya Nair                                   │ write the beta test checklist                │ 2026-10-08                 │ OVERDUE │   1 │
│ AT-0074 │ Rahul (ambiguous: Rahul Mehta / Rahul Verma) │ review Anita's PR                            │ 2026-10-08                 │ OVERDUE │   1 │
│ AT-0076 │ Priya (ambiguous: Priya Nair / Priya Shah)   │ circulate the go/no-go summary               │ 2026-10-08                 │ OVERDUE │   1 │
│ AT-0058 │ Anita Desai                                  │ Refresh the brand kit                        │ 2026-10-09                 │ OVERDUE │   1 │
│ AT-0065 │ Sam Okafor                                   │ cut cloud costs by 10% — proposal            │ 2026-10-09                 │ OVERDUE │   1 │
│ AT-0069 │ Lena Fischer                                 │ publish the customer quotes                  │ 2026-10-09                 │ OVERDUE │   1 │
│ AT-0077 │ Sam Okafor                                   │ confirm rollback plan                        │ 2026-10-09                 │ OVERDUE │   1 │
│ AT-0083 │ Lena Fischer                                 │ log the three new leads in CRM               │ 2026-10-10                 │ OVERDUE │   1 │
│ AT-0067 │ Karan Joshi                                  │ prepare the board finance slide              │ 2026-10-12                 │ OVERDUE │   1 │
│ AT-0079 │ Rahul Verma                                  │ patch the outdated express dependency        │ 2026-10-12                 │ OVERDUE │   1 │
│ AT-0068 │ Rahul Verma                                  │ start SSO spike                              │ 2026-10-13                 │ OVERDUE │   1 │
│ AT-0082 │ Meera Iyer                                   │ send the proposal to Orbit Labs              │ 2026-10-13                 │ OVERDUE │   1 │
│ AT-0071 │ Meera Iyer                                   │ demo the portal to Acme                      │ 2026-10-14                 │ OVERDUE │   1 │
│ AT-0086 │ Priya Shah                                   │ verify invoice totals for the first 50       │ 2026-10-14                 │ OVERDUE │   1 │
│         │                                              │ invoices                                     │                            │         │     │
│ AT-0053 │ Lena Fischer                                 │ run the customer survey                      │ 2026-10-15                 │ open    │   1 │
│ AT-0087 │ Karan Joshi                                  │ reconcile September ledger                   │ 2026-10-15                 │ open    │   1 │
│ AT-0092 │ Karan Joshi                                  │ send the final contract to legal             │ 2026-10-15                 │ open    │   1 │
│ AT-0078 │ Sam Okafor                                   │ enable MFA on all admin accounts             │ 2026-10-16                 │ open    │   1 │
│ AT-0089 │ Anita Desai                                  │ fix spacing issues flagged in review         │ 2026-10-16                 │ open    │   1 │
│ AT-0090 │ Priya Nair                                   │ collect beta feedback from Acme              │ 2026-10-20                 │ open    │   1 │
│ AT-0080 │ Priya Shah                                   │ document the incident response steps         │ 2026-10-23                 │ open    │   1 │
│ AT-0085 │ Sam Okafor                                   │ decommission the old billing DB              │ 2026-10-30                 │ open    │   1 │
│ AT-0006 │ Sam Okafor                                   │ share the VPN guide                          │ -                          │ open    │   1 │
│ AT-0010 │ Sam Okafor                                   │ snapshot the production DB                   │ ? (before cutover)         │ open    │   1 │
│ AT-0012 │ Meera Iyer                                   │ ask Acme for their procurement contact       │ -                          │ open    │   1 │
│ AT-0014 │ Priya Shah                                   │ set up the test data                         │ -                          │ open    │   1 │
│ AT-0018 │ unassigned (Someone)                         │ update the CRM notes                         │ -                          │ open    │   1 │
│ AT-0033 │ unassigned (Everyone)                        │ review the prototype                         │ ? (before the next review) │ open    │   1 │
│ AT-0034 │ unassigned (TBD)                             │ write the design-system changelog            │ -                          │ open    │   1 │
│ AT-0038 │ Karan Joshi                                  │ refund affected customers                    │ -                          │ open    │   1 │
│ AT-0041 │ Sam Okafor                                   │ rotate the staging credentials               │ -                          │ open    │   1 │
│ AT-0045 │ Lena Fischer                                 │ share the usage report with Meera            │ -                          │ open    │   1 │
│ AT-0049 │ Sam Okafor                                   │ schedule cutover                             │ ? (for Saturday 10 Oct)    │ open    │   1 │
│ AT-0050 │ Karan Joshi                                  │ freeze invoice edits                         │ ? (from 9 Oct)             │ open    │   2 │
│ AT-0054 │ Sam Okafor                                   │ propose the on-call rotation                 │ ? (by mid-October)         │ open    │   1 │
│ AT-0055 │ Priya (ambiguous: Priya Nair / Priya Shah)   │ own the hiring plan for the two QA roles     │ -                          │ open    │   1 │
│ AT-0064 │ unassigned (Team)                            │ decide on the launch date                    │ -                          │ open    │   1 │
│ AT-0070 │ Priya Shah                                   │ review the welcome email for accessibility   │ -                          │ open    │   1 │
│ AT-0072 │ Sam Okafor                                   │ set up uptime monitoring                     │ -                          │ open    │   1 │
│ AT-0075 │ Anita Desai                                  │ update the style guide                       │ -                          │ open    │   1 │
│ AT-0081 │ Karan Joshi                                  │ revoke access for the two ex-contractors     │ -                          │ done    │   1 │
│ AT-0084 │ Lena Fischer                                 │ update the Acme account notes                │ -                          │ done    │   1 │
│ AT-0088 │ Rahul Verma                                  │ write the migration runbook                  │ -                          │ open    │   1 │
│ AT-0091 │ Meera Iyer                                   │ follow up on the demo                        │ -                          │ open    │   1 │
│ AT-0093 │ Lena Fischer                                 │ schedule the quarterly business review       │ ? (for November)           │ open    │   1 │
└─────────┴──────────────────────────────────────────────┴──────────────────────────────────────────────┴────────────────────────────┴─────────┴─────┘
93 item(s) · today = 2026-10-15
[exit code: 0]
```

### --status open

```console
$ uv run actiontrack list --status open
┏━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━┳━━━━━┓
┃ ID      ┃ Owner                                        ┃ Task                                         ┃ Due                        ┃ Status  ┃ Src ┃
┡━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━╇━━━━━┩
│ AT-0003 │ Anita Desai                                  │ share first wireframes                       │ 2026-09-03                 │ OVERDUE │   1 │
│ AT-0005 │ Rahul Mehta                                  │ open the repo access request                 │ 2026-09-03                 │ OVERDUE │   1 │
│ AT-0008 │ Rahul Verma                                  │ review the schema mapping doc                │ 2026-09-07                 │ OVERDUE │   2 │
│ AT-0011 │ Rahul Mehta                                  │ finish login screen                          │ 2026-09-09                 │ OVERDUE │   1 │
│ AT-0009 │ Priya Shah                                   │ draft the test plan for invoice rounding     │ 2026-09-11                 │ OVERDUE │   1 │
│ AT-0013 │ Karan Joshi                                  │ send the vendor invoice list                 │ 2026-09-11                 │ OVERDUE │   1 │
│ AT-0015 │ Lena Fischer                                 │ pull Acme's usage report for the last 6      │ 2026-09-11                 │ OVERDUE │   1 │
│         │                                              │ months                                       │                            │         │     │
│ AT-0016 │ Karan Joshi                                  │ confirm discount ceiling with the CFO        │ 2026-09-14                 │ OVERDUE │   1 │
│ AT-0026 │ Meera Iyer                                   │ update the pipeline sheet                    │ 2026-09-18                 │ OVERDUE │   1 │
│ AT-0025 │ Lena Fischer                                 │ draft the case study outline                 │ 2026-09-21                 │ OVERDUE │   1 │
│ AT-0027 │ Priya (ambiguous: Priya Nair / Priya Shah)   │ sign off the cutover checklist               │ 2026-09-21                 │ OVERDUE │   1 │
│ AT-0029 │ Anita Desai                                  │ audit colour contrast on the dashboard       │ 2026-09-21                 │ OVERDUE │   1 │
│ AT-0028 │ Sam Okafor                                   │ run the dry-run migration on staging         │ 2026-09-22                 │ OVERDUE │   1 │
│ AT-0035 │ Sam Okafor                                   │ write the postmortem                         │ 2026-09-22                 │ OVERDUE │   1 │
│ AT-0024 │ Rahul Mehta                                  │ fix the pagination bug                       │ 2026-09-23                 │ OVERDUE │   2 │
│ AT-0030 │ Anita Desai                                  │ agree on the component API                   │ 2026-09-23                 │ OVERDUE │   1 │
│ AT-0031 │ Rahul Mehta                                  │ agree on the component API                   │ 2026-09-23                 │ OVERDUE │   1 │
│ AT-0023 │ Anita Desai                                  │ share updated wireframes                     │ 2026-09-24                 │ OVERDUE │   2 │
│ AT-0040 │ Rahul (ambiguous: Rahul Mehta / Rahul Verma) │ rebase the feature branch                    │ 2026-09-24                 │ OVERDUE │   1 │
│ AT-0032 │ Lena Fischer                                 │ collect user feedback on the prototype       │ 2026-09-25                 │ OVERDUE │   1 │
│ AT-0036 │ Rahul Verma                                  │ add idempotency keys to the payment call     │ 2026-09-25                 │ OVERDUE │   1 │
│ AT-0037 │ Priya Shah                                   │ add a regression test for double charge      │ 2026-09-25                 │ OVERDUE │   1 │
│ AT-0021 │ Rahul Verma                                  │ estimate the SSO work                        │ 2026-09-28                 │ OVERDUE │   2 │
│ AT-0042 │ Priya Shah                                   │ triage the open bug list                     │ 2026-09-28                 │ OVERDUE │   1 │
│ AT-0044 │ Karan Joshi                                  │ send Acme the revised pricing sheet          │ 2026-10-01                 │ OVERDUE │   1 │
│ AT-0047 │ Priya Shah                                   │ run the invoice rounding tests               │ 2026-10-01                 │ OVERDUE │   1 │
│ AT-0059 │ Karan Joshi                                  │ circulate the offsite summary                │ 2026-10-01                 │ OVERDUE │   1 │
│ AT-0022 │ Lena Fischer                                 │ collect 5 customer quotes for the landing    │ 2026-10-02                 │ OVERDUE │   2 │
│         │                                              │ page                                         │                            │         │     │
│ AT-0043 │ Rahul Verma                                  │ fix the top three critical bugs              │ 2026-10-02                 │ OVERDUE │   1 │
│ AT-0046 │ Priya Nair                                   │ prepare the renewal one-pager                │ 2026-10-02                 │ OVERDUE │   2 │
│ AT-0056 │ Rahul (ambiguous: Rahul Mehta / Rahul Verma) │ prepare the architecture overview            │ 2026-10-02                 │ OVERDUE │   1 │
│ AT-0061 │ Priya Nair                                   │ share the Q4 roadmap draft                   │ 2026-10-02                 │ OVERDUE │   1 │
│ AT-0051 │ Meera Iyer                                   │ finalise the Q4 sales targets                │ 2026-10-03                 │ OVERDUE │   1 │
│ AT-0052 │ Karan Joshi                                  │ validate targets against the budget          │ 2026-10-05                 │ OVERDUE │   1 │
│ AT-0063 │ Anita Desai                                  │ hand over final designs to dev               │ 2026-10-06                 │ OVERDUE │   1 │
│ AT-0057 │ unassigned (Everyone)                        │ submit their Q4 goals                        │ 2026-10-07                 │ OVERDUE │   1 │
│ AT-0066 │ Meera Iyer                                   │ share the Q4 pipeline forecast               │ 2026-10-07                 │ OVERDUE │   1 │
│ AT-0073 │ Priya Nair                                   │ write the beta test checklist                │ 2026-10-08                 │ OVERDUE │   1 │
│ AT-0074 │ Rahul (ambiguous: Rahul Mehta / Rahul Verma) │ review Anita's PR                            │ 2026-10-08                 │ OVERDUE │   1 │
│ AT-0076 │ Priya (ambiguous: Priya Nair / Priya Shah)   │ circulate the go/no-go summary               │ 2026-10-08                 │ OVERDUE │   1 │
│ AT-0058 │ Anita Desai                                  │ Refresh the brand kit                        │ 2026-10-09                 │ OVERDUE │   1 │
│ AT-0065 │ Sam Okafor                                   │ cut cloud costs by 10% — proposal            │ 2026-10-09                 │ OVERDUE │   1 │
│ AT-0069 │ Lena Fischer                                 │ publish the customer quotes                  │ 2026-10-09                 │ OVERDUE │   1 │
│ AT-0077 │ Sam Okafor                                   │ confirm rollback plan                        │ 2026-10-09                 │ OVERDUE │   1 │
│ AT-0083 │ Lena Fischer                                 │ log the three new leads in CRM               │ 2026-10-10                 │ OVERDUE │   1 │
│ AT-0067 │ Karan Joshi                                  │ prepare the board finance slide              │ 2026-10-12                 │ OVERDUE │   1 │
│ AT-0079 │ Rahul Verma                                  │ patch the outdated express dependency        │ 2026-10-12                 │ OVERDUE │   1 │
│ AT-0068 │ Rahul Verma                                  │ start SSO spike                              │ 2026-10-13                 │ OVERDUE │   1 │
│ AT-0082 │ Meera Iyer                                   │ send the proposal to Orbit Labs              │ 2026-10-13                 │ OVERDUE │   1 │
│ AT-0071 │ Meera Iyer                                   │ demo the portal to Acme                      │ 2026-10-14                 │ OVERDUE │   1 │
│ AT-0086 │ Priya Shah                                   │ verify invoice totals for the first 50       │ 2026-10-14                 │ OVERDUE │   1 │
│         │                                              │ invoices                                     │                            │         │     │
│ AT-0053 │ Lena Fischer                                 │ run the customer survey                      │ 2026-10-15                 │ open    │   1 │
│ AT-0087 │ Karan Joshi                                  │ reconcile September ledger                   │ 2026-10-15                 │ open    │   1 │
│ AT-0092 │ Karan Joshi                                  │ send the final contract to legal             │ 2026-10-15                 │ open    │   1 │
│ AT-0078 │ Sam Okafor                                   │ enable MFA on all admin accounts             │ 2026-10-16                 │ open    │   1 │
│ AT-0089 │ Anita Desai                                  │ fix spacing issues flagged in review         │ 2026-10-16                 │ open    │   1 │
│ AT-0090 │ Priya Nair                                   │ collect beta feedback from Acme              │ 2026-10-20                 │ open    │   1 │
│ AT-0080 │ Priya Shah                                   │ document the incident response steps         │ 2026-10-23                 │ open    │   1 │
│ AT-0085 │ Sam Okafor                                   │ decommission the old billing DB              │ 2026-10-30                 │ open    │   1 │
│ AT-0006 │ Sam Okafor                                   │ share the VPN guide                          │ -                          │ open    │   1 │
│ AT-0010 │ Sam Okafor                                   │ snapshot the production DB                   │ ? (before cutover)         │ open    │   1 │
│ AT-0012 │ Meera Iyer                                   │ ask Acme for their procurement contact       │ -                          │ open    │   1 │
│ AT-0014 │ Priya Shah                                   │ set up the test data                         │ -                          │ open    │   1 │
│ AT-0018 │ unassigned (Someone)                         │ update the CRM notes                         │ -                          │ open    │   1 │
│ AT-0033 │ unassigned (Everyone)                        │ review the prototype                         │ ? (before the next review) │ open    │   1 │
│ AT-0034 │ unassigned (TBD)                             │ write the design-system changelog            │ -                          │ open    │   1 │
│ AT-0038 │ Karan Joshi                                  │ refund affected customers                    │ -                          │ open    │   1 │
│ AT-0041 │ Sam Okafor                                   │ rotate the staging credentials               │ -                          │ open    │   1 │
│ AT-0045 │ Lena Fischer                                 │ share the usage report with Meera            │ -                          │ open    │   1 │
│ AT-0049 │ Sam Okafor                                   │ schedule cutover                             │ ? (for Saturday 10 Oct)    │ open    │   1 │
│ AT-0050 │ Karan Joshi                                  │ freeze invoice edits                         │ ? (from 9 Oct)             │ open    │   2 │
│ AT-0054 │ Sam Okafor                                   │ propose the on-call rotation                 │ ? (by mid-October)         │ open    │   1 │
│ AT-0055 │ Priya (ambiguous: Priya Nair / Priya Shah)   │ own the hiring plan for the two QA roles     │ -                          │ open    │   1 │
│ AT-0064 │ unassigned (Team)                            │ decide on the launch date                    │ -                          │ open    │   1 │
│ AT-0070 │ Priya Shah                                   │ review the welcome email for accessibility   │ -                          │ open    │   1 │
│ AT-0072 │ Sam Okafor                                   │ set up uptime monitoring                     │ -                          │ open    │   1 │
│ AT-0075 │ Anita Desai                                  │ update the style guide                       │ -                          │ open    │   1 │
│ AT-0088 │ Rahul Verma                                  │ write the migration runbook                  │ -                          │ open    │   1 │
│ AT-0091 │ Meera Iyer                                   │ follow up on the demo                        │ -                          │ open    │   1 │
│ AT-0093 │ Lena Fischer                                 │ schedule the quarterly business review       │ ? (for November)           │ open    │   1 │
└─────────┴──────────────────────────────────────────────┴──────────────────────────────────────────────┴────────────────────────────┴─────────┴─────┘
80 item(s) · today = 2026-10-15
[exit code: 0]
```

### --status done

```console
$ uv run actiontrack list --status done
┏━━━━━━━━━┳━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━┳━━━━━━━━┳━━━━━┓
┃ ID      ┃ Owner        ┃ Task                                          ┃ Due        ┃ Status ┃ Src ┃
┡━━━━━━━━━╇━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━╇━━━━━━━━╇━━━━━┩
│ AT-0002 │ Rahul Mehta  │ set up the staging environment                │ 2026-09-08 │ done   │   2 │
│ AT-0007 │ Karan Joshi  │ export last quarter invoices                  │ 2026-09-10 │ done   │   2 │
│ AT-0001 │ Priya Nair   │ send the revised quote to Acme                │ 2026-09-11 │ done   │   3 │
│ AT-0004 │ Sam Okafor   │ confirm cloud budget with finance             │ 2026-09-18 │ done   │   3 │
│ AT-0020 │ Priya Shah   │ write acceptance tests for the signup flow    │ 2026-09-18 │ done   │   2 │
│ AT-0019 │ Anita Desai  │ finalise the welcome-email copy               │ 2026-09-25 │ done   │   3 │
│ AT-0039 │ Meera Iyer   │ send Acme the procurement form                │ 2026-09-25 │ done   │   2 │
│ AT-0017 │ Meera Iyer   │ book the renewal call with Acme's CTO         │ 2026-09-30 │ done   │   3 │
│ AT-0060 │ Karan Joshi  │ approve the Q4 cloud spend                    │ 2026-10-02 │ done   │   2 │
│ AT-0048 │ Priya Nair   │ notify customers about the maintenance window │ 2026-10-05 │ done   │   2 │
│ AT-0062 │ Rahul Mehta  │ deploy the beta to staging                    │ 2026-10-07 │ done   │   3 │
│ AT-0081 │ Karan Joshi  │ revoke access for the two ex-contractors      │ -          │ done   │   1 │
│ AT-0084 │ Lena Fischer │ update the Acme account notes                 │ -          │ done   │   1 │
└─────────┴──────────────┴───────────────────────────────────────────────┴────────────┴────────┴─────┘
13 item(s) · today = 2026-10-15
[exit code: 0]
```

### --status overdue

```console
$ uv run actiontrack list --status overdue
┏━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━┳━━━━━━━━━┳━━━━━┓
┃ ID      ┃ Owner                                        ┃ Task                                            ┃ Due        ┃ Status  ┃ Src ┃
┡━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━╇━━━━━━━━━╇━━━━━┩
│ AT-0003 │ Anita Desai                                  │ share first wireframes                          │ 2026-09-03 │ OVERDUE │   1 │
│ AT-0005 │ Rahul Mehta                                  │ open the repo access request                    │ 2026-09-03 │ OVERDUE │   1 │
│ AT-0008 │ Rahul Verma                                  │ review the schema mapping doc                   │ 2026-09-07 │ OVERDUE │   2 │
│ AT-0011 │ Rahul Mehta                                  │ finish login screen                             │ 2026-09-09 │ OVERDUE │   1 │
│ AT-0009 │ Priya Shah                                   │ draft the test plan for invoice rounding        │ 2026-09-11 │ OVERDUE │   1 │
│ AT-0013 │ Karan Joshi                                  │ send the vendor invoice list                    │ 2026-09-11 │ OVERDUE │   1 │
│ AT-0015 │ Lena Fischer                                 │ pull Acme's usage report for the last 6 months  │ 2026-09-11 │ OVERDUE │   1 │
│ AT-0016 │ Karan Joshi                                  │ confirm discount ceiling with the CFO           │ 2026-09-14 │ OVERDUE │   1 │
│ AT-0026 │ Meera Iyer                                   │ update the pipeline sheet                       │ 2026-09-18 │ OVERDUE │   1 │
│ AT-0025 │ Lena Fischer                                 │ draft the case study outline                    │ 2026-09-21 │ OVERDUE │   1 │
│ AT-0027 │ Priya (ambiguous: Priya Nair / Priya Shah)   │ sign off the cutover checklist                  │ 2026-09-21 │ OVERDUE │   1 │
│ AT-0029 │ Anita Desai                                  │ audit colour contrast on the dashboard          │ 2026-09-21 │ OVERDUE │   1 │
│ AT-0028 │ Sam Okafor                                   │ run the dry-run migration on staging            │ 2026-09-22 │ OVERDUE │   1 │
│ AT-0035 │ Sam Okafor                                   │ write the postmortem                            │ 2026-09-22 │ OVERDUE │   1 │
│ AT-0024 │ Rahul Mehta                                  │ fix the pagination bug                          │ 2026-09-23 │ OVERDUE │   2 │
│ AT-0030 │ Anita Desai                                  │ agree on the component API                      │ 2026-09-23 │ OVERDUE │   1 │
│ AT-0031 │ Rahul Mehta                                  │ agree on the component API                      │ 2026-09-23 │ OVERDUE │   1 │
│ AT-0023 │ Anita Desai                                  │ share updated wireframes                        │ 2026-09-24 │ OVERDUE │   2 │
│ AT-0040 │ Rahul (ambiguous: Rahul Mehta / Rahul Verma) │ rebase the feature branch                       │ 2026-09-24 │ OVERDUE │   1 │
│ AT-0032 │ Lena Fischer                                 │ collect user feedback on the prototype          │ 2026-09-25 │ OVERDUE │   1 │
│ AT-0036 │ Rahul Verma                                  │ add idempotency keys to the payment call        │ 2026-09-25 │ OVERDUE │   1 │
│ AT-0037 │ Priya Shah                                   │ add a regression test for double charge         │ 2026-09-25 │ OVERDUE │   1 │
│ AT-0021 │ Rahul Verma                                  │ estimate the SSO work                           │ 2026-09-28 │ OVERDUE │   2 │
│ AT-0042 │ Priya Shah                                   │ triage the open bug list                        │ 2026-09-28 │ OVERDUE │   1 │
│ AT-0044 │ Karan Joshi                                  │ send Acme the revised pricing sheet             │ 2026-10-01 │ OVERDUE │   1 │
│ AT-0047 │ Priya Shah                                   │ run the invoice rounding tests                  │ 2026-10-01 │ OVERDUE │   1 │
│ AT-0059 │ Karan Joshi                                  │ circulate the offsite summary                   │ 2026-10-01 │ OVERDUE │   1 │
│ AT-0022 │ Lena Fischer                                 │ collect 5 customer quotes for the landing page  │ 2026-10-02 │ OVERDUE │   2 │
│ AT-0043 │ Rahul Verma                                  │ fix the top three critical bugs                 │ 2026-10-02 │ OVERDUE │   1 │
│ AT-0046 │ Priya Nair                                   │ prepare the renewal one-pager                   │ 2026-10-02 │ OVERDUE │   2 │
│ AT-0056 │ Rahul (ambiguous: Rahul Mehta / Rahul Verma) │ prepare the architecture overview               │ 2026-10-02 │ OVERDUE │   1 │
│ AT-0061 │ Priya Nair                                   │ share the Q4 roadmap draft                      │ 2026-10-02 │ OVERDUE │   1 │
│ AT-0051 │ Meera Iyer                                   │ finalise the Q4 sales targets                   │ 2026-10-03 │ OVERDUE │   1 │
│ AT-0052 │ Karan Joshi                                  │ validate targets against the budget             │ 2026-10-05 │ OVERDUE │   1 │
│ AT-0063 │ Anita Desai                                  │ hand over final designs to dev                  │ 2026-10-06 │ OVERDUE │   1 │
│ AT-0057 │ unassigned (Everyone)                        │ submit their Q4 goals                           │ 2026-10-07 │ OVERDUE │   1 │
│ AT-0066 │ Meera Iyer                                   │ share the Q4 pipeline forecast                  │ 2026-10-07 │ OVERDUE │   1 │
│ AT-0073 │ Priya Nair                                   │ write the beta test checklist                   │ 2026-10-08 │ OVERDUE │   1 │
│ AT-0074 │ Rahul (ambiguous: Rahul Mehta / Rahul Verma) │ review Anita's PR                               │ 2026-10-08 │ OVERDUE │   1 │
│ AT-0076 │ Priya (ambiguous: Priya Nair / Priya Shah)   │ circulate the go/no-go summary                  │ 2026-10-08 │ OVERDUE │   1 │
│ AT-0058 │ Anita Desai                                  │ Refresh the brand kit                           │ 2026-10-09 │ OVERDUE │   1 │
│ AT-0065 │ Sam Okafor                                   │ cut cloud costs by 10% — proposal               │ 2026-10-09 │ OVERDUE │   1 │
│ AT-0069 │ Lena Fischer                                 │ publish the customer quotes                     │ 2026-10-09 │ OVERDUE │   1 │
│ AT-0077 │ Sam Okafor                                   │ confirm rollback plan                           │ 2026-10-09 │ OVERDUE │   1 │
│ AT-0083 │ Lena Fischer                                 │ log the three new leads in CRM                  │ 2026-10-10 │ OVERDUE │   1 │
│ AT-0067 │ Karan Joshi                                  │ prepare the board finance slide                 │ 2026-10-12 │ OVERDUE │   1 │
│ AT-0079 │ Rahul Verma                                  │ patch the outdated express dependency           │ 2026-10-12 │ OVERDUE │   1 │
│ AT-0068 │ Rahul Verma                                  │ start SSO spike                                 │ 2026-10-13 │ OVERDUE │   1 │
│ AT-0082 │ Meera Iyer                                   │ send the proposal to Orbit Labs                 │ 2026-10-13 │ OVERDUE │   1 │
│ AT-0071 │ Meera Iyer                                   │ demo the portal to Acme                         │ 2026-10-14 │ OVERDUE │   1 │
│ AT-0086 │ Priya Shah                                   │ verify invoice totals for the first 50 invoices │ 2026-10-14 │ OVERDUE │   1 │
└─────────┴──────────────────────────────────────────────┴─────────────────────────────────────────────────┴────────────┴─────────┴─────┘
51 item(s) · today = 2026-10-15
[exit code: 0]
```

### --owner (full name)

```console
$ uv run actiontrack list --owner Priya Nair
┏━━━━━━━━━┳━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━┳━━━━━━━━━┳━━━━━┓
┃ ID      ┃ Owner      ┃ Task                                          ┃ Due        ┃ Status  ┃ Src ┃
┡━━━━━━━━━╇━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━╇━━━━━━━━━╇━━━━━┩
│ AT-0001 │ Priya Nair │ send the revised quote to Acme                │ 2026-09-11 │ done    │   3 │
│ AT-0046 │ Priya Nair │ prepare the renewal one-pager                 │ 2026-10-02 │ OVERDUE │   2 │
│ AT-0061 │ Priya Nair │ share the Q4 roadmap draft                    │ 2026-10-02 │ OVERDUE │   1 │
│ AT-0048 │ Priya Nair │ notify customers about the maintenance window │ 2026-10-05 │ done    │   2 │
│ AT-0073 │ Priya Nair │ write the beta test checklist                 │ 2026-10-08 │ OVERDUE │   1 │
│ AT-0090 │ Priya Nair │ collect beta feedback from Acme               │ 2026-10-20 │ open    │   1 │
└─────────┴────────────┴───────────────────────────────────────────────┴────────────┴─────────┴─────┘
6 item(s) · today = 2026-10-15
Note: 3 ambiguous item(s) may also belong to Priya Nair: AT-0027, AT-0055, AT-0076 (not assigned; see `actiontrack show <id>`).
[exit code: 0]
```

### --owner with last initial

```console
$ uv run actiontrack list --owner Priya S.
┏━━━━━━━━━┳━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━┳━━━━━━━━━┳━━━━━┓
┃ ID      ┃ Owner      ┃ Task                                            ┃ Due        ┃ Status  ┃ Src ┃
┡━━━━━━━━━╇━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━╇━━━━━━━━━╇━━━━━┩
│ AT-0009 │ Priya Shah │ draft the test plan for invoice rounding        │ 2026-09-11 │ OVERDUE │   1 │
│ AT-0020 │ Priya Shah │ write acceptance tests for the signup flow      │ 2026-09-18 │ done    │   2 │
│ AT-0037 │ Priya Shah │ add a regression test for double charge         │ 2026-09-25 │ OVERDUE │   1 │
│ AT-0042 │ Priya Shah │ triage the open bug list                        │ 2026-09-28 │ OVERDUE │   1 │
│ AT-0047 │ Priya Shah │ run the invoice rounding tests                  │ 2026-10-01 │ OVERDUE │   1 │
│ AT-0086 │ Priya Shah │ verify invoice totals for the first 50 invoices │ 2026-10-14 │ OVERDUE │   1 │
│ AT-0080 │ Priya Shah │ document the incident response steps            │ 2026-10-23 │ open    │   1 │
│ AT-0014 │ Priya Shah │ set up the test data                            │ -          │ open    │   1 │
│ AT-0070 │ Priya Shah │ review the welcome email for accessibility      │ -          │ open    │   1 │
└─────────┴────────────┴─────────────────────────────────────────────────┴────────────┴─────────┴─────┘
9 item(s) · today = 2026-10-15
Note: 3 ambiguous item(s) may also belong to Priya Shah: AT-0027, AT-0055, AT-0076 (not assigned; see `actiontrack show <id>`).
[exit code: 0]
```

### --owner ambiguous first name → exit 3 with candidates

```console
$ uv run actiontrack list --owner Priya
Error: "Priya" is ambiguous: Priya Nair, Priya Shah. Use the full name, e.g. "Priya Nair".
[exit code: 3]
```

### --owner unknown name → exit 4

```console
$ uv run actiontrack list --owner Bob
Error: No known person matches "Bob". Check the spelling, or add them to people.yaml.
[exit code: 4]
```

### --owner unassigned

```console
$ uv run actiontrack list --owner unassigned
┏━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━┳━━━━━┓
┃ ID      ┃ Owner                 ┃ Task                              ┃ Due                        ┃ Status  ┃ Src ┃
┡━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━╇━━━━━┩
│ AT-0057 │ unassigned (Everyone) │ submit their Q4 goals             │ 2026-10-07                 │ OVERDUE │   1 │
│ AT-0018 │ unassigned (Someone)  │ update the CRM notes              │ -                          │ open    │   1 │
│ AT-0033 │ unassigned (Everyone) │ review the prototype              │ ? (before the next review) │ open    │   1 │
│ AT-0034 │ unassigned (TBD)      │ write the design-system changelog │ -                          │ open    │   1 │
│ AT-0064 │ unassigned (Team)     │ decide on the launch date         │ -                          │ open    │   1 │
└─────────┴───────────────────────┴───────────────────────────────────┴────────────────────────────┴─────────┴─────┘
5 item(s) · today = 2026-10-15
[exit code: 0]
```

### --owner ambiguous

```console
$ uv run actiontrack list --owner ambiguous
┏━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━┳━━━━━━━━━┳━━━━━┓
┃ ID      ┃ Owner                                        ┃ Task                                     ┃ Due        ┃ Status  ┃ Src ┃
┡━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━╇━━━━━━━━━╇━━━━━┩
│ AT-0027 │ Priya (ambiguous: Priya Nair / Priya Shah)   │ sign off the cutover checklist           │ 2026-09-21 │ OVERDUE │   1 │
│ AT-0040 │ Rahul (ambiguous: Rahul Mehta / Rahul Verma) │ rebase the feature branch                │ 2026-09-24 │ OVERDUE │   1 │
│ AT-0056 │ Rahul (ambiguous: Rahul Mehta / Rahul Verma) │ prepare the architecture overview        │ 2026-10-02 │ OVERDUE │   1 │
│ AT-0074 │ Rahul (ambiguous: Rahul Mehta / Rahul Verma) │ review Anita's PR                        │ 2026-10-08 │ OVERDUE │   1 │
│ AT-0076 │ Priya (ambiguous: Priya Nair / Priya Shah)   │ circulate the go/no-go summary           │ 2026-10-08 │ OVERDUE │   1 │
│ AT-0055 │ Priya (ambiguous: Priya Nair / Priya Shah)   │ own the hiring plan for the two QA roles │ -          │ open    │   1 │
└─────────┴──────────────────────────────────────────────┴──────────────────────────────────────────┴────────────┴─────────┴─────┘
6 item(s) · today = 2026-10-15
[exit code: 0]
```

### --due-before

```console
$ uv run actiontrack list --due-before 2026-09-15
┏━━━━━━━━━┳━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━┳━━━━━━━━━┳━━━━━┓
┃ ID      ┃ Owner        ┃ Task                                           ┃ Due        ┃ Status  ┃ Src ┃
┡━━━━━━━━━╇━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━╇━━━━━━━━━╇━━━━━┩
│ AT-0003 │ Anita Desai  │ share first wireframes                         │ 2026-09-03 │ OVERDUE │   1 │
│ AT-0005 │ Rahul Mehta  │ open the repo access request                   │ 2026-09-03 │ OVERDUE │   1 │
│ AT-0008 │ Rahul Verma  │ review the schema mapping doc                  │ 2026-09-07 │ OVERDUE │   2 │
│ AT-0002 │ Rahul Mehta  │ set up the staging environment                 │ 2026-09-08 │ done    │   2 │
│ AT-0011 │ Rahul Mehta  │ finish login screen                            │ 2026-09-09 │ OVERDUE │   1 │
│ AT-0007 │ Karan Joshi  │ export last quarter invoices                   │ 2026-09-10 │ done    │   2 │
│ AT-0001 │ Priya Nair   │ send the revised quote to Acme                 │ 2026-09-11 │ done    │   3 │
│ AT-0009 │ Priya Shah   │ draft the test plan for invoice rounding       │ 2026-09-11 │ OVERDUE │   1 │
│ AT-0013 │ Karan Joshi  │ send the vendor invoice list                   │ 2026-09-11 │ OVERDUE │   1 │
│ AT-0015 │ Lena Fischer │ pull Acme's usage report for the last 6 months │ 2026-09-11 │ OVERDUE │   1 │
│ AT-0016 │ Karan Joshi  │ confirm discount ceiling with the CFO          │ 2026-09-14 │ OVERDUE │   1 │
└─────────┴──────────────┴────────────────────────────────────────────────┴────────────┴─────────┴─────┘
11 item(s) · today = 2026-10-15
[exit code: 0]
```

### --owner + --status overdue

```console
$ uv run actiontrack list --owner Rahul Verma --status overdue
┏━━━━━━━━━┳━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━┳━━━━━━━━━┳━━━━━┓
┃ ID      ┃ Owner       ┃ Task                                     ┃ Due        ┃ Status  ┃ Src ┃
┡━━━━━━━━━╇━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━╇━━━━━━━━━╇━━━━━┩
│ AT-0008 │ Rahul Verma │ review the schema mapping doc            │ 2026-09-07 │ OVERDUE │   2 │
│ AT-0036 │ Rahul Verma │ add idempotency keys to the payment call │ 2026-09-25 │ OVERDUE │   1 │
│ AT-0021 │ Rahul Verma │ estimate the SSO work                    │ 2026-09-28 │ OVERDUE │   2 │
│ AT-0043 │ Rahul Verma │ fix the top three critical bugs          │ 2026-10-02 │ OVERDUE │   1 │
│ AT-0079 │ Rahul Verma │ patch the outdated express dependency    │ 2026-10-12 │ OVERDUE │   1 │
│ AT-0068 │ Rahul Verma │ start SSO spike                          │ 2026-10-13 │ OVERDUE │   1 │
└─────────┴─────────────┴──────────────────────────────────────────┴────────────┴─────────┴─────┘
6 item(s) · today = 2026-10-15
Note: 3 ambiguous item(s) may also belong to Rahul Verma: AT-0040, AT-0056, AT-0074 (not assigned; see `actiontrack show <id>`).
[exit code: 0]
```

### --status open + --due-before

```console
$ uv run actiontrack list --status open --due-before 2026-09-20
┏━━━━━━━━━┳━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━┳━━━━━━━━━┳━━━━━┓
┃ ID      ┃ Owner        ┃ Task                                           ┃ Due        ┃ Status  ┃ Src ┃
┡━━━━━━━━━╇━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━╇━━━━━━━━━╇━━━━━┩
│ AT-0003 │ Anita Desai  │ share first wireframes                         │ 2026-09-03 │ OVERDUE │   1 │
│ AT-0005 │ Rahul Mehta  │ open the repo access request                   │ 2026-09-03 │ OVERDUE │   1 │
│ AT-0008 │ Rahul Verma  │ review the schema mapping doc                  │ 2026-09-07 │ OVERDUE │   2 │
│ AT-0011 │ Rahul Mehta  │ finish login screen                            │ 2026-09-09 │ OVERDUE │   1 │
│ AT-0009 │ Priya Shah   │ draft the test plan for invoice rounding       │ 2026-09-11 │ OVERDUE │   1 │
│ AT-0013 │ Karan Joshi  │ send the vendor invoice list                   │ 2026-09-11 │ OVERDUE │   1 │
│ AT-0015 │ Lena Fischer │ pull Acme's usage report for the last 6 months │ 2026-09-11 │ OVERDUE │   1 │
│ AT-0016 │ Karan Joshi  │ confirm discount ceiling with the CFO          │ 2026-09-14 │ OVERDUE │   1 │
│ AT-0026 │ Meera Iyer   │ update the pipeline sheet                      │ 2026-09-18 │ OVERDUE │   1 │
└─────────┴──────────────┴────────────────────────────────────────────────┴────────────┴─────────┴─────┘
9 item(s) · today = 2026-10-15
[exit code: 0]
```

### --owner + --status + --due-before

```console
$ uv run actiontrack list --owner Karan Joshi --status open --due-before 2026-10-13
┏━━━━━━━━━┳━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━┳━━━━━━━━━┳━━━━━┓
┃ ID      ┃ Owner       ┃ Task                                  ┃ Due        ┃ Status  ┃ Src ┃
┡━━━━━━━━━╇━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━╇━━━━━━━━━╇━━━━━┩
│ AT-0013 │ Karan Joshi │ send the vendor invoice list          │ 2026-09-11 │ OVERDUE │   1 │
│ AT-0016 │ Karan Joshi │ confirm discount ceiling with the CFO │ 2026-09-14 │ OVERDUE │   1 │
│ AT-0044 │ Karan Joshi │ send Acme the revised pricing sheet   │ 2026-10-01 │ OVERDUE │   1 │
│ AT-0059 │ Karan Joshi │ circulate the offsite summary         │ 2026-10-01 │ OVERDUE │   1 │
│ AT-0052 │ Karan Joshi │ validate targets against the budget   │ 2026-10-05 │ OVERDUE │   1 │
│ AT-0067 │ Karan Joshi │ prepare the board finance slide       │ 2026-10-12 │ OVERDUE │   1 │
└─────────┴─────────────┴───────────────────────────────────────┴────────────┴─────────┴─────┘
6 item(s) · today = 2026-10-15
[exit code: 0]
```

### --json (first item, via jq)

```console
$ bash -c uv run actiontrack list --json --owner 'Meera Iyer' --status open | jq '.[0]'
{
  "id": "AT-0026",
  "fingerprint": "70bfc819362af662",
  "group_id": null,
  "owner_raw": "Meera",
  "owner": "Meera Iyer",
  "owner_email": null,
  "owner_status": "resolved",
  "owner_candidates": [],
  "collaborators": [],
  "task": "update the pipeline sheet",
  "due_raw": "by Friday",
  "due_date": "2026-09-18",
  "due_status": "resolved",
  "status": "open",
  "source_files": [
    {
      "file": "2026-09-16-standup.md",
      "meeting_date": "2026-09-16",
      "line": 12,
      "raw_line": "- [ ] Meera to update the pipeline sheet by Friday",
      "checked": false
    }
  ],
  "first_seen": "2026-09-16",
  "last_seen": "2026-09-16",
  "completed_at": null,
  "completed_by": null,
  "overdue": true
}
[exit code: 0]
```

## 3. done / reopen / show
### Mark an item done

```console
$ uv run actiontrack done AT-0003
AT-0003 marked done: share first wireframes
[exit code: 0]
```

### done again is a no-op

```console
$ uv run actiontrack done AT-0003
AT-0003 is already done (completed 2026-10-15); nothing changed.
[exit code: 0]
```

### Unknown id → exit 4

```console
$ uv run actiontrack done AT-9999
Error: No item with id 'AT-9999'. Run `actiontrack list` to see ids.
[exit code: 4]
```

### show: full detail with all sources (file:line) and audit log

```console
$ uv run actiontrack show AT-0003
╭─────────────────────────────────────────────────────────────────────────────╮
│ AT-0003  share first wireframes                                             │
│ Owner: Anita Desai [resolved] · written as 'Anita' · email -                │
│ Due: 2026-09-03 [resolved] · phrase 'by Thursday'                           │
│ Status: done · completed 2026-10-15 by cli                                  │
│ First seen 2026-09-01 · last seen 2026-09-01 · fingerprint acdeccaa8a2bcba7 │
╰─────────────────────────────────────────────────────────────────────────────╯
Sources (1)                                                                                                         
┏━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┓
┃ Meeting    ┃ File:Line                             ┃ Checked ┃ Line                                              ┃
┡━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┩
│ 2026-09-01 │ 2026-09-01-quote-portal-kickoff.md:11 │         │ - [ ] Anita to share first wireframes by Thursday │
└────────────┴───────────────────────────────────────┴─────────┴───────────────────────────────────────────────────┘
Audit log                                                                      
┏━━━━━━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━┳━━━━━━━━┳━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━┓
┃ When (UTC)                ┃ Actor ┃ Action ┃ Status      ┃ Detail           ┃
┡━━━━━━━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━╇━━━━━━━━╇━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━┩
│ 2026-12-01T12:33:40+00:00 │ cli   │ done   │ open → done │ actiontrack done │
└───────────────────────────┴───────┴────────┴─────────────┴──────────────────┘
[exit code: 0]
```

### reopen undoes the mistaken done

```console
$ uv run actiontrack reopen AT-0003
AT-0003 reopened: share first wireframes
[exit code: 0]
```

### show: a 3-source item completed by a later note

```console
$ uv run actiontrack show AT-0001
╭─────────────────────────────────────────────────────────────────────────────╮
│ AT-0001  send the revised quote to Acme                                     │
│ Owner: Priya Nair [resolved] · written as 'Priya' · email -                 │
│ Due: 2026-09-11 [resolved] · phrase 'by Friday'                             │
│ Status: done · completed 2026-09-15 by note                                 │
│ First seen 2026-09-01 · last seen 2026-09-15 · fingerprint 3b71726ed0cdeeee │
╰─────────────────────────────────────────────────────────────────────────────╯
Sources (3)                                                                                                               
┏━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┓
┃ Meeting    ┃ File:Line                            ┃ Checked ┃ Line                                                     ┃
┡━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┩
│ 2026-09-01 │ 2026-09-01-quote-portal-kickoff.md:9 │         │ - [ ] Priya to send the revised quote to Acme by Friday  │
│ 2026-09-08 │ 2026-09-08-quote-portal-weekly.md:9  │         │ - [ ] Priya N. to send revised quote to Acme — by Friday │
│ 2026-09-15 │ 2026-09-15-quote-portal-weekly.md:9  │ x       │ - [x] Priya to send the revised quote to Acme            │
└────────────┴──────────────────────────────────────┴─────────┴──────────────────────────────────────────────────────────┘
Audit log                                                                                                    
┏━━━━━━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━┳━━━━━━━━┳━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┓
┃ When (UTC)                ┃ Actor ┃ Action ┃ Status      ┃ Detail                                         ┃
┡━━━━━━━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━╇━━━━━━━━╇━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┩
│ 2026-12-01T12:33:29+00:00 │ note  │ done   │ open → done │ checked in 2026-09-15-quote-portal-weekly.md:9 │
└───────────────────────────┴───────┴────────┴─────────────┴────────────────────────────────────────────────┘
[exit code: 0]
```

### show: D1 split item with linked item

```console
$ bash -c uv run actiontrack show $(uv run actiontrack list --json | jq -r '[.[] | select(.task | test("component API"))][0].id')
╭─────────────────────────────────────────────────────────────────────────────╮
│ AT-0030  agree on the component API                                         │
│ Owner: Anita Desai [resolved] · written as 'Anita' · email -                │
│ Due: 2026-09-23 [resolved] · phrase 'by Wednesday'                          │
│ Status: OVERDUE                                                             │
│ First seen 2026-09-18 · last seen 2026-09-18 · fingerprint 84a40638a68f7faf │
│ Group: G-e27178a1                                                           │
╰─────────────────────────────────────────────────────────────────────────────╯
Linked items (same source line, D1): AT-0031 (Rahul Mehta)
Sources (1)                                                                                                               
┏━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┓
┃ Meeting    ┃ File:Line                      ┃ Checked ┃ Line                                                           ┃
┡━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┩
│ 2026-09-18 │ 2026-09-18-design-review.md:12 │         │ - [ ] Anita & Rahul to agree on the component API by Wednesday │
└────────────┴────────────────────────────────┴─────────┴────────────────────────────────────────────────────────────────┘
Audit log: no status changes yet.
[exit code: 0]
```

### show: ambiguous owner (never guessed)

```console
$ bash -c uv run actiontrack show $(uv run actiontrack list --json --owner ambiguous | jq -r '.[0].id')
╭──────────────────────────────────────────────────────────────────────────────────────────────╮
│ AT-0027  sign off the cutover checklist                                                      │
│ Owner: Priya (ambiguous: Priya Nair / Priya Shah) [ambiguous] · written as 'Priya' · email - │
│ Candidates: Priya Nair, Priya Shah (not guessed)                                             │
│ Due: 2026-09-21 [resolved] · phrase 'by Monday'                                              │
│ Status: OVERDUE                                                                              │
│ First seen 2026-09-17 · last seen 2026-09-17 · fingerprint 3ed3613a3adeb486                  │
╰──────────────────────────────────────────────────────────────────────────────────────────────╯
Sources (1)                                                                                                                
┏━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┓
┃ Meeting    ┃ File:Line                              ┃ Checked ┃ Line                                                    ┃
┡━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┩
│ 2026-09-17 │ 2026-09-17-billing-migration-sync.md:9 │         │ - [ ] Priya to sign off the cutover checklist by Monday │
└────────────┴────────────────────────────────────────┴─────────┴─────────────────────────────────────────────────────────┘
Audit log: no status changes yet.
[exit code: 0]
```

## 4. stats and export
### stats

```console
$ uv run actiontrack stats
Items: 93 · Open: 80 · Overdue: 51 · Done: 13 (today = 2026-10-15)
By owner                                                                        
┏━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━┳━━━━━━━━━┳━━━━━━┳━━━━━━━┓
┃ Owner                                        ┃ Open ┃ Overdue ┃ Done ┃ Total ┃
┡━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━╇━━━━━━╇━━━━━━━━━╇━━━━━━╇━━━━━━━┩
│ Anita Desai                                  │    8 │       6 │    1 │     9 │
│ Karan Joshi                                  │   10 │       6 │    3 │    13 │
│ Lena Fischer                                 │    9 │       6 │    1 │    10 │
│ Meera Iyer                                   │    7 │       5 │    2 │     9 │
│ Priya (ambiguous: Priya Nair / Priya Shah)   │    3 │       2 │    0 │     3 │
│ Priya Nair                                   │    4 │       3 │    2 │     6 │
│ Priya Shah                                   │    8 │       5 │    1 │     9 │
│ Rahul (ambiguous: Rahul Mehta / Rahul Verma) │    3 │       3 │    0 │     3 │
│ Rahul Mehta                                  │    4 │       4 │    2 │     6 │
│ Rahul Verma                                  │    7 │       6 │    0 │     7 │
│ Sam Okafor                                   │   12 │       4 │    1 │    13 │
│ unassigned (Everyone)                        │    2 │       1 │    0 │     2 │
│ unassigned (Someone)                         │    1 │       0 │    0 │     1 │
│ unassigned (TBD)                             │    1 │       0 │    0 │     1 │
│ unassigned (Team)                            │    1 │       0 │    0 │     1 │
└──────────────────────────────────────────────┴──────┴─────────┴──────┴───────┘
Owner status: ambiguous 6, resolved 82, unassigned 5 · Due status: none 17, resolved 70, unresolved 6
Oldest open item: AT-0003 (Anita Desai): share first wireframes; first seen 2026-09-01, 44 days ago
[exit code: 0]
```

### export csv (first 4 lines)

```console
$ bash -c uv run actiontrack export --format csv | head -4
id,owner,owner_status,owner_candidates,owner_email,owner_raw,task,due_date,due_raw,due_status,status,overdue,first_seen,last_seen,completed_at,completed_by,group_id,sources
AT-0001,Priya Nair,resolved,,,Priya,send the revised quote to Acme,2026-09-11,by Friday,resolved,done,false,2026-09-01,2026-09-15,2026-09-15,note,,2026-09-01-quote-portal-kickoff.md:9; 2026-09-08-quote-portal-weekly.md:9; 2026-09-15-quote-portal-weekly.md:9
AT-0002,Rahul Mehta,resolved,,,Rahul,set up the staging environment,2026-09-08,by 2026-09-08,resolved,done,false,2026-09-01,2026-09-08,2026-09-08,note,,2026-09-01-quote-portal-kickoff.md:10; 2026-09-08-quote-portal-weekly.md:12
AT-0003,Anita Desai,resolved,,,Anita,share first wireframes,2026-09-03,by Thursday,resolved,open,true,2026-09-01,2026-09-01,,,,2026-09-01-quote-portal-kickoff.md:11
[exit code: 0]
```

### export md (first 6 lines)

```console
$ bash -c uv run actiontrack export --format md | head -6
| ID | Owner | Task | Due | Status | Sources |
|---|---|---|---|---|---|
| AT-0001 | Priya Nair | send the revised quote to Acme | 2026-09-11 | done | 2026-09-01-quote-portal-kickoff.md:9; 2026-09-08-quote-portal-weekly.md:9; 2026-09-15-quote-portal-weekly.md:9 |
| AT-0002 | Rahul Mehta | set up the staging environment | 2026-09-08 | done | 2026-09-01-quote-portal-kickoff.md:10; 2026-09-08-quote-portal-weekly.md:12 |
| AT-0003 | Anita Desai | share first wireframes | 2026-09-03 | OVERDUE | 2026-09-01-quote-portal-kickoff.md:11 |
| AT-0004 | Sam Okafor | confirm cloud budget with finance | 2026-09-18 | done | 2026-09-01-quote-portal-kickoff.md:12; 2026-09-15-quote-portal-weekly.md:11; 2026-09-22-quote-portal-weekly.md:10 |
[exit code: 0]
```

### export json to a file

```console
$ uv run actiontrack export --format json --output .actiontrack/items.json
Exported 93 item(s) to .actiontrack/items.json (json).
[exit code: 0]
```

## 5. followup --dry-run (Gmail is never contacted)
### Resolved owner with people.yaml (placeholder emails)

```console
$ uv run actiontrack --people people.example.yaml followup Meera Iyer --dry-run
╭─────────────────────────────────────── Draft for Meera Iyer (not sent) ────────────────────────────────────────╮
│ To: meera.iyer@example.com                                                                                     │
│ Subject: Follow-up: 7 open action item(s) from our meetings                                                    │
│                                                                                                                │
│ Hi Meera,                                                                                                      │
│                                                                                                                │
│ Here is a summary of your open action items from recent meetings.                                              │
│                                                                                                                │
│ Overdue (5):                                                                                                   │
│ - [AT-0026] Update the pipeline sheet (due 2026-09-18) [OVERDUE, 27 days] from 2026-09-16-standup.md           │
│ - [AT-0051] Finalise the Q4 sales targets (due 2026-10-03) [OVERDUE, 12 days] from 2026-09-30-q4-offsite.md    │
│ - [AT-0066] Share the Q4 pipeline forecast (due 2026-10-07) [OVERDUE, 8 days] from 2026-10-02-finance-sync.md  │
│ - [AT-0082] Send the proposal to Orbit Labs (due 2026-10-13) [OVERDUE, 2 days] from 2026-10-10-sales-weekly.md │
│ - [AT-0071] Demo the portal to Acme (due 2026-10-14) [OVERDUE, 1 days] from 2026-10-06-quote-portal-weekly.md  │
│                                                                                                                │
│ No due date (2):                                                                                               │
│ - [AT-0012] Ask Acme for their procurement contact from 2026-09-08-quote-portal-weekly.md                      │
│ - [AT-0091] Follow up on the demo from 2026-10-13-quote-portal-weekly.md                                       │
│                                                                                                                │
│ Please reply with any updates, or let me know if something should be reassigned or closed.                     │
│                                                                                                                │
│ Thanks!                                                                                                        │
│                                                                                                                │
╰────────────────────────────────────────────────────────────────────────────────────────────────────────────────╯
Dry run: 1 draft(s) shown; Gmail was not contacted.
[exit code: 0]
```

### Resolved owner WITHOUT people.yaml → empty To + warning (never invented)

```console
$ uv run actiontrack followup Rahul Verma --dry-run
╭───────────────────────────────────────────── Draft for Rahul Verma (not sent) ──────────────────────────────────────────────╮
│ To: (empty: no email known)                                                                                                 │
│ Subject: Follow-up: 7 open action item(s) from our meetings                                                                 │
│                                                                                                                             │
│ Hi Rahul,                                                                                                                   │
│                                                                                                                             │
│ Here is a summary of your open action items from recent meetings.                                                           │
│                                                                                                                             │
│ Overdue (6):                                                                                                                │
│ - [AT-0008] Review the schema mapping doc (due 2026-09-07) [OVERDUE, 38 days] from 2026-09-17-billing-migration-sync.md     │
│ - [AT-0036] Add idempotency keys to the payment call (due 2026-09-25) [OVERDUE, 20 days] from 2026-09-21-incident-review.md │
│ - [AT-0021] Estimate the SSO work (due 2026-09-28) [OVERDUE, 17 days] from 2026-09-24-onboarding-flow-design.md             │
│ - [AT-0043] Fix the top three critical bugs (due 2026-10-02) [OVERDUE, 13 days] from 2026-09-25-qa-sync.md                  │
│ - [AT-0079] Patch the outdated express dependency (due 2026-10-12) [OVERDUE, 3 days] from 2026-10-09-security-review.md     │
│ - [AT-0068] Start SSO spike (due 2026-10-13) [OVERDUE, 2 days] from 2026-10-05-onboarding-retro.md                          │
│                                                                                                                             │
│ No due date (1):                                                                                                            │
│ - [AT-0088] Write the migration runbook from 2026-10-12-billing-post-cutover.md                                             │
│                                                                                                                             │
│ Please reply with any updates, or let me know if something should be reassigned or closed.                                  │
│                                                                                                                             │
│ Thanks!                                                                                                                     │
│                                                                                                                             │
╰─────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────╯
⚠ NO_RECIPIENT_EMAIL: no email for Rahul Verma (add it to people.yaml); the draft will have an empty To.
Dry run: 1 draft(s) shown; Gmail was not contacted.
[exit code: 0]
```

### Ambiguous owner → exit 3, lists candidates, asks for the full name

```console
$ uv run actiontrack followup Priya --dry-run
Error: "Priya" is ambiguous: Priya Nair, Priya Shah. Use the full name, e.g. "Priya Nair".
[exit code: 3]
```

### Disambiguated by last initial

```console
$ uv run actiontrack --people people.example.yaml followup Priya S. --dry-run
╭─────────────────────────────────────────────────── Draft for Priya Shah (not sent) ────────────────────────────────────────────────────╮
│ To: priya.shah@example.com                                                                                                             │
│ Subject: Follow-up: 8 open action item(s) from our meetings                                                                            │
│                                                                                                                                        │
│ Hi Priya,                                                                                                                              │
│                                                                                                                                        │
│ Here is a summary of your open action items from recent meetings.                                                                      │
│                                                                                                                                        │
│ Overdue (5):                                                                                                                           │
│ - [AT-0009] Draft the test plan for invoice rounding (due 2026-09-11) [OVERDUE, 34 days] from 2026-09-03-billing-migration-sync.md     │
│ - [AT-0037] Add a regression test for double charge (due 2026-09-25) [OVERDUE, 20 days] from 2026-09-21-incident-review.md             │
│ - [AT-0042] Triage the open bug list (due 2026-09-28) [OVERDUE, 17 days] from 2026-09-25-qa-sync.md                                    │
│ - [AT-0047] Run the invoice rounding tests (due 2026-10-01) [OVERDUE, 14 days] from 2026-09-29-billing-cutover-planning.md             │
│ - [AT-0086] Verify invoice totals for the first 50 invoices (due 2026-10-14) [OVERDUE, 1 days] from 2026-10-12-billing-post-cutover.md │
│                                                                                                                                        │
│ Coming up (1):                                                                                                                         │
│ - [AT-0080] Document the incident response steps (due 2026-10-23) from 2026-10-09-security-review.md                                   │
│                                                                                                                                        │
│ No due date (2):                                                                                                                       │
│ - [AT-0014] Set up the test data from 2026-09-09-qa-standup.md                                                                         │
│ - [AT-0070] Review the welcome email for accessibility from 2026-10-05-onboarding-retro.md                                             │
│                                                                                                                                        │
│ Please reply with any updates, or let me know if something should be reassigned or closed.                                             │
│                                                                                                                                        │
│ Thanks!                                                                                                                                │
│                                                                                                                                        │
╰────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────╯
Dry run: 1 draft(s) shown; Gmail was not contacted.
[exit code: 0]
```

### Non-interactive without --yes → nothing created, exit 1 (Gmail never contacted)

```console
$ uv run actiontrack followup Sam Okafor
╭─────────────────────────────────────────────── Draft for Sam Okafor (not sent) ────────────────────────────────────────────────╮
│ To: (empty: no email known)                                                                                                    │
│ Subject: Follow-up: 12 open action item(s) from our meetings                                                                   │
│                                                                                                                                │
│ Hi Sam,                                                                                                                        │
│                                                                                                                                │
│ Here is a summary of your open action items from recent meetings.                                                              │
│                                                                                                                                │
│ Overdue (4):                                                                                                                   │
│ - [AT-0028] Run the dry-run migration on staging (due 2026-09-22) [OVERDUE, 23 days] from 2026-09-17-billing-migration-sync.md │
│ - [AT-0035] Write the postmortem (due 2026-09-22) [OVERDUE, 23 days] from 2026-09-21-incident-review.md                        │
│ - [AT-0065] Cut cloud costs by 10% — proposal (due 2026-10-09) [OVERDUE, 6 days] from 2026-10-02-finance-sync.md               │
│ - [AT-0077] Confirm rollback plan (due 2026-10-09) [OVERDUE, 6 days] from 2026-10-08-billing-go-no-go.md                       │
│                                                                                                                                │
│ Coming up (2):                                                                                                                 │
│ - [AT-0078] Enable MFA on all admin accounts (due 2026-10-16) from 2026-10-09-security-review.md                               │
│ - [AT-0085] Decommission the old billing DB (due 2026-10-30) from 2026-10-12-billing-post-cutover.md                           │
│                                                                                                                                │
│ No due date (6):                                                                                                               │
│ - [AT-0006] Share the VPN guide from 2026-09-02-standup.md                                                                     │
│ - [AT-0010] Snapshot the production DB (due phrase: before cutover) from 2026-09-03-billing-migration-sync.md                  │
│ - [AT-0041] Rotate the staging credentials from 2026-09-23-standup.md                                                          │
│ - [AT-0049] Schedule cutover (due phrase: for Saturday 10 Oct) from 2026-09-29-billing-cutover-planning.md                     │
│ - [AT-0054] Propose the on-call rotation (due phrase: by mid-October) from 2026-09-30-q4-offsite.md                            │
│ - [AT-0072] Set up uptime monitoring from 2026-10-06-quote-portal-weekly.md                                                    │
│                                                                                                                                │
│ Please reply with any updates, or let me know if something should be reassigned or closed.                                     │
│                                                                                                                                │
│ Thanks!                                                                                                                        │
│                                                                                                                                │
╰────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────╯
⚠ NO_RECIPIENT_EMAIL: no email for Sam Okafor (add it to people.yaml); the draft will have an empty To.
Error: No draft created (not an interactive terminal: pass --yes).
[exit code: 1]
```

### Safety guard: a send tool configured as the draft tool → exit 7 before any contact

```console
$ env ACTIONTRACK_GMAIL_DRAFT_TOOL=send_email uv run actiontrack followup Sam Okafor --yes
Error: Refusing to call Gmail tool 'send_email': actiontrack only creates drafts, never sends.
[exit code: 7]
```

### followup --all --dry-run (summary lines only)

```console
$ bash -c uv run actiontrack --people people.example.yaml followup --all --dry-run | grep -E 'Skipped|Draft for|Dry run'
Skipped 11 open item(s) without a single resolved owner (ambiguous/unknown/unassigned): AT-0018, AT-0027, AT-0033, AT-0034, AT-0040, AT-0055, AT-0056,
╭─────────────────────────────────────────── Draft for Anita Desai (not sent) ────────────────────────────────────────────╮
╭───────────────────────────────────────────── Draft for Karan Joshi (not sent) ──────────────────────────────────────────────╮
╭─────────────────────────────────────────────────── Draft for Lena Fischer (not sent) ────────────────────────────────────────────────────╮
╭─────────────────────────────────────── Draft for Meera Iyer (not sent) ────────────────────────────────────────╮
╭────────────────────────────────────────── Draft for Priya Nair (not sent) ───────────────────────────────────────────╮
╭─────────────────────────────────────────────────── Draft for Priya Shah (not sent) ────────────────────────────────────────────────────╮
╭────────────────────────────────────── Draft for Rahul Mehta (not sent) ───────────────────────────────────────╮
╭───────────────────────────────────────────── Draft for Rahul Verma (not sent) ──────────────────────────────────────────────╮
╭─────────────────────────────────────────────── Draft for Sam Okafor (not sent) ────────────────────────────────────────────────╮
Dry run: 9 draft(s) shown; Gmail was not contacted.
[exit code: 0]
```

## 6. Real followup against Gmail MCP

**Pending the user's Google login.** `~/.gmail-mcp/credentials.json` does not exist on this machine, so the local Gmail MCP
server (Option A, `@artymclabin/gmail-mcp@1.2.4`) is not authorised. Option B (the Claude session connector) was deliberately **not**
used. Run the one-time login at the top of `docs/gmail-mcp-setup.md`, then:

```console
$ uv run actiontrack --people people.yaml followup "Meera Iyer"
```

and confirm the message appears in Gmail → Drafts (and not in Sent).

### What happens today without the login (server not authorised → exit 5, nothing sent)

```console
$ env GMAIL_OAUTH_PATH=/Users/coditas/.gmail-mcp/gcp-oauth.keys.json GMAIL_CREDENTIALS_PATH=/Users/coditas/.gmail-mcp/credentials.json uv run actiontrack followup Sam Okafor --yes
╭─────────────────────────────────────────────── Draft for Sam Okafor (not sent) ────────────────────────────────────────────────╮
│ To: (empty: no email known)                                                                                                    │
│ Subject: Follow-up: 12 open action item(s) from our meetings                                                                   │
│                                                                                                                                │
│ Hi Sam,                                                                                                                        │
│                                                                                                                                │
│ Here is a summary of your open action items from recent meetings.                                                              │
│                                                                                                                                │
│ Overdue (4):                                                                                                                   │
│ - [AT-0028] Run the dry-run migration on staging (due 2026-09-22) [OVERDUE, 23 days] from 2026-09-17-billing-migration-sync.md │
│ - [AT-0035] Write the postmortem (due 2026-09-22) [OVERDUE, 23 days] from 2026-09-21-incident-review.md                        │
│ - [AT-0065] Cut cloud costs by 10% — proposal (due 2026-10-09) [OVERDUE, 6 days] from 2026-10-02-finance-sync.md               │
│ - [AT-0077] Confirm rollback plan (due 2026-10-09) [OVERDUE, 6 days] from 2026-10-08-billing-go-no-go.md                       │
│                                                                                                                                │
│ Coming up (2):                                                                                                                 │
│ - [AT-0078] Enable MFA on all admin accounts (due 2026-10-16) from 2026-10-09-security-review.md                               │
│ - [AT-0085] Decommission the old billing DB (due 2026-10-30) from 2026-10-12-billing-post-cutover.md                           │
│                                                                                                                                │
│ No due date (6):                                                                                                               │
│ - [AT-0006] Share the VPN guide from 2026-09-02-standup.md                                                                     │
│ - [AT-0010] Snapshot the production DB (due phrase: before cutover) from 2026-09-03-billing-migration-sync.md                  │
│ - [AT-0041] Rotate the staging credentials from 2026-09-23-standup.md                                                          │
│ - [AT-0049] Schedule cutover (due phrase: for Saturday 10 Oct) from 2026-09-29-billing-cutover-planning.md                     │
│ - [AT-0054] Propose the on-call rotation (due phrase: by mid-October) from 2026-09-30-q4-offsite.md                            │
│ - [AT-0072] Set up uptime monitoring from 2026-10-06-quote-portal-weekly.md                                                    │
│                                                                                                                                │
│ Please reply with any updates, or let me know if something should be reassigned or closed.                                     │
│                                                                                                                                │
│ Thanks!                                                                                                                        │
│                                                                                                                                │
╰────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────╯
⚠ NO_RECIPIENT_EMAIL: no email for Sam Okafor (add it to people.yaml); the draft will have an empty To.
npm warn deprecated uuid@9.0.1: uuid@10 and below is no longer supported.  For ESM codebases, update to uuid@latest.  For CommonJS codebases, use uuid@11 (but be aware this version will likely be deprecated in 2028).
Error: OAuth keys file not found. Please place gcp-oauth.keys.json in current directory or /Users/coditas/.gmail-mcp
Error: Gmail MCP server could not be used: Connection closed. See docs/gmail-mcp-setup.md (is it installed and authorised?).
[exit code: 5]
```

## 7. Quality gates

```console
$ uv run pytest --cov=actiontrack --cov-report=term-missing
================================ tests coverage ================================
______________ coverage: platform darwin, python 3.12.16-final-0 _______________
Name                              Stmts   Miss Branch BrPart  Cover   Missing
-----------------------------------------------------------------------------
src/actiontrack/__init__.py           1      0      0      0   100%
src/actiontrack/cli.py              230     10     56      4    95%   103, 111, 120-121, 258, 376-377, 444->449, 450-451, 476
src/actiontrack/config.py            90      2     18      1    97%   41, 79
src/actiontrack/dates.py            181      5     72      2    97%   103-104, 205, 282-283
src/actiontrack/dedup.py             49      0     14      0   100%
src/actiontrack/email_drafts.py      69      0     14      1    99%   75->78
src/actiontrack/gmail_mcp.py         98      6     14      3    92%   129-130, 161, 164, 167, 176
src/actiontrack/ingest.py           210      6     62      2    97%   298, 308-309, 381-383
src/actiontrack/llm_assist.py        70      8     16      2    88%   88-89, 124, 129-133
src/actiontrack/models.py           122      0      0      0   100%
src/actiontrack/parser.py           291     10    116     11    94%   71-72, 132->134, 139, 147->146, 173, 176->178, 180, 183-184, 185->187, 211-212, 351, 398->412
src/actiontrack/people.py           166      3     52      3    97%   77, 94, 142->140, 194
src/actiontrack/queries.py           67      0     20      0   100%
src/actiontrack/report.py           175     11     72     14    90%   57->60, 84, 86, 88, 96, 120-121, 143, 190->192, 194, 196, 199->201, 205-206, 260->274, 278->exit
src/actiontrack/store.py            141      3     18      0    98%   100-101, 138
-----------------------------------------------------------------------------
TOTAL                              1960     64    544     43    96%
325 passed in 10.30s

$ uv run ruff check . && uv run ruff format --check .
All checks passed!
39 files already formatted

$ uv run mypy src
Success: no issues found in 15 source files
```
