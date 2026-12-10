"""``scripts/workspaces/migrate_rollback.py``: M4's rollback of a held cut-over (docs/multi-workspace.md, "Rollback, the
30 days, the cleanup and the discard"). Its checks (a mark M3 wrote naming the guard's default, M3's freeze, step 7
not begun; a hold's end past is no refusal), its order under its own hold of the lock (the comparison, the routes
undone, the mark cleared with default put back, the saved links dropped, the wait, the freeze lifted, the hold's alarm
deleted), each stop ending it with the freeze kept, and a rerun that finishes a rollback whose mark is already gone.
The cut-over's store is test_migrate_cutover_script.py's fake; the undo (migration_unroute.py, its own tests) and the
saved links' drop are stubbed, each call logged. The unmark transaction is checked against moto."""
from __future__ import annotations

from collections.abc import Iterator
from dataclasses import replace
from datetime import timedelta
from types import ModuleType, SimpleNamespace
from typing import Any

import boto3
import pytest
from moto import mock_aws

from shared.migration_freeze import FREEZE_KEY
from shared.migration_mark import MARK_KEY, MIGRATED_TO
from shared.test.migrate_scripts import LOADED_BY_MIGRATE_COPY, loaded_script
from shared.test.moto_tables import create_pk_sk_table
from shared.test.repo_paths import repo_root
from shared.test.test_migrate_cutover_run import _m2_store
from shared.test.test_migrate_cutover_script import FREEZE_ROW, HOLDER, NOW, OURS, FakeStore

FREEZE_HOLDER = str(FREEZE_ROW['holder'])
MARK_HOLDER = 'migration-m3-marker'
UNTIL = (NOW + timedelta(minutes=30)).isoformat()
MARKED = {**MARK_KEY, MIGRATED_TO: OURS, 'holder': MARK_HOLDER}
ACTIVE_META = {'status': 'active', 'created_by': 'migration'}
ROUTES = {'tokens': {'read': 2, 'unrouted': 1}}


@pytest.fixture(scope='module')
def script() -> Iterator[ModuleType]:
    yield from loaded_script('migrate_rollback', repo_root() / 'scripts' / 'workspaces' / 'migrate_rollback.py',
                             (*LOADED_BY_MIGRATE_COPY, 'migrate_cutover', 'migrate_rollback', 'migration_unroute',
                              'migration_routes'))


class Rollback:
    """A held cut-over's world: the fake store (the mark, M3's freeze with the hold's end, default ``active``), the
    stubs' answers (``answers``: by step, else ready) and one log of every step in order."""

    def __init__(self, script: ModuleType, monkeypatch: pytest.MonkeyPatch, *, mark: Any = MARKED,
                 freeze: Any = None, meta: Any = None, **answers: Any) -> None:
        self.script, self.answers, self.log = script, answers, []
        frozen = {**FREEZE_ROW, 'hold_until': UNTIL} if freeze is None else freeze
        self.fake = FakeStore(mark=mark, freeze=frozen, meta=ACTIVE_META if meta is None else meta)
        monkeypatch.setattr(script.unrouting, 'unroute', self._unroute)
        monkeypatch.setattr(script.routes, 'drop_saved_links', self._drop)

    def _unroute(self, _store: Any, ws: str, key: bytes, *, apply: bool, guard: Any = None,
                 max_pages: int = 100, now: Any = None) -> dict[str, Any]:
        assert (ws, key, max_pages) == (OURS, b'key-of-' + OURS.encode(), 100)
        assert now is not None
        assert now() == NOW.timestamp()  # the run's own clock, never the wall clock
        self.log.append(f'unroute:{"apply" if apply else "check"}')
        assert (guard is not None) == apply   # the writes renew the run's hold; the dry run holds none
        return self.answers.get('unroute', {'status': 'ready', 'routes': ROUTES})

    def _drop(self, _store: Any, ws: str, *, apply: bool, guard: Any = None, max_pages: int = 100) -> dict[str, Any]:
        assert (ws, apply, guard is not None, max_pages) == (OURS, True, True, 100)
        self.log.append('drop-saved-links')
        return self.answers.get('drop', {'status': 'ready', 'dropped': 1})

    def _compare(self, _held: Any, holder: str) -> dict[str, Any]:
        self.log.append(f'compare:{holder}')
        return self.answers.get('compare', {'status': 'ready'})

    def _unmark(self, default: str, mark_holder: str, freeze_holder: str, holder: str) -> str | None:
        self.log.append('unmark')
        assert (default, mark_holder, freeze_holder, holder) == (OURS, MARK_HOLDER, FREEZE_HOLDER, HOLDER)
        return self.answers.get('unmark')

    def run(self, *, apply: bool = True) -> dict[str, Any]:
        steps = self.script.RollbackSteps(unroute_store=SimpleNamespace(routes=None),
                                          key=lambda ws: b'key-of-' + ws.encode(),
                                          compare=self._compare, unmark=self._unmark)
        store = replace(self.fake.store(self.script.cutover),
                        delete_hold_schedule=lambda holder: (self.log.append(f'alarm:{holder}'),
                                                             self.answers.get('alarm', True))[1])
        return self.script.rollback_step(store, _m2_store(self.script.cutover, []), apply=apply, holder=HOLDER,
                                         now=lambda: NOW, steps=steps)


