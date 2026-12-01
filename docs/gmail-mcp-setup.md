# Gmail MCP setup (Option A, primary design)

> ## ⏳ Pending: your one-time Google login (needed only for the real draft run)
> Status on 2026-12-01: `~/.gmail-mcp/` does not exist on this machine, so the real `followup` run is pending. Everything else is verified; see `docs/sample-run.md`.
>
> 1. **Once, in Google Cloud Console:** enable the Gmail API, create an OAuth client ID (*Desktop app*), download the JSON, and save it as `~/.gmail-mcp/gcp-oauth.keys.json`:
>    ```bash
>    mkdir -p ~/.gmail-mcp && chmod 700 ~/.gmail-mcp && mv ~/Downloads/client_secret_*.json ~/.gmail-mcp/gcp-oauth.keys.json
>    ```
> 2. **The one login command** (opens your browser; stores tokens in `~/.gmail-mcp/credentials.json`, outside the repo):
>    ```bash
>    npx -y @artymclabin/gmail-mcp@1.2.4 auth --scopes=gmail.compose
>    ```
> 3. **Real draft for one owner.** Put *your own* address for that owner in `people.yaml` so the draft is harmless, then confirm at the prompt:
>    ```bash
>    uv run actiontrack --people people.yaml followup "Meera Iyer"
>    ```
>    Open Gmail → **Drafts**: the message must be there and **not** in Sent. actiontrack can only call `draft_email`.

`actiontrack followup` is its **own MCP client** (official `mcp` Python SDK). It launches a **local Gmail MCP server** over stdio, using that server's own Google OAuth login. It never uses the Claude Code session's Gmail connector (that is Option B, a documented fallback only; see the end of this file).

These steps go into the README in Phase 6.

