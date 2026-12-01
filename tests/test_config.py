from datetime import date
from pathlib import Path

import pytest

from actiontrack.config import (
    DEFAULT_DB,
    load_settings,
    read_dotenv,
    resolve_today,
    server_env,
)
from actiontrack.models import ConfigError


def test_today_precedence() -> None:
    clock = lambda: date(2030, 1, 1)  # noqa: E731
    assert resolve_today("2026-10-15", {"ACTIONTRACK_TODAY": "2026-01-01"}, clock) == date(
        2026, 10, 15
    )
    assert resolve_today(None, {"ACTIONTRACK_TODAY": "2026-01-01"}, clock) == date(2026, 1, 1)
    assert resolve_today(None, {}, clock) == date(2030, 1, 1)


@pytest.mark.parametrize("bad", ["15/10/2026", "2026-13-01", "tomorrow", ""])
def test_invalid_today_raises(bad: str) -> None:
    with pytest.raises(ConfigError, match="today"):
        resolve_today(bad, {}, lambda: date(2026, 1, 1))


def test_dotenv_loaded_env_wins(tmp_path: Path) -> None:
    env_file = tmp_path / ".env"
    env_file.write_text(
        "# comment\nACTIONTRACK_DB=from_dotenv.db\nACTIONTRACK_TODAY='2026-02-02'\n"
        'ACTIONTRACK_GMAIL_MCP_ARGS="-y @artymclabin/gmail-mcp@1.2.4"\nBROKEN LINE\n',
        encoding="utf-8",
    )
    assert read_dotenv(env_file)["ACTIONTRACK_TODAY"] == "2026-02-02"
    settings = load_settings(
        environ={"ACTIONTRACK_ENV_FILE": str(env_file), "ACTIONTRACK_DB": "real_env.db"},
        cwd=tmp_path,
    )
    assert settings.db_path == Path("real_env.db")  # real environment wins over .env
    assert settings.today == date(2026, 2, 2)  # filled from .env
    assert settings.gmail_args == ("-y", "@artymclabin/gmail-mcp@1.2.4")


def test_gmail_env_strips_tool_prefix() -> None:
    env = server_env({"PATH": "/bin", "GMAIL_MCP_TOOL_PREFIX": "x_", "GMAIL_OAUTH_PATH": "/k"})
    assert "GMAIL_MCP_TOOL_PREFIX" not in env
    assert env["GMAIL_OAUTH_PATH"] == "/k"
    assert env["PATH"] == "/bin"


def test_default_db_path(tmp_path: Path) -> None:
    settings = load_settings(
        today="2026-10-15", environ={"ACTIONTRACK_ENV_FILE": str(tmp_path / "none")}, cwd=tmp_path
    )
    assert settings.db_path == DEFAULT_DB
    assert settings.people_path is None
    assert settings.dedup_threshold == 88
    assert settings.gmail_draft_tool == "draft_email"


def test_people_default_and_threshold(tmp_path: Path) -> None:
    (tmp_path / "people.yaml").write_text("people: []\n", encoding="utf-8")
    settings = load_settings(
        today="2026-10-15",
        threshold=None,
        environ={"ACTIONTRACK_ENV_FILE": "", "ACTIONTRACK_DEDUP_THRESHOLD": "90"},
        cwd=tmp_path,
    )
    assert settings.people_path == tmp_path / "people.yaml"
    assert settings.dedup_threshold == 90


@pytest.mark.parametrize("bad", ["abc", "0", "101"])
def test_invalid_threshold(bad: str, tmp_path: Path) -> None:
    with pytest.raises(ConfigError, match="threshold"):
        load_settings(
            today="2026-10-15",
            environ={"ACTIONTRACK_ENV_FILE": "", "ACTIONTRACK_DEDUP_THRESHOLD": bad},
            cwd=tmp_path,
        )
