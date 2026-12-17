"""The owner's item 1, release (ii): the operator's command that starts voc-retention's ``erase_gone_copies``
(scripts/workspaces/erase_gone_copies.py). Its opening checks, each refusing by name with nothing written; a dry run
counting, writing nothing; an apply putting the job's queued row and invoking the worker with the mode's event (the
worker's own reader takes it: jobs/retention/gone_copies.py ``parse_event``), its run recorded; a failed invoke or an
AWS fault said by name; the status step reading the job's outcome. On a store of fakes, and through ``store_for`` on
moto's tables with fake Lambda and STS clients (the mode itself: jobs/retention/test/test_erase_gone_copies.py).
"""
from __future__ import annotations

import json
from datetime import UTC, datetime
from types import SimpleNamespace
from typing import Any, Final

import boto3
import pytest
from botocore.exceptions import ClientError
from moto import mock_aws

from jobs.retention import gone_copies
from shared import gone_labels
from shared.platform_workspaces import create_default
from shared.test.migrate_scripts import LOADED_BY_MIGRATE_COPY, loaded_script
from shared.test.moto_tables import create_pk_sk_table
from shared.test.repo_paths import repo_root

WS: Final = 'ws_01M98602E47SBH5HYT2TQGZP8M'
NOW: Final = datetime(2026, 12, 15, 12, 0, tzinfo=UTC)
DELTA: Final = 'migration-m3-run1'
JOB: Final = 'eg_0123456789ab'
HOLDER: Final = 'migration-m3-erase-abc'
OPERATOR: Final = 'arn:aws:sts::111122223333:assumed-role/Operator'
COUNTS: Final = {'families': {'silver': {'gone': 2, 'would_erase': 1, 'gone_not_erased': 1, 'gone_unlabelled': 0}},
                 'more': False}


@pytest.fixture(scope='module')
def command():
    yield from loaded_script('erase_gone_copies', repo_root() / 'scripts' / 'workspaces' / 'erase_gone_copies.py',
                             (*LOADED_BY_MIGRATE_COPY, 'migrate_hold_alarm'))


#: The count's faults by name: gone_copies.py's record fault, and the gone rule's own (shared/gone_labels.py).
COUNT_FAULTS: dict[str, type[Exception]] = {'RecordMissing': gone_copies.RecordMissing,
                                            'TombstonesUnreadable': gone_labels.TombstonesUnreadable,
                                            'SourceRunsTooMany': gone_labels.SourceRunsTooMany}

class World:
    """A store of fakes: what each reader answers, and every write and invoke, in order."""

    def __init__(self) -> None:
        self.frozen, self.status = False, 'migrating'
        self.default: str | None = WS
        self.retention: tuple[str, str | None] | None = ('voc-retention', '7.611.0')
        self.writes: list[tuple[str, Any]] = []
        self.counted_with: list[tuple[str, str, int]] = []
        self.invoke_fault = self.put_fault = False
        self.row: dict[str, Any] | None = None
        #: Whether M3 recorded the pass (a checkpoint of it in default's partition), and each read's arguments.
        self.recorded = True
        self.recorded_with: list[tuple[str, str]] = []
        #: The count's fault, raised by its name (gone_copies.py's record fault, or the gone rule's own,
        #: shared/gone_labels.py).
        self.count_fault: str | None = None

    def counted(self, ws: str, delta: str, cap: int) -> dict[str, Any]:
        self.counted_with.append((ws, delta, cap))
        if self.count_fault:
            raise COUNT_FAULTS[self.count_fault]('silver')
        return COUNTS

    def put_job(self, row: Any) -> None:
        if self.put_fault:
            raise ClientError({'Error': {'Code': 'ProvisionedThroughputExceededException', 'Message': 'x'}}, 'PutItem')
        self.writes.append(('job', dict(row)))

    def invoke(self, function: str, event: Any) -> None:
        if self.invoke_fault:
            raise ClientError({'Error': {'Code': 'TooManyRequestsException', 'Message': 'x'}}, 'Invoke')
        self.writes.append(('invoke', (function, dict(event))))

    def fail_job(self, ws: str, job_id: str, why: str) -> bool:
        self.writes.append(('fail', (ws, job_id, why)))
        return True

    def store(self, command) -> Any:
        return command.Store(
            frozen=lambda: self.frozen, default_holder=lambda: self.default,
            meta=lambda ws: {'status': self.status} if ws == WS else None, counted=self.counted,
            retention=lambda: self.retention, put_job=self.put_job, invoke=self.invoke, new_job_id=lambda: JOB,
            fail_job=self.fail_job, job=lambda ws, job_id: self.row if (ws, job_id) == (WS, JOB) else None,
            operator=lambda: OPERATOR,
            record_run=lambda holder, report: self.writes.append(('run', (holder, report))) is None,
            pass_recorded=lambda ws, delta: (self.recorded_with.append((ws, delta)), self.recorded)[1])


