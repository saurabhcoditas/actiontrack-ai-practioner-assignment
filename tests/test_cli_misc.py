from __future__ import annotations

import json
from pathlib import Path

import pytest

from tests.conftest import DUPES, NOTES, RunCli


@pytest.fixture
def ingested(run: RunCli) -> RunCli:
    assert run("ingest", str(DUPES)).exit_code == 0
    return run


# --------------------------------------------------------------------------- T21 show


def test_show_full_detail(ingested: RunCli) -> None:
    ingested("reopen", "AT-0001")
    result = ingested("show", "AT-0001")
    assert result.exit_code == 0, result.output
    out = result.output
    assert "send the revised quote to Acme" in out
    assert "Priya Nair" in out
    for line in (
        "2026-09-01-quote-portal-kickoff.md:9",
        "2026-09-08-quote-portal-weekly.md:9",
        "2026-09-15-quote-portal-weekly.md:9",
    ):
        assert line in out
    assert "- [x] Priya to send the revised quote to Acme" in out  # raw line, not markup
    assert "by Friday" in out
    assert "Audit" in out
    assert "reopen" in out
    data = json.loads(ingested("show", "AT-0001", "--json").output)
    assert [a["action"] for a in data["audit"]] == ["done", "reopen"]
    assert len(data["item"]["source_files"]) == 3


def test_show_linked_group_items(run: RunCli, tmp_path: Path) -> None:
    run("ingest", str(NOTES))
    items = json.loads(run("list", "--json").output)
    anita = next(i for i in items if "component API" in i["task"] and i["owner"] == "Anita Desai")
    rahul = next(i for i in items if "component API" in i["task"] and i["owner"] == "Rahul Mehta")
    out = run("show", anita["id"]).output
    assert "Linked items" in out
    assert rahul["id"] in out


def test_show_unknown_exit_4(ingested: RunCli) -> None:
    assert ingested("show", "AT-0999").exit_code == 4


# --------------------------------------------------------------------------- T22 stats


def test_stats_counts(ingested: RunCli) -> None:
    data = json.loads(ingested("stats", "--json").output)
    assert (data["total"], data["open"], data["overdue"], data["done"]) == (8, 6, 4, 2)
    rahul = next(row for row in data["by_owner"] if row["owner"] == "Rahul Mehta")
    assert (rahul["open"], rahul["overdue"], rahul["done"], rahul["total"]) == (2, 1, 1, 3)
    assert data["oldest_open"]["id"] == "AT-0003"
    assert data["oldest_open"]["age_days"] == 44
    assert data["by_owner_status"] == {"resolved": 8}
    assert data["by_due_status"] == {"none": 2, "resolved": 6}
    table = ingested("stats")
    assert table.exit_code == 0
    assert "Oldest open item: AT-0003" in table.output
    assert "Overdue: 4" in table.output


def test_stats_empty(run: RunCli) -> None:
    data = json.loads(run("stats", "--json").output)
    assert data["total"] == 0
    assert data["oldest_open"] is None


# --------------------------------------------------------------------------- T23 export


@pytest.mark.parametrize("fmt", ["csv", "json", "md"])
def test_export_formats(ingested: RunCli, tmp_path: Path, fmt: str) -> None:
    out = tmp_path / f"items.{fmt}"
    result = ingested("export", "--format", fmt, "--output", str(out))
    assert result.exit_code == 0, result.output
    assert "Exported 8 item(s)" in result.output
    text = out.read_text(encoding="utf-8")
    if fmt == "json":
        data = json.loads(text)
        assert [i["id"] for i in data][:2] == ["AT-0001", "AT-0002"]
        assert data[2]["overdue"] is True
    elif fmt == "csv":
        import csv

        rows = list(csv.DictReader(text.splitlines()))
        assert len(rows) == 8
        quote = rows[0]
        assert quote["id"] == "AT-0001"
        assert quote["status"] == "done"
        assert quote["sources"].count(";") == 2
        assert rows[2]["overdue"] == "true"
    else:
        assert text.startswith("| ID | Owner | Task | Due | Status | Sources |")
        assert "| AT-0003 | Anita Desai | share first wireframes | 2026-09-03 | OVERDUE |" in text


def test_export_to_stdout_and_pipe_escaping(run: RunCli, tmp_path: Path) -> None:
    folder = tmp_path / "n"
    folder.mkdir()
    (folder / "a.md").write_text(
        "# Meeting: A\nDate: 2026-09-01\nAttendees: Sam Okafor\n\n- [ ] Sam to check a|b split\n",
        encoding="utf-8",
    )
    run("ingest", str(folder))
    result = run("export", "--format", "md")
    assert result.exit_code == 0
    assert "check a\\|b split" in result.output


def test_export_bad_format_exit_2(ingested: RunCli) -> None:
    assert ingested("export", "--format", "xml").exit_code == 2
