from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
from click.testing import Result
from typer.testing import CliRunner

from actiontrack.cli import GlobalOptions, app
from actiontrack.gmail_mcp import FORBIDDEN_PATTERN
from tests.conftest import CLI_ENV, DUPES, NOTES, TODAY
from tests.fakes import FakeMcpSession, factory_for

PEOPLE = Path(__file__).parent.parent / "people.example.yaml"


class Harness:
    def __init__(self, db: Path, interactive: bool = True) -> None:
        self.db = db
        self.fake = FakeMcpSession()
        self.factory_calls = 0
        self.interactive = interactive

    def _factory(self, settings: Any) -> Any:
        self.factory_calls += 1
        return factory_for(self.fake)

    def __call__(
        self, *args: str, input: str | None = None, env: dict[str, str] | None = None
    ) -> Result:
        return CliRunner().invoke(
            app,
            ["--db", str(self.db), "--today", TODAY.isoformat(), *args],
            input=input,
            env={**CLI_ENV, **(env or {})},
            obj=GlobalOptions(
                session_factory=self._factory, is_interactive=lambda: self.interactive
            ),
        )


@pytest.fixture
def cli(tmp_path: Path) -> Harness:
    harness = Harness(tmp_path / "at.db")
    assert harness("ingest", str(DUPES)).exit_code == 0
    return harness


def test_dry_run_never_builds_client(cli: Harness) -> None:
    result = cli("--people", str(PEOPLE), "followup", "Rahul Mehta", "--dry-run")
    assert result.exit_code == 0, result.output
    assert cli.factory_calls == 0
    assert cli.fake.calls == []
    assert "To: rahul.mehta@example.com" in result.output
    assert "Overdue (1):" in result.output  # login screen due 09-09
    assert "Dry run" in result.output


def test_followup_creates_only_draft(cli: Harness) -> None:
    result = cli("--people", str(PEOPLE), "followup", "Rahul Mehta", "--yes")
    assert result.exit_code == 0, result.output
    assert [name for name, _ in cli.fake.calls] == ["draft_email"]
    assert not any(FORBIDDEN_PATTERN.search(name) for name, _ in cli.fake.calls)
    args = cli.fake.calls[0][1]
    assert args["to"] == ["rahul.mehta@example.com"]
    assert "[AT-0005]" in args["body"]
    assert "Not sent" in result.output
    assert "r-123" in result.output


def test_confirmation_yes_creates_draft(cli: Harness) -> None:
    result = cli("followup", "Rahul Mehta", input="y\n")
    assert result.exit_code == 0, result.output
    assert len(cli.fake.calls) == 1
    assert "NO_RECIPIENT_EMAIL" in result.output  # no people file → empty To, warned
    assert cli.fake.calls[0][1]["to"] == []


def test_declined_confirmation_creates_nothing(cli: Harness) -> None:
    declined = cli("followup", "Rahul Mehta", input="n\n")
    assert declined.exit_code == 1
    assert cli.fake.calls == []
    no_input = cli("followup", "Rahul Mehta")  # EOF on an interactive prompt
    assert no_input.exit_code == 1
    assert cli.fake.calls == []


def test_non_interactive_without_yes_never_waits(cli: Harness) -> None:
    cli.interactive = False
    result = cli("followup", "Rahul Mehta", input="y\n")  # input is ignored: no TTY
    assert result.exit_code == 1
    assert "pass --yes" in result.output
    assert cli.fake.calls == []
    assert cli.factory_calls == 0


def test_ambiguous_owner_errors_with_candidates(tmp_path: Path) -> None:
    cli = Harness(tmp_path / "at.db")
    cli("ingest", str(NOTES))
    result = cli("followup", "Priya", "--dry-run")
    assert result.exit_code == 3
    assert "Priya Nair" in result.output
    assert "Priya Shah" in result.output
    assert "full name" in result.output
    assert cli.factory_calls == 0


def test_unknown_owner_and_no_items(cli: Harness) -> None:
    assert cli("followup", "Bob", "--dry-run").exit_code == 4
    nothing = cli("followup", "Priya Nair", "--yes")  # her only item is done
    assert nothing.exit_code == 0
    assert "No open items" in nothing.output
    assert cli.fake.calls == []


def test_all_skips_ambiguous(tmp_path: Path) -> None:
    cli = Harness(tmp_path / "at.db")
    cli("ingest", str(NOTES))
    result = cli("--people", str(PEOPLE), "followup", "--all", "--yes")
    assert result.exit_code == 0, result.output
    owners = {tuple(args["to"]) for _, args in cli.fake.calls}
    assert ("priya.shah@example.com",) in owners
    assert all(name == "draft_email" for name, _ in cli.fake.calls)
    assert "Skipped" in result.output
    assert "ambiguous" in result.output


def test_forbidden_tool_exit_7(cli: Harness) -> None:
    result = cli(
        "followup", "Rahul Mehta", "--yes", env={"ACTIONTRACK_GMAIL_DRAFT_TOOL": "send_email"}
    )
    assert result.exit_code == 7
    assert "never sends" in result.output
    assert cli.fake.calls == []
    assert cli.factory_calls == 0


def test_gmail_failure_exit_5(cli: Harness) -> None:
    cli.fake.error = True
    result = cli("followup", "Rahul Mehta", "--yes")
    assert result.exit_code == 5
    assert "quota" in result.output


def test_usage_errors(cli: Harness) -> None:
    assert cli("followup").exit_code == 2
    assert cli("followup", "Rahul Mehta", "--all").exit_code == 2


def test_custom_template(cli: Harness, tmp_path: Path) -> None:
    template = tmp_path / "t.txt"
    template.write_text("Subject: Hey $first_name\n\n$overdue_section", encoding="utf-8")
    result = cli("followup", "Rahul Mehta", "--dry-run", "--template", str(template))
    assert result.exit_code == 0, result.output
    assert "Subject: Hey Rahul" in result.output
