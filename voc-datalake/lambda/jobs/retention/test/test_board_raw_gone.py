"""A board row's raw copies go with its delete, and a late copy of an erased row too (8.00.00, G82;
jobs/retention/board_raw_gone.py, shared/feature_requests_raw_gone.py, boards.py's crash guard).

On the old code a request or +1 deleted before an erasure by email kept its raw copies for good (the erasure finds a
folder through its row), and a copy archived after the erasure's second sweep, or before a job that crashed between
its change and that sweep, stayed. Now a sweep row names the folder and voc-retention empties it: at once on the
route's invoke, else at the next erasure of the scope; and an erasure stamps ``erased_at`` on what it changes.
"""
from __future__ import annotations

from datetime import UTC, date, datetime, timedelta
from typing import Any, Final
from unittest.mock import MagicMock, patch

import pytest
from boto3.dynamodb.conditions import Key
from botocore.exceptions import ClientError

from jobs.retention import board_raw_gone, boards, handler
from jobs.retention.test.conftest import BUCKET, erasure_job
from jobs.retention.test.test_workspace_erasure import BASIS, JOB_ID, WS
from shared import engagement_config
from shared import feature_requests_raw_gone as gone
from shared.archive_keys import archive_key_stem
from shared.erasure_jobs import job_partition
from shared.feature_requests_raw import FEATURE_REQUESTS_SOURCE
from shared.feature_requests_store import request_key, support_id_for, support_key
from shared.raw_copy import RawTarget
from shared.raw_versions import raw_root
from shared.ws_repo import WorkspaceScope

ADDRESS: Final = 'rhea@example.com'
REQUEST: Final = 'fr_0000000000000ab2'
CREATED: Final = '2026-03-04T10:00:00+00:00'
NEXT_JOB: Final = 'er_0123456789ac'


def _support(table: Any, scope: WorkspaceScope | None = None, email: str = 'kai@example.com') -> dict[str, Any]:
    support_id = support_id_for(REQUEST, email)
    row = {**support_key(REQUEST, support_id, workspace=scope), 'support_id': support_id, 'request_id': REQUEST,
           'email': email, 'created_at': CREATED, 'updated_at': CREATED}
    table.put_item(Item=row)
    return row


def _copies(aws: dict[str, Any], row: dict[str, Any], scope: WorkspaceScope | None = None, n: int = 2) -> str:
    folder = gone.entry(scope, row)
    assert folder is not None
    for version in range(n):
        aws['s3'].put_object(Bucket=BUCKET, Key=f"{folder['folder']}v{version}.json", Body=b'{}')
    return folder['folder']


def _left(aws: dict[str, Any], folder: str) -> int:
    page = aws['s3'].list_object_versions(Bucket=BUCKET, Prefix=folder)
    return len(page.get('Versions', [])) + len(page.get('DeleteMarkers', []))


def _sweeps(aws: dict[str, Any], scope: WorkspaceScope | None = None) -> list[dict[str, Any]]:
    return aws['aggregates'].query(KeyConditionExpression=Key('pk').eq(job_partition(scope))
                                   & Key('sk').begins_with(gone.SWEEP_PREFIX))['Items']


@pytest.fixture
def invoked(monkeypatch: pytest.MonkeyPatch, aws: dict[str, Any]) -> list[dict[str, Any]]:
    """The events a route's sweep invokes voc-retention with (the route's tables patched to the worker's)."""
    events: list[dict[str, Any]] = []
    monkeypatch.setenv(gone.RETENTION_FUNCTION_ENV, 'voc-retention')
    monkeypatch.setattr(engagement_config, 'get_aggregates_table', lambda: aws['aggregates'])
    monkeypatch.setattr(gone, 'invoke_lambda_async', lambda _name, event: events.append(event))
    return events


def test_a_deleted_supports_copies_go_on_the_routes_invoke_and_its_row_is_closed(aws, worker_context, invoked):
    table = aws['feature_requests']
    row = _support(table)
    folder = _copies(aws, row)

    gone.delete_with_copies(None, [row], lambda: table.delete_item(Key={'pk': row['pk'], 'sk': row['sk']}))
    [event] = invoked
    result = handler.handle_event(event, worker_context)

    [sweep] = _sweeps(aws)
    assert (_left(aws, folder), result['deleted_objects'], sweep['status'], 'entries' in sweep) == (
        0, 2, gone.STATUS_SWEPT, False)


def test_a_row_standing_at_its_key_again_keeps_its_own_copies(aws, worker_context, invoked):
    """A +1 given again under its id (or a delete that failed after its sweep row): only versions before its
    ``created_at`` go, so here, a row created before every copy, none."""
    table = aws['feature_requests']
    row = _support(table)
    folder = _copies(aws, row)
    gone.delete_with_copies(None, [row], lambda: table.put_item(Item={**row, 'created_at': '2000-01-01T00:00:00+00:00'}))

    handler.handle_event(invoked[0], worker_context)

    assert (_left(aws, folder), _sweeps(aws)[0]['status']) == (2, gone.STATUS_SWEPT)


