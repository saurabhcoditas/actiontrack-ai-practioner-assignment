# actiontrack: tasks

One task = TDD (red → green → refactor) → `pytest` + `ruff` + `mypy` → tick → one Conventional Commit referencing the task.
Order: scaffolding → models → parser → dates → people → dedup → store → ingest + report → list → done → email → MCP guard → followup → enhancements → docs.

## Scaffolding and core types
- [x] **T1** Scaffold the uv project (Python 3.12 pin, `pyproject.toml` with console script `actiontrack`, src layout, ruff/mypy/pytest config, `.gitattributes` keeping `notes/` and fixtures byte-exact, `people.example.yaml`). Reqs: N9, E1. Tests: `tests/test_smoke.py::test_version_command`, `::test_help_lists_commands`
- [x] **T2** Models, enums and domain errors with exit codes. Reqs: R6, R14, N6. Tests: `tests/test_models.py::test_is_overdue_rules`, `::test_error_exit_codes`, `::test_action_item_roundtrip_json`
- [x] **T3** Config: flags → env → `.env` → defaults; injectable today; Gmail settings (prefix stripped). Reqs: R6, R40, R46, N2. Tests: `tests/test_config.py::test_today_precedence`, `::test_invalid_today_raises`, `::test_dotenv_loaded_env_wins`, `::test_gmail_env_strips_tool_prefix`, `::test_default_db_path`

## Parser
- [x] **T4** File pre-checks and skip reasons (NOT_MARKDOWN, READ_ERROR, EMPTY_FILE, UNREADABLE_ENCODING). Reqs: R1, R19. Tests: `tests/test_parser.py::test_skip_codes[...]`, `::test_crlf_and_bom_normalised`
- [x] **T5** Header: title, date formats, attendees, front matter, D3 hint, D4 warning, weekday mismatch. Reqs: R2, R15, R19. Tests: `tests/test_parser.py::test_header_formats[...]`, `::test_invalid_date_skipped_with_filename_hint`, `::test_missing_attendees_warning`, `::test_malformed_front_matter`
- [x] **T6** Item lines (checkbox variants, ACTION:, tables, nested), exclusion zones, owner/task split. Reqs: R3, R4, R5. Tests: `tests/test_parser.py::test_checkbox_variants`, `::test_decoys_ignored`, `::test_offsite_yields_nine_items`, `::test_owner_split[...]`, `::test_empty_item_warning`

## Dates
- [x] **T7** Weekday and relative phrases (P1, P2, tomorrow, EOD, EOW, next week, end of month/quarter). Reqs: R7. Tests: `tests/test_dates_relative.py::test_real_corpus_cases[...]`, `::test_boundaries[...]`
- [x] **T8** Explicit and numeric dates, year roll, P3 ambiguity, weekday mismatch, due-before-meeting. Reqs: R7. Tests: `tests/test_dates_explicit.py::test_numeric_dates[15/03,03/15,04/05,05/05,13/13]`, `::test_year_roll`, `::test_due_weekday_mismatch`
- [x] **T9** Extraction (last marker, false-positive traps, phrase stripping), D2 start/event, unresolvable phrases, no due. Reqs: R8, R9. Tests: `tests/test_dates_extract.py::test_extraction_traps[...]`, `::test_start_event_dates_unresolved`, `::test_unresolvable[...]`, `::test_no_due`

## People and dedup
- [x] **T10** people.yaml loader, roster, resolution order, ambiguity, unassigned, unknown. Reqs: R10, R11, R13, R14, R39. Tests: `tests/test_people.py::test_resolution_examples[...]`, `::test_two_priyas`, `::test_invalid_people_yaml`, `::test_email_and_alias_resolve`
- [x] **T11** Owner splitting (D1), collaborators, D4 roster fallback flag. Reqs: R12, R15. Tests: `tests/test_people.py::test_split_owners[...]`, `::test_no_attendees_uses_roster_if_unique`
- [x] **T12** Normalisation, owner key, fingerprint, fuzzy match (token_sort_ratio ≥ 88). Reqs: R16. Tests: `tests/test_dedup.py::test_real_duplicates_fingerprint_equal[...]`, `::test_near_misses_do_not_match[...]`, `::test_threshold_configurable`

