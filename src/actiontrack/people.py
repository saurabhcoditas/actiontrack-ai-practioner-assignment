"""Roster building and deterministic owner resolution. Never picks between candidates.

Rules: .claude/skills/owner-resolution-and-dedup/SKILL.md
"""

from __future__ import annotations

import re
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass, field
from pathlib import Path

import yaml
from pydantic import BaseModel, ConfigDict, ValidationError, field_validator

from actiontrack.models import (
    UNASSIGNED,
    AmbiguousOwnerError,
    ConfigError,
    OwnerStatus,
    UnknownOwnerError,
)

GROUP_WORDS = frozenset(
    {
        "everyone",
        "everybody",
        "team",
        "the team",
        "all",
        "tbd",
        "tba",
        "someone",
        "somebody",
        "nobody",
        "none",
        "n/a",
        "?",
    }
)
_INITIAL = re.compile(r"^[a-z]\.?$")
_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


@dataclass(frozen=True)
class Person:
    name: str
    email: str | None = None
    aliases: tuple[str, ...] = ()

    @property
    def key(self) -> str:
        return self.name.casefold()

    @property
    def first(self) -> str:
        return self.name.split()[0].casefold()

    @property
    def last_initial(self) -> str | None:
        parts = self.name.split()
        return parts[1][0].casefold() if len(parts) > 1 else None


@dataclass(frozen=True)
class Roster:
    people: tuple[Person, ...] = ()
    _index: dict[str, Person] = field(default_factory=dict, compare=False, repr=False)

    def get(self, name: str) -> Person | None:
        key = name.casefold()
        if not self._index and self.people:
            self._index.update({p.key: p for p in self.people})
        return self._index.get(key)

    def names(self) -> list[str]:
        return [p.name for p in self.people]


# --------------------------------------------------------------------------- people.yaml


