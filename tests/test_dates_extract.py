"""T9: due-phrase extraction from task text, D2 start/event dates, unresolvable phrases."""

from datetime import date

import pytest

from actiontrack.dates import extract_due
from actiontrack.models import DueStatus


def d(s: str) -> date:
    return date.fromisoformat(s)


@pytest.mark.parametrize(
    ("meeting", "text", "due", "due_raw", "task"),
    [
        (
            "2026-10-02",
            "cut cloud costs by 10% — proposal by 2026-10-09",
            "2026-10-09",
            "by 2026-10-09",
            "cut cloud costs by 10% — proposal",
        ),
        (
            "2026-09-10",
            "pull Acme's usage report for the last 6 months by tomorrow",
            "2026-09-11",
            "by tomorrow",
            "pull Acme's usage report for the last 6 months",
        ),
        (
            "2026-10-12",
            "verify invoice totals for the first 50 invoices by Wednesday",
            "2026-10-14",
            "by Wednesday",
            "verify invoice totals for the first 50 invoices",
        ),
        (
            "2026-09-08",
            "send revised quote to Acme — by Friday",
            "2026-09-11",
            "by Friday",
            "send revised quote to Acme",
        ),
        (
            "2026-09-30",
            "run the customer survey, results due 15 October",
            "2026-10-15",
            "due 15 October",
            "run the customer survey",
        ),
        (
            "2026-09-30",
            "circulate the offsite summary tomorrow",
            "2026-10-01",
            "tomorrow",
            "circulate the offsite summary",
        ),
        (
            "2026-10-06",
            "demo the portal to Acme on 2026-10-14",
            "2026-10-14",
            "on 2026-10-14",
            "demo the portal to Acme",
        ),  # P4
        (
            "2026-09-21",
            "write the postmortem by EOD tomorrow",
            "2026-09-22",
            "by EOD tomorrow",
            "write the postmortem",
        ),
        (
            "2026-09-30",
            "finalise the Q4 sales targets by Oct 3rd",
            "2026-10-03",
            "by Oct 3rd",
            "finalise the Q4 sales targets",
        ),
        (
            "2026-09-18",
            "audit colour contrast on the dashboard by Mon",
            "2026-09-21",
            "by Mon",
            "audit colour contrast on the dashboard",
        ),
        (
            "2026-09-14",
            "finalise the welcome-email copy by Wed 16 Sep",
            "2026-09-16",
            "by Wed 16 Sep",
            "finalise the welcome-email copy",
        ),
    ],
)
def test_extraction_traps(meeting: str, text: str, due: str, due_raw: str, task: str) -> None:
    result = extract_due(text, d(meeting))
    assert result.due_status is DueStatus.RESOLVED
    assert result.due_date == d(due)
    assert result.due_raw == due_raw
    assert result.task == task


@pytest.mark.parametrize(
    ("text", "due_raw", "task"),
    [
        ("freeze invoice edits from 9 Oct", "from 9 Oct", "freeze invoice edits"),
        ("schedule cutover for Saturday 10 Oct", "for Saturday 10 Oct", "schedule cutover"),
        (
            "schedule the quarterly business review for November",
            "for November",
            "schedule the quarterly business review",
        ),
    ],
)
def test_start_event_dates_unresolved(text: str, due_raw: str, task: str) -> None:
    result = extract_due(text, d("2026-09-29"))
    assert result.due_date is None  # D2: never a deadline
    assert result.due_status is DueStatus.UNRESOLVED
    assert result.due_raw == due_raw
    assert result.task == task
    assert [code for code, _ in result.warnings] == ["START_OR_EVENT_DATE"]


@pytest.mark.parametrize(
    ("text", "due_raw", "code"),
    [
        ("propose the on-call rotation by mid-October", "by mid-October", "UNRESOLVED_DUE"),
        ("send the slides ASAP", "ASAP", "UNRESOLVED_DUE"),
        ("ship the beta by Q2", "by Q2", "UNRESOLVED_DUE"),
        ("snapshot the production DB before cutover", "before cutover", "EVENT_RELATIVE_DUE"),
        (
            "review the prototype before the next review",
            "before the next review",
            "EVENT_RELATIVE_DUE",
        ),
        ("send the slides by 04/05", "by 04/05", "AMBIGUOUS_NUMERIC_DATE"),
    ],
)
def test_unresolvable(text: str, due_raw: str, code: str) -> None:
    result = extract_due(text, d("2026-09-30"))
    assert result.due_date is None
    assert result.due_status is DueStatus.UNRESOLVED
    assert result.due_raw == due_raw
    assert code in [c for c, _ in result.warnings]


@pytest.mark.parametrize(
    "text",
    [
        "share the VPN guide",
        "confirm cloud budget with finance",
        "update the CRM notes",
        "propose the on-call rotation",
        "collect 5 customer quotes for the landing page",
        "approve the Q4 cloud spend",
    ],
)
def test_no_due(text: str) -> None:
    result = extract_due(text, d("2026-09-01"))
    assert result.due_status is DueStatus.NONE
    assert result.due_raw is None
    assert result.due_date is None
    assert result.task == text
    assert result.warnings == ()


def test_due_before_meeting_warning() -> None:
    result = extract_due("export last quarter invoices by 10 Sep", d("2026-09-17"))
    assert result.due_date == d("2026-09-10")
    assert "DUE_BEFORE_MEETING" in [c for c, _ in result.warnings]


def test_table_due_cell_allows_bare_expression() -> None:
    result = extract_due("2026-10-09", d("2026-09-30"), allow_bare=True)
    assert result.due_date == d("2026-10-09")
    assert result.due_raw == "2026-10-09"
    bare = extract_due("next Friday", d("2026-09-30"), allow_bare=True)
    assert bare.due_date == d("2026-10-09")
