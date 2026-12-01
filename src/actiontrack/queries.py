"""Pure query helpers for list/stats/export: filtering, sorting, owner filters (R23-R25)."""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import date
from enum import StrEnum
from typing import Any

from actiontrack.models import ActionItem, OwnerStatus, Status
from actiontrack.people import Roster, resolve_query

SPECIAL_OWNERS = {
    s.value: s for s in (OwnerStatus.UNASSIGNED, OwnerStatus.AMBIGUOUS, OwnerStatus.UNKNOWN)
}


class StatusFilter(StrEnum):
    OPEN = "open"
    DONE = "done"
    OVERDUE = "overdue"


@dataclass(frozen=True)
class OwnerFilter:
    """Either a resolved person's full name or an owner status (unassigned/ambiguous/unknown)."""

    name: str | None = None
    status: OwnerStatus | None = None

    def matches(self, item: ActionItem) -> bool:
        if self.status is not None:
            return item.owner_status is self.status
        return item.owner_status is OwnerStatus.RESOLVED and item.owner == self.name


def owner_filter(raw: str, roster: Roster) -> OwnerFilter:
    """Raises AmbiguousOwnerError (exit 3) / UnknownOwnerError (exit 4) on doubt (R24)."""
    special = SPECIAL_OWNERS.get(raw.strip().casefold())
    if special is not None:
        return OwnerFilter(status=special)
    return OwnerFilter(name=resolve_query(raw, roster).name)


def matches_status(item: ActionItem, status: StatusFilter, today: date) -> bool:
    if status is StatusFilter.OPEN:
        return item.status is Status.OPEN
    if status is StatusFilter.DONE:
        return item.status is Status.DONE
    return item.is_overdue(today)


def filter_items[T: ActionItem](
    items: Iterable[T],
    today: date,
    owner: OwnerFilter | None = None,
    status: StatusFilter | None = None,
    due_before: date | None = None,
) -> list[T]:
    """All given filters must match (AND)."""
    result = []
    for item in items:
        if owner is not None and not owner.matches(item):
            continue
        if status is not None and not matches_status(item, status, today):
            continue
        if due_before is not None and (item.due_date is None or item.due_date >= due_before):
            continue
        result.append(item)
    return result


def id_number(item_id: str) -> int:
    digits = item_id.rsplit("-", 1)[-1]
    return int(digits) if digits.isdigit() else 0


def sort_items[T: ActionItem](items: Sequence[T]) -> list[T]:
    """By due date (no date last), then id."""
    return sorted(
        items, key=lambda i: (i.due_date is None, i.due_date or date.min, id_number(i.id))
    )


def possibly_theirs(items: Iterable[ActionItem], name: str) -> list[ActionItem]:
    """Ambiguous items that list `name` among the candidates (shown as a hint, never assigned)."""
    return [
        i for i in items if i.owner_status is OwnerStatus.AMBIGUOUS and name in i.owner_candidates
    ]


def select_open_resolved(items: Iterable[ActionItem]) -> list[ActionItem]:
    return [i for i in items if i.status is Status.OPEN and i.owner_status is OwnerStatus.RESOLVED]


def compute_stats(items: Sequence[ActionItem], today: date) -> dict[str, Any]:
    """R36: counts by owner and status, overdue count, oldest open item."""
    from actiontrack.report import owner_label

    rows: dict[str, dict[str, Any]] = {}
    for item in items:
        label = owner_label(item)
        row = rows.setdefault(
            label, {"owner": label, "open": 0, "overdue": 0, "done": 0, "total": 0}
        )
        row["total"] += 1
        if item.status is Status.DONE:
            row["done"] += 1
        else:
            row["open"] += 1
            row["overdue"] += int(item.is_overdue(today))
    open_items = [i for i in items if i.status is Status.OPEN]
    oldest = min(open_items, key=lambda i: (i.first_seen, id_number(i.id)), default=None)
    return {
        "today": today.isoformat(),
        "total": len(items),
        "open": len(open_items),
        "overdue": sum(1 for i in items if i.is_overdue(today)),
        "done": sum(1 for i in items if i.status is Status.DONE),
        "by_owner": [rows[k] for k in sorted(rows, key=str.casefold)],
        "by_owner_status": dict(sorted(Counter(i.owner_status.value for i in items).items())),
        "by_due_status": dict(sorted(Counter(i.due_status.value for i in items).items())),
        "oldest_open": None
        if oldest is None
        else {
            "id": oldest.id,
            "owner": owner_label(oldest),
            "task": oldest.task,
            "first_seen": oldest.first_seen.isoformat(),
            "age_days": (today - oldest.first_seen).days,
        },
    }
