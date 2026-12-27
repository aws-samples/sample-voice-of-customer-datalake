"""A workspace erasure's review lists go to the workspace's own audit (8.00.00, TENETS.md D8; review_lists.py).

The deployment's ``AUDIT#retention`` row of a workspace's job keeps the lists' counts alone (``count``, ``more``) and
says where the keys are (``review_lists_in``); the keys (whole files, documents not judged, engineering runs holding
one reached) go to ``AUDIT#WS#{ws}`` in voc-workspaces, one row per run, put once; the workspace's job row keeps them as
before. The deployment's own runs are unchanged. When the workspace's row cannot be written, the deployment's row says
the lists are on the job row only, the alarm's metric is emitted and the invocation fails.
"""
from __future__ import annotations

from typing import Any
from unittest.mock import MagicMock, patch

import pytest
from boto3.dynamodb.conditions import Key
from botocore.exceptions import ClientError

from jobs.retention import review_lists, runs
from jobs.retention.review_lists import (
    KIND,
    LISTS_IN_WORKSPACE_AUDIT,
    LISTS_ON_JOB_ROW,
    REVIEW_LISTS_IN,
    ReviewListsNotRecorded,
)
from jobs.retention.test.test_whole_file_review import (
    BASIS,
    DAY,
    JOB_ID,
    UPLOAD_JOB,
    WORKSPACE_JOBS,
    WS,
    WS_RAW,
    _deployment_job,
    _paste_id,
    _paste_key,
    _pasted,
    _put,
    _run,
    _workspace_job,
    _ws_item,
)
from shared.retention import JOB_WORKSPACE_FIELD

NOW = '2026-01-01T00:00:00+00:00'
STARTED = '2025-12-31T23:00:00+00:00'
WORKSPACE_AUDIT = f'AUDIT#WS#{WS}'
OTHER = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9'
FILE = f'ws/{WS}/raw/csv_upload/2026/01/01/j.csv'
DOC = f'ws/{WS}/projects/p1/product_docs/'
CHILD = 'run_child_1'


def _workspace_run(**overrides: Any) -> dict[str, Any]:
    """A finished workspace erasure job's run that listed one file, one document and one holding run."""
    return {'mode': 'erase', 'run_id': 'r1', 'started_at': STARTED, 'generation': 0, 'scanned': 3,
            'deleted_items': 1, 'deleted_objects': 0, 'deleted_radar_items': 0, 'artifacts_marked': 0,
            'erased_sources': ['tickets'], 'review_files': [FILE], 'review_files_more': False,
            runs.UNCHECKED_FILES: [DOC], runs.HOLDING_RUNS: [CHILD], 'job_id': JOB_ID, 'field': 'csv_row_id',
            'value_hash': 'h', 'legal_basis': BASIS, 'workspace_id': WS, **overrides}


def _write(aggregates: Any, workspaces: Any, run: dict[str, Any], status: str = 'completed') -> None:
    with patch.object(runs, 'now_iso', return_value=NOW), patch.object(review_lists, 'now_iso', return_value=NOW):
        runs.write_audit(aggregates, run, status, None, workspaces)


def _deployment_audit(aws) -> dict[str, Any]:
    [audit] = aws['aggregates'].query(KeyConditionExpression=Key('pk').eq(runs.AUDIT_PK))['Items']
    return audit


def _workspace_audit(aws, ws: str = WS) -> list[dict[str, Any]]:
    return aws['workspaces'].query(KeyConditionExpression=Key('pk').eq(f'AUDIT#WS#{ws}'))['Items']


def _throttled(*_args: Any, **_kwargs: Any) -> None:
    raise ClientError({'Error': {'Code': 'ProvisionedThroughputExceededException', 'Message': 'slow down'}}, 'PutItem')


COUNTS = {'files_needing_review': {'count': 1, 'more': False}, 'files_not_checked': {'count': 1, 'more': False},
          runs.HOLDING_RUNS: {'count': 1, 'more': False}}
LISTS = {'files_needing_review': {'count': 1, 'keys': [FILE], 'more': False},
         'files_not_checked': {'count': 1, 'keys': [DOC], 'more': False},
         runs.HOLDING_RUNS: {'count': 1, 'keys': [CHILD], 'more': False}}


