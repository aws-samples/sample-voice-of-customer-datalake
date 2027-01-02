"""The routes' methodology read (7.618.00, api/projects_handler.py ``_methodology_items``): one consistent, projected
``begins_with`` query per artifact prefix, run side by side (shared/concurrency.py ``ordered_map``), so the partition's
META, comments and any other row are never read, and every row the methodology and a document's other evidence count
is (shared/methodology.py ``ARTIFACT_PREFIXES`` and ``REFERENCE_DOCUMENT_PREFIXES``), in partition order.
"""
from __future__ import annotations

from unittest.mock import MagicMock, patch

from boto3.dynamodb.conditions import Key

import projects_handler
from shared.project_keys import project_pk
from shared.test.prefix_reads import sk_prefix, table_of
from shared.ws_repo import WorkspaceScope

WS = WorkspaceScope('ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8')
ARTIFACTS = [{'sk': f'{prefix}x1', 'document_id': 'x1'} for prefix in ('DOC#', 'PRD#', 'PRFAQ#', 'PROTOTYPE#',
                                                                       'RESEARCH#')]
PERSONA = {'sk': 'PERSONA#pe1', 'persona_id': 'pe1'}
OTHERS = [{'sk': 'META'}, {'sk': 'COMMENT#c1'}, {'sk': 'NOTE#n1'}]


def test_the_read_is_one_consistent_projected_query_per_artifact_prefix():
    table = MagicMock()
    table.query.return_value = {'Items': []}
    with patch.object(projects_handler, 'get_projects_table', return_value=table):
        projects_handler._methodology_items('p1', workspace=WS)
    pk = Key('pk').eq(project_pk('p1', workspace=WS))
    # The queries run side by side, so they are compared in prefix order, not in the order they were made.
    asked = sorted((call.kwargs for call in table.query.call_args_list),
                   key=lambda kwargs: sk_prefix(kwargs['KeyConditionExpression']))
    assert asked == [
        {'KeyConditionExpression': pk & Key('sk').begins_with(prefix), 'ConsistentRead': True,
         'ProjectionExpression': 'sk, document_id, persona_id, #evidence',
         'ExpressionAttributeNames': {'#evidence': 'evidence'}}
        for prefix in ('DOC#', 'PERSONA#', 'PRD#', 'PRFAQ#', 'PROTOTYPE#', 'RESEARCH#')]


def test_every_artifact_is_read_and_no_other_row_in_partition_order():
    with patch.object(projects_handler, 'get_projects_table', return_value=table_of([*ARTIFACTS, PERSONA, *OTHERS])):
        items = projects_handler._methodology_items('p1', workspace=None)
    assert [item['sk'] for item in items] == sorted(row['sk'] for row in [*ARTIFACTS, PERSONA])


def test_the_queries_run_side_by_side():
    with patch.object(projects_handler, 'ordered_map', wraps=projects_handler.ordered_map) as fan_out, \
            patch.object(projects_handler, 'get_projects_table', return_value=table_of([])):
        projects_handler._methodology_items('p1', workspace=None)
    assert list(fan_out.call_args.args[1]) == list(projects_handler.METHODOLOGY_PREFIXES)
