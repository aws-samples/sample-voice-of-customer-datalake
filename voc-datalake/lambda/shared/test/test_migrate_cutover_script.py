"""``scripts/workspaces/migrate_cutover.py``: 3h-M3's cut-over, slice M3-1, its freeze and ``--unfreeze``
(docs/multi-workspace.md, "The cut-over mark", step 1), and M1's precondition 7 for M3's own run.

The steps' decisions over an injected store and dry run (no AWS), then the freeze row's writes against moto
(DynamoDB), read back by the jobs' own reader (shared/migration_freeze.py ``deployment_frozen``). The script is loaded
by path.
"""
from __future__ import annotations

from collections.abc import Mapping
from datetime import UTC, datetime
from typing import Any

import boto3
import pytest
from moto import mock_aws

from shared import migration_lock
from shared.migration_freeze import FREEZE_KEY, deployment_frozen
from shared.test.migrate_scripts import LOADED_BY_MIGRATE_COPY, loaded_script
from shared.test.moto_tables import create_pk_sk_table
from shared.test.repo_paths import repo_root

_SCRIPT = repo_root() / 'scripts' / 'workspaces' / 'migrate_cutover.py'
NOW = datetime(2026, 12, 7, 20, 0, tzinfo=UTC)
OURS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
OPERATOR = 'arn:aws:iam::111122223333:role/Operator'
HOLDER = 'migration-m3-abc123'
READY = {'status': 'ready', 'checks': [{'name': 'migration_lock', 'passed': True}]}
#: (7.610.00) voc-projects' TTL as DescribeTimeToLive answers it once on: resume and M4's rollback read it again.
TTL_ON: dict[str, str] = {'TimeToLiveStatus': 'ENABLED', 'AttributeName': 'ttl'}
TTL_OFF: dict[str, str] = {'TimeToLiveStatus': 'DISABLED'}
REFUSED_UNDER = {'status': 'refused', 'checks': [{'name': 'queues_empty', 'passed': False},
                                                 {'name': 'migration_lock', 'passed': True}]}
MIGRATING_META = {'status': 'migrating', 'created_by': 'migration'}
FREEZE_ROW = {**FREEZE_KEY, 'holder': 'migration-m3-earlier', 'frozen_at': '2026-12-07T19:00:00+00:00'}


@pytest.fixture(scope='module')
def script():
    yield from loaded_script('migrate_cutover', _SCRIPT, (*LOADED_BY_MIGRATE_COPY, 'migrate_cutover'))


class FakeStore:
    """The cut-over's store as a record of calls."""

    def __init__(self, holder: str | None = OURS, *, meta: Mapping[str, Any] | None = None,
                 freeze: Mapping[str, Any] | None = None, mark: Mapping[str, Any] | None = None,
                 lock_held: bool = False, renew: bool = True, put_ok: bool = True, delete_ok: bool = True,
                 timeout: int | None = 900):
        self.holder, self.meta = holder, MIGRATING_META if meta is None else meta
        self.freeze, self.mark, self.lock_held, self.renew = freeze, mark, lock_held, renew
        self.put_ok, self.delete_ok, self.timeout = put_ok, delete_ok, timeout
        self.switch_on: list[str] = []   # the functions still carrying the projects' switch
        self.ttl: Mapping[str, Any] | None = TTL_ON   # (7.610.00) voc-projects' TTL, as read
        self.calls: list[tuple[Any, ...]] = []

    def take(self, holder: str) -> None:
        """The lock's take, recorded; refused while another run holds it (``lock_held``)."""
        self.calls.append(('take', holder))
        if self.lock_held:
            raise migration_lock.MigrationLockHeld

    def put_freeze(self, row: Mapping[str, Any]) -> bool:
        self.calls.append(('put_freeze', dict(row)))
        return self.put_ok

    def delete_freeze(self, holder_prefix: str) -> bool:
        self.calls.append(('delete_freeze', holder_prefix))
        return self.delete_ok

    def store(self, script):
        return script.Store(
            default_holder=lambda: self.holder, meta=lambda _ws: self.meta, operator=lambda: OPERATOR,
            take_lock=self.take, release_lock=lambda holder: self.calls.append(('release', holder)),
            renew_lock=lambda holder: (self.calls.append(('renew', holder)), self.renew)[1],
            record_run=lambda holder, report: (self.calls.append(('record', holder, report.get('outcome')
                                                                  or report.get('reason'))), True)[1],
            freeze_row=lambda: self.freeze, mark_row=lambda: self.mark, put_freeze=self.put_freeze,
            delete_freeze=self.delete_freeze, longest_timeout=lambda: self.timeout,
            still_held=lambda _holder: not self.lock_held,
            sleep=lambda seconds: self.calls.append(('sleep', seconds)),
            projects_switch_on=lambda: list(self.switch_on), projects_ttl=lambda: self.ttl)

    def writes(self) -> list[tuple[Any, ...]]:
        return [call for call in self.calls if call[0] in ('take', 'put_freeze', 'delete_freeze', 'record')]


