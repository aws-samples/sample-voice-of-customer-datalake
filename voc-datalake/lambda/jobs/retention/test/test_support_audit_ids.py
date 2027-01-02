"""An erasure by email replaces the email-derived id a +1's delete record kept (8.00.00, G104;
jobs/retention/support_audit_ids.py).

A +1's id is ``support_id_for(request, address)``, and a record of its delete written before 8.00.00 kept it
(``AUDIT#delete`` in voc-feature-requests, a workspace's also copied into its ``AUDIT#WS#{ws}``). The erasure replaces
it by a reference keyed by the erasure's own secret, a tombstone first, in the record and in its workspace's copy; a
record of another address, or one already replaced, stays as it is. In moto, through the handler.
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Final

from boto3.dynamodb.conditions import Key
from botocore.exceptions import ClientError

from jobs.retention import handler, support_audit_ids
from jobs.retention.test.conftest import erasure_job, erasure_rows
from jobs.retention.test.test_named_workspace_erasure import _job as workspace_job
from jobs.retention.test.test_project_erasure import _list_workspace
from jobs.retention.test.test_workspace_erasure import BASIS, JOB_ID, WS, WS_TWO
from shared.delete_audit import workspace_twin
from shared.feature_requests_store import support_id_for

ERASED: Final = 'pat@example.com'
OTHER: Final = 'kim@example.com'
REQUEST: Final = 'fr_0000000000000001'


def _record(aws: dict[str, Any], sk: str, address: str, ws: str | None = None) -> dict[str, Any]:
    """A +1's delete record as 7.x wrote it (``target.support_id``), and its workspace copy when it names one."""
    target = {'request_id': REQUEST, 'support_id': support_id_for(REQUEST, address), **({'workspace': ws} if ws else {})}
    row = {'pk': 'AUDIT#delete', 'sk': sk, 'kind': 'feature_request_support', 'target': target,
           'actor': {'sub': 'board-sub', 'kind': 'user'}, 'deleted_at': '2026-11-01T10:00:00+00:00'}
    aws['feature_requests'].put_item(Item=row)
    twin = workspace_twin(row)
    if twin is not None:
        aws['workspaces'].put_item(Item=twin)
    return row


def _stored(aws: dict[str, Any], row: dict[str, Any]) -> dict[str, Any]:
    return aws['feature_requests'].get_item(Key={'pk': row['pk'], 'sk': row['sk']})['Item']


def _twin(aws: dict[str, Any], row: dict[str, Any]) -> dict[str, Any]:
    twin = workspace_twin(row)
    assert twin is not None
    return aws['workspaces'].get_item(Key={'pk': twin['pk'], 'sk': twin['sk']})['Item']


def _tombstones(aws: dict[str, Any]) -> list[dict[str, Any]]:
    rows = aws['aggregates'].query(KeyConditionExpression=Key('pk').eq('AUDIT#tombstone#feature_requests'))['Items']
    return [row for row in rows if row.get('kind') == 'delete_record_id']


def test_the_deployments_erasure_replaces_the_derived_id_in_every_scopes_record_and_its_copy(aws, worker_context):
    _list_workspace(aws, WS, 'Acme')
    deployment = _record(aws, '2026-11-01T10:00:00#a', ERASED)
    workspace = _record(aws, '2026-11-01T10:00:00#b', ERASED, WS)
    other = _record(aws, '2026-11-01T10:00:00#c', OTHER)

    result = handler.handle_event(erasure_job(aws, JOB_ID, 'email', ERASED, legal_basis=BASIS), worker_context)

    assert result['status'] == 'completed'
    old = support_id_for(REQUEST, ERASED)
    for row in (_stored(aws, deployment), _stored(aws, workspace), _twin(aws, workspace)):
        assert 'support_id' not in row['target']
        assert row['target']['support_ref'].startswith('sup_')
        assert row['target']['support_ref'] != old
        assert (row['id_replaced_by'], row['kind']) == (JOB_ID, 'feature_request_support')
        assert old not in str(row)
    # The same reference in a record and its copy; the other address's record as it was.
    assert _stored(aws, workspace)['target']['support_ref'] == _twin(aws, workspace)['target']['support_ref']
    assert _stored(aws, other) == other
    # A tombstone per replaced record, first, naming the request and the new reference only.
    stones = _tombstones(aws)
    assert len(stones) == 2
    assert all(old not in str(stone) for stone in stones)
    assert {stone['feature_request_id'] for stone in stones} == {REQUEST}
    job, audit = erasure_rows(aws, JOB_ID)
    assert (job['audit_ids_replaced'], audit['audit_ids_replaced']) == (2, 2)


