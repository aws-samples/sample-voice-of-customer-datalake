"""Test support (8.00.00, G113): both layout backfills' marks in a voc-agents table, as voc-retention writes them
(jobs/retention/layout_backfills.py): a world whose export and hard delete run as on an upgraded deployment once the
backfills have finished. A test of the refusal before them deletes the mark it needs gone."""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Final

from shared import plans_store

#: When the marks were written: any fixed time (nothing reads it back).
MARKED_AT: Final = '2026-12-01T00:00:00+00:00'


def seed_layout_marks(agents: Any) -> None:
    """Put the plans' and the counters' backfill marks (shared/plans_store.py ``BACKFILL_MARK``,
    ``COUNTERS_BACKFILL_MARK``)."""
    for mark in (plans_store.BACKFILL_MARK, plans_store.COUNTERS_BACKFILL_MARK):
        agents.put_item(Item={**mark, 'at': MARKED_AT, 'by': 'voc-retention'})


def remove_layout_mark(agents: Any, mark: Mapping[str, str]) -> None:
    """Delete one mark again (a deployment whose backfill has not finished)."""
    agents.delete_item(Key=dict(mark))
