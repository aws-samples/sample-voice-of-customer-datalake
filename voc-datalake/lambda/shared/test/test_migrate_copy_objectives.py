"""``scripts/workspaces/migrate_copy.py objectives``: 3h-M2 #5, a person's own objectives copied into default
(docs/multi-workspace.md, the row families' "A person's own objectives"), against moto (DynamoDB and KMS).

``USERCTX#{sub}`` / ``config`` moves under default's prefix and each person is listed in ``WS#{d}#USERCTX_SUBS`` /
``{sub}`` (the store's own index, which default's hard delete reads), listed before the row it lists. The onboarding
checklist and the briefing preferences in the same partition stay the person's, deployment-wide, and are never copied.
The script is loaded by path."""
from __future__ import annotations

from typing import Any

import pytest

from shared.migration_writes import MIGRATED_AT
from shared.test.migrate_scripts import (
    copies_of,
    copy_deployment,
    migrate_copy_script,
    recording_puts,
    rows_by_key,
    run_copy_step,
)

HOLDER = 'migration-m2-obj123'
OBJECTIVES = [
    {'pk': 'USERCTX#sub-ada', 'sk': 'config', 'objectives': ['Ship the checkout'], 'updated_at': '2026-12-01'},
    {'pk': 'USERCTX#sub-ed', 'sk': 'config', 'objectives': [], 'kpis': ['conversion']},
]
#: The same partitions' other rows (shared/onboarding.py, shared/briefing_prefs.py): the person's, never copied.
STAY = [
    {'pk': 'USERCTX#sub-ada', 'sk': 'onboarding', 'done': ['sources']},
    {'pk': 'USERCTX#sub-ada', 'sk': 'briefing', 'cadence': 'weekly'},
    {'pk': 'USERCTX#sub-vi', 'sk': 'onboarding', 'done': []},
]


@pytest.fixture(scope='module')
def script():
    yield from migrate_copy_script()


@pytest.fixture
def deployment(script):
    yield from copy_deployment(script, (*OBJECTIVES, *STAY))


def _run(script, store, *, apply: bool = True) -> dict[str, Any]:
    return run_copy_step(script, 'objectives', store, HOLDER, apply=apply)


def test_a_dry_run_counts_the_objectives_only_and_writes_nothing(script, deployment):
    before = rows_by_key(deployment.aggregates)
    report = _run(script, deployment.store, apply=False)
    assert (report['status'], report['outcome'], report['families']) == ('ready', 'would_copy', {'user_contexts': 2})
    assert rows_by_key(deployment.aggregates) == before


def test_each_persons_objectives_are_copied_and_listed_and_nothing_else(script, deployment):
    report = _run(script, deployment.store)
    assert (report['status'], report['outcome']) == ('ready', 'copied')
    assert report['families'] == {'user_contexts': {'read': 2, 'copied': 2, 'already': 0, 'changed': 0, 'listed': 2,
                                                    'listed_already': 0}}
    ws = deployment.ws
    defaults = copies_of(deployment)
    assert set(defaults) == {(f'WS#{ws}#USERCTX#sub-ada', 'config'), (f'WS#{ws}#USERCTX#sub-ed', 'config'),
                             (f'WS#{ws}#USERCTX_SUBS', 'sub-ada'), (f'WS#{ws}#USERCTX_SUBS', 'sub-ed')}
    ada = defaults[f'WS#{ws}#USERCTX#sub-ada', 'config']
    assert (ada['objectives'], ada['migrated_from'], MIGRATED_AT in ada) == (
        ['Ship the checkout'], {'pk': 'USERCTX#sub-ada', 'sk': 'config'}, True)
    listing = defaults[f'WS#{ws}#USERCTX_SUBS', 'sub-ada']
    assert set(listing) == {'pk', 'sk', 'migrated_from', MIGRATED_AT}  # put_my_context's key, and the two marks
    assert listing['migrated_from'] == {'pk': 'USERCTX#sub-ada'}
    sources = rows_by_key(deployment.aggregates)
    assert all((row['pk'], row['sk']) in sources for row in (*OBJECTIVES, *STAY))  # nothing deleted, M2's rule


