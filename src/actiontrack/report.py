"""Rendering: Rich tables and panels, plus JSON / CSV / Markdown serialisation."""

from __future__ import annotations

from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from actiontrack.models import IngestReport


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
