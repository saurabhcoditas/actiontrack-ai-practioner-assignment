"""Due-date extraction and resolution. Anchor = the MEETING date, never today.

Pure, deterministic functions; no LLM. Rule table: .claude/skills/due-date-resolution/SKILL.md
"""

from __future__ import annotations

import calendar
import re
from dataclasses import dataclass
from datetime import date, timedelta

from actiontrack.models import DueStatus

MONTHS: dict[str, int] = {}
for _number, _name in enumerate(calendar.month_name):
    if _number:
        MONTHS[_name.lower()] = _number
        MONTHS[_name[:3].lower()] = _number
MONTHS["sept"] = 9

WEEKDAYS: dict[str, int] = {}
for _number, _name in enumerate(calendar.day_name):
    WEEKDAYS[_name.lower()] = _number
    WEEKDAYS[_name[:3].lower()] = _number
WEEKDAYS.update({"tues": 1, "thur": 3, "thurs": 3})

YEAR_ROLL_DAYS = 90  # P3: year-less date more than 90 days before M → next year
FRIDAY = 4


def _alternation(words: dict[str, int]) -> str:
    return "|".join(sorted(words, key=len, reverse=True))


MONTH_RE = rf"(?:{_alternation(MONTHS)})"
WEEKDAY_RE = rf"(?:{_alternation(WEEKDAYS)})"
ORDINAL_RE = r"(?:st|nd|rd|th)?"


@dataclass(frozen=True)
class Resolution:
    due_date: date | None
    status: DueStatus
    warning: tuple[str, str] | None = None  # (code, message)


def _ok(value: date, warning: tuple[str, str] | None = None) -> Resolution:
    return Resolution(value, DueStatus.RESOLVED, warning)


def _unresolved(code: str, message: str) -> Resolution:
    return Resolution(None, DueStatus.UNRESOLVED, (code, message))


# --------------------------------------------------------------------------- calendar helpers


def weekday_on_or_after(meeting: date, weekday: int) -> date:
    """P1: first such weekday on or after M (same day if M is that weekday)."""
    return meeting + timedelta(days=(weekday - meeting.weekday()) % 7)


def next_week_monday(meeting: date) -> date:
    return meeting + timedelta(days=7 - meeting.weekday())


def end_of_month(year: int, month: int) -> date:
    return date(year, month, calendar.monthrange(year, month)[1])


def _add_months(year: int, month: int, count: int) -> tuple[int, int]:
    index = year * 12 + (month - 1) + count
    return index // 12, index % 12 + 1


# --------------------------------------------------------------------------- explicit dates

_ISO = re.compile(r"^(\d{4})-(\d{2})-(\d{2})$")
_NUMERIC = re.compile(r"^(\d{1,2})/(\d{1,2})(?:/(\d{2}|\d{4}))?$")
_DAY_MONTH = re.compile(
    rf"^(?:(?P<wd>{WEEKDAY_RE}),?\s+)?(?P<day>\d{{1,2}}){ORDINAL_RE}\s+(?P<month>{MONTH_RE})"
    rf"(?:,?\s+(?P<year>\d{{4}}))?$"
)
_MONTH_DAY = re.compile(
    rf"^(?:(?P<wd>{WEEKDAY_RE}),?\s+)?(?P<month>{MONTH_RE})\s+(?P<day>\d{{1,2}}){ORDINAL_RE}"
    rf"(?:,?\s+(?P<year>\d{{4}}))?$"
)


def _invalid(expr: str) -> Resolution:
    return _unresolved("INVALID_DUE_DATE", f"{expr!r} is not a valid calendar date")


def _infer_year(meeting: date, month: int, day: int) -> date | None:
    try:
        candidate = date(meeting.year, month, day)
    except ValueError:
        return None
    if candidate < meeting - timedelta(days=YEAR_ROLL_DAYS):
        try:
            candidate = date(meeting.year + 1, month, day)
        except ValueError:
            return None
    return candidate


