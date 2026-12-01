"""Optional --llm-assist fallback (R45). Off by default.

Only lines the deterministic rules could not parse are sent to Claude. The model only
PROPOSES owner_raw / task / due_phrase; each must be copied verbatim from the line
(validated here), and then goes through the same deterministic resolvers as everything
else. Dates, owners, status, overdue, dedup and storage never use an LLM.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from datetime import date
from typing import Any, Protocol

from pydantic import BaseModel, ConfigDict

SYSTEM_PROMPT = """\
You help a deterministic meeting-notes parser with the few lines it could not parse.
For each numbered line that is an action item, return:
- line: the line number given,
- owner_raw: the person or group named as owner, copied exactly as written, or null,
- task: the task text copied from the line, without the owner and without the due phrase,
- due_phrase: the due-date phrase copied exactly as written (e.g. "by Monday"), or null.
Copy words verbatim from the line. Never invent names, dates or words that are not in the
line. Omit lines that are not action items. Do not resolve dates."""

_WORD = re.compile(r"[\w']+")
_CHECKED = re.compile(r"\[\s*[xX]\s*\]")


class LineSuggestion(BaseModel):
    model_config = ConfigDict(extra="forbid")
    line: int
    owner_raw: str | None = None
    task: str
    due_phrase: str | None = None


class LineSuggestions(BaseModel):
    model_config = ConfigDict(extra="forbid")
    items: list[LineSuggestion]


class LlmUnavailableError(RuntimeError):
    """The fallback cannot run (no SDK, no credentials, refusal, API error)."""


class LineInterpreter(Protocol):
    def interpret(
        self, lines: Sequence[tuple[int, str]], meeting_date: date
    ) -> LineSuggestions: ...


def is_checked(line: str) -> bool:
    return bool(_CHECKED.search(line))


def _words(text: str) -> set[str]:
    return set(_WORD.findall(text.casefold()))


def validate_suggestions(
    lines: Sequence[tuple[int, str]], suggestions: Sequence[LineSuggestion]
) -> tuple[list[LineSuggestion], list[tuple[int, str]]]:
    """Accept a suggestion only if every proposed value is present in the original line."""
    originals = dict(lines)
    accepted: list[LineSuggestion] = []
    rejected: list[tuple[int, str]] = []
    seen: set[int] = set()
    for s in suggestions:
        original = originals.get(s.line)
        if original is None:
            rejected.append((s.line, f"line {s.line} was not sent for assistance"))
            continue
        folded = original.casefold()
        if s.owner_raw and s.owner_raw.strip().casefold() not in folded:
            rejected.append((s.line, f"owner {s.owner_raw!r} does not appear in the line"))
            continue
        if s.due_phrase and s.due_phrase.strip().casefold() not in folded:
            rejected.append((s.line, f"due phrase {s.due_phrase!r} does not appear in the line"))
            continue
        task_words = _words(s.task)
        if not task_words or not task_words <= _words(original):
            rejected.append((s.line, f"task {s.task!r} uses words that are not in the line"))
            continue
        if s.line in seen:
            rejected.append((s.line, "duplicate suggestion for the same line"))
            continue
        seen.add(s.line)
        accepted.append(s)
    return accepted, rejected


class AnthropicLineInterpreter:
    """Claude via the official SDK with structured outputs validated by Pydantic."""

    def __init__(self, model: str, client: Any) -> None:
        self.model = model
        self.client = client

    def interpret(self, lines: Sequence[tuple[int, str]], meeting_date: date) -> LineSuggestions:
        numbered = "\n".join(f"{number}: {text}" for number, text in lines)
        response = self.client.messages.parse(
            model=self.model,
            max_tokens=4096,
            system=SYSTEM_PROMPT,
            messages=[
                {
                    "role": "user",
                    "content": f"Meeting date: {meeting_date.isoformat()}\nLines:\n{numbered}",
                }
            ],
            output_format=LineSuggestions,
            output_config={"effort": "low"},
            # Server-side refusal fallback (Claude API default routing).
            extra_headers={"anthropic-beta": "server-side-fallback-2026-07-01"},
            extra_body={"fallbacks": "default"},
        )
        if getattr(response, "stop_reason", None) == "refusal":
            raise LlmUnavailableError("the model declined the request")
        parsed = getattr(response, "parsed_output", None)
        if not isinstance(parsed, LineSuggestions):
            raise LlmUnavailableError("no valid structured output returned")
        return parsed


def make_anthropic_interpreter(model: str) -> LineInterpreter:
    try:
        import anthropic
    except ImportError as exc:
        raise LlmUnavailableError("anthropic package not installed (uv sync --extra llm)") from exc
    return AnthropicLineInterpreter(model, anthropic.Anthropic())
