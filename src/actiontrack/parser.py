"""Meeting-note parser: file → ParsedNote, or Issue when the file is skipped.

Deterministic rules only (see .claude/skills/meeting-note-parsing/SKILL.md).
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field
from datetime import date, datetime
from pathlib import Path
from typing import Any, Literal

import yaml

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


# --------------------------------------------------------------------------- header (T5)

WEEKDAYS: dict[str, int] = {
    name: index
    for index, names in enumerate(
        [
            ("monday", "mon"),
            ("tuesday", "tue", "tues"),
            ("wednesday", "wed"),
            ("thursday", "thu", "thur", "thurs"),
            ("friday", "fri"),
            ("saturday", "sat"),
            ("sunday", "sun"),
        ]
    )
    for name in names
}
_DATE_FORMATS = ("%Y-%m-%d", "%d %B %Y", "%d %b %Y", "%B %d, %Y", "%b %d, %Y", "%B %d %Y")
_ORDINAL = re.compile(r"(?<=\d)(st|nd|rd|th)\b", re.IGNORECASE)
_WEEKDAY_PREFIX = re.compile(r"^(?P<wd>[A-Za-z]+),?\s+(?P<rest>.+)$")
_FILENAME_DATE = re.compile(r"^(\d{4}-\d{2}-\d{2})")
_TITLE = re.compile(r"^#\s+(?:Meeting:\s*)?(?P<title>\S.*?)\s*$")
_KEY_VALUE = re.compile(r"^(?P<key>date|attendees|title)\s*:\s*(?P<value>.*?)\s*$", re.I)


def _strptime_any(value: str) -> date | None:
    for fmt in _DATE_FORMATS:
        try:
            return datetime.strptime(value, fmt).date()
        except ValueError:
            continue
    return None


def parse_meeting_date(raw: str) -> tuple[date | None, bool]:
    """Explicit formats only (never fuzzy). Returns (date, weekday_mismatch)."""
    value = _ORDINAL.sub("", " ".join(raw.split()))
    direct = _strptime_any(value)
    if direct is not None:
        return direct, False
    match = _WEEKDAY_PREFIX.match(value)
    if match and match["wd"].lower() in WEEKDAYS:
        parsed = _strptime_any(match["rest"])
        if parsed is not None:
            return parsed, parsed.weekday() != WEEKDAYS[match["wd"].lower()]
    return None, False


def _split_attendees(value: Any) -> list[str]:
    if value is None:
        return []
    raw: list[str]
    if isinstance(value, list):
        raw = [str(v) for v in value]
    else:
        raw = str(value).strip().removeprefix("[").removesuffix("]").split(",")
    seen: list[str] = []
    for name in (" ".join(r.split()) for r in raw):
        if name and name not in seen:
            seen.append(name)
    return seen


@dataclass
class _Header:
    title: str | None = None
    date_raw: str | None = None
    date_value: date | None = None
    attendees: list[str] | None = None
    body_start: int = 0


def _read_front_matter(lines: list[str], filename: str) -> _Header | Issue | None:
    if not lines or lines[0].strip() != "---":
        return None
    close = next((i for i in range(1, len(lines)) if lines[i].strip() in ("---", "...")), None)
    bad = "front matter is not closed or not key: value"
    if close is None:
        return _skip(filename, "MALFORMED_FRONT_MATTER", bad)
    try:
        data = yaml.safe_load("\n".join(lines[1:close])) or {}
    except yaml.YAMLError:
        return _skip(filename, "MALFORMED_FRONT_MATTER", bad)
    if not isinstance(data, dict):
        return _skip(filename, "MALFORMED_FRONT_MATTER", bad)
    header = _Header(body_start=close + 1)
    lowered = {str(k).lower(): v for k, v in data.items()}
    if lowered.get("title") is not None:
        header.title = str(lowered["title"]).strip() or None
    raw_date = lowered.get("date")
    if isinstance(raw_date, datetime):
        header.date_value = raw_date.date()
    elif isinstance(raw_date, date):
        header.date_value = raw_date
    elif raw_date is not None:
        header.date_raw = str(raw_date)
    if "attendees" in lowered:
        header.attendees = _split_attendees(lowered["attendees"])
    return header


def _read_header(lines: list[str], filename: str) -> _Header | Issue:
    front = _read_front_matter(lines, filename)
    if isinstance(front, Issue):
        return front
    header = front or _Header()
    for line in lines[header.body_start :]:
        stripped = line.strip()
        if stripped.startswith("## "):
            break
        title = _TITLE.match(stripped)
        if title and header.title is None:
            header.title = title["title"]
            continue
        kv = _KEY_VALUE.match(stripped)
        if not kv:
            continue
        key, value = kv["key"].lower(), kv["value"]
        if key == "date" and header.date_raw is None and header.date_value is None:
            header.date_raw = value
        elif key == "attendees" and header.attendees is None:
            header.attendees = _split_attendees(value)
        elif key == "title" and header.title is None:
            header.title = value or None
    return header


def _filename_hint(filename: str) -> str | None:
    match = _FILENAME_DATE.match(filename)
    if not match:
        return None
    return f"filename suggests {match[1]}; shown as a hint only, not used (D3)"


def _warn(filename: str, code: str, message: str, line: int | None = None) -> Issue:
    return Issue(file=filename, code=code, message=message, line=line, severity="warning")


def parse_text(text: str, filename: str) -> ParseResult:
    lines = split_lines(text)
    header = _read_header(lines, filename)
    if isinstance(header, Issue):
        return header
    warnings: list[Issue] = []

    meeting_date = header.date_value
    if meeting_date is None:
        if header.date_raw is None or not header.date_raw.strip():
            issue = _skip(filename, "MISSING_DATE", "no meeting date found")
            return issue.model_copy(update={"hint": _filename_hint(filename)})
        meeting_date, mismatch = parse_meeting_date(header.date_raw)
        if meeting_date is None:
            issue = _skip(
                filename, "INVALID_DATE", f"cannot parse meeting date {header.date_raw!r}"
            )
            return issue.model_copy(update={"hint": _filename_hint(filename)})
        if mismatch:
            warnings.append(
                _warn(
                    filename,
                    "DATE_WEEKDAY_MISMATCH",
                    f"weekday in {header.date_raw!r} does not match the date; date used",
                )
            )

    file_date = _FILENAME_DATE.match(filename)
    if file_date and file_date[1] != meeting_date.isoformat():
        warnings.append(
            _warn(
                filename,
                "DATE_FILENAME_MISMATCH",
                f"header date {meeting_date} differs from filename; header wins",
            )
        )
    if header.title is None:
        warnings.append(_warn(filename, "MISSING_TITLE", "no meeting title"))
    if not header.attendees:
        warnings.append(_warn(filename, "MISSING_ATTENDEES", "no attendee list"))

    meeting = Meeting(
        file=filename, date=meeting_date, title=header.title, attendees=header.attendees or []
    )
    items, item_warnings, unparsed = extract_items(lines, header.body_start, filename)
    warnings.extend(item_warnings)
    if not items:
        warnings.append(_warn(filename, "NO_ACTION_ITEMS", "no action items found"))
    return ParsedNote(
        meeting=meeting, items=tuple(items), warnings=tuple(warnings), unparsed=tuple(unparsed)
    )


# --------------------------------------------------------------------------- items (T6)

_CHECKBOX = re.compile(
    r"^[ \t]*(?:[-*+]|\d+[.)])[ \t]*\[(?P<mark>[ xX])\](?:[ \t]+(?P<text>\S.*?))?[ \t]*$"
)
_LOOSE_CHECKBOX = re.compile(r"^\s*(?:[-*+]|\d+[.)])?\s*\[\s*[xX]?\s*\]")
_ACTION = re.compile(r"^\s*ACTION\s*:\s*(?P<text>\S.*?)\s*$", re.IGNORECASE)
_TABLE_SEPARATOR = re.compile(r"^\|?\s*:?-{2,}")
_EMPHASIS = re.compile(r"\*\*|__|`")

_NAME = r"[A-Z][\w'’.-]*"
_GROUP = r"(?i:everyone|everybody|team|all|tbd|tba|someone|somebody|nobody)"
_TOKEN = rf"(?:@[\w.-]+|[\w.+-]+@[\w-]+(?:\.[\w-]+)+|{_GROUP}|{_NAME}|&|and)"
_OWNER_TO = re.compile(
    rf"^(?P<owner>{_TOKEN}(?:\s+{_TOKEN}){{0,4}}(?:\s*\(with\s+[^)]+\))?)\s+to\s+(?P<task>\S.*)$"
)
_OWNER_COLON = re.compile(
    rf"^(?P<owner>@[\w.-]+|{_NAME}(?:\s+{_NAME}){{0,2}})\s*:\s+(?P<task>\S.*)$"
)
_DONE_STATUS = frozenset({"done", "x", "[x]", "yes", "complete", "completed", "✓", "✔"})


def strip_emphasis(text: str) -> str:
    return " ".join(_EMPHASIS.sub("", text).split())


def split_owner(text: str) -> tuple[str | None, str]:
    """R5: '<Owner> to <task>', '@handle: <task>', '<Owner>: <task>'; otherwise no owner."""
    clean = strip_emphasis(text)
    for pattern in (_OWNER_TO, _OWNER_COLON):
        match = pattern.match(clean)
        if match and match["owner"].split()[0].lower() not in ("&", "and"):
            return match["owner"], match["task"].strip()
    return None, clean


def _strip_comments(line: str, in_comment: bool) -> tuple[str, bool]:
    visible = ""
    rest = line
    while rest:
        if in_comment:
            end = rest.find("-->")
            if end == -1:
                return visible, True
            rest, in_comment = rest[end + 3 :], False
            continue
        start = rest.find("<!--")
        if start == -1:
            return visible + rest, False
        visible += rest[:start]
        rest, in_comment = rest[start + 4 :], True
    return visible, in_comment


def _cells(row: str) -> list[str]:
    return [c.strip() for c in row.strip().strip("|").split("|")]


@dataclass
class _Table:
    owner: int
    task: int
    due: int | None
    status: int | None


def _table_header(cells: list[str]) -> _Table | None:
    lowered = [c.lower() for c in cells]
    owner = next((i for i, c in enumerate(lowered) if c == "owner"), None)
    task = next((i for i, c in enumerate(lowered) if c in ("action", "task", "action item")), None)
    if owner is None or task is None:
        return None
    due = next((i for i, c in enumerate(lowered) if c in ("due", "due date", "deadline")), None)
    status = next((i for i, c in enumerate(lowered) if c in ("status", "done")), None)
    return _Table(owner=owner, task=task, due=due, status=status)


def _cell(cells: list[str], index: int | None) -> str:
    if index is None or index >= len(cells):
        return ""
    return strip_emphasis(cells[index])


def extract_items(
    lines: list[str], start: int, filename: str
) -> tuple[list[RawItem], list[Issue], list[tuple[int, str]]]:
    """R3/R4: item lines outside blockquotes, fenced code, HTML comments and front matter."""
    items: list[RawItem] = []
    warnings: list[Issue] = []
    unparsed: list[tuple[int, str]] = []
    fence: str | None = None
    in_comment = False
    table: _Table | None = None

    for index in range(start, len(lines)):
        number, original = index + 1, lines[index]
        stripped = original.strip()
        if fence is not None:
            if stripped.startswith(fence):
                fence = None
            continue
        if not in_comment and stripped.startswith(("```", "~~~")):
            fence = stripped[:3]
            table = None
            continue
        visible, in_comment = _strip_comments(original, in_comment)
        if visible.lstrip().startswith(">"):
            continue
        row = visible.strip()

        if row.startswith("|"):
            cells = _cells(row)
            if table is None:
                table = _table_header(cells)
                continue
            if _TABLE_SEPARATOR.match(row):
                continue
            task = _cell(cells, table.task)
            if task:
                owner = _cell(cells, table.owner).lstrip("@") or None
                items.append(
                    RawItem(
                        line=number,
                        raw_line=stripped,
                        text=task,
                        checked=_cell(cells, table.status).lower() in _DONE_STATUS,
                        owner_raw=owner,
                        task=task,
                        kind="table",
                        due_text=_cell(cells, table.due) or None,
                    )
                )
            continue
        table = None

        checkbox = _CHECKBOX.match(row)
        action = None if checkbox else _ACTION.match(row)
        if checkbox is None and action is None:
            if _LOOSE_CHECKBOX.match(row):
                unparsed.append((number, stripped))
                warnings.append(
                    _warn(
                        filename,
                        "UNPARSED_ITEM_LINE",
                        "looks like an action item but does not match the checkbox pattern",
                        number,
                    )
                )
            continue
        raw_text = (checkbox["text"] if checkbox else action["text"] if action else None) or ""
        text = strip_emphasis(raw_text)
        if not text:
            warnings.append(_warn(filename, "EMPTY_ITEM", "checkbox without text", number))
            continue
        owner_raw, task = split_owner(text)
        if owner_raw is None:
            unparsed.append((number, stripped))
        items.append(
            RawItem(
                line=number,
                raw_line=stripped,
                text=text,
                checked=bool(checkbox and checkbox["mark"] in "xX"),
                owner_raw=owner_raw,
                task=task,
                kind="checkbox" if checkbox else "action",
            )
        )
    return items, warnings, unparsed
