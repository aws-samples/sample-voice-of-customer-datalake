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
from botocore.exceptions import ClientError
from moto import mock_aws

from shared.migration_freeze import FREEZE_KEY
from shared.migration_mark import MARK_KEY, MIGRATED_TO
from shared.test.migration_cutover_test_support import no_region, reported, rollback_script, stacks_never_read
from shared.test.moto_tables import create_pk_sk_table
from shared.test.test_migrate_cutover_run import _m2_store
from shared.test.test_migrate_cutover_script import FREEZE_ROW, HOLDER, NOW, OURS, TTL_OFF, TTL_ON, FakeStore

FREEZE_HOLDER = str(FREEZE_ROW['holder'])
MARK_HOLDER = 'migration-m3-marker'
UNTIL = (NOW + timedelta(minutes=30)).isoformat()
MARKED = {**MARK_KEY, MIGRATED_TO: OURS, 'holder': MARK_HOLDER}
ACTIVE_META = {'status': 'active', 'created_by': 'migration'}
ROUTES = {'tokens': {'read': 2, 'unrouted': 1}}


@pytest.fixture(scope='module')
def script() -> Iterator[ModuleType]:
    yield from rollback_script()


class Rollback:
    """A held cut-over's world: the fake store (the mark, M3's freeze with the hold's end, default ``active``), the
    stubs' answers (``answers``: by step, else ready) and one log of every step in order."""

    def __init__(self, script: ModuleType, monkeypatch: pytest.MonkeyPatch, *, mark: Any = MARKED,
                 freeze: Any = None, meta: Any = None, **answers: Any) -> None:
        self.script, self.answers, self.log = script, answers, []
        self.slept_before_reread: int | None = None   # the seconds slept when the read after the undo ran
        self.size: Any = None   # how the run sizes the tokens' Scan (None: the cap it is given, 7)
        self.recorded: list[dict[str, Any]] = []   # each report handed to the store's record_run, as handed
        self.switch_reads = 0   # the projects' switch read (the dry checks, under the lock, and before the lift)
        frozen = {**FREEZE_ROW, 'hold_until': UNTIL} if freeze is None else freeze
        self.fake = FakeStore(mark=mark, freeze=frozen, meta=ACTIVE_META if meta is None else meta)
        monkeypatch.setattr(script.unrouting, 'unroute', self._unroute)
        monkeypatch.setattr(script.routes, 'drop_saved_links', self._drop)

    def _unroute(self, _store: Any, ws: str, key: bytes, *, apply: bool, guard: Any = None,
                 max_pages: int = 100, now: Any = None, scan_pages: int = 0) -> dict[str, Any]:
        assert (ws, key, max_pages) == (OURS, b'key-of-' + OURS.encode(), 100)
        assert scan_pages == (9 if self.size is not None else 7)   # the size's answer replaces the cap given
        assert now is not None
        assert now() == NOW.timestamp()  # the run's own clock, never the wall clock
        self.log.append(f'unroute:{"apply" if apply else "check"}')
        assert (guard is not None) == apply   # the writes renew the run's hold; the dry run holds none
        return self.answers.get('unroute', {'status': 'ready', 'routes': ROUTES})

    def _drop(self, _store: Any, ws: str, *, apply: bool, guard: Any = None, max_pages: int = 100) -> dict[str, Any]:
        assert (ws, apply, guard is not None, max_pages) == (OURS, True, True, 100)
        self.log.append('drop-saved-links')
        return self.answers.get('drop', {'status': 'ready', 'dropped': 1})

    def _compare(self, _held: Any, holder: str, default: str) -> dict[str, Any]:
        self.log.append(f'compare:{holder}:{default}')
        answer = self.answers.get('compare', {'status': 'ready'})
        if isinstance(answer, Exception):
            raise answer   # a comparison that faults
        return answer

    def _reread(self, _held: Any, holder: str, default: str) -> dict[str, Any]:
        self.log.append(f'reread:{holder}:{default}')
        self.slept_before_reread = sum(call[1] for call in self.fake.calls if call[0] == 'sleep')
        return self.answers.get('reread', {'status': 'ready'})

    def _write_back(self, entries: list[Any], default: str, holder: str, renew: Any) -> dict[str, Any]:
        self.log.append(f'write-back:{len(entries)}')
        assert (default, holder) == (OURS, HOLDER)
        if self.answers.get('write_back_lock_lost'):
            return {'unsubscribes_written_back': 1, 'unsubscribes_already': 0, 'lock_lost': True}
        if self.answers.get('write_back_error'):
            return {'unsubscribes_written_back': 1, 'unsubscribes_already': 0,
                    'error_code': 'TransactionCanceledException'}
        assert renew() is True   # the run's own hold
        return {'unsubscribes_written_back': len(entries), 'unsubscribes_already': 0}

    def _ttl(self) -> Any:
        """voc-projects' TTL as read: ``ttl``, or each of ``ttls`` in turn (the last repeats), else on."""
        self.ttl_reads = getattr(self, 'ttl_reads', 0) + 1
        answers = self.answers.get('ttls', [self.answers.get('ttl', TTL_ON)])
        answer = answers.pop(0) if len(answers) > 1 else answers[0]
        if isinstance(answer, Exception):
            raise answer   # a read that fails
        return answer

    def _release(self) -> str | None:
        """What differs from the release: ``release``, or each of ``releases`` in turn (the last repeats)."""
        answers = self.answers.get('releases', [self.answers.get('release')])
        return answers.pop(0) if len(answers) > 1 else answers[0]

    def _switch_on(self) -> list[str]:
        """The functions still carrying the projects' switch: ``switch_on`` by its read, in turn (the last repeats)."""
        self.switch_reads += 1
        answers = self.answers.get('switch_on', [[]])
        return answers.pop(0) if len(answers) > 1 else answers[0]

    def _unmark(self, default: str, mark_holder: str, freeze_holder: str, holder: str) -> str | None:
        self.log.append('unmark')
        assert (default, mark_holder, freeze_holder, holder) == (OURS, MARK_HOLDER, FREEZE_HOLDER, HOLDER)
        return self.answers.get('unmark')

    def run(self, *, apply: bool = True) -> dict[str, Any]:
        steps = self.script.RollbackSteps(unroute_store=SimpleNamespace(routes=None), scan_pages=7, size=self.size,
                                          key=lambda ws: b'key-of-' + ws.encode(),
                                          compare=self._compare, unmark=self._unmark,
                                          **({} if self.answers.get('unwired') else
                                             {'reread': self._reread, 'write_back': self._write_back}))
        store = replace(self.fake.store(self.script.cutover),
                        delete_hold_schedule=lambda holder: (self.log.append(f'alarm:{holder}'),
                                                             self.answers.get('alarm', True))[1],
                        delete_freeze_check=lambda holder: (self.log.append(f'freeze-check:{holder}'),
                                                            self.answers.get('freeze_check', True))[1],
                        release_differs=self._release,
                        projects_switch_on=self._switch_on,
                        projects_ttl=self._ttl)
        kept = store.record_run
        store = replace(store, record_run=lambda holder, report: (self.recorded.append(dict(report)),
                                                                  kept(holder, report))[1])
        return self.script.rollback_step(store, _m2_store(self.script.cutover, []), apply=apply, holder=HOLDER,
                                         now=lambda: NOW, steps=steps)


