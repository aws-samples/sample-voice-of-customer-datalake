"""jobs/workspace_delete/discard_lock.py and the job's use of it: M4's discard deletes default under the migration
lock page by page, lets it go between pages and at its end, and lets a waiting erasure in first (moto)."""
from __future__ import annotations

from collections.abc import Callable
from datetime import UTC, datetime
from typing import Any

import pytest
from botocore.exceptions import ClientError

from jobs.workspace_delete import discard_lock, handler
from jobs.workspace_delete.sweeps import OutOfTime
from jobs.workspace_delete.test.conftest import (
    OTHER as OTHER_WS,
)
from jobs.workspace_delete.test.conftest import (
    WS,
    Budget,
    World,
    request_job,
    run_to_the_end,
    seed_deployment,
    seed_workspace,
)
from shared import migration_lock, workspace_deletes

HOLDER = workspace_deletes.discard_holder(WS, 'c0ffee')
#: A discard's job row as request_discard writes it: marked, naming its request's holder.
_ROW = {'sk': WS, workspace_deletes.DISCARD_FIELD: True, workspace_deletes.LOCK_HOLDER_FIELD: HOLDER}


def _now() -> datetime:
    return datetime.now(UTC)


def _lock(world: World) -> dict[str, Any]:
    return world.aggregates.get_item(Key=dict(migration_lock.MIGRATION_LOCK_KEY)).get('Item') or {}


def _lock_for(world: World, *, sleep: Callable[[float], None] = lambda _s: None,
              time_left: Callable[[], bool] = lambda: True) -> discard_lock.DiscardLock:
    held = discard_lock.for_job(_ROW, world.aggregates, time_left, _now, sleep)
    assert held is not None
    return held


def _first_page(world: World) -> tuple[str | None, list[float]]:
    """The first page's take: the lock's holder after it, and every wait it slept."""
    sleeps: list[float] = []
    _lock_for(world, sleep=sleeps.append).before_page()
    return migration_lock.holder(world.aggregates, _now()), sleeps


class TestTheLockOfAPage:
    def test_a_page_takes_the_free_lock_and_lets_go_after_it(self, world):
        held = _lock_for(world)
        held.before_page()
        assert migration_lock.holder(world.aggregates, _now()) == HOLDER
        held.after_page()
        assert migration_lock.holder(world.aggregates, _now()) is None

    def test_the_first_page_takes_over_the_requests_own_hold(self, world):
        migration_lock.take(world.aggregates, HOLDER, _now(), mark=False)
        assert _first_page(world) == (HOLDER, [])

    def test_a_lock_another_holds_is_waited_for_then_handed_over_with_nothing_taken(self, world):
        migration_lock.take(world.aggregates, 'erasure-r1', _now())
        sleeps: list[float] = []
        with pytest.raises(OutOfTime):
            _lock_for(world, sleep=sleeps.append).before_page()
        # Between two tries only: no wait after the last one, which hands over at once.
        assert sleeps == [discard_lock.WAIT_SECONDS] * (discard_lock.MAX_TRIES - 1)
        assert _lock(world)['job_id'] == 'erasure-r1'
        # No mark of its own: nothing yields to a discard.
        assert migration_lock.wanted(world.aggregates, _now()) is None

    def test_with_no_time_left_it_hands_over_at_once(self, world):
        sleeps: list[float] = []
        with pytest.raises(OutOfTime):
            _lock_for(world, sleep=sleeps.append, time_left=lambda: False).before_page()
        assert (sleeps, _lock(world)) == ([], {})

    def test_an_erasure_that_wants_the_lock_goes_first_even_past_the_requests_hold(self, world):
        migration_lock.take(world.aggregates, HOLDER, _now(), mark=False)
        with pytest.raises(migration_lock.MigrationLockHeld):
            migration_lock.take(world.aggregates, 'erasure-r1', _now())  # refused: marks the lock wanted
        seen: list[str | None] = []

        def erasure_runs_while_the_page_waits(_seconds: float) -> None:
            seen.append(migration_lock.holder(world.aggregates, _now()))
            if len(seen) == 1:
                migration_lock.take(world.aggregates, 'erasure-r1', _now())
            else:
                migration_lock.release(world.aggregates, 'erasure-r1', _now())

        _lock_for(world, sleep=erasure_runs_while_the_page_waits).before_page()
        # The discard let go first (None), the erasure held it through the next wait, then the page took it.
        assert seen == [None, 'erasure-r1']
        assert migration_lock.holder(world.aggregates, _now()) == HOLDER

    def test_a_migration_steps_mark_is_not_yielded_to(self, world):
        migration_lock.take(world.aggregates, HOLDER, _now(), mark=False)
        with pytest.raises(migration_lock.MigrationLockHeld):
            migration_lock.take(world.aggregates, 'migration-copy-feedback', _now())
        assert _first_page(world) == (HOLDER, [])

    def test_a_release_that_fails_is_logged_never_raised_the_hold_goes_stale(self, world, monkeypatch):
        held = _lock_for(world)
        held.before_page()

        def throttled(*_args, **_kwargs):
            raise ClientError({'Error': {'Code': 'ProvisionedThroughputExceededException'}}, 'UpdateItem')

        monkeypatch.setattr(discard_lock.migration_lock, 'release', throttled)
        held.after_page()
        held.end()
        assert migration_lock.holder(world.aggregates, _now()) == HOLDER  # left held: stale after the hour

    def test_a_delete_that_is_not_a_discard_holds_nothing(self, world):
        assert discard_lock.for_job({'sk': WS}, world.aggregates, lambda: True, _now, lambda _s: None) is None
        assert discard_lock.for_job({**_ROW, workspace_deletes.DISCARD_FIELD: 'yes'}, world.aggregates,
                                    lambda: True, _now, lambda _s: None) is None

    @pytest.mark.parametrize('holder', [None, 'erasure-r1', workspace_deletes.discard_holder(OTHER_WS, 'c0ffee')])
    def test_a_discard_row_naming_no_holder_of_its_own_workspace_holds_nothing(self, world, holder):
        row = {**_ROW, workspace_deletes.LOCK_HOLDER_FIELD: holder}
        assert discard_lock.for_job(row, world.aggregates, lambda: True, _now, lambda _s: None) is None


