"""Settings resolution: flags → environment → .env → defaults.

This is the ONLY module allowed to read the system clock (CLAUDE.md hard rule).
"""

from __future__ import annotations

import os
import shlex
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from datetime import UTC, date, datetime
from pathlib import Path

from actiontrack.models import ConfigError

DEFAULT_DB = Path(".actiontrack/actiontrack.db")
DEFAULT_THRESHOLD = 88
DEFAULT_GMAIL_COMMAND = "npx"
DEFAULT_GMAIL_ARGS = "-y @artymclabin/gmail-mcp@1.2.4"
DEFAULT_DRAFT_TOOL = "draft_email"
DEFAULT_LLM_MODEL = "claude-opus-5-5"
STRIPPED_SERVER_ENV = frozenset({"GMAIL_MCP_TOOL_PREFIX"})  # would rename tools → break allowlist


@dataclass(frozen=True)
class Settings:
    db_path: Path
    today: date
    people_path: Path | None
    dedup_threshold: int = DEFAULT_THRESHOLD
    gmail_command: str = DEFAULT_GMAIL_COMMAND
    gmail_args: tuple[str, ...] = tuple(shlex.split(DEFAULT_GMAIL_ARGS))
    gmail_draft_tool: str = DEFAULT_DRAFT_TOOL
    gmail_env: dict[str, str] = field(default_factory=dict)
    llm_model: str = DEFAULT_LLM_MODEL
    debug: bool = False


def system_today() -> date:
    return date.today()


def utc_now() -> datetime:
    return datetime.now(UTC).replace(microsecond=0)


def parse_iso_date(value: str, what: str) -> date:
    try:
        return date.fromisoformat(value.strip())
    except ValueError as exc:
        raise ConfigError(f"Invalid {what} {value!r}: expected YYYY-MM-DD.") from exc


def resolve_today(
    flag: str | None, env: Mapping[str, str], clock: Callable[[], date] = system_today
) -> date:
    """R40: --today beats ACTIONTRACK_TODAY beats the system clock."""
    raw = flag if flag is not None else env.get("ACTIONTRACK_TODAY")
    if raw is None:
        return clock()
    return parse_iso_date(raw, "today")


def read_dotenv(path: Path) -> dict[str, str]:
    """Minimal KEY=VALUE reader (comments, blank lines and quotes handled; bad lines ignored)."""
    values: dict[str, str] = {}
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return values
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue
        key, _, value = stripped.partition("=")
        key = key.strip().removeprefix("export ").strip()
        if not key or " " in key:
            continue
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "'\"":
            value = value[1:-1]
        values[key] = value
    return values


def merged_env(environ: Mapping[str, str], cwd: Path) -> dict[str, str]:
    """Real environment wins; .env only fills gaps."""
    env_file_setting = environ.get("ACTIONTRACK_ENV_FILE")
    if env_file_setting == "":
        dotenv: dict[str, str] = {}
    else:
        env_file = Path(env_file_setting) if env_file_setting else cwd / ".env"
        dotenv = read_dotenv(env_file)
    return {**dotenv, **environ}


def server_env(env: Mapping[str, str]) -> dict[str, str]:
    """Environment handed to the Gmail MCP server process (R46)."""
    return {k: v for k, v in env.items() if k not in STRIPPED_SERVER_ENV}


def _threshold(flag: int | None, env: Mapping[str, str]) -> int:
    raw: object = flag if flag is not None else env.get("ACTIONTRACK_DEDUP_THRESHOLD")
    if raw is None:
        return DEFAULT_THRESHOLD
    try:
        value = int(str(raw))
    except ValueError as exc:
        raise ConfigError(f"Invalid dedup threshold {raw!r}: expected 1-100.") from exc
    if not 1 <= value <= 100:
        raise ConfigError(f"Invalid dedup threshold {value}: expected 1-100.")
    return value


def load_settings(
    *,
    db: str | None = None,
    today: str | None = None,
    people: str | None = None,
    threshold: int | None = None,
    environ: Mapping[str, str] | None = None,
    cwd: Path | None = None,
) -> Settings:
    base_env = os.environ if environ is None else environ
    work = cwd or Path.cwd()
    env = merged_env(base_env, work)

    db_path = Path(db or env.get("ACTIONTRACK_DB") or DEFAULT_DB)
    people_raw = people or env.get("ACTIONTRACK_PEOPLE")
    if people_raw:
        people_path: Path | None = Path(people_raw)
    else:
        candidate = work / "people.yaml"
        people_path = candidate if candidate.is_file() else None

    return Settings(
        db_path=db_path,
        today=resolve_today(today, env),
        people_path=people_path,
        dedup_threshold=_threshold(threshold, env),
        gmail_command=env.get("ACTIONTRACK_GMAIL_MCP_COMMAND", DEFAULT_GMAIL_COMMAND),
        gmail_args=tuple(shlex.split(env.get("ACTIONTRACK_GMAIL_MCP_ARGS", DEFAULT_GMAIL_ARGS))),
        gmail_draft_tool=env.get("ACTIONTRACK_GMAIL_DRAFT_TOOL", DEFAULT_DRAFT_TOOL),
        gmail_env=server_env(env),
        llm_model=env.get("ACTIONTRACK_LLM_MODEL", DEFAULT_LLM_MODEL),
        debug=env.get("ACTIONTRACK_DEBUG", "") not in ("", "0"),
    )
