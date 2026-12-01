from datetime import date

import pytest

from actiontrack.models import (
    ActionItem,
    ActionTrackError,
    AmbiguousOwnerError,
    CompletedBy,
    ConfigError,
    DueStatus,
    ForbiddenToolError,
    GmailError,
    ItemNotFoundError,
    OwnerStatus,
    SourceRef,
    Status,
    UnknownOwnerError,
)

TODAY = date(2026, 10, 15)


def make_item(**overrides: object) -> ActionItem:
    base: dict[str, object] = {
        "id": "AT-0001",
        "fingerprint": "abc",
        "owner_raw": "Priya",
        "owner": "Priya Nair",
        "owner_status": OwnerStatus.RESOLVED,
        "task": "send the revised quote to Acme",
        "due_raw": "by Friday",
        "due_date": date(2026, 9, 4),
        "due_status": DueStatus.RESOLVED,
        "status": Status.OPEN,
        "source_files": [
            SourceRef(
                file="2026-09-01-quote-portal-kickoff.md",
                meeting_date=date(2026, 9, 1),
                line=9,
                raw_line="- [ ] Priya to send the revised quote to Acme by Friday",
                checked=False,
            )
        ],
        "first_seen": date(2026, 9, 1),
        "last_seen": date(2026, 9, 1),
    }
    base.update(overrides)
    return ActionItem.model_validate(base)


@pytest.mark.parametrize(
    ("status", "due", "expected"),
    [
        (Status.OPEN, date(2026, 10, 14), True),  # due yesterday
        (Status.OPEN, date(2026, 10, 15), False),  # due today is not overdue
        (Status.OPEN, date(2026, 10, 16), False),
        (Status.OPEN, None, False),  # no due date never overdue
        (Status.DONE, date(2026, 9, 1), False),  # done never overdue
    ],
)
def test_is_overdue_rules(status: Status, due: date | None, expected: bool) -> None:
    item = make_item(status=status, due_date=due)
    assert item.is_overdue(TODAY) is expected


def test_error_exit_codes() -> None:
    assert ConfigError("x").exit_code == 2
    err = AmbiguousOwnerError("Priya", ["Priya Nair", "Priya Shah"])
    assert err.exit_code == 3
    assert "Priya Nair" in str(err)
    assert "Priya Shah" in str(err)
    assert ItemNotFoundError("AT-9999").exit_code == 4
    assert UnknownOwnerError("Bob").exit_code == 4
    assert GmailError("boom").exit_code == 5
    assert ForbiddenToolError("send_email").exit_code == 7
    assert issubclass(ForbiddenToolError, ActionTrackError)


def test_action_item_roundtrip_json() -> None:
    item = make_item(
        status=Status.DONE,
        completed_at=date(2026, 9, 15),
        completed_by=CompletedBy.NOTE,
        owner_candidates=[],
    )
    again = ActionItem.model_validate_json(item.model_dump_json())
    assert again == item
    assert again.completed_by is CompletedBy.NOTE
