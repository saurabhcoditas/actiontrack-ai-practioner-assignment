---
name: owner-resolution-and-dedup
description: Use when working on people.py, dedup.py, people.yaml, same-first-name collisions, multiple/group owners, merging items across meetings, or idempotent re-ingest. It has the resolution order, the ambiguity rules (never pick a candidate), D1 and D4, the dedup algorithm with its threshold, and worked examples from the real notes.
---

# Owner resolution and dedup

All deterministic. **Never guess between candidates and never invent a person or email.**

## Roster
Built **before** resolving any item (two-pass ingest, so file order doesn't matter):
1. Attendees of every successfully parsed note in the folder. Full names.
2. Optional `people.yaml` (path: `--people` / `ACTIONTRACK_PEOPLE`, default `./people.yaml` if present):
   ```yaml
   people:
     - name: Priya Nair
       email: priya.nair@example.com
       aliases: ["Priya N.", "PN"]
     - name: Priya Shah
       email: priya.shah@example.com
       aliases: ["Priya S."]
   ```
   Invalid file → error with line info, exit code 2. Never partially load it.

Real roster (no emails in notes): Anita Desai, Karan Joshi, Lena Fischer, Meera Iyer, Sam Okafor, **Priya Nair, Priya Shah, Rahul Mehta, Rahul Verma**.

## Pre-processing `owner_raw`
| Raw | Step | Result |
|---|---|---|
| `@anita` | strip `@`, case-insensitive | `anita` |
| `Lena (with Priya)` | owner `Lena`; `collaborators=["Priya"]` (info only) | not an owner |
| `Anita & Rahul`, `A and B`, `A, B` | **D1:** split into one item per owner, shared `group_id` | 2 items |
| `Everyone`, `Everybody`, `Team`, `All`, `TBD`, `TBA`, `Someone`, `Somebody`, `None`, missing | group or placeholder | `owner="unassigned"`, `owner_status=unassigned`, `owner_raw` kept |

## Resolution order (first rule that decides wins)
Scope **S** = the meeting's attendees if present, else (**D4**) the global roster.
1. **Email** → exact match on a people.yaml email → resolved. Unknown email → `owner_status=unknown` (proposed, see below), `owner_email` = that email.
2. **Exact full name** (case-insensitive) in the roster → resolved.
3. **people.yaml alias** (exact, case-insensitive) → resolved.
4. **First name + last initial** (`Priya N.`, `Priya S`) → match within S, then the roster. One match → resolved.
5. **First name only** → matches in S:
   - 1 → resolved
   - ≥ 2 → `ambiguous`, `owner_candidates` = sorted full names, `owner` = the cleaned raw name (e.g. `Priya`). **Never pick one.**
   - 0 and S was attendees → try the global roster. 1 → resolved + warning `OWNER_NOT_IN_ATTENDEES`; ≥ 2 → ambiguous.
6. Nothing matches → `owner_status=unknown`, `owner` = owner_raw as written, warning `UNKNOWN_OWNER`.
   *Proposed 4th status; to be confirmed in Phase 3. The brief lists only resolved/ambiguous/unassigned.*

D4 reporting: for notes without attendees, the ingest report lists every owner match made via the roster, e.g. `2026-09-23-standup.md: Sam → Sam Okafor (via other notes); Rahul → ambiguous [Rahul Mehta, Rahul Verma]`.

`owner_email` comes from people.yaml only (the notes contain no emails). Missing → `None`, never fabricated.

### Worked examples (real notes)
| File:line | Raw | Attendees with that first name | Result |
|---|---|---|---|
| 09-01:9 | Priya | Priya Nair | resolved → Priya Nair |
| 09-03:11 | Priya | Priya Shah | resolved → Priya Shah |
| 09-17:9 | Priya | Priya Shah, Priya Nair | **ambiguous** [Priya Nair, Priya Shah] |
| 09-17:12 | Rahul | Rahul Verma | resolved → Rahul Verma |
| 09-29:9 | Priya S. | both Priyas | resolved → Priya Shah (initial) |
| 09-30-offsite:16 | Priya | both | **ambiguous** |
| 09-30-offsite:17 | Rahul | both | **ambiguous** |
| 10-07:9 | Rahul | Rahul Mehta, Rahul Verma | **ambiguous** |
| 09-23:8 | Rahul | *(no attendees)* → roster has 2 | **ambiguous** + D4 report line |
| 09-23:9 | Sam | *(no attendees)* → roster has 1 | resolved → Sam Okafor + D4 report line |
| 09-18:11 | @anita | Anita Desai | resolved |
| 09-18:12 | Anita & Rahul | Anita Desai, Rahul Mehta | 2 items (Anita Desai, Rahul Mehta), same `group_id` |
| 09-10:12 | Someone | — | unassigned |

`followup Priya` → error (exit 3): `"Priya" is ambiguous: Priya Nair, Priya Shah. Use the full name, e.g. actiontrack followup "Priya Nair".` `followup` accepts the same forms (full name, `Priya N.`, alias, email) through the same resolver.

## Dedup
**Normalise task** (after `dates.extract_due` removes the due phrase):
NFKC → lowercase → drop apostrophes (`Acme's` → `acmes`) → punctuation and dashes to spaces → drop filler words `{the, a, an, to, for, of, with, on, in, about, please, our, their, all, any}` → collapse spaces.

**Owner key**:
- resolved → full name
- unassigned → `unassigned`
- ambiguous → `ambiguous:` + `|`.join(candidates) + `:` + lowercased owner_raw
- unknown → `unknown:` + lowercased owner_raw

**Fingerprint** = first 16 hex chars of `sha256(owner_key + "\n" + normalised_task)`.

**Match** a new occurrence to an existing item when the owner key is equal AND (fingerprint equal OR `rapidfuzz.fuzz.token_sort_ratio(a, b) ≥ threshold`). The threshold defaults to **88** (`--dedup-threshold` / config). Use `token_sort_ratio`, **not** `token_set_ratio`: token_set scores "update crm notes" vs "update acme account notes" at 85.7, dangerously close to 88. If several items match, pick the highest score, then the lowest id.

**Merge rules:**
- Process occurrences in (meeting date, filename, line) order.
- Append a `SourceRef(file, meeting_date, line, raw_line, checked)` if `(file, line)` isn't already there. This is what makes re-ingest idempotent.
- `first_seen` = earliest meeting date; `last_seen` = latest.
- Due date: take it from the **most recent occurrence with `due_status=resolved`**. An occurrence with no due date never erases one. `due_raw` follows the chosen due date.
- Any occurrence `[x]`/`[X]` → `status=done`, `completed_by=note`, `completed_at=` that meeting date (the earliest checked one), audit entry. A later **open** occurrence after done → stays done, warning `REAPPEARED_AFTER_DONE`. Status set by the CLI (`done`/`reopen`) is never overwritten by re-ingest of the same sources.
- Report counts: `new`, `merged` (new source on existing item), `updated` (status or due changed), `unchanged`.

### Worked examples (real; all fingerprint-equal after normalisation)
| Occurrences | Normalised task | Result |
|---|---|---|
| 09-01 "send the revised quote to Acme by Friday" · 09-08 "Priya N. … send revised quote to Acme — by Friday" · 09-15 `[x]` | `send revised quote acme` | 1 item, 3 sources, due 2026-09-11 (from 09-08), **done** (note, 2026-09-15) |
| 09-30-standup "approve the Q4 cloud spend by 2026-10-02" · 10-02 `[X]` | `approve q4 cloud spend` | 1 item, done |
| 10-01 "deploy the beta to staging by Friday" · 10-06 "… by tomorrow" · 10-13 `[x]` | `deploy beta staging` | 1 item, 3 sources, due 2026-10-07, done |
| 09-03 "review the schema mapping doc by Monday" · 09-17 (no due) | `review schema mapping doc` | due stays 2026-09-07 |
| 09-14 "estimate the SSO work" · 09-24 "estimate SSO work by Monday" | `estimate sso work` | 1 item, due 2026-09-28 |

**Must NOT merge** (token_sort_ratio, all < 88):
| A | B | Score |
|---|---|---|
| Anita "share first wireframes" | Anita "share updated wireframes" | 69.6 |
| Meera "ask Acme for their procurement contact" | Meera "send Acme the procurement form" | 66.7 |
| Lena "collect 5 customer quotes…" | Lena "publish the customer quotes" | 59.0 |
| Lena "pull Acme's usage report…" | Lena "share the usage report with Meera" | 52.5 |
| Rahul Mehta "fix the pagination bug" | Rahul Verma "fix the top three critical bugs" | different owner key |
| "Someone to update the CRM notes" | Lena "update the Acme account notes" | different owner key |

Ambiguous items never merge with resolved ones (different owner key). A later disambiguated line for the same task is reported as `POSSIBLE_DUPLICATE` (with both IDs) and is not auto-merged.

## IDs
`AT-0001`, `AT-0002`, … assigned once at insert, in processing order, and never reused. Re-ingesting the same folder → 0 new, 0 merged.