def test_a_copy_whose_update_failed_is_replaced_by_the_rerun(aws, worker_context, monkeypatch):
    """8.00.00 review (retention-05): the workspace's copy is updated before the deployment's record, which marks the
    record done; a first run that fails at the copy leaves both naming the id, so the rerun replaces both."""
    _list_workspace(aws, WS, 'Acme')
    row = _record(aws, '2026-11-01T10:00:00#b', ERASED, WS)
    real = support_audit_ids.SupportAuditIds._update
    failed: list[str] = []

    def update_failing_the_copy_once(self, table, key, old, ref):
        if str(key['pk']).startswith('AUDIT#WS#') and not failed:
            failed.append(key['pk'])
            raise ClientError({'Error': {'Code': 'ThrottlingException', 'Message': 'slow down'}}, 'UpdateItem')
        return real(self, table, key, old, ref)

    monkeypatch.setattr(support_audit_ids.SupportAuditIds, '_update', update_failing_the_copy_once)
    first = handler.handle_event(erasure_job(aws, JOB_ID, 'email', ERASED, legal_basis=BASIS), worker_context)
    assert first['status'] == 'failed'
    # the admin's rerun: the same job queued again
    second = handler.handle_event(erasure_job(aws, JOB_ID, 'email', ERASED, legal_basis=BASIS), worker_context)
    assert second['status'] == 'completed', second
    old = support_id_for(REQUEST, ERASED)
    assert old not in str(_stored(aws, row))
    assert old not in str(_twin(aws, row))


def test_a_run_again_replaces_nothing_twice(aws, worker_context):
    row = _record(aws, '2026-11-01T10:00:00#a', ERASED)
    handler.handle_event(erasure_job(aws, JOB_ID, 'email', ERASED, legal_basis=BASIS), worker_context)
    replaced = _stored(aws, row)

    handler.handle_event(erasure_job(aws, f'{JOB_ID}x', 'email', ERASED, legal_basis=BASIS), worker_context)

    assert _stored(aws, row) == replaced


def test_a_workspaces_own_erasure_replaces_its_own_records_only(aws, worker_context):
    for ws, name in ((WS, 'Acme'), (WS_TWO, 'Beta')):
        _list_workspace(aws, ws, name)
    mine = _record(aws, '2026-11-01T10:00:00#a', ERASED, WS)
    theirs = _record(aws, '2026-11-01T10:00:00#b', ERASED, WS_TWO)
    deployment = _record(aws, '2026-11-01T10:00:00#c', ERASED)

    handler.handle_event(workspace_job(aws, 'email', ERASED), worker_context)

    assert 'support_ref' in _stored(aws, mine)['target']
    assert 'support_ref' in _twin(aws, mine)['target']
    assert [_stored(aws, row) for row in (theirs, deployment)] == [theirs, deployment]
    assert _twin(aws, theirs)['target'] == theirs['target']


def test_a_record_written_since_8_01_names_no_id_and_is_not_read_as_one(aws, worker_context):
    """A record with ``support_ref`` only (the route's since 8.00.00) is left as it is."""
    row = {'pk': 'AUDIT#delete', 'sk': '2026-12-01T10:00:00#d', 'kind': 'feature_request_support',
           'target': {'request_id': REQUEST, 'support_ref': 'sup_0123456789abcdef'},
           'actor': {'sub': 'board-sub', 'kind': 'user'}, 'deleted_at': '2026-12-01T10:00:00+00:00'}
    aws['feature_requests'].put_item(Item=row)

    handler.handle_event(erasure_job(aws, JOB_ID, 'email', ERASED, legal_basis=BASIS), worker_context)

    assert _stored(aws, row) == row
    assert _tombstones(aws) == []


def test_the_replaced_attributes_are_the_audit_guards_own():
    """LOCKSTEP with lib/utils/audit-row-guard.ts ``AUDIT_ID_REPLACEMENT_ATTRIBUTES``, the Deny of an id replacement's
    update of any other attribute: the update names only these (its key, ``target``, its two stamps)."""
    guard = Path(__file__).resolve().parents[4] / 'lib' / 'utils' / 'audit-row-guard.ts'
    found = re.search(r'AUDIT_ID_REPLACEMENT_ATTRIBUTES: readonly string\[\] = \[([^\]]*)\]',
                      guard.read_text(encoding='utf-8'))
    assert found is not None
    assert tuple(re.findall(r"'([^']+)'", found.group(1))) == support_audit_ids.REPLACED_ATTRIBUTES
