from __future__ import annotations

import shutil
from datetime import UTC, date, datetime
from pathlib import Path

import pytest

from actiontrack.ingest import IngestOptions, ingest_folder
from actiontrack.models import CompletedBy, ConfigError, DueStatus, OwnerStatus, Status
from actiontrack.store import ItemRecord, Store
from tests.conftest import DUPES, NOTES

NOW = datetime(2026, 10, 15, 9, 0, tzinfo=UTC)


def clock() -> datetime:
    return NOW


def folder_with(tmp_path: Path, *files: Path, name: str = "notes") -> Path:
    folder = tmp_path / name
    folder.mkdir()
    for f in files:
        shutil.copy(f, folder / f.name)
    return folder


def write_note(folder: Path, name: str, day: str, attendees: str, *lines: str) -> None:
    body = "\n".join(lines)
    (folder / name).write_text(
        f"# Meeting: {name}\nDate: {day}\nAttendees: {attendees}\n\n## Action items\n{body}\n",
        encoding="utf-8",
    )


def find(items: list[ItemRecord], owner: str, fragment: str) -> ItemRecord:
    matches = [i for i in items if i.owner == owner and fragment in i.task]
    assert len(matches) == 1, [(i.owner, i.task) for i in items]
    return matches[0]


def test_same_item_three_meetings_one_item(tmp_path: Path) -> None:
    with Store.open(tmp_path / "at.db") as store:
        report = ingest_folder(DUPES, store, IngestOptions(), clock)
        items = store.load_items()
    assert report.files_parsed == 3
    assert report.items_new == 8
    quote = find(items, "Priya Nair", "revised quote")
    assert [s.file for s in quote.source_files] == [
        "2026-09-01-quote-portal-kickoff.md",
        "2026-09-08-quote-portal-weekly.md",
        "2026-09-15-quote-portal-weekly.md",
    ]
    assert quote.first_seen == date(2026, 9, 1)
    assert quote.last_seen == date(2026, 9, 15)
    assert quote.due_date == date(2026, 9, 11)  # most recent explicit due (09-08 "by Friday")
    assert quote.status is Status.DONE
    assert quote.completed_by is CompletedBy.NOTE
    assert quote.completed_at == date(2026, 9, 15)
    # "share first wireframes" and "share updated wireframes" stay separate (69.6 < 88)
    assert len([i for i in items if "wireframes" in i.task]) == 2


def test_reingest_is_idempotent(tmp_path: Path) -> None:
    with Store.open(tmp_path / "at.db") as store:
        ingest_folder(DUPES, store, IngestOptions(), clock)
        before = [i.model_dump() for i in store.load_items()]
        report = ingest_folder(DUPES, store, IngestOptions(), clock)
        after = [i.model_dump() for i in store.load_items()]
    assert (report.items_new, report.items_merged, report.items_updated) == (0, 0, 0)
    assert report.items_unchanged == 12
    assert before == after


def test_checked_later_marks_done(tmp_path: Path) -> None:
    with Store.open(tmp_path / "at.db") as store:
        ingest_folder(DUPES, store, IngestOptions(), clock)
        staging = find(store.load_items(), "Rahul Mehta", "staging environment")
        audit = store.audit_for(staging.id)
    assert staging.status is Status.DONE
    assert staging.completed_at == date(2026, 9, 8)
    assert staging.due_date == date(2026, 9, 8)
    assert [(a.actor, a.action, a.new_status) for a in audit] == [("note", "done", "done")]
    assert "2026-09-08-quote-portal-weekly.md:12" in (audit[0].detail or "")


def test_cli_status_not_overwritten(tmp_path: Path) -> None:
    with Store.open(tmp_path / "at.db") as store:
        ingest_folder(DUPES, store, IngestOptions(), clock)
        quote = find(store.load_items(), "Priya Nair", "revised quote")
        store.reopen(quote.id, NOW)
        budget = find(store.load_items(), "Sam Okafor", "cloud budget")
        store.mark_done(budget.id, date(2026, 10, 15), NOW)
        ingest_folder(DUPES, store, IngestOptions(), clock)
        assert store.get_item(quote.id).status is Status.OPEN  # P8: CLI reopen kept
        done = store.get_item(budget.id)
        assert (done.status, done.completed_by) == (Status.DONE, CompletedBy.CLI)


