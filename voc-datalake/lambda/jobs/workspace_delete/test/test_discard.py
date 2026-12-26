"""jobs/workspace_delete/discard_lock.py and the job's use of it: M4's discard deletes default under the migration
lock page by page, lets it go between pages and at its end, and lets a waiting erasure in first (moto)."""
from __future__ import annotations

import json
from collections.abc import Callable
from datetime import UTC, datetime
from typing import Any

import pytest
from botocore.exceptions import ClientError

from jobs.retention import copies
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
from shared.retention import STORE_FEEDBACK
from shared.test.test_workspace_delete_needs_operator import metric_lines
from shared.ws_repo import scope_from_message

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


def _failed_run(world: World, event: dict[str, Any]) -> list[dict[str, Any]]:
    """The job run to its end with default reading ``active`` again (no longer ``deleting``): it fails at once."""
    world.workspaces.update_item(Key={'pk': f'WS#{WS}', 'sk': 'META'}, UpdateExpression='SET #s = :a',
                                 ExpressionAttributeNames={'#s': 'status'}, ExpressionAttributeValues={':a': 'active'})
    return run_to_the_end(world, event)


class TestTheJob:
    @pytest.fixture(autouse=True)
    def _no_wait_on_the_real_clock(self, monkeypatch):
        """A job that waits for the lock on the real clock fails its test at once, never hangs it (the fence is past
        in every job here, so the job sleeps on its own only for the lock)."""
        def real_clock(_seconds: float) -> None:
            raise AssertionError('a wait on the real clock: the job must sleep on the clock it is given')

        monkeypatch.setattr(handler.time, 'sleep', real_clock)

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

    @pytest.mark.parametrize(('discard', 'named', 'released'), [
        (True, WS, True),            # the discard's default: released, so a later M2 can make a new default
        (True, OTHER_WS, False),     # a guard naming another workspace: left as it is
        (False, WS, False),          # a route's delete of a workspace slugged default (past the cut-over): marked
    ], ids=['discard', 'another-workspaces-guard', 'route-delete'])
    def test_the_default_slugs_guard_is_released_by_a_discard_alone(self, world, discard, named, released):
        guard = {'pk': 'SLUG#default', 'sk': 'META'}
        world.workspaces.put_item(Item={**guard, 'workspace_id': named, 'created_at': '2026-11-01T00:00:00+00:00'})
        if discard:
            event = _discard(world, slug='default')
        else:
            seed_workspace(world, WS, status='deleting')
            seed_deployment(world)
            event = request_job(world, slug='default')

        assert run_to_the_end(world, event, limit=400)[-1]['status'] == 'completed'
        left = world.workspaces.get_item(Key=guard).get('Item')
        if released:
            assert left is None
        else:
            assert left is not None
            assert left['workspace_id'] == named
            assert ('deleted_at' in left) == (named == WS)

    def test_a_discards_tombstones_are_voc_retentions_own_d4_record(self, world):
        """The owner's condition for the hard delete's route (TENETS.md D1, 2026-12-09): each deleted item's tombstone
        is the record voc-retention writes for it (jobs/retention/copies.py ``tombstone_record``): its key, its fields,
        the request's basis; only its ``mode`` and ``run_id`` name the delete rather than an erasure run."""
        assert run_to_the_end(world, _discard(world), limit=400)[-1]['status'] == 'completed'
        tombstones = [row for row in world.aggregates.scan()['Items']
                      if str(row['pk']).startswith('AUDIT#tombstone#') and row.get('store') == STORE_FEEDBACK]
        assert tombstones
        job = world.workspaces.get_item(Key={'pk': 'WSDELETE', 'sk': WS})['Item']
        for tombstone in tombstones:
            item_id = str(tombstone['feedback_id'])
            retentions = {**copies.tombstone_record(
                {'mode': 'erase', 'run_id': 'r1', 'legal_basis': job['legal_basis']}, str(tombstone['source']),
                item_id, STORE_FEEDBACK, '2026-12-09T00:00:00+00:00', scope_from_message({'workspace_id': WS})),
                'feedback_id': item_id}
            assert set(tombstone) == set(retentions)
            assert (tombstone['pk'], tombstone['sk']) == (retentions['pk'], retentions['sk'])
            assert (tombstone['legal_basis'], tombstone['workspace_id']) == (job['legal_basis'], WS)
            assert (tombstone['mode'], tombstone['run_id']) == ('workspace_delete', f'delete-{WS}')

    def test_a_delete_that_is_not_a_discard_never_touches_the_lock(self, world):
        seed_workspace(world, WS, status='deleting')
        seed_deployment(world)
        assert run_to_the_end(world, request_job(world), limit=400)[-1]['status'] == 'completed'
        assert _lock(world) == {}

    def test_a_discard_that_fails_lets_go_of_the_lock(self, world):
        assert _failed_run(world, _discard(world))[-1]['status'] == 'failed'
        assert migration_lock.holder(world.aggregates, _now()) is None

    @pytest.mark.parametrize(('resumes', 'alarmed'), [(workspace_deletes.MAX_RESUMES, True),
                                                      (workspace_deletes.MAX_RESUMES - 1, False)],
                             ids=['no-resume-left', 'a-resume-left'])
    def test_a_discard_that_fails_with_no_resume_left_says_it_needs_an_operator(self, world, capsys, resumes,
                                                                               alarmed):
        """The owner's decision (2026-12-09): an alarm (shared/ops_alerts.py) on the metric line the job prints."""
        assert _failed_run(world, _discard(world, resumes=resumes))[-1]['status'] == 'failed'
        lines = metric_lines(capsys.readouterr().out)
        assert len(lines) == int(alarmed)
        if alarmed:
            [metric] = lines[0]['_aws']['CloudWatchMetrics']
            assert (metric['Namespace'], metric['Dimensions'], lines[0]['service']) == (
                'VoC', [['Deployment', 'service']], workspace_deletes.WORKSPACE_DELETE_SERVICE)
            assert WS not in json.dumps(lines[0])  # the workspace is in the log line, never a metric dimension

    def test_a_discard_whose_lock_an_erasure_holds_waits_on_the_injected_clock_then_hands_over(self, world):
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
