"""Meeting-note parser: file → ParsedNote, or Issue when the file is skipped.

Deterministic rules only (see .claude/skills/meeting-note-parsing/SKILL.md).
"""

from __future__ import annotations

import unicodedata
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal

from actiontrack.models import Issue, Meeting

NOTE_SUFFIX = ".md"

ItemKind = Literal["checkbox", "action", "table"]


@dataclass(frozen=True)
class RawItem:
    """An action-item line before due/owner resolution."""

    line: int
    raw_line: str
    text: str
    checked: bool
    owner_raw: str | None
    task: str
    kind: ItemKind = "checkbox"
    due_text: str | None = None  # explicit Due column (tables)


@dataclass(frozen=True)
class ParsedNote:
    meeting: Meeting
    items: tuple[RawItem, ...] = ()
    warnings: tuple[Issue, ...] = ()
    unparsed: tuple[tuple[int, str], ...] = field(default=())  # candidates for --llm-assist


ParseResult = ParsedNote | Issue


# --------------------------------------------------------------------------- pre-checks (T4)


def _skip(file: str, code: str, message: str, *, severity: str = "error") -> Issue:
    return Issue(file=file, code=code, message=message, severity=severity)  # type: ignore[arg-type]


def read_note(path: Path) -> str | Issue:
    """Read and decode a note, or return the skip Issue (R19)."""
    name = path.name
    if path.suffix.lower() != NOTE_SUFFIX:
        return _skip(name, "NOT_MARKDOWN", "not a .md file; ignored", severity="info")
    try:
        data = path.read_bytes()
    except OSError as exc:
        return _skip(name, "READ_ERROR", f"cannot read file: {exc.strerror or exc}")
    if not data.strip():
        return _skip(name, "EMPTY_FILE", "file is empty")
    if b"\x00" in data:
        return _skip(name, "UNREADABLE_ENCODING", "not valid UTF-8 text (binary or corrupted)")
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        return _skip(name, "UNREADABLE_ENCODING", "not valid UTF-8 text (binary or corrupted)")
    return text


def split_lines(text: str) -> list[str]:
    """Strip BOM, normalise CRLF/CR and NFKC; keeps one entry per original line."""
    text = text.removeprefix("﻿").replace("\r\n", "\n").replace("\r", "\n")
    return [unicodedata.normalize("NFKC", line) for line in text.split("\n")]


def parse_file(path: Path) -> ParseResult:
    text = read_note(path)
    if isinstance(text, Issue):
        return text
    return parse_text(text, path.name)


def parse_text(text: str, filename: str) -> ParseResult:
    raise NotImplementedError  # implemented in T5/T6