def test_reappeared_after_done_warning(tmp_path: Path) -> None:
    folder = tmp_path / "n"
    folder.mkdir()
    write_note(folder, "a.md", "2026-09-01", "Sam Okafor", "- [x] Sam to rotate the keys")
    write_note(folder, "b.md", "2026-09-08", "Sam Okafor", "- [ ] Sam to rotate the keys")
    with Store.open(tmp_path / "at.db") as store:
        report = ingest_folder(folder, store, IngestOptions(), clock)
        (item,) = store.load_items()
    assert item.status is Status.DONE
    assert item.completed_at == date(2026, 9, 1)
    assert any(w.code == "REAPPEARED_AFTER_DONE" and w.file == "b.md" for w in report.warnings)


def test_split_items_share_group_id(tmp_path: Path) -> None:
    folder = folder_with(tmp_path, NOTES / "design_review.md")
    with Store.open(tmp_path / "at.db") as store:
        ingest_folder(folder, store, IngestOptions(), clock)
        items = store.load_items()
    anita = find(items, "Anita Desai", "component API")
    rahul = find(items, "Rahul Mehta", "component API")
    assert anita.group_id is not None
    assert anita.group_id == rahul.group_id
    assert anita.id != rahul.id
    lena = find(items, "Lena Fischer", "user feedback")
    assert lena.collaborators == ["Priya"]
    assert lena.group_id is None
    tbd = [i for i in items if i.owner_status is OwnerStatus.UNASSIGNED]
    assert sorted(i.owner_raw or "" for i in tbd) == ["Everyone", "TBD"]
    everyone = next(i for i in tbd if i.owner_raw == "Everyone")
    assert everyone.due_status is DueStatus.UNRESOLVED
    assert everyone.due_raw == "before the next review"


def test_roster_matches_reported(tmp_path: Path) -> None:
    folder = folder_with(tmp_path, NOTES / "no_attendees.md", NOTES / "offsite_messy.md")
    with Store.open(tmp_path / "at.db") as store:
        report = ingest_folder(folder, store, IngestOptions(), clock)
        items = store.load_items()
    assert "no_attendees.md: Sam → Sam Okafor (via other notes)" in report.roster_matches
    assert (
        "no_attendees.md: Rahul → ambiguous [Rahul Mehta, Rahul Verma] (via other notes)"
        in report.roster_matches
    )
    rebase = next(i for i in items if "rebase" in i.task)
    assert rebase.owner_status is OwnerStatus.AMBIGUOUS
    assert rebase.owner_candidates == ["Rahul Mehta", "Rahul Verma"]
    assert any(w.code == "MISSING_ATTENDEES" for w in report.warnings)


def test_ambiguous_items_and_possible_duplicate(tmp_path: Path) -> None:
    folder = tmp_path / "n"
    folder.mkdir()
    both = "Priya Nair, Priya Shah"
    write_note(folder, "a.md", "2026-09-01", both, "- [ ] Priya to send the slides")
    write_note(folder, "b.md", "2026-09-02", both, "- [ ] Priya N. to send the slides")
    with Store.open(tmp_path / "at.db") as store:
        report = ingest_folder(folder, store, IngestOptions(), clock)
        items = store.load_items()
    assert [i.owner_status for i in items] == [OwnerStatus.AMBIGUOUS, OwnerStatus.RESOLVED]
    assert any(w.code == "POSSIBLE_DUPLICATE" for w in report.warnings)


def test_since_filters_and_skips(tmp_path: Path) -> None:
    with Store.open(tmp_path / "at.db") as store:
        report = ingest_folder(DUPES, store, IngestOptions(since=date(2026, 9, 8)), clock)
    assert report.files_filtered == 1
    assert report.files_parsed == 2


def test_missing_folder_raises(tmp_path: Path) -> None:
    with Store.open(tmp_path / "at.db") as store, pytest.raises(ConfigError):
        ingest_folder(tmp_path / "nope", store, IngestOptions(), clock)


def test_due_kept_when_later_occurrence_has_none(tmp_path: Path) -> None:
    folder = tmp_path / "n"
    folder.mkdir()
    write_note(
        folder, "a.md", "2026-09-03", "Rahul Verma", "- [ ] Rahul to review the doc by Monday"
    )
    write_note(folder, "b.md", "2026-09-17", "Rahul Verma", "- [ ] Rahul to review the doc")
    with Store.open(tmp_path / "at.db") as store:
        report = ingest_folder(folder, store, IngestOptions(), clock)
        (item,) = store.load_items()
    assert item.due_date == date(2026, 9, 7)
    assert (report.items_new, report.items_merged) == (1, 1)
