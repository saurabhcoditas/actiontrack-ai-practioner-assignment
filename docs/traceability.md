# Requirement → test traceability (Phase 5 self-review)

Every requirement in `specs/requirements.md` mapped to its implementation and the tests that prove it. Status ✅ = implemented and covered by passing tests.
Test paths are relative to `tests/`. Gaps found during the review, and their fixes, are listed at the end.

| ID | Requirement | Implemented in | Status | Tests |
|---|---|---|---|---|
| R1 | Scan folder, `.md` only, non-`.md` reported, missing folder exit 2, read-only | `ingest._scan`, `parser.read_note` | ✅ | `test_cli_ingest::test_report_lists_malformed_with_reasons`, `::test_missing_folder_exit_2`, `test_parser::test_skip_codes`, `test_ingest::test_missing_folder_raises`, `test_e2e::test_real_notes_ingest` (sha256 of `notes/` unchanged) |
| R2 | Header: title, date formats, attendees, front matter, weekday mismatch | `parser._read_header`, `parse_meeting_date` | ✅ | `test_parser::test_header_formats`, `::test_parse_meeting_date`, `::test_weekday_mismatch_and_missing_title`, `::test_filename_date_mismatch_warning` |
| R3 | Checkbox variants, `ACTION:`, tables, nested, `[x]`/`[X]` | `parser.extract_items` | ✅ | `test_parser::test_checkbox_variants`, `::test_offsite_yields_nine_items`, `::test_empty_item_and_unparsed_candidates`, `::test_table_status_column_and_multiline_comment` |
| R4 | Ignore blockquote / code / HTML comment decoys | `parser.extract_items`, `_strip_comments` | ✅ | `test_parser::test_decoys_ignored`, `::test_table_status_column_and_multiline_comment`, `test_e2e::test_real_notes_ingest` (one refund item) |
| R5 | Owner/task split, never infer owner | `parser.split_owner` | ✅ | `test_parser::test_owner_split` (13 cases) |
| R6 | Item fields stored; DB path flag/env/default | `store`, `models.ActionItem`, `config` | ✅ | `test_store::test_insert_and_load_item`, `test_models::test_action_item_roundtrip_json`, `test_config::test_default_db_path` |
| R7 | Relative dates vs meeting date (P1–P4), year roll, numeric | `dates.resolve_expression`, `extract_due` | ✅ | `test_dates_relative::test_real_corpus_cases` (20), `::test_boundaries` (14), `test_dates_explicit::*` (24), `test_dates_extract::test_extraction_traps`, `::test_due_before_meeting_warning` |
| R8 | D2 start/event dates → unresolved + warning | `dates.extract_due` | ✅ | `test_dates_extract::test_start_event_dates_unresolved` |
| R9 | No due / unresolvable due, `due_raw` kept | `dates.extract_due` | ✅ | `test_dates_extract::test_unresolvable`, `::test_no_due` |
| R10 | Owner resolution order, attendees then roster | `people.resolve_owner` | ✅ | `test_people::test_resolution_examples`, `::test_owner_not_in_attendees_falls_back_to_roster` |
| R11 | Same first name → ambiguous with candidates, never guessed | `people.resolve_owner` | ✅ | `test_people::test_two_priyas`, `test_cli_list::test_owner_ambiguous_exit_3`, `test_e2e::test_real_notes_ingest` (6 ambiguous) |
| R12 | D1 multiple owners split, shared `group_id`, collaborators | `people.split_owners`, `ingest._occurrences` | ✅ | `test_people::test_split_owners`, `test_ingest::test_split_items_share_group_id`, `test_cli_misc::test_show_linked_group_items` |
| R13 | Group words / placeholders → unassigned | `people.GROUP_WORDS` | ✅ | `test_people::test_resolution_examples`, `test_cli_list::test_owner_special_values` |
| R14 | `unknown` owner status (P5) | `people.resolve_owner` | ✅ | `test_people::test_resolution_examples` (Bob), `::test_email_and_alias_resolve` |
| R15 | D4 no attendees: warning, unique roster match, report lines | `parser.parse_text`, `ingest._occurrences`, `report.render_ingest` | ✅ | `test_parser::test_missing_attendees_warning`, `test_people::test_no_attendees_uses_roster_if_unique`, `test_ingest::test_roster_matches_reported`, `test_cli_ingest::test_report_lists_malformed_with_reasons` |
| R16 | Dedup across meetings (fingerprint / token_sort ≥ 88), merge rules | `dedup`, `ingest._merge` | ✅ | `test_dedup::*`, `test_ingest::test_same_item_three_meetings_one_item`, `::test_due_kept_when_later_occurrence_has_none`, `::test_ambiguous_items_and_possible_duplicate`, `test_e2e::test_real_notes_ingest` (18 groups, 5 with 3 sources) |
| R17 | `[x]` in later meeting → done (note); P8 rules | `ingest._merge`, `_create` | ✅ | `test_ingest::test_checked_later_marks_done`, `::test_reappeared_after_done_warning`, `::test_cli_status_not_overwritten` |
| R18 | Idempotent re-ingest | `store.add_source` (PK), `ingest._merge` | ✅ | `test_ingest::test_reingest_is_idempotent`, `test_e2e::test_real_notes_idempotent`, `test_cli_ingest::test_ingest_json_report` |
| R19 | Malformed files skipped with code + reason; D3 hint only | `parser.read_note`, `parse_text` | ✅ | `test_parser::test_skip_codes`, `::test_invalid_date_skipped_with_filename_hint`, `::test_missing_date_skipped`, `::test_malformed_front_matter`, `test_hygiene::test_parser_crash_is_reported_not_raised` |
| R20 | Ingest report (Rich + JSON) | `report.render_ingest`, `ingest_json` | ✅ | `test_cli_ingest::test_report_lists_malformed_with_reasons`, `::test_ingest_json_report` |
| R21 | `--strict` → exit 6 | `cli.ingest` | ✅ | `test_cli_ingest::test_strict_exit_code` |
| R22 | `--since` | `ingest.ingest_folder` | ✅ | `test_cli_ingest::test_since_filters`, `test_ingest::test_since_filters_and_skips` |
| R23 | `list` table, sorting | `report.render_items`, `queries.sort_items` | ✅ | `test_cli_list::test_table_output`, `::test_sorted_by_due_then_id`, `::test_list_empty_db`, `test_e2e::test_golden_list` |
| R24 | Combinable filters, owner special values, ambiguous exit 3 | `queries` | ✅ | `test_cli_list::test_filters_combined` (10 combos), `::test_owner_ambiguous_exit_3`, `::test_owner_special_values`, `::test_bad_filter_values` |
| R25 | Overdue at query time, due today ≠ overdue | `ActionItem.is_overdue` | ✅ | `test_models::test_is_overdue_rules`, `test_cli_list::test_overdue_frozen_today` |
| R26 | `done` | `store.mark_done`, `cli.done` | ✅ | `test_cli_done::test_done_then_reopen`, `::test_done_unknown_id_exit_4`, `::test_done_idempotent`, `::test_numeric_id_accepted` |
| R27 | `followup` one draft per owner, open + overdue | `cli.followup`, `email_drafts.select_items` | ✅ | `test_cli_followup::test_followup_creates_only_draft`, `::test_unknown_owner_and_no_items`, `test_email_drafts::test_select_items_only_open_resolved_owner` |
| R28 | Order: overdue → by due → no due | `email_drafts.order_items` | ✅ | `test_email_drafts::test_order_overdue_first` |
| R29 | Recipient from people.yaml, else empty To + warning | `email_drafts.render_draft` | ✅ | `test_email_drafts::test_no_email_empty_to`, `test_cli_followup::test_confirmation_yes_creates_draft` |
| R30 | Never send: allowlist + guard, exit 7 | `gmail_mcp.ensure_allowed`, `GuardedSession` | ✅ | `test_gmail_mcp::test_guard_rejects_send_tools` (10), `::test_allowlist_is_drafts_only`, `::test_config_cannot_allowlist_send`, `::test_create_draft_calls_only_draft_tool`, `test_cli_followup::test_forbidden_tool_exit_7`, `::test_followup_creates_only_draft` |
| R31 | `--dry-run` never contacts Gmail | `cli.followup` | ✅ | `test_cli_followup::test_dry_run_never_builds_client`, `test_e2e::test_golden_followup_dry_run` |
| R32 | Confirmation unless `--yes`; non-interactive → exit 1 | `cli._confirm` | ✅ | `test_cli_followup::test_declined_confirmation_creates_nothing`, `::test_non_interactive_without_yes_never_waits`, `::test_confirmation_yes_creates_draft` |
| R33 | Ambiguous owner → exit 3 + candidates; unknown → 4 | `people.resolve_query` | ✅ | `test_cli_followup::test_ambiguous_owner_errors_with_candidates`, `::test_unknown_owner_and_no_items` |
| R34 | `show` | `cli.show`, `report.render_show` | ✅ | `test_cli_misc::test_show_full_detail`, `::test_show_linked_group_items`, `::test_show_unknown_exit_4` |
| R35 | `reopen` | `store.reopen` | ✅ | `test_cli_done::test_done_then_reopen`, `::test_done_idempotent` |
| R36 | `stats` | `queries.compute_stats` | ✅ | `test_cli_misc::test_stats_counts`, `::test_stats_empty` |
| R37 | `export csv|json|md` | `report.export_*`, `cli.export` | ✅ | `test_cli_misc::test_export_formats`, `::test_export_to_stdout_and_pipe_escaping`, `::test_export_bad_format_exit_2` |
| R38 | `list --json` | `report.items_json` | ✅ | `test_cli_list::test_list_json` |
| R39 | `people.yaml` | `people.load_people_yaml` | ✅ | `test_people::test_load_people_yaml`, `::test_invalid_people_yaml` (6), `::test_missing_people_file`, `test_cli_ingest::test_people_file_used_and_invalid_rejected` |
| R40 | Injectable today | `config.resolve_today` | ✅ | `test_config::test_today_precedence`, `::test_invalid_today_raises`, `test_cli_ingest::test_invalid_today_exit_2` |
| R41 | `followup --all` | `cli.followup` | ✅ | `test_cli_followup::test_all_skips_ambiguous` |
| R42 | Custom template | `email_drafts.load_template`, `render_draft` | ✅ | `test_email_drafts::test_custom_template`, `::test_bad_template_placeholder`, `test_cli_followup::test_custom_template` |
| R43 | Overdue highlighted in email | `email_drafts.item_line` | ✅ | `test_email_drafts::test_overdue_marker` |
| R44 | Audit log | `store.add_audit`, `ingest._audit_done`, `store.mark_done/reopen` | ✅ | `test_store::test_audit_entries`, `test_ingest::test_checked_later_marks_done`, `test_cli_misc::test_show_full_detail` |
| R45 | `--llm-assist` (unparsed lines only, verbatim validation) | `llm_assist`, `ingest._assist` | ✅ | `test_llm_assist::*` (9) |
| R46 | Gmail MCP config (Option A), prefix stripped, exit 5 | `config`, `gmail_mcp` | ✅ | `test_config::test_gmail_env_strips_tool_prefix`, `test_gmail_mcp::test_server_parameters_from_settings`, `::test_unstartable_server_is_gmail_error`, `::test_missing_draft_tool_error`, `::test_server_error_raises`, `test_cli_followup::test_gmail_failure_exit_5` |
| N1 | Never crash on input | `ingest._safe_parse`, `cli.handle_errors` | ✅ | `test_hygiene::test_parser_crash_is_reported_not_raised`, all malformed tests |
| N2 | Deterministic | no clock outside `config` | ✅ | `test_e2e::test_real_notes_idempotent` (identical JSON), golden tests |
| N3 | Idempotent ingest | see R18 | ✅ | see R18 |
| N4 | Ingest of 36 files < 2 s | — | ✅ | `test_e2e::test_ingest_under_two_seconds` (measured ≈ 60–70 ms) |
| N5 | Clear errors | `models` error messages | ✅ | asserted in `test_cli_*` (candidates listed, ids named, "pass --yes") |
| N6 | Exit codes 0/1/2/3/4/5/6/7/70 | `cli.handle_errors` | ✅ | `test_models::test_error_exit_codes`, CLI tests per code, `test_hygiene::test_internal_error_exit_70` |
| N7 | No secrets | `.gitignore`, `.env.example` | ✅ | `test_hygiene::test_gitignore_blocks_secrets`, `::test_env_example_has_no_real_values` |
| N8 | `notes/` read-only | — | ✅ | `test_e2e::test_real_notes_ingest` (digest before/after) |
| N9 | Quality gates | CI workflow | ✅ | `.github/workflows/ci.yml`; local results in `docs/sample-run.md` §7 |
| N10 | Claude Code deny rules | `.claude/settings.json` | ✅ | `test_hygiene::test_claude_settings_deny_gmail_send_tools` |

## Gaps found during the review, and their fixes
| Gap | Found by | Fix |
|---|---|---|
| `followup` without `--yes` **hung** on a non-TTY stdin that never closes (R32 says it must exit 1) | Phase 5 sample run | `fix(cli)` commit e2013f1: injectable `is_interactive` (TTY check); test `test_non_interactive_without_yes_never_waits` |
| N1 parser-exception path, N6 exit 70, N7 and N10 had no dedicated tests | this table | `tests/test_hygiene.py` (5 tests) |
| T8 tests passed on first run (the T7 resolver already handled explicit dates): test-after rather than red-green | TDD log | recorded in `docs/AI_USAGE.md`; tests kept as regression coverage |
