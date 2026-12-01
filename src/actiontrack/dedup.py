"""Task normalisation, fingerprints and fuzzy matching for cross-meeting dedup (R16, P6)."""

from __future__ import annotations

import hashlib
import re
import unicodedata
from collections.abc import Iterable, Sequence
from dataclasses import dataclass

from rapidfuzz import fuzz

from actiontrack.models import UNASSIGNED, OwnerStatus

FILLER_WORDS = frozenset(
    {"the", "a", "an", "to", "for", "of", "with", "on", "in", "about", "please", "our", "their"}
    | {"all", "any"}
)
_APOSTROPHES = re.compile(r"['’`]")
_NON_WORD = re.compile(r"[^\w\s]|_")


def normalize_task(text: str) -> str:
    """NFKC → lowercase → drop apostrophes → punctuation to spaces → drop filler words."""
    lowered = unicodedata.normalize("NFKC", text).casefold()
    lowered = _NON_WORD.sub(" ", _APOSTROPHES.sub("", lowered))
    return " ".join(w for w in lowered.split() if w not in FILLER_WORDS)


def owner_key(
    status: OwnerStatus, owner: str, candidates: Sequence[str], owner_raw: str | None
) -> str:
    """Items only merge when their owner keys are equal (ambiguous never merges with resolved)."""
    raw = (owner_raw or owner).strip().lstrip("@").casefold()
    if status is OwnerStatus.RESOLVED:
        return owner
    if status is OwnerStatus.UNASSIGNED:
        return UNASSIGNED
    if status is OwnerStatus.AMBIGUOUS:
        return f"ambiguous:{'|'.join(sorted(candidates))}:{raw}"
    return f"unknown:{raw}"


def fingerprint(key: str, norm: str) -> str:
    return hashlib.sha256(f"{key}\n{norm}".encode()).hexdigest()[:16]


def similarity(a: str, b: str) -> float:
    """token_sort_ratio (not token_set: it scores near-misses like 'update crm notes' at 85.7)."""
    return float(fuzz.token_sort_ratio(a, b))


@dataclass(frozen=True)
class Candidate:
    id: str
    owner_key: str
    norm: str
    fingerprint: str


def _id_order(item_id: str) -> int:
    digits = item_id.rsplit("-", 1)[-1]
    return int(digits) if digits.isdigit() else 0


def find_match(
    key: str, norm: str, fp: str, existing: Iterable[Candidate], threshold: int
) -> Candidate | None:
    """Same owner key AND (same fingerprint OR similarity ≥ threshold). Lowest id wins ties."""
    same_owner = sorted((c for c in existing if c.owner_key == key), key=lambda c: _id_order(c.id))
    for candidate in same_owner:
        if candidate.fingerprint == fp:
            return candidate
    best: Candidate | None = None
    best_score = float(threshold)
    for candidate in same_owner:
        score = similarity(norm, candidate.norm)
        if score >= best_score and (best is None or score > best_score):
            best, best_score = candidate, score
    return best
