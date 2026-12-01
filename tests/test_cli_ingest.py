from __future__ import annotations

import json
import shutil
from pathlib import Path

from tests.conftest import DUPES, MALFORMED, NOTES, RunCli


def malformed_folder(tmp_path: Path) -> Path:
    folder = tmp_path / "notes"
    folder.mkdir()
    for f in MALFORMED.iterdir():
        shutil.copy(f, folder / f.name)
    shutil.copy(NOTES / "basic_iso.md", folder / "2026-09-01-basic.md")
    shutil.copy(NOTES / "no_attendees.md", folder / "2026-09-23-no-attendees.md")
    (folder / ".DS_Store").write_bytes(b"\x00\x01")  # hidden files are ignored silently
    return folder


def test_report_lists_malformed_with_reasons(run: RunCli, tmp_path: Path) -> None:
    result = run("ingest", str(malformed_folder(tmp_path)))
    assert result.exit_code == 0, result.output
    out = result.output
    for name, code in [
        ("empty.md", "EMPTY_FILE"),
        ("binary.md", "UNREADABLE_ENCODING"),
        ("no_header.md", "MISSING_DATE"),
        ("2026-10-03-bad_date.md", "INVALID_DATE"),
        ("not_markdown.txt", "NOT_MARKDOWN"),
    ]:
        assert name in out
        assert code in out
    assert "filename suggests 2026-10-03" in out
    assert "7 scanned" in out
    assert "2 parsed" in out
    assert "5 skipped" in out
    assert "No attendee list" in out
    assert "2026-09-23-no-attendees.md" in out
    assert "Sam → Sam Okafor (via other notes)" in out
    assert ".DS_Store" not in out


def test_strict_exit_code(run: RunCli, tmp_path: Path) -> None:
    result = run("ingest", "--strict", str(malformed_folder(tmp_path)))
    assert result.exit_code == 6
    assert "strict" in result.output.lower()
    clean = run("ingest", "--strict", str(DUPES))
    assert clean.exit_code == 0


def test_since_filters(run: RunCli) -> None:
    result = run("ingest", "--since", "2026-09-08", "--json", str(DUPES))
    assert result.exit_code == 0, result.output
    data = json.loads(result.output)
    assert data["files_filtered"] == 1
    assert data["files_parsed"] == 2


def test_missing_folder_exit_2(run: RunCli, tmp_path: Path) -> None:
    result = run("ingest", str(tmp_path / "nope"))
    assert result.exit_code == 2
    assert "does not exist" in result.output


def test_ingest_json_report(run: RunCli) -> None:
    first = json.loads(run("ingest", "--json", str(DUPES)).output)
    assert (first["items_new"], first["files_parsed"]) == (8, 3)
    second = json.loads(run("ingest", "--json", str(DUPES)).output)
    assert (second["items_new"], second["items_merged"], second["items_updated"]) == (0, 0, 0)
    assert second["items_unchanged"] == 12


def test_bad_flags_exit_2(run: RunCli) -> None:
    assert run("ingest", "--since", "yesterday", str(DUPES)).exit_code == 2
    assert run("ingest", "--dedup-threshold", "0", str(DUPES)).exit_code == 2


def test_invalid_today_exit_2(run: RunCli) -> None:
    from typer.testing import CliRunner

    from actiontrack.cli import app
    from tests.conftest import CLI_ENV

    result = CliRunner().invoke(app, ["--today", "13/13/2026", "ingest", str(DUPES)], env=CLI_ENV)
    assert result.exit_code == 2
    assert "today" in result.output


def test_people_file_used_and_invalid_rejected(run: RunCli, tmp_path: Path) -> None:
    good = tmp_path / "people.yaml"
    good.write_text(
        "people:\n  - name: Priya Nair\n    email: priya@example.com\n", encoding="utf-8"
    )
    assert run("--people", str(good), "ingest", str(DUPES)).exit_code == 0
    bad = tmp_path / "bad.yaml"
    bad.write_text("people: 3\n", encoding="utf-8")
    result = run("--people", str(bad), "ingest", str(DUPES))
    assert result.exit_code == 2
    assert "people" in result.output
