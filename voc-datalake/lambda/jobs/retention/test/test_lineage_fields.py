"""voc-retention's lineage passes (jobs/retention/lineage.py, lineage_jobs.py), on moto, the fields 8.01.00 reaches
(G75, TENETS.md D4 and D5): the board requests a document's ``derivation`` names, and the id lists a persona job's
``result`` holds in voc-jobs until its 7-day ``ttl``. Each loses the erased ids; every other field is kept; the
deployment's pass and a workspace's alike."""
from __future__ import annotations

import json
import re
from collections.abc import Callable, Mapping, Sequence
from typing import Any, Final

import pytest

from jobs.retention import lineage, lineage_jobs, runs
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

    def test_a_result_changed_since_it_was_read_is_left_for_the_next_run(self, aws, jobs):
        """The rewrite is conditioned on the personas read: a job finished again meanwhile is not overwritten."""
        jobs.put_item(Item=_persona_job(None))
        run = {**_run(), 'erased_sources': ['web']}

        def changed_meanwhile(rows: Sequence[Mapping[str, Any]]) -> list[set[str]]:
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
