"""``scripts/workspaces/migrate_copy.py participants``: 3h-M2 #6, voc-participants' people, address guards, lists,
and memberships copied into default (docs/multi-workspace.md, the row families' "Participants"), against moto
(DynamoDB and KMS).

Each row moves under default's prefix, ``pk`` and ``gsi1pk`` (the ``LISTS`` / ``PEOPLE`` partitions of the listing
index), and each list's, person's and address guard's partition is listed in ``WS#{d}#PARTICIPANTS`` / the partition
(shared/participants_keys.py ``participants_index_key``, which default's hard delete reads), before the rows in it.
A project's links (``PROJECT#{id}``) are not this step's: default's hard delete reaches them only through the
projects' registry, so they move with the projects (``projects``, as the workspace delete names them). The asks are a blocker family
(M1 refuses while one exists). A ``gsi1pk`` naming anything but the two listing indexes is refused. The script is
loaded by path."""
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

HOLDER = 'migration-m2-par123'
GUARD = 'EMAIL#' + 'a' * 64
ROWS = [
    {'pk': 'PERSON#per_1', 'sk': 'META', 'email': 'pat@example.com', 'gsi1pk': 'PEOPLE', 'gsi1sk': 'pat@example.com'},
    {'pk': 'PERSON#per_1', 'sk': 'LIST#lst_1'},  # the membership's mirror, in the person's partition
    {'pk': GUARD, 'sk': 'PERSON', 'person_id': 'per_1'},
    {'pk': 'LIST#lst_1', 'sk': 'META', 'name': 'Beta testers', 'gsi1pk': 'LISTS', 'gsi1sk': 'beta testers'},
    {'pk': 'LIST#lst_1', 'sk': 'MEMBER#per_1'},
]
#: A project's link to the list: the projects' copy's, never this step's.
LINK = {'pk': 'PROJECT#proj_1', 'sk': 'LIST#lst_1', 'added_by': 'sub-ada'}
LISTED = {'PERSON#per_1', GUARD, 'LIST#lst_1'}


@pytest.fixture(scope='module')
def script():
    yield from migrate_copy_script()


@pytest.fixture
def deployment(script):
    for dep in copy_deployment(script, (), tables={'voc-participants': [*ROWS, LINK]}):
        dep.participants = dep.tables['voc-participants']
        yield dep


def _run(script, store, *, apply: bool = True) -> dict[str, Any]:
    return run_copy_step(script, 'participants', store, HOLDER, apply=apply)


def _defaults(dep) -> dict[tuple[str, str], dict[str, Any]]:
    return copies_of(dep, dep.participants)


def test_a_dry_run_counts_the_participants_and_writes_nothing(script, deployment):
    before = rows_by_key(deployment.participants)
    report = _run(script, deployment.store, apply=False)
    assert (report['status'], report['outcome'], report['families']) == ('ready', 'would_copy',
                                                                         {'participants': len(ROWS)})  # no link
    assert rows_by_key(deployment.participants) == before


def test_every_row_moves_under_defaults_keys_its_listing_index_too(script, deployment):
    report = _run(script, deployment.store)
    assert (report['status'], report['outcome']) == ('ready', 'copied')
    assert report['families']['participants'] == {'read': 5, 'copied': 5, 'already': 0, 'changed': 0,
                                                  'listed': 3, 'listed_already': 0}
    ws = deployment.ws
    copies = {key: row for key, row in _defaults(deployment).items() if key[0] != f'WS#{ws}#PARTICIPANTS'}
    assert set(copies) == {(f'WS#{ws}#{row["pk"]}', row['sk']) for row in ROWS}
    person = copies[f'WS#{ws}#PERSON#per_1', 'META']
    assert (person['gsi1pk'], person['gsi1sk'], person['email']) == (f'WS#{ws}#PEOPLE', 'pat@example.com',
                                                                    'pat@example.com')
    assert copies[f'WS#{ws}#LIST#lst_1', 'META']['gsi1pk'] == f'WS#{ws}#LISTS'
    assert (person['migrated_from'], MIGRATED_AT in person) == ({'pk': 'PERSON#per_1', 'sk': 'META'}, True)
    sources = rows_by_key(deployment.participants)
    assert all((row['pk'], row['sk']) in sources for row in ROWS)  # nothing deleted, M2's rule


def test_each_list_person_and_guard_is_listed_once_and_marked_as_the_migrations(script, deployment):
    _run(script, deployment.store)
    ws = deployment.ws
    index = {sk: row for (pk, sk), row in _defaults(deployment).items() if pk == f'WS#{ws}#PARTICIPANTS'}
    assert set(index) == LISTED  # as participants_keys.participants_index_key names each partition
    assert all(set(row) == {'pk', 'sk', 'migrated_from', MIGRATED_AT} for row in index.values())
    assert index['LIST#lst_1']['migrated_from'] == {'pk': 'LIST#lst_1'}


def test_a_projects_links_are_left_for_the_projects_copy(script, deployment):
    """Default's hard delete reaches a project's links only through voc-projects' registry: never copied here."""
    _run(script, deployment.store)
    assert not any('PROJECT#' in pk for pk, _sk in _defaults(deployment))
    assert (LINK['pk'], LINK['sk']) in rows_by_key(deployment.participants)


@pytest.mark.parametrize(('row', 'reason'), [
    ({'pk': 'PERSON#per_2', 'sk': 'META', 'gsi1pk': 'ASKS', 'gsi1sk': 'x'}, 'unknown_listing_index'),
    ({'pk': 'PERSON#', 'sk': 'META'}, 'unlisted_partition'),  # no id: no index names it, an unlisted copy
], ids=['another-listing-index', 'a-partition-no-index-names'])
@pytest.mark.parametrize('apply', [True, False])
def test_a_row_the_index_cannot_take_refuses_the_step(script, deployment, apply, row, reason):
    deployment.participants.put_item(Item=row)
    before = rows_by_key(deployment.participants)
    report = _run(script, deployment.store, apply=apply)
    assert (report['status'], report.get('reason'), report.get('family')) == ('refused', reason, 'participants')
    assert rows_by_key(deployment.participants) == before  # nothing written: no listing, no copy, of any row


def test_a_partition_is_listed_before_its_rows(script, deployment):
    store, written = recording_puts(deployment.store)
    _run(script, store)
    ws = deployment.ws
    for partition in LISTED:
        first_row = min(i for i, (pk, _sk) in enumerate(written) if pk == f'WS#{ws}#{partition}')
        assert written.index((f'WS#{ws}#PARTICIPANTS', partition)) < first_row


def test_a_participants_copy_leaves_voc_aggregates_alone(script, deployment):
    before = rows_by_key(deployment.aggregates)
    _run(script, deployment.store)
    assert {key: row for key, row in rows_by_key(deployment.aggregates).items()
            if not key[0].startswith('MIGRATION#')} == {key: row for key, row in before.items()
                                                         if not key[0].startswith('MIGRATION#')}
