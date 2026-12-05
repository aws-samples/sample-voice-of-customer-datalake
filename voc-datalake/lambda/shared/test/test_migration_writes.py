"""The migration's own writes as a stream consumer tells them (shared/migration_writes.py; docs/multi-workspace.md,
"Counts, digests and checkpoints"): an insert or modify whose new image carries a migrated_at its old image does not,
and nothing else."""
from __future__ import annotations

import pytest

from shared.migration_writes import MIGRATED_AT, is_migration_write

MARK, LATER = {'S': '2026-12-05T00:00:00+00:00'}, {'S': '2026-12-05T01:00:00+00:00'}


@pytest.mark.parametrize(('event', 'new', 'old', 'skipped'), [
    ('INSERT', {MIGRATED_AT: MARK}, None, True),  # M2's copy
    ('MODIFY', {MIGRATED_AT: LATER}, {MIGRATED_AT: MARK}, True),  # M3's delta rewriting a copied item
    ('MODIFY', {MIGRATED_AT: MARK}, {'pk': {'S': 'x'}}, True),  # a copy over an item that had no marker
    ('INSERT', {'pk': {'S': 'x'}}, None, False),  # an application's write
    ('MODIFY', {MIGRATED_AT: MARK, 'category': {'S': 'pricing'}}, {MIGRATED_AT: MARK}, False),  # an edit of a copy
    ('MODIFY', {'pk': {'S': 'x'}}, {MIGRATED_AT: MARK}, False),  # an application's whole-item put over a copy
    ('REMOVE', None, {MIGRATED_AT: MARK}, False),  # never skipped, whoever deleted it
    ('REMOVE', {MIGRATED_AT: MARK}, None, False),
    (None, {MIGRATED_AT: MARK}, None, False),  # a record that names no event
    ('INSERT', None, None, False),
    ('MODIFY', None, {MIGRATED_AT: MARK}, False),  # no new image (a KEYS_ONLY stream): never a skip
    ('INSERT', 'not an image', None, False),
])
def test_only_the_migrations_own_inserts_and_modifies_are_skipped(event, new, old, skipped):
    assert is_migration_write(event, new, old) is skipped


def test_the_marker_is_named_once():
    assert MIGRATED_AT == 'migrated_at'
