"""Ingest orchestration: parse → roster → resolve → dedup → store (R1, R12, R15-R22)."""

from __future__ import annotations

import hashlib
import time
from collections.abc import Callable
from dataclasses import dataclass, field, replace
from datetime import date, datetime
from pathlib import Path

from actiontrack.dates import DueResult, extract_due
from actiontrack.dedup import (
    Candidate,
    find_match,
    fingerprint,
    normalize_task,
    owner_key,
    similarity,
)
from actiontrack.llm_assist import LineInterpreter, is_checked, validate_suggestions
from actiontrack.models import (
    AuditEntry,
    CompletedBy,
    ConfigError,
    DueStatus,
    IngestReport,
    Issue,
    OwnerStatus,
    SourceRef,
    Status,
)
from actiontrack.parser import ParsedNote, RawItem, parse_file
from actiontrack.people import (
    OwnerResolution,
    Person,
    Roster,
    build_roster,
    clean_owner,
    resolve_owner,
    split_owners,
)
from actiontrack.store import ItemRecord, Store

Clock = Callable[[], datetime]


@dataclass(frozen=True)
class IngestOptions:
    since: date | None = None
    threshold: int = 88
    directory: tuple[Person, ...] = ()
    llm_assist: LineInterpreter | None = None  # R45: None = rules only (default)


@dataclass(frozen=True)
class Occurrence:
    note: ParsedNote
    raw: RawItem
    owner_name: str | None
    resolution: OwnerResolution
    collaborators: tuple[str, ...]
    group_id: str | None
    due: DueResult
    task: str

    @property
    def meeting_date(self) -> date:
        return self.note.meeting.date

    @property
    def source(self) -> SourceRef:
        return SourceRef(
            file=self.note.meeting.file,
            meeting_date=self.meeting_date,
            line=self.raw.line,
            raw_line=self.raw.raw_line,
            checked=self.raw.checked,
        )

    @property
    def where(self) -> str:
        return f"{self.note.meeting.file}:{self.raw.line}"


@dataclass
class _Run:
    store: Store
    options: IngestOptions
    clock: Clock
    report: IngestReport
    records: dict[str, ItemRecord] = field(default_factory=dict)
    candidates: list[Candidate] = field(default_factory=list)
    llm_failed: bool = False

    def warn(self, file: str, line: int | None, code: str, message: str) -> None:
        self.report.warnings.append(
            Issue(file=file, line=line, code=code, message=message, severity="warning")
        )


def _scan(folder: Path) -> list[Path]:
    if not folder.is_dir():
        raise ConfigError(f"Notes folder {folder} does not exist or is not a directory.")
    return sorted(
        (p for p in folder.iterdir() if p.is_file() and not p.name.startswith(".")),
        key=lambda p: p.name,
    )


def _safe_parse(path: Path) -> ParsedNote | Issue:
    try:
        return parse_file(path)
    except Exception as exc:  # N1: never crash on input
        return Issue(file=path.name, code="PARSE_ERROR", message=f"unexpected parse error: {exc}")


def _group_id(file: str, line: int) -> str:
    return "G-" + hashlib.sha256(f"{file}:{line}".encode()).hexdigest()[:8]


def _due_for(raw: RawItem, meeting: date) -> tuple[DueResult, str]:
    if raw.kind == "table":
        due = (
            extract_due(raw.due_text, meeting, allow_bare=True)
            if raw.due_text
            else DueResult(None, None, DueStatus.NONE, raw.task)
        )
        return due, raw.task
    due = extract_due(raw.task, meeting)
    return due, due.task or raw.task


def _occurrences(run: _Run, note: ParsedNote, roster: Roster) -> list[Occurrence]:
    meeting = note.meeting
    result: list[Occurrence] = []
    for raw in note.items:
        due, task = _due_for(raw, meeting.date)
        for code, message in due.warnings:
            run.warn(meeting.file, raw.line, code, message)
        owners, collaborators = split_owners(raw.owner_raw)
        group = _group_id(meeting.file, raw.line) if len(owners) > 1 else None
        for owner_name in owners:
            resolution = resolve_owner(owner_name, meeting.attendees, roster)
            if resolution.warning:
                run.warn(meeting.file, raw.line, *resolution.warning)
            if not meeting.attendees and owner_name and resolution.via_roster:
                name = clean_owner(owner_name)
                if resolution.status is OwnerStatus.RESOLVED:
                    match = f"{name} → {resolution.owner}"
                else:
                    match = f"{name} → ambiguous [{', '.join(resolution.candidates)}]"
                run.report.roster_matches.append(f"{meeting.file}: {match} (via other notes)")
            result.append(
                Occurrence(
                    note=note,
                    raw=raw,
                    owner_name=owner_name,
                    resolution=resolution,
                    collaborators=tuple(collaborators),
                    group_id=group,
                    due=due,
                    task=task,
                )
            )
    return result


