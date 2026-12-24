"""``scripts/workspaces/migrate_cutover.py`` and ``migrate_mark.py`` (M3-4 part 2, review round 1): a freeze is never
lifted under a mark, even one whose transaction is still landing. The freeze's delete is one transaction with a check
that the mark is absent, and a mark's write that raised (its outcome unknown) leaves the freeze. The mark keeps a
summary of counts and digests only."""
from __future__ import annotations

from collections.abc import Iterator
from dataclasses import replace

import pytest
from moto import mock_aws

from shared.migration_freeze import FREEZE_KEY
from shared.migration_mark import MARK_KEY
from shared.test.moto_tables import create_pk_sk_table
from shared.test.test_migrate_cutover_mark import VERIFIED, MarkingStore, _kinds, _run
from shared.test.test_migrate_cutover_run import (  # noqa: F401  (run_script: a fixture, taken by name)
    HOLDER,
    NOW,
    run_script,
)


@pytest.fixture(name='workspaces')
def workspaces_table() -> Iterator:
    with mock_aws():
        yield create_pk_sk_table('voc-workspaces')


def test_the_freezes_delete_refuses_while_a_mark_exists_and_keeps_the_row(script, workspaces):
    workspaces.put_item(Item={**FREEZE_KEY, 'holder': HOLDER})
    workspaces.put_item(Item={**MARK_KEY, 'migrated_to': 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'})
    assert script.delete_freeze_row(workspaces, script.HOLDER_PREFIX) is False
    assert workspaces.get_item(Key=dict(FREEZE_KEY)).get('Item') is not None


def test_the_freezes_delete_still_lifts_m3s_own_row_with_no_mark(script, workspaces):
    workspaces.put_item(Item={**FREEZE_KEY, 'holder': HOLDER})
    assert script.delete_freeze_row(workspaces, script.HOLDER_PREFIX) is True
    assert workspaces.get_item(Key=dict(FREEZE_KEY)).get('Item') is None


def test_a_mark_write_that_raised_leaves_the_freeze(script):
    fake = MarkingStore(timeout=30)

    def unanswered(_row, _freeze):
        fake.calls.append(('write_mark',))
        raise TimeoutError('the transaction did not answer')

    with pytest.raises(TimeoutError):
        _run(script, fake, verify=lambda _held, _holder, _default: VERIFIED, opening=lambda *_given: {},
             store=replace(fake.store(script), write_mark=unanswered))
    kinds = _kinds(fake)
    assert 'write_mark' in kinds
    assert 'delete_freeze' not in kinds   # it may have landed: the freeze stays
    assert kinds[-1] == 'release'


def test_a_summary_of_anything_but_counts_and_digests_is_never_marked(script):
    writer = script.mark_writer
    for summary, why in (({'reviewer': 'someone@example.com'}, 'counts and digests only'),
                         ({'families': -1}, 'counts and digests only'), ({'Bad Name': 1}, 'counts and digests only'),
                         ({'flag': True}, 'counts and digests only'), ({}, '1 to 64 entries'),
                         (['families'], '1 to 64 entries'),
                         ({f'n{i}': i for i in range(writer.SUMMARY_MAX_ENTRIES + 1)}, '1 to 64 entries')):
        with pytest.raises(ValueError, match=why):
            writer.mark_row_for('ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8', HOLDER, NOW, release='r', operator='op',
                                summary=summary)
    kept = writer.mark_row_for('ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8', HOLDER, NOW, release='r', operator='op',
                               summary={'families': 3, 'digest': 'ab' * 16})
    assert kept['summary'] == {'families': 3, 'digest': 'ab' * 16}
