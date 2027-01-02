"""voc-retention's lineage passes (jobs/retention/lineage.py, lineage_jobs.py, lineage_reowe.py), on moto, what 8.00.00
changes (TENETS.md D4 and D5). G75: the board requests a document's ``derivation`` names, and the id lists a persona
job's ``result`` holds in voc-jobs until its 7-day ``ttl``, each lose the erased ids, every other field kept, the
deployment's pass and a workspace's alike. G76: a replayed mark names the run that owed it (``owed_by``), and an owe
that could not be written is retried until the owed row holds it."""
from __future__ import annotations

import json
import re
from collections.abc import Callable, Collection, Mapping, Sequence
from typing import Any, Final
from unittest.mock import MagicMock, patch

import pytest
from botocore.exceptions import ClientError

from jobs.retention import handler, lineage, lineage_jobs, lineage_reowe, registries, runs
from jobs.retention.test.test_project_erasure import JOB_ID, RETENTION_WORKER, _run
from jobs.retention.test.test_workspace_erasure import WS
from shared.project_keys import project_pk, project_registry_key
from shared.retention import JOB_RESULTS_COUNTER
from shared.test.moto_tables import create_pk_sk_table
from shared.ws_repo import WorkspaceScope

A: Final = WorkspaceScope(WS)
PROJECT: Final = 'proj_lineage_000001'
JOBS_TABLE: Final = 'test-lineage-jobs'
STAMP: Final = '2026-11-01T09:00:00+00:00'
JOB_KEY: Final = {'pk': project_pk(PROJECT, workspace=None), 'sk': 'JOB#job_1'}
#: One step of a pass: (projects, aggregates, run, cursor, jobs_table) -> the next cursor.
Step = Callable[[Any, Any, dict[str, Any], Any, Any], Any]


@pytest.fixture
def jobs(aws) -> Any:
    del aws
    return create_pk_sk_table(JOBS_TABLE)


def _register(aws, scope: WorkspaceScope | None) -> None:
    """The project in its scope's registry (the deployment's ``PROJECT_IDS``, a workspace's own)."""
    key = {'pk': 'PROJECT_IDS', 'sk': PROJECT} if scope is None else project_registry_key(PROJECT, workspace=scope)
    aws['projects'].put_item(Item={**key, 'created_at': STAMP})


def _tombstone(aws, source: str, item_id: str, scope: WorkspaceScope | None = None) -> None:
    aws['aggregates'].put_item(Item={'pk': f'AUDIT#tombstone#{source}',
                                     'sk': item_id if scope is None else f'{scope.ws}#{item_id}'})


def _deployment_step(projects: Any, aggregates: Any, run: dict[str, Any], cursor: Any, jobs_table: Any) -> Any:
    return lineage.deployment_step(projects, aggregates, run, cursor, jobs_table=jobs_table)


def _workspace_step(projects: Any, aggregates: Any, run: dict[str, Any], cursor: Any, jobs_table: Any) -> Any:
    return lineage.workspace_step(projects, aggregates, run, cursor, jobs_table=jobs_table)


def _to_the_end(aws, step: Step, run: dict[str, Any], jobs_table: Any) -> dict[str, Any]:
    """A pass from its start to its end, each step in a fresh invocation (the run and the cursor as a hand-over
    carries them: JSON); the run at its end."""
    cursor = None
    for _ in range(200):
        carried = json.loads(json.dumps(runs.carried_state(run), default=str))
        run = {**runs.new_run({'run': carried}, 'erase'), 'job_id': JOB_ID,
               **({'workspace_id': run['workspace_id']} if run.get('workspace_id') else {})}
        cursor = step(aws['projects'], aws['aggregates'], run, json.loads(json.dumps(cursor)) if cursor else None,
                      jobs_table)
        if cursor is None:
            return run
    raise AssertionError('the lineage pass did not end')


#: A row's maker for ``_workspaces_pass``: (aws, scope) -> the row's key.
RowMaker = Callable[[Any, WorkspaceScope | None], dict[str, str]]


def _workspaces_pass(aws, made: RowMaker) -> tuple[dict[str, str], dict[str, str]]:
    """A row ``made`` in workspace ``A`` and one in the deployment, ``A``'s tombstone of ``web``'s ``f1``, then the
    workspaces' lineage pass of a run that erased ``web`` in ``WS``, to its end: the two rows' keys."""
    key, deployment = made(aws, A), made(aws, None)
    _tombstone(aws, 'web', 'f1', A)
    _to_the_end(aws, _workspace_step, {**_run(), 'erased_sources': ['web'], runs.LINEAGE_WORKSPACES: [WS]}, None)
    return key, deployment