def _calls(world: Rollback, kind: str) -> list[tuple[Any, ...]]:
    return [call for call in world.fake.calls if call[0] == kind]


def test_a_rollback_undoes_unmarks_drops_waits_lifts_and_deletes_the_alarm_in_that_order(script, monkeypatch):
    world = Rollback(script, monkeypatch)
    report = world.run()
    assert (report.get('status'), report.get('outcome'), report.get('workspace_id')) == ('ready', 'rolled_back', OURS), report
    assert world.log == [f'compare:{HOLDER}:{OURS}', 'unroute:apply', f'reread:{HOLDER}:{OURS}', 'write-back:0',
                         'unmark', 'drop-saved-links', f'alarm:{FREEZE_HOLDER}',
                         f'freeze-check:{FREEZE_HOLDER}']   # (7.603.00) the freeze check goes with the row too
    assert (report.get('routes'), report.get('saved_links_dropped'), report.get('freeze_lifted')) == (ROUTES, 1, True)
    # the wait: the longest timeout (900 s) plus twice a reader's cache, in parts of at most five minutes
    assert [call[1] for call in _calls(world, 'sleep')] == [300, 300, 300, 60] * 2   # after the undo, and here
    assert _calls(world, 'delete_freeze') == [('delete_freeze', 'migration-m3-')]
    assert ('take', HOLDER) in world.fake.calls
    assert ('release', HOLDER) in world.fake.calls


def test_the_freeze_is_lifted_only_after_the_wait(script, monkeypatch):
    world = Rollback(script, monkeypatch)
    world.run()
    kinds = [call[0] for call in world.fake.calls if call[0] in ('sleep', 'delete_freeze')]
    assert kinds == ['sleep'] * 8 + ['delete_freeze']


def test_a_dry_run_checks_the_undo_and_writes_nothing(script, monkeypatch):
    world = Rollback(script, monkeypatch)
    report = world.run(apply=False)
    assert (report.get('status'), report.get('outcome'), report.get('routes')) == ('ready', 'would_roll_back', ROUTES)
    assert (report.get('hold_until'), report.get('freeze_holder')) == (UNTIL, FREEZE_HOLDER)
    assert world.log == ['unroute:check']
    assert world.fake.writes() == []


def test_a_hold_past_its_end_is_rolled_back(script, monkeypatch):
    """The rollback is the way back past the hold's end (resume refuses it there)."""
    past = {**FREEZE_ROW, 'hold_until': (NOW - timedelta(hours=1)).isoformat()}
    assert Rollback(script, monkeypatch, freeze=past).run().get('outcome') == 'rolled_back'


def test_a_run_that_stopped_after_its_mark_with_no_hold_is_rolled_back_too(script, monkeypatch):
    assert Rollback(script, monkeypatch, freeze=dict(FREEZE_ROW)).run().get('outcome') == 'rolled_back'


def _refused(world: Rollback) -> str:
    report = world.run()
    assert report.get('status') == 'refused', report
    assert world.log == []   # nothing run
    assert _calls(world, 'delete_freeze') == []
    return str(report.get('reason'))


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
    assert (report.get('status'), report.get('reason')) == ('refused', reason), report
    assert world.log == log
    assert _calls(world, 'delete_freeze') == []   # the freeze kept: rerun the rollback
    return report


