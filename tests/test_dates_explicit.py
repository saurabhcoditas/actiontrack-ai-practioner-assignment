"""T8: explicit and numeric dates, year roll, P3 ambiguity, weekday mismatch."""

from datetime import date

import pytest

from actiontrack.dates import resolve_expression
from actiontrack.models import DueStatus

M = date(2026, 9, 10)


@pytest.mark.parametrize(
    ("expr", "expected", "warning"),
    [
        ("15/03", date(2027, 3, 15), None),  # unambiguous DD/MM; > 90 days before M → next year
        ("03/15", date(2027, 3, 15), None),  # unambiguous MM/DD
        ("25/09/2026", date(2026, 9, 25), None),
        ("25/09/26", date(2026, 9, 25), None),
        ("05/05", date(2027, 5, 5), None),  # equal parts: only one reading
        ("04/05", None, "AMBIGUOUS_NUMERIC_DATE"),  # truly ambiguous (P3)
        ("13/13", None, "INVALID_DUE_DATE"),
        ("31/02/2026", None, "INVALID_DUE_DATE"),
    ],
)
def test_numeric_dates(expr: str, expected: date | None, warning: str | None) -> None:
    result = resolve_expression(expr, M)
    assert result.due_date == expected
    assert result.status is (DueStatus.RESOLVED if expected else DueStatus.UNRESOLVED)
    assert (result.warning[0] if result.warning else None) == warning


@pytest.mark.parametrize(
    ("meeting", "expr", "expected"),
    [
        (date(2026, 9, 3), "10 Sep", date(2026, 9, 10)),
        (date(2026, 9, 14), "18 Sep", date(2026, 9, 18)),
        (date(2026, 9, 30), "Oct 3rd", date(2026, 10, 3)),
        (date(2026, 9, 30), "15 October", date(2026, 10, 15)),
        (date(2026, 9, 30), "Oct 5th", date(2026, 10, 5)),
        (date(2026, 9, 14), "Wed 16 Sep", date(2026, 9, 16)),
        (date(2026, 9, 29), "Saturday 10 Oct", date(2026, 10, 10)),
        (date(2026, 12, 28), "5 Jan", date(2027, 1, 5)),  # year roll
        (date(2026, 9, 17), "10 Sep", date(2026, 9, 10)),  # 7 days before M: no roll
        (date(2026, 9, 1), "March 15, 2027", date(2027, 3, 15)),
        (date(2026, 9, 1), "2026-09-08", date(2026, 9, 8)),
        (date(2026, 9, 1), "1 Sept", date(2026, 9, 1)),
    ],
)
def test_year_roll(meeting: date, expr: str, expected: date) -> None:
    result = resolve_expression(expr, meeting)
    assert result.status is DueStatus.RESOLVED
    assert result.due_date == expected
    assert result.warning is None


def test_due_weekday_mismatch() -> None:
    result = resolve_expression("Friday 16 Sep", date(2026, 9, 14))
    assert result.due_date == date(2026, 9, 16)  # explicit date wins
    assert result.warning is not None
    assert result.warning[0] == "DUE_WEEKDAY_MISMATCH"


@pytest.mark.parametrize("expr", ["2026-02-30", "29 Feb", "30 Feb 2026"])
def test_invalid_explicit(expr: str) -> None:
    result = resolve_expression(expr, date(2026, 9, 1))
    assert result.status is DueStatus.UNRESOLVED
    assert result.warning is not None
    assert result.warning[0] == "INVALID_DUE_DATE"
