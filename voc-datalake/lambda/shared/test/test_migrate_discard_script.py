"""``scripts/workspaces/migrate_discard.py``: M4's discard of the migration's default (docs/multi-workspace.md,
"Rollback, the 30 days, the cleanup and the discard").

Each refusal, in the dry run and again in the apply (an apply reviewed while nothing stood, then refused by what
changed since), over an injected store; the apply's review gates; then one dry run and one apply against moto
through the script's own boto3 wiring (``store_for``), read back from the tables. The script is loaded by path.
"""
from __future__ import annotations

import json
import os
from collections.abc import Callable, Iterator, Mapping
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path
from types import ModuleType, SimpleNamespace
from typing import Any
from unittest.mock import MagicMock, patch

import boto3
import pytest
from botocore.exceptions import ClientError, EndpointConnectionError
from moto import mock_aws

from shared import migration_lock, workspace_deletes
from shared.exceptions import ConflictError, ServiceError
from shared.test.migrate_scripts import LOADED_BY_MIGRATE_COPY, OPERATOR_ARN, loaded_script
from shared.test.moto_tables import create_pk_sk_table
from shared.test.repo_paths import repo_root

_SCRIPT = repo_root() / 'scripts' / 'workspaces' / 'migrate_discard.py'
NOW = datetime(2026, 12, 8, 22, 0, tzinfo=UTC)
WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
OPERATOR = 'arn:aws:iam::111122223333:role/Operator'
BASIS = 'The controller abandons the copy it made (M4 discard, ticket 88)'
ON = {'WORKSPACE_HARD_DELETE': 'true'}


@pytest.fixture(scope='module')
def script() -> Iterator[ModuleType]:
    yield from loaded_script('migrate_discard', _SCRIPT, (*LOADED_BY_MIGRATE_COPY, 'migrate_discard', 'reviewed_run'))


class Fake:
    """A deployment the store reads: every refusal absent until a test sets it."""

    def __init__(self) -> None:
        self.holder: str | None = WS
        self.status = 'migrating'
        self.mark: Mapping[str, Any] | None = None
        self.freeze: Mapping[str, Any] | None = None
        self.lock: str | None = None
        self.env: Mapping[str, str] | None = dict(ON)
        self.job: Mapping[str, Any] | None = None
        self.engineering = False
        self.request = MagicMock(return_value={'status': 'waiting'})
        self.runs: list[tuple[str, Mapping[str, Any]]] = []

    def store(self, script: ModuleType) -> Any:
        return script.Store(
            default_holder=lambda: self.holder, meta=lambda _ws: {'status': self.status},
            mark_row=lambda: self.mark, freeze_row=lambda: self.freeze, lock_holder=lambda: self.lock,
            delete_job_env=lambda: self.env, delete_job=lambda _ws: self.job,
            records=lambda _ws: {'voc-feedback': 3}, engineering_deployed=lambda: self.engineering,
            operator=lambda: OPERATOR, request=self.request,
            record_run=lambda holder, report: self.runs.append((holder, report)) is None)


def _discarded_before(fake: Fake) -> None:
    """An earlier discard's default: its job a discard's (failed, to resume), default reading deleting, which says
    less (read before not_migrating)."""
    fake.job = {'status': 'failed', 'discard': True}
    fake.status = 'deleting'


#: Each refusal: how the deployment shows it, and its name.
REFUSALS: dict[str, Callable[[Fake], None]] = {
    'no_default': lambda fake: setattr(fake, 'holder', None),
    'already_discarded': _discarded_before,
    'not_migrating': lambda fake: setattr(fake, 'status', 'active'),
    'marked': lambda fake: setattr(fake, 'mark', {'migrated_to': WS}),
    'frozen': lambda fake: setattr(fake, 'freeze', {'holder': 'migration-m3-x'}),
    'migration_lock': lambda fake: setattr(fake, 'lock', 'migration-m3-abc'),
    'hard_delete_off': lambda fake: setattr(fake, 'env', None),
    'engineering_scope': lambda fake: setattr(fake, 'env', {**ON, 'ENGINEERING_WORKSPACE': WS}),
    # The engineering agents' table there, the delete job given none of it (no -c engineeringWorkspace).
    'engineering_copies_unreached': lambda fake: setattr(fake, 'engineering', True),
    'delete_running': lambda fake: setattr(fake, 'job', {'status': 'running'}),
}