def _persona_job(scope: WorkspaceScope | None) -> dict[str, Any]:
    return {'pk': project_pk(PROJECT, workspace=scope), 'sk': 'JOB#job_1', 'status': 'completed',
            'result': {'success': True, 'analysis': {'research': 'Notes'}, 'personas': [
                {'persona_id': 'p1', 'name': 'Ana', 'input_feedback_ids': ['f1', 'f2'],
                 'evidence_feedback_ids': ['f1'], 'input_feature_request_ids': ['fr_1']},
                {'persona_id': 'p2', 'name': 'Bo', 'input_feedback_ids': ['f2']}]}}


class TestADocumentsDerivation:
    def test_an_erased_board_request_leaves_the_derivation_and_marks_the_document_once(self, aws):
        _register(aws, A)
        own = project_pk(PROJECT, workspace=A)
        aws['projects'].put_item(Item={'pk': own, 'sk': 'PRD#doc_1', 'input_feature_request_ids': ['fr_1'],
                                       'derivation': {'feedback_count': 3, 'persona_ids': ['p1'],
                                                      'input_feature_request_ids': ['fr_1', 'fr_2']}})
        aws['projects'].put_item(Item={'pk': own, 'sk': 'PRD#doc_2', 'content': 'kept',
                                       'derivation': {'input_feature_request_ids': ['fr_1']}})
        _tombstone(aws, 'feature_requests', 'fr_1')
        run = {**_run(), 'erased_sources': ['feature_requests'], runs.LINEAGE_WORKSPACES: [WS]}

        run = _to_the_end(aws, _workspace_step, run, None)

        first = aws['projects'].get_item(Key={'pk': own, 'sk': 'PRD#doc_1'})['Item']
        assert first['derivation'] == {'feedback_count': 3, 'persona_ids': ['p1'], 'input_feature_request_ids': ['fr_2']}
        # The request listed twice (top level and derivation) counts once in the mark.
        assert (first['input_feature_request_ids'], first['erased_evidence']['count']) == ([], 1)
        second = aws['projects'].get_item(Key={'pk': own, 'sk': 'PRD#doc_2'})['Item']
        assert (second['derivation'], second['content'], second['erased_evidence']['count']) == (
            {'input_feature_request_ids': []}, 'kept', 1)
        assert run['artifacts_marked'] == 2

    def test_the_mark_names_only_attributes_iam_grants(self):
        assert 'derivation' in lineage.LINEAGE_UPDATE_ATTRIBUTES


class TestAPersonaJobsResult:
    def test_the_deployments_pass_takes_the_erased_ids_out_of_the_result_and_keeps_the_rest(self, aws, jobs):
        _register(aws, None)
        jobs.put_item(Item=_persona_job(None))
        jobs.put_item(Item={'pk': project_pk(PROJECT, workspace=None), 'sk': 'JOB#job_2', 'status': 'running'})
        _tombstone(aws, 'web', 'f1')

        run = _to_the_end(aws, _deployment_step, {**_run(), 'erased_sources': ['web']}, jobs)

        row = jobs.get_item(Key=JOB_KEY)['Item']
        ana, bo = row['result']['personas']
        assert (ana['input_feedback_ids'], ana['evidence_feedback_ids'], ana['input_feature_request_ids']) == (
            ['f2'], [], ['fr_1'])
        assert (ana['name'], bo, row['result']['analysis'], row['status']) == (
            'Ana', {'persona_id': 'p2', 'name': 'Bo', 'input_feedback_ids': ['f2']}, {'research': 'Notes'},
            'completed')
        assert run[JOB_RESULTS_COUNTER] == 1
        assert 'result' not in jobs.get_item(Key={**JOB_KEY, 'sk': 'JOB#job_2'})['Item']

    def test_a_workspaces_pass_looks_its_jobs_up_against_its_own_tombstones(self, aws, jobs):
        _register(aws, A)
        jobs.put_item(Item=_persona_job(A))
        jobs.put_item(Item=_persona_job(None))   # the deployment's job of the same project id: not this workspace's
        _tombstone(aws, 'web', 'f1', A)
        run = {**_run(), 'erased_sources': ['web'], runs.LINEAGE_WORKSPACES: [WS]}

        run = _to_the_end(aws, _workspace_step, run, jobs)

        mine = jobs.get_item(Key={'pk': project_pk(PROJECT, workspace=A), 'sk': 'JOB#job_1'})['Item']
        assert mine['result']['personas'][0]['input_feedback_ids'] == ['f2']
        assert jobs.get_item(Key=JOB_KEY)['Item']['result']['personas'][0]['input_feedback_ids'] == ['f1', 'f2']
        assert run[JOB_RESULTS_COUNTER] == 1

    def test_a_result_changed_since_it_was_read_is_left_for_the_next_run(self, jobs):
        """The rewrite is conditioned on the personas read: a job finished again meanwhile is not overwritten."""
        jobs.put_item(Item=_persona_job(None))
        run = {**_run(), 'erased_sources': ['web']}

        def changed_meanwhile(rows: Sequence[Mapping[str, Any]]) -> list[Collection[str]]:
            jobs.update_item(Key=JOB_KEY, UpdateExpression='SET #r.#ps = :new',
                             ExpressionAttributeNames={'#r': 'result', '#ps': 'personas'},
                             ExpressionAttributeValues={':new': [{'persona_id': 'p9', 'input_feedback_ids': ['f1']}]})
            return [{'f1'} for _row in rows]

        assert lineage_jobs.page(jobs, run, None, PROJECT, None, changed_meanwhile) is None

        assert jobs.get_item(Key=JOB_KEY)['Item']['result']['personas'] == [
            {'persona_id': 'p9', 'input_feedback_ids': ['f1']}]
        assert JOB_RESULTS_COUNTER not in run

    def test_the_grants_name_what_the_rewrite_reads_and_writes(self):
        source = (RETENTION_WORKER.parent / 'retention-review-copies.ts').read_text(encoding='utf-8')
        found = re.search(r'const JOB_RESULT_ATTRIBUTES = \[([^\]]*)\]', source)
        assert found is not None
        assert tuple(re.findall(r"'([^']+)'", found.group(1))) == lineage_jobs.JOB_ATTRIBUTES


