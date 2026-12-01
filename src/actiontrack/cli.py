"""Typer command-line interface (thin layer over the services)."""

from __future__ import annotations

from typing import Annotated

import typer

from actiontrack import __version__

app = typer.Typer(
    name="actiontrack",
    help="Track meeting-note action items and draft follow-up emails (drafts only, never sent).",
    no_args_is_help=True,
    add_completion=False,
)


def _version_callback(value: bool) -> None:
    if value:
        typer.echo(f"actiontrack {__version__}")
        raise typer.Exit()


@app.callback()
def root(
    version: Annotated[
        bool,
        typer.Option("--version", callback=_version_callback, is_eager=True, help="Show version."),
    ] = False,
) -> None:
    """actiontrack command group."""


def _not_yet() -> None:
    typer.echo("not implemented yet", err=True)
    raise typer.Exit(2)


@app.command()
def ingest() -> None:
    """Parse meeting notes in a folder and store action items."""
    _not_yet()


@app.command("list")
def list_items() -> None:
    """List action items."""
    _not_yet()


@app.command()
def done() -> None:
    """Mark an item as done."""
    _not_yet()


@app.command()
def followup() -> None:
    """Draft a follow-up email (Gmail draft, never sent)."""
    _not_yet()


def main() -> None:
    app()