def test_a_comparison_that_is_not_ready_undoes_nothing(script, monkeypatch):
    world = Rollback(script, monkeypatch, compare={'status': 'refused', 'reason': 'projects_differ',
                                                   'compare_step': 'projects', 'missing': 2})
    report = _stopped(world, 'compare_refused', [f'compare:{HOLDER}:{OURS}'])
    assert ({name: report.get(name) for name in ('compare_reason', 'compare_step', 'missing')}
            == {'compare_reason': 'projects_differ', 'compare_step': 'projects', 'missing': 2})


def test_a_ready_comparisons_summary_and_notes_are_the_reports(script, monkeypatch):
    compared = {'status': 'ready', 'summary': {'members': {'members_checked': 3}},
                'members_removed_in_default': ['sub-ada']}
    report = Rollback(script, monkeypatch, compare=compared).run()

    assert (report.get('status'), report.get('compared')) == (
        'ready', {'summary': {'members': {'members_checked': 3}}, 'members_removed_in_default': ['sub-ada']})


def test_a_comparisons_answer_never_overrides_the_reports_own_keys(script, monkeypatch):
    compared = {'status': 'ready', 'workspace_id': 'ws_someone_else', 'outcome': 'nothing', 'summary': {}}
    report = Rollback(script, monkeypatch, compare=compared).run()

    assert (report.get('workspace_id'), report.get('outcome'), report.get('compared')) == (OURS, 'rolled_back',
                                                                                         {'summary': {}})


def test_an_aws_error_in_the_comparison_is_the_runs_own(script, monkeypatch):
    world = Rollback(script, monkeypatch, compare={'status': 'error', 'error_code': 'ThrottlingException',
                                                   'compare_step': 'members'})
    report = world.run()

    assert ({name: report.get(name) for name in ('status', 'reason', 'compare_reason', 'compare_step')}
            == {'status': 'error', 'reason': 'compare_error', 'compare_reason': 'ThrottlingException',
                'compare_step': 'members'})


def test_an_undo_that_stops_leaves_the_mark(script, monkeypatch):
    stopped = {'status': 'stopped', 'reason': 'link_copy_changed', 'stopped_at': 'review-links', 'routes': {}}
    report = _stopped(Rollback(script, monkeypatch, unroute=stopped), 'unroute_stopped',
                      [f'compare:{HOLDER}:{OURS}', 'unroute:apply'])
    assert (report.get('unroute_reason'), report.get('unroute_step')) == ('link_copy_changed', 'review-links')


def test_an_unmark_refused_drops_nothing_and_lifts_nothing(script, monkeypatch):
    _stopped(Rollback(script, monkeypatch, unmark='mark_changed'), 'mark_changed',
             [f'compare:{HOLDER}:{OURS}', 'unroute:apply', f'reread:{HOLDER}:{OURS}', 'write-back:0', 'unmark'])


def test_saved_links_left_keep_the_freeze(script, monkeypatch):
    world = Rollback(script, monkeypatch, drop={'status': 'stopped', 'reason': 'lock_lost', 'dropped': 0})
    report = _stopped(world, 'saved_links_left', [f'compare:{HOLDER}:{OURS}', 'unroute:apply', f'reread:{HOLDER}:{OURS}',
                                                  'write-back:0', 'unmark', 'drop-saved-links'])
    assert report.get('drop_reason') == 'lock_lost'


def test_a_hold_lost_during_the_wait_keeps_the_freeze(script, monkeypatch):
    world = Rollback(script, monkeypatch)
    world.fake.renew = False
    report = world.run()
    assert report.get('reason') == 'lock_lost'
    assert _calls(world, 'delete_freeze') == []


def test_an_unknown_timeout_keeps_the_freeze(script, monkeypatch):
    world = Rollback(script, monkeypatch)
    world.fake.timeout = None
    assert world.run().get('reason') == 'timeout_unknown'
    assert _calls(world, 'delete_freeze') == []


def test_a_rerun_after_the_unmark_finishes_the_tail_alone(script, monkeypatch):
    """An earlier rollback cleared the mark and put default back, then stopped: no mark, M3's freeze, default
    ``migrating``. The rerun drops the saved links, waits and lifts, with no comparison, undo or unmark again."""
    world = Rollback(script, monkeypatch, mark=None, meta={'status': 'migrating', 'created_by': 'migration'})
    report = world.run()
    assert (report.get('status'), report.get('outcome'), report.get('tail')) == ('ready', 'rolled_back', True), report
    assert world.log == ['drop-saved-links', f'alarm:{FREEZE_HOLDER}', f'freeze-check:{FREEZE_HOLDER}']


def test_an_alarm_left_by_an_aws_error_is_said(script, monkeypatch):
    report = Rollback(script, monkeypatch, alarm=False).run()
    assert (report.get('outcome'), report.get('hold_alarm_left')) == ('rolled_back', True)