def _dry_run(script: ModuleType, fake: Fake) -> dict[str, Any]:
    return script.dry_run_step(fake.store(script), lambda: NOW)


def _reviewed(script: ModuleType, tmp_path: Path, fake: Fake, **review: Any) -> tuple[Any, Path]:
    """A ready dry run's report written for review, and the apply's review of it."""
    report = _dry_run(script, fake)
    assert report['status'] == 'ready'
    path = tmp_path / 'discard.json'
    sha = script.reviewed_run.write_report(path, report, command='discard', target=WS)
    arguments = {'reviewer': 'CR-1234', 'legal_basis': BASIS, 'confirm_slug': 'default', 'report_sha256': sha,
                 **review}
    return script.Review(report=path, **arguments), path


def _apply(script: ModuleType, fake: Fake, review: Any) -> dict[str, Any]:
    return script.apply_step(fake.store(script), review, lambda: NOW)


def _dry_run_refused(script: ModuleType, reason: str) -> None:
    """The dry run with ``reason``'s refusal standing: refused by that name, nothing requested or recorded."""
    fake = Fake()
    REFUSALS[reason](fake)
    report = _dry_run(script, fake)
    assert (report['status'], report['reason']) == ('refused', reason)
    assert (fake.request.call_count, fake.runs) == (0, [])


def _apply_refused(script: ModuleType, tmp_path: Path, reason: str, named: str | None = None) -> None:
    """An apply reviewed while nothing stood, then ``reason``'s refusal set: refused (as ``named``, else by that
    name), nothing requested or recorded."""
    fake = Fake()
    review, _ = _reviewed(script, tmp_path, fake)
    REFUSALS[reason](fake)
    report = _apply(script, fake, review)
    assert (report['status'], report['reason']) == ('refused', named or reason)
    assert (fake.request.call_count, fake.runs) == (0, [])


