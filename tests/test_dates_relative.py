"""T7: relative phrases resolved against the MEETING date (P1, P2)."""

from datetime import date

import pytest

from actiontrack.dates import resolve_expression
from actiontrack.models import DueStatus


def d(s: str) -> date:
    return date.fromisoformat(s)


# Real corpus cases (meeting date, expression, expected) from .claude/skills/due-date-resolution
REAL = [
    ("2026-09-01", "Friday", "2026-09-04"),
    ("2026-09-01", "Thursday", "2026-09-03"),
    ("2026-09-02", "tomorrow", "2026-09-03"),
    ("2026-09-03", "Monday", "2026-09-07"),
    ("2026-09-03", "end of next week", "2026-09-11"),
    ("2026-09-08", "Wed", "2026-09-09"),
    ("2026-09-08", "Friday", "2026-09-11"),
    ("2026-09-09", "Friday", "2026-09-11"),
    ("2026-09-14", "end of month", "2026-09-30"),
    ("2026-09-18", "Mon", "2026-09-21"),
    ("2026-09-18", "Wednesday", "2026-09-23"),
    ("2026-09-21", "EOD tomorrow", "2026-09-22"),
    ("2026-09-28", "Wednesday", "2026-09-30"),
    ("2026-09-29", "Thursday", "2026-10-01"),
    ("2026-09-30", "tomorrow", "2026-10-01"),
    ("2026-10-02", "Wednesday", "2026-10-07"),
    ("2026-10-05", "next Tuesday", "2026-10-13"),  # P2: following week, not 10-06
    ("2026-10-08", "EOD", "2026-10-08"),
    ("2026-10-10", "Tuesday", "2026-10-13"),  # meeting on a Saturday
    ("2026-10-14", "tomorrow", "2026-10-15"),
]


@pytest.mark.parametrize(("meeting", "expr", "expected"), REAL)
def test_real_corpus_cases(meeting: str, expr: str, expected: str) -> None:
    result = resolve_expression(expr, d(meeting))
    assert result.status is DueStatus.RESOLVED
    assert result.due_date == d(expected)


BOUNDARIES = [
    ("2026-09-18", "Friday", "2026-09-18"),  # P1: same day when meeting is that weekday
    ("2026-09-16", "EOW", "2026-09-18"),
    ("2026-09-16", "end of the week", "2026-09-18"),
    ("2026-09-19", "EOW", "2026-09-25"),  # Saturday meeting → next Friday
    ("2026-09-30", "tomorrow", "2026-10-01"),  # month boundary
    ("2026-12-28", "Friday", "2027-01-01"),  # year boundary
    ("2026-12-31", "next week", "2027-01-08"),  # P2: Friday of following week
    ("2026-12-31", "today", "2026-12-31"),
    ("2028-02-10", "end of month", "2028-02-29"),  # leap year
    ("2026-12-10", "end of next month", "2027-01-31"),
    ("2026-09-14", "end of Q4", "2026-12-31"),
    ("2026-11-14", "end of Q1", "2027-03-31"),  # quarter already past → next year
    ("2026-09-14", "EOM", "2026-09-30"),
    ("2026-09-20", "next Monday", "2026-09-21"),  # Sunday meeting: following week starts Monday
]


@pytest.mark.parametrize(("meeting", "expr", "expected"), BOUNDARIES)
def test_boundaries(meeting: str, expr: str, expected: str) -> None:
    result = resolve_expression(expr, d(meeting))
    assert result.status is DueStatus.RESOLVED, result
    assert result.due_date == d(expected)
