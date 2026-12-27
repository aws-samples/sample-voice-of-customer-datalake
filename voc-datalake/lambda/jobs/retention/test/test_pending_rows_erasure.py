"""voc-retention deletes a pending review's registry row with the review (8.01.00, G177; shared/enrichment_pending.py).

A review the processor stored pending on a Bedrock outage has one row in ``ENRICH_PENDING`` (a workspace's
``WS#{ws}#ENRICH_PENDING``) / ``FEEDBACK#{feedback_id}``. An erasure or a retention window that deletes the review
deletes that row after it (jobs/retention/copies.py), the review's own scope's only; an enriched review has no row, and
a row of a review the run keeps stays. Before 8.01.00 the row was left behind.
"""
from __future__ import annotations

from boto3.dynamodb.conditions import Key

from jobs.retention import handler
from jobs.retention.test.conftest import DeploymentJobs, days_ago, put_feedback
from shared.enrichment_pending import registry_key
from shared.ws_repo import WorkspaceScope

WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
SCOPE = WorkspaceScope(WS)
JANE = {'email': 'jane@example.com'}
_job = DeploymentJobs('er_00000000abcd', 'GDPR art. 17 request #321')


def _row(aws, scope: WorkspaceScope | None, feedback_id: str) -> None:
    item_pk = 'SOURCE#web' if scope is None else f'WS#{WS}#SOURCE#web'
    aws['aggregates'].put_item(Item={**registry_key(scope, feedback_id), 'item_pk': item_pk,
                                     'item_sk': f'FEEDBACK#{feedback_id}', 'feedback_id': feedback_id,
                                     'source_platform': 'web', 'cause': 'ThrottlingException'})


def _rows(aws, partition: str) -> list[str]:
    return sorted(str(row['sk']) for row in aws['aggregates'].query(
        KeyConditionExpression=Key('pk').eq(partition))['Items'])


def test_an_erased_pending_review_takes_its_registry_row(aws, worker_context):
    put_feedback(aws, 'f1', metadata=JANE, enrichment='pending')
    put_feedback(aws, 'f2', metadata={'email': 'john@example.com'}, enrichment='pending')
    _row(aws, None, 'f1')
    _row(aws, None, 'f2')

    handler.handle_event(_job(aws, 'email', 'jane@example.com'), worker_context)

    assert _rows(aws, 'ENRICH_PENDING') == ['FEEDBACK#f2']


def test_a_workspace_s_pending_review_takes_its_row_in_its_own_partition(aws, worker_context):
    aws['feedback'].put_item(Item={'pk': f'WS#{WS}#SOURCE#web', 'sk': 'FEEDBACK#f1', 'feedback_id': 'f1',
                                   'source_id': 'f1', 'source_platform': 'web', 'date': days_ago(1),
                                   'gsi1pk': f'WS#{WS}#DATE#{days_ago(1)}', 'metadata': JANE,
                                   'enrichment': 'pending'})
    _row(aws, SCOPE, 'f1')
    _row(aws, None, 'f1')  # the deployment's own review of the same id is not this one

    handler.handle_event(_job(aws, 'email', 'jane@example.com'), worker_context)

    assert _rows(aws, f'WS#{WS}#ENRICH_PENDING') == []
    assert _rows(aws, 'ENRICH_PENDING') == ['FEEDBACK#f1']


def test_an_enriched_review_s_delete_touches_no_registry_row(aws, worker_context):
    put_feedback(aws, 'f1', metadata=JANE)
    _row(aws, None, 'f1')  # (a stale row the re-enrich pass deletes: no pending review, no delete here)

    handler.handle_event(_job(aws, 'email', 'jane@example.com'), worker_context)

    assert _rows(aws, 'ENRICH_PENDING') == ['FEEDBACK#f1']
