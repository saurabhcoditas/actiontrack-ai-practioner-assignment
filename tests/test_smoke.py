from typer.testing import CliRunner

from actiontrack import __version__
from actiontrack.cli import app


def test_version_command() -> None:
    result = CliRunner().invoke(app, ["--version"])
    assert result.exit_code == 0
    assert __version__ in result.output


def test_help_lists_commands() -> None:
    result = CliRunner().invoke(app, ["--help"], env={"COLUMNS": "120", "NO_COLOR": "1"})
    assert result.exit_code == 0
    for command in ("ingest", "list", "done", "followup"):
        assert command in result.output
