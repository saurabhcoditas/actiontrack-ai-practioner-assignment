"""Typer command-line interface: a thin layer that parses arguments, calls services,
renders output and maps domain errors to exit codes (design §9)."""

from __future__ import annotations

import functools
import traceback
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Annotated

import typer

from actiontrack import __version__
from actiontrack.config import Settings, load_settings, parse_iso_date, utc_now
from actiontrack.ingest import IngestOptions, ingest_folder
from actiontrack.models import ActionTrackError, StrictModeError
from actiontrack.people import Person, Roster, build_roster, load_people_yaml
from actiontrack.queries import (
    StatusFilter,
    filter_items,
    owner_filter,
    possibly_theirs,
    sort_items,
)
from actiontrack.report import (
    ingest_json,
    items_json,
    make_console,
    make_error_console,
    render_ingest,
    render_items,
)
from actiontrack.store import Store

app = typer.Typer(
    name="actiontrack",
    help="Track meeting-note action items and draft follow-up emails (drafts only, never sent).",
    no_args_is_help=True,
    add_completion=False,
    pretty_exceptions_enable=False,
)

INTERNAL_ERROR = 70


@dataclass
class GlobalOptions:
    db: str | None = None
    today: str | None = None
    people: str | None = None

    def settings(self, threshold: int | None = None) -> Settings:
        return load_settings(db=self.db, today=self.today, people=self.people, threshold=threshold)


def handle_errors[**P, R](func: Callable[P, R]) -> Callable[P, R]:
    """Map ActionTrackError → its exit code; anything unexpected → 70 (N1, N6)."""

    @functools.wraps(func)
    def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
        try:
            return func(*args, **kwargs)
        except (typer.Exit, typer.Abort):
            raise
        except ActionTrackError as exc:
            make_error_console().print(f"[red]Error:[/red] {exc.message}")
            raise typer.Exit(exc.exit_code) from exc
        except Exception as exc:
            console = make_error_console()
            console.print(f"[red]Internal error:[/red] {exc}")
            if load_settings_safe_debug():
                console.print(traceback.format_exc())
            raise typer.Exit(INTERNAL_ERROR) from exc

    return wrapper


def load_settings_safe_debug() -> bool:
    try:
        return load_settings(today="2000-01-01").debug
    except ActionTrackError:
        return False


def _options(ctx: typer.Context) -> GlobalOptions:
    obj = ctx.find_root().obj
    return obj if isinstance(obj, GlobalOptions) else GlobalOptions()


def _directory(settings: Settings) -> tuple[Person, ...]:
    return tuple(load_people_yaml(settings.people_path)) if settings.people_path else ()


def _version_callback(value: bool) -> None:
    if value:
        typer.echo(f"actiontrack {__version__}")
        raise typer.Exit()


@app.callback()
def root(
    ctx: typer.Context,
    db: Annotated[
        str | None,
        typer.Option("--db", help="SQLite path (env ACTIONTRACK_DB).", show_default=False),
    ] = None,
    today: Annotated[
        str | None,
        typer.Option("--today", help="Override today, YYYY-MM-DD (env ACTIONTRACK_TODAY)."),
    ] = None,
    people: Annotated[
        str | None,
        typer.Option("--people", help="people.yaml directory (env ACTIONTRACK_PEOPLE)."),
    ] = None,
    version: Annotated[
        bool,
        typer.Option("--version", callback=_version_callback, is_eager=True, help="Show version."),
    ] = False,
) -> None:
    """actiontrack: meeting-note action items → tracked items → Gmail drafts (never sent)."""
    ctx.obj = GlobalOptions(db=db, today=today, people=people)


# --------------------------------------------------------------------------- ingest