def test_a_row_standing_at_its_key_with_no_readable_created_at_leaves_the_sweep_row_pending(aws, worker_context,
                                                                                           invoked):
    """No bound keeps that row's own copies, so its folder is left, and the sweep row stays pending (a later sweep
    tries it again) instead of closing as if the folder had been swept."""
    table = aws['feature_requests']
    row = _support(table)
    folder = _copies(aws, row)
    standing = {key: value for key, value in row.items() if key != 'created_at'}
    gone.delete_with_copies(None, [row], lambda: table.put_item(Item=standing))

    result = handler.handle_event(invoked[0], worker_context)

    [sweep] = _sweeps(aws)
    assert (_left(aws, folder), result['deleted_objects'], sweep['status'], 'entries' in sweep) == (
        2, 0, gone.STATUS_PENDING, True)


def test_a_pending_row_whose_invoke_failed_is_swept_by_the_next_erasure_of_its_scope(aws, worker_context, monkeypatch):
    monkeypatch.setenv(gone.RETENTION_FUNCTION_ENV, 'voc-retention')
    monkeypatch.setattr(engagement_config, 'get_aggregates_table', lambda: aws['aggregates'])
    monkeypatch.setattr(gone, 'invoke_lambda_async', MagicMock(side_effect=ClientError(
        {'Error': {'Code': 'TooManyRequestsException'}}, 'Invoke')))
    table = aws['feature_requests']
    here = WorkspaceScope(WS)
    row = _support(table, here)
    folder = _copies(aws, row, here)
    gone.delete_with_copies(here, [row], lambda: table.delete_item(Key={'pk': row['pk'], 'sk': row['sk']}))
    assert _sweeps(aws, here)[0]['status'] == gone.STATUS_PENDING

    # The deployment's erasure by email of someone else reaches every listed workspace's pending rows.
    aws['workspaces'].put_item(Item={'pk': 'WORKSPACES', 'sk': f'Ops#{WS}', 'workspace_id': WS,
                                     'created_at': CREATED})
    handler.handle_event(erasure_job(aws, JOB_ID, 'email', 'nobody@example.com', legal_basis=BASIS), worker_context)

    assert (_left(aws, folder), _sweeps(aws, here)[0]['status']) == (0, gone.STATUS_SWEPT)


def test_an_entry_outside_its_rows_scope_is_never_swept(aws, worker_context):
    """A workspace's row naming the deployment's folder (or another place's key) is left, and closed."""
    table = aws['feature_requests']
    deployment_row = _support(table)
    folder = _copies(aws, deployment_row)
    here = WorkspaceScope(WS)
    entry = gone.entry(None, deployment_row)
    assert entry is not None
    row = gone.sweep_row(here, gone.KIND_DELETED, [entry])
    table.delete_item(Key={'pk': deployment_row['pk'], 'sk': deployment_row['sk']})
    aws['aggregates'].put_item(Item=row)

    handler.handle_event({'mode': gone.MODE, 'sweep': row['sk'], 'workspace_id': WS}, worker_context)

    assert (_left(aws, folder), _sweeps(aws, here)[0]['status']) == (2, gone.STATUS_SWEPT)


def _seed_request(table: Any) -> dict[str, Any]:
    meta = {**request_key(REQUEST), 'request_id': REQUEST, 'board_id': 'brd_sales', 'version': 0, 'title': 'Split',
            'status': 'new', 'created_at': CREATED, 'updated_at': CREATED, 'reporter_email': ADDRESS,
            'reporter_name': 'Rhea', 'totals': {'supporters': 0}, 'fields': {}}
    table.put_item(Item=meta)
    return meta


def test_an_erasure_guards_each_matched_row_and_closes_the_guard_after_its_second_sweep(aws, worker_context):
    table = aws['feature_requests']
    meta = _seed_request(table)
    folder = _copies(aws, meta)

    handler.handle_event(erasure_job(aws, JOB_ID, 'email', ADDRESS, legal_basis=BASIS), worker_context)

    [guard] = _sweeps(aws)
    stored = table.get_item(Key=request_key(REQUEST))['Item']
    assert (guard['kind'], guard['status'], _left(aws, folder), 'reporter_email' in stored,
            stored[gone.ERASED_AT] >= CREATED) == (gone.KIND_ERASURE, gone.STATUS_SWEPT, 0, False, True)


