from __future__ import annotations

from datetime import date
from pathlib import Path

import pytest

from actiontrack.models import Issue
from actiontrack.parser import (
    ParsedNote,
    RawItem,
    parse_file,
    parse_meeting_date,
    read_note,
    split_lines,
    split_owner,
)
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


# --------------------------------------------------------------------------- T6 items


def _items(name: str) -> list[RawItem]:
    return list(_note(parse_file(NOTES / name)).items)


def test_checkbox_variants() -> None:
    items = _items("crlf_mixed_bullets.md")
    assert [(i.line, i.checked, i.owner_raw) for i in items] == [
        (9, True, "Karan"),  # - [X] uppercase
        (10, False, "Sam"),  # * [ ]
        (11, False, "Meera"),  # + [ ]
        (12, False, "Karan"),
    ]
    assert items[1].task == "cut cloud costs by 10% — proposal by 2026-10-09"
    assert items[0].raw_line == "- [X] Karan to approve the Q4 cloud spend"


def test_decoys_ignored() -> None:
    blockquote = _items("decoy_blockquote.md")
    assert [i.line for i in blockquote] == [14, 15, 16, 17]
    assert blockquote[-1].task == "refund affected customers"  # the real one, no due
    code_comment = _items("decoy_code_comment.md")
    assert [i.line for i in code_comment] == [18, 19, 20, 21]
    assert all(i.owner_raw != "Owner" for i in code_comment)
    assert all("hardware tokens" not in i.task for i in code_comment)


def test_offsite_yields_nine_items() -> None:
    items = _items("offsite_messy.md")
    assert [i.line for i in items] == [9, 10, 11, 12, 16, 17, 18, 22, 24]
    table = items[7]
    assert table.kind == "table"
    assert (table.owner_raw, table.task, table.due_text) == (
        "Anita",
        "Refresh the brand kit",
        "2026-10-09",
    )
    action = items[8]
    assert action.kind == "action"
    assert (action.owner_raw, action.task) == ("Karan", "circulate the offsite summary tomorrow")
    assert items[1].owner_raw == "Karan"  # nested sub-item is independent


@pytest.mark.parametrize(
    ("text", "owner", "task"),
    [
        (
            "Priya to send the revised quote to Acme by Friday",
            "Priya",
            "send the revised quote to Acme by Friday",
        ),
        (
            "Priya N. to send revised quote to Acme — by Friday",
            "Priya N.",
            "send revised quote to Acme — by Friday",
        ),
        (
            "@anita: audit colour contrast on the dashboard by Mon",
            "@anita",
            "audit colour contrast on the dashboard by Mon",
        ),
        (
            "Anita & Rahul to agree on the component API",
            "Anita & Rahul",
            "agree on the component API",
        ),
        (
            "Lena (with Priya) to collect user feedback on the prototype",
            "Lena (with Priya)",
            "collect user feedback on the prototype",
        ),
        ("TBD to write the design-system changelog", "TBD", "write the design-system changelog"),
        ("everyone to submit their Q4 goals", "everyone", "submit their Q4 goals"),
        ("**Priya** to send the slides", "Priya", "send the slides"),
        ("priya.nair@example.com to send the slides", "priya.nair@example.com", "send the slides"),
        ("Karan: send the deck to legal", "Karan", "send the deck to legal"),
        ("Sam and Priya to sync on the budget", "Sam and Priya", "sync on the budget"),
        ("Book the venue", None, "Book the venue"),
        ("Send Acme the form to sign", None, "Send Acme the form to sign"),
    ],
)
def test_owner_split(text: str, owner: str | None, task: str) -> None:
    assert split_owner(text) == (owner, task)


def test_empty_item_and_unparsed_candidates(tmp_path: Path) -> None:
    path = tmp_path / "x.md"
    path.write_text(
        "# Meeting: X\nDate: 2026-09-01\nAttendees: Sam Okafor\n\n## Action items\n"
        "- [ ]\n-[ ] Sam to fix the build\n1. [x] Sam to ship it\n- [] Sam to chase the vendor\n"
        "- [ ] Book the venue\n",
        encoding="utf-8",
    )
    note = _note(parse_file(path))
    assert [(i.line, i.owner_raw, i.checked) for i in note.items] == [
        (7, "Sam", False),
        (8, "Sam", True),
        (10, None, False),
    ]
    codes = [(w.code, w.line) for w in note.warnings]
    assert ("EMPTY_ITEM", 6) in codes
    assert ("UNPARSED_ITEM_LINE", 9) in codes
    assert note.unparsed == ((9, "- [] Sam to chase the vendor"), (10, "- [ ] Book the venue"))


def test_table_status_column_and_multiline_comment(tmp_path: Path) -> None:
    path = tmp_path / "t.md"
    path.write_text(
        "# Meeting: T\nDate: 2026-09-01\nAttendees: Sam Okafor\n\n"
        "| Task | Owner | Status |\n|---|---|---|\n| Ship it | Sam | done |\n| Plan | | |\n\n"
        "<!--\n- [ ] Sam to ignore this\n-->\n~~~\n- [ ] Sam to ignore that\n~~~\n"
        "- [ ] Sam to keep this <!-- note --> today\n",
        encoding="utf-8",
    )
    items = _note(parse_file(path)).items
    assert [(i.line, i.owner_raw, i.task, i.checked) for i in items] == [
        (7, "Sam", "Ship it", True),
        (8, None, "Plan", False),
        (16, "Sam", "keep this today", False),
    ]
