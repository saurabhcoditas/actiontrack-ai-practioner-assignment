# Changelog

All notable changes to this project. Format: [Keep a Changelog](https://keepachangelog.com/en/1.1.0/); versioning: [SemVer](https://semver.org/).

## [0.1.0] - 2026-12-01

### Added
- `ingest <folder>`: parses meeting notes (ISO / long / weekday / front-matter dates; checkbox, `*`/`+`, nested, `ACTION:` and table items); ignores blockquote, code-fence and HTML-comment decoys; skips malformed files with reason codes; `--since`, `--strict`, `--dedup-threshold`, `--json`, optional `--llm-assist`.
- Deterministic due-date resolution against the meeting date (weekdays, `next <weekday>`, `next week`, EOD/EOW/EOM, quarters, explicit and numeric dates with year roll); start/event dates are not deadlines (D2).
- Owner resolution against attendees, the global roster and `people.yaml` (aliases, emails); same-first-name collisions → `ambiguous` with candidates; `unassigned` and `unknown` statuses; multi-owner split with `group_id` (D1).
- Cross-meeting dedup (fingerprint + `token_sort_ratio ≥ 88`), completion from later `[x]`, idempotent re-ingest.
- `list` with combinable `--owner`, `--status open|done|overdue`, `--due-before`, `--json`; overdue computed at query time.
- `done`, `reopen`, `show`, `stats`, `export --format csv|json|md`.
- `followup <owner>` / `--all`: Gmail **drafts only** via a local Gmail MCP server (`@artymclabin/gmail-mcp@1.2.4`), preview, confirmation, `--dry-run`, `--yes`, custom templates, overdue highlighting.
- Safety: draft-only allowlist, guarded MCP session (`ForbiddenToolError`, exit 7), Claude Code deny rules for Gmail send/reply/forward tools.
- SQLite storage with `user_version` migrations and an audit log.
- Specs (requirements, design, tasks), `CLAUDE.md`, six project skills, traceability table, sample run, GitHub Actions CI.

### Fixed
- `followup` no longer waits for input when stdin is not a TTY and `--yes` is absent; it exits 1 (found during Phase 5 verification).
- Overdue marker uses "1 day" (not "1 days").
