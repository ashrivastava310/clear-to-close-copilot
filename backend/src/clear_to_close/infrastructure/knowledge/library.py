"""Keyword lookup over the approved reference notes (ADR-0012).

The notes live in ``reference_notes.md`` next to this module. Lookup is by topic, with no
embeddings or vector store: the set is small and every note is reviewed by a person.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from functools import cache
from pathlib import Path

from clear_to_close.application.dto import ReferenceNote

NOTES_FILE = Path(__file__).with_name("reference_notes.md")
_HEADING = re.compile(r"^## (?P<key>[a-z_]+) \| (?P<title>.+)$")


def parse_notes(markdown: str) -> tuple[tuple[ReferenceNote, frozenset[str]], ...]:
    """Each note with the topics it covers."""
    notes: list[tuple[ReferenceNote, frozenset[str]]] = []
    for block in re.split(r"(?m)^(?=## )", markdown):
        lines = block.strip().splitlines()
        match = _HEADING.match(lines[0]) if lines else None
        if match is None:
            continue
        topics: frozenset[str] = frozenset()
        source = ""
        text: list[str] = []
        for line in lines[1:]:
            if line.startswith("topics:"):
                topics = frozenset(t.strip() for t in line[7:].split(",") if t.strip())
            elif line.startswith("source:"):
                source = line[7:].strip()
            elif line.strip():
                text.append(line.strip())
        note = ReferenceNote(match["key"], match["title"].strip(), source, " ".join(text))
        notes.append((note, topics | {note.key}))
    return tuple(notes)


@cache
def _load(path: Path) -> tuple[tuple[ReferenceNote, frozenset[str]], ...]:
    return parse_notes(path.read_text(encoding="utf-8"))


class KeywordReferenceLibrary:
    """Notes whose topics match, in the order the topics were asked for."""

    def __init__(self, path: Path = NOTES_FILE) -> None:
        self._notes = _load(path)

    def find(self, topics: Sequence[str], limit: int) -> tuple[ReferenceNote, ...]:
        """Exact-key matches first, then notes that list the topic."""
        found: list[ReferenceNote] = []
        for topic in topics:
            wanted = topic.strip().lower()
            ranked = sorted(self._notes, key=lambda n: n[0].key != wanted)
            for note, covers in ranked:
                if wanted in covers and note not in found:
                    found.append(note)
                    break
        return tuple(found[:limit])
