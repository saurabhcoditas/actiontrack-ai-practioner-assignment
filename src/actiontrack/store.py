"""SQLite storage: schema, migrations (PRAGMA user_version), items, sources, audit log.

The only module that touches the database.
"""

from __future__ import annotations

import json
import sqlite3
from collections.abc import Iterable
from datetime import date, datetime
from pathlib import Path
from types import TracebackType
from typing import Any, Self

from actiontrack.models import (
    ActionItem,
    AuditEntry,
    CompletedBy,
    ConfigError,
    ItemNotFoundError,
    Meeting,
    SourceRef,
    Status,
)

MIGRATIONS: tuple[str, ...] = (
    """
    CREATE TABLE items (
      id TEXT PRIMARY KEY, seq INTEGER NOT NULL UNIQUE,
      fingerprint TEXT NOT NULL, owner_key TEXT NOT NULL, norm_task TEXT NOT NULL, group_id TEXT,
      owner_raw TEXT, owner TEXT NOT NULL, owner_email TEXT, owner_status TEXT NOT NULL,
      owner_candidates TEXT NOT NULL DEFAULT '[]', collaborators TEXT NOT NULL DEFAULT '[]',
      task TEXT NOT NULL, due_raw TEXT, due_date TEXT, due_status TEXT NOT NULL,
      due_source_date TEXT,
      status TEXT NOT NULL, status_source TEXT NOT NULL DEFAULT 'note',
      first_seen TEXT NOT NULL, last_seen TEXT NOT NULL, completed_at TEXT, completed_by TEXT);
    CREATE INDEX ix_items_owner_key ON items(owner_key);
    CREATE INDEX ix_items_group ON items(group_id);
    CREATE TABLE sources (
      item_id TEXT NOT NULL REFERENCES items(id) ON DELETE CASCADE, file TEXT NOT NULL,
      meeting_date TEXT NOT NULL, line INTEGER NOT NULL, raw_line TEXT NOT NULL,
      checked INTEGER NOT NULL,
      PRIMARY KEY (item_id, file, line));
    CREATE TABLE meetings (file TEXT PRIMARY KEY, date TEXT NOT NULL, title TEXT,
      attendees TEXT NOT NULL);
    CREATE TABLE people (name TEXT PRIMARY KEY);
    CREATE TABLE audit_log (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      item_id TEXT NOT NULL REFERENCES items(id) ON DELETE CASCADE,
      at TEXT NOT NULL, actor TEXT NOT NULL, action TEXT NOT NULL,
      old_status TEXT, new_status TEXT NOT NULL, detail TEXT);
    """,
)
SCHEMA_VERSION = len(MIGRATIONS)

_ITEM_COLUMNS = (
    "id, seq, fingerprint, owner_key, norm_task, group_id, owner_raw, owner, owner_email, "
    "owner_status, owner_candidates, collaborators, task, due_raw, due_date, due_status, "
    "due_source_date, status, status_source, first_seen, last_seen, completed_at, completed_by"
)


class ItemRecord(ActionItem):
    """ActionItem plus storage-only bookkeeping."""

    owner_key: str
    norm_task: str
    due_source_date: date | None = None
    status_source: str = "note"  # "note" or "cli": who set the current status (P8)

    def to_item(self) -> ActionItem:
        return ActionItem.model_validate(self.model_dump(include=set(ActionItem.model_fields)))


def _iso(value: date | None) -> str | None:
    return value.isoformat() if value else None


def _date(value: str | None) -> date | None:
    return date.fromisoformat(value) if value else None


def _seq(item_id: str) -> int:
    return int(item_id.rsplit("-", 1)[-1])