def test_rollback_apply_reaches_its_comparison(script, monkeypatch, tmp_path):
    """(7.603.00, the lift) ``rollback --apply`` from the command line runs under its hold and reaches its
    comparison (here refusing, so nothing after it runs)."""
    import json

    world = Rollback(script, monkeypatch, compare={'status': 'refused', 'reason': 'projects_differ',
                                                   'compare_step': 'projects'})
    steps = script.RollbackSteps(unroute_store=SimpleNamespace(routes=None), key=lambda ws: b'key-of-' + ws.encode(),
                                 compare=world._compare, unmark=world._unmark)
    monkeypatch.setattr(script.m1, 'checkout_commit', lambda: ('abc1234', True))
    monkeypatch.setattr(script.m1, 'read_deployment', lambda _aws, _prefix: SimpleNamespace())
    monkeypatch.setattr(script, 'rollback_steps_for', lambda _aws, _deployment, **_cap: steps)
    monkeypatch.setattr(script.cutover, 'store_for', lambda _aws, _deployment: replace(
        world.fake.store(script.cutover), release_differs=lambda: None, projects_switch_on=list))
    monkeypatch.setattr(script.m2, 'store_for', lambda *_args, **_kwargs: _m2_store(script.cutover, []))
    path = tmp_path / 'report.json'

    script.main(['rollback', '--apply', '--region', 'us-west-2', '--report', str(path)])

    report = json.loads(path.read_text())
    assert (report.get('status'), report.get('reason'), report.get('compare_reason')) == (
        'refused', 'compare_refused', 'projects_differ'), report
    assert world.log[0].startswith('compare:')
    assert ('take', world.log[0].split(':')[1]) in world.fake.calls   # under its own hold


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
    meta = workspaces.get_item(Key={'pk': f'WS#{OURS}', 'sk': 'META'}).get('Item') or {}
    return mark is not None, str(meta.get('status'))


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


def test_a_freeze_check_left_by_an_aws_error_is_said(script, monkeypatch):
    """(7.603.00) It fires, finds the row gone and prints nothing: said, never a stop."""
    report = Rollback(script, monkeypatch, freeze_check=False).run()
    assert (report.get('outcome'), report.get('freeze_check_left')) == ('rolled_back', True)


def test_the_opt_outs_the_read_after_the_undo_names_are_written_back_before_the_unmark(script, monkeypatch):
    """(7.603.00, 5d-2b-2) The participants read again once the undo is done (no opt-out lands in default after it),
    each opt-out it names written back, the counts in the report, then the unmark."""
    named = [{'table': 'voc-participants', 'pk': 'PERSON#per_1', 'sk': 'META', 'unsubscribed_at': 'a', 'updated_at': 'a'},
             {'table': 'voc-participants', 'pk': 'PERSON#per_2', 'sk': 'META', 'unsubscribed_at': 'b', 'updated_at': 'b'}]
    world = Rollback(script, monkeypatch, reread={'status': 'ready', 'unsubscribed_back': named})

    report = world.run()

    assert report.get('outcome') == 'rolled_back', report
    assert world.log[:5] == [f'compare:{HOLDER}:{OURS}', 'unroute:apply', f'reread:{HOLDER}:{OURS}', 'write-back:2',
                             'unmark']
    assert (report.get('unsubscribes_written_back'), report.get('unsubscribes_already')) == (2, 0)
    assert 'per_1' not in str(report)   # counts only: no person's key in the report


def test_a_write_back_not_wired_stops_after_the_undo_and_before_the_unmark(script, monkeypatch):
    world = Rollback(script, monkeypatch, unwired=True)

    report = world.run()

    assert (report.get('status'), report.get('reason')) == ('refused', 'write_back_not_wired'), report
    assert world.log == [f'compare:{HOLDER}:{OURS}', 'unroute:apply']
    assert _calls(world, 'delete_freeze') == []   # the freeze kept: rerun the rollback


@pytest.mark.parametrize(('answer', 'status', 'reason'), [
    ({'status': 'refused', 'reason': 'rollback_rows_differ'}, 'refused', 'rollback_reread_refused'),
    ({'status': 'error', 'error_code': 'ProvisionedThroughputExceededException'}, 'error', 'rollback_reread_error'),
], ids=['refused', 'aws-error'])
def test_a_read_after_the_undo_not_ready_writes_nothing_back_and_keeps_the_mark(script, monkeypatch, answer, status,
                                                                                 reason):
    world = Rollback(script, monkeypatch, reread=answer)

    report = world.run()

    assert (report.get('status'), report.get('reason')) == (status, reason), report
    assert world.log == [f'compare:{HOLDER}:{OURS}', 'unroute:apply', f'reread:{HOLDER}:{OURS}']
    assert _calls(world, 'delete_freeze') == []


def test_the_read_after_the_undo_waits_out_an_opt_out_still_in_flight(script, monkeypatch):
    """An unsubscribe already running when its token was unstamped, or one whose token read still saw the stamp,
    lands in default's copy after the undo: the read waits the longest timeout plus twice a reader's cache first."""
    world = Rollback(script, monkeypatch)

    world.run()

    assert world.slept_before_reread == 900 + 2 * script.cutover.CACHE_SECONDS


def test_the_comparisons_own_list_of_opt_outs_never_reaches_the_report(script, monkeypatch):
    named = [{'table': 'voc-participants', 'pk': 'PERSON#per_1', 'sk': 'META', 'unsubscribed_at': 'a', 'updated_at': 'a'}]
    world = Rollback(script, monkeypatch, compare={'status': 'ready', 'unsubscribed_back': named,
                                                   'erased_in_default': {'unsubscribed_in_default': {'participants': 1}}})

    report = world.run()

    assert report.get('outcome') == 'rolled_back', report
    assert 'per_1' not in str(report)
    assert (report.get('compared') or {}).get('erased_in_default') == {'unsubscribed_in_default': {'participants': 1}}


