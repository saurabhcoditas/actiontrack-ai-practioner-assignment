---
name: gmail-draft-safety
description: Use when working on gmail_mcp.py, email_drafts.py, the followup command, MCP configuration, or any test that touches Gmail. It covers the draft-only allowlist, the hard send guard, dry-run and confirmation flow, the local Gmail MCP server (Option A), and testing with a fake MCP client. Read it before calling or wiring any Gmail tool.
---

# Gmail draft safety

**Invariant: actiontrack never sends email.** It may create Gmail **drafts** only, for a human to review and send manually.

## Defence in depth
| Layer | What | Where |
|---|---|---|
| 1. Allowlist | Only `draft_email` (local server) may be called. `create_draft` is accepted as an alias for other servers. Hard-coded `frozenset`; config can *choose* among these names but cannot add new ones | `gmail_mcp.py` `ALLOWED_DRAFT_TOOLS` |
| 2. Send guard | Before **every** `call_tool`: raise `ForbiddenToolError` if the name isn't allowlisted OR matches `(?i)send\|reply\|forward\|filter\|delete\|trash\|modify` | `gmail_mcp.py` `ensure_allowed()` |
| 3. Single call site | Only `GmailDraftClient.create_draft()` calls `session.call_tool`. There is no generic `call(tool, args)` method | `gmail_mcp.py` |
| 4. Tests | A fake MCP session records calls. Tests assert no send-like tool is ever invoked, and that the guard raises | `tests/test_gmail_mcp.py` |
| 5. Claude Code | `.claude/settings.json` denies Gmail send/reply/forward/filter tools | repo |

Google offers **no drafts-only OAuth scope**: `gmail.compose` can also send. That is why layers 1–4 matter.

## Shape of the code
```python
ALLOWED_DRAFT_TOOLS: Final = frozenset({"draft_email", "create_draft"})
FORBIDDEN_PATTERN: Final = re.compile(r"send|reply|forward|filter|delete|trash|modify", re.I)

class ForbiddenToolError(RuntimeError): ...

def ensure_allowed(tool: str) -> None:
    if tool not in ALLOWED_DRAFT_TOOLS or FORBIDDEN_PATTERN.search(tool):
        raise ForbiddenToolError(f"refusing to call Gmail tool {tool!r}: only drafts are allowed")

class McpSession(Protocol):                       # satisfied by mcp.ClientSession and by FakeMcpSession
    async def list_tools(self) -> ListToolsResult: ...
    async def call_tool(self, name: str, arguments: dict[str, Any]) -> CallToolResult: ...

class GmailDraftClient:
    def __init__(self, session: McpSession, tool: str = "draft_email") -> None:
        ensure_allowed(tool); self._session, self._tool = session, tool
    async def create_draft(self, draft: EmailDraft) -> DraftResult:
        ensure_allowed(self._tool)                 # re-check at call time
        # verify via list_tools() that the tool exists; else DraftToolUnavailableError
        return parse(await self._session.call_tool(self._tool, draft.to_tool_args()))
```
- `draft_email` arguments: `to: list[str]`, `subject: str`, `body: str`, optional `cc: list[str]`. With no email → `to=[]` + warning `NO_RECIPIENT_EMAIL` (draft still created, never invented).
- A server error or `isError` result → `DraftCreationError`, exit code 4, nothing retried with another tool.
- The session is created by a factory from config (`ACTIONTRACK_GMAIL_MCP_COMMAND`/`_ARGS`, stdio via `mcp.client.stdio.stdio_client`), injected into the command. Never at import time.

## followup flow
1. Resolve the owner (same resolver as ingest). Ambiguous → exit 3 listing candidates. Unknown or no items → message, exit 0/1 as per the design table.
2. Collect open items: **overdue first**, then by due date, then items with no due date. Render subject/body (`email_drafts.py`, template). Overdue items are marked.
3. **Preview** the full draft (To, Subject, Body) with Rich.
4. `--dry-run` → stop here. **The MCP factory is never called.**
5. Confirm (`Create Gmail draft for Priya Nair? [y/N]`) unless `--yes`. Non-interactive without `--yes` → abort, exit 1.
6. `create_draft()` → print the draft id + "Draft created. Not sent; review it in Gmail → Drafts."
7. `--all`: repeat per owner with open items. One confirmation per draft, or `--yes` for all. Ambiguous and unassigned owners are skipped and listed.

## Tests (required)
```python
class FakeMcpSession:
    def __init__(self, tools=("draft_email", "send_email", "reply_all", "send_draft")):
        self.calls: list[tuple[str, dict]] = []; self._tools = tools
    async def list_tools(self): ...                     # returns the tool names above (yes, including send ones)
    async def call_tool(self, name, arguments):
        self.calls.append((name, arguments)); return fake_ok(draft_id="r-123")
```
- `test_followup_creates_only_draft`: after `followup "Priya Nair" --yes`, `fake.calls == [("draft_email", {...})]`, and no call name matches `FORBIDDEN_PATTERN`.
- `test_guard_rejects_send_tools`: parametrise over `send_email`, `reply_all`, `send_draft`, `forward`, `create_filter`, `SEND_EMAIL`, `draft_and_send`, `""` → `ForbiddenToolError`, and `fake.calls == []`.
- `test_config_cannot_allowlist_send`: `GmailDraftClient(fake, tool="send_email")` raises in `__init__`.
- `test_dry_run_never_builds_client`: the factory raises if called, and `followup --dry-run` exits 0.
- `test_no_email_creates_draft_with_empty_to_and_warns`.
- `test_ambiguous_owner_errors_with_candidates` ("Priya" → exit 3, both names in output).
- `test_declined_confirmation_creates_nothing`.

## Never
- Add a generic "call any tool" helper, or read the tool name from user input.
- Catch `ForbiddenToolError` to fall back to something else.
- Use the Claude Code session's Gmail connector from app code. Option B is a documented manual fallback only, and must be declared in README + `docs/AI_USAGE.md` if used.
- Log OAuth tokens, or commit `~/.gmail-mcp/*` or `.env`.