def _resolve_numeric(expr: str, meeting: date, match: re.Match[str]) -> Resolution:
    first, second = int(match[1]), int(match[2])
    if first > 12 and second <= 12:
        day, month = first, second
    elif second > 12 and first <= 12:
        month, day = first, second
    elif first == second and first <= 12:
        day = month = first
    elif first <= 12 and second <= 12:
        return _unresolved(
            "AMBIGUOUS_NUMERIC_DATE",
            f"{expr!r} could be day/month or month/day; not guessed (P3)",
        )
    else:
        return _invalid(expr)
    if match[3]:
        year = int(match[3]) + (2000 if len(match[3]) == 2 else 0)
        try:
            return _ok(date(year, month, day))
        except ValueError:
            return _invalid(expr)
    inferred = _infer_year(meeting, month, day)
    return _ok(inferred) if inferred else _invalid(expr)


def _resolve_named(expr: str, meeting: date, match: re.Match[str]) -> Resolution:
    month, day = MONTHS[match["month"]], int(match["day"])
    if match["year"]:
        try:
            value: date | None = date(int(match["year"]), month, day)
        except ValueError:
            value = None
    else:
        value = _infer_year(meeting, month, day)
    if value is None:
        return _invalid(expr)
    if match["wd"] and WEEKDAYS[match["wd"]] != value.weekday():
        return _ok(
            value,
            ("DUE_WEEKDAY_MISMATCH", f"weekday in {expr!r} does not match {value}; date used"),
        )
    return _ok(value)


# --------------------------------------------------------------------------- relative phrases

_VAGUE = re.compile(
    rf"^(?:asap|soon|next sprint|q[1-4]|{MONTH_RE}|(?:mid|early|late)-?\s*{MONTH_RE})$"
)
_END_OF = re.compile(r"^(?:the\s+)?end\s+of\s+(?:the\s+)?(?P<next>next\s+)?(?P<unit>week|month)$")
_END_OF_QUARTER = re.compile(r"^(?:the\s+)?end\s+of\s+q(?P<q>[1-4])$")
_WEEKDAY = re.compile(rf"^(?P<next>next\s+)?(?P<wd>{WEEKDAY_RE})$")


def resolve_expression(expr: str, meeting: date) -> Resolution:
    """Resolve one date expression (no marker) against the meeting date M."""
    text = " ".join(expr.lower().split())

    if match := _ISO.match(text):
        try:
            return _ok(date(int(match[1]), int(match[2]), int(match[3])))
        except ValueError:
            return _invalid(expr)
    if match := _NUMERIC.match(text):
        return _resolve_numeric(expr, meeting, match)
    if match := (_DAY_MONTH.match(text) or _MONTH_DAY.match(text)):
        return _resolve_named(expr, meeting, match)

    if text in ("today", "eod"):
        return _ok(meeting)
    if text in ("tomorrow", "eod tomorrow"):
        return _ok(meeting + timedelta(days=1))
    if text == "eow":
        return _ok(weekday_on_or_after(meeting, FRIDAY))
    if text == "eom":
        return _ok(end_of_month(meeting.year, meeting.month))
    if text == "next week":
        return _ok(next_week_monday(meeting) + timedelta(days=FRIDAY))  # P2
    if match := _END_OF.match(text):
        if match["unit"] == "week":
            if match["next"]:
                return _ok(next_week_monday(meeting) + timedelta(days=FRIDAY))
            return _ok(weekday_on_or_after(meeting, FRIDAY))
        year, month = _add_months(meeting.year, meeting.month, 1 if match["next"] else 0)
        return _ok(end_of_month(year, month))
    if match := _END_OF_QUARTER.match(text):
        quarter_end = end_of_month(meeting.year, int(match["q"]) * 3)
        if quarter_end < meeting:
            quarter_end = end_of_month(meeting.year + 1, int(match["q"]) * 3)
        return _ok(quarter_end)
    if match := _WEEKDAY.match(text):
        weekday = WEEKDAYS[match["wd"]]
        if match["next"]:
            return _ok(next_week_monday(meeting) + timedelta(days=weekday))  # P2
        return _ok(weekday_on_or_after(meeting, weekday))  # P1
    if _VAGUE.match(text):
        return _unresolved("UNRESOLVED_DUE", f"{expr!r} is too vague to resolve to a date")
    return _unresolved("UNRESOLVED_DUE", f"cannot resolve {expr!r}")


# --------------------------------------------------------------------------- extraction (T9)