def _reread_back() -> dict[str, Any]:
    """The reread's answer: ready, the one opt-out named to write back."""
    named = [{'table': 'voc-participants', 'pk': 'PERSON#per_1', 'sk': 'META', 'unsubscribed_at': 'a', 'updated_at': 'a'}]
    return {'status': 'ready', 'unsubscribed_back': named}


def test_an_unmark_refused_after_the_write_back_keeps_its_counts(script, monkeypatch):
    world = Rollback(script, monkeypatch, reread=_reread_back(), unmark='mark_changed')

    report = world.run()

    assert (report.get('status'), report.get('reason'), report.get('unsubscribes_written_back')) == (
        'refused', 'mark_changed', 1), report
    assert world.log[-1] == 'unmark'
    assert _calls(world, 'delete_freeze') == []


def test_a_hold_lost_in_the_write_back_stops_before_the_unmark_with_its_counts(script, monkeypatch):
    world = Rollback(script, monkeypatch, reread=_reread_back(), write_back_lock_lost=True)

    report = world.run()

    assert (report.get('status'), report.get('reason'), report.get('unsubscribes_written_back')) == (
        'refused', 'lock_lost', 1), report
    assert 'unmark' not in world.log
    assert 'lock_lost' not in (report.get('compared') or {})


def test_a_read_after_the_undo_that_differs_keeps_its_counts(script, monkeypatch):
    differs = [{'table': 'voc-participants', 'family': 'participants', 'kind': 'changed', 'count': 1}]
    world = Rollback(script, monkeypatch, reread={'status': 'refused', 'reason': 'rollback_rows_differ',
                                                  'differences': differs})

    report = world.run()

    assert (report.get('reason'), report.get('compare_reason'), report.get('differences')) == (
        'rollback_reread_refused', 'rollback_rows_differ', differs), report
    assert _calls(world, 'delete_freeze') == []


def _store_changed(script, world: Rollback, monkeypatch, **changes: Any) -> None:
    """The rollback's store, as the fake makes it, with ``changes``."""
    base = world.fake.store(script.cutover)
    monkeypatch.setattr(world.fake, 'store', lambda _cutover: replace(base, **changes))


@pytest.mark.parametrize(('given', 'reason'), [({'timeout': None}, 'timeout_unknown'), ({'renew': False}, 'lock_lost')],
                         ids=['timeout-unknown', 'hold-lost'])
def test_the_wait_after_the_undo_not_done_stops_before_the_read_and_the_unmark(script, monkeypatch, given, reason):
    world = Rollback(script, monkeypatch)
    calls = {'renew': 0}

    def renew(_holder: str) -> bool:   # the undo is stubbed; the wait's renewals are the run's first
        calls['renew'] += 1
        return given.get('renew', True)

    _store_changed(script, world, monkeypatch, renew_lock=renew,
                   **({'longest_timeout': lambda: None} if 'timeout' in given else {}))

    report = world.run()

    assert (report.get('status'), report.get('reason')) == ('refused', reason), report
    assert world.log == [f'compare:{HOLDER}:{OURS}', 'unroute:apply']
    assert calls['renew'] == (0 if 'timeout' in given else 1)   # the wait asked the hold once, then stopped


def test_an_aws_error_in_the_write_back_stops_with_its_code_and_counts(script, monkeypatch):
    world = Rollback(script, monkeypatch, write_back_error=True)

    report = world.run()

    assert (report.get('status'), report.get('reason'), report.get('error_code')) == (
        'error', 'write_back_error', 'TransactionCanceledException'), report
    assert report.get('unsubscribes_written_back') == 1
    assert 'unmark' not in world.log


@pytest.mark.parametrize(('given', 'reason'), [({'timeout': None}, 'timeout_unknown'), ({'renew': False}, 'lock_lost')],
                         ids=['timeout-unknown', 'hold-lost'])
def test_the_wait_before_the_freeze_lifts_not_done_keeps_the_freeze(script, monkeypatch, given, reason):
    """The second wait (after the drop), outside the tail: its timeout read again, its hold renewed; either not done
    stops before the lift."""
    world = Rollback(script, monkeypatch)
    timeouts = {'asked': 0}

    def longest() -> int | None:   # the first wait's answer, then the case's
        timeouts['asked'] += 1
        return 900 if timeouts['asked'] == 1 or 'timeout' not in given else None

    def renew(_holder: str) -> bool:   # the run's hold, lost only once the saved links are dropped
        return 'drop-saved-links' not in world.log or given.get('renew', True)

    _store_changed(script, world, monkeypatch, renew_lock=renew, longest_timeout=longest)

    report = world.run()

    assert (report.get('status'), report.get('reason')) == ('refused', reason), report
    assert world.log[-1] == 'drop-saved-links'
    assert _calls(world, 'delete_freeze') == []


def test_the_tables_size_is_read_only_once_the_checks_pass(script, monkeypatch):
    """A mark that is not there answers without reading voc-participants; one that is sizes the undo's Scan."""
    sized: list[int] = []

    def size() -> int:
        sized.append(1)
        return 9   # the undo's stub asserts it is handed this, not the cap the steps were built with

    unmarked = Rollback(script, monkeypatch, mark=None, meta={'status': 'active'})
    unmarked.size = size
    report = unmarked.run(apply=False)
    assert (report.get('status'), sized) == ('refused', []), report

    marked = Rollback(script, monkeypatch)
    marked.size = size
    assert marked.run(apply=False).get('status') == 'ready'
    assert sized == [1]