class DryRuns:
    """M1's answers in turn, each call's own lock holder recorded (the last answer repeats)."""

    def __init__(self, *answers: Mapping[str, Any]):
        self.answers, self.holders = list(answers) or [READY], []

    def __call__(self, own_holder: str | None = None) -> Mapping[str, Any]:
        self.holders.append(own_holder)
        return self.answers.pop(0) if len(self.answers) > 1 else self.answers[0]


def _freeze(script, store, dry_runs, *, apply=True):
    return script.freeze_step(store.store(script), dry_runs, apply=apply, holder=HOLDER, now=lambda: NOW)


def _unfreeze(script, store, *, apply=True):
    return script.unfreeze_step(store.store(script), apply=apply, holder=HOLDER, now=lambda: NOW)


# ── M1's precondition 7 for M3's own run ─────────────────────────────────────

def test_m1s_lock_check_passes_for_the_cut_overs_own_holder_alone(script):
    m1 = script.m1
    assert m1.migration_lock_check(lambda: HOLDER, own=HOLDER).passed is True
    assert m1.migration_lock_check(lambda: HOLDER, own=HOLDER).detail == "held by this cut-over's own run"
    for other in ('migration-m3-another', 'migration-m2-abc123', 'erasure-xyz'):
        assert m1.migration_lock_check(lambda other=other: other, own=HOLDER).passed is False
    assert m1.migration_lock_check(lambda: HOLDER).passed is False   # without ``own``, as before: any holder refuses
    assert m1.migration_lock_check(lambda: None, own=HOLDER).detail == 'free'


# ── freeze: the opening refusals, nothing written ────────────────────────────

def test_no_default_or_anothers_refuses_before_m1(script):
    dry = DryRuns()
    none, taken = FakeStore(holder=None), FakeStore(meta={'status': 'active', 'created_by': 'sub-1'})
    assert _freeze(script, none, dry)['reason'] == 'no_default'
    assert _freeze(script, taken, dry)['reason'] == 'default_taken'
    assert dry.holders == []
    assert none.writes() == []
    assert taken.writes() == []


def test_m1_not_ready_refuses_and_writes_nothing(script):
    store = FakeStore()
    report = _freeze(script, store, DryRuns({'status': 'refused', 'checks': [{'name': 'schedules', 'passed': False}]}))
    assert (report['status'], report['reason'], report['dry_run']['refused']) == (
        'refused', 'dry_run_refused', ['schedules'])
    assert store.writes() == []


def test_a_mark_already_set_refuses_the_freeze(script):
    store = FakeStore(mark={'migrated_to': OURS})
    assert _freeze(script, store, DryRuns())['reason'] == 'marked'
    assert store.writes() == []


def test_a_freeze_row_m3_did_not_write_refuses(script):
    store = FakeStore(freeze={**FREEZE_KEY, 'holder': 'someone-else'})
    assert _freeze(script, store, DryRuns())['reason'] == 'freeze_foreign'
    assert store.writes() == []


def test_an_unknown_function_timeout_refuses_before_the_lock(script):
    store = FakeStore(timeout=None)
    assert _freeze(script, store, DryRuns())['reason'] == 'timeout_unknown'
    assert store.writes() == []


