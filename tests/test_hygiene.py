"""Non-functional guarantees: never crash (N1), exit 70 (N6), no secrets (N7), deny rules (N10)."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path

import pytest

from actiontrack.ingest import IngestOptions, ingest_folder
from actiontrack.store import Store
from tests.conftest import DUPES, RunCli

ROOT = Path(__file__).parent.parent


def test_parser_crash_is_reported_not_raised(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import actiontrack.ingest as ingest

    def boom(path: Path) -> object:
        raise RuntimeError("unexpected")

    monkeypatch.setattr(ingest, "parse_file", boom)
    with Store.open(tmp_path / "at.db") as store:
        report = ingest_folder(DUPES, store, IngestOptions(), lambda: datetime.now(UTC))
    assert {s.code for s in report.skipped} == {"PARSE_ERROR"}
    assert len(report.skipped) == 3


def test_internal_error_exit_70(run: RunCli, monkeypatch: pytest.MonkeyPatch) -> None:
    from actiontrack.store import Store as StoreClass

    def broken(self: object) -> object:
        raise RuntimeError("disk on fire")

    monkeypatch.setattr(StoreClass, "load_items", broken)
    result = run("list")
    assert result.exit_code == 70
    assert "Internal error" in result.output
    assert "Traceback" not in result.output


def test_gitignore_blocks_secrets() -> None:
    patterns = (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()
    for required in (
        ".env",
        "gcp-oauth.keys.json",
        "credentials*.json",
        "token*.json",
        ".gmail-mcp/",
    ):
        assert required in patterns
    assert "!.env.example" in patterns


def test_claude_settings_deny_gmail_send_tools() -> None:
    deny = json.loads((ROOT / ".claude" / "settings.json").read_text(encoding="utf-8"))[
        "permissions"
    ]["deny"]
    for tool in (
        "mcp__claude_ai_Gmail__send_message",
        "mcp__claude_ai_Gmail__reply",
        "mcp__claude_ai_Gmail__forward",
        "mcp__gmail__send_email",
        "mcp__gmail__reply_all",
        "mcp__gmail__send_draft",
    ):
        assert tool in deny


def test_env_example_has_no_real_values() -> None:
    text = (ROOT / ".env.example").read_text(encoding="utf-8")
    assert "sk-ant" not in text
    assert "/absolute/path/to/" in text
