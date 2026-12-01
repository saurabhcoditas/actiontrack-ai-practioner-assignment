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