def test_without_apply_it_says_the_freeze_and_its_wait_writing_nothing(script):
    store = FakeStore(timeout=900)
    report = _freeze(script, store, DryRuns(), apply=False)
    assert (report['status'], report['outcome'], report['wait_seconds'], report['workspace_id']) == (
        'ready', 'would_freeze', 900 + 2 * 30, OURS)
    assert store.writes() == []
    assert not [call for call in store.calls if call[0] == 'sleep']


def test_a_held_lock_refuses_and_puts_no_freeze(script):
    store = FakeStore(lock_held=True)
    assert _freeze(script, store, DryRuns())['reason'] == 'migration_lock'
    assert [call[0] for call in store.writes()] == ['take']


# ── freeze --apply ───────────────────────────────────────────────────────────

def test_apply_takes_the_lock_writes_the_row_waits_and_checks_again_under_its_own_holder(script):
    store, dry = FakeStore(timeout=900), DryRuns(READY, READY)
    report = _freeze(script, store, dry)
    assert (report['status'], report['outcome'], report['freeze_holder'], report['wait_seconds']) == (
        'ready', 'frozen', HOLDER, 960)
    assert report['under_freeze'] == {'status': 'ready', 'refused': []}
    assert dry.holders == [None, HOLDER]   # M1 before (no lock) and under the freeze (the lock its own)
    order = [call[0] for call in store.calls if call[0] in ('take', 'put_freeze', 'sleep', 'renew', 'release')]
    assert order[:2] == ['take', 'put_freeze']
    assert order[-1] == 'release'
    put = next(call[1] for call in store.calls if call[0] == 'put_freeze')
    assert {key: put[key] for key in ('pk', 'sk', 'holder', 'frozen_at')} == {
        **FREEZE_KEY, 'holder': HOLDER, 'frozen_at': NOW.isoformat()}
    # the row lifted before the release: no freeze row outlives the hold that keeps the erasure out
    kinds = [call[0] for call in store.calls]
    assert kinds.index('delete_freeze') < kinds.index('release')
    assert ('record', HOLDER, 'frozen') in store.calls


def test_the_wait_is_slept_in_parts_each_followed_by_a_renewal(script):
    store = FakeStore(timeout=900)
    _freeze(script, store, DryRuns())
    slept = [call[1] for call in store.calls if call[0] == 'sleep']
    assert sum(slept) == 960
    assert max(slept) <= script.RENEW_SECONDS
    assert len([call for call in store.calls if call[0] == 'renew']) == len(slept)


def test_a_renewal_that_finds_its_hold_lost_stops_frozen_named(script):
    store = FakeStore(renew=False)
    report = _freeze(script, store, DryRuns())
    assert (report['status'], report['reason']) == ('refused', 'lock_lost')
    kinds = [call[0] for call in store.calls]
    assert kinds.index('delete_freeze') < kinds.index('release')   # lifted before the release


def test_m1_refusing_under_the_freeze_keeps_the_freeze_and_names_the_checks(script):
    store = FakeStore()
    report = _freeze(script, store, DryRuns(READY, REFUSED_UNDER))
    assert (report['status'], report['reason']) == ('refused', 'refused_under_freeze')
    assert report['under_freeze'] == {'status': 'refused', 'refused': ['queues_empty']}
    # (its registered name is 7.431.00's: since M3-3 the freeze is lifted before the release, never kept unheld)
    kinds = [call[0] for call in store.calls]
    assert kinds.index('delete_freeze') < kinds.index('release')
    assert store.calls[-1][0] == 'release'


def test_a_freeze_put_that_loses_its_condition_refuses(script):
    store = FakeStore(put_ok=False)
    assert _freeze(script, store, DryRuns())['reason'] == 'freeze_foreign'
    assert store.calls[-1][0] == 'release'


def test_a_freeze_an_earlier_m3_run_left_is_resumed_without_a_second_put(script):
    store, dry = FakeStore(freeze=FREEZE_ROW), DryRuns(READY, READY)
    report = _freeze(script, store, dry)
    assert (report['outcome'], report['freeze_holder'], report['resumed']) == ('frozen', 'migration-m3-earlier', True)
    assert not [call for call in store.calls if call[0] == 'put_freeze']
    assert dry.holders == [None, HOLDER]   # as a first freeze: M1 before the lock, then under this run's own


