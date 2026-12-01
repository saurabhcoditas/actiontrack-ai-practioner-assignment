"""Typer command-line interface: a thin layer that parses arguments, calls services,
renders output and maps domain errors to exit codes (design §9)."""

from __future__ import annotations

import functools
import json
import sys
import traceback
from collections.abc import Callable
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path
from typing import Annotated

import typer

from actiontrack import __version__
from actiontrack.config import Settings, load_settings, parse_iso_date, utc_now
from actiontrack.email_drafts import (
    DEFAULT_TEMPLATE,
    EmailDraft,
    load_template,
    render_draft,
    select_items,
)
from actiontrack.gmail_mcp import (
    SessionFactory,
    create_drafts,
    ensure_allowed,
    stdio_session_factory,
)
from actiontrack.ingest import IngestOptions, ingest_folder
from actiontrack.llm_assist import LineInterpreter, LlmUnavailableError, make_anthropic_interpreter
from actiontrack.models import (
    AbortedError,
    ActionTrackError,
    ConfigError,
    Issue,
    OwnerStatus,
    Status,
    StrictModeError,
)
from actiontrack.people import Person, Roster, build_roster, load_people_yaml, resolve_query
from actiontrack.queries import (
    StatusFilter,
    compute_stats,
    filter_items,
    owner_filter,
    possibly_theirs,
    select_open_resolved,
    sort_items,
)
from actiontrack.report import (
    export_csv,
    export_markdown,
    ingest_json,
    items_json,
    make_console,
    make_error_console,
    render_draft_preview,
    render_ingest,
    render_items,
    render_show,
    render_stats,
    show_json,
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
    # Injected so tests can use a fake MCP session; production = local Gmail MCP over stdio.
    session_factory: Callable[[Settings], SessionFactory] = stdio_session_factory
    # R32: without a TTY (and without --yes) never wait for an answer; abort instead.
    is_interactive: Callable[[], bool] = lambda: sys.stdin.isatty()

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
    if isinstance(ctx.obj, GlobalOptions):
        ctx.obj.db, ctx.obj.today, ctx.obj.people = db, today, people
    else:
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
    llm_assist: Annotated[
        bool,
        typer.Option(
            "--llm-assist", help="Send ONLY unparseable lines to Claude (needs actiontrack[llm])."
        ),
    ] = False,
    json_output: Annotated[bool, typer.Option("--json", help="Print the report as JSON.")] = False,
) -> None:
    """Parse every meeting note in FOLDER and store its action items."""
    settings = _options(ctx).settings(threshold=dedup_threshold)
    interpreter: LineInterpreter | None = None
    unavailable: str | None = None
    if llm_assist:
        try:
            interpreter = make_anthropic_interpreter(settings.llm_model)
        except LlmUnavailableError as exc:
            unavailable = str(exc)
    options = IngestOptions(
        since=parse_iso_date(since, "--since date") if since else None,
        threshold=settings.dedup_threshold,
        directory=_directory(settings),
        llm_assist=interpreter,
    )
    with Store.open(settings.db_path) as store:
        report = ingest_folder(folder, store, options, utc_now)
    if unavailable:
        report.warnings.insert(
            0,
            Issue(
                file="(llm-assist)",
                code="LLM_ASSIST_UNAVAILABLE",
                message=f"--llm-assist skipped: {unavailable}; rules only",
            ),
        )
    if json_output:
        typer.echo(ingest_json(report))
    else:
        render_ingest(report, make_console())
    if strict and report.malformed:
        raise StrictModeError(
            f"--strict: {len(report.malformed)} malformed file(s) skipped "
            f"({', '.join(i.file for i in report.malformed)})."
        )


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
@handle_errors
def show(
    ctx: typer.Context,
    item_id: Annotated[str, typer.Argument(metavar="ID", help="Item id, e.g. AT-0004.")],
    json_output: Annotated[bool, typer.Option("--json", help="Print as JSON.")] = False,
) -> None:
    """Show every detail of one item: sources (file:line), linked items, audit log."""
    settings = _options(ctx).settings()
    with Store.open(settings.db_path) as store:
        record = store.get_item(item_id)
        linked = [
            r.to_item()
            for r in (store.items_in_group(record.group_id) if record.group_id else [])
            if r.id != record.id
        ]
        audit = store.audit_for(record.id)
    item = record.to_item()
    if json_output:
        typer.echo(show_json(item, linked, audit, settings.today))
    else:
        render_show(item, linked, audit, settings.today, make_console())


@app.command()
@handle_errors
def stats(
    ctx: typer.Context,
    json_output: Annotated[bool, typer.Option("--json", help="Print as JSON.")] = False,
) -> None:
    """Counts by owner and status, overdue count, oldest open item."""
    settings = _options(ctx).settings()
    with Store.open(settings.db_path) as store:
        items = [r.to_item() for r in store.load_items()]
    data = compute_stats(items, settings.today)
    if json_output:
        typer.echo(json.dumps(data, indent=2, ensure_ascii=False))
    else:
        render_stats(data, make_console())


