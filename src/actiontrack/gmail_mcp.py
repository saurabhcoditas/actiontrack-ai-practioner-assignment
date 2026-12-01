"""Gmail MCP client: creates DRAFTS only. Never sends, replies or forwards (R30, R46).

Defence in depth:
1. ALLOWED_DRAFT_TOOLS is a hard-coded allowlist; configuration can only pick from it.
2. ensure_allowed() runs in GmailDraftClient.__init__, before every call, and inside
   GuardedSession.call_tool, so no code path can reach a send-like tool.
3. GmailDraftClient.create_draft is the only place that calls a tool.
"""

from __future__ import annotations

import re
from collections.abc import AsyncIterator, Callable, Sequence
from contextlib import AbstractAsyncContextManager, asynccontextmanager
from dataclasses import dataclass
from typing import Any, Final, Protocol

import anyio

from actiontrack.config import Settings
from actiontrack.email_drafts import EmailDraft
from actiontrack.models import ForbiddenToolError, GmailError

ALLOWED_DRAFT_TOOLS: Final = frozenset({"draft_email", "create_draft"})
FORBIDDEN_PATTERN: Final = re.compile(r"send|reply|forward|filter|delete|trash|modify", re.I)
_DRAFT_ID = re.compile(r"\bID:?\s*([A-Za-z0-9_-]+)")
DEFAULT_TIMEOUT_S = 120.0


def ensure_allowed(tool: str) -> None:
    """Raise unless `tool` is an allowlisted draft tool (checked before any server contact)."""
    if tool not in ALLOWED_DRAFT_TOOLS or FORBIDDEN_PATTERN.search(tool):
        raise ForbiddenToolError(tool)


class McpSession(Protocol):
    """The subset of mcp.ClientSession we use (FakeMcpSession implements it in tests)."""

    async def list_tools(self) -> Any: ...

    async def call_tool(self, name: str, arguments: dict[str, Any] | None = None) -> Any: ...


class GuardedSession:
    """Wraps any session so that even a programming error cannot call a send-like tool."""

    def __init__(self, inner: McpSession) -> None:
        self._inner = inner

    async def list_tools(self) -> Any:
        return await self._inner.list_tools()

    async def call_tool(self, name: str, arguments: dict[str, Any] | None = None) -> Any:
        ensure_allowed(name)
        return await self._inner.call_tool(name, arguments)


@dataclass(frozen=True)
class DraftResult:
    owner: str
    draft_id: str | None
    message: str


def _text(result: Any) -> str:
    parts = [getattr(c, "text", "") for c in getattr(result, "content", None) or []]
    return " ".join(p for p in parts if p).strip()


def _is_error(result: Any) -> bool:
    return bool(getattr(result, "is_error", False) or getattr(result, "isError", False))


class GmailDraftClient:
    def __init__(self, session: McpSession, tool: str = "draft_email") -> None:
        ensure_allowed(tool)
        self._session = GuardedSession(session)
        self._tool = tool
        self._verified = False

    async def _verify_tool(self) -> None:
        if self._verified:
            return
        listed = await self._session.list_tools()
        names = {getattr(t, "name", "") for t in getattr(listed, "tools", [])}
        if self._tool not in names:
            raise GmailError(
                f"The Gmail MCP server does not offer the draft tool {self._tool!r}; "
                "refusing to use any other tool."
            )
        self._verified = True

    async def create_draft(self, draft: EmailDraft) -> DraftResult:
        ensure_allowed(self._tool)  # re-check at call time
        await self._verify_tool()
        result = await self._session.call_tool(self._tool, draft.to_tool_args())
        text = _text(result)
        if _is_error(result):
            raise GmailError(f"Gmail MCP draft creation failed for {draft.owner}: {text}")
        match = _DRAFT_ID.search(text)
        return DraftResult(owner=draft.owner, draft_id=match[1] if match else None, message=text)


SessionFactory = Callable[[], AbstractAsyncContextManager[McpSession]]


def server_parameters(settings: Settings) -> Any:
    from mcp import StdioServerParameters

    return StdioServerParameters(
        command=settings.gmail_command,
        args=list(settings.gmail_args),
        env=dict(settings.gmail_env),
    )


def stdio_session_factory(settings: Settings) -> SessionFactory:
    """Option A: launch the local Gmail MCP server over stdio (its own Google login)."""

    @asynccontextmanager
    async def _factory() -> AsyncIterator[McpSession]:
        from mcp import ClientSession
        from mcp.client.stdio import stdio_client

        async with (
            stdio_client(server_parameters(settings)) as (read, write),
            ClientSession(read, write) as session,
        ):
            await session.initialize()
            yield session

    return _factory


async def _create_all(
    drafts: Sequence[EmailDraft], factory: SessionFactory, tool: str
) -> list[DraftResult]:
    async with factory() as session:
        client = GmailDraftClient(session, tool)
        return [await client.create_draft(draft) for draft in drafts]


def create_drafts(
    drafts: Sequence[EmailDraft],
    factory: SessionFactory,
    tool: str = "draft_email",
    timeout: float = DEFAULT_TIMEOUT_S,
) -> list[DraftResult]:
    """Create Gmail drafts (never sends). Any failure → GmailError (exit 5)."""
    ensure_allowed(tool)

    async def _run() -> list[DraftResult]:
        with anyio.fail_after(timeout):
            return await _create_all(drafts, factory, tool)

    try:
        return anyio.run(_run)
    except (ForbiddenToolError, GmailError):
        raise
    except TimeoutError as exc:
        raise GmailError(f"Gmail MCP server did not respond within {timeout:.0f}s.") from exc
    except BaseException as exc:  # ExceptionGroup, OSError, McpError …
        if isinstance(exc, KeyboardInterrupt | SystemExit):
            raise
        inner = _unwrap(exc)
        if isinstance(inner, ForbiddenToolError | GmailError):
            raise inner from exc
        raise GmailError(
            f"Gmail MCP server could not be used: {inner}. "
            "See docs/gmail-mcp-setup.md (is it installed and authorised?)."
        ) from exc


def _unwrap(exc: BaseException) -> BaseException:
    while isinstance(exc, BaseExceptionGroup) and exc.exceptions:
        exc = exc.exceptions[0]
    return exc