def _calls(world: Rollback, kind: str) -> list[tuple[Any, ...]]:
    return [call for call in world.fake.calls if call[0] == kind]


def test_a_rollback_undoes_unmarks_drops_waits_lifts_and_deletes_the_alarm_in_that_order(script, monkeypatch):
    world = Rollback(script, monkeypatch)
    report = world.run()
    assert (report['status'], report['outcome'], report['workspace_id']) == ('ready', 'rolled_back', OURS), report
    assert world.log == [f'compare:{HOLDER}', 'unroute:apply', 'unmark', 'drop-saved-links', f'alarm:{FREEZE_HOLDER}']
    assert (report['routes'], report['saved_links_dropped'], report['freeze_lifted']) == (ROUTES, 1, True)
    # the wait: the longest timeout (900 s) plus twice a reader's cache, in parts of at most five minutes
    assert [call[1] for call in _calls(world, 'sleep')] == [300, 300, 300, 60]
    assert _calls(world, 'delete_freeze') == [('delete_freeze', 'migration-m3-')]
    assert ('take', HOLDER) in world.fake.calls
    assert ('release', HOLDER) in world.fake.calls


def test_the_freeze_is_lifted_only_after_the_wait(script, monkeypatch):
    world = Rollback(script, monkeypatch)
    world.run()
    kinds = [call[0] for call in world.fake.calls if call[0] in ('sleep', 'delete_freeze')]
    assert kinds == ['sleep'] * 4 + ['delete_freeze']


def test_a_dry_run_checks_the_undo_and_writes_nothing(script, monkeypatch):
    world = Rollback(script, monkeypatch)
    report = world.run(apply=False)
    assert (report['status'], report['outcome'], report['routes']) == ('ready', 'would_roll_back', ROUTES)
    assert (report['hold_until'], report['freeze_holder']) == (UNTIL, FREEZE_HOLDER)
    assert world.log == ['unroute:check']
    assert world.fake.writes() == []


def test_a_hold_past_its_end_is_rolled_back(script, monkeypatch):
    """The rollback is the way back past the hold's end (resume refuses it there)."""
    past = {**FREEZE_ROW, 'hold_until': (NOW - timedelta(hours=1)).isoformat()}
    assert Rollback(script, monkeypatch, freeze=past).run()['outcome'] == 'rolled_back'


def test_a_run_that_stopped_after_its_mark_with_no_hold_is_rolled_back_too(script, monkeypatch):
    assert Rollback(script, monkeypatch, freeze=dict(FREEZE_ROW)).run()['outcome'] == 'rolled_back'


def _refused(world: Rollback) -> str:
    report = world.run()
    assert report['status'] == 'refused', report
    assert world.log == []   # nothing run
    assert _calls(world, 'delete_freeze') == []
    return str(report['reason'])