def test_each_run_holds_the_lock_under_a_holder_of_its_own(script):
    first, second = script.new_holder(), script.new_holder()
    assert first != second
    assert first.startswith('migration-m3-')
    assert second.startswith(script.HOLDER_PREFIX)
    assert script.HOLDER_PREFIX.startswith(migration_lock.MIGRATION_HOLDER_PREFIX)


# ── unfreeze ─────────────────────────────────────────────────────────────────

def test_unfreeze_with_no_freeze_says_so_and_writes_nothing(script):
    store = FakeStore(freeze=None)
    report = _unfreeze(script, store)
    assert (report['status'], report['outcome']) == ('ready', 'not_frozen')
    assert store.writes() == []


def test_unfreeze_after_the_mark_refuses_naming_the_rollback(script):
    store = FakeStore(freeze=FREEZE_ROW, mark={'migrated_to': OURS})
    report = _unfreeze(script, store)
    assert (report['status'], report['reason']) == ('refused', 'marked')
    assert store.writes() == []


def test_unfreeze_never_lifts_a_freeze_m3_did_not_write(script):
    store = FakeStore(freeze={**FREEZE_KEY, 'holder': 'someone-else'})
    assert _unfreeze(script, store)['reason'] == 'freeze_foreign'
    assert store.writes() == []


def test_unfreeze_without_apply_says_it_would_lift(script):
    store = FakeStore(freeze=FREEZE_ROW)
    assert _unfreeze(script, store, apply=False)['outcome'] == 'would_unfreeze'
    assert store.writes() == []


def test_unfreeze_apply_deletes_the_row_under_the_lock_and_records_the_run(script):
    store = FakeStore(freeze=FREEZE_ROW)
    report = _unfreeze(script, store)
    assert (report['status'], report['outcome']) == ('ready', 'unfrozen')
    assert [call[0] for call in store.calls if call[0] in ('take', 'delete_freeze', 'release')] == [
        'take', 'delete_freeze', 'release']
    assert ('delete_freeze', script.HOLDER_PREFIX) in store.calls
    assert ('record', HOLDER, 'unfrozen') in store.calls


def test_unfreeze_with_the_lock_held_refuses_and_deletes_nothing(script):
    store = FakeStore(freeze=FREEZE_ROW, lock_held=True)
    assert _unfreeze(script, store)['reason'] == 'migration_lock'
    assert not [call for call in store.calls if call[0] == 'delete_freeze']


# ── the freeze row against moto, read by the jobs' own reader ────────────────

@mock_aws
def test_the_row_is_put_once_read_as_frozen_by_the_jobs_and_deleted_only_as_m3s(script):
    workspaces = create_pk_sk_table('voc-workspaces', boto3.resource('dynamodb', region_name='us-east-1'))
    row = script.freeze_row_for(HOLDER, NOW, release='7.432.0', operator=OPERATOR)
    assert script.put_freeze_row(workspaces, row) is True
    assert script.put_freeze_row(workspaces, {**row, 'holder': 'migration-m3-another'}) is False   # one freeze only
    assert deployment_frozen(workspaces) is True
    assert script.read_freeze_row(workspaces)['holder'] == HOLDER
    workspaces.put_item(Item={**FREEZE_KEY, 'holder': 'someone-else'})
    assert script.delete_freeze_row(workspaces, script.HOLDER_PREFIX) is False   # not M3's: kept
    assert deployment_frozen(workspaces) is True
    workspaces.put_item(Item=row)
    assert script.delete_freeze_row(workspaces, script.HOLDER_PREFIX) is True
    assert deployment_frozen(workspaces) is False


def test_the_longest_timeout_is_read_from_the_stacks_functions(script):
    configs = {'fn-a': {'Timeout': 30}, 'fn-b': {'Timeout': 900}, 'fn-c': {'Timeout': 120}}

    class Lambdas:
        def get_function_configuration(self, FunctionName):
            return configs[FunctionName]

    resources = [{'ResourceType': 'AWS::Lambda::Function', 'PhysicalResourceId': name} for name in configs]
    resources.append({'ResourceType': 'AWS::SQS::Queue', 'PhysicalResourceId': 'q'})
    assert script.longest_function_timeout(Lambdas(), resources) == 900
    assert script.longest_function_timeout(Lambdas(), [resources[-1]]) is None