OWER: Final = 'er_0000000000aa'


def _cited_by_a_deployment_persona(aws) -> dict[str, str]:
    _register(aws, None)
    key = {'pk': project_pk(PROJECT, workspace=None), 'sk': 'PERSONA#a'}
    aws['projects'].put_item(Item={**key, 'input_feedback_ids': ['f1', 'f2']})
    return key


class TestAReplayedMark:
    def test_it_names_the_run_that_owed_it(self, aws):
        """G76 (3g-d2-mark): the tombstone says which job deleted the item; a later run replaying that owed pass marks
        the artifact as its maker (``job_id``) and names the owing job (``owed_by``)."""
        key = _cited_by_a_deployment_persona(aws)
        aws['aggregates'].put_item(Item={'pk': 'AUDIT#tombstone#web', 'sk': 'f1', 'job_id': OWER, 'run_id': 'r-old'})
        run = {**_run(), 'erased_sources': [], registries.OWED_SOURCES: ['web'], registries.OWED_VERSION: 0}

        run = _to_the_end(aws, _deployment_step, run, None)

        mark = aws['projects'].get_item(Key=key)['Item']['erased_evidence']
        assert (mark['job_id'], mark['owed_by'], mark['count']) == (JOB_ID, [OWER], 1)
        assert run['artifacts_marked'] == 1

    def test_a_runs_own_deletion_names_no_other_run(self, aws):
        key = _cited_by_a_deployment_persona(aws)
        aws['aggregates'].put_item(Item={'pk': 'AUDIT#tombstone#web', 'sk': 'f1', 'job_id': JOB_ID})

        _to_the_end(aws, _deployment_step, {**_run(), 'erased_sources': ['web']}, None)

        mark = aws['projects'].get_item(Key=key)['Item']['erased_evidence']
        assert (mark['job_id'], 'owed_by' in mark) == (JOB_ID, False)

    def test_the_owers_named_are_bounded_and_sorted(self):
        owers = [f'er_{n:012x}' for n in range(runs.MAX_MARK_OWERS + 5)]
        mark = runs.erased_mark({}, 1, {'job_id': JOB_ID, 'mode': 'erase'}, erased_by=[*reversed(owers), JOB_ID, ''])
        assert mark['owed_by'] == sorted(owers)[:runs.MAX_MARK_OWERS]


def _throttled() -> ClientError:
    return ClientError({'Error': {'Code': 'ProvisionedThroughputExceededException', 'Message': 'slow down'}}, 'PutItem')


