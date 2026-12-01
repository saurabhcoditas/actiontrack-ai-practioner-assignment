"""Test doubles: a fake MCP session (advertises send tools too, to prove we ignore them)."""

from __future__ import annotations

from collections.abc import AsyncIterator, Callable
from contextlib import AbstractAsyncContextManager, asynccontextmanager
from typing import Any

from mcp.types import CallToolResult, ListToolsResult, TextContent, Tool

GMAIL_TOOLS = ("draft_email", "send_email", "reply_all", "send_draft", "create_filter")


class FakeMcpSession:
    def __init__(
        self,
        tools: tuple[str, ...] = GMAIL_TOOLS,
        error: bool = False,
        reply: str = "Email draft created successfully with ID: r-123",
    ) -> None:
        self.tools = tools
        self.error = error
        self.reply = reply
        self.calls: list[tuple[str, dict[str, Any]]] = []
        self.listed = 0

    async def list_tools(self) -> ListToolsResult:
        self.listed += 1
        return ListToolsResult(
            tools=[Tool(name=name, input_schema={"type": "object"}) for name in self.tools]
        )

    async def call_tool(self, name: str, arguments: dict[str, Any] | None = None) -> CallToolResult:
        self.calls.append((name, dict(arguments or {})))
        text = "Gmail API error: quota" if self.error else self.reply
        return CallToolResult(content=[TextContent(type="text", text=text)], is_error=self.error)


def factory_for(
    session: FakeMcpSession,
) -> Callable[[], AbstractAsyncContextManager[FakeMcpSession]]:
    @asynccontextmanager
    async def _factory() -> AsyncIterator[FakeMcpSession]:
        yield session

    return _factory


def failing_factory() -> AbstractAsyncContextManager[FakeMcpSession]:
    """Proves --dry-run never builds an MCP session."""
    raise AssertionError("MCP session factory must not be called")