def test_the_command_lines_steps_are_the_real_ones_and_size_lazily(script, monkeypatch):
    """``rollback_steps_for``: the real comparison, M1's cap for every route but the tokens' Scan, sized from the table
    only when asked (DescribeTable never read at build time)."""
    from unittest.mock import MagicMock

    aws = MagicMock()
    aws.client.return_value.describe_table.return_value = {'Table': {'ItemCount': 100_000, 'TableSizeBytes': 0}}
    deployment = SimpleNamespace(resources=[], tables={'workspaces': 'voc-workspaces-x'},
                                 family_tables={name: f'{name}-x' for name in (
                                     'voc-projects', 'voc-aggregates', 'voc-participants', 'voc-agents')})
    compared: list[Any] = []
    monkeypatch.setattr(script.comparing, 'compare', lambda _held, holder, default, *, now: (
        compared.append((holder, default, now())), {'status': 'ready'})[1])
    reread: list[Any] = []
    monkeypatch.setattr(script.comparing, 'participants_again', lambda _held, holder, default, *, at: (
        reread.append((holder, default, at)), {'status': 'ready'})[1])
    unwrapped: list[str] = []
    monkeypatch.setattr(script.m2, 'migration_key', lambda *args: (unwrapped.append(args[3]), b'k' * 32)[1])

    steps = script.rollback_steps_for(aws, deployment, max_pages=40, now=lambda: NOW)

    assert aws.client.return_value.describe_table.call_count == 0
    assert (steps.max_pages, steps.scan_pages) == (40, 40)
    assert steps.size is not None
    assert steps.size() == 4010   # twice 200,000 items (two tables of 100,000: 8.00.00's plans Scan too) over 100, plus ten
    aws.client.return_value.describe_table.return_value = {'Table': {'ItemCount': 10}}
    assert steps.size() == 50   # small tables: M1's cap, plus ten
    assert [call.kwargs for call in aws.client.return_value.describe_table.call_args_list[-2:]] == [
        {'TableName': 'voc-participants-x'}, {'TableName': 'voc-agents-x'}]
    assert steps.compare(None, HOLDER, OURS) == {'status': 'ready'}
    assert compared == [(HOLDER, OURS, NOW.isoformat())]   # the run's clock, never the wall clock
    assert steps.reread is not None
    assert steps.reread(None, HOLDER, OURS) == {'status': 'ready'}
    assert reread == [(HOLDER, OURS, NOW.isoformat())]
    assert steps.write_back is not None
    assert steps.key(OURS) == steps.key(OURS) == b'k' * 32
    assert unwrapped == [OURS]   # unwrapped once a run


def test_the_tail_never_sizes_the_tables_scan(script, monkeypatch):
    """A rollback whose mark an earlier one cleared (the tail) undoes no route: it never reads voc-participants."""
    sized: list[int] = []
    world = Rollback(script, monkeypatch, mark=None, meta={'status': 'migrating'})
    world.size = lambda: (sized.append(1), 9)[1]

    report = world.run(apply=False)

    assert (report.get('status'), report.get('tail'), sized) == ('ready', True, []), report


@pytest.mark.parametrize('apply', [True, False], ids=['apply', 'dry-run'])
def test_a_function_still_carrying_the_projects_switch_refuses_before_anything_is_written(script, monkeypatch,
                                                                                         apply):
    """(7.603.00, the lift's B1) After the hold's deploy of the switch, lifting the freeze would leave the deployment
    serving nobody's keys: refused, naming the function, nothing undone or lifted: redeploy without it first."""
    world = Rollback(script, monkeypatch, switch_on=[['voc-api-a: the switch is on']])

    report = world.run(apply=apply)

    assert (report.get('status'), report.get('reason'), report.get('switch_on')) == (
        'refused', 'projects_switch_on', ['voc-api-a: the switch is on']), report
    assert (world.log, world.switch_reads) == ([], 1)   # nothing compared, undone or written
    assert _calls(world, 'delete_freeze') == []


def test_a_checkout_that_is_not_the_release_deployed_refuses_before_anything_is_written(script, monkeypatch):
    world = Rollback(script, monkeypatch, release='the checkout (7.603.0) and the release differ: [7.600.0] deployed')

    report = world.run()

    assert (report.get('status'), report.get('reason')) == ('refused', 'release_not_deployed'), report
    assert 'unroute:apply' not in world.log
    assert _calls(world, 'delete_freeze') == []


def test_a_switch_deployed_during_the_rollback_keeps_the_freeze_before_its_lift(script, monkeypatch):
    """Read again right before the lift (the rollback waits twice): the switch on by then stops there, the mark
    cleared, the freeze standing, for the tail."""
    world = Rollback(script, monkeypatch, switch_on=[[], [], ['voc-api-b: the switch is on']])

    report = world.run()

    assert (report.get('status'), report.get('reason')) == ('refused', 'projects_switch_on'), report
    assert world.log[-2:] == ['unmark', 'drop-saved-links']   # the mark cleared, the links dropped, then the stop
    assert world.switch_reads == 3   # the dry checks, under the lock, and again right before the lift
    assert _calls(world, 'delete_freeze') == []


