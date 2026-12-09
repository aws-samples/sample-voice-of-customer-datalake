"""``scripts/workspaces/migrate_copy.py``'s walks read default's ``META`` again under each page's hold (7.503.00):
the lock is released between pages, so a default opened or deleted between two of them stops the row walk, the object
walk and M3's delta-gone walks (its judge and its apply) by name (``default_not_migrating``) before that page reads
or writes anything, the last checkpoint kept, as the plugins' and credentials' one hold always did. In the row and
object walks a NotFoundError of anything else in a page is never read as it. Against moto (DynamoDB, KMS and S3)."""
from __future__ import annotations

import dataclasses
from collections.abc import Callable, Iterator
from types import SimpleNamespace
from typing import Any

import pytest

from shared.exceptions import NotFoundError
from shared.test.migrate_scripts import (
    RAW_BUCKET,
    READY_DRY_RUN,
    copies_of,
    copy_deployment,
    migrate_copy_script,
    one_row_a_page,
    rows_by_key,
    run_copy_step,
)

HOLDER = 'migration-m2-pg1234'
FREEZE = 'frz-1'
ASKS = [{'pk': f'ASK#ask_{n:016x}', 'sk': 'META', 'ask_id': f'ask_{n:016x}', 'subject': 'How did it go?',
         'status': 'sent', 'created_at': '2026-12-01T09:00:00+00:00', 'gsi1pk': 'ASKS',
         'gsi1sk': f'2026-12-01T09:00:00+00:00#ask_{n:016x}'} for n in range(3)]
OBJECTS = ('raw/web/2026/01/01/f1/0123456789abcdef.json', 'raw/web/2026/01/01/f1/0123456789abcdf0.json')
#: Every copy table the delta-gone step walks but voc-aggregates (copy_deployment's own).
WALKED = ('voc-feedback', 'voc-memory', 'voc-conversations', 'voc-watermarks', 'voc-projects', 'voc-agents',
          'voc-radar', 'voc-feature-requests')


@pytest.fixture(scope='module')
def script():
    yield from migrate_copy_script()


@pytest.fixture
def deployment(script) -> Iterator[SimpleNamespace]:
    """Default and three asks in voc-participants, every table delta-gone walks, and two ``raw/`` objects."""
    seeded: dict[str, list[dict[str, Any]]] = {name: [] for name in WALKED}
    seeded['voc-participants'] = ASKS
    for found in copy_deployment(script, (), tables=seeded, raw_bucket=True):
        for key in OBJECTS:
            found.s3.put_object(Bucket=RAW_BUCKET, Key=key, Body=b'{"review": "late again"}')
        found.participants = found.tables['voc-participants']
        yield found


def _opened(world: SimpleNamespace) -> None:
    world.workspaces.update_item(Key={'pk': f'WS#{world.ws}', 'sk': 'META'}, UpdateExpression='SET #s = :a',
                                 ExpressionAttributeNames={'#s': 'status'}, ExpressionAttributeValues={':a': 'active'})


def _deleted(world: SimpleNamespace) -> None:
    world.workspaces.delete_item(Key={'pk': f'WS#{world.ws}', 'sk': 'META'})


def _at_take(store: Any, world: SimpleNamespace, take: int, happen: Callable[[SimpleNamespace], None]) -> Any:
    """``store`` whose ``take``-th take of the lock (counted from 1) has ``happen`` done to default just after it."""
    taken: list[str] = []

    def take_lock(holder: str) -> None:
        store.take_lock(holder)
        taken.append(holder)
        if len(taken) == take:
            happen(world)

    return dataclasses.replace(store, take_lock=take_lock)


def _row_store(world: SimpleNamespace) -> Any:
    return dataclasses.replace(world.store, scan_page=one_row_a_page(world.store.scan_page))


# ── the row walk ────────────────────────────────────────────────────────────


@pytest.mark.parametrize('happen', [_opened, _deleted], ids=['opened', 'deleted'])
def test_a_row_walk_stops_on_the_page_after_default_left_migrating_writing_nothing_more(script, deployment, happen):
    store = _at_take(_row_store(deployment), deployment, 2, happen)

    report = run_copy_step(script, 'participant-asks', store, HOLDER)

    assert (report['status'], report.get('reason'), report['pages']) == ('refused', 'default_not_migrating', 1)
    asks = [pk for pk, _sk in copies_of(deployment, deployment.participants) if '#ASK#' in pk]
    assert asks == [f'WS#{deployment.ws}#{ASKS[0]["pk"]}']  # the first page's ask, not the second


def test_a_row_walk_keeps_the_checkpoint_of_its_last_page(script, deployment):
    store = _at_take(_row_store(deployment), deployment, 2, _opened)
    run_copy_step(script, 'participant-asks', store, HOLDER)

    standing = {key: row for key, row in rows_by_key(deployment.workspaces).items()
                if key[1].startswith('MIGRATION#voc-participants#participant-asks') and '#digests#' not in key[1]}
    (row,) = standing.values()
    assert (int(row['pages']), bool(row.get('done'))) == (1, False)


