"""Rendering: Rich tables and panels, plus JSON / CSV / Markdown serialisation."""

from __future__ import annotations

import json
from collections.abc import Sequence
from datetime import date
from typing import Any

from rich.console import Console
from rich.markup import escape
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from actiontrack.email_drafts import EmailDraft
from actiontrack.models import ActionItem, IngestReport, OwnerStatus


def make_console() -> Console:
    """Created per command so CliRunner's captured stdout is used."""
    return Console(highlight=False, soft_wrap=False, emoji=False)


def make_error_console() -> Console:
    return Console(stderr=True, highlight=False, soft_wrap=True, emoji=False)


# --------------------------------------------------------------------------- ingest (R20)


def render_ingest(report: IngestReport, console: Console) -> None:
    console.print(f"[bold]Ingest report[/bold] for {report.folder}")
    console.print(
        f"Files: {report.files_scanned} scanned · {report.files_parsed} parsed · "
        f"{len(report.skipped)} skipped · {report.files_filtered} filtered by --since"
    )
    console.print(
        f"Items: {report.items_new} new · {report.items_merged} merged · "
        f"{report.items_updated} updated · {report.items_unchanged} unchanged "
        f"({report.elapsed_ms} ms)"
    )

    if report.skipped:
        table = Table(title="Skipped files", title_justify="left", show_lines=False)
        for column in ("File", "Code", "Reason", "Hint"):
            table.add_column(column, overflow="fold")
        for issue in report.skipped:
            table.add_row(issue.file, issue.code, issue.message, issue.hint or "")
        console.print(table)

    no_attendees = [w for w in report.warnings if w.code == "MISSING_ATTENDEES"]
    if no_attendees:
        lines = [f"• {w.file}: no attendee list" for w in no_attendees]
        if report.roster_matches:
            lines.append("Owners matched via other notes (D4):")
            lines.extend(f"  - {m}" for m in report.roster_matches)
        console.print(
            Panel("\n".join(lines), title="⚠ No attendee list", border_style="yellow", expand=False)
        )

    others = [w for w in report.warnings if w.code != "MISSING_ATTENDEES"]
    if others:
        table = Table(title=f"Warnings ({len(others)})", title_justify="left")
        for column in ("Where", "Code", "Message"):
            table.add_column(column, overflow="fold")
        for warning in others:
            where = f"{warning.file}:{warning.line}" if warning.line else warning.file
            table.add_row(where, warning.code, warning.message)
        console.print(table)


def ingest_json(report: IngestReport) -> str:
    return report.model_dump_json(indent=2)


# --------------------------------------------------------------------------- items (R23, R38)


def owner_label(item: ActionItem) -> str:
    if item.owner_status is OwnerStatus.AMBIGUOUS:
        return f"{item.owner} (ambiguous: {' / '.join(item.owner_candidates)})"
    if item.owner_status is OwnerStatus.UNKNOWN:
        return f"{item.owner} (unknown)"
    if item.owner_status is OwnerStatus.UNASSIGNED:
        return f"unassigned ({item.owner_raw})" if item.owner_raw else "unassigned"
    return item.owner


def due_label(item: ActionItem) -> str:
    if item.due_date is not None:
        return item.due_date.isoformat()
    if item.due_raw:
        return f"? ({item.due_raw})"
    return "-"


def status_label(item: ActionItem, today: date) -> str:
    if item.is_overdue(today):
        return "OVERDUE"
    return item.status.value


def item_dict(item: ActionItem, today: date) -> dict[str, Any]:
    data = item.model_dump(mode="json", include=set(ActionItem.model_fields))
    data["overdue"] = item.is_overdue(today)
    return data


def items_json(items: Sequence[ActionItem], today: date) -> str:
    return json.dumps([item_dict(i, today) for i in items], indent=2, ensure_ascii=False)


def render_items(
    items: Sequence[ActionItem], today: date, console: Console, note: str | None = None
) -> None:
    if not items:
        console.print("No items match.")
        return
    table = Table(show_lines=False)
    table.add_column("ID", no_wrap=True)
    table.add_column("Owner", overflow="fold")
    table.add_column("Task", overflow="fold", ratio=3)
    table.add_column("Due", no_wrap=True)
    table.add_column("Status", no_wrap=True)
    table.add_column("Src", justify="right")
    for item in items:
        label = status_label(item, today)
        style = "red" if label == "OVERDUE" else ("green" if label == "done" else "")
        table.add_row(
            item.id,
            escape(owner_label(item)),
            escape(item.task),
            due_label(item),
            f"[{style}]{label}[/{style}]" if style else label,
            str(len(item.source_files)),
        )
    console.print(table)
    console.print(f"{len(items)} item(s) · today = {today.isoformat()}")
    if note:
        console.print(note)


# --------------------------------------------------------------------------- drafts (R27, R31)


def render_draft_preview(draft: EmailDraft, console: Console) -> None:
    header = Text()
    header.append(f"To: {', '.join(draft.to) or '(empty: no email known)'}\n")
    header.append(f"Subject: {draft.subject}\n\n")
    header.append(draft.body)
    console.print(
        Panel(
            header, title=f"Draft for {draft.owner} (not sent)", border_style="cyan", expand=False
        )
    )
    for warning in draft.warnings:
        console.print(Text(f"⚠ {warning}", style="yellow"))