class TestAWorkspacesJob:
    def test_the_deployment_row_has_the_counts_and_the_workspace_row_the_keys(self) -> None:
        aggregates, workspaces = MagicMock(), MagicMock()

        _write(aggregates, workspaces, _workspace_run())

        deployment = aggregates.put_item.call_args.kwargs['Item']
        assert {name: deployment[name] for name in COUNTS} == COUNTS
        assert deployment[REVIEW_LISTS_IN] == LISTS_IN_WORKSPACE_AUDIT
        assert deployment['workspace_id'] == WS
        assert not any(key in str(deployment) for key in (FILE, DOC, CHILD))
        workspaces.put_item.assert_called_once_with(Item={
            'pk': WORKSPACE_AUDIT, 'sk': f'{STARTED}#r1', 'kind': KIND, 'run_id': 'r1', 'status': 'completed',
            'job_id': JOB_ID, 'mode': 'erase', 'field': 'csv_row_id', 'legal_basis': BASIS, 'started_at': STARTED,
            **LISTS, 'at': NOW}, ConditionExpression='attribute_not_exists(pk)')

    def test_a_job_with_nothing_listed_writes_nothing_in_the_workspace(self) -> None:
        aggregates, workspaces = MagicMock(), MagicMock()

        _write(aggregates, workspaces, _workspace_run(review_files=[], **{runs.UNCHECKED_FILES: [],
                                                                          runs.HOLDING_RUNS: []}))

        workspaces.put_item.assert_not_called()
        deployment = aggregates.put_item.call_args.kwargs['Item']
        assert REVIEW_LISTS_IN not in deployment
        assert not any(name in deployment for name in COUNTS)

    def test_a_defaults_job_run_as_the_deployment_lists_in_its_own_workspaces_audit(self) -> None:
        """A default's job run as the deployment's scope past the mark keeps its job row in default's partition
        (runs.py ``job_scope``): its lists are default's, in default's audit."""
        aggregates, workspaces = MagicMock(), MagicMock()

        _write(aggregates, workspaces, _workspace_run(workspace_id=None, **{JOB_WORKSPACE_FIELD: OTHER}))

        assert workspaces.put_item.call_args.kwargs['Item']['pk'] == f'AUDIT#WS#{OTHER}'
        assert 'keys' not in str(aggregates.put_item.call_args.kwargs['Item'])

    def test_a_retried_write_leaves_one_workspace_row(self, aws) -> None:
        run = _workspace_run()

        _write(aws['aggregates'], aws['workspaces'], run)
        _write(aws['aggregates'], aws['workspaces'], run)

        [row] = _workspace_audit(aws)
        assert (row['sk'], row['kind'], row['files_needing_review']['keys']) == (f'{STARTED}#r1', KIND, [FILE])


class TestTheWorkspaceRowCannotBeWritten:
    @pytest.mark.parametrize('workspaces', [None, 'throttled'])
    def test_the_deployment_row_keeps_the_counts_and_the_run_fails_visibly(self, workspaces: str | None) -> None:
        aggregates = MagicMock()
        table = None if workspaces is None else MagicMock(put_item=MagicMock(side_effect=_throttled))

        with patch.object(review_lists.registries, 'emit') as emit, pytest.raises(ReviewListsNotRecorded):
            _write(aggregates, table, _workspace_run())

        deployment = aggregates.put_item.call_args.kwargs['Item']
        assert {name: deployment[name] for name in COUNTS} == COUNTS
        assert deployment[REVIEW_LISTS_IN] == LISTS_ON_JOB_ROW
        assert not any(key in str(deployment) for key in (FILE, DOC, CHILD))
        emit.assert_called_once_with(review_lists.registries.FAILED_METRIC, 'ReviewListsNotRecorded')


class TestTheDeploymentsRun:
    def test_its_row_keeps_the_keys_and_nothing_goes_to_a_workspace(self) -> None:
        aggregates, workspaces = MagicMock(), MagicMock()

        _write(aggregates, workspaces, _workspace_run(workspace_id=None))

        deployment = aggregates.put_item.call_args.kwargs['Item']
        assert {name: deployment[name] for name in LISTS} == LISTS
        assert REVIEW_LISTS_IN not in deployment
        workspaces.put_item.assert_not_called()


class TestThroughTheHandler:
    def test_a_workspaces_erasure_lists_its_upload_in_its_own_audit(self, aws, worker_context) -> None:
        upload = _put(aws, f'{WS_RAW}csv_upload/{DAY}/{UPLOAD_JOB}.csv')
        _ws_item(aws, 'c1', 'tickets', upload, csv_row_id='row-7')

        assert _run(worker_context, _workspace_job(aws, 'csv_row_id', 'row-7'))[0] == 1

        audit = _deployment_audit(aws)
        assert audit['files_needing_review'] == {'count': 1, 'more': False}
        assert (audit[REVIEW_LISTS_IN], audit['workspace_id']) == (LISTS_IN_WORKSPACE_AUDIT, WS)
        assert upload not in str(audit)
        [row] = _workspace_audit(aws)
        assert (row['kind'], row['run_id'], row['job_id'], row['legal_basis']) == (KIND, audit['run_id'], JOB_ID, BASIS)
        assert row['sk'] == f"{audit['started_at']}#{audit['run_id']}"
        assert row['files_needing_review'] == {'count': 1, 'keys': [upload], 'more': False}
        # The workspace's own job row keeps the list as before (the erasure panel reads it there).
        job = aws['aggregates'].get_item(Key={'pk': WORKSPACE_JOBS, 'sk': JOB_ID})['Item']
        assert job['files_needing_review']['keys'] == [upload]

    def test_a_deployment_erasure_keeps_its_keys_on_its_own_row(self, aws, worker_context) -> None:
        paste = _put(aws, _paste_key('raw/'))
        _pasted(aws, paste)
        _pasted(aws, paste, 1)

        assert _run(worker_context, _deployment_job(aws, 'source_id', _paste_id())) == (1, 0)

        audit = _deployment_audit(aws)
        assert audit['files_needing_review'] == {'count': 1, 'keys': [paste], 'more': False}
        assert REVIEW_LISTS_IN not in audit
        assert [row for row in aws['workspaces'].scan()['Items'] if row.get('kind') == KIND] == []
