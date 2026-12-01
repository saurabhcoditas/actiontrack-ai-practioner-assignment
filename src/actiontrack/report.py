"""Rendering: Rich tables and panels, plus JSON / CSV / Markdown serialisation."""

from __future__ import annotations

import csv
import io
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
from actiontrack.models import ActionItem, AuditEntry, IngestReport, OwnerStatus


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


# --------------------------------------------------------------------------- show (R34)


def show_json(
    item: ActionItem, linked: Sequence[ActionItem], audit: Sequence[AuditEntry], today: date
) -> str:
    return json.dumps(
        {
            "item": item_dict(item, today),
            "linked": [{"id": i.id, "owner": i.owner, "task": i.task} for i in linked],
            "audit": [a.model_dump(mode="json") for a in audit],
        },
        indent=2,
        ensure_ascii=False,
    )


def render_show(
    item: ActionItem,
    linked: Sequence[ActionItem],
    audit: Sequence[AuditEntry],
    today: date,
    console: Console,
) -> None:
    lines = Text()
    lines.append(f"{item.id}  {item.task}\n", style="bold")
    lines.append(f"Owner: {owner_label(item)} [{item.owner_status.value}]")
    if item.owner_raw:
        lines.append(f" · written as {item.owner_raw!r}")
    lines.append(f" · email {item.owner_email or '-'}\n")
    if item.owner_candidates:
        lines.append(f"Candidates: {', '.join(item.owner_candidates)} (not guessed)\n")
    if item.collaborators:
        lines.append(f"Collaborators: {', '.join(item.collaborators)}\n")
    due = item.due_date.isoformat() if item.due_date else "-"
    lines.append(f"Due: {due} [{item.due_status.value}]")
    if item.due_raw:
        lines.append(f" · phrase {item.due_raw!r}")
    lines.append("\n")
    status = status_label(item, today)
    lines.append(f"Status: {status}")
    if item.completed_at:
        by = item.completed_by.value if item.completed_by else "?"
        lines.append(f" · completed {item.completed_at} by {by}")
    lines.append("\n")
    lines.append(
        f"First seen {item.first_seen} · last seen {item.last_seen} · "
        f"fingerprint {item.fingerprint}"
    )
    if item.group_id:
        lines.append(f"\nGroup: {item.group_id}")
    console.print(Panel(lines, expand=False))

    if linked:
        console.print(
            "Linked items (same source line, D1): "
            + ", ".join(f"{i.id} ({i.owner})" for i in linked),
            markup=False,
        )

    sources = Table(title=f"Sources ({len(item.source_files)})", title_justify="left")
    for column in ("Meeting", "File:Line", "Checked", "Line"):
        sources.add_column(column, overflow="fold")
    for source in item.source_files:
        sources.add_row(
            source.meeting_date.isoformat(),
            f"{source.file}:{source.line}",
            "x" if source.checked else "",
            Text(source.raw_line),
        )
    console.print(sources)

    if audit:
        table = Table(title="Audit log", title_justify="left")
        for column in ("When (UTC)", "Actor", "Action", "Status", "Detail"):
            table.add_column(column, overflow="fold")
        for entry in audit:
            table.add_row(
                entry.at.isoformat(),
                entry.actor,
                entry.action,
                f"{entry.old_status or '-'} → {entry.new_status}",
                Text(entry.detail or ""),
            )
        console.print(table)
    else:
        console.print("Audit log: no status changes yet.")


# --------------------------------------------------------------------------- stats (R36)


def render_stats(stats: dict[str, Any], console: Console) -> None:
    console.print(
        f"Items: {stats['total']} · Open: {stats['open']} · Overdue: {stats['overdue']} · "
        f"Done: {stats['done']} (today = {stats['today']})"
    )
    if stats["by_owner"]:
        table = Table(title="By owner", title_justify="left")
        table.add_column("Owner", overflow="fold")
        for column in ("Open", "Overdue", "Done", "Total"):
            table.add_column(column, justify="right")
        for row in stats["by_owner"]:
            table.add_row(
                escape(row["owner"]),
                str(row["open"]),
                str(row["overdue"]),
                str(row["done"]),
                str(row["total"]),
            )
        console.print(table)
    owner_status = ", ".join(f"{k} {v}" for k, v in stats["by_owner_status"].items())
    due_status = ", ".join(f"{k} {v}" for k, v in stats["by_due_status"].items())
    console.print(f"Owner status: {owner_status or '-'} · Due status: {due_status or '-'}")
    oldest = stats["oldest_open"]
    if oldest:
        console.print(
            Text(
                f"Oldest open item: {oldest['id']} ({oldest['owner']}): {oldest['task']}; "
                f"first seen {oldest['first_seen']}, {oldest['age_days']} days ago"
            )
        )


# --------------------------------------------------------------------------- export (R37)

CSV_FIELDS = (
    "id",
    "owner",
    "owner_status",
    "owner_candidates",
    "owner_email",
    "owner_raw",
    "task",
    "due_date",
    "due_raw",
    "due_status",
    "status",
    "overdue",
    "first_seen",
    "last_seen",
    "completed_at",
    "completed_by",
    "group_id",
    "sources",
)


def _sources(item: ActionItem) -> str:
    return "; ".join(f"{s.file}:{s.line}" for s in item.source_files)


def export_csv(items: Sequence[ActionItem], today: date) -> str:
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=CSV_FIELDS, lineterminator="\n")
    writer.writeheader()
    for item in items:
        writer.writerow(
            {
                "id": item.id,
                "owner": item.owner,
                "owner_status": item.owner_status.value,
                "owner_candidates": " | ".join(item.owner_candidates),
                "owner_email": item.owner_email or "",
                "owner_raw": item.owner_raw or "",
                "task": item.task,
                "due_date": item.due_date.isoformat() if item.due_date else "",
                "due_raw": item.due_raw or "",
                "due_status": item.due_status.value,
                "status": item.status.value,
                "overdue": "true" if item.is_overdue(today) else "false",
                "first_seen": item.first_seen.isoformat(),
                "last_seen": item.last_seen.isoformat(),
                "completed_at": item.completed_at.isoformat() if item.completed_at else "",
                "completed_by": item.completed_by.value if item.completed_by else "",
                "group_id": item.group_id or "",
                "sources": _sources(item),
            }
        )
    return buffer.getvalue()


def _md(text: str) -> str:
    return text.replace("|", "\\|").replace("\n", " ")


def export_markdown(items: Sequence[ActionItem], today: date) -> str:
    lines = ["| ID | Owner | Task | Due | Status | Sources |", "|---|---|---|---|---|---|"]
    for item in items:
        lines.append(
            f"| {item.id} | {_md(owner_label(item))} | {_md(item.task)} | {_md(due_label(item))} "
            f"| {status_label(item, today)} | {_md(_sources(item))} |"
        )
    return "\n".join(lines) + "\n"
