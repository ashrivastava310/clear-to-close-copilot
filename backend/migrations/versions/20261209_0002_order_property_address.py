"""order property address (folded into the 0001 baseline)

The property_address column is now created by 0001. This revision is kept, empty, so that
databases created before the re-baseline (ADR-0009) keep a valid history.

Revision ID: 0002
Revises: 0001
Create Date: 2026-12-09 10:12:00+00:00
"""

from __future__ import annotations

from collections.abc import Sequence

revision: str = "0002"
down_revision: str | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Nothing to do: see module docstring."""


def downgrade() -> None:
    """Nothing to do: see module docstring."""