def _run(command, world: World, *, apply: bool = False, delta: str = DELTA, basis: str = 'Art. 17 request',
         max_pages: int = 50) -> dict[str, Any]:
    return command.erase_gone_copies_step(world.store(command), apply=apply, delta=delta, legal_basis=basis,
                                          holder=HOLDER, now=lambda: NOW, max_pages=max_pages)


def test_a_dry_run_counts_and_writes_nothing(command):
    world = World()
    report = _run(command, world, max_pages=7)
    assert (report['status'], report['outcome'], report['families'], report['more']) == (
        'ready', 'would_erase', COUNTS['families'], False)
    assert (world.counted_with, world.writes) == ([(WS, DELTA, 7)], [])
    assert 'job_id' not in report


def test_an_apply_queues_the_job_invokes_the_worker_with_the_modes_event_and_records_its_run(command):
    world = World()
    report = _run(command, world, apply=True, basis='  Art. 17 request ')
    assert (report['status'], report['outcome'], report['job_id'], report['operator']) == (
        'ready', 'started', JOB, OPERATOR)
    (kind, row), (invoked, (function, event)), (ran, (holder, recorded)) = world.writes
    assert (kind, invoked, ran, function, holder) == ('job', 'invoke', 'run', 'voc-retention', HOLDER)
    assert row == {'pk': f'WS#{WS}#JOB#erasure', 'sk': JOB, 'job_id': JOB, 'status': 'queued', 'workspace_id': WS,
                   'kind': gone_copies.MODE, 'delta': DELTA, 'legal_basis': 'Art. 17 request',
                   'started_by': OPERATOR, 'created_at': NOW.isoformat()}
    assert event == {'mode': gone_copies.MODE, 'workspace_id': WS, 'delta': DELTA, 'job_id': JOB}
    parsed = gone_copies.parse_event(event)
    assert parsed is not None
    assert (parsed['workspace_id'], parsed['delta'], parsed['job_id'], parsed['generation']) == (WS, DELTA, JOB, 0)
    assert recorded == {key: value for key, value in report.items() if key != 'run_recorded'}
    assert report['run_recorded'] is True


@pytest.mark.parametrize('case', ['frozen', 'no_default', 'active', 'bad_delta', 'no_basis', 'long_basis',
                                  'personal_basis', 'no_retention', 'old_retention'])
def test_each_opening_check_refuses_by_name_with_nothing_written(command, case):
    world = World()
    changes: dict[str, Any] = {'apply': True}
    if case == 'frozen':
        world.frozen = True
    elif case == 'no_default':
        world.default = None
    elif case == 'active':
        world.status = 'active'
    elif case == 'bad_delta':
        changes['delta'] = 'a#b'
    elif case in ('no_basis', 'long_basis', 'personal_basis'):
        changes['basis'] = {'no_basis': '   ', 'long_basis': 'x' * 301,
                            'personal_basis': 'request from someone@example.com'}[case]
    elif case == 'no_retention':
        world.retention = None
    else:
        world.retention = ('voc-retention', '7.610.0')
    report = _run(command, world, **changes)
    reason = {'frozen': 'frozen', 'no_default': 'no_default', 'active': 'default_not_migrating',
              'bad_delta': 'bad_delta', 'no_basis': 'no_legal_basis', 'long_basis': 'no_legal_basis',
              'personal_basis': 'no_legal_basis',
              'no_retention': 'no_retention', 'old_retention': 'retention_too_old'}[case]
    assert (report['status'], report['reason']) == ('refused', reason)
    assert [kind for kind, _ in world.writes] == ['run']   # only the applied run's own record


