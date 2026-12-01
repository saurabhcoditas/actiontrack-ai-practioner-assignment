from __future__ import annotations

from pathlib import Path

import pytest

from actiontrack.models import AmbiguousOwnerError, ConfigError, OwnerStatus, UnknownOwnerError
from actiontrack.people import (
    Person,
    Roster,
    build_roster,
    load_people_yaml,
    resolve_owner,
    resolve_query,
    split_owners,
)

KICKOFF = ["Priya Nair", "Rahul Mehta", "Anita Desai", "Sam Okafor"]
BILLING_0917 = ["Karan Joshi", "Sam Okafor", "Rahul Verma", "Priya Shah", "Priya Nair"]
STANDUP_1007 = ["Rahul Mehta", "Rahul Verma", "Anita Desai"]
DESIGN_0918 = ["Anita Desai", "Rahul Mehta", "Priya Nair", "Lena Fischer"]
ALL = [
    "Anita Desai",
    "Karan Joshi",
    "Lena Fischer",
    "Meera Iyer",
    "Sam Okafor",
    "Priya Nair",
    "Priya Shah",
    "Rahul Mehta",
    "Rahul Verma",
]

DIRECTORY = [
    Person("Priya Nair", "priya.nair@example.com", ("Priya N.", "PN")),
    Person("Priya Shah", "priya.shah@example.com", ("Priya S.",)),
]


@pytest.fixture
def roster() -> Roster:
    return build_roster([KICKOFF, BILLING_0917, STANDUP_1007, DESIGN_0918, ALL], DIRECTORY)


@pytest.mark.parametrize(
    ("raw", "attendees", "status", "owner", "candidates"),
    [
        ("Priya", KICKOFF, OwnerStatus.RESOLVED, "Priya Nair", ()),
        ("Priya", BILLING_0917, OwnerStatus.AMBIGUOUS, "Priya", ("Priya Nair", "Priya Shah")),
        ("Priya N.", BILLING_0917, OwnerStatus.RESOLVED, "Priya Nair", ()),
        ("Priya S", BILLING_0917, OwnerStatus.RESOLVED, "Priya Shah", ()),
        ("Rahul", BILLING_0917, OwnerStatus.RESOLVED, "Rahul Verma", ()),
        ("Rahul", STANDUP_1007, OwnerStatus.AMBIGUOUS, "Rahul", ("Rahul Mehta", "Rahul Verma")),
        ("@anita", DESIGN_0918, OwnerStatus.RESOLVED, "Anita Desai", ()),
        ("priya nair", BILLING_0917, OwnerStatus.RESOLVED, "Priya Nair", ()),
        ("Someone", KICKOFF, OwnerStatus.UNASSIGNED, "unassigned", ()),
        ("TBD", KICKOFF, OwnerStatus.UNASSIGNED, "unassigned", ()),
        ("Everyone", KICKOFF, OwnerStatus.UNASSIGNED, "unassigned", ()),
        ("team", KICKOFF, OwnerStatus.UNASSIGNED, "unassigned", ()),
        (None, KICKOFF, OwnerStatus.UNASSIGNED, "unassigned", ()),
        ("Bob", KICKOFF, OwnerStatus.UNKNOWN, "Bob", ()),
    ],
)
def test_resolution_examples(
    roster: Roster,
    raw: str | None,
    attendees: list[str],
    status: OwnerStatus,
    owner: str,
    candidates: tuple[str, ...],
) -> None:
    result = resolve_owner(raw, attendees, roster)
    assert result.status is status
    assert result.owner == owner
    assert result.candidates == candidates
    assert result.owner_raw == raw


def test_two_priyas(roster: Roster) -> None:
    ambiguous = resolve_owner("Priya", BILLING_0917, roster)
    assert ambiguous.warning is not None
    assert ambiguous.warning[0] == "AMBIGUOUS_OWNER"
    assert "Priya Nair" in ambiguous.warning[1]
    assert ambiguous.email is None
    for raw in ("Priya N.", "Priya Nair", "PN", "priya.nair@example.com"):
        resolved = resolve_owner(raw, BILLING_0917, roster)
        assert (resolved.status, resolved.owner) == (OwnerStatus.RESOLVED, "Priya Nair"), raw
        assert resolved.email == "priya.nair@example.com"