def test_no_mark_and_no_finished_unmark_is_refused(script, monkeypatch):
    assert _refused(Rollback(script, monkeypatch, mark=None)) == 'not_marked'


def test_a_mark_naming_another_workspace_is_refused(script, monkeypatch):
    other = {**MARKED, MIGRATED_TO: 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9'}
    assert _refused(Rollback(script, monkeypatch, mark=other)) == 'mark_not_default'


def test_a_mark_m3_did_not_write_is_refused(script, monkeypatch):
    assert _refused(Rollback(script, monkeypatch, mark={**MARKED, 'holder': 'someone-else'})) == 'mark_foreign'


def test_no_freeze_is_refused(script, monkeypatch):
    world = Rollback(script, monkeypatch)
    world.fake.freeze = None
    assert _refused(world) == 'not_frozen'


def test_a_freeze_m3_did_not_write_is_refused(script, monkeypatch):
    foreign = {**FREEZE_ROW, 'holder': 'someone-else'}
    assert _refused(Rollback(script, monkeypatch, freeze=foreign)) == 'freeze_foreign'


def test_a_begun_step_7_is_refused_forward_only(script, monkeypatch):
    begun = {**FREEZE_ROW, 'hold_until': UNTIL, 'opening_begun_at': NOW.isoformat()}
    assert _refused(Rollback(script, monkeypatch, freeze=begun)) == 'opening_begun'


def _stopped(world: Rollback, reason: str, log: list[str]) -> dict[str, Any]:
    report = world.run()
    assert (report['status'], report['reason']) == ('refused', reason), report
    assert world.log == log
    assert _calls(world, 'delete_freeze') == []   # the freeze kept: rerun the rollback
    return report


def test_a_comparison_that_is_not_ready_undoes_nothing(script, monkeypatch):
    world = Rollback(script, monkeypatch, compare={'status': 'refused', 'reason': 'default_differs'})
    report = _stopped(world, 'compare_refused', [f'compare:{HOLDER}'])
    assert report['compare_reason'] == 'default_differs'


def test_an_undo_that_stops_leaves_the_mark(script, monkeypatch):
    stopped = {'status': 'stopped', 'reason': 'link_copy_changed', 'stopped_at': 'review-links', 'routes': {}}
    report = _stopped(Rollback(script, monkeypatch, unroute=stopped), 'unroute_stopped',
                      [f'compare:{HOLDER}', 'unroute:apply'])
    assert (report['unroute_reason'], report['unroute_step']) == ('link_copy_changed', 'review-links')


def test_an_unmark_refused_drops_nothing_and_lifts_nothing(script, monkeypatch):
    _stopped(Rollback(script, monkeypatch, unmark='mark_changed'), 'mark_changed',
             [f'compare:{HOLDER}', 'unroute:apply', 'unmark'])


def test_saved_links_left_keep_the_freeze(script, monkeypatch):
    world = Rollback(script, monkeypatch, drop={'status': 'stopped', 'reason': 'lock_lost', 'dropped': 0})
    report = _stopped(world, 'saved_links_left', [f'compare:{HOLDER}', 'unroute:apply', 'unmark', 'drop-saved-links'])
    assert report['drop_reason'] == 'lock_lost'


def test_a_hold_lost_during_the_wait_keeps_the_freeze(script, monkeypatch):
    world = Rollback(script, monkeypatch)
    world.fake.renew = False
    report = world.run()
    assert report['reason'] == 'lock_lost'
    assert _calls(world, 'delete_freeze') == []


def test_an_unknown_timeout_keeps_the_freeze(script, monkeypatch):
    world = Rollback(script, monkeypatch)
    world.fake.timeout = None
    assert world.run()['reason'] == 'timeout_unknown'
    assert _calls(world, 'delete_freeze') == []


def test_a_rerun_after_the_unmark_finishes_the_tail_alone(script, monkeypatch):
    """An earlier rollback cleared the mark and put default back, then stopped: no mark, M3's freeze, default
    ``migrating``. The rerun drops the saved links, waits and lifts, with no comparison, undo or unmark again."""
    world = Rollback(script, monkeypatch, mark=None, meta={'status': 'migrating', 'created_by': 'migration'})
    report = world.run()
    assert (report['status'], report['outcome'], report['tail']) == ('ready', 'rolled_back', True), report
    assert world.log == ['drop-saved-links', f'alarm:{FREEZE_HOLDER}']


def test_an_alarm_left_by_an_aws_error_is_said(script, monkeypatch):
    report = Rollback(script, monkeypatch, alarm=False).run()
    assert (report['outcome'], report['hold_alarm_left']) == ('rolled_back', True)


def test_the_command_line_refuses_the_apply_before_any_read(script):
    report = script.compare_apply_refused(lambda: NOW)
    assert (report['status'], report['reason']) == ('refused', 'compare_not_built')


# ── the unmark transaction, against moto ─────────────────────────────────────────────────────────────────────────

@pytest.fixture
def control() -> Iterator[tuple[Any, Any, Any]]:
    """voc-workspaces with the mark, M3's freeze row and default's META ``active``; voc-aggregates with this run's
    live hold of the lock; the resource client's transact_write_items."""
    with mock_aws():
        workspaces, aggregates = create_pk_sk_table('voc-workspaces'), create_pk_sk_table('voc-aggregates')
        workspaces.put_item(Item=MARKED)
        workspaces.put_item(Item={**FREEZE_ROW, 'hold_until': UNTIL})
        workspaces.put_item(Item={'pk': f'WS#{OURS}', 'sk': 'META', 'status': 'active', 'slug': 'default'})
        aggregates.put_item(Item={'pk': 'MIGRATION#lock', 'sk': 'LOCK', 'job_id': HOLDER,
                                  'locked_at': NOW.isoformat()})
        client = boto3.resource('dynamodb', region_name='us-east-1').meta.client
        yield workspaces, aggregates, client.transact_write_items


def _unmark(script, control_tables, **given: str) -> str | None:
    workspaces, aggregates, transact = control_tables
    unmark = script.unmark_for(transact, workspaces_table=workspaces.name, aggregates_table=aggregates.name,
                               now=lambda: NOW)
    arguments = {'default': OURS, 'mark_holder': MARK_HOLDER, 'freeze_holder': FREEZE_HOLDER, 'holder': HOLDER,
                 **given}
    return unmark(arguments['default'], arguments['mark_holder'], arguments['freeze_holder'], arguments['holder'])


def _state(control_tables) -> tuple[bool, str]:
    workspaces = control_tables[0]
    mark = workspaces.get_item(Key=dict(MARK_KEY)).get('Item')
    meta = workspaces.get_item(Key={'pk': f'WS#{OURS}', 'sk': 'META'})['Item']
    return mark is not None, str(meta['status'])


def test_the_unmark_deletes_the_mark_and_puts_default_back_to_migrating_in_one_transaction(script, control):
    assert _unmark(script, control) is None
    assert _state(control) == (False, 'migrating')
    assert control[0].get_item(Key=dict(FREEZE_KEY)).get('Item') is not None   # the freeze still stands


@pytest.mark.parametrize(('given', 'reason'), [
    ({'mark_holder': 'migration-m3-another'}, 'mark_changed'),
    ({'default': 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9'}, 'mark_changed'),
    ({'freeze_holder': 'migration-m3-another'}, 'freeze_foreign'),
    ({'holder': 'migration-m3-not-holding'}, 'lock_lost'),
], ids=['another-mark', 'another-default', 'another-freeze', 'no-live-hold'])
def test_the_unmark_is_refused_named_and_writes_nothing(script, control, given, reason):
    assert _unmark(script, control, **given) == reason
    assert _state(control) == (True, 'active')


def test_the_unmark_is_refused_when_default_is_not_active(script, control):
    control[0].update_item(Key={'pk': f'WS#{OURS}', 'sk': 'META'}, UpdateExpression='SET #s = :m',
                           ExpressionAttributeNames={'#s': 'status'}, ExpressionAttributeValues={':m': 'migrating'})
    assert _unmark(script, control) == 'default_not_active'
    assert _state(control) == (True, 'migrating')