@pytest.mark.parametrize(('version', 'runs'), [
    ('7.611.0', True), ('7.612.4', True), ('8.0.0', True), ('7.610.9', False), ('7.611.0-rc', False),
    (None, False), ('', False), ('v7.611.0', False),
])
def test_only_a_worker_at_the_first_release_that_runs_the_mode_or_later_is_invoked(command, version, runs):
    assert command.runs_the_mode(version) is runs


def test_a_failed_invoke_fails_the_row_it_put_and_says_so(command):
    world = World()
    world.invoke_fault = True
    report = _run(command, world, apply=True)
    assert (report['status'], report['reason'], report['error_code'], report['job_id'], report['job_failed']) == (
        'error', 'invoke_failed', 'TooManyRequestsException', JOB, True)
    assert [kind for kind, _ in world.writes] == ['job', 'fail', 'run']
    assert world.writes[1][1] == (WS, JOB, 'Stopped: invoke_failed')


def test_a_dry_runs_refusal_writes_nothing_at_all(command):
    world = World()
    world.frozen = True
    report = _run(command, world)
    assert (report['status'], report['reason'], world.writes, world.counted_with) == ('refused', 'frozen', [], [])


@pytest.mark.parametrize('fault', ['RecordMissing', 'TombstonesUnreadable', 'SourceRunsTooMany'])
def test_records_or_tombstones_it_cannot_read_are_named_by_their_type(command, fault):
    world = World()
    world.count_fault = fault
    report = _run(command, world, apply=True)
    assert (report['status'], report['error_code']) == ('error', fault)
    assert [kind for kind, _ in world.writes] == ['run']


@pytest.mark.parametrize('case', ['found', 'no_job', 'bad_job', 'no_default'])
def test_the_status_step_reads_the_jobs_outcome_and_counts_only(command, case):
    world = World()
    world.row = {'pk': f'WS#{WS}#JOB#erasure', 'sk': JOB, 'status': 'failed', 'error': 'Stopped: frozen',
                 'gone_copies_erased': 0, 'legal_basis': 'Art. 17 request', 'started_by': OPERATOR}
    job = 'eg_bad' if case == 'bad_job' else ('eg_ba9876543210' if case == 'no_job' else JOB)
    if case == 'no_default':
        world.default = None
    report = command.status_step(world.store(command), job_id=job, now=lambda: NOW)
    if case == 'found':
        assert (report['status'], report['outcome']) == ('ready', 'failed')
        assert report['job'] == {'status': 'failed', 'error': 'Stopped: frozen', 'gone_copies_erased': 0}
    else:
        reason = {'no_job': 'no_job', 'bad_job': 'bad_job', 'no_default': 'no_default'}[case]
        assert (report['status'], report['reason']) == ('refused', reason)
    assert world.writes == []


def test_a_row_that_cannot_be_put_invokes_nothing(command):
    world = World()
    world.put_fault = True
    report = _run(command, world, apply=True)
    assert (report['status'], report['error_code']) == ('error', 'ProvisionedThroughputExceededException')
    assert [kind for kind, _ in world.writes] == ['run']


class FakeLambda:
    """voc-retention's configuration (its APP_VERSION) and every invoke made, or ``fault`` raised."""

    def __init__(self) -> None:
        self.invokes: list[dict[str, Any]] = []
        self.asked: list[str] = []
        self.fault = False
        self.version = '7.612.0'

    def get_function_configuration(self, *, FunctionName: str) -> dict[str, Any]:
        self.asked.append(FunctionName)
        return {'Environment': {'Variables': {'APP_VERSION': self.version, 'OTHER': 'x'}}}

    def invoke(self, **asked: Any) -> dict[str, Any]:
        if self.fault:
            raise ClientError({'Error': {'Code': 'TooManyRequestsException', 'Message': 'x'}}, 'Invoke')
        self.invokes.append(asked)
        return {'StatusCode': 202}


