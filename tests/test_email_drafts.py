from __future__ import annotations

from datetime import date
from pathlib import Path

import pytest

from actiontrack.email_drafts import (
    DEFAULT_TEMPLATE,
    load_template,
    order_items,
    render_draft,
    select_items,
)
from actiontrack.models import ActionItem, ConfigError, DueStatus, OwnerStatus, SourceRef, Status
from actiontrack.people import Person

TODAY = date(2026, 10, 15)
PRIYA = Person("Priya Nair", "priya.nair@example.com")


def make(item_id: str, task: str, due: date | None = None, **kw: object) -> ActionItem:
    base: dict[str, object] = {
        "id": item_id,
        "fingerprint": item_id,
        "owner": "Priya Nair",
        "owner_raw": "Priya",
        "owner_status": OwnerStatus.RESOLVED,
        "task": task,
        "due_date": due,
        "due_status": DueStatus.RESOLVED if due else DueStatus.NONE,
        "status": Status.OPEN,
        "first_seen": date(2026, 9, 1),
        "last_seen": date(2026, 9, 28),
        "source_files": [
            SourceRef(
                file="2026-09-28-acme-renewal-checkin.md",
                meeting_date=date(2026, 9, 28),
                line=12,
                raw_line="- [ ] x",
                checked=False,
            )
        ],
    }
    base.update(kw)
    return ActionItem.model_validate(base)


ITEMS = [
    make("AT-0046", "prepare the renewal one-pager", date(2026, 10, 2)),
    make("AT-0070", "collect beta feedback from Acme", date(2026, 10, 20)),
    make("AT-0060", "share the Q4 roadmap draft", date(2026, 9, 30)),
    make("AT-0090", "own the hiring plan", None, due_raw=None),
    make("AT-0091", "sync on the budget", None, due_raw="by mid-October", due_status="unresolved"),
    make("AT-0001", "send the revised quote", date(2026, 9, 11), status=Status.DONE),
    make("AT-0002", "someone else's task", date(2026, 9, 1), owner="Sam Okafor"),
    make(
        "AT-0003",
        "ambiguous task",
        date(2026, 9, 1),
        owner="Priya",
        owner_status=OwnerStatus.AMBIGUOUS,
        owner_candidates=["Priya Nair", "Priya Shah"],
    ),
]


def test_select_items_only_open_resolved_owner() -> None:
    assert [i.id for i in select_items(ITEMS, "Priya Nair")] == [
        "AT-0046",
        "AT-0070",
        "AT-0060",
        "AT-0090",
        "AT-0091",
    ]


def test_order_overdue_first() -> None:
    overdue, upcoming, nodue = order_items(select_items(ITEMS, "Priya Nair"), TODAY)
    assert [i.id for i in overdue] == ["AT-0060", "AT-0046"]  # oldest due first
    assert [i.id for i in upcoming] == ["AT-0070"]
    assert [i.id for i in nodue] == ["AT-0090", "AT-0091"]


def test_overdue_marker() -> None:
    draft = render_draft(PRIYA, select_items(ITEMS, "Priya Nair"), TODAY)
    body = draft.body
    assert draft.subject == "Follow-up: 5 open action item(s) from our meetings"
    assert draft.to == ("priya.nair@example.com",)
    assert body.startswith("Hi Priya,")
    assert "Overdue (2):" in body
    assert "[AT-0060] Share the Q4 roadmap draft (due 2026-09-30) [OVERDUE, 15 days]" in body
    assert "Coming up (1):" in body
    assert "No due date (2):" in body
    assert "(due phrase: by mid-October)" in body
    assert body.index("Overdue") < body.index("Coming up") < body.index("No due date")
    assert "from 2026-09-28-acme-renewal-checkin.md" in body
    assert draft.item_ids == ("AT-0060", "AT-0046", "AT-0070", "AT-0090", "AT-0091")
    assert draft.warnings == ()
    assert draft.to_tool_args() == {
        "to": ["priya.nair@example.com"],
        "subject": draft.subject,
        "body": draft.body,
    }


def test_no_email_empty_to() -> None:
    draft = render_draft(Person("Priya Nair"), select_items(ITEMS, "Priya Nair"), TODAY)
    assert draft.to == ()
    assert draft.warnings[0].startswith("NO_RECIPIENT_EMAIL")


def test_custom_template(tmp_path: Path) -> None:
    path = tmp_path / "t.txt"
    path.write_text(
        "Subject: [$overdue_count overdue] Actions for $full_name\n\n"
        "Dear $first_name ($today):\n$overdue_section$upcoming_section$nodue_section-- end\n",
        encoding="utf-8",
    )
    draft = render_draft(PRIYA, select_items(ITEMS, "Priya Nair"), TODAY, load_template(path))
    assert draft.subject == "[2 overdue] Actions for Priya Nair"
    assert draft.body.startswith("Dear Priya (2026-10-15):")
    assert draft.body.rstrip().endswith("-- end")


@pytest.mark.parametrize(
    ("content", "message"),
    [
        ("Subject: Hi $nickname\n\nbody\n", "placeholder"),
        ("Subject: ok\n\nCost: $5 $\n", "placeholder"),
        ("No subject line\n\nbody\n", "Subject"),
        ("Subject: ok\nbody without blank line\n", "blank line"),
    ],
)
def test_bad_template_placeholder(tmp_path: Path, content: str, message: str) -> None:
    path = tmp_path / "t.txt"
    path.write_text(content, encoding="utf-8")
    with pytest.raises(ConfigError, match=message):
        render_draft(PRIYA, select_items(ITEMS, "Priya Nair"), TODAY, load_template(path))


def test_missing_template_file(tmp_path: Path) -> None:
    with pytest.raises(ConfigError, match="template"):
        load_template(tmp_path / "missing.txt")


def test_default_template_has_subject() -> None:
    assert DEFAULT_TEMPLATE.startswith("Subject: ")


def test_overdue_singular_day() -> None:
    item = make("AT-0071", "demo the portal to Acme", date(2026, 10, 14))
    draft = render_draft(PRIYA, [item], TODAY)
    assert "[OVERDUE, 1 day]" in draft.body
