"""Stores uploads on local disk under random names (the caller's file name is never used)."""

from __future__ import annotations

import secrets
from pathlib import Path

_SUFFIX_ALLOWED = frozenset({".txt", ".pdf"})


class LocalFileStorage:
    """Writes each upload once to ``upload_dir`` with a random 32-hex-character name."""

    def __init__(self, upload_dir: Path) -> None:
        self._dir = upload_dir

    def save(self, content: bytes, suffix: str) -> str:
        """Store bytes; returns the generated file name."""
        if suffix not in _SUFFIX_ALLOWED:
            raise ValueError(f"Suffix not allowed: {suffix}")
        self._dir.mkdir(parents=True, exist_ok=True)
        name = f"{secrets.token_hex(16)}{suffix}"
        # "xb": fail rather than overwrite if the random name ever collides.
        with (self._dir / name).open("xb") as handle:
            handle.write(content)
        return name