class TestAnOweThatCouldNotBeWritten:
    def test_a_retry_writes_the_owed_row(self, aws):
        """G76 (3g-d2-reowe): the retry carries the sources and the run's id, never a value, and writes the row a
        later run with complete registries replays."""
        event = lineage_reowe.event_of({'job_id': OWER, 'mode': 'erase', 'erased_sources': ['web'],
                                        registries.OWED_SOURCES: ['csv'],
                                        registries.RESULT: registries.REGISTRIES_COMPLETE})
        assert event == {'mode': lineage_reowe.MODE, 'owed': {
            'sources': ['web', 'csv'], 'by': OWER, 'run_mode': 'erase', 'result': registries.REGISTRIES_COMPLETE,
            'tries': 0}}
        job = {'pk': 'JOB#erasure', 'sk': OWER}
        aws['aggregates'].put_item(Item={**job, 'status': 'failed', registries.LINEAGE_OWED: True,
                                         registries.INCOMPLETE_REASON: registries.OWE_FAILED_REASON,
                                         registries.OWED_REASON: 'owe_failed'})
        reinvoke = MagicMock()

        assert lineage_reowe.handle(aws['aggregates'], event, reinvoke) == {'status': 'recorded'}

        row = aws['aggregates'].get_item(Key=dict(registries.OWED_KEY))['Item']
        assert (row['sources'], row['runs']) == (['csv', 'web'], [OWER])
        reinvoke.assert_not_called()
        assert registries.owes(aws['aggregates'])
        # The job row no longer says no later run makes its marks: the owe's own reason and code (the panel's).
        settled = aws['aggregates'].get_item(Key=job)['Item']
        assert (settled[registries.OWED_REASON], settled['status']) == ('failed_before_marks', 'failed')
        assert settled[registries.INCOMPLETE_REASON] == registries.owed_reason(
            {'mode': 'erase', registries.RESULT: registries.REGISTRIES_COMPLETE})

    def test_a_failed_retry_waits_and_queues_the_next_until_the_tries_run_out(self, aws, capsys):
        event = lineage_reowe.event_of({'job_id': OWER, 'mode': 'retention', 'erased_sources': ['web']})
        reinvoke, sleep = MagicMock(), MagicMock()
        with patch.object(registries, '_put_versioned', side_effect=_throttled()):
            assert lineage_reowe.handle(aws['aggregates'], event, reinvoke, sleep) == {'status': 'continued'}
            [(queued,), _kwargs] = reinvoke.call_args
            assert (queued['owed']['tries'], sleep.call_args.args) == (1, (lineage_reowe.BACKOFF_SECONDS,))
            last = {**event, 'owed': {**event['owed'], 'tries': lineage_reowe.MAX_TRIES - 1}}
            assert lineage_reowe.handle(aws['aggregates'], last, reinvoke, sleep) == {'status': 'failed'}
        assert reinvoke.call_count == 1
        assert lineage_reowe.REOWE_FAILED in capsys.readouterr().out

    @pytest.mark.parametrize('owed', [None, {'sources': 'web', 'by': OWER, 'tries': 0},
                                      {'sources': ['web'], 'by': OWER, 'tries': lineage_reowe.MAX_TRIES},
                                      {'sources': ['web'], 'by': OWER, 'tries': True}])
    def test_a_retry_of_another_shape_is_refused(self, aws, owed):
        with pytest.raises(ValueError, match=r'^a lineage retry (carries no owed pass|is not one)$'):
            lineage_reowe.handle(aws['aggregates'], {'mode': lineage_reowe.MODE, 'owed': owed}, MagicMock())

    def test_a_failed_run_whose_owe_fails_queues_the_retry(self, aws, worker_context, invoke_mock):
        run = {**_run(), 'deleted_items': 1, 'erased_sources': ['web']}
        tables = {'projects': aws['projects'], 'aggregates': aws['aggregates']}
        with patch.object(registries, 'owe', side_effect=_throttled()):
            handler._owe_after_failure(tables, run, worker_context)

        invoke_mock.assert_called_once_with('voc-retention', lineage_reowe.event_of(run))
        assert (run[registries.OWE_RETRY_QUEUED], registries.fields(run)[registries.OWE_RETRY_QUEUED]) == (True, True)
        assert run[registries.INCOMPLETE_REASON] == registries.OWE_FAILED_REASON

    @pytest.mark.usefixtures('aws')
    def test_the_worker_routes_the_retry(self, worker_context):
        event = lineage_reowe.event_of({'job_id': OWER, 'mode': 'retention', 'erased_sources': ['web']})
        assert handler.handle_event(event, worker_context) == {'status': 'recorded'}
