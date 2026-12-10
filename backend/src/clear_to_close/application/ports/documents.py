"""Ports for uploaded documents: file storage, text extraction and title persistence."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import Protocol

from clear_to_close.application.dto import CommitmentFacts, ExtractedTitleItem


class FileStorage(Protocol):
    """Stores uploaded bytes under a generated name (never the caller's name)."""

    def save(self, content: bytes, suffix: str) -> str:
        """Store `content`; returns the generated file name."""
        ...


class DocumentTextReader(Protocol):
    """Gets plain text out of an uploaded file."""

    def text_of(self, content: bytes, suffix: str) -> str:
        """Text of the document. Raises InvalidInputError if it cannot be read."""
        ...


@dataclass(frozen=True, slots=True)
class StoredUpload:
    """Metadata of a stored upload."""

    original_file_name: str
    stored_file_name: str
    sha256: str
    size_bytes: int


class TitleStore(Protocol):
    """Persists commitment readings for an order."""

    def order_id(self, order_number: str) -> int | None:
        """Id of an open order, or None."""
        ...

    def save_reading(
        self,
        order_id: int,
        upload: StoredUpload,
        items: Sequence[ExtractedTitleItem],
        *,
        engine: str,
        at: datetime,
        actor: str,
    ) -> tuple[int, int]:
        """Store the upload and the items not already open on the order.

        Returns (document id, number of new items).
        """
        ...

    def commitment_facts(self, order_number: str) -> CommitmentFacts | None:
        """Facts for a synthetic sample commitment, or None if the order does not exist."""
        ...
