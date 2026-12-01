"""Follow-up email rendering (R27-R29, R42, R43). Pure: no Gmail access here."""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from string import Template
from typing import Any

from actiontrack.models import ActionItem, ConfigError, OwnerStatus, Status
from actiontrack.people import Person

DEFAULT_TEMPLATE = """Subject: Follow-up: $count open action item(s) from our meetings

Hi $first_name,

Here is a summary of your open action items from recent meetings.
$overdue_section$upcoming_section$nodue_section
Please reply with any updates, or let me know if something should be reassigned or closed.

Thanks!
"""


@dataclass(frozen=True)
class EmailDraft:
    owner: str
    to: tuple[str, ...]
    subject: str
    body: str
    item_ids: tuple[str, ...]
    warnings: tuple[str, ...] = ()

    def to_tool_args(self) -> dict[str, Any]:
        """Arguments for the allowlisted `draft_email` tool (no cc/bcc/attachments)."""
        return {"to": list(self.to), "subject": self.subject, "body": self.body}


def select_items(items: Iterable[ActionItem], owner_name: str) -> list[ActionItem]:
    """Open items (overdue included) resolved to exactly this person."""
    return [
        i
        for i in items
        if i.status is Status.OPEN
        and i.owner_status is OwnerStatus.RESOLVED
        and i.owner == owner_name
    ]


def order_items(
    items: Sequence[ActionItem], today: date
) -> tuple[list[ActionItem], list[ActionItem], list[ActionItem]]:
    """R28: overdue (oldest due first) → upcoming by due date → no/unresolved due."""
    dated = sorted((i for i in items if i.due_date is not None), key=lambda i: (i.due_date, i.id))
    overdue = [i for i in dated if i.is_overdue(today)]
    upcoming = [i for i in dated if not i.is_overdue(today)]
    nodue = sorted((i for i in items if i.due_date is None), key=lambda i: (i.first_seen, i.id))
    return overdue, upcoming, nodue


def _sentence(task: str) -> str:
    return task[:1].upper() + task[1:] if task else task


def item_line(item: ActionItem, today: date) -> str:
    parts = [f"- [{item.id}] {_sentence(item.task)}"]
    if item.due_date is not None:
        parts.append(f"(due {item.due_date.isoformat()})")
        if item.is_overdue(today):
            late = (today - item.due_date).days
            parts.append(f"[OVERDUE, {late} day{'s' if late != 1 else ''}]")
    elif item.due_raw:
        parts.append(f"(due phrase: {item.due_raw})")
    if item.source_files:
        latest = max(item.source_files, key=lambda s: (s.meeting_date, s.file))
        parts.append(f"from {latest.file}")
    return " ".join(parts)


def _section(title: str, items: Sequence[ActionItem], today: date) -> str:
    if not items:
        return ""
    lines = "\n".join(item_line(i, today) for i in items)
    return f"\n{title} ({len(items)}):\n{lines}\n"


def load_template(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise ConfigError(f"Cannot read template {path}: {exc}") from exc


def _split_template(template: str) -> tuple[str, str]:
    lines = template.replace("\r\n", "\n").split("\n")
    if not lines or not lines[0].startswith("Subject:"):
        raise ConfigError("Template must start with a 'Subject: ...' line.")
    if len(lines) > 1 and lines[1].strip():
        raise ConfigError("Template needs a blank line between the Subject line and the body.")
    return lines[0].removeprefix("Subject:").strip(), "\n".join(lines[2:])


def render_draft(
    person: Person, items: Sequence[ActionItem], today: date, template: str = DEFAULT_TEMPLATE
) -> EmailDraft:
    overdue, upcoming, nodue = order_items(items, today)
    values = {
        "first_name": person.name.split()[0],
        "full_name": person.name,
        "count": str(len(items)),
        "overdue_count": str(len(overdue)),
        "today": today.isoformat(),
        "overdue_section": _section("Overdue", overdue, today),
        "upcoming_section": _section("Coming up", upcoming, today),
        "nodue_section": _section("No due date", nodue, today),
    }
    subject_template, body_template = _split_template(template)
    try:
        subject = Template(subject_template).substitute(values)
        body = Template(body_template).substitute(values)
    except KeyError as exc:
        raise ConfigError(f"Unknown template placeholder ${exc.args[0]}.") from exc
    except ValueError as exc:
        raise ConfigError(f"Invalid template placeholder: {exc}.") from exc
    warnings: tuple[str, ...] = ()
    if not person.email:
        warnings = (
            f"NO_RECIPIENT_EMAIL: no email for {person.name} (add it to people.yaml); "
            "the draft will have an empty To.",
        )
    return EmailDraft(
        owner=person.name,
        to=(person.email,) if person.email else (),
        subject=subject,
        body=body.strip("\n") + "\n",
        item_ids=tuple(i.id for i in [*overdue, *upcoming, *nodue]),
        warnings=warnings,
    )
