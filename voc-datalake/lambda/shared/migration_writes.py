"""The migration's own writes, as a stream consumer tells them (docs/multi-workspace.md, "Counts, digests and
checkpoints").

Every item the migration into ``default`` writes (M2's copy, M3's delta) carries ``migrated_at``, set anew by each of
its writes, beside ``migrated_from`` (its source key); no digest reads either. A stream consumer skips only the
migration's own inserts and modifies: a record whose new image carries a ``migrated_at`` that differs from its old
image's (an insert carrying one included). A new image without one, such as an application's whole-item put, is
never skipped, nor is a later write by anyone else that leaves ``migrated_at`` as it was; a REMOVE is never skipped,
whoever deleted the item. The images are the stream's own (DynamoDB JSON), compared as they come.

The rule assumes no application writes a copy of an item to a new key whole (that insert would carry the copied
``migrated_at`` and be skipped). One code path does: the erasure's re-key of a +1 the migration copied into default
(jobs/retention/boards_rekey.py ``_copy_marker``) puts the de-identified row whole at its new key with the copied
``migrated_at`` kept, so M3's delta still takes it for its own copy (scripts/workspaces/migration_copy.py ``_ours``).
That is safe only because voc-feature-requests has no stream (lib/stacks/core-stack.ts): a stream added to that table
must treat such an insert as the erasure's write, not the migration's. While default is ``migrating`` no route writes
its keys, so a stale read-modify-write cannot race the delta there.
"""
from __future__ import annotations

from collections.abc import Mapping
from typing import Final

__all__ = ['is_migration_write']

#: The attribute every write of the migration sets anew (its time), and nothing else writes.
MIGRATED_AT: Final = 'migrated_at'
#: A copy's source keys (scripts/workspaces/migration_copy.py, which takes it from here): for a +1 its ``sk`` is the
#: email-derived support id, so the erasure's re-key rewrites it to the new, erasure-derived key and keeps
#: ``MIGRATED_AT``, which the copy's engine needs beside it to take the row for its own copy (jobs/retention/
#: boards_rekey.py ``_copy_marker``; scripts/workspaces/migration_copy.py ``_ours``).
MIGRATED_FROM: Final = 'migrated_from'
_WRITES: Final = ('INSERT', 'MODIFY')


def _marker(image: object) -> object:
    return image.get(MIGRATED_AT) if isinstance(image, Mapping) else None


def is_migration_write(event_name: object, new_image: object, old_image: object) -> bool:
    """Whether a stream record is the migration's own insert or modify (the module docstring): never a REMOVE,
    never a record whose new image carries no ``migrated_at``, never one whose ``migrated_at`` is its old image's."""
    if event_name not in _WRITES:
        return False
    marker = _marker(new_image)
    return marker is not None and marker != _marker(old_image)
