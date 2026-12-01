from __future__ import annotations

from pathlib import Path

import pytest

from actiontrack.models import Issue
from actiontrack.parser import parse_file, read_note, split_lines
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