class ExportFormat(StrEnum):
    CSV = "csv"
    JSON = "json"
    MD = "md"


@app.command()
@handle_errors
def export(
    ctx: typer.Context,
    fmt: Annotated[
        ExportFormat, typer.Option("--format", help="csv | json | md")
    ] = ExportFormat.CSV,
    output: Annotated[Path | None, typer.Option(help="Write to FILE instead of stdout.")] = None,
) -> None:
    """Export all items (with computed overdue) as CSV, JSON or Markdown."""
    settings = _options(ctx).settings()
    with Store.open(settings.db_path) as store:
        items = [r.to_item() for r in store.load_items()]
    renderers = {
        ExportFormat.CSV: export_csv,
        ExportFormat.JSON: lambda i, d: items_json(i, d) + "\n",
        ExportFormat.MD: export_markdown,
    }
    text = renderers[fmt](items, settings.today)
    if output is None:
        typer.echo(text, nl=False)
        return
    try:
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(text, encoding="utf-8")
    except OSError as exc:
        raise ConfigError(f"Cannot write {output}: {exc.strerror or exc}") from exc
    make_console().print(f"Exported {len(items)} item(s) to {output} ({fmt.value}).")


# --------------------------------------------------------------------------- followup


def _confirm(question: str, assume_yes: bool, interactive: bool) -> bool:
    if assume_yes:
        return True
    if not interactive:
        return False
    try:
        return typer.confirm(question, default=False)
    except typer.Abort:  # EOF / non-interactive without --yes
        return False


@app.command()
@handle_errors
def followup(
    ctx: typer.Context,
    owner: Annotated[
        str | None, typer.Argument(help="Full name, 'Priya N.', alias or email.")
    ] = None,
    all_owners: Annotated[
        bool, typer.Option("--all", help="One draft per resolved owner with open items.")
    ] = False,
    dry_run: Annotated[
        bool, typer.Option("--dry-run", help="Print the draft(s); never contact Gmail.")
    ] = False,
    yes: Annotated[bool, typer.Option("--yes", "-y", help="Do not ask for confirmation.")] = False,
    template: Annotated[
        Path | None, typer.Option(help="Custom template (Subject line, blank line, body).")
    ] = None,
) -> None:
    """Draft follow-up email(s) as Gmail DRAFTS for human review. Never sends."""
    options = _options(ctx)
    settings = options.settings()
    ensure_allowed(settings.gmail_draft_tool)  # exit 7 before anything else (R30)
    if all_owners == bool(owner):
        raise ConfigError("Give exactly one of OWNER or --all.")
    text = load_template(template) if template else DEFAULT_TEMPLATE
    console = make_console()

    with Store.open(settings.db_path) as store:
        items = [r.to_item() for r in store.load_items()]
        roster = _roster(store, settings)

    drafts: list[EmailDraft] = []
    if owner:
        person = resolve_query(owner, roster)
        mine = select_items(items, person.name)
        if not mine:
            console.print(f"No open items for {person.name}; nothing drafted.")
            return
        drafts.append(render_draft(person, mine, settings.today, text))
    else:
        names = sorted({i.owner for i in select_open_resolved(items)})
        for name in names:
            person = roster.get(name) or Person(name)
            drafts.append(render_draft(person, select_items(items, name), settings.today, text))
        skipped = [
            i
            for i in items
            if i.status is Status.OPEN and i.owner_status is not OwnerStatus.RESOLVED
        ]
        if skipped:
            console.print(
                f"Skipped {len(skipped)} open item(s) without a single resolved owner "
                f"(ambiguous/unknown/unassigned): {', '.join(i.id for i in skipped)}"
            )
        if not drafts:
            console.print("No resolved owners with open items; nothing drafted.")
            return

    for draft in drafts:
        render_draft_preview(draft, console)
    if dry_run:
        console.print(f"Dry run: {len(drafts)} draft(s) shown; Gmail was not contacted.")
        return

    interactive = options.is_interactive()
    approved = [
        d for d in drafts if _confirm(f"Create Gmail draft for {d.owner}?", yes, interactive)
    ]
    if not approved:
        hint = "" if yes or interactive else " (not an interactive terminal: pass --yes)"
        raise AbortedError(f"No draft created{hint}.")
    results = create_drafts(approved, options.session_factory(settings), settings.gmail_draft_tool)
    for result in results:
        draft_id = result.draft_id or "unknown id"
        console.print(
            f"Draft created for {result.owner} ({draft_id}). "
            "Not sent; review and send it yourself from Gmail → Drafts."
        )


def main() -> None:
    app()
