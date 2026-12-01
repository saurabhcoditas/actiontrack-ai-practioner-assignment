"""End-to-end checks against the real sample folder (read-only) + golden CLI output."""

from __future__ import annotations

import hashlib
import json
import os
import time
from pathlib import Path

import pytest

from tests.conftest import DUPES, REAL_NOTES, RunCli

GOLDEN = Path(__file__).parent / "golden"


def _digest(folder: Path) -> dict[str, str]:
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(folder.iterdir())}


def assert_golden(name: str, text: str) -> None:
    path = GOLDEN / name
    if os.environ.get("UPDATE_GOLDEN") == "1":
        path.parent.mkdir(exist_ok=True)
        path.write_text(text, encoding="utf-8")
    assert path.exists(), f"missing golden file {path}; run with UPDATE_GOLDEN=1 and review"
    assert text == path.read_text(encoding="utf-8")


def test_real_notes_ingest(run: RunCli) -> None:
    before = _digest(REAL_NOTES)
    result = run("ingest", "--json", str(REAL_NOTES))
    assert result.exit_code == 0, result.output
    report = json.loads(result.output)
    assert (report["files_scanned"], report["files_parsed"], len(report["skipped"])) == (36, 31, 5)
    assert {(s["file"], s["code"]) for s in report["skipped"]} == {
        ("2026-09-09-notes-final-v2.md", "EMPTY_FILE"),
        ("2026-09-19-offsite-draft.txt", "NOT_MARKDOWN"),
        ("2026-10-03-sales-pipeline.md", "INVALID_DATE"),
        ("scratch.md", "UNREADABLE_ENCODING"),
        ("untitled.md", "MISSING_DATE"),
    }
    assert (report["items_new"], report["items_merged"]) == (93, 23)
    assert _digest(REAL_NOTES) == before  # N8: notes/ is never modified

    items = json.loads(run("list", "--json").output)
    multi = [i for i in items if len(i["source_files"]) > 1]
    assert len(multi) == 18  # every duplicate group from docs/notes-survey.md §7
    three = [i for i in items if len(i["source_files"]) == 3]
    assert len(three) == 5
    ambiguous = [i for i in items if i["owner_status"] == "ambiguous"]
    assert len(ambiguous) == 6
    assert all(len(i["owner_candidates"]) == 2 for i in ambiguous)
    refund = [i for i in items if "refund" in i["task"]]
    assert len(refund) == 1  # blockquote decoy ignored
    assert refund[0]["due_status"] == "none"


def test_real_notes_idempotent(run: RunCli) -> None:
    run("ingest", str(REAL_NOTES))
    first = run("list", "--json").output
    report = json.loads(run("ingest", "--json", str(REAL_NOTES)).output)
    assert (report["items_new"], report["items_merged"], report["items_updated"]) == (0, 0, 0)
    assert run("list", "--json").output == first


@pytest.mark.perf
def test_ingest_under_two_seconds(run: RunCli) -> None:
    started = time.perf_counter()
    result = run("ingest", str(REAL_NOTES))
    elapsed = time.perf_counter() - started
    assert result.exit_code == 0
    assert elapsed < 2.0, f"ingest took {elapsed:.2f}s"


def test_golden_list(run: RunCli) -> None:
    run("ingest", str(DUPES))
    assert_golden("list_dupes.txt", run("list").output)
    assert_golden(
        "list_dupes_overdue_rahul.txt",
        run("list", "--owner", "Rahul Mehta", "--status", "overdue").output,
    )


def test_golden_followup_dry_run(run: RunCli) -> None:
    people = Path(__file__).parent.parent / "people.example.yaml"
    run("ingest", str(DUPES))
    result = run("--people", str(people), "followup", "Anita Desai", "--dry-run")
    assert result.exit_code == 0
    assert_golden("followup_anita_dry_run.txt", result.output)