def _assist(run: _Run, note: ParsedNote) -> ParsedNote:
    """R45: send ONLY unparsed lines to the optional interpreter; verify every suggestion."""
    interpreter = run.options.llm_assist
    if interpreter is None or run.llm_failed or not note.unparsed:
        return note
    file = note.meeting.file
    try:
        suggestions = interpreter.interpret(note.unparsed, note.meeting.date).items
    except Exception as exc:
        run.llm_failed = True
        run.warn(file, None, "LLM_ASSIST_UNAVAILABLE", f"--llm-assist skipped ({exc}); rules only")
        return note
    accepted, rejected = validate_suggestions(note.unparsed, suggestions)
    for line, reason in rejected:
        run.warn(
            file, line, "LLM_SUGGESTION_REJECTED", f"--llm-assist suggestion rejected: {reason}"
        )
    originals = dict(note.unparsed)
    items = {item.line: item for item in note.items}
    for s in accepted:
        raw_line = originals[s.line]
        task = f"{s.task} {s.due_phrase}" if s.due_phrase else s.task
        items[s.line] = RawItem(
            line=s.line,
            raw_line=raw_line,
            text=raw_line,
            checked=is_checked(raw_line),
            owner_raw=s.owner_raw,
            task=task,
        )
        run.warn(
            file,
            s.line,
            "LLM_ASSISTED",
            "owner/task/due phrase proposed by --llm-assist, verified verbatim against the line",
        )
    return replace(note, items=tuple(items[line] for line in sorted(items)))


def _audit_done(run: _Run, item: ItemRecord, occ: Occurrence, old: str | None) -> None:
    run.store.add_audit(
        AuditEntry(
            item_id=item.id,
            at=run.clock(),
            actor="note",
            action="done",
            old_status=old,
            new_status="done",
            detail=f"checked in {occ.where}",
        )
    )


def _check_possible_duplicate(run: _Run, item: ItemRecord, occ: Occurrence) -> None:
    for other in run.records.values():
        if other.id == item.id:
            continue
        pair = {item.owner_status, other.owner_status}
        if pair != {OwnerStatus.AMBIGUOUS, OwnerStatus.RESOLVED}:
            continue
        ambiguous, resolved = (
            (item, other)
            if item.owner_status is OwnerStatus.AMBIGUOUS
            else (
                other,
                item,
            )
        )
        if resolved.owner not in ambiguous.owner_candidates:
            continue
        if similarity(item.norm_task, other.norm_task) >= run.options.threshold:
            run.warn(
                occ.note.meeting.file,
                occ.raw.line,
                "POSSIBLE_DUPLICATE",
                f"{item.id} may be the same task as {other.id} "
                f"(ambiguous owner vs {resolved.owner}); not merged",
            )


def _create(run: _Run, occ: Occurrence, key: str, norm: str, fp: str) -> None:
    seq = run.store.next_seq()
    res, due, checked = occ.resolution, occ.due, occ.raw.checked
    item = ItemRecord(
        id=f"AT-{seq:04d}",
        fingerprint=fp,
        owner_key=key,
        norm_task=norm,
        group_id=occ.group_id,
        owner_raw=occ.owner_name,
        owner=res.owner,
        owner_email=res.email,
        owner_status=res.status,
        owner_candidates=list(res.candidates),
        collaborators=list(occ.collaborators),
        task=occ.task,
        due_raw=due.due_raw,
        due_date=due.due_date,
        due_status=due.due_status,
        due_source_date=occ.meeting_date if due.due_status is not DueStatus.NONE else None,
        status=Status.DONE if checked else Status.OPEN,
        status_source="note",
        first_seen=occ.meeting_date,
        last_seen=occ.meeting_date,
        completed_at=occ.meeting_date if checked else None,
        completed_by=CompletedBy.NOTE if checked else None,
    )
    run.store.insert_item(item)
    run.store.add_source(item.id, occ.source)
    if checked:
        _audit_done(run, item, occ, None)
    item.source_files = [occ.source]
    run.records[item.id] = item
    run.candidates.append(Candidate(item.id, key, norm, fp))
    run.report.items_new += 1
    _check_possible_duplicate(run, item, occ)


