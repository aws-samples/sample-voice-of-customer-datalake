"""The feature requests' enrichment in a workspace (7.493.00, B2b-2; shared/feature_requests_enrich.py).

A job whose message names a workspace (``workspace_id``, written by the routes from the request's resolved scope)
reads that workspace's request, enriches it against that workspace's categories, and stores the result and its kept
version under the workspace's keys; the deployment's request of the same id is never read or written. A message whose
``workspace_id`` is not a workspace id is refused, never run deployment-wide. A message naming none is the
deployment's, as before.
"""
from __future__ import annotations

from collections.abc import Iterator
from typing import Any
from unittest.mock import patch

import pytest
from engagement_fixtures import boards_world

import engagement_handler
from shared import feature_requests_enrich as enrich
from shared.categories_key import CATEGORIES_SETTINGS_KEY
from shared.converse import ConverseResult
from shared.feature_requests_store import delete_request, request_key
from shared.workspace_config import config_key
from shared.ws_repo import WorkspaceScope

WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
REQUEST = 'fr_00000000000000d1'
ANSWER = ('{"category":"onboarding","subcategory":null,"sentiment":"negative",'
          '"problem_summary":"Setting up a team takes too long.","language":"en"}')


@pytest.fixture
def world() -> Iterator[Any]:
    with boards_world() as w:
        # The deployment's categories, and the workspace's own (the answer's category is the workspace's only).
        w.aggregates.put_item(Item={**CATEGORIES_SETTINGS_KEY, 'categories': [{'name': 'billing'}]})
        here = WorkspaceScope(WS)
        w.aggregates.put_item(Item={**config_key('categories', CATEGORIES_SETTINGS_KEY, here),
                                    'categories': [{'name': 'onboarding'}]})
        with patch('shared.feature_requests_enrich.get_aggregates_table', return_value=w.aggregates):
            yield w


def _seed(world: Any, workspace: WorkspaceScope | None, title: str, request_id: str = REQUEST) -> None:
    world.requests.put_item(Item={**request_key(request_id, workspace=workspace), 'request_id': request_id,
                                  'board_id': 'brd_sales', 'title': title, 'description': 'Many steps',
                                  'status': 'new', 'version': 0, 'created_at': '2026-12-01T00:00:00Z'})


def _job(context: Any, **extra: Any) -> dict[str, Any]:
    result = ConverseResult(text=ANSWER, model_id='global.example-model', requested_model_id='global.example-model')
    with patch('shared.feature_requests_enrich.converse_detailed', return_value=result):
        return engagement_handler.lambda_handler(
            {'engagement_job': enrich.ENRICH_JOB, 'request_ids': [REQUEST], **extra}, context)


def test_a_job_naming_a_workspace_enriches_its_request_against_its_categories(world, lambda_context):
    here = WorkspaceScope(WS)
    _seed(world, here, 'Team setup')
    _seed(world, None, 'The deployment\'s request of the same id')

    assert _job(lambda_context, workspace_id=WS)['status'] == 'done'

    stored = world.requests.get_item(Key=request_key(REQUEST, workspace=here))['Item']['enrichment']
    assert (stored['status'], stored['category']) == ('ok', 'onboarding')
    assert 'enrichment' not in world.requests.get_item(Key=request_key(REQUEST))['Item']
    versions = world.requests.query(
        KeyConditionExpression='pk = :pk AND begins_with(sk, :s)',
        ExpressionAttributeValues={':pk': request_key(REQUEST, workspace=here)['pk'], ':s': 'ENRICH#'})['Items']
    assert [row['enrichment']['category'] for row in versions] == ['onboarding']


def test_a_job_naming_no_workspace_is_the_deployments_as_before(world, lambda_context):
    _seed(world, None, 'Team setup')
    _seed(world, WorkspaceScope(WS), 'The workspace\'s request of the same id')

    assert _job(lambda_context)['status'] == 'done'

    # The deployment's categories: the answer's onboarding is not one of them.
    stored = world.requests.get_item(Key=request_key(REQUEST))['Item']['enrichment']
    assert (stored['status'], stored['category']) == ('ok', None)
    workspace_row = world.requests.get_item(Key=request_key(REQUEST, workspace=WorkspaceScope(WS)))['Item']
    assert 'enrichment' not in workspace_row


@pytest.mark.parametrize('named', [None, 'not-a-workspace', ''], ids=['null', 'malformed', 'empty'])
def test_a_job_naming_a_malformed_workspace_is_refused_and_changes_nothing(world, lambda_context, named):
    _seed(world, None, 'Team setup')
    before = world.requests.scan()['Items']

    assert _job(lambda_context, workspace_id=named)['status'] == 'refused'

    assert world.requests.scan()['Items'] == before


def test_a_job_continued_for_time_keeps_its_workspace(world, lambda_context):
    """The rest of a job handed on when time runs low is still the workspace's: its message names it."""
    here = WorkspaceScope(WS)
    second = 'fr_00000000000000d2'
    _seed(world, here, 'Team setup')
    _seed(world, here, 'Dark mode', second)
    lambda_context.get_remaining_time_in_millis = lambda: 1_000

    assert _job(lambda_context, workspace_id=WS, request_ids=[REQUEST, second])['status'] == 'continued'

    world.enrich_invoke.assert_called_once_with('voc-engagement-api', {
        'engagement_job': enrich.ENRICH_JOB, 'request_ids': [second], 'workspace_id': WS})


def test_a_released_lease_in_a_workspace_lets_the_next_backfill_claim_it(world):
    """A job that could not be queued gives its lease back on the workspace's row (``release_claims``), so the next
    Enrich claims the request again; on the deployment's key the release would miss it and the lease would hold."""
    here = WorkspaceScope(WS)
    _seed(world, here, 'Team setup')
    assert enrich.claim_for_backfill(world.requests, [REQUEST], here) == [REQUEST]
    assert enrich.claim_for_backfill(world.requests, [REQUEST], here) == []

    enrich.release_claims(world.requests, [REQUEST], here)

    assert enrich.claim_for_backfill(world.requests, [REQUEST], here) == [REQUEST]


def test_deleting_a_workspaces_request_deletes_its_kept_enrichments_there(world, lambda_context):
    """The kept versions are under the workspace's request partition, where its delete reads them; the deployment's
    request of the same id and its versions stay."""
    here = WorkspaceScope(WS)
    _seed(world, here, 'Team setup')
    _seed(world, None, "The deployment's request of the same id")
    assert _job(lambda_context, workspace_id=WS)['status'] == 'done'
    assert _job(lambda_context)['status'] == 'done'

    delete_request(world.requests, world.requests.get_item(Key=request_key(REQUEST, workspace=here))['Item'],
                   workspace=here)

    def kept(workspace: WorkspaceScope | None) -> list[dict[str, Any]]:
        return world.requests.query(
            KeyConditionExpression='pk = :pk AND begins_with(sk, :s)',
            ExpressionAttributeValues={':pk': request_key(REQUEST, workspace=workspace)['pk'], ':s': 'ENRICH#'})['Items']

    assert (kept(here), len(kept(None))) == ([], 1)
