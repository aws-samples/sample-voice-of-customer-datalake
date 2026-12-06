"""``scripts/workspaces/migrate_copy.py memory``: 3h-M2 #3, voc-memory's company and personal memories, their events,
the list cursors and the imports' records copied into default (docs/multi-workspace.md, the row families' "Memory"),
against moto (DynamoDB and KMS).

Each row moves under default's prefix, ``pk`` and ``gsi1pk`` (a memory's status partition,
shared/memory_store.py ``status_partition``: a workspace's is ``WS#{ws}#MEMSTATUS#…``), so default's memories rank and
list in default's own index partitions; its rank key (``gsi1sk``), its embedding and every other field are as they
are. A ``gsi1pk`` naming anything but a status partition of the memory's own scope and a known status is refused,
and so is a personal memory without one (default's hard delete finds a person's memory only there). An import's
original page is an object (``memory-imports/{id}.json``), which a later slice's S3 prefix copy will move, not this
step. The script is loaded by path."""
from __future__ import annotations

from typing import Any

import pytest
from boto3.dynamodb.types import Binary

from shared.migration_writes import MIGRATED_AT
from shared.test.migrate_scripts import copies_of, copy_deployment, migrate_copy_script, rows_by_key, run_copy_step

HOLDER = 'migration-m2-mem123'
TABLE = 'voc-memory'
EMBEDDING = Binary(b'\x00\x01\x02\x03')
ROWS = [
    {'pk': 'MEM#company', 'sk': 'MEM#mem_1', 'memory_id': 'mem_1', 'scope': 'company', 'status': 'active',
     'text': 'We ship weekly', 'gsi1pk': 'MEMSTATUS#company#active', 'gsi1sk': '2026-12-01T09:00:00+00:00',
     'embedding': EMBEDDING},
    {'pk': 'MEM#user#sub-ada', 'sk': 'MEM#mem_2', 'memory_id': 'mem_2', 'scope': 'personal', 'status': 'proposed',
     'owner_sub': 'sub-ada', 'text': 'Prefers tables', 'gsi1pk': 'MEMSTATUS#personal#proposed',
     'gsi1sk': '2026-12-02T09:00:00+00:00'},
    {'pk': 'MEMEVT#mem_1', 'sk': '2026-12-01T09:00:00+00:00#a1b2c3', 'event': 'created'},
    {'pk': 'MEMCURSOR', 'sk': 'SESSION#sess_1', 'cursor': 'opaque'},
    {'pk': 'MEMIMPORT', 'sk': 'imp_1', 'status': 'done', 'title': 'Handbook'},
]
#: Another workspace's memory: never the deployment's, never copied.
OTHER = {'pk': 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9#MEM#company', 'sk': 'MEM#mem_9', 'text': 'another workspace'}


@pytest.fixture(scope='module')
def script():
    yield from migrate_copy_script()


@pytest.fixture
def deployment(script):
    yield from copy_deployment(script, (), tables={TABLE: [*ROWS, OTHER]})


def _memory(dep) -> Any:
    return dep.tables[TABLE]


def _run(script, store, *, apply: bool = True) -> dict[str, Any]:
    return run_copy_step(script, 'memory', store, HOLDER, apply=apply)


def _defaults(dep) -> dict[tuple[str, str], dict[str, Any]]:
    return copies_of(dep, _memory(dep))


def _assert_refused(script, dep, row: dict[str, Any], reason: str, *, apply: bool = True) -> None:
    """``row`` put in the deployment's memory refuses the step with ``reason``, and nothing is written."""
    _memory(dep).put_item(Item=row)
    before = rows_by_key(_memory(dep))
    report = _run(script, dep.store, apply=apply)
    assert (report['status'], report.get('reason'), report.get('family')) == ('refused', reason, 'memory')
    assert rows_by_key(_memory(dep)) == before


def _outside_migration(rows: dict[tuple[str, str], dict[str, Any]]) -> dict[tuple[str, str], dict[str, Any]]:
    return {key: row for key, row in rows.items() if not key[0].startswith('MIGRATION#')}


def test_a_dry_run_counts_the_memory_family_and_writes_nothing(script, deployment):
    before = rows_by_key(_memory(deployment))
    report = _run(script, deployment.store, apply=False)
    assert (report['status'], report['outcome'], report['families']) == ('ready', 'would_copy', {'memory': 5})
    assert rows_by_key(_memory(deployment)) == before


def test_every_memory_row_moves_under_defaults_keys(script, deployment):
    report = _run(script, deployment.store)
    assert (report['status'], report['outcome']) == ('ready', 'copied')
    assert report['families']['memory'] == {'read': 5, 'copied': 5, 'already': 0, 'changed': 0}
    ws = deployment.ws
    copies = _defaults(deployment)
    assert set(copies) == {(f'WS#{ws}#{row["pk"]}', row['sk']) for row in ROWS}
    personal = copies[f'WS#{ws}#MEM#user#sub-ada', 'MEM#mem_2']
    assert (personal['owner_sub'], personal['migrated_from'], MIGRATED_AT in personal) == (
        'sub-ada', {'pk': 'MEM#user#sub-ada', 'sk': 'MEM#mem_2'}, True)
    assert all((row['pk'], row['sk']) in rows_by_key(_memory(deployment)) for row in ROWS)  # nothing deleted, M2's rule


def test_a_memorys_status_partition_moves_with_it_and_its_rank_and_embedding_stay(script, deployment):
    _run(script, deployment.store)
    company = _defaults(deployment)[f'WS#{deployment.ws}#MEM#company', 'MEM#mem_1']
    assert (company['gsi1pk'], company['gsi1sk']) == (f'WS#{deployment.ws}#MEMSTATUS#company#active',
                                                      '2026-12-01T09:00:00+00:00')
    assert bytes(company['embedding'].value) == b'\x00\x01\x02\x03'


def test_a_company_memory_without_a_status_partition_is_copied(script, deployment):
    """Default's hard delete finds a company memory by its partition (shared/memory_partitions.py), so one without a
    status partition is copied as it is."""
    _memory(deployment).put_item(Item={'pk': 'MEM#company', 'sk': 'MEM#mem_x', 'memory_id': 'mem_x'})
    report = _run(script, deployment.store)
    assert (report['status'], report['families']['memory']['copied']) == ('ready', len(ROWS) + 1)
    assert 'gsi1pk' not in _defaults(deployment)[f'WS#{deployment.ws}#MEM#company', 'MEM#mem_x']


def test_another_workspaces_memory_is_never_copied(script, deployment):
    _run(script, deployment.store)
    assert not any(sk == 'MEM#mem_9' for _pk, sk in _defaults(deployment))
    assert (OTHER['pk'], OTHER['sk']) in rows_by_key(_memory(deployment))


@pytest.mark.parametrize('index', ['ASKS', 'MEMSTATUS#personal#active', 'MEMSTATUS#company#lost'],
                         ids=['another-index', 'a-personal-partition', 'an-unknown-status'])
@pytest.mark.parametrize('apply', [True, False])
def test_a_memory_naming_another_index_refuses_the_step(script, deployment, apply, index):
    """A company memory lists only in a company status partition of a known status, as status_partition writes it."""
    row = {'pk': 'MEM#company', 'sk': 'MEM#mem_3', 'gsi1pk': index, 'gsi1sk': 'x'}
    _assert_refused(script, deployment, row, 'unknown_status_index', apply=apply)


@pytest.mark.parametrize('row', [
    {'pk': 'MEM#user#sub-bo', 'sk': 'MEM#mem_4', 'scope': 'personal'},  # no status partition at all
    {'pk': 'MEM#user#sub-bo', 'sk': 'MEM#mem_5', 'gsi1pk': 'MEMSTATUS#company#active', 'gsi1sk': 'x'},
    {'pk': 'MEM#user#sub-bo', 'sk': 'MEM#mem_6', 'gsi1pk': 'MEMSTATUS#personal#lost', 'gsi1sk': 'x'},
], ids=['none', 'the-company-partition', 'an-unknown-status'])
@pytest.mark.parametrize('apply', [True, False])
def test_a_personal_memory_defaults_delete_could_not_find_refuses_the_step(script, deployment, apply, row):
    """Default's hard delete finds a personal memory only through its personal status partition
    (shared/memory_partitions.py): a copy without one would be a person's data it never deletes."""
    _assert_refused(script, deployment, row, 'unlisted_partition', apply=apply)


@pytest.mark.parametrize('row', [
    {'pk': 'MEM#legacy', 'sk': 'MEM#mem_7', 'gsi1pk': 'MEMSTATUS#company#active', 'gsi1sk': 'x'},
    {'pk': 'MEM#legacy', 'sk': 'MEM#mem_8'},
], ids=['a-status-partition', 'none'])
def test_a_memory_in_a_partition_defaults_delete_never_reads_refuses_the_step(script, deployment, row):
    """Default's hard delete reads the company partition and the personal status partitions only: a memory row in any
    other ``MEM#`` partition would be a copy it never deletes."""
    _assert_refused(script, deployment, row, 'unlisted_partition')


@pytest.mark.parametrize('pk', ['MEMEVT#mem_1', 'MEMCURSOR', 'MEMIMPORT'])
def test_a_row_that_is_not_a_memory_in_a_status_partition_refuses_the_step(script, deployment, pk):
    """Only a memory lists in a status partition: an event, a cursor or an import there would show in default's lists."""
    row = {'pk': pk, 'sk': 'zz', 'gsi1pk': 'MEMSTATUS#company#active', 'gsi1sk': 'x'}
    _assert_refused(script, deployment, row, 'unknown_status_index')


def test_a_rerun_writes_nothing(script, deployment):
    _run(script, deployment.store)
    after = rows_by_key(_memory(deployment))
    assert _run(script, deployment.store)['outcome'] == 'copied'  # a finished walk: its checkpoint says done
    # A walk redone from the top (its checkpoint gone) meets each copy at its key: equal, counted as already there.
    deployment.workspaces.delete_item(Key={'pk': f'WS#{deployment.ws}', 'sk': 'MIGRATION#voc-memory#memory'})
    redone = _run(script, deployment.store)
    assert redone['families']['memory'] == {'read': 5, 'copied': 0, 'already': 5, 'changed': 0}
    assert rows_by_key(_memory(deployment)) == after


def test_the_digests_count_every_memory_row_once(script, deployment):
    _run(script, deployment.store)
    records = [row for (_pk, sk), row in rows_by_key(deployment.workspaces).items()
               if sk.startswith('MIGRATION#voc-memory#memory#digests#')]
    assert sum(int(row['count']) for row in records) == len(ROWS)


def test_a_memory_copy_leaves_voc_aggregates_alone(script, deployment):
    before = _outside_migration(rows_by_key(deployment.aggregates))
    _run(script, deployment.store)
    assert _outside_migration(rows_by_key(deployment.aggregates)) == before