def test_a_switch_deployed_between_the_checks_and_the_take_is_refused_under_the_lock(script, monkeypatch):
    """(7.610.00) As resume: the switch is read again under the lock, before the comparison and the undo."""
    world = Rollback(script, monkeypatch, switch_on=[[], ['voc-api-b: the switch is on']])

    report = world.run()

    assert (report.get('status'), report.get('reason'), report.get('switch_on')) == (
        'refused', 'projects_switch_on', ['voc-api-b: the switch is on']), report
    assert (world.log, world.switch_reads) == ([], 2)   # nothing compared, undone or written
    assert ('release', HOLDER) in world.fake.calls
    assert _calls(world, 'delete_freeze') == []


def test_a_release_deployed_between_the_checks_and_the_take_is_refused_under_the_lock(script, monkeypatch):
    """(7.610.00) As resume: the release is read again under the lock, before the comparison and the undo."""
    differs = 'the checkout (7.610.0) and the release differ: [7.611.0] deployed'
    world = Rollback(script, monkeypatch, releases=[None, differs])

    report = world.run()

    assert (report.get('status'), report.get('reason'), report.get('release_detail')) == (
        'refused', 'release_not_deployed', differs), report
    assert world.log == []
    assert ('release', HOLDER) in world.fake.calls
    assert _calls(world, 'delete_freeze') == []


@pytest.mark.parametrize('apply', [True, False], ids=['apply', 'dry-run'])
def test_the_tails_deploy_is_held_too(script, monkeypatch, apply):
    """A rollback whose mark an earlier one cleared (the tail) lifts the freeze too: refused while a function carries the
    switch, its dry run alike, nothing dropped or lifted."""
    world = _tail_refused_by_the_switch(script, monkeypatch, [['voc-api-a: the switch is on']], apply=apply)

    assert world.log == []


def test_the_tail_reads_the_switch_again_under_the_lock_before_it_drops_the_links(script, monkeypatch):
    """(7.610.00) As resume: a switch deployed between the tail's checks and its take refuses under the lock, before
    the saved links are dropped and the waits, never at the lift after them."""
    world = _tail_refused_by_the_switch(script, monkeypatch, [[], ['voc-api-a: the switch is on']], apply=True)

    assert (world.log, world.switch_reads) == ([], 2)   # nothing dropped, read in the checks and under the lock
    assert ('release', HOLDER) in world.fake.calls


def _tail_refused_by_the_switch(script: ModuleType, monkeypatch: pytest.MonkeyPatch, switch_on: list[list[str]], *,
                                apply: bool) -> Rollback:
    """A tail run with the switch's reads ``switch_on``, refused by it, nothing lifted: its world, to look at."""
    world = Rollback(script, monkeypatch, mark=None, meta={'status': 'migrating'}, switch_on=switch_on)

    report = world.run(apply=apply)

    assert (report.get('status'), report.get('reason'), report.get('tail')) == ('refused', 'projects_switch_on', True)
    assert _calls(world, 'delete_freeze') == []
    return world


def test_rollback_apply_with_no_region_is_refused_before_any_read(script, monkeypatch, tmp_path):
    no_region(monkeypatch, tmp_path)
    stacks_never_read(script, monkeypatch)

    report = reported(script, tmp_path, ['rollback', '--apply'])

    assert (report.get('status'), report.get('reason')) == ('refused', 'region_unknown'), report


@pytest.mark.parametrize('apply', [True, False], ids=['apply', 'dry-run'])
def test_a_rollback_with_voc_projects_ttl_off_goes_on(script, monkeypatch, apply):
    """(7.610.00, voc-lead's 21:28) The way back is never closed by the TTL: nothing the rollback does needs
    DynamoDB's sweep, so off, it rolls back, its dry run alike."""
    world = Rollback(script, monkeypatch, ttl=TTL_OFF)

    report = world.run(apply=apply)

    assert (report.get('status'), report.get('outcome')) == (
        'ready', 'rolled_back' if apply else 'would_roll_back'), report


@pytest.mark.parametrize('apply', [True, False], ids=['apply', 'dry-run'])
def test_a_rollback_with_voc_projects_ttl_off_names_it_in_its_report(script, monkeypatch, apply):
    world = Rollback(script, monkeypatch, ttl=TTL_OFF)

    report = world.run(apply=apply)

    assert report.get('ttl_warning') == 'projects_ttl_on'
    assert report['ttl_detail'].startswith('DISABLED: deploy with -c enableProjectsTtl=true')


def test_a_rollback_whose_ttl_read_fails_goes_on_and_names_it(script, monkeypatch):
    """(7.610.00) A read that fails (no DescribeTimeToLive grant) never closes the way back: named, not the run's
    error."""
    world = Rollback(script, monkeypatch)
    world.answers['ttls'] = [ClientError({'Error': {'Code': 'AccessDeniedException', 'Message': 'no'}},
                                         'DescribeTimeToLive')]

    report = world.run()

    assert (report.get('outcome'), report.get('ttl_warning'), report.get('ttl_detail')) == (
        'rolled_back', 'projects_ttl_on', 'not read: AccessDeniedException'), report