class TestTheDryRun:
    def test_ready_it_names_default_and_its_records_and_requests_nothing(self, script):
        fake = Fake()
        report = _dry_run(script, fake)
        assert (report['status'], report['outcome'], report['workspace_id']) == ('ready', 'would_discard', WS)
        assert (report['records'], report['applied']) == ({'voc-feedback': 3}, False)
        assert (fake.request.call_count, fake.runs) == (0, [])

    # One test per refusal (the roadmap gate registers one entry per test function): each red on its own break.
    def test_no_default_is_refused_named(self, script):
        _dry_run_refused(script, 'no_default')

    def test_a_default_already_discarded_is_refused_named_with_its_jobs_status(self, script):
        _dry_run_refused(script, 'already_discarded')
        fake = Fake()
        REFUSALS['already_discarded'](fake)
        assert _dry_run(script, fake)['job_status'] == 'failed'  # resume it: never a second request

    def test_a_default_not_migrating_is_refused_named(self, script):
        _dry_run_refused(script, 'not_migrating')

    def test_a_mark_is_refused_named(self, script):
        _dry_run_refused(script, 'marked')

    def test_a_freeze_is_refused_named(self, script):
        _dry_run_refused(script, 'frozen')

    def test_the_migration_lock_held_by_m3_is_refused_named(self, script):
        _dry_run_refused(script, 'migration_lock')

    def test_the_hard_delete_off_is_refused_named(self, script):
        _dry_run_refused(script, 'hard_delete_off')

    def test_the_engineering_scopes_workspace_is_refused_named(self, script):
        _dry_run_refused(script, 'engineering_scope')

    def test_engineering_copies_the_delete_cannot_reach_are_refused_named(self, script):
        _dry_run_refused(script, 'engineering_copies_unreached')

    def test_a_delete_job_whose_engineering_table_is_another_ids_is_refused_too(self, script):
        """-c engineeringWorkspace naming another id gives the job a table that reaches only that id's copies, never
        default's: refused as unreached (the review's finding on 7.518.00's rebuild)."""
        fake = Fake()
        fake.engineering = True
        fake.env = {**ON, 'ENGINEERING_TABLE': 'voc-engineering-test',
                    'ENGINEERING_WORKSPACE': 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9'}
        report = _dry_run(script, fake)
        assert (report['status'], report['reason']) == ('refused', 'engineering_copies_unreached')
        assert (fake.request.call_count, fake.runs) == (0, [])

    @pytest.mark.parametrize(('named', 'ready'), [(WS, True), ('ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9', False)],
                             ids=['default', 'another-id'])
    def test_with_the_engineering_agents_only_a_discard_grant_of_defaults_id_is_ready(self, script, named, ready):
        """The owner's decision 4 (2026-12-09): -c discardWorkspace=<default's id> gives the delete job default's
        engineering grants and names that id; one naming another id reaches only that id's copies."""
        fake = Fake()
        fake.engineering = True
        fake.env = {**ON, 'ENGINEERING_TABLE': 'voc-engineering-test',
                    workspace_deletes.DISCARD_ENGINEERING_ENV: named}
        report = _dry_run(script, fake)
        assert (report['status'], report.get('reason')) == (
            ('ready', None) if ready else ('refused', 'engineering_copies_unreached'))

    def test_without_the_engineering_agents_nothing_engineering_is_refused(self, script):
        fake = Fake()
        fake.env = {**ON, 'ENGINEERING_TABLE': 'voc-engineering-test'}
        assert _dry_run(script, fake)['status'] == 'ready'

    def test_a_delete_already_running_is_refused_named(self, script):
        _dry_run_refused(script, 'delete_running')

    def test_the_discards_own_hold_is_not_another_holder(self, script):
        fake = Fake()
        fake.lock = workspace_deletes.discard_holder(WS, 'f00d')
        assert _dry_run(script, fake)['status'] == 'ready'

    def test_a_finished_delete_of_default_is_not_running(self, script):
        fake = Fake()
        fake.job = {'status': 'cancelled'}
        assert _dry_run(script, fake)['status'] == 'ready'


class TestTheApply:
    def test_reviewed_it_requests_the_discard_with_the_review_and_records_the_run(self, script, tmp_path):
        fake = Fake()
        review, path = _reviewed(script, tmp_path, fake)
        report = _apply(script, fake, review)

        assert (report['status'], report['outcome'], report['job_status']) == ('ready', 'discard_requested', 'waiting')
        ws, request = fake.request.call_args.args
        sha = path.with_name(path.name + '.sha256').read_text().strip()
        assert (ws, request) == (WS, workspace_deletes.DiscardRequest(
            legal_basis=BASIS, operator=OPERATOR, reviewer='CR-1234', report_sha256=sha))
        assert [holder for holder, _ in fake.runs] == [script.RUN_HOLDER_PREFIX + WS]
        assert (report['reviewer'], report['report_sha256'], report['legal_basis']) == ('CR-1234', sha, BASIS)
        assert report['run_recorded'] is True

    # Each refusal standing since the review refuses the apply by its own check (one test each, as the dry run's).
    def test_default_gone_since_the_review_refuses_the_apply(self, script, tmp_path):
        _apply_refused(script, tmp_path, 'no_default', 'review_refused')

    def test_a_discard_requested_since_the_review_refuses_the_apply(self, script, tmp_path):
        _apply_refused(script, tmp_path, 'already_discarded')

    def test_default_no_longer_migrating_refuses_the_apply(self, script, tmp_path):
        _apply_refused(script, tmp_path, 'not_migrating')

    def test_a_mark_since_the_review_refuses_the_apply(self, script, tmp_path):
        _apply_refused(script, tmp_path, 'marked')

    def test_a_freeze_since_the_review_refuses_the_apply(self, script, tmp_path):
        _apply_refused(script, tmp_path, 'frozen')

    def test_the_migration_lock_taken_since_the_review_refuses_the_apply(self, script, tmp_path):
        _apply_refused(script, tmp_path, 'migration_lock')

    def test_the_hard_delete_turned_off_since_the_review_refuses_the_apply(self, script, tmp_path):
        _apply_refused(script, tmp_path, 'hard_delete_off')

    def test_the_engineering_scope_set_to_default_since_the_review_refuses_the_apply(self, script, tmp_path):
        _apply_refused(script, tmp_path, 'engineering_scope')

    def test_the_engineering_agents_turned_on_since_the_review_refuses_the_apply(self, script, tmp_path):
        _apply_refused(script, tmp_path, 'engineering_copies_unreached')

    def test_a_delete_started_since_the_review_refuses_the_apply(self, script, tmp_path):
        _apply_refused(script, tmp_path, 'delete_running')

    def test_a_report_changed_since_its_review_is_refused(self, script, tmp_path):
        fake = Fake()
        review, path = _reviewed(script, tmp_path, fake)
        path.write_text(path.read_text().replace('"voc-feedback": 3', '"voc-feedback": 4'))
        report = _apply(script, fake, review)
        assert (report['status'], report['reason']) == ('refused', 'review_refused')
        assert 'changed' in report['detail']
        assert fake.request.call_count == 0

    def test_another_defaults_report_is_refused(self, script, tmp_path):
        fake = Fake()
        review, _ = _reviewed(script, tmp_path, fake)
        fake.holder = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9'
        assert _apply(script, fake, review)['reason'] == 'review_refused'
        assert fake.request.call_count == 0

    @pytest.mark.parametrize('reviewer', [None, '', OPERATOR, f' {OPERATOR.upper()} '])
    def test_a_reviewer_who_is_missing_or_the_operator_is_refused(self, script, tmp_path, reviewer):
        fake = Fake()
        review, _ = _reviewed(script, tmp_path, fake, reviewer=reviewer)
        report = _apply(script, fake, review)
        assert (report['reason'], fake.request.call_count) == ('review_refused', 0)
        assert 'reviewer' in report['detail']

    @pytest.mark.parametrize('basis', [None, '  '])
    def test_an_apply_with_no_legal_basis_is_refused(self, script, tmp_path, basis):
        fake = Fake()
        review, _ = _reviewed(script, tmp_path, fake, legal_basis=basis)
        report = _apply(script, fake, review)
        assert (report['reason'], fake.request.call_count) == ('review_refused', 0)
        assert 'legal-basis' in report['detail']

    @pytest.mark.parametrize('slug', [None, '', 'Default', 'acme'])
    def test_the_slug_must_be_typed_exactly(self, script, tmp_path, slug):
        fake = Fake()
        review, _ = _reviewed(script, tmp_path, fake, confirm_slug=slug)
        assert (_apply(script, fake, review)['reason'], fake.request.call_count) == ('slug_not_confirmed', 0)

    def test_an_apply_without_the_tickets_sha256_is_refused(self, script, tmp_path):
        fake = Fake()
        review, _ = _reviewed(script, tmp_path, fake, report_sha256=None)
        report = _apply(script, fake, review)
        assert (report['reason'], fake.request.call_count) == ('review_refused', 0)
        assert '--report-sha256' in report['detail']

    def test_a_discard_committed_whose_job_did_not_start_is_said_and_recorded_never_refused(self, script, tmp_path):
        fake = Fake()
        review, _ = _reviewed(script, tmp_path, fake)
        fake.request.side_effect = ServiceError(workspace_deletes.DISCARD_NOT_STARTED)
        report = _apply(script, fake, review)
        assert (report['status'], report['outcome']) == ('error', 'discard_requested_not_started')
        assert script.m1.exit_code(report) == 2
        assert [holder for holder, _ in fake.runs] == [script.RUN_HOLDER_PREFIX + WS]

    @pytest.mark.parametrize('error', [
        ClientError({'Error': {'Code': 'InternalServerError'}}, 'TransactWriteItems'),
        EndpointConnectionError(endpoint_url='https://dynamodb.example')])
    def test_an_apply_whose_outcome_is_unknown_is_said_uncertain_and_recorded(self, script, tmp_path, error):
        fake = Fake()
        review, _ = _reviewed(script, tmp_path, fake)
        fake.request.side_effect = error
        report = _apply(script, fake, review)
        assert (report['status'], report['outcome']) == ('error', 'discard_outcome_unknown')
        assert script.m1.exit_code(report) == 2
        # It says where to look and what to do for each answer: the job row, a resume, or the apply again.
        assert f'WSDELETE / {WS}' in report['detail']
        assert 'resume' in report['detail']
        assert 'run the apply again' in report['detail']
        # D4: recorded with the review, as a committed one would be.
        [(holder, recorded)] = fake.runs
        assert holder == script.RUN_HOLDER_PREFIX + WS
        assert (recorded['outcome'], recorded['reviewer']) == ('discard_outcome_unknown', 'CR-1234')
        assert recorded['report_sha256'] == report['report_sha256']

    def test_a_refusal_of_the_request_itself_is_named_and_nothing_recorded(self, script, tmp_path):
        fake = Fake()
        review, _ = _reviewed(script, tmp_path, fake)
        fake.request.side_effect = ConflictError(workspace_deletes.MIGRATION_LOCK_HELD)
        report = _apply(script, fake, review)
        assert (report['status'], report['reason'], report['detail']) == (
            'refused', 'request_refused', workspace_deletes.MIGRATION_LOCK_HELD)
        assert fake.runs == []


class TestTheReport:
    def test_a_ready_dry_run_writes_its_report_and_sha256_for_the_review(self, script, tmp_path):
        options = SimpleNamespace(apply=False, report=str(tmp_path / 'r.json'))
        report = _dry_run(script, Fake())
        path = script._write(options, report)
        digest = (tmp_path / 'r.json.sha256').read_text().strip()
        assert script.reviewed_run.report_digest(path.read_bytes()) == digest
        assert (json.loads(path.read_text())['target'], oct(path.stat().st_mode & 0o777)) == (WS, '0o600')

    def test_an_apply_writes_its_result_beside_the_reviewed_report_never_over_it(self, script, tmp_path):
        reviewed = tmp_path / 'r.json'
        reviewed.write_text('{}')
        report = {'status': 'ready', 'checked_at': NOW.isoformat(), 'step': 'discard'}
        written = script._write(SimpleNamespace(apply=True, report=str(reviewed)), report)
        assert (written.parent, written.name.startswith('r-applied-'), reviewed.read_text()) == (
            tmp_path, True, '{}')


# ── moto: the script's own wiring ─────────────────────────────────────────────────────────────────────────────

@pytest.fixture
def deployment(script: ModuleType) -> Iterator[SimpleNamespace]:
    from shared.platform_workspaces import create_default

    with mock_aws(), patch.dict(os.environ, {}):
        dynamodb = boto3.resource('dynamodb', region_name='us-east-1')
        workspaces = create_pk_sk_table('voc-workspaces', dynamodb)
        aggregates = create_pk_sk_table('voc-aggregates', dynamodb)
        ws = create_default(workspaces, '2020-01-01T00:00:00+00:00')
        for step in ('copy#feedback', 'copy#members'):
            workspaces.put_item(Item={'pk': f'WS#{ws}', 'sk': f'MIGRATION#voc-feedback#{step}'})
        functions = MagicMock()
        functions.get_function_configuration.return_value = {'Environment': {'Variables': dict(ON)}}
        clients = {'lambda': functions, 'sts': SimpleNamespace(get_caller_identity=lambda: {'Arn': OPERATOR_ARN})}
        aws = SimpleNamespace(resource=lambda _name: dynamodb, client=clients.__getitem__)
        found = script.m1.Deployment(
            resources=[{'ResourceType': 'AWS::Lambda::Function', 'LogicalResourceId': 'WorkspaceDeleteWorkerDelete1A2B3C4D',
                        'PhysicalResourceId': 'voc-workspace-delete-test'}],
            tables={'workspaces': 'voc-workspaces'}, family_tables={'voc-aggregates': 'voc-aggregates'})
        yield SimpleNamespace(store=script.store_for(aws, found, now=lambda: datetime.now(UTC)), ws=ws,
                              workspaces=workspaces, aggregates=aggregates, functions=functions)


def test_on_moto_the_dry_run_writes_nothing_and_the_apply_hands_default_to_the_delete(script, deployment, tmp_path):
    before = deployment.workspaces.scan()['Items'], deployment.aggregates.scan()['Items']
    report = script.dry_run_step(deployment.store, lambda: NOW)
    assert (report['status'], report['workspace_id'], report['records']) == ('ready', deployment.ws,
                                                                             {'voc-feedback': 2})
    assert (deployment.workspaces.scan()['Items'], deployment.aggregates.scan()['Items']) == before

    path = tmp_path / 'discard.json'
    sha = script.reviewed_run.write_report(path, report, command='discard', target=deployment.ws)
    applied = script.apply_step(deployment.store, script.Review(path, 'CR-1234', BASIS, 'default', sha), lambda: NOW)

    assert (applied['status'], applied['outcome']) == ('ready', 'discard_requested')
    job = deployment.workspaces.get_item(Key={'pk': 'WSDELETE', 'sk': deployment.ws})['Item']
    assert (job['discard'], job['reviewer'], job['requested_by_sub']) == (
        True, 'CR-1234', script.m1.s0.applied_by(OPERATOR_ARN))
    meta = deployment.workspaces.get_item(Key={'pk': f'WS#{deployment.ws}', 'sk': 'META'})['Item']
    assert meta['status'] == 'deleting'
    assert migration_lock.holder(deployment.aggregates, datetime.now(UTC)) == job['lock_holder']
    assert workspace_deletes.is_discard_holder(job['lock_holder'], deployment.ws)
    invoke = deployment.functions.invoke.call_args.kwargs
    assert (invoke['FunctionName'], invoke['InvocationType'], json.loads(invoke['Payload'])) == (
        'voc-workspace-delete-test', 'Event', {'workspace_id': deployment.ws})
    runs = deployment.aggregates.query(KeyConditionExpression='pk = :pk',
                                       ExpressionAttributeValues={':pk': 'MIGRATION#runs'})['Items']
    assert [(run['step'], run['reviewer'], run['report_sha256']) for run in runs] == [
        ('discard', 'CR-1234', applied['report_sha256'])]


def test_on_moto_a_second_apply_of_the_same_review_is_refused_default_is_already_discarded(script, deployment,
                                                                                         tmp_path):
    report = script.dry_run_step(deployment.store, lambda: NOW)
    path = tmp_path / 'discard.json'
    sha = script.reviewed_run.write_report(path, report, command='discard', target=deployment.ws)
    review = script.Review(path, 'CR-1234', BASIS, 'default', sha)
    assert script.apply_step(deployment.store, review, lambda: NOW)['outcome'] == 'discard_requested'
    again = script.apply_step(deployment.store, replace(review), lambda: NOW)
    assert (again['status'], again['reason'], again['job_status']) == ('refused', 'already_discarded', 'waiting')
    assert deployment.functions.invoke.call_count == 1


@pytest.mark.parametrize(('tables', 'deployed'), [({}, False), ({'voc-engineering': 'voc-engineering-test'}, True)],
                         ids=['without', 'with'])
def test_the_wiring_reads_the_engineering_agents_from_m1s_family_tables(script, tables, deployed):
    with mock_aws():
        dynamodb = boto3.resource('dynamodb', region_name='us-east-1')
        aws = SimpleNamespace(resource=lambda _name: dynamodb, client=lambda _name: MagicMock())
        found = script.m1.Deployment(resources=[], tables={'workspaces': 'voc-workspaces'},
                                     family_tables={'voc-aggregates': 'voc-aggregates', **tables})
        assert script.store_for(aws, found).engineering_deployed() is deployed