def test_a_person_with_preferences_only_is_neither_copied_nor_listed(script, deployment):
    _run(script, deployment.store)
    assert not any('sub-vi' in pk or sk == 'sub-vi' for pk, sk in copies_of(deployment))
    assert not any(sk in ('onboarding', 'briefing') for _pk, sk in copies_of(deployment))


def test_the_listing_row_goes_in_before_the_row_it_lists(script, deployment):
    """The store's order (a stop between the two leaves a listed, empty partition, never an unlisted copy)."""
    store, written = recording_puts(deployment.store)
    _run(script, store)
    ws = deployment.ws
    for sub in ('sub-ada', 'sub-ed'):
        assert written.index((f'WS#{ws}#USERCTX_SUBS', sub)) < written.index((f'WS#{ws}#USERCTX#{sub}', 'config'))


def test_a_listing_row_already_there_is_counted_and_kept(script, deployment):
    """A person who saved objectives in default already (the store's own row) or an earlier run's: taken, never
    overwritten, and the copy goes on."""
    theirs = {'pk': f'WS#{deployment.ws}#USERCTX_SUBS', 'sk': 'sub-ada'}
    deployment.aggregates.put_item(Item=theirs)
    report = _run(script, deployment.store)
    assert report['families']['user_contexts'] == {'read': 2, 'copied': 2, 'already': 0, 'changed': 0,
                                                       'listed': 1, 'listed_already': 1}
    assert rows_by_key(deployment.aggregates)[theirs['pk'], 'sub-ada'] == theirs


def test_a_rerun_of_a_finished_copy_writes_nothing(script, deployment):
    """(The finished checkpoint's own answer: the redo of a page and its listing's taken keys is the next case.)"""
    _run(script, deployment.store)
    after = rows_by_key(deployment.aggregates)
    again = _run(script, deployment.store)
    assert again['outcome'] == 'copied'
    assert {key: row for key, row in rows_by_key(deployment.aggregates).items()
            if not key[0].startswith('MIGRATION#')} == {key: row for key, row in after.items()
                                                         if not key[0].startswith('MIGRATION#')}


def test_a_page_redone_counts_its_listings_already_and_writes_nothing_twice(script, deployment):
    """A run that stops after its page's puts, before its checkpoint: the rerun redoes the page, finding each
    listing and each copy already there (``listed_already``, ``already``), and writes nothing twice."""
    from dataclasses import replace

    def stopped(*_args: Any) -> None:
        raise RuntimeError('the checkpoint write failed')

    with pytest.raises(RuntimeError):
        _run(script, replace(deployment.store, put_checkpoint=stopped))
    first = rows_by_key(deployment.aggregates)
    again = _run(script, deployment.store)
    assert again['families']['user_contexts'] == {'read': 2, 'copied': 0, 'already': 2, 'changed': 0, 'listed': 0,
                                                  'listed_already': 2}
    assert {key: row for key, row in rows_by_key(deployment.aggregates).items() if not key[0].startswith('MIGRATION#')} \
        == {key: row for key, row in first.items() if not key[0].startswith('MIGRATION#')}


@pytest.mark.parametrize('apply', [True, False])
def test_a_persons_objectives_with_no_sub_refuse_the_step_and_nothing_is_written(script, deployment, apply):
    """``USERCTX#`` / ``config`` names no person: its listing would have no sort key, so the copy refuses it
    (``unlisted_partition``, migrate_copy.py ``objectives_item``), in the dry run too, before any row is written."""
    deployment.aggregates.put_item(Item={'pk': 'USERCTX#', 'sk': 'config', 'objectives': []})
    before = rows_by_key(deployment.aggregates)
    report = _run(script, deployment.store, apply=apply)
    assert (report['status'], report.get('reason'), report.get('family')) == ('refused', 'unlisted_partition',
                                                                             'user_contexts')
    assert {key: row for key, row in rows_by_key(deployment.aggregates).items() if not key[0].startswith('MIGRATION#')} \
        == {key: row for key, row in before.items() if not key[0].startswith('MIGRATION#')}