@app.command()
@handle_errors
def ingest(
    ctx: typer.Context,
    folder: Annotated[Path, typer.Argument(help="Folder with .md meeting notes (read-only).")],
    since: Annotated[str | None, typer.Option(help="Only notes dated on/after YYYY-MM-DD.")] = None,
    strict: Annotated[
        bool, typer.Option("--strict", help="Exit 6 if any malformed file was skipped.")
    ] = False,
    dedup_threshold: Annotated[
        int | None, typer.Option(help="Fuzzy match threshold 1-100 (default 88).")
    ] = None,
    json_output: Annotated[bool, typer.Option("--json", help="Print the report as JSON.")] = False,
) -> None:
    """Parse every meeting note in FOLDER and store its action items."""
    settings = _options(ctx).settings(threshold=dedup_threshold)
    options = IngestOptions(
        since=parse_iso_date(since, "--since date") if since else None,
        threshold=settings.dedup_threshold,
        directory=_directory(settings),
    )
    with Store.open(settings.db_path) as store:
        report = ingest_folder(folder, store, options, utc_now)
    if json_output:
        typer.echo(ingest_json(report))
    else:
        render_ingest(report, make_console())
    if strict and report.malformed:
        raise StrictModeError(
            f"--strict: {len(report.malformed)} malformed file(s) skipped "
            f"({', '.join(i.file for i in report.malformed)})."
        )


# --------------------------------------------------------------------------- placeholders


def _not_yet() -> None:
    typer.echo("not implemented yet", err=True)
    raise typer.Exit(2)


def _roster(store: Store, settings: Settings) -> Roster:
    return build_roster([store.people_names()], _directory(settings))


@app.command("list")
@handle_errors
def list_items(
    ctx: typer.Context,
    owner: Annotated[
        str | None,
        typer.Option(help="Full name, 'Priya N.', alias, email, or unassigned|ambiguous|unknown."),
    ] = None,
    status: Annotated[StatusFilter | None, typer.Option(help="open | done | overdue")] = None,
    due_before: Annotated[
        str | None, typer.Option(help="Only items due strictly before YYYY-MM-DD.")
    ] = None,
    json_output: Annotated[bool, typer.Option("--json", help="Print items as JSON.")] = False,
) -> None:
    """List action items. Filters combine (AND); overdue is computed against today."""
    settings = _options(ctx).settings()
    cutoff = parse_iso_date(due_before, "--due-before date") if due_before else None
    with Store.open(settings.db_path) as store:
        items = [r.to_item() for r in store.load_items()]
        who = owner_filter(owner, _roster(store, settings)) if owner else None
    selected = sort_items(filter_items(items, settings.today, who, status, cutoff))
    if json_output:
        typer.echo(items_json(selected, settings.today))
        return
    note = None
    if who is not None and who.name:
        maybe = possibly_theirs(items, who.name)
        if maybe:
            note = (
                f"Note: {len(maybe)} ambiguous item(s) may also belong to {who.name}: "
                f"{', '.join(i.id for i in maybe)} (not assigned; see `actiontrack show <id>`)."
            )
    if not items:
        make_console().print("No items yet. Run `actiontrack ingest <folder>` first.")
        return
    render_items(selected, settings.today, make_console(), note)


@app.command()
@handle_errors
def done(
    ctx: typer.Context,
    item_id: Annotated[str, typer.Argument(metavar="ID", help="Item id, e.g. AT-0004 or 4.")],
) -> None:
    """Mark an item as done (completed_by=cli, audited)."""
    settings = _options(ctx).settings()
    with Store.open(settings.db_path) as store:
        item, changed = store.mark_done(item_id, settings.today, utc_now())
    console = make_console()
    if changed:
        console.print(f"{item.id} marked done: {item.task}")
    else:
        console.print(
            f"{item.id} is already done (completed {item.completed_at}); nothing changed."
        )


@app.command()
@handle_errors
def reopen(
    ctx: typer.Context,
    item_id: Annotated[str, typer.Argument(metavar="ID", help="Item id, e.g. AT-0004.")],
) -> None:
    """Reopen an item that was marked done by mistake (audited)."""
    settings = _options(ctx).settings()
    with Store.open(settings.db_path) as store:
        item, changed = store.reopen(item_id, utc_now())
    console = make_console()
    if changed:
        console.print(f"{item.id} reopened: {item.task}")
    else:
        console.print(f"{item.id} is already open; nothing changed.")


@app.command()
def followup() -> None:
    """Draft a follow-up email (Gmail draft, never sent)."""
    _not_yet()


def main() -> None:
    app()