def test_a_crash_after_the_change_leaves_the_guard_for_the_next_erasure(aws, worker_context):
    """The job dies after the de-identify, before its second sweep: a copy an edit archived meanwhile names the
    address, and no rerun matches the row. The guard stays pending; the next erasure sweeps the folder."""
    table = aws['feature_requests']
    meta = _seed_request(table)
    folder = _copies(aws, meta, n=1)
    real_sweep = boards.BoardEraser._sweep
    calls: list[int] = []

    def crash_on_the_second(self: boards.BoardEraser, row: Any) -> None:
        calls.append(1)
        if len(calls) == 2:
            aws['s3'].put_object(Bucket=BUCKET, Key=f'{folder}late.json', Body=ADDRESS.encode())
            raise RuntimeError('the worker died')
        real_sweep(self, row)

    with patch.object(boards.BoardEraser, '_sweep', crash_on_the_second):
        handler.handle_event(erasure_job(aws, JOB_ID, 'email', ADDRESS, legal_basis=BASIS), worker_context)
    assert (_sweeps(aws)[0]['status'], _left(aws, folder)) == (gone.STATUS_PENDING, 1)

    handler.handle_event(erasure_job(aws, NEXT_JOB, 'email', 'nobody@example.com', legal_basis=BASIS),
                         worker_context)

    # swept up to now; the guard stays pending until its cutoff passes (a later erasure closes it)
    assert (_left(aws, folder), _sweeps(aws)[0]['status']) == (0, gone.STATUS_PENDING)


def test_sweep_folder_takes_only_the_versions_up_to_its_time():
    at = datetime(2026, 3, 4, 10, tzinfo=UTC)
    s3 = MagicMock()
    s3.get_paginator.return_value.paginate.return_value = [{'Versions': [
        {'Key': 'f/a.json', 'VersionId': '1', 'LastModified': at},
        {'Key': 'f/b.json', 'VersionId': '2', 'LastModified': at + timedelta(seconds=1)},
        {'Key': 'g/d.json', 'VersionId': '4', 'LastModified': at}],
        'DeleteMarkers': [{'Key': 'f/c.json', 'VersionId': '3', 'LastModified': at - timedelta(days=1)}]}]
    s3.delete_objects.return_value = {}

    assert board_raw_gone.sweep_folder(s3, BUCKET, 'f/', at) == 1
    assert s3.get_paginator.return_value.paginate.call_args.kwargs == {'Bucket': BUCKET, 'Prefix': 'f/'}
    assert s3.delete_objects.call_args.kwargs['Delete']['Objects'] == [
        {'Key': 'f/a.json', 'VersionId': '1'}, {'Key': 'f/c.json', 'VersionId': '3'}]


@pytest.mark.parametrize('scope', [None, WorkspaceScope(WS)])
def test_a_rows_folder_is_the_one_its_copies_are_written_to(scope):
    """The sweep's folder and the archive's key come from one builder (shared/raw_versions.py ``item_folder``), so a
    sweep row never names a folder the copies are not in."""
    row = {'pk': 'p', 'sk': 's', 'support_id': 'sup_1', 'created_at': CREATED}
    written = RawTarget(BUCKET, FEATURE_REQUESTS_SOURCE, date(2026, 3, 4), archive_key_stem('sup_1'), scope).key(
        'abcd', '.json')
    entry = gone.entry(scope, row)
    assert entry is not None
    assert (written.startswith(entry['folder']), entry['folder'].startswith(raw_root(scope))) == (True, True)


def test_an_entry_whose_folder_climbs_out_is_left_and_the_sweep_goes_on(aws, worker_context):
    """A stored entry whose folder is not a plain folder (a ``..`` segment) is logged and left, never handed to the
    deleter (which refuses it), and the row's other entries are swept."""
    table = aws['feature_requests']
    row = _support(table)
    folder = _copies(aws, row)
    good = gone.entry(None, row)
    assert good is not None
    sweep = gone.sweep_row(None, gone.KIND_DELETED, [{**good, 'folder': f'{folder}../'}, good])
    table.delete_item(Key={'pk': row['pk'], 'sk': row['sk']})
    aws['aggregates'].put_item(Item=sweep)

    result = handler.handle_event({'mode': gone.MODE, 'sweep': sweep['sk']}, worker_context)

    assert (_left(aws, folder), result['deleted_objects'], _sweeps(aws)[0]['status']) == (0, 2, gone.STATUS_SWEPT)


@pytest.mark.parametrize(('current', 'late'), [
    (None, True),                                              # gone since (a delete, a +1's re-key)
    ({'erased_at': '2026-03-04T10:00:01+00:00'}, True),        # an erasure changed it after the archived write
    ({'erased_at': '2026-03-04T09:59:59+00:00'}, False),       # an erasure before the write: the copy holds no address
    ({}, False),                                               # never erased
])
def test_a_copy_is_late_only_when_its_row_went_or_was_erased_after_its_write(current, late):
    assert gone.archived_late({'updated_at': '2026-03-04T10:00:00+00:00'}, current) is late


def test_a_sweep_row_takes_a_known_kind_and_entries():
    with pytest.raises(ValueError, match='not a sweep row'):
        gone.sweep_row(None, 'guess', [{'folder': 'f/', 'pk': 'p', 'sk': 's'}])
    with pytest.raises(ValueError, match='not a sweep row'):
        gone.sweep_row(None, gone.KIND_DELETED, [])
