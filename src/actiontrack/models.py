"""Domain models, enums and errors (pure; no I/O)."""

from __future__ import annotations

from datetime import date, datetime
from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class OwnerStatus(StrEnum):
    RESOLVED = "resolved"
    AMBIGUOUS = "ambiguous"
    UNASSIGNED = "unassigned"
    UNKNOWN = "unknown"  # R14 / P5: named owner that matches nobody


class DueStatus(StrEnum):
    RESOLVED = "resolved"
    NONE = "none"
    UNRESOLVED = "unresolved"


class Status(StrEnum):
    OPEN = "open"
    DONE = "done"


class CompletedBy(StrEnum):
    CLI = "cli"
    NOTE = "note"


UNASSIGNED = "unassigned"

Severity = Literal["error", "warning", "info"]


class _Model(BaseModel):
    model_config = ConfigDict(frozen=False, extra="forbid")


class SourceRef(_Model):
    """One occurrence of an item in a meeting note."""

    file: str
    meeting_date: date
    line: int
    raw_line: str
    checked: bool


class Meeting(_Model):
    file: str
    date: date
    title: str | None = None
    attendees: list[str] = Field(default_factory=list)


class ActionItem(_Model):
    id: str
    fingerprint: str
    group_id: str | None = None
    owner_raw: str | None = None
    owner: str = UNASSIGNED
    owner_email: str | None = None
    owner_status: OwnerStatus = OwnerStatus.UNASSIGNED
    owner_candidates: list[str] = Field(default_factory=list)
    collaborators: list[str] = Field(default_factory=list)
    task: str
    due_raw: str | None = None
    due_date: date | None = None
    due_status: DueStatus = DueStatus.NONE
    status: Status = Status.OPEN
    source_files: list[SourceRef] = Field(default_factory=list)
    first_seen: date
    last_seen: date
    completed_at: date | None = None
    completed_by: CompletedBy | None = None

    def is_overdue(self, today: date) -> bool:
        """R25: open, has a due date, and the due date is before today. Never stored."""
        return self.status is Status.OPEN and self.due_date is not None and self.due_date < today


class Issue(_Model):
    """A skip reason or warning tied to a file (and optionally a line)."""

    file: str
    code: str
    message: str
    line: int | None = None
    hint: str | None = None
    severity: Severity = "warning"


class IngestReport(_Model):
    folder: str = ""
    files_scanned: int = 0
    files_parsed: int = 0
    files_filtered: int = 0
    skipped: list[Issue] = Field(default_factory=list)
    warnings: list[Issue] = Field(default_factory=list)
    items_new: int = 0
    items_merged: int = 0
    items_updated: int = 0
    items_unchanged: int = 0
    roster_matches: list[str] = Field(default_factory=list)
    elapsed_ms: int = 0

    @property
    def malformed(self) -> list[Issue]:
        """Skipped files that count against --strict (everything except NOT_MARKDOWN)."""
        return [i for i in self.skipped if i.code != "NOT_MARKDOWN"]


class AuditEntry(_Model):
    item_id: str
    at: datetime
    actor: str
    action: str
    old_status: str | None = None
    new_status: str
    detail: str | None = None


# --------------------------------------------------------------------------- errors


class ActionTrackError(Exception):
    """Base for all expected errors; carries the process exit code (design §9)."""

    exit_code = 1

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


class AbortedError(ActionTrackError):
    exit_code = 1


class ConfigError(ActionTrackError):
    exit_code = 2


class AmbiguousOwnerError(ActionTrackError):
    exit_code = 3

    def __init__(self, name: str, candidates: list[str]) -> None:
        self.name = name
        self.candidates = candidates
        joined = ", ".join(candidates)
        example = candidates[0] if candidates else name
        super().__init__(f'"{name}" is ambiguous: {joined}. Use the full name, e.g. "{example}".')


class ItemNotFoundError(ActionTrackError):
    exit_code = 4

    def __init__(self, item_id: str) -> None:
        super().__init__(f"No item with id {item_id!r}. Run `actiontrack list` to see ids.")


class UnknownOwnerError(ActionTrackError):
    exit_code = 4

    def __init__(self, name: str) -> None:
        super().__init__(
            f'No known person matches "{name}". Check the spelling, or add them to people.yaml.'
        )


class GmailError(ActionTrackError):
    exit_code = 5


class StrictModeError(ActionTrackError):
    exit_code = 6


class ForbiddenToolError(ActionTrackError):
    """Raised before any non-allowlisted Gmail tool could be called (R30)."""

    exit_code = 7

    def __init__(self, tool: str) -> None:
        self.tool = tool
        super().__init__(
            f"Refusing to call Gmail tool {tool!r}: actiontrack only creates drafts, never sends."
        )