def test_a_missing_item_in_a_page_is_never_read_as_default_not_migrating(script, deployment):
    def missing(_table: str, _cursor: Any) -> Any:
        raise NotFoundError('gone')

    with pytest.raises(NotFoundError) as raised:
        run_copy_step(script, 'participant-asks', dataclasses.replace(deployment.store, scan_page=missing), HOLDER)
    assert (str(raised.value), isinstance(raised.value, script.DefaultNotMigrating)) == ('gone', False)


def test_the_stop_is_a_not_found_error_so_a_one_hold_step_names_it_as_before(script):
    assert issubclass(script.DefaultNotMigrating, NotFoundError)


# ── the object walk ─────────────────────────────────────────────────────────


def _object_store(script, world: SimpleNamespace) -> Any:
    return dataclasses.replace(world.store, object_page=lambda prefix, after: script.objects.listing_page(
        world.s3, RAW_BUCKET, prefix, after, limit=1))


def _copied_objects(world: SimpleNamespace) -> list[str]:
    listed = world.s3.list_objects_v2(Bucket=RAW_BUCKET, Prefix=f'ws/{world.ws}/')
    return [entry['Key'] for entry in listed.get('Contents', [])]


@pytest.mark.parametrize('happen', [_opened, _deleted], ids=['opened', 'deleted'])
def test_an_object_walk_stops_on_the_page_after_default_left_migrating_writing_nothing_more(script, deployment,
                                                                                             happen):
    store = _at_take(_object_store(script, deployment), deployment, 2, happen)

    report = run_copy_step(script, 'objects', store, HOLDER)

    assert (report['status'], report.get('reason'), report['pages']) == ('refused', 'default_not_migrating', 1)
    assert _copied_objects(deployment) == [f'ws/{deployment.ws}/{OBJECTS[0]}']
    standing = deployment.workspaces.get_item(
        Key=script.copier.checkpoint_key(deployment.ws, script.RAW_PLAN.store_name, 'objects'))['Item']
    assert (int(standing['pages']), bool(standing.get('done'))) == (1, False)


def test_a_missing_object_listing_is_never_read_as_default_not_migrating(script, deployment):
    def missing(_prefix: str, _after: Any) -> Any:
        raise NotFoundError('gone')

    with pytest.raises(NotFoundError) as raised:
        run_copy_step(script, 'objects', dataclasses.replace(deployment.store, object_page=missing), HOLDER)
    assert (str(raised.value), isinstance(raised.value, script.DefaultNotMigrating)) == ('gone', False)


# ── M3's delta-gone walk ────────────────────────────────────────────────────


def _delta_gone(script, store: Any) -> dict[str, Any]:
    return script.STEP_RUNS['delta-gone'](dataclasses.replace(store, delta=FREEZE), lambda: READY_DRY_RUN, apply=True,
                                          holder=HOLDER, now=script.m1.utc_now)


@pytest.mark.parametrize('happen', [_opened, _deleted], ids=['opened', 'deleted'])
def test_the_delta_gone_walk_stops_on_the_page_after_default_left_migrating_deleting_nothing(script, deployment,
                                                                                             happen):
    assert run_copy_step(script, 'participant-asks', deployment.store, HOLDER)['status'] == 'ready'
    for ask in ASKS:  # each ask deleted in the deployment since M2: its copy is the walk's to delete
        deployment.participants.delete_item(Key={'pk': ask['pk'], 'sk': ask['sk']})
    copied = copies_of(deployment, deployment.participants)
    store = _at_take(deployment.store, deployment, 2, happen)

    report = _delta_gone(script, store)

    assert (report['status'], report.get('reason'), report['pages']) == ('refused', 'default_not_migrating', 1)
    assert copies_of(deployment, deployment.participants) == copied


@pytest.mark.parametrize('happen', [_opened, _deleted], ids=['opened', 'deleted'])
def test_the_delta_gone_apply_stops_on_its_first_page_after_default_left_migrating_deleting_nothing(script, deployment,
                                                                                                    happen):
    """Default changed once the judge walk ended (one page a deployed table), at the apply walk's first take."""
    assert run_copy_step(script, 'participant-asks', deployment.store, HOLDER)['status'] == 'ready'
    for ask in ASKS:
        deployment.participants.delete_item(Key={'pk': ask['pk'], 'sk': ask['sk']})
    copied = copies_of(deployment, deployment.participants)
    tables = [table for table in script.gone_tables() if deployment.store.has_table(table)]
    store = _at_take(deployment.store, deployment, len(tables) + 1, happen)

    report = _delta_gone(script, store)

    assert (report['status'], report.get('reason')) == ('refused', 'default_not_migrating')
    assert copies_of(deployment, deployment.participants) == copied
    walks = {walk: [deployment.workspaces.get_item(Key=script.copier.checkpoint_key(
        deployment.ws, table, script.copier.walk_step(walk, FREEZE))).get('Item') for table in tables]
        for walk in (script.DELTA_GONE, script.DELTA_GONE_APPLY)}
    assert all(row is not None and row.get('done') for row in walks[script.DELTA_GONE])  # the judge walk ended
    assert walks[script.DELTA_GONE_APPLY] == [None] * len(tables)  # the apply wrote not even its first checkpoint