def _merge(run: _Run, item: ItemRecord, occ: Occurrence) -> None:
    if not run.store.add_source(item.id, occ.source):
        run.report.items_unchanged += 1
        return
    run.report.items_merged += 1
    changed = False
    day, due = occ.meeting_date, occ.due
    item.first_seen = min(item.first_seen, day)
    item.last_seen = max(item.last_seen, day)
    item.source_files.append(occ.source)
    if item.owner_email is None and occ.resolution.email:
        item.owner_email = occ.resolution.email

    newer = item.due_source_date is None or day >= item.due_source_date
    if due.due_status is DueStatus.RESOLVED and (
        newer or item.due_status is not DueStatus.RESOLVED
    ):
        changed = changed or item.due_date != due.due_date
        item.due_raw, item.due_date, item.due_status = due.due_raw, due.due_date, due.due_status
        item.due_source_date = day
    elif due.due_status is DueStatus.UNRESOLVED and item.due_status is DueStatus.NONE:
        item.due_raw, item.due_status, item.due_source_date = due.due_raw, due.due_status, day
        changed = True

    if occ.raw.checked and item.status is Status.OPEN:
        item.status = Status.DONE
        item.completed_at = day
        item.completed_by = CompletedBy.NOTE
        item.status_source = "note"
        _audit_done(run, item, occ, "open")
        changed = True
    elif (
        not occ.raw.checked
        and item.status is Status.DONE
        and item.completed_at is not None
        and day > item.completed_at
    ):
        run.warn(
            occ.note.meeting.file,
            occ.raw.line,
            "REAPPEARED_AFTER_DONE",
            f"{item.id} was completed on {item.completed_at} but appears open again; kept done",
        )
    run.store.update_item(item)
    if changed:
        run.report.items_updated += 1


def _apply(run: _Run, occ: Occurrence) -> None:
    res = occ.resolution
    key = owner_key(res.status, res.owner, res.candidates, occ.owner_name)
    norm = normalize_task(occ.task)
    fp = fingerprint(key, norm)
    match = find_match(key, norm, fp, run.candidates, run.options.threshold)
    if match is None:
        _create(run, occ, key, norm, fp)
    else:
        _merge(run, run.records[match.id], occ)


def ingest_folder(folder: Path, store: Store, options: IngestOptions, clock: Clock) -> IngestReport:
    started = time.perf_counter()
    report = IngestReport(folder=str(folder))
    run = _Run(store=store, options=options, clock=clock, report=report)

    notes: list[ParsedNote] = []
    for path in _scan(folder):
        report.files_scanned += 1
        parsed = _safe_parse(path)
        if isinstance(parsed, Issue):
            report.skipped.append(parsed)
            continue
        if options.since and parsed.meeting.date < options.since:
            report.files_filtered += 1
            continue
        report.files_parsed += 1
        report.warnings.extend(parsed.warnings)
        notes.append(parsed)

    roster = build_roster(
        [n.meeting.attendees for n in notes] + [store.people_names()], options.directory
    )
    for record in store.load_items():
        run.records[record.id] = record
        run.candidates.append(
            Candidate(record.id, record.owner_key, record.norm_task, record.fingerprint)
        )
    try:
        for note in sorted(notes, key=lambda n: (n.meeting.date, n.meeting.file)):
            for occ in _occurrences(run, _assist(run, note), roster):
                _apply(run, occ)
            store.upsert_meeting(note.meeting)
        store.upsert_people(sorted({a for n in notes for a in n.meeting.attendees}))
        store.commit()
    except Exception:
        store.rollback()
        raise
    report.elapsed_ms = int((time.perf_counter() - started) * 1000)
    return report