class FakeAws:
    """moto's DynamoDB, a fake Lambda and an STS answering the operator's identity."""

    def __init__(self, resource: Any, functions: FakeLambda) -> None:
        self.dynamodb, self.functions = resource, functions

    def resource(self, name: str) -> Any:
        assert name == 'dynamodb'
        return self.dynamodb

    def client(self, name: str) -> Any:
        if name == 'lambda':
            return self.functions
        assert name == 'sts'
        return SimpleNamespace(get_caller_identity=lambda: {'Arn': OPERATOR, 'Account': '111122223333'})


@pytest.fixture
def wired():
    with mock_aws():
        resource = boto3.resource('dynamodb', region_name='us-east-1')
        workspaces, aggregates = create_pk_sk_table('ws', resource), create_pk_sk_table('agg', resource)
        ws = create_default(workspaces, '2025-01-01T00:00:00+00:00')
        # M3's run of the pass: its checkpoint of one family, no page (the command refuses a pass with none)
        checkpoint = gone_copies.CHECKPOINT_SK.format(family='silver', delta=DELTA)
        workspaces.put_item(Item={'pk': f'WS#{ws}', 'sk': checkpoint, 'pages': 0, 'done': True})
        deployment = SimpleNamespace(
            tables={'workspaces': 'ws'}, family_tables={'voc-aggregates': 'agg'},
            resources=[{'ResourceType': 'AWS::Lambda::Function', 'LogicalResourceId': 'RetentionWorkerRetention9A',
                        'PhysicalResourceId': 'voc-retention-fn'}])
        functions = FakeLambda()
        yield SimpleNamespace(aws=FakeAws(resource, functions), deployment=deployment, ws=ws, aggregates=aggregates,
                              functions=functions)


def test_the_boto3_wiring_puts_a_new_row_invokes_asynchronously_and_reads_the_workers_version(command, wired):
    store = command.store_for(wired.aws, wired.deployment, now=lambda: NOW)
    report = command.erase_gone_copies_step(store, apply=True, delta=DELTA, legal_basis='Art. 17 request',
                                            holder=HOLDER, now=lambda: NOW, max_pages=5)
    assert (report['status'], report['outcome'], report['workspace_id']) == ('ready', 'started', wired.ws)
    job = report['job_id']
    (asked,) = wired.functions.invokes
    assert wired.functions.asked == ['voc-retention-fn']   # the stacks' worker, its version read
    assert (asked['FunctionName'], asked['InvocationType']) == ('voc-retention-fn', 'Event')
    assert json.loads(asked['Payload']) == {'mode': gone_copies.MODE, 'workspace_id': wired.ws, 'delta': DELTA,
                                            'job_id': job}
    key = {'pk': f'WS#{wired.ws}#JOB#erasure', 'sk': job}
    assert wired.aggregates.get_item(Key=key)['Item']['status'] == 'queued'
    with pytest.raises(ClientError, match='ConditionalCheckFailed'):   # a job's row is put on a new key only
        command.put_job(wired.aggregates, {**key, 'status': 'queued'})
    status = command.status_step(store, job_id=job, now=lambda: NOW)
    assert (status['outcome'], status['job']['delta'], 'legal_basis' in status['job']) == ('queued', DELTA, False)


def test_the_boto3_wiring_fails_the_row_of_a_failed_invoke_only_while_queued(command, wired):
    wired.functions.fault = True
    store = command.store_for(wired.aws, wired.deployment, now=lambda: NOW)
    report = command.erase_gone_copies_step(store, apply=True, delta=DELTA, legal_basis='Art. 17 request',
                                            holder=HOLDER, now=lambda: NOW, max_pages=5)
    assert (report['reason'], report['job_failed']) == ('invoke_failed', True)
    key = {'pk': f'WS#{wired.ws}#JOB#erasure', 'sk': report['job_id']}
    row = wired.aggregates.get_item(Key=key)['Item']
    assert (row['status'], row['error']) == ('failed', 'Stopped: invoke_failed')
    wired.aggregates.update_item(Key=key, UpdateExpression='SET #s = :r', ExpressionAttributeNames={'#s': 'status'},
                                 ExpressionAttributeValues={':r': 'running'})
    assert command.fail_job(wired.aggregates, wired.ws, report['job_id'], 'x', NOW.isoformat()) is False


