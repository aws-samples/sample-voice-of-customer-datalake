"""The persona calls a job runs in parallel keep the job's workspace (8.00.00): each worker runs in a copy of the
caller's context (shared/concurrency.py ``ordered_map``), so its model call reads that workspace's picks
(shared/model_config.py reads ``usage_meter.current_attribution``) and is counted to it. A bare thread pool starts its
workers in an empty context, so they read the deployment's picks and are counted to no workspace: the bug these
tests would catch if a pool went back to ``ThreadPoolExecutor.map``."""
from __future__ import annotations

import json
from collections.abc import Iterator
from typing import Any
from unittest.mock import patch

import pytest
from moto import mock_aws

from shared import document_review as dr
from shared import usage_meter
from shared import validation_ai as vai
from shared.test.attribution_recorder import AttributionRecorder
from shared.test.moto_tables import create_pk_sk_table

WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
#: More personas than ``PERSONA_CONCURRENCY``, so the calls span several worker threads.
PERSONAS = [{'persona_id': f'per{n}', 'name': f'Persona {n}'} for n in range(1, 5)]
DOCUMENT = {'pk': 'PROJECT#p1', 'sk': 'PRFAQ#d1', 'document_id': 'd1', 'document_type': 'prfaq', 'version': 1,
            'title': 'Launch (v1)', 'base_title': 'Launch', 'content': '# Launch\n\nIt keeps every file in step.'}
SERIES_ID = 'ser_' + 'b' * 24
REVIEW_REPLY = json.dumps({'stance': 'mixed', 'verdict': 'ok', 'comments': []})


@pytest.fixture
def table() -> Iterator[Any]:
    with mock_aws():
        projects = create_pk_sk_table('projects')
        projects.put_item(Item=DOCUMENT)
        yield projects


def _review(table: Any, seen: AttributionRecorder) -> None:
    dr.run_review(table, project_id='p1', series_id=SERIES_ID, document=DOCUMENT, document_type='prfaq',
                  personas=PERSONAS, invoke=seen.answering(REVIEW_REPLY), workspace=None)


def test_each_persona_review_call_is_the_jobs_workspaces(table):
    seen = AttributionRecorder()
    with usage_meter.attributed(WS):
        _review(table, seen)
    assert seen.attributions == [WS] * len(PERSONAS)


def test_each_synthetic_validation_call_is_the_jobs_workspaces():
    seen = AttributionRecorder()
    with patch.object(vai, 'default_invoke', side_effect=seen.answering('')), usage_meter.attributed(WS):
        vai.run_personas(PERSONAS, [{'id': 't1', 'text': 'Sync a file'}], [{'id': 'c1', 'text': 'It syncs'}], {}, [])
    assert seen.attributions == [WS] * len(PERSONAS)


def test_a_call_outside_any_workspace_stays_unattributed_in_every_worker(table):
    """The copy carries what the caller has, nothing more: a deployment's job stays the deployment's."""
    seen = AttributionRecorder()
    _review(table, seen)
    assert seen.attributions == [usage_meter.UNATTRIBUTED] * len(PERSONAS)