def _discard(world: World, **fields: Any) -> dict[str, Any]:
    seed_workspace(world, WS, status='deleting')
    seed_deployment(world)
    # As request_discard leaves it: the job marked with its holder, the lock held for it until the first page.
    migration_lock.take(world.aggregates, HOLDER, _now(), mark=False)
    return request_job(world, **{'discard': True, 'lock_holder': HOLDER, **fields})


class TestTheJob:
    def test_a_discard_sweeps_each_page_under_the_lock_and_lets_go_of_it_at_the_end(self, world, monkeypatch):
        holders: list[str | None] = []
        real = handler.Context.count

        def count(ctx, name, n=1):
            if name in handler.SWEEP_NAMES:  # a sweep page's deletes (not the inventory's, after the sweeps)
                holders.append(migration_lock.holder(world.aggregates, _now()))
            return real(ctx, name, n)

        monkeypatch.setattr(handler.Context, 'count', count)
        outcomes = run_to_the_end(world, _discard(world), limit=400)

        assert outcomes[-1]['status'] == 'completed'
        assert len(holders) >= len(handler.SWEEP_NAMES)
        assert set(holders) == {HOLDER}
        assert _lock(world).get('released_at')
        assert migration_lock.holder(world.aggregates, _now()) is None

    def test_a_delete_that_is_not_a_discard_never_touches_the_lock(self, world):
        seed_workspace(world, WS, status='deleting')
        seed_deployment(world)
        assert run_to_the_end(world, request_job(world), limit=400)[-1]['status'] == 'completed'
        assert _lock(world) == {}

    def test_a_discard_that_fails_lets_go_of_the_lock(self, world):
        event = _discard(world)
        world.workspaces.update_item(Key={'pk': f'WS#{WS}', 'sk': 'META'}, UpdateExpression='SET #s = :a',
                                     ExpressionAttributeNames={'#s': 'status'},
                                     ExpressionAttributeValues={':a': 'active'})
        assert run_to_the_end(world, event)[-1]['status'] == 'failed'
        assert migration_lock.holder(world.aggregates, _now()) is None

    def test_a_discard_whose_lock_an_erasure_holds_waits_on_the_injected_clock_then_hands_over(self, world,
                                                                                               monkeypatch):
        def real_clock(_seconds: float) -> None:
            raise AssertionError('a wait on the real clock: the job must sleep on the clock it is given')

        # A wait on the real clock fails at once, never hangs the suite (the fence is past: no sleep of its own).
        monkeypatch.setattr(handler.time, 'sleep', real_clock)
        event = _discard(world)
        migration_lock.release(world.aggregates, HOLDER, _now())
        migration_lock.take(world.aggregates, 'erasure-r1', _now())
        before = world.feedback.scan()['Items']
        sleeps: list[float] = []

        outcome = handler.handle_event(event, Budget(), sleep=sleeps.append)

        assert outcome['status'] == 'continued'
        assert sleeps == [discard_lock.WAIT_SECONDS] * (discard_lock.MAX_TRIES - 1)
        assert world.feedback.scan()['Items'] == before
        assert migration_lock.holder(world.aggregates, _now()) == 'erasure-r1'

    def test_a_discard_whose_row_names_no_holder_fails_before_any_sweep(self, world):
        event = _discard(world, lock_holder=None)
        before = world.feedback.scan()['Items']
        outcomes = run_to_the_end(world, event)
        job = world.workspaces.get_item(Key={'pk': 'WSDELETE', 'sk': WS})['Item']
        assert (outcomes[-1]['status'], job['error']) == ('failed', discard_lock.NO_HOLDER)
        assert world.feedback.scan()['Items'] == before

    def test_a_page_that_raises_still_lets_go_of_the_lock(self, world, monkeypatch):
        event = _discard(world)

        def broken(_ctx, _name, _n=1):
            assert migration_lock.holder(world.aggregates, _now()) == HOLDER
            raise RuntimeError('a page fails')

        monkeypatch.setattr(handler.Context, 'count', broken)
        monkeypatch.setattr(handler.DeleteRun, '_end_discard', lambda _self: None)  # only the page's own release
        assert run_to_the_end(world, event)[-1]['status'] == 'failed'
        assert migration_lock.holder(world.aggregates, _now()) is None