def test_email_and_alias_resolve(roster: Roster) -> None:
    assert resolve_owner("Priya S.", [], roster).owner == "Priya Shah"
    unknown_email = resolve_owner("bob@example.com", KICKOFF, roster)
    assert unknown_email.status is OwnerStatus.UNKNOWN
    assert unknown_email.email == "bob@example.com"
    assert unknown_email.warning is not None
    assert unknown_email.warning[0] == "UNKNOWN_OWNER"


def test_owner_not_in_attendees_falls_back_to_roster(roster: Roster) -> None:
    result = resolve_owner("Meera", KICKOFF, roster)
    assert (result.status, result.owner, result.via_roster) == (
        OwnerStatus.RESOLVED,
        "Meera Iyer",
        True,
    )
    assert result.warning is not None
    assert result.warning[0] == "OWNER_NOT_IN_ATTENDEES"


def test_resolve_query(roster: Roster) -> None:
    assert resolve_query("Priya Nair", roster).name == "Priya Nair"
    assert resolve_query("priya n.", roster).name == "Priya Nair"
    with pytest.raises(AmbiguousOwnerError) as excinfo:
        resolve_query("Priya", roster)
    assert excinfo.value.candidates == ["Priya Nair", "Priya Shah"]
    with pytest.raises(UnknownOwnerError):
        resolve_query("Bob", roster)
    with pytest.raises(UnknownOwnerError):
        resolve_query("Someone", roster)


def test_load_people_yaml(tmp_path: Path) -> None:
    path = tmp_path / "people.yaml"
    path.write_text(
        "people:\n  - name: Priya Nair\n    email: priya.nair@example.com\n"
        "    aliases: [PN]\n  - name: Sam Okafor\n",
        encoding="utf-8",
    )
    people = load_people_yaml(path)
    assert people == [
        Person("Priya Nair", "priya.nair@example.com", ("PN",)),
        Person("Sam Okafor", None, ()),
    ]
    example = Path(__file__).parent.parent / "people.example.yaml"
    assert len(load_people_yaml(example)) == 9


@pytest.mark.parametrize(
    "content",
    [
        "- just a list\n",
        "people:\n  - email: x@example.com\n",
        "people:\n  - name: A B\n    email: not-an-email\n",
        "people:\n  - name: A B\n  - name: a b\n",
        "people: [unterminated\n",
        "people:\n  - name: A B\n    colour: blue\n",
    ],
)
def test_invalid_people_yaml(tmp_path: Path, content: str) -> None:
    path = tmp_path / "people.yaml"
    path.write_text(content, encoding="utf-8")
    with pytest.raises(ConfigError, match="people"):
        load_people_yaml(path)


def test_missing_people_file(tmp_path: Path) -> None:
    with pytest.raises(ConfigError, match="people"):
        load_people_yaml(tmp_path / "nope.yaml")


def test_roster_merges_directory_and_is_sorted() -> None:
    roster = build_roster([["Sam Okafor", "priya nair"]], DIRECTORY)
    assert [p.name for p in roster.people] == ["Priya Nair", "Priya Shah", "Sam Okafor"]
    nair = roster.get("PRIYA NAIR")
    assert nair is not None
    assert nair.email == "priya.nair@example.com"


# --------------------------------------------------------------------------- T11


@pytest.mark.parametrize(
    ("raw", "owners", "collaborators"),
    [
        ("Anita & Rahul", ["Anita", "Rahul"], []),
        ("Sam and Priya", ["Sam", "Priya"], []),
        ("Karan, Sam", ["Karan", "Sam"], []),
        ("Lena (with Priya)", ["Lena"], ["Priya"]),
        ("Lena (with Priya and Sam)", ["Lena"], ["Priya", "Sam"]),
        ("Priya N.", ["Priya N."], []),
        ("@anita", ["@anita"], []),
        ("Everyone", ["Everyone"], []),
        (None, [None], []),
        ("Anita & Anita", ["Anita"], []),
    ],
)
def test_split_owners(raw: str | None, owners: list[str | None], collaborators: list[str]) -> None:
    assert split_owners(raw) == (owners, collaborators)


def test_no_attendees_uses_roster_if_unique(roster: Roster) -> None:
    sam = resolve_owner("Sam", [], roster)  # 2026-09-23-standup.md: no attendee list (D4)
    assert (sam.status, sam.owner, sam.via_roster, sam.warning) == (
        OwnerStatus.RESOLVED,
        "Sam Okafor",
        True,
        None,
    )
    rahul = resolve_owner("Rahul", [], roster)
    assert rahul.status is OwnerStatus.AMBIGUOUS
    assert rahul.via_roster is True
    assert rahul.candidates == ("Rahul Mehta", "Rahul Verma")
