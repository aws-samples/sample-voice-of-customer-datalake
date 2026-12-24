"""A copy step's row page renews its hold before its first item write and again before its checkpoint, whether or not
it copied an object inline, and before any other write once its pace has passed (7.521.00, a correctness
fix found in 7.503.00's review). The migration lock frees itself once stale, an hour after
its last renewal, and another holder may then take it. A page that ran past that window (a slow scan, a throttled
guard read) found the takeover only when it had copied an object inline, so a plain page went on to write its items
and its checkpoint while another holder, an erasure among them, held the lock. Now the renewal finds the hold lost
and the page stops refused ``migration_lock``, writing nothing more, its checkpoint left where it was. Against moto
(DynamoDB and KMS), the lock taken over for real in voc-aggregates."""
from __future__ import annotations

import dataclasses
from datetime import timedelta
from types import SimpleNamespace
from typing import Any, Final

import pytest

from shared import migration_lock
from shared.test.migrate_scripts import (
    copies_of,
    copy_deployment,
    migrate_copy_script,
    one_row_a_page,
    rows_by_key,
    run_copy_step,
)

HOLDER: Final = 'migration-m2-rnw123'
OTHER: Final = 'migration-m2-other1'
ASKS: Final = [{'pk': f'ASK#ask_{n:016x}', 'sk': 'META', 'ask_id': f'ask_{n:016x}', 'subject': 'How did it go?',
                'status': 'sent', 'created_at': '2026-12-01T09:00:00+00:00', 'gsi1pk': 'ASKS',
                'gsi1sk': f'2026-12-01T09:00:00+00:00#ask_{n:016x}'} for n in range(2)]


@pytest.fixture(scope='module')
def script():
    yield from migrate_copy_script()


@pytest.fixture
def deployment(script):
    for found in copy_deployment(script, (), tables={'voc-participants': ASKS}):
        found.participants = found.tables['voc-participants']
        yield found


def _taken_over(script, world: SimpleNamespace) -> None:
    """Another holder takes the lock as it may once this run's hold is stale: past the hour since its last renewal."""
    migration_lock.take(world.aggregates, OTHER, script.m1.utc_now() + timedelta(hours=2), mark=False)


def _asks_copied(world: SimpleNamespace) -> list[str]:
    return [pk for pk, _sk in copies_of(world, world.participants) if '#ASK#' in pk]


def _checkpoints(world: SimpleNamespace) -> list[dict[str, Any]]:
    return [row for (pk, sk), row in rows_by_key(world.workspaces).items()
            if sk.startswith('MIGRATION#voc-participants#participant-asks') and '#digests#' not in sk]


def test_a_plain_page_run_past_the_stale_window_writes_nothing_once_its_hold_is_taken(script, deployment):
    """The takeover happens while the page reads its rows; no object is copied inline on this page."""
    scan = one_row_a_page(deployment.store.scan_page)

    def slow_scan(table: str, cursor: Any) -> Any:
        page = scan(table, cursor)
        _taken_over(script, deployment)
        return page

    report = run_copy_step(script, 'participant-asks', dataclasses.replace(deployment.store, scan_page=slow_scan),
                           HOLDER)

    assert (report['status'], report.get('reason'), report['pages']) == ('refused', 'migration_lock', 0)
    assert _asks_copied(deployment) == []
    assert _checkpoints(deployment) == []
    assert migration_lock.holder(deployment.aggregates, script.m1.utc_now()) == OTHER  # its lock, untouched


def _taken_over_after_the_first_put(script, deployment, first: Any = lambda: None) -> tuple[Any, list[str]]:
    """A ``put_copy`` that puts as the store does and, after its first put, runs ``first`` and then lets another
    holder take the lock; and the partitions it put, in order."""
    store = deployment.store
    puts: list[str] = []

    def put_copy(table: str, item: Any) -> bool:
        written = store.put_copy(table, item)
        puts.append(str(item['pk']))
        if len(puts) == 1:
            first()
            _taken_over(script, deployment)
        return written

    return put_copy, puts


def test_a_hold_taken_while_the_page_writes_still_puts_its_item_and_leaves_its_checkpoint_unwritten(script, deployment):
    """The takeover happens after the page's first put (its listing row), at the page's usual pace (no paced
    renewal due): the page's item is still put, under a hold another holder now has (no renewal stands between two
    puts of one page: the copy is the migration's own and a rerun finds it equal), and the page stops at the renewal
    before its checkpoint, which stays unwritten."""
    store = deployment.store
    put_copy, puts = _taken_over_after_the_first_put(script, deployment)

    report = run_copy_step(script, 'participant-asks', dataclasses.replace(
        store, scan_page=one_row_a_page(store.scan_page), put_copy=put_copy), HOLDER)

    assert (report['status'], report.get('reason'), report['pages']) == ('refused', 'migration_lock', 0)
    assert [pk.rsplit('#', 1)[-1] for pk in puts] == ['PARTICIPANTS', 'ask_0000000000000000']  # after it too
    assert _checkpoints(deployment) == []


def test_a_page_whose_hold_holds_renews_it_and_copies_as_before(script, deployment):
    renewals: list[str] = []
    store = deployment.store

    def renew(holder: str) -> bool:
        renewals.append(holder)
        return store.renew_lock(holder)

    report = run_copy_step(script, 'participant-asks', dataclasses.replace(
        store, scan_page=one_row_a_page(store.scan_page), renew_lock=renew), HOLDER)

    assert (report['status'], report.get('outcome'), report['pages']) == ('ready', 'copied', 2)
    assert len(_asks_copied(deployment)) == 2
    assert renewals == [HOLDER] * 4  # before each page's items and before its checkpoint; no paced one at this pace


def test_a_page_that_stalls_between_two_writes_stops_at_the_next_once_its_hold_is_taken(script, deployment):
    """One page of both asks (listed first, then copied): the run stalls past the hour after its first put and
    another holder takes the lock meanwhile. The next write is past the pace since the last renewal, so it renews
    first, finds the hold lost and is never made."""
    store = deployment.store
    stalled: list[timedelta] = []

    def clock() -> Any:
        return script.m1.utc_now() + sum(stalled, timedelta())

    put_copy, puts = _taken_over_after_the_first_put(script, deployment,
                                                     first=lambda: stalled.append(timedelta(hours=2)))

    report = run_copy_step(script, 'participant-asks', dataclasses.replace(store, put_copy=put_copy), HOLDER,
                           now=clock)

    assert (report['status'], report.get('reason'), report['pages']) == ('refused', 'migration_lock', 0)
    assert len(puts) == 1  # the stall's next write renewed first and was never made
    assert _asks_copied(deployment) == []
    assert _checkpoints(deployment) == []


def test_the_pace_renews_only_once_it_has_passed(script, deployment):
    """``_paced_writes``: no renewal before a write within the pace, one at it, and the write made after it."""
    at = [script.m1.utc_now()]
    renewed = [at[0]]
    calls: list[str] = []

    def renew() -> None:
        calls.append('renew')
        renewed[:] = [at[0]]

    store = dataclasses.replace(deployment.store, put_copy=lambda _table, _item: calls.append('put') or True)
    writes = script._paced_writes(store, lambda: at[0], renewed, renew)
    writes.put_copy('t', {})
    at[0] += script.PAGE_RENEW_PACE - timedelta(seconds=1)
    writes.put_copy('t', {})
    at[0] += timedelta(seconds=1)
    writes.put_copy('t', {})
    writes.put_copy('t', {})
    assert calls == ['put', 'put', 'renew', 'put', 'put']
