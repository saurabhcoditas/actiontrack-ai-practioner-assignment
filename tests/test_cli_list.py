from __future__ import annotations

import json
from datetime import date

import pytest

from tests.conftest import DUPES, NOTES, RunCli

# DUPES (09-01, 09-08, 09-15 quote-portal notes) → 8 items:
# AT-0001 Priya Nair quote (done)        AT-0005 Rahul Mehta login screen, due 09-09
# AT-0002 Rahul Mehta staging (done)     AT-0006 Meera Iyer procurement contact, no due
# AT-0003 Anita first wireframes, 09-03  AT-0007 Anita updated wireframes, due 09-17
# AT-0004 Sam budget, due 09-18          AT-0008 Rahul Mehta pagination, no due


def ids(run: RunCli, *args: str, today: date = date(2026, 10, 15)) -> list[str]:
    result = run("list", "--json", *args, today=today)
    assert result.exit_code == 0, result.output
    return [item["id"] for item in json.loads(result.output)]


@pytest.fixture
def ingested(run: RunCli) -> RunCli:
    assert run("ingest", str(DUPES)).exit_code == 0
    return run


@pytest.mark.parametrize(
    ("args", "expected"),
    [
        (
            (),
            [
                "AT-0003",
                "AT-0005",
                "AT-0002",
                "AT-0001",
                "AT-0007",
                "AT-0004",
                "AT-0006",
                "AT-0008",
            ],
        ),
        (("--status", "open"), ["AT-0003", "AT-0005", "AT-0007", "AT-0004", "AT-0006", "AT-0008"]),
        (("--status", "done"), ["AT-0002", "AT-0001"]),
        (("--status", "overdue"), ["AT-0003", "AT-0005", "AT-0007", "AT-0004"]),
        (("--owner", "Rahul Mehta"), ["AT-0005", "AT-0002", "AT-0008"]),
        (("--owner", "Rahul Mehta", "--status", "open"), ["AT-0005", "AT-0008"]),
        (("--owner", "rahul", "--status", "overdue"), ["AT-0005"]),
        (("--due-before", "2026-09-10"), ["AT-0003", "AT-0002", "AT-0005"]),
        (("--status", "open", "--due-before", "2026-09-10"), ["AT-0003", "AT-0005"]),
        (
            ("--owner", "Anita Desai", "--status", "overdue", "--due-before", "2026-09-10"),
            ["AT-0003"],
        ),
    ],
)
def test_filters_combined(ingested: RunCli, args: tuple[str, ...], expected: list[str]) -> None:
    assert sorted(ids(ingested, *args)) == sorted(expected)


def test_sorted_by_due_then_id(ingested: RunCli) -> None:
    assert ids(ingested) == [
        "AT-0003",  # 09-03
        "AT-0002",  # 09-08
        "AT-0005",  # 09-09
        "AT-0001",  # 09-11
        "AT-0007",  # 09-17
        "AT-0004",  # 09-18
        "AT-0006",  # no due
        "AT-0008",  # no due
    ]


def test_overdue_frozen_today(ingested: RunCli) -> None:
    assert ids(ingested, "--status", "overdue", today=date(2026, 9, 10)) == ["AT-0003", "AT-0005"]
    assert ids(ingested, "--status", "overdue", today=date(2026, 9, 9)) == [
        "AT-0003"
    ]  # due today ≠ overdue


def test_owner_ambiguous_exit_3(run: RunCli) -> None:
    run("ingest", str(NOTES))
    result = run("list", "--owner", "Rahul")
    assert result.exit_code == 3
    assert "Rahul Mehta" in result.output
    assert "Rahul Verma" in result.output
    unknown = run("list", "--owner", "Bob")
    assert unknown.exit_code == 4


def test_owner_special_values(run: RunCli) -> None:
    run("ingest", str(NOTES))
    unassigned = json.loads(run("list", "--json", "--owner", "unassigned").output)
    assert {i["owner_raw"] for i in unassigned} >= {"Everyone", "TBD"}
    ambiguous = json.loads(run("list", "--json", "--owner", "ambiguous").output)
    assert all(i["owner_status"] == "ambiguous" for i in ambiguous)
    assert {tuple(i["owner_candidates"]) for i in ambiguous} == {
        ("Priya Nair", "Priya Shah"),
        ("Rahul Mehta", "Rahul Verma"),
    }


def test_list_json(ingested: RunCli) -> None:
    data = json.loads(ingested("list", "--json", "--owner", "Priya Nair").output)
    (quote,) = data
    assert quote["status"] == "done"
    assert quote["overdue"] is False
    assert quote["due_date"] == "2026-09-11"
    assert len(quote["source_files"]) == 3


def test_table_output(ingested: RunCli) -> None:
    result = ingested("list", "--status", "overdue")
    assert result.exit_code == 0
    assert "OVERDUE" in result.output
    assert "share first wireframes" in result.output
    assert "4 item(s)" in result.output


def test_bad_filter_values(ingested: RunCli) -> None:
    assert ingested("list", "--status", "late").exit_code == 2
    assert ingested("list", "--due-before", "soon").exit_code == 2


def test_list_empty_db(run: RunCli) -> None:
    result = run("list")
    assert result.exit_code == 0
    assert "No items" in result.output
