"""An erasure reaches a value kept only in an item's Silver history (8.00.00, G95; jobs/retention/silver_history.py).

A CSV correction that replaced an item's author (or address, or CSV row id) names the field on the item
(``replaced_person_fields``). An erasure by that field reads the kept versions of such an item that no longer matches,
deletes every version of each kept file whose item matches the erasure (tombstoned first, counted in
``silver_versions_erased``), and leaves the item and its other versions. A workspace's own job reaches its own items'
histories only, through its index walk; the deployment's erasure by author never a workspace's.
"""
from __future__ import annotations

import json
from typing import Any
from unittest.mock import patch

from boto3.dynamodb.conditions import Key

from jobs.retention import handler
from jobs.retention.test.conftest import BUCKET, days_ago, erasure_job, put_feedback
from jobs.retention.test.test_named_workspace_erasure import _job
from jobs.retention.test.test_workspace_erasure import BASIS, JOB_ID, WS, _items, put_workspace_feedback
from jobs.retention.test.test_workspace_index_walk import _meta, _no_scan
from shared.silver_people import REPLACED_PEOPLE_FIELD

JANE = 'Jane Doe'
JOHN = 'John Roe'
#: A stored review's mark that a correction replaced its author (the extra fields of ``put_feedback``).
CORRECTED: dict[str, Any] = {REPLACED_PEOPLE_FIELD: ['author']}


def _kept(aws, prefix: str, stamp: str, item: dict[str, Any]) -> str:
    """One kept Silver version of ``item`` under ``prefix`` (shared/silver_provenance.py's body), written twice (two
    versions); its key."""
    key = f'{prefix}{stamp}-0a0b0c0d.json'
    body = json.dumps({'item': item, 'actor': {'sub': 'system', 'kind': 'system'}, 'reason': 'csv_correction',
                       'changed_fields': ['author'], 'kept_at': '2026-01-01T00:00:00+00:00'})
    for _version in range(2):
        aws['s3'].put_object(Bucket=BUCKET, Key=key, Body=body.encode())
    return key


def _base(feedback_id: str, ws: str | None = None) -> dict[str, str]:
    """A kept item's keys, id and source, the deployment's or ``ws``'s."""
    pk = 'SOURCE#web' if ws is None else f'WS#{ws}#SOURCE#web'
    return {'pk': pk, 'sk': f'FEEDBACK#{feedback_id}', 'feedback_id': feedback_id, 'source_platform': 'web'}


def _versions(aws, prefix: str) -> list[str]:
    page = aws['s3'].list_object_versions(Bucket=BUCKET, Prefix=prefix)
    return sorted(entry['Key'] for entry in [*page.get('Versions', []), *page.get('DeleteMarkers', [])])


def _tombstones(aws, source: str = 'web') -> dict[str, dict]:
    rows = aws['aggregates'].query(KeyConditionExpression=Key('pk').eq(f'AUDIT#tombstone#{source}'))['Items']
    return {str(row['sk']): row for row in rows}


def _corrected(aws) -> tuple[str, str]:
    """The deployment's item whose author a correction moved from Jane to John, with two kept versions: Jane's and
    an earlier one by someone else; their keys."""
    put_feedback(aws, 'f1', author=JOHN, **CORRECTED)
    base = _base('f1')
    janes = _kept(aws, 'silver/web/f1/', '20260102T000000000000Z', {**base, 'author': JANE})
    kims = _kept(aws, 'silver/web/f1/', '20260101T000000000000Z', {**base, 'author': 'Kim Lee'})
    return janes, kims


class TestTheDeploymentsErasure:
    def test_the_version_holding_the_erased_author_goes_the_item_and_the_others_stay(self, aws, worker_context):
        janes, kims = _corrected(aws)

        result = handler.handle_event(erasure_job(aws, JOB_ID, 'author', JANE, legal_basis=BASIS), worker_context)

        assert result['status'] == 'completed'
        assert result['silver_versions_erased'] == 1
        assert result['deleted_items'] == 0
        assert ('SOURCE#web', 'FEEDBACK#f1') in _items(aws)
        assert _versions(aws, 'silver/web/f1/') == [kims, kims]
        [record] = [row for sk, row in _tombstones(aws).items() if '#silver#' in sk]
        assert record['sk'] == 'f1#silver#20260102T000000000000Z-0a0b0c0d'
        assert record['legal_basis'] == BASIS
        assert JANE not in json.dumps(record, default=str)
        assert janes not in _versions(aws, 'silver/')

    def test_an_item_that_names_no_replaced_author_is_never_read(self, aws, worker_context):
        put_feedback(aws, 'f1', author=JOHN)
        base = _base('f1')
        janes = _kept(aws, 'silver/web/f1/', '20260102T000000000000Z', {**base, 'author': JANE})
        with patch.object(aws['s3'], 'get_object', wraps=aws['s3'].get_object) as reads:
            result = handler.handle_event(erasure_job(aws, JOB_ID, 'author', JANE, legal_basis=BASIS),
                                          worker_context)

        assert result['status'] == 'completed'
        assert 'silver_versions_erased' not in result
        assert janes in _versions(aws, 'silver/web/f1/')
        assert not [call for call in reads.call_args_list if str(call.kwargs.get('Key')).startswith('silver/')]

    def test_a_workspaces_corrected_item_is_not_the_deployments_author_erasure(self, aws, worker_context):
        put_workspace_feedback(aws, WS, 'w1', author=JOHN, **CORRECTED)
        base = _base('w1', WS)
        janes = _kept(aws, f'ws/{WS}/silver/web/w1/', '20260102T000000000000Z', {**base, 'author': JANE})

        result = handler.handle_event(erasure_job(aws, JOB_ID, 'author', JANE, legal_basis=BASIS), worker_context)

        assert result['status'] == 'completed'
        assert janes in _versions(aws, f'ws/{WS}/silver/')


class TestAWorkspacesOwnErasure:
    def test_its_index_walk_reaches_its_items_history(self, aws, worker_context):
        _meta(aws)
        day = days_ago(1)
        put_workspace_feedback(aws, WS, 'w1', author=JOHN, gsi1sk=f'{day}T10:00:00+00:00#w1',
                               **CORRECTED)
        base = _base('w1', WS)
        janes = _kept(aws, f'ws/{WS}/silver/web/w1/', '20260102T000000000000Z', {**base, 'author': JANE})

        with _no_scan():
            result = handler.handle_event(_job(aws, 'author', JANE), worker_context)

        assert result['status'] == 'completed'
        assert result['silver_versions_erased'] == 1
        assert (f'WS#{WS}#SOURCE#web', 'FEEDBACK#w1') in _items(aws)
        assert janes not in _versions(aws, f'ws/{WS}/silver/')
        assert f'{WS}#w1#silver#20260102T000000000000Z-0a0b0c0d' in _tombstones(aws)