class Store:
    def __init__(self, conn: sqlite3.Connection) -> None:
        self.conn = conn
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA foreign_keys = ON")

    @classmethod
    def open(cls, path: Path) -> Store:
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            conn = sqlite3.connect(path)
            conn.execute("PRAGMA user_version").fetchone()
        except (OSError, sqlite3.DatabaseError) as exc:
            raise ConfigError(f"Cannot open database {path}: {exc}") from exc
        store = cls(conn)
        store.migrate()
        return store

    def __enter__(self) -> Self:
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        if exc_type is not None:
            self.conn.rollback()
        self.conn.close()

    # ------------------------------------------------------------------ schema

    def schema_version(self) -> int:
        return int(self.conn.execute("PRAGMA user_version").fetchone()[0])

    def migrate(self) -> None:
        current = self.schema_version()
        for number, script in enumerate(MIGRATIONS, start=1):
            if number <= current:
                continue
            with self.conn:
                self.conn.executescript(
                    f"BEGIN;\n{script}\nPRAGMA user_version = {number};\nCOMMIT;"
                )

    def commit(self) -> None:
        self.conn.commit()

    def rollback(self) -> None:
        self.conn.rollback()

    # ------------------------------------------------------------------ items

    def next_seq(self) -> int:
        row = self.conn.execute("SELECT COALESCE(MAX(seq), 0) + 1 FROM items").fetchone()
        return int(row[0])

    def _item_params(self, item: ItemRecord) -> dict[str, Any]:
        return {
            "id": item.id,
            "seq": _seq(item.id),
            "fingerprint": item.fingerprint,
            "owner_key": item.owner_key,
            "norm_task": item.norm_task,
            "group_id": item.group_id,
            "owner_raw": item.owner_raw,
            "owner": item.owner,
            "owner_email": item.owner_email,
            "owner_status": item.owner_status.value,
            "owner_candidates": json.dumps(item.owner_candidates),
            "collaborators": json.dumps(item.collaborators),
            "task": item.task,
            "due_raw": item.due_raw,
            "due_date": _iso(item.due_date),
            "due_status": item.due_status.value,
            "due_source_date": _iso(item.due_source_date),
            "status": item.status.value,
            "status_source": item.status_source,
            "first_seen": _iso(item.first_seen),
            "last_seen": _iso(item.last_seen),
            "completed_at": _iso(item.completed_at),
            "completed_by": item.completed_by.value if item.completed_by else None,
        }

    def insert_item(self, item: ItemRecord) -> None:
        params = self._item_params(item)
        placeholders = ", ".join(f":{name}" for name in params)
        self.conn.execute(f"INSERT INTO items ({_ITEM_COLUMNS}) VALUES ({placeholders})", params)

    def update_item(self, item: ItemRecord) -> None:
        params = self._item_params(item)
        assignments = ", ".join(f"{name} = :{name}" for name in params if name not in ("id", "seq"))
        self.conn.execute(f"UPDATE items SET {assignments} WHERE id = :id", params)

    def add_source(self, item_id: str, source: SourceRef) -> bool:
        cursor = self.conn.execute(
            "INSERT OR IGNORE INTO sources (item_id, file, meeting_date, line, raw_line, checked) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (
                item_id,
                source.file,
                source.meeting_date.isoformat(),
                source.line,
                source.raw_line,
                int(source.checked),
            ),
        )
        return cursor.rowcount == 1

    def _sources(self, item_ids: Iterable[str] | None = None) -> dict[str, list[SourceRef]]:
        sql = "SELECT * FROM sources"
        params: list[str] = []
        if item_ids is not None:
            ids = list(item_ids)
            sql += f" WHERE item_id IN ({', '.join('?' for _ in ids)})"
            params = ids
        sql += " ORDER BY meeting_date, file, line"
        grouped: dict[str, list[SourceRef]] = {}
        for row in self.conn.execute(sql, params):
            grouped.setdefault(row["item_id"], []).append(
                SourceRef(
                    file=row["file"],
                    meeting_date=date.fromisoformat(row["meeting_date"]),
                    line=row["line"],
                    raw_line=row["raw_line"],
                    checked=bool(row["checked"]),
                )
            )
        return grouped

    def _record(self, row: sqlite3.Row, sources: list[SourceRef]) -> ItemRecord:
        return ItemRecord(
            id=row["id"],
            fingerprint=row["fingerprint"],
            owner_key=row["owner_key"],
            norm_task=row["norm_task"],
            group_id=row["group_id"],
            owner_raw=row["owner_raw"],
            owner=row["owner"],
            owner_email=row["owner_email"],
            owner_status=row["owner_status"],
            owner_candidates=json.loads(row["owner_candidates"]),
            collaborators=json.loads(row["collaborators"]),
            task=row["task"],
            due_raw=row["due_raw"],
            due_date=_date(row["due_date"]),
            due_status=row["due_status"],
            due_source_date=_date(row["due_source_date"]),
            status=row["status"],
            status_source=row["status_source"],
            source_files=sources,
            first_seen=date.fromisoformat(row["first_seen"]),
            last_seen=date.fromisoformat(row["last_seen"]),
            completed_at=_date(row["completed_at"]),
            completed_by=row["completed_by"],
        )

    def load_items(self) -> list[ItemRecord]:
        rows = self.conn.execute(f"SELECT {_ITEM_COLUMNS} FROM items ORDER BY seq").fetchall()
        sources = self._sources()
        return [self._record(row, sources.get(row["id"], [])) for row in rows]

    def get_item(self, item_id: str) -> ItemRecord:
        normalised = item_id.strip().upper()
        if normalised.isdigit():
            normalised = f"AT-{int(normalised):04d}"
        row = self.conn.execute(
            f"SELECT {_ITEM_COLUMNS} FROM items WHERE id = ?", (normalised,)
        ).fetchone()
        if row is None:
            raise ItemNotFoundError(item_id)
        return self._record(row, self._sources([normalised]).get(normalised, []))

    def items_in_group(self, group_id: str) -> list[ItemRecord]:
        rows = self.conn.execute(
            f"SELECT {_ITEM_COLUMNS} FROM items WHERE group_id = ? ORDER BY seq", (group_id,)
        ).fetchall()
        sources = self._sources(row["id"] for row in rows)
        return [self._record(row, sources.get(row["id"], [])) for row in rows]

    # ------------------------------------------------------------------ meetings / people

    def upsert_meeting(self, meeting: Meeting) -> None:
        self.conn.execute(
            "INSERT INTO meetings (file, date, title, attendees) VALUES (?, ?, ?, ?) "
            "ON CONFLICT(file) DO UPDATE SET date = excluded.date, title = excluded.title, "
            "attendees = excluded.attendees",
            (meeting.file, meeting.date.isoformat(), meeting.title, json.dumps(meeting.attendees)),
        )

    def meetings(self) -> list[Meeting]:
        return [
            Meeting(
                file=row["file"],
                date=date.fromisoformat(row["date"]),
                title=row["title"],
                attendees=json.loads(row["attendees"]),
            )
            for row in self.conn.execute("SELECT * FROM meetings ORDER BY date, file")
        ]

    def upsert_people(self, names: Iterable[str]) -> None:
        self.conn.executemany(
            "INSERT OR IGNORE INTO people (name) VALUES (?)", [(n,) for n in names]
        )

    def people_names(self) -> list[str]:
        return [row[0] for row in self.conn.execute("SELECT name FROM people ORDER BY name")]

    # ------------------------------------------------------------------ audit (R44)

    def add_audit(self, entry: AuditEntry) -> None:
        self.conn.execute(
            "INSERT INTO audit_log (item_id, at, actor, action, old_status, new_status, detail) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (
                entry.item_id,
                entry.at.isoformat(),
                entry.actor,
                entry.action,
                entry.old_status,
                entry.new_status,
                entry.detail,
            ),
        )

    def audit_for(self, item_id: str) -> list[AuditEntry]:
        return [
            AuditEntry(
                item_id=row["item_id"],
                at=datetime.fromisoformat(row["at"]),
                actor=row["actor"],
                action=row["action"],
                old_status=row["old_status"],
                new_status=row["new_status"],
                detail=row["detail"],
            )
            for row in self.conn.execute(
                "SELECT * FROM audit_log WHERE item_id = ? ORDER BY id", (item_id,)
            )
        ]

    # ------------------------------------------------------------------ CLI status changes

    def mark_done(self, item_id: str, today: date, at: datetime) -> tuple[ItemRecord, bool]:
        """R26: open → done (completed_by=cli). Already done → unchanged."""
        item = self.get_item(item_id)
        if item.status is Status.DONE:
            return item, False
        item.status = Status.DONE
        item.completed_at = today
        item.completed_by = CompletedBy.CLI
        item.status_source = "cli"
        self.update_item(item)
        self.add_audit(
            AuditEntry(
                item_id=item.id,
                at=at,
                actor="cli",
                action="done",
                old_status="open",
                new_status="done",
                detail="actiontrack done",
            )
        )
        self.commit()
        return item, True

    def reopen(self, item_id: str, at: datetime) -> tuple[ItemRecord, bool]:
        """R35: done → open, clearing completion fields. Already open → unchanged."""
        item = self.get_item(item_id)
        if item.status is Status.OPEN:
            return item, False
        item.status = Status.OPEN
        item.completed_at = None
        item.completed_by = None
        item.status_source = "cli"
        self.update_item(item)
        self.add_audit(
            AuditEntry(
                item_id=item.id,
                at=at,
                actor="cli",
                action="reopen",
                old_status="done",
                new_status="open",
                detail="actiontrack reopen",
            )
        )
        self.commit()
        return item, True