def test_a_rollback_on_an_unwired_ttl_names_it_and_goes_on(script, monkeypatch):
    """(7.610.00) An unwired reader answers None: taken as off, named, and the rollback goes on."""
    world = Rollback(script, monkeypatch, ttl=None)

    report = world.run()

    assert (report.get('outcome'), report.get('ttl_warning')) == ('rolled_back', 'projects_ttl_on'), report


def test_a_rollback_names_no_ttl_turned_on_again_by_the_lock(script, monkeypatch):
    """(7.610.00) Off in the dry checks, on under the lock: the report is the lock's reading, no warning."""
    world = Rollback(script, monkeypatch, ttls=[TTL_OFF, TTL_ON])

    report = world.run()

    assert (report.get('outcome'), 'ttl_warning' in report) == ('rolled_back', False), report


def test_a_rollback_with_voc_projects_ttl_off_lifts_the_freeze(script, monkeypatch):
    """(7.610.00, voc-lead's 21:28) With the TTL off the undo runs and the freeze is lifted: writes open again."""
    world = Rollback(script, monkeypatch, ttl=TTL_OFF)

    world.run()

    assert 'unroute:apply' in world.log
    assert len(_calls(world, 'delete_freeze')) == 1


def test_a_rollback_with_the_ttl_on_names_no_warning(script, monkeypatch):
    world = Rollback(script, monkeypatch)

    report = world.run()

    assert (report.get('outcome'), 'ttl_warning' in report, 'ttl_detail' in report) == ('rolled_back', False, False)


def test_a_ttl_turned_off_during_the_rollback_never_holds_the_freeze_once_the_undo_is_done(script, monkeypatch):
    """(7.610.00) Read before the undo only: off by the lift (the waits are long), the rollback still lifts the freeze,
    nothing after the undo taking a row by its ``ttl``; the way back is never held for a reason that no longer
    applies."""
    world = Rollback(script, monkeypatch, ttls=[TTL_ON, TTL_ON, TTL_OFF])

    report = world.run()

    assert (report.get('status'), report.get('outcome')) == ('ready', 'rolled_back'), report
    assert world.ttl_reads == 2   # the dry checks and under the lock, both before the undo; never before the lift
    assert len(_calls(world, 'delete_freeze')) == 1


def test_the_rollback_reads_the_ttl_again_under_the_lock(script, monkeypatch):
    """(7.610.00) As resume does: turned off between the dry checks and the take, the rollback's report names it as
    read under the lock, and the rollback goes on (voc-lead's 21:28)."""
    world = Rollback(script, monkeypatch, ttls=[TTL_ON, TTL_OFF])

    report = world.run()

    assert (report.get('status'), report.get('outcome'), report.get('ttl_warning')) == (
        'ready', 'rolled_back', 'projects_ttl_on'), report
    assert world.ttl_reads == 2


def test_a_dry_run_reads_the_ttl_once(script, monkeypatch):
    """(7.610.00) The dry run takes no lock, so it reads the TTL once, in its checks."""
    world = Rollback(script, monkeypatch)

    report = world.run(apply=False)

    assert (report.get('status'), report.get('outcome')) == ('ready', 'would_roll_back'), report
    assert world.ttl_reads == 1


@pytest.mark.parametrize('apply', [True, False], ids=['apply', 'dry-run'])
def test_the_tail_is_never_held_by_the_ttl(script, monkeypatch, apply):
    """(7.610.00) The tail (the mark already cleared) undoes no route: the TTL off does not keep the freeze."""
    world = Rollback(script, monkeypatch, mark=None, meta={'status': 'migrating'}, ttl=TTL_OFF)

    report = world.run(apply=apply)

    assert (report.get('status'), report.get('tail')) == ('ready', True), report
    assert getattr(world, 'ttl_reads', 0) == 0


def test_the_rollbacks_run_record_keeps_the_ttl_warning(script, monkeypatch):
    """(7.610.00, voc-lead's 22:08) The record in voc-aggregates (``MIGRATION#runs``) keeps the warning as the report
    has it: the one sign, after the run, that it went on with the TTL off."""
    world = Rollback(script, monkeypatch, ttl=TTL_OFF)
    world.run()
    [recorded] = world.recorded   # what the run handed its store's record_run

    row = script.m2.run_record(HOLDER, recorded, '7.610.0', NOW.isoformat(), script.cutover.RUN_FIELDS)

    assert (row.get('ttl_warning'), row.get('ttl_status'), 'ttl_detail' in row) == ('projects_ttl_on', 'DISABLED',
                                                                                    False)


def test_a_rollback_that_faults_under_the_lock_records_the_ttl_warning(script, monkeypatch):
    """(7.612.00) A fault after the TTL was read off (the comparison's, here) is recorded as the run's error with the
    warning and its code: the record says it went on with the TTL off."""
    world = Rollback(script, monkeypatch, ttl=TTL_OFF, compare=RuntimeError('a fault'))

    with pytest.raises(RuntimeError):
        world.run()

    [recorded] = world.recorded
    row = script.m2.run_record(HOLDER, recorded, '7.612.0', NOW.isoformat(), script.cutover.RUN_FIELDS)
    assert (row.get('status'), row.get('error_code'), row.get('ttl_warning'), row.get('ttl_status')) == (
        'error', 'RuntimeError', 'projects_ttl_on', 'DISABLED')