SWITCH_ON = ['voc-api-a: the switch is on']  # the switch-on line a function reports, in a store and in its refusal
REFUSED_SWITCH_ON = ('refused', 'projects_switch_on', SWITCH_ON)  # (status, reason, switch_on) of that refusal


def _status_reason_switch(report: dict) -> tuple:
    """A report's status, reason and switch_on fields, in that order (None for one it lacks)."""
    return report.get('status'), report.get('reason'), report.get('switch_on')


@pytest.mark.parametrize('apply', [True, False], ids=['apply', 'dry-run'])
def test_unfreeze_refuses_while_a_function_carries_the_projects_switch(script, apply):
    """(7.603.00) A freeze lifted with the switch on would leave the deployment serving nobody's keys (a rollback stopped
    before its lift leaves exactly unfreeze's state): refused, named, the freeze kept."""
    store = FakeStore(freeze=FREEZE_ROW)
    store.switch_on = list(SWITCH_ON)

    report = _unfreeze(script, store, apply=apply)

    assert _status_reason_switch(report) == REFUSED_SWITCH_ON, report
    assert store.writes() == []


def test_a_freeze_taken_or_resumed_with_the_projects_switch_on_is_refused_before_any_lock(script):
    """(7.603.00, the lift's round 3) A rollback stopped before its lift leaves no mark, M3's freeze and the switch on:
    a run (or freeze) from there would lift the freeze on any stop before the mark. Refused, named, nothing written."""
    store = FakeStore(freeze=FREEZE_ROW)
    store.switch_on = list(SWITCH_ON)

    report = _freeze(script, store, DryRuns())

    assert _status_reason_switch(report) == REFUSED_SWITCH_ON, report
    assert store.writes() == []


def test_a_run_that_stops_before_its_mark_keeps_the_freeze_while_the_switch_is_on(script):
    """(7.603.00) The switch deployed during the run (before its mark): the run's end keeps the row rather than lift it
    into nobody's keys; unfreeze lifts it after a redeploy without it."""
    store = FakeStore(freeze=FREEZE_ROW)
    store.switch_on = ['voc-api-a: the switch is on']   # deployed during the run

    lifted, why = script._lift(store.store(script), 'migration-m3-run1')

    assert (lifted, why) == (False, 'kept_projects_switch_on')
    assert ('delete_freeze', 'migration-m3-') not in store.calls


def test_the_stores_ttl_reader_reads_voc_projects_own(script):
    """(7.610.00) ``store_for``'s ``projects_ttl``: DescribeTimeToLive of the deployment's voc-projects, as M1 reads it
    (the other tables named carry none)."""
    with mock_aws():
        dynamodb = boto3.resource('dynamodb', region_name='us-east-1')
        for name in ('voc-projects', 'voc-workspaces'):
            create_pk_sk_table(name)
        aws = type('Aws', (), {'resource': staticmethod(lambda _name: dynamodb)})()
        deployment = type('Deployment', (), {'tables': {'projects': 'voc-projects', 'workspaces': 'voc-workspaces'}})()
        read = script.projects_ttl_reader(aws, deployment)
        assert read()['TimeToLiveStatus'] == 'DISABLED'
        dynamodb.meta.client.update_time_to_live(TableName='voc-projects', TimeToLiveSpecification={
            'Enabled': True, 'AttributeName': 'ttl'})
        assert read() == TTL_ON


def test_an_unwired_ttl_read_refuses_resume_and_the_rollback_by_name(script):
    """(7.610.00) A store that cannot read voc-projects' TTL refuses (resume before step 7; the rollback names it),
    never reads as on, its code ``no_description``."""
    store = script.Store(**{name: (lambda *_a: None) for name in (
        'default_holder', 'meta', 'operator', 'take_lock', 'release_lock', 'renew_lock', 'record_run', 'freeze_row',
        'mark_row', 'put_freeze', 'delete_freeze', 'longest_timeout', 'still_held')})
    assert script.ttl_refusal(store) == {'status': 'refused', 'reason': 'projects_ttl_on',
                                         'ttl_detail': 'not read: DescribeTimeToLive answered no description',
                                         'ttl_status': 'no_description'}
