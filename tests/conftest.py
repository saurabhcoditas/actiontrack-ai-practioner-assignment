from __future__ import annotations

from collections.abc import Callable
from datetime import date
from pathlib import Path

import pytest
from click.testing import Result
from typer.testing import CliRunner

FIXTURES = Path(__file__).parent / "fixtures"
NOTES = FIXTURES / "notes"
MALFORMED = NOTES / "malformed"
DUPES = FIXTURES / "notes_dupes"
REAL_NOTES = Path(__file__).parent.parent / "notes"
TODAY = date(2026, 10, 15)  # frozen: realistic mix of overdue / not overdue

CLI_ENV = {
    "COLUMNS": "200",
    "NO_COLOR": "1",
    "TERM": "dumb",
    "ACTIONTRACK_ENV_FILE": "",  # never read a developer's .env in tests
    "ACTIONTRACK_PEOPLE": "",
}

RunCli = Callable[..., Result]


@pytest.fixture
def db_path(tmp_path: Path) -> Path:
    return tmp_path / "at.db"


@pytest.fixture
def run(db_path: Path) -> RunCli:
    """CliRunner wrapper that always passes --db and a frozen --today."""
    from actiontrack.cli import app

    def _run(*args: str, input: str | None = None, today: date = TODAY) -> Result:
        return CliRunner().invoke(
            app,
            ["--db", str(db_path), "--today", today.isoformat(), *args],
            input=input,
            env=CLI_ENV,
        )

    return _run