def test_the_boto3_wiring_refuses_a_worker_its_configuration_reads_too_old(command, wired):
    wired.functions.version = '7.610.0'
    store = command.store_for(wired.aws, wired.deployment, now=lambda: NOW)
    report = command.erase_gone_copies_step(store, apply=True, delta=DELTA, legal_basis='Art. 17 request',
                                            holder=HOLDER, now=lambda: NOW, max_pages=5)
    assert (report['status'], report['reason'], report['retention_version']) == (
        'refused', 'retention_too_old', '7.610.0')
    assert (wired.functions.asked, wired.functions.invokes) == (['voc-retention-fn'], [])
    assert wired.aggregates.scan()['Items'][0]['pk'] == 'MIGRATION#runs'   # only the run's own record


@pytest.mark.parametrize('apply', [True, False], ids=['apply', 'dry-run'])
def test_a_pass_m3_never_recorded_is_refused_by_name_before_the_count(command, apply):
    """(7.612.00) A well-formed pass that no M3 run recorded (no checkpoint of it in default's partition) refuses
    ``delta_not_recorded``, read only, before the count: never a dry run that finds nothing, nor a job of nothing."""
    world = World()
    world.recorded = False

    report = _run(command, world, apply=apply)

    assert (report.get('status'), report.get('reason'), report.get('delta')) == (
        'refused', 'delta_not_recorded', DELTA)
    assert (world.recorded_with, world.counted_with) == ([(WS, DELTA)], [])
    assert [kind for kind, _ in world.writes] == (['run'] if apply else [])   # an applied run's own record only


def test_an_unwired_store_reads_no_pass_as_recorded(command):
    assert command.Store().pass_recorded(WS, DELTA) is False


def test_the_boto3_wiring_refuses_a_pass_no_m3_run_recorded(command, wired):
    """Through ``store_for`` on moto: another pass than the one M3 recorded refuses, nothing put, nothing invoked."""
    store = command.store_for(wired.aws, wired.deployment, now=lambda: NOW)

    report = command.erase_gone_copies_step(store, apply=True, delta='migration-m3-run2', legal_basis='Art. 17',
                                            holder=HOLDER, now=lambda: NOW, max_pages=5)

    assert (report.get('status'), report.get('reason')) == ('refused', 'delta_not_recorded')
    assert wired.functions.invokes == []
    assert [row['pk'] for row in wired.aggregates.scan()['Items']] == ['MIGRATION#runs']   # no job row put


@pytest.fixture
def checkpoints():
    """voc-workspaces on moto, and a writer of M3's checkpoint of a family in a pass of default's partition."""
    with mock_aws():
        workspaces = create_pk_sk_table('ws', boto3.resource('dynamodb', region_name='us-east-1'))

        def write(family: str, delta: str = DELTA, ws: str = WS) -> None:
            workspaces.put_item(Item={'pk': f'WS#{ws}', 'pages': 0, 'done': True,
                                      'sk': gone_copies.CHECKPOINT_SK.format(family=family, delta=delta)})

        yield SimpleNamespace(table=workspaces, write=write)


@pytest.mark.parametrize('family', gone_copies.FAMILIES)
def test_a_pass_is_recorded_by_any_familys_checkpoint_of_it(command, checkpoints, family):
    """(7.612.00) ``pass_recorded``: M3's checkpoint of the pass in any family (the key the job reads), each by its own
    key, what the command refuses ``delta_not_recorded`` without."""
    assert command.pass_recorded(checkpoints.table, WS, DELTA) is False
    checkpoints.write(family)
    assert command.pass_recorded(checkpoints.table, WS, DELTA) is True


def test_another_passes_or_workspaces_checkpoint_never_records_this_one(command, checkpoints):
    checkpoints.write('silver', delta='migration-m3-run2')
    checkpoints.write('silver', ws='ws_01J0000000000000000000000Z')
    assert command.pass_recorded(checkpoints.table, WS, DELTA) is False
