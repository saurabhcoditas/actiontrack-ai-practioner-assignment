from __future__ import annotations

from pathlib import Path

import anyio
import pytest

from actiontrack.config import load_settings
from actiontrack.email_drafts import EmailDraft
from actiontrack.gmail_mcp import (
    ALLOWED_DRAFT_TOOLS,
    FORBIDDEN_PATTERN,
    GmailDraftClient,
    GuardedSession,
    create_drafts,
    ensure_allowed,
    server_parameters,
    stdio_session_factory,
)
from actiontrack.models import ForbiddenToolError, GmailError
from tests.fakes import FakeMcpSession, factory_for

DRAFT = EmailDraft(
    owner="Priya Nair",
    to=("priya.nair@example.com",),
    subject="Follow-up",
    body="Hi Priya,\n",
    item_ids=("AT-0001",),
)


@pytest.mark.parametrize(
    "tool",
    [
        "send_email",
        "reply_all",
        "send_draft",
        "forward",
        "create_filter",
        "delete_draft",
        "SEND_EMAIL",
        "draft_and_send",
        "update_draft",
        "",
    ],
)
def test_guard_rejects_send_tools(tool: str) -> None:
    with pytest.raises(ForbiddenToolError):
        ensure_allowed(tool)
    fake = FakeMcpSession()
    guarded = GuardedSession(fake)
    with pytest.raises(ForbiddenToolError):
        anyio.run(guarded.call_tool, tool, {})
    assert fake.calls == []  # never reached the server


def test_allowlist_is_drafts_only() -> None:
    assert frozenset({"draft_email", "create_draft"}) == ALLOWED_DRAFT_TOOLS
    assert not any(FORBIDDEN_PATTERN.search(t) for t in ALLOWED_DRAFT_TOOLS)


def test_config_cannot_allowlist_send() -> None:
    with pytest.raises(ForbiddenToolError):
        GmailDraftClient(FakeMcpSession(), tool="send_email")


def test_create_draft_calls_only_draft_tool() -> None:
    fake = FakeMcpSession()
    results = create_drafts([DRAFT, DRAFT], factory_for(fake))
    assert [r.draft_id for r in results] == ["r-123", "r-123"]
    assert [name for name, _ in fake.calls] == ["draft_email", "draft_email"]
    assert fake.calls[0][1] == {
        "to": ["priya.nair@example.com"],
        "subject": "Follow-up",
        "body": "Hi Priya,\n",
    }
    assert not any(FORBIDDEN_PATTERN.search(name) for name, _ in fake.calls)


def test_missing_draft_tool_error() -> None:
    fake = FakeMcpSession(tools=("send_email", "read_email"))
    with pytest.raises(GmailError, match="draft_email"):
        create_drafts([DRAFT], factory_for(fake))
    assert fake.calls == []  # did not fall back to anything else


def test_server_error_raises() -> None:
    fake = FakeMcpSession(error=True)
    with pytest.raises(GmailError, match="quota"):
        create_drafts([DRAFT], factory_for(fake))
    assert [name for name, _ in fake.calls] == ["draft_email"]


def test_unparseable_reply_keeps_message() -> None:
    fake = FakeMcpSession(reply="ok")
    (result,) = create_drafts([DRAFT], factory_for(fake))
    assert result.draft_id is None
    assert result.message == "ok"


def test_server_parameters_from_settings(tmp_path: Path) -> None:
    settings = load_settings(
        today="2026-10-15",
        environ={
            "ACTIONTRACK_ENV_FILE": "",
            "PATH": "/usr/bin",
            "GMAIL_MCP_TOOL_PREFIX": "x_",
            "GMAIL_CREDENTIALS_PATH": "/creds.json",
        },
        cwd=tmp_path,
    )
    params = server_parameters(settings)
    assert params.command == "npx"
    assert params.args == ["-y", "@artymclabin/gmail-mcp@1.2.4"]
    assert params.env is not None
    assert "GMAIL_MCP_TOOL_PREFIX" not in params.env
    assert params.env["GMAIL_CREDENTIALS_PATH"] == "/creds.json"


def test_unstartable_server_is_gmail_error(tmp_path: Path) -> None:
    settings = load_settings(
        today="2026-10-15",
        environ={
            "ACTIONTRACK_ENV_FILE": "",
            "ACTIONTRACK_GMAIL_MCP_COMMAND": str(tmp_path / "does-not-exist"),
            "ACTIONTRACK_GMAIL_MCP_ARGS": "",
        },
        cwd=tmp_path,
    )
    with pytest.raises(GmailError, match="Gmail MCP"):
        create_drafts([DRAFT], stdio_session_factory(settings), timeout=10)
