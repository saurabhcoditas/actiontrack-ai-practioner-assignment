from __future__ import annotations

from datetime import date
from pathlib import Path

import pytest

from actiontrack.models import Issue
from actiontrack.parser import ParsedNote, parse_file, parse_meeting_date, read_note, split_lines
from tests.conftest import MALFORMED, NOTES

# --------------------------------------------------------------------------- T4 pre-checks


@pytest.mark.parametrize(
    ("name", "code"),
    [
        ("empty.md", "EMPTY_FILE"),
        ("binary.md", "UNREADABLE_ENCODING"),
        ("not_markdown.txt", "NOT_MARKDOWN"),
    ],
)
def test_skip_codes(name: str, code: str) -> None:
    result = parse_file(MALFORMED / name)
    assert isinstance(result, Issue)
    assert result.code == code
    assert result.file == name
    assert result.message


def test_not_markdown_is_info_severity() -> None:
    result = parse_file(MALFORMED / "not_markdown.txt")
    assert isinstance(result, Issue)
    assert result.severity == "info"


def test_read_error(tmp_path: Path) -> None:
    result = parse_file(tmp_path / "missing.md")
    assert isinstance(result, Issue)
    assert result.code == "READ_ERROR"


def test_whitespace_only_is_empty(tmp_path: Path) -> None:
    note = tmp_path / "blank.md"
    note.write_text("  \n\n\t\n", encoding="utf-8")
    result = parse_file(note)
    assert isinstance(result, Issue)
    assert result.code == "EMPTY_FILE"


def test_nul_byte_is_unreadable(tmp_path: Path) -> None:
    note = tmp_path / "nul.md"
    note.write_bytes(b"# Meeting: x\nDate: 2026-09-01\x00\n")
    result = parse_file(note)
    assert isinstance(result, Issue)
    assert result.code == "UNREADABLE_ENCODING"


def test_crlf_and_bom_normalised() -> None:
    lines = split_lines("﻿# Meeting: A\r\nDate: 2026-10-02\r\nx\ry")
    assert lines == ["# Meeting: A", "Date: 2026-10-02", "x", "y"]


def test_crlf_file_decodes() -> None:
    text = read_note(NOTES / "crlf_mixed_bullets.md")
    assert isinstance(text, str)
    assert split_lines(text)[0] == "# Meeting: Finance sync"
    assert "—" in text  # UTF-8 em dash preserved


# --------------------------------------------------------------------------- T5 header


def _note(result: object) -> ParsedNote:
    assert isinstance(result, ParsedNote), result
    return result


@pytest.mark.parametrize(
    ("name", "title", "day", "attendees"),
    [
        (
            "basic_iso.md",
            "Quote portal kickoff",
            date(2026, 9, 1),
            ["Priya Nair", "Rahul Mehta", "Anita Desai", "Sam Okafor"],
        ),
        ("long_date.md", "QA and billing standup", date(2026, 9, 9), None),
        ("weekday_date.md", "Onboarding flow design", date(2026, 9, 14), None),
        (
            "front_matter.md",
            "Team standup",
            date(2026, 9, 16),
            ["Anita Desai", "Lena Fischer", "Meera Iyer"],
        ),
        ("decoy_blockquote.md", "Incident review: billing double-charge", date(2026, 9, 21), None),
        ("crlf_mixed_bullets.md", "Finance sync", date(2026, 10, 2), None),
    ],
)
def test_header_formats(name: str, title: str, day: date, attendees: list[str] | None) -> None:
    note = _note(parse_file(NOTES / name))
    assert note.meeting.title == title
    assert note.meeting.date == day
    assert note.meeting.file == name
    if attendees is not None:
        assert note.meeting.attendees == attendees
    assert not any(w.code == "DATE_WEEKDAY_MISMATCH" for w in note.warnings)


def test_invalid_date_skipped_with_filename_hint() -> None:
    result = parse_file(MALFORMED / "2026-10-03-bad_date.md")
    assert isinstance(result, Issue)
    assert result.code == "INVALID_DATE"
    assert "sometime last week" in result.message
    assert result.hint is not None
    assert "2026-10-03" in result.hint
    assert "not used" in result.hint


def test_missing_date_skipped() -> None:
    result = parse_file(MALFORMED / "no_header.md")
    assert isinstance(result, Issue)
    assert result.code == "MISSING_DATE"
    assert result.hint is None  # filename has no date


def test_missing_attendees_warning() -> None:
    note = _note(parse_file(NOTES / "no_attendees.md"))
    assert note.meeting.attendees == []
    warning = next(w for w in note.warnings if w.code == "MISSING_ATTENDEES")
    assert warning.message == "no attendee list"


def test_malformed_front_matter(tmp_path: Path) -> None:
    unclosed = tmp_path / "unclosed.md"
    unclosed.write_text("---\ntitle: x\ndate: 2026-09-01\n\n- [ ] Sam to do it\n", encoding="utf-8")
    bad_yaml = tmp_path / "bad.md"
    bad_yaml.write_text("---\ntitle: [unterminated\n---\n", encoding="utf-8")
    for path in (unclosed, bad_yaml):
        result = parse_file(path)
        assert isinstance(result, Issue)
        assert result.code == "MALFORMED_FRONT_MATTER"


def test_weekday_mismatch_and_missing_title(tmp_path: Path) -> None:
    note_path = tmp_path / "x.md"
    note_path.write_text(
        "Date: Friday, 14 September 2026\nAttendees: Sam Okafor\n\n- [ ] Sam to do it\n",
        encoding="utf-8",
    )
    note = _note(parse_file(note_path))
    assert note.meeting.date == date(2026, 9, 14)
    codes = {w.code for w in note.warnings}
    assert {"DATE_WEEKDAY_MISMATCH", "MISSING_TITLE"} <= codes


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("2026-09-01", date(2026, 9, 1)),
        ("9 September 2026", date(2026, 9, 9)),
        ("9 Sep 2026", date(2026, 9, 9)),
        ("Monday, 14 September 2026", date(2026, 9, 14)),
        ("Monday 14 September 2026", date(2026, 9, 14)),
        ("September 9, 2026", date(2026, 9, 9)),
        ("sometime last week", None),
        ("2026-02-30", None),
    ],
)
def test_parse_meeting_date(raw: str, expected: date | None) -> None:
    assert parse_meeting_date(raw)[0] == expected


def test_filename_date_mismatch_warning(tmp_path: Path) -> None:
    path = tmp_path / "2026-09-02-x.md"
    path.write_text("# Meeting: X\nDate: 2026-09-01\nAttendees: Sam Okafor\n", encoding="utf-8")
    note = _note(parse_file(path))
    assert any(w.code == "DATE_FILENAME_MISMATCH" for w in note.warnings)
    assert any(w.code == "NO_ACTION_ITEMS" for w in note.warnings)
