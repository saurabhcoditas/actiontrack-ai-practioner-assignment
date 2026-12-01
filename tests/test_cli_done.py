from __future__ import annotations

import json

import pytest

from tests.conftest import DUPES, RunCli


@pytest.fixture
def ingested(run: RunCli) -> RunCli:
    assert run("ingest", str(DUPES)).exit_code == 0
    return run


def item(run: RunCli, item_id: str) -> dict[str, object]:
    for entry in json.loads(run("list", "--json").output):
        if entry["id"] == item_id:
            return dict(entry)
    raise AssertionError(item_id)


def test_done_then_reopen(ingested: RunCli) -> None:
    result = ingested("done", "AT-0003")
    assert result.exit_code == 0, result.output
    assert "AT-0003" in result.output
    assert "done" in result.output
    data = item(ingested, "AT-0003")
    assert (data["status"], data["completed_by"], data["completed_at"]) == (
        "done",
        "cli",
        "2026-10-15",
    )
    assert data["overdue"] is False

    reopened = ingested("reopen", "at-0003")  # ids are case-insensitive
    assert reopened.exit_code == 0, reopened.output
    data = item(ingested, "AT-0003")
    assert (data["status"], data["completed_by"], data["completed_at"]) == ("open", None, None)
    assert data["overdue"] is True


def test_done_unknown_id_exit_4(ingested: RunCli) -> None:
    result = ingested("done", "AT-9999")
    assert result.exit_code == 4
    assert "AT-9999" in result.output
    assert ingested("reopen", "AT-9999").exit_code == 4


def test_done_idempotent(ingested: RunCli) -> None:
    result = ingested("done", "AT-0001")  # already done via note
    assert result.exit_code == 0
    assert "already done" in result.output
    again = ingested("reopen", "AT-0004")  # already open
    assert again.exit_code == 0
    assert "already open" in again.output


def test_numeric_id_accepted(ingested: RunCli) -> None:
    assert ingested("done", "4").exit_code == 0
    assert item(ingested, "AT-0004")["status"] == "done"
