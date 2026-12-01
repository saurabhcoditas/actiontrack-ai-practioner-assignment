from __future__ import annotations

import pytest

from actiontrack.dedup import (
    Candidate,
    find_match,
    fingerprint,
    normalize_task,
    owner_key,
    similarity,
)
from actiontrack.models import OwnerStatus

NAIR = owner_key(OwnerStatus.RESOLVED, "Priya Nair", (), "Priya")


@pytest.mark.parametrize(
    ("a", "b"),
    [
        ("send the revised quote to Acme", "send revised quote to Acme"),
        ("estimate the SSO work", "estimate SSO work"),
        ("book the renewal call with Acme's CTO", "Book the renewal call with Acme’s CTO."),
        ("finalise the welcome-email copy", "finalise the welcome email copy"),
        ("deploy the beta to staging", "deploy the beta to staging"),
        ("freeze invoice edits", "Freeze invoice edits"),
    ],
)
def test_real_duplicates_fingerprint_equal(a: str, b: str) -> None:
    assert normalize_task(a) == normalize_task(b)
    assert fingerprint(NAIR, normalize_task(a)) == fingerprint(NAIR, normalize_task(b))


@pytest.mark.parametrize(
    ("a", "b"),
    [
        ("share first wireframes", "share updated wireframes"),  # 69.6
        ("ask Acme for their procurement contact", "send Acme the procurement form"),
        ("collect 5 customer quotes for the landing page", "publish the customer quotes"),
        ("pull Acme's usage report for the last 6 months", "share the usage report with Meera"),
        ("update the CRM notes", "update the Acme account notes"),
    ],
)
def test_near_misses_do_not_match(a: str, b: str) -> None:
    na, nb = normalize_task(a), normalize_task(b)
    assert similarity(na, nb) < 88
    existing = [Candidate("AT-0001", NAIR, na, fingerprint(NAIR, na))]
    assert find_match(NAIR, nb, fingerprint(NAIR, nb), existing, 88) is None


def test_threshold_configurable() -> None:
    na, nb = normalize_task("share first wireframes"), normalize_task("share updated wireframes")
    existing = [Candidate("AT-0001", NAIR, na, fingerprint(NAIR, na))]
    match = find_match(NAIR, nb, fingerprint(NAIR, nb), existing, 60)
    assert match is not None
    assert match.id == "AT-0001"


def test_owner_key_must_match() -> None:
    norm = normalize_task("fix the pagination bug")
    mehta = owner_key(OwnerStatus.RESOLVED, "Rahul Mehta", (), "Rahul")
    verma = owner_key(OwnerStatus.RESOLVED, "Rahul Verma", (), "Rahul")
    existing = [Candidate("AT-0001", mehta, norm, fingerprint(mehta, norm))]
    assert find_match(verma, norm, fingerprint(verma, norm), existing, 88) is None


def test_owner_keys() -> None:
    assert owner_key(OwnerStatus.UNASSIGNED, "unassigned", (), "TBD") == "unassigned"
    ambiguous = owner_key(OwnerStatus.AMBIGUOUS, "Priya", ("Priya Nair", "Priya Shah"), "Priya")
    assert ambiguous == "ambiguous:Priya Nair|Priya Shah:priya"
    assert owner_key(OwnerStatus.UNKNOWN, "Bob", (), "Bob") == "unknown:bob"
    assert ambiguous != NAIR


def test_prefers_exact_then_best_score_then_lowest_id() -> None:
    norm = normalize_task("send the slides to the board")
    close = normalize_task("send the slides to the board today")
    existing = [
        Candidate("AT-0010", NAIR, close, fingerprint(NAIR, close)),
        Candidate("AT-0002", NAIR, norm, fingerprint(NAIR, norm)),
        Candidate("AT-0001", NAIR, norm, fingerprint(NAIR, norm)),
    ]
    match = find_match(NAIR, norm, fingerprint(NAIR, norm), existing, 88)
    assert match is not None
    assert match.id == "AT-0001"
    fuzzy = normalize_task("send slides to board now")
    best = find_match(NAIR, fuzzy, fingerprint(NAIR, fuzzy), existing[:1], 70)
    assert best is not None
    assert best.id == "AT-0010"


def test_normalize_examples() -> None:
    assert normalize_task("Book the renewal call with Acme's CTO") == "book renewal call acmes cto"
    assert normalize_task("cut cloud costs by 10% — proposal") == "cut cloud costs by 10 proposal"
    assert normalize_task("") == ""