## Storage and ingest
- [x] **T13** SQLite schema v1, migrations via `user_version`, item/source/meeting/people CRUD, audit log, ID sequence. Reqs: R6, R44. Tests: `tests/test_store.py::test_migrate_idempotent`, `::test_insert_and_load_item`, `::test_next_id_sequence`, `::test_audit_entries`
- [x] **T14** Ingest service: roster pass, resolve, dedup insert/merge, done from note, P8 rules, idempotency, D1 group ids, D4 roster report. Reqs: R12, R15, R16, R17, R18. Tests: `tests/test_ingest.py::test_same_item_three_meetings_one_item`, `::test_reingest_is_idempotent`, `::test_checked_later_marks_done`, `::test_cli_status_not_overwritten`, `::test_reappeared_after_done_warning`, `::test_split_items_share_group_id`, `::test_roster_matches_reported`
- [x] **T15** Ingest command and report (Rich + `--json`), `--strict`, `--since`, `--dedup-threshold`. Reqs: R1, R19, R20, R21, R22. Tests: `tests/test_cli_ingest.py::test_report_lists_malformed_with_reasons`, `::test_strict_exit_code`, `::test_since_filters`, `::test_missing_folder_exit_2`, `::test_ingest_json_report`

## Query and status
- [x] **T16** `list` with combinable filters, overdue at query time, `--json`. Reqs: R23, R24, R25, R38. Tests: `tests/test_cli_list.py::test_filters_combined[...]`, `::test_overdue_frozen_today`, `::test_owner_ambiguous_exit_3`, `::test_owner_special_values`, `::test_list_json`
- [x] **T17** `done` and `reopen` with audit. Reqs: R26, R35, R44. Tests: `tests/test_cli_done.py::test_done_then_reopen`, `::test_done_unknown_id_exit_4`, `::test_done_idempotent`

## Follow-up
- [x] **T18** Email rendering: selection, order, overdue highlight, recipient, custom template. Reqs: R27, R28, R29, R42, R43. Tests: `tests/test_email_drafts.py::test_order_overdue_first`, `::test_overdue_marker`, `::test_no_email_empty_to`, `::test_custom_template`, `::test_bad_template_placeholder`
- [x] **T19** Gmail MCP client: allowlist, send guard, list_tools check, stdio factory, result parsing. Reqs: R30, R46. Tests: `tests/test_gmail_mcp.py::test_guard_rejects_send_tools[...]`, `::test_config_cannot_allowlist_send`, `::test_create_draft_calls_only_draft_tool`, `::test_missing_draft_tool_error`, `::test_server_error_raises`
- [x] **T20** `followup` command: preview, dry-run (no factory), confirm/--yes, ambiguous/unknown owner, no items, `--all`. Reqs: R27, R31, R32, R33, R41. Tests: `tests/test_cli_followup.py::test_dry_run_never_builds_client`, `::test_followup_creates_only_draft`, `::test_ambiguous_owner_errors_with_candidates`, `::test_declined_confirmation_creates_nothing`, `::test_all_skips_ambiguous`, `::test_forbidden_tool_exit_7`

## Enhancements
- [x] **T21** `show <id>` with sources, linked group items and audit history. Reqs: R34. Tests: `tests/test_cli_misc.py::test_show_full_detail`, `::test_show_unknown_exit_4`
- [x] **T22** `stats` (+ `--json`). Reqs: R36. Tests: `tests/test_cli_misc.py::test_stats_counts`
- [x] **T23** `export --format csv|json|md [--output]`. Reqs: R37. Tests: `tests/test_cli_misc.py::test_export_formats[...]`, `::test_export_bad_format_exit_2`
- [x] **T24** `--llm-assist`: protocol, fake, Anthropic implementation, substring validation, graceful unavailability. Reqs: R45. Tests: `tests/test_llm_assist.py::test_only_unparsed_lines_sent`, `::test_invented_owner_rejected`, `::test_invalid_payload_rejected`, `::test_unavailable_warns_and_continues`

## Verification and docs
- [x] **T25** End-to-end on the real `notes/` folder (expected skips, counts, ambiguity, idempotency) + perf < 2 s + golden list output. Reqs: N1–N4, R18–R20. Tests: `tests/test_e2e.py::test_real_notes_ingest`, `::test_real_notes_idempotent`, `::test_ingest_under_two_seconds`, `::test_golden_list`
- [x] **T26** Phase 5 run → `docs/sample-run.md`, traceability table, gap fixes. Reqs: all
- [x] **T27** README, CHANGELOG, AI_USAGE (complete), GitHub Actions CI (ruff, mypy, pytest). Reqs: N7, N9