class _Entry(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str
    email: str | None = None
    aliases: list[str] = []

    @field_validator("name")
    @classmethod
    def _name(cls, value: str) -> str:
        value = " ".join(value.split())
        if not value:
            raise ValueError("name must not be empty")
        return value

    @field_validator("email")
    @classmethod
    def _email(cls, value: str | None) -> str | None:
        if value is not None and not _EMAIL.match(value.strip()):
            raise ValueError(f"invalid email {value!r}")
        return value.strip() if value else None


class _PeopleFile(BaseModel):
    model_config = ConfigDict(extra="forbid")
    people: list[_Entry]


def load_people_yaml(path: Path) -> list[Person]:
    """R39: load the people directory; any problem → ConfigError (nothing partially loaded)."""
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except OSError as exc:
        raise ConfigError(f"Cannot read people file {path}: {exc.strerror or exc}") from exc
    except yaml.YAMLError as exc:
        raise ConfigError(f"Invalid people file {path}: not valid YAML ({exc})") from exc
    try:
        parsed = _PeopleFile.model_validate(data)
    except ValidationError as exc:
        first = exc.errors()[0]
        where = ".".join(str(p) for p in first["loc"])
        raise ConfigError(f"Invalid people file {path}: {where}: {first['msg']}") from exc
    seen: set[str] = set()
    people: list[Person] = []
    for entry in parsed.people:
        if entry.name.casefold() in seen:
            raise ConfigError(f"Invalid people file {path}: duplicate person {entry.name!r}")
        seen.add(entry.name.casefold())
        people.append(Person(entry.name, entry.email, tuple(a.strip() for a in entry.aliases)))
    return people


def build_roster(
    attendee_lists: Iterable[Iterable[str]], directory: Iterable[Person] = ()
) -> Roster:
    """Union of all attendees and the directory; directory entries win; sorted by name."""
    merged: dict[str, Person] = {}
    for attendees in attendee_lists:
        for name in attendees:
            clean = " ".join(name.split())
            if clean:
                merged.setdefault(clean.casefold(), Person(clean))
    for person in directory:
        merged[person.key] = person
    return Roster(tuple(sorted(merged.values(), key=lambda p: p.key)))


# --------------------------------------------------------------------------- resolution


@dataclass(frozen=True)
class OwnerResolution:
    owner_raw: str | None
    owner: str
    status: OwnerStatus
    email: str | None = None
    candidates: tuple[str, ...] = ()
    via_roster: bool = False
    warning: tuple[str, str] | None = None


def clean_owner(raw: str) -> str:
    return " ".join(raw.strip().lstrip("@").rstrip(":").split())


Matcher = Callable[[Sequence[Person], str], list[Person]]


def _by_email(people: Sequence[Person], name: str) -> list[Person]:
    if not _EMAIL.match(name):
        return []
    return [p for p in people if p.email and p.email.casefold() == name.casefold()]


def _by_full_name(people: Sequence[Person], name: str) -> list[Person]:
    return [p for p in people if p.key == name.casefold()]


def _by_alias(people: Sequence[Person], name: str) -> list[Person]:
    return [p for p in people if any(a.casefold() == name.casefold() for a in p.aliases)]


def _by_initial(people: Sequence[Person], name: str) -> list[Person]:
    parts = name.casefold().split()
    if len(parts) != 2 or not _INITIAL.match(parts[1]):
        return []
    return [p for p in people if p.first == parts[0] and p.last_initial == parts[1][0]]


def _by_first_name(people: Sequence[Person], name: str) -> list[Person]:
    parts = name.casefold().split()
    if len(parts) != 1:
        return []
    return [p for p in people if p.first == parts[0]]


MATCHERS: tuple[Matcher, ...] = (_by_email, _by_full_name, _by_alias, _by_initial, _by_first_name)


def resolve_owner(raw: str | None, attendees: Sequence[str], roster: Roster) -> OwnerResolution:
    """R10/R11/R13/R14/R15: resolve one owner name against attendees, then the roster."""
    if raw is None or not clean_owner(raw) or clean_owner(raw).casefold() in GROUP_WORDS:
        return OwnerResolution(raw, UNASSIGNED, OwnerStatus.UNASSIGNED)
    name = clean_owner(raw)
    scoped = bool(attendees)
    if scoped:
        scope: list[Person] = []
        for attendee in attendees:
            scope.append(roster.get(attendee) or Person(" ".join(attendee.split())))
    else:
        scope = list(roster.people)

    for matcher in MATCHERS:
        matches, via_roster = matcher(scope, name), not scoped
        if not matches and scoped:
            matches, via_roster = matcher(roster.people, name), True
        if len(matches) == 1:
            person = matches[0]
            warning = None
            if via_roster and scoped:
                warning = (
                    "OWNER_NOT_IN_ATTENDEES",
                    f"{name!r} is not an attendee; matched {person.name} from other notes",
                )
            return OwnerResolution(
                raw, person.name, OwnerStatus.RESOLVED, person.email, (), via_roster, warning
            )
        if len(matches) > 1:
            candidates = tuple(sorted(p.name for p in matches))
            return OwnerResolution(
                raw,
                name,
                OwnerStatus.AMBIGUOUS,
                None,
                candidates,
                via_roster,
                ("AMBIGUOUS_OWNER", f"{name!r} could be {', '.join(candidates)}; not guessed"),
            )
    email = name if _EMAIL.match(name) else None
    return OwnerResolution(
        raw,
        name,
        OwnerStatus.UNKNOWN,
        email,
        warning=("UNKNOWN_OWNER", f"{name!r} matches no known person"),
    )


def resolve_query(name: str, roster: Roster) -> Person:
    """Resolve a name typed on the command line (list --owner, followup). Raises on doubt."""
    result = resolve_owner(name, [], roster)
    if result.status is OwnerStatus.AMBIGUOUS:
        raise AmbiguousOwnerError(clean_owner(name), list(result.candidates))
    if result.status is not OwnerStatus.RESOLVED:
        raise UnknownOwnerError(name)
    person = roster.get(result.owner)
    return person or Person(result.owner, result.email)


# --------------------------------------------------------------------------- D1 splitting (T11)

_WITH = re.compile(r"\(\s*with\s+(?P<who>[^)]*)\)", re.IGNORECASE)
_SEPARATORS = re.compile(r"\s*(?:&|,|\band\b)\s*", re.IGNORECASE)


def _split_names(text: str) -> list[str]:
    names: list[str] = []
    for part in _SEPARATORS.split(text):
        clean = " ".join(part.split())
        if clean and clean.casefold() not in (n.casefold() for n in names):
            names.append(clean)
    return names


def split_owners(raw: str | None) -> tuple[list[str | None], list[str]]:
    """D1: 'A & B' / 'A and B' / 'A, B' → several owners; 'A (with B)' → owner A, collaborator B."""
    if raw is None:
        return [None], []
    collaborators: list[str] = []
    for match in _WITH.finditer(raw):
        collaborators.extend(_split_names(match["who"]))
    owners: list[str | None] = list(_split_names(_WITH.sub(" ", raw)))
    return (owners or [None]), collaborators