_EXPR = "|".join(
    [
        r"\d{4}-\d{2}-\d{2}",
        r"\d{1,2}/\d{1,2}(?:/\d{2,4})?",
        rf"(?:{WEEKDAY_RE},?\s+)?\d{{1,2}}{ORDINAL_RE}\s+{MONTH_RE}(?:,?\s+\d{{4}})?",
        rf"(?:{WEEKDAY_RE},?\s+)?{MONTH_RE}\s+\d{{1,2}}{ORDINAL_RE}(?:,?\s+\d{{4}})?",
        r"(?:the\s+)?end\s+of\s+(?:the\s+)?(?:next\s+)?(?:week|month)",
        r"(?:the\s+)?end\s+of\s+q[1-4]",
        r"next\s+week",
        r"next\s+sprint",
        rf"(?:next\s+)?{WEEKDAY_RE}",
        r"eod\s+tomorrow",
        r"eod",
        r"eow",
        r"eom",
        r"tomorrow",
        r"today",
        r"asap",
        r"soon",
        rf"(?:mid|early|late)-?\s*{MONTH_RE}",
        r"q[1-4]",
        MONTH_RE,
    ]
)
_FIND = re.compile(
    rf"\b(?:(?P<marker>by|due|on|before|from|for)\s+)?(?P<expr>{_EXPR})(?![\w%/-])",
    re.IGNORECASE,
)
_STANDALONE = frozenset({"eod tomorrow", "eod", "eow", "tomorrow", "today", "asap"})
_BEFORE_EVENT = re.compile(r"\bbefore\s+(?P<event>(?:the\s+)?[a-z][\w' -]*?)\s*$", re.IGNORECASE)
_START_OR_EVENT = frozenset({"from", "for"})
_TRAILING_JUNK = re.compile(r"(?:[\s,;:—–-]+|\s+(?:results|deadline))+$", re.IGNORECASE)


@dataclass(frozen=True)
class DueResult:
    due_raw: str | None
    due_date: date | None
    due_status: DueStatus
    task: str
    warnings: tuple[tuple[str, str], ...] = ()


def _clean_task(text: str) -> str:
    collapsed = " ".join(text.split())
    return _TRAILING_JUNK.sub("", collapsed).strip()


def _strip_span(text: str, start: int, end: int) -> str:
    return _clean_task(text[:start] + " " + text[end:])


def extract_due(text: str, meeting: date, *, allow_bare: bool = False) -> DueResult:
    """Find the LAST due phrase in `text`, resolve it against M, strip it from the task."""
    chosen: re.Match[str] | None = None
    for match in _FIND.finditer(text):
        marker = match["marker"]
        expr = " ".join(match["expr"].lower().split())
        if marker or allow_bare or expr in _STANDALONE:
            chosen = match
    if chosen is None:
        before = _BEFORE_EVENT.search(text)
        if before:
            raw = before.group(0).strip()
            return DueResult(
                due_raw=raw,
                due_date=None,
                due_status=DueStatus.UNRESOLVED,
                task=_strip_span(text, before.start(), before.end()),
                warnings=(("EVENT_RELATIVE_DUE", f"{raw!r} depends on an event, not a date"),),
            )
        if allow_bare and text.strip():
            raw = text.strip()
            return DueResult(
                raw,
                None,
                DueStatus.UNRESOLVED,
                "",
                (("UNRESOLVED_DUE", f"cannot resolve {raw!r}"),),
            )
        return DueResult(None, None, DueStatus.NONE, _clean_task(text))

    raw = " ".join(chosen.group(0).split())
    task = _strip_span(text, chosen.start(), chosen.end())
    marker = (chosen["marker"] or "").lower()
    if marker in _START_OR_EVENT:
        return DueResult(
            due_raw=raw,
            due_date=None,
            due_status=DueStatus.UNRESOLVED,
            task=task,
            warnings=(
                (
                    "START_OR_EVENT_DATE",
                    f"{raw!r} is a start or event date, not a deadline; no due date set (D2)",
                ),
            ),
        )
    resolution = resolve_expression(chosen["expr"], meeting)
    warnings: list[tuple[str, str]] = []
    if resolution.warning:
        warnings.append(resolution.warning)
    if resolution.due_date is not None and resolution.due_date < meeting:
        warnings.append(
            ("DUE_BEFORE_MEETING", f"due {resolution.due_date} is before the meeting {meeting}")
        )
    return DueResult(raw, resolution.due_date, resolution.status, task, tuple(warnings))
