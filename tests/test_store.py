from __future__ import annotations

import sqlite3
from datetime import UTC, date, datetime
from pathlib import Path

import pytest

from actiontrack.models import (
    AuditEntry,
    CompletedBy,
    DueStatus,
    ItemNotFoundError,
    Meeting,
    OwnerStatus,
    SourceRef,
    Status,
)
from actiontrack.store import SCHEMA_VERSION, ItemRecord, Store


def record(seq: int = 1, **overrides: object) -> ItemRecord:
    base: dict[str, object] = {
        "id": f"AT-{seq:04d}",
        "fingerprint": f"fp{seq}",
        "owner_key": "Priya Nair",
        "norm_task": "send revised quote acme",
        "owner_raw": "Priya",
        "owner": "Priya Nair",
        "owner_email": None,
        "owner_status": OwnerStatus.RESOLVED,
        "owner_candidates": [],
        "collaborators": ["Lena"],
        "task": "send the revised quote to Acme",
        "due_raw": "by Friday",
        "due_date": date(2026, 9, 4),
        "due_status": DueStatus.RESOLVED,
        "due_source_date": date(2026, 9, 1),
        "status": Status.OPEN,
        "first_seen": date(2026, 9, 1),
        "last_seen": date(2026, 9, 1),
        "group_id": None,
    }
    base.update(overrides)
    return ItemRecord.model_validate(base)


SOURCE = SourceRef(
    file="2026-09-01-quote-portal-kickoff.md",
    meeting_date=date(2026, 9, 1),
    line=9,
    raw_line="- [ ] Priya to send the revised quote to Acme by Friday",
    checked=False,
)


def test_migrate_idempotent(tmp_path: Path) -> None:
    path = tmp_path / "nested" / "at.db"
    with Store.open(path) as store:
        assert store.schema_version() == SCHEMA_VERSION
    with Store.open(path) as store:  # second open: no error, same version
        assert store.schema_version() == SCHEMA_VERSION
    tables = {
        row[0]
        for row in sqlite3.connect(path).execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        )
    }
    assert {"items", "sources", "meetings", "people", "audit_log"} <= tables


def test_insert_and_load_item(tmp_path: Path) -> None:
    with Store.open(tmp_path / "at.db") as store:
        rec = record()
        store.insert_item(rec)
        assert store.add_source(rec.id, SOURCE) is True
        assert store.add_source(rec.id, SOURCE) is False  # (item, file, line) already known
        store.commit()
        loaded = store.get_item("AT-0001")
        assert loaded.task == rec.task
        assert loaded.source_files == [SOURCE]
        assert loaded.collaborators == ["Lena"]
        assert loaded.due_source_date == date(2026, 9, 1)
        assert loaded.to_item().model_dump().keys() == rec.to_item().model_dump().keys()

        loaded.status = Status.DONE
        loaded.completed_at = date(2026, 9, 15)
        loaded.completed_by = CompletedBy.NOTE
        store.update_item(loaded)
        store.commit()
        again = store.get_item("AT-0001")
        assert again.status is Status.DONE
        assert again.completed_by is CompletedBy.NOTE
        assert [i.id for i in store.load_items()] == ["AT-0001"]


def test_get_unknown_item_raises(tmp_path: Path) -> None:
    with Store.open(tmp_path / "at.db") as store, pytest.raises(ItemNotFoundError):
        store.get_item("AT-9999")


def test_next_id_sequence(tmp_path: Path) -> None:
    with Store.open(tmp_path / "at.db") as store:
        assert store.next_seq() == 1
        store.insert_item(record(1))
        store.insert_item(record(2, group_id="G-1"))
        store.insert_item(record(3, group_id="G-1"))
        assert store.next_seq() == 4
        assert [i.id for i in store.items_in_group("G-1")] == ["AT-0002", "AT-0003"]


def test_audit_entries(tmp_path: Path) -> None:
    with Store.open(tmp_path / "at.db") as store:
        store.insert_item(record())
        entry = AuditEntry(
            item_id="AT-0001",
            at=datetime(2026, 10, 15, 9, 30, tzinfo=UTC),
            actor="cli",
            action="done",
            old_status="open",
            new_status="done",
            detail=None,
        )
        store.add_audit(entry)
        store.commit()
        assert store.audit_for("AT-0001") == [entry]


def test_meetings_and_people(tmp_path: Path) -> None:
    with Store.open(tmp_path / "at.db") as store:
        meeting = Meeting(
            file="a.md", date=date(2026, 9, 1), title="A", attendees=["Sam Okafor", "Priya Nair"]
        )
        store.upsert_meeting(meeting)
        store.upsert_meeting(meeting)
        store.upsert_people(["Sam Okafor", "Priya Nair", "Sam Okafor"])
        store.commit()
        assert store.people_names() == ["Priya Nair", "Sam Okafor"]
        assert store.meetings() == [meeting]
