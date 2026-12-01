"""Pure query helpers for list/stats/export: filtering, sorting, owner filters (R23-R25)."""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import date
from enum import StrEnum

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
