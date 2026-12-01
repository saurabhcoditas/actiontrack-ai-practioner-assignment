from __future__ import annotations

from collections.abc import Sequence
from datetime import UTC, date, datetime
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
from pydantic import ValidationError

from actiontrack.ingest import IngestOptions, ingest_folder
from actiontrack.llm_assist import (
    AnthropicLineInterpreter,
    LineSuggestion,
    LineSuggestions,
    LlmUnavailableError,
    validate_suggestions,
)
from actiontrack.models import OwnerStatus
from actiontrack.store import Store
from tests.conftest import RunCli

NOTE = (
    "# Meeting: Vendor sync\nDate: 2026-09-01\nAttendees: Sam Okafor, Karan Joshi\n\n"
    "## Action items\n"
    "- [ ] Karan to send the invoice list by Friday\n"  # line 6: parsed by rules
    "- [] Sam to chase the vendor by Monday\n"  # line 7: rejected by strict checkbox regex
    "- [ ] Book the venue\n"  # line 8: no owner found by rules
)


class FakeInterpreter:
    def __init__(self, suggestions: list[LineSuggestion] | None = None, fail: bool = False) -> None:
        self.suggestions = suggestions or []
        self.fail = fail
        self.received: list[tuple[int, str]] = []

    def interpret(self, lines: Sequence[tuple[int, str]], meeting_date: date) -> LineSuggestions:
        self.received.extend(lines)
        if self.fail:
            raise LlmUnavailableError("no API key")
        return LineSuggestions(items=self.suggestions)


def ingest_with(tmp_path: Path, interpreter: FakeInterpreter) -> tuple[Any, list[Any]]:
    folder = tmp_path / "notes"
    folder.mkdir()
    (folder / "a.md").write_text(NOTE, encoding="utf-8")
    with Store.open(tmp_path / "at.db") as store:
        report = ingest_folder(
            folder, store, IngestOptions(llm_assist=interpreter), lambda: datetime.now(UTC)
        )
        return report, store.load_items()


def test_only_unparsed_lines_sent(tmp_path: Path) -> None:
    fake = FakeInterpreter()
    ingest_with(tmp_path, fake)
    assert fake.received == [
        (7, "- [] Sam to chase the vendor by Monday"),
        (8, "- [ ] Book the venue"),
    ]


def test_valid_suggestion_goes_through_deterministic_resolvers(tmp_path: Path) -> None:
    fake = FakeInterpreter(
        [LineSuggestion(line=7, owner_raw="Sam", task="chase the vendor", due_phrase="by Monday")]
    )
    report, items = ingest_with(tmp_path, fake)
    sam = next(i for i in items if "vendor" in i.task)
    assert (sam.owner, sam.owner_status) == ("Sam Okafor", OwnerStatus.RESOLVED)
    assert sam.due_date == date(2026, 9, 7)  # resolved by dates.py, not by the LLM
    assert any(w.code == "LLM_ASSISTED" and w.line == 7 for w in report.warnings)


def test_invented_owner_rejected(tmp_path: Path) -> None:
    fake = FakeInterpreter([LineSuggestion(line=8, owner_raw="Karan", task="Book the venue")])
    report, items = ingest_with(tmp_path, fake)
    venue = next(i for i in items if "venue" in i.task)
    assert venue.owner_status is OwnerStatus.UNASSIGNED  # "Karan" is not in the line
    assert any(w.code == "LLM_SUGGESTION_REJECTED" for w in report.warnings)


def test_validate_suggestions_rules() -> None:
    lines = [(7, "- [] Sam to chase the vendor by Monday")]
    ok, rejected = validate_suggestions(
        lines,
        [
            LineSuggestion(
                line=7, owner_raw="sam", task="chase the vendor", due_phrase="by Monday"
            ),
            LineSuggestion(line=7, owner_raw="Sam", task="call the lawyer"),  # invented task
            LineSuggestion(
                line=7, owner_raw="Sam", task="chase the vendor", due_phrase="by Friday"
            ),
            LineSuggestion(line=99, owner_raw=None, task="x"),  # unknown line
        ],
    )
    assert [s.task for s in ok] == ["chase the vendor"]
    assert len(rejected) == 3


def test_invalid_payload_rejected() -> None:
    with pytest.raises(ValidationError):
        LineSuggestions.model_validate({"items": [{"line": "seven", "task": 3}]})


def test_unavailable_warns_and_continues(tmp_path: Path) -> None:
    report, items = ingest_with(tmp_path, FakeInterpreter(fail=True))
    assert any(w.code == "LLM_ASSIST_UNAVAILABLE" for w in report.warnings)
    assert len(items) == 2  # rules-only result still stored


class _FakeMessages:
    def __init__(self, response: Any) -> None:
        self.response = response
        self.kwargs: dict[str, Any] = {}

    def parse(self, **kwargs: Any) -> Any:
        self.kwargs = kwargs
        return self.response


def test_anthropic_interpreter_uses_structured_output() -> None:
    parsed = LineSuggestions(items=[LineSuggestion(line=8, task="Book the venue")])
    messages = _FakeMessages(SimpleNamespace(stop_reason="end_turn", parsed_output=parsed))
    interpreter = AnthropicLineInterpreter("claude-opus-5-5", SimpleNamespace(messages=messages))
    result = interpreter.interpret([(8, "- [ ] Book the venue")], date(2026, 9, 1))
    assert result == parsed
    assert messages.kwargs["model"] == "claude-opus-5-5"
    assert messages.kwargs["output_format"] is LineSuggestions
    assert "8: - [ ] Book the venue" in messages.kwargs["messages"][0]["content"]


def test_anthropic_interpreter_refusal_is_unavailable() -> None:
    messages = _FakeMessages(SimpleNamespace(stop_reason="refusal", parsed_output=None))
    interpreter = AnthropicLineInterpreter("claude-opus-5-5", SimpleNamespace(messages=messages))
    with pytest.raises(LlmUnavailableError):
        interpreter.interpret([(8, "x")], date(2026, 9, 1))


def test_cli_flag_without_sdk_warns(
    run: RunCli, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import actiontrack.cli as cli

    def unavailable(model: str) -> Any:
        raise LlmUnavailableError(
            "anthropic package not installed (pip install 'actiontrack[llm]')"
        )

    monkeypatch.setattr(cli, "make_anthropic_interpreter", unavailable)
    folder = tmp_path / "notes"
    folder.mkdir()
    (folder / "a.md").write_text(NOTE, encoding="utf-8")
    result = run("ingest", "--llm-assist", str(folder))
    assert result.exit_code == 0, result.output
    assert "LLM_ASSIST_UNAVAILABLE" in result.output