## Chosen server
| | |
|---|---|
| Server | [`ArtyMcLabin/Gmail-MCP-Server`](https://github.com/ArtyMcLabin/Gmail-MCP-Server), npm package **`@artymclabin/gmail-mcp`** |
| Why | Actively maintained MIT fork of [`GongRzhe/Gmail-MCP-Server`](https://github.com/GongRzhe/Gmail-MCP-Server), which was **archived on 2026-03-03**. Local stdio server with a `draft_email` tool. |
| Version | Pin **`1.2.4`**: published 2026-11-01T18:06Z (30 days before the check on 2026-12-01, so older than the 14-day minimum). Integrity `sha512-ossivJ9X…kZqiwgRcg==`. Never run an unpinned `npx`. |
| Verified | Tarball source inspected: `dist/tools.js` defines `draft_email` (scopes `gmail.modify`/`gmail.compose`); `dist/index.js` routes `draft_email` → `gmail.users.drafts.create` only, response `Email draft created successfully with ID: <id>`. `send_email`, `reply_all`, `send_draft` call `messages.send`/`drafts.send`. |
| Transport | stdio (`npx -y @artymclabin/gmail-mcp@1.2.4`) |
| Runtime | Node.js ≥ 18 (for `npx`) |

### Tools the server exposes, and what we allow
| Tool | Purpose | actiontrack |
|---|---|---|
| `draft_email` | Create a Gmail draft (`to[]`, `subject`, `body`, `cc[]`, `attachments[]`) | **ALLOWED: the only allowlisted tool** |
| `send_email` | Sends mail | **FORBIDDEN** (guard raises) |
| `reply_all` | Sends a reply | **FORBIDDEN** |
| `send_draft` | Sends an existing draft | **FORBIDDEN** |
| `create_filter`, `create_filter_from_template` | Can auto-forward mail | **FORBIDDEN** |
| everything else (`read_email`, `search_emails`, labels, `delete_*`, `update_draft`, …) | — | **FORBIDDEN** (not needed; allowlist, not denylist) |

> **Important (honest limitation):** Google has no "drafts-only" OAuth scope. `draft_email` needs `gmail.compose` (or `gmail.modify`), and those scopes also let the server *send*. The server filters tools by granted scope, so `send_draft` is still exposed. **Safety therefore comes from our code, not from Google:** `gmail_mcp.py` allowlists `draft_email` only and raises `ForbiddenToolError` before any other call reaches the server. Tests assert this with a fake MCP client. Claude Code is separately blocked by `.claude/settings.json` deny rules.

## One-time setup
1. **Google Cloud project:** in Google Cloud Console, create (or pick) a project → *APIs & Services* → *Library* → enable the **Gmail API**.
2. **OAuth consent screen:** User type *External* (or *Internal* for Workspace). Add your own address as a test user.
3. **OAuth client:** *APIs & Services* → *Credentials* → *Create credentials* → *OAuth client ID* → application type **Desktop app**. Download the JSON.
4. **Store the client file outside the repo:**
   ```bash
   mkdir -p ~/.gmail-mcp && chmod 700 ~/.gmail-mcp
   mv ~/Downloads/client_secret_*.json ~/.gmail-mcp/gcp-oauth.keys.json
   ```
5. **Authorise with the narrowest scope that allows drafts:**
   ```bash
   npx -y @artymclabin/gmail-mcp@1.2.4 auth --scopes=gmail.compose
   ```
   A browser opens (callback `http://localhost:3000/oauth2callback`). Tokens are saved to `~/.gmail-mcp/credentials.json`.
6. **Configure actiontrack** with `.env` (copy from `.env.example`; `.env` is gitignored):
   ```dotenv
   ACTIONTRACK_GMAIL_MCP_COMMAND=npx
   ACTIONTRACK_GMAIL_MCP_ARGS=-y @artymclabin/gmail-mcp@1.2.4
   ACTIONTRACK_GMAIL_DRAFT_TOOL=draft_email
   GMAIL_OAUTH_PATH=/Users/<you>/.gmail-mcp/gcp-oauth.keys.json
   GMAIL_CREDENTIALS_PATH=/Users/<you>/.gmail-mcp/credentials.json
   ```
   `GMAIL_OAUTH_PATH` / `GMAIL_CREDENTIALS_PATH` are passed through to the server process (verified in `dist/index.js`). The defaults under `~/.gmail-mcp/` work without them. **Do not set `GMAIL_MCP_TOOL_PREFIX`:** it renames tools, which would break the exact-name allowlist. actiontrack strips it from the server environment.
7. **Smoke test (no Gmail write):** `uv run actiontrack followup "Karan Joshi" --dry-run`, then a real run for one owner (confirmation prompt). Check Gmail → *Drafts*: the message must appear there and nowhere in *Sent*.

## Secrets hygiene
- OAuth client and tokens live in `~/.gmail-mcp/`, **outside the repo**.
- `.gitignore` also blocks `.env`, `gcp-oauth.keys.json`, `credentials*.json`, `token*.json`, `client_secret*.json`, `.gmail-mcp/`, `credentials/` in case someone copies them in.
- To revoke access: Google Account → *Security* → *Third-party access*, then delete `~/.gmail-mcp/credentials.json`.

## If the server is ever registered with Claude Code
Name it `gmail` or `gmail-local`. The deny rules in `.claude/settings.json` already cover those names (`send_email`, `reply_all`, `send_draft`, `create_filter*`). Any other name must be added to the deny list in the same change.

## Option B (fallback only; not the default)
If the local server cannot be set up, the single real draft required by Phase 5 may be created through the Claude Code session's claude.ai Gmail connector (`create_draft` only; its send/reply/forward tools are denied in `.claude/settings.json`). If Option B is ever used, this **must** be stated explicitly in `README.md` and `docs/AI_USAGE.md` (what was created, when, and that the app itself did not create it).

## Sources
- https://github.com/ArtyMcLabin/Gmail-MCP-Server (fork README: tools, scopes, auth)
- https://github.com/GongRzhe/Gmail-MCP-Server (upstream, archived 2026-03-03)
- `npm view @artymclabin/gmail-mcp` → version 1.2.4, MIT
