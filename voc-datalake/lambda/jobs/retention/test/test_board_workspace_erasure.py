"""An erasure by email reaches a workspace's feedback boards (7.491.00's B4a; jobs/retention/boards.py, boards_rekey.py).

A workspace's request and +1 are the same rows under ``WS#{ws}#FR#{id}`` (shared/feature_requests_store.py). The
deployment's erasure by email finds them with its Scan, as it finds the deployment's, and changes each in its own
place: the request's reporter REMOVEd under its own key, the +1 re-keyed inside the workspace's partition (never into
the deployment's) and the workspace's request recounted. A workspace's rows' raw copies are under its own
ws/{ws}/raw/ (7.494.00), which their sweep deletes. Another person's rows, the deployment's and another workspace's, stay as they are.
"""
from __future__ import annotations

import contextlib
import json
from typing import Any

import pytest
from boto3.dynamodb.conditions import Key

from jobs.retention import handler
from jobs.retention.test.conftest import BUCKET, erasure_job
from jobs.retention.test.test_export_erasure import DONE, RUNNING, _seed_exports, _statuses
from jobs.retention.test.test_workspace_erasure import BASIS, JOB_ID, WS, WS_TWO, _versions
from shared.archive_keys import archive_key_stem
from shared.feature_boards_store import board_key
from shared.feature_requests_store import request_key, support_id_for, support_key
from shared.retention import BOARD_COUNTER
from shared.ws_repo import WorkspaceScope

ADDRESS = 'rhea@example.com'
OTHER = 'kai@example.com'
REQUEST = 'fr_0000000000000ab1'
CREATED = '2026-03-04T10:00:00+00:00'


def _seed(table: Any, workspace: WorkspaceScope | None, reporter: str, supporter: str) -> str:
    """One request filed by ``reporter`` with a +1 by ``supporter``, in ``workspace`` (the deployment's when None); the
    +1's id (derived from the supporter's address, as the store's)."""
    table.put_item(Item={
        **request_key(REQUEST, workspace=workspace), 'request_id': REQUEST, 'board_id': 'brd_sales', 'version': 0,
        'title': 'Split invoices', 'status': 'new', 'created_at': CREATED, 'reporter_email': reporter,
        'reporter_name': 'Reporter', 'totals': {'supporters': 1}, 'fields': {}})
    support_id = support_id_for(REQUEST, supporter)
    table.put_item(Item={
        **support_key(REQUEST, support_id, workspace=workspace), 'support_id': support_id, 'request_id': REQUEST,
        'email': supporter, 'name': 'Supporter', 'is_reporter': False, 'created_at': CREATED,
        'updated_at': CREATED})
    return support_id


def _supports(table: Any, workspace: WorkspaceScope | None, request_id: str = REQUEST) -> list[dict[str, Any]]:
    """The request's +1 rows in ``workspace`` (the deployment's when None)."""
    pk = request_key(request_id, workspace=workspace)['pk']
    return table.query(KeyConditionExpression=Key('pk').eq(pk) & Key('sk').begins_with('SUP#'))['Items']


def _erase(aws: dict[str, Any], context: Any) -> dict[str, Any]:
    return handler.handle_event(erasure_job(aws, JOB_ID, 'email', ADDRESS, legal_basis=BASIS,
                                            started_by_sub='sub-admin'), context)


def test_the_deployments_erasure_reaches_a_workspaces_request_and_support_in_their_own_place(aws, worker_context):
    table = aws['feature_requests']
    here = WorkspaceScope(WS)
    old_id = _seed(table, here, reporter=ADDRESS, supporter=ADDRESS)

    result = _erase(aws, worker_context)

    meta = table.get_item(Key=request_key(REQUEST, workspace=here))['Item']
    assert ('reporter_email' in meta, 'reporter_name' in meta, meta['title']) == (False, False, 'Split invoices')
    supports = _supports(table, here)
    # Re-keyed inside the workspace's partition: a new id keyed by the job's secret (erased_support_id), no address,
    # no name; the old id is gone.
    assert [row['support_id'] != old_id for row in supports] == [True]
    assert (supports[0].get('email'), supports[0].get('name')) == (None, None)
    assert table.get_item(Key=support_key(REQUEST, old_id, workspace=here)).get('Item') is None
    # Nothing was written into the deployment's partition of that id.
    assert _supports(table, None) == []
    assert table.get_item(Key=request_key(REQUEST)).get('Item') is None
    # The workspace's request was recounted: the de-identified +1 still counts.
    assert int(table.get_item(Key=request_key(REQUEST, workspace=here))['Item']['totals']['supporters']) == 1
    assert int(result[BOARD_COUNTER]) == 2
    assert ADDRESS not in json.dumps(table.scan()['Items'], default=str)


#: The secret every job of these tests is given at its first claim (the autouse ``fixed_secret``): a completed job's row
#: keeps none (runs.finish_erasure_job ``drop_rekey_key``), so a test that reads the ids afterwards keys them with this.
FIXED_SECRET = bytes(range(32))


@pytest.fixture(autouse=True)
def fixed_secret(monkeypatch):
    """runs.py's ``secrets.token_bytes`` gives this module's jobs ``FIXED_SECRET``."""
    from types import SimpleNamespace

    from jobs.retention import runs

    monkeypatch.setattr(runs, 'secrets', SimpleNamespace(token_bytes=lambda n: FIXED_SECRET[:n]))


def _job_secret() -> bytes:
    """The secret the job's first claim set (``FIXED_SECRET``: a completed job's row no longer holds it)."""
    return FIXED_SECRET


def _keyed(secret: bytes, old_id: str, request_id: str = REQUEST) -> str:
    """``erased_support_id`` as the test spells it: HMAC-SHA256 under the job's secret over request and old id."""
    import hashlib
    import hmac

    return 'sup_' + hmac.new(secret, f'{request_id}\x1f{old_id}'.encode(), hashlib.sha256).hexdigest()[:16]


def test_one_job_rekeys_every_places_support_of_the_request_to_one_key(aws, worker_context):
    """B5, the shared key (M3's delta meets default's copy at the deployment's key): the deployment's +1 and a
    workspace's of the same address and request (one old id), re-keyed by one job, get ONE id: ``sup_`` + the first 16
    hex of HMAC-SHA256 under the job row's own secret over the request's id and the old id, and nothing of the person:
    not the address, not the old, address-derived id. Each place keeps its own row and its own tombstone."""
    table = aws['feature_requests']
    here = WorkspaceScope(WS)
    old = {place: _seed(table, place, reporter=OTHER, supporter=ADDRESS) for place in (None, here)}

    _erase(aws, worker_context)

    expected = _keyed(_job_secret(), old[None])
    rekeyed = {place: _supports(table, place) for place in (None, here)}
    assert [[row['support_id'] for row in rows] for rows in rekeyed.values()] == [[expected], [expected]]
    for place, rows in rekeyed.items():
        assert old[place] not in json.dumps(rows, default=str)
        assert ADDRESS not in json.dumps(rows, default=str)
    tombstones = [row for row in aws['aggregates'].scan()['Items'] if row.get('support_id') == expected]
    assert sorted((row['job_id'], row.get('workspace_id', '')) for row in tombstones) == [(JOB_ID, ''), (JOB_ID, WS)]


def test_a_completed_jobs_secret_is_gone_and_was_never_anywhere_else(aws, worker_context):
    """The secret lives only while its job is unfinished: a completed job's row keeps none (beside ``value_hash`` it
    would let anyone who knows the address rebuild a re-keyed id). It was never anywhere else either: the job's answer,
    its audit row, every tombstone, every other row of voc-aggregates and the boards, a workspace's export of the row."""
    from jobs.workspace_export import entities

    table = aws['feature_requests']
    _seed(table, WorkspaceScope(WS), reporter=ADDRESS, supporter=ADDRESS)

    result = _erase(aws, worker_context)

    assert result['status'] == 'completed'
    secret = FIXED_SECRET.hex()
    job_row = aws['aggregates'].get_item(Key={'pk': 'JOB#erasure', 'sk': JOB_ID})['Item']
    assert 'rekey_key' not in job_row
    assert job_row.get('value_hash')  # the row itself is kept: the erasure's own record
    others = [row for row in aws['aggregates'].scan()['Items']
              if (row.get('pk'), row.get('sk')) != ('JOB#erasure', JOB_ID)]
    assert others  # its audit row and tombstones among them
    for written in (result, job_row, others, table.scan()['Items'], entities._shown('erasure_jobs', job_row)):
        assert secret not in json.dumps(written, default=str)
        assert 'rekey_key' not in json.dumps(written, default=str)


def _seeded_erasure(aws: Any, secret: bytes) -> tuple[Any, str, dict[str, Any]]:
    """The deployment's request with the address's +1 on it, and an email erasure run keyed by ``secret``: the board
    table, the +1's old id and the run."""
    from jobs.retention import runs

    table = aws['feature_requests']
    old_id = _seed(table, None, reporter=OTHER, supporter=ADDRESS)
    run = {**runs.new_run({}, 'erase'), 'field': 'email', 'job_id': JOB_ID, 'legal_basis': BASIS,
           'rekey_key': secret.hex()}
    return table, old_id, run


def _crash_then_again(aws: Any, secret: bytes, clock: Any = None) -> str:
    """One +1 of the erased address, erased by a job whose first ``rekey`` raises (a crash before its transaction),
    then the same page read again with the SAME run (a resumed invocation); ``clock`` stands in for ``now_iso`` when
    given. The +1's old id."""
    from unittest.mock import patch

    from jobs.retention import boards, boards_rekey

    table, old_id, run = _seeded_erasure(aws, secret)
    eraser = boards.BoardEraser(run, {'feature_requests': table, 'aggregates': aws['aggregates']}, None, '', ADDRESS)
    row = table.get_item(Key=support_key(REQUEST, old_id))['Item']
    real, calls = boards_rekey.rekey, []

    def crash_once(*args: Any, **kwargs: Any) -> str:
        calls.append(1)
        if len(calls) == 1:
            raise RuntimeError('stopped before the transaction')
        return real(*args, **kwargs)

    with contextlib.ExitStack() as stack:
        stack.enter_context(patch.object(boards_rekey, 'rekey', crash_once))
        if clock is not None:
            stack.enter_context(patch.object(boards, 'now_iso', clock))
        with contextlib.suppress(RuntimeError):
            eraser.erase(row)
        eraser.erase(row)
    return old_id


def test_a_page_read_again_before_the_rekey_leaves_one_tombstone_and_one_row(aws):
    """A job that put a +1's tombstone and stopped before its re-key, then reads the page again with the same run: the
    same secret gives the same new id, so the +1 ends as ONE re-keyed row under that id with ONE tombstone (with a
    random id per try it would leave two tombstones)."""
    secret = bytes.fromhex('3c' * 32)
    expected = _keyed(secret, _crash_then_again(aws, secret))
    assert [one['support_id'] for one in _supports(aws['feature_requests'], None)] == [expected]
    stones = [one for one in aws['aggregates'].scan()['Items'] if one.get('support_id') == expected]
    assert len(stones) == 1
    assert len([one for one in aws['aggregates'].scan()['Items'] if 'support_id' in one]) == 1


def test_a_retry_keeps_the_first_tombstone_as_written(aws):
    """The same job's second try at one +1 finds its tombstone stored and keeps it as first written: the record's time
    is the first try's, never the second's (tombstones are create-only), and the +1 ends re-keyed."""
    secret = bytes.fromhex('5d' * 32)
    times = iter(['2026-12-10T01:00:00+00:00', '2026-12-10T02:00:00+00:00'])
    expected = _keyed(secret, _crash_then_again(aws, secret, lambda: next(times)))
    [stone] = [one for one in aws['aggregates'].scan()['Items'] if one.get('support_id') == expected]
    assert stone['deidentified_at'] == '2026-12-10T01:00:00+00:00'
    assert [one['support_id'] for one in _supports(aws['feature_requests'], None)] == [expected]


def test_two_supports_of_one_address_on_one_request_get_two_keys(aws, worker_context):
    """An old random-id +1 beside the address-derived one, both of the erased address, on one request: their old ids
    differ, so one job re-keys them to two ids, each with its own tombstone; no collision, no ``SupportKeptChanging``,
    the job completes and no row keeps the address."""
    table = aws['feature_requests']
    derived = _seed(table, None, reporter=OTHER, supporter=ADDRESS)
    legacy = 'sup_00000000legacy01'
    table.put_item(Item={**support_key(REQUEST, legacy), 'support_id': legacy, 'request_id': REQUEST,
                         'email': ADDRESS, 'name': 'Supporter', 'is_reporter': False, 'created_at': CREATED,
                         'updated_at': CREATED})

    result = _erase(aws, worker_context)

    assert result['status'] == 'completed'
    secret = _job_secret()
    ids = sorted(row['support_id'] for row in _supports(table, None))
    assert ids == sorted([_keyed(secret, derived), _keyed(secret, legacy)])
    assert len(set(ids)) == 2
    stones = [row for row in aws['aggregates'].scan()['Items'] if row.get('support_id') in ids]
    assert sorted(row['support_id'] for row in stones) == ids
    assert ADDRESS not in json.dumps(table.scan()['Items'], default=str)


def test_another_persons_rows_in_the_deployment_and_another_workspace_stay_as_they_are(aws, worker_context):
    table = aws['feature_requests']
    _seed(table, WorkspaceScope(WS), reporter=ADDRESS, supporter=ADDRESS)
    kept = {place: _seed(table, place, reporter=OTHER, supporter=OTHER) for place in (None, WorkspaceScope(WS_TWO))}

    _erase(aws, worker_context)

    for place, support_id in kept.items():
        # read with .get: a row deleted, or a field removed, fails at the assertion, never before it
        meta = table.get_item(Key=request_key(REQUEST, workspace=place)).get('Item', {})
        assert meta.get('reporter_email') == OTHER
        support = table.get_item(Key=support_key(REQUEST, support_id, workspace=place)).get('Item', {})
        assert support.get('email') == OTHER


def test_a_workspaces_request_is_recounted_with_its_own_boards_template(aws, worker_context):
    """The recount reads the request and its board in the workspace: a service board's totals (``affected``), from a
    stale count; read in the deployment's partition it would find no request and leave the count as it was."""
    table = aws['feature_requests']
    here = WorkspaceScope(WS)
    table.put_item(Item={**board_key('brd_sales', workspace=here), 'board_id': 'brd_sales', 'template': 'service'})
    _seed(table, here, reporter=OTHER, supporter=ADDRESS)
    table.update_item(Key=request_key(REQUEST, workspace=here), UpdateExpression='SET totals = :stale',
                      ExpressionAttributeValues={':stale': {'supporters': 0}})

    _erase(aws, worker_context)

    totals = table.get_item(Key=request_key(REQUEST, workspace=here))['Item']['totals']
    assert (int(totals['supporters']), 'affected' in totals) == (1, True)


def test_a_workspaces_contact_only_support_and_request_lose_the_contact_and_keep_their_ids(aws, worker_context):
    """The address as a customer contact only: a +1's ``contact_email`` REMOVEd under its own workspace key, its id
    and supporter kept; a request's ``fields.contact_email`` too, its reporter kept; each record names the
    workspace."""
    table = aws['feature_requests']
    here = WorkspaceScope(WS)
    support_id = _seed(table, here, reporter=OTHER, supporter=OTHER)
    table.update_item(Key=support_key(REQUEST, support_id, workspace=here), UpdateExpression='SET contact_email = :a',
                      ExpressionAttributeValues={':a': ADDRESS})
    table.update_item(Key=request_key(REQUEST, workspace=here), UpdateExpression='SET #f = :f',
                      ExpressionAttributeNames={'#f': 'fields'},
                      ExpressionAttributeValues={':f': {'contact_email': ADDRESS, 'customer': 'Example'}})

    _erase(aws, worker_context)

    support = table.get_item(Key=support_key(REQUEST, support_id, workspace=here))['Item']
    assert (support['email'], 'contact_email' in support) == (OTHER, False)
    meta = table.get_item(Key=request_key(REQUEST, workspace=here))['Item']
    assert (meta['reporter_email'], meta['fields']) == (OTHER, {'customer': 'Example'})
    stones = aws['aggregates'].query(
        KeyConditionExpression=Key('pk').eq('AUDIT#tombstone#feature_requests'))['Items']
    assert stones
    assert {row.get('workspace_id') for row in stones} == {WS}


def test_a_workspaces_rows_raw_folders_are_swept_in_the_workspace_never_the_deployments(aws, worker_context):
    """A workspace's request and +1 keep their raw copies under its own ws/{ws}/raw/feature_requests/ (7.494.00): the
    erasure deletes every version there, and the deployment's folder of the same ids is never touched."""
    table = aws['feature_requests']
    support_id = _seed(table, WorkspaceScope(WS), reporter=ADDRESS, supporter=ADDRESS)
    stems = [archive_key_stem(one) for one in (REQUEST, support_id)]
    own = [f'ws/{WS}/raw/feature_requests/2026/03/04/{stem}/v1.json' for stem in stems]
    deployments = [f'raw/feature_requests/2026/03/04/{stem}/v1.json' for stem in stems]
    for key in own + deployments:
        aws['s3'].put_object(Bucket=BUCKET, Key=key, Body=b'{}')

    result = _erase(aws, worker_context)

    assert int(result['deleted_objects']) == 2
    left = {item['Key'] for item in aws['s3'].list_objects_v2(Bucket=BUCKET).get('Contents', [])}
    assert (set(own) & left, set(deployments) <= left) == (set(), True)


def test_erasing_a_workspaces_board_rows_clears_that_workspaces_exports_only(aws, worker_context):
    """A workspace's export copies its ws/{ws}/raw/, the board rows' copies with it (7.494.00): the erasure that
    de-identifies its rows marks its exports erased and deletes them; another workspace's stay."""
    _seed(aws['feature_requests'], WorkspaceScope(WS), reporter=ADDRESS, supporter=OTHER)
    _seed_exports(aws, WS)
    _seed_exports(aws, WS_TWO)

    result = _erase(aws, worker_context)

    assert result['status'] == 'completed'
    assert (_statuses(aws, WS), _versions(aws, f'ws/{WS}/exports/')) == ({DONE: 'erased', RUNNING: 'erased'}, [])
    assert _statuses(aws, WS_TWO) == {DONE: 'completed', RUNNING: 'running'}


def test_a_ws_key_naming_no_workspace_is_skipped_and_counted_never_changed(aws, worker_context):
    """(8.00.00, G97) A corrupt row no longer fails every erasure that matches it: the job completes, the row stays as
    it was, untombstoned, counted in ``unscoped_rows_skipped``."""
    table = aws['feature_requests']
    row = {'pk': f'WS#not-a-workspace#FR#{REQUEST}', 'sk': 'META', 'request_id': REQUEST, 'created_at': CREATED,
           'reporter_email': ADDRESS, 'reporter_name': 'Reporter'}
    table.put_item(Item=row)

    result = _erase(aws, worker_context)

    assert (result['status'], result['unscoped_rows_skipped']) == ('completed', 1)
    assert table.get_item(Key={'pk': row['pk'], 'sk': 'META'})['Item'] == row


def test_a_malformed_support_is_skipped_while_the_rest_of_its_page_is_erased(aws, worker_context):
    """(8.00.00, G97) A +1 under a ``WS#`` key naming no workspace is left out of its page, before any record or
    change: it keeps everything and gets no record, while the good deployment request beside it is de-identified."""
    table = aws['feature_requests']
    _seed(table, None, reporter=ADDRESS, supporter=OTHER)
    bad = {'pk': f'WS#not-a-workspace#FR#{REQUEST}', 'sk': f"SUP#{support_id_for(REQUEST, ADDRESS)}",
           'request_id': REQUEST, 'support_id': support_id_for(REQUEST, ADDRESS), 'email': ADDRESS,
           'created_at': CREATED, 'updated_at': CREATED}
    table.put_item(Item=bad)

    result = _erase(aws, worker_context)

    assert (result['status'], result['unscoped_rows_skipped']) == ('completed', 1)
    assert 'reporter_email' not in table.get_item(Key=request_key(REQUEST))['Item']
    assert table.get_item(Key={'pk': bad['pk'], 'sk': bad['sk']})['Item'] == bad
    records = aws['aggregates'].query(KeyConditionExpression=Key('pk').eq('AUDIT#tombstone#feature_requests'))['Items']
    assert records
    assert all('not-a-workspace' not in str(record.get('sk')) for record in records)


def test_a_rerun_meeting_its_first_rekey_after_the_person_gave_the_plus_one_again_rekeys_it_elsewhere(aws):
    """8.00.00 review (retention-01): the job's first run re-keyed the +1 to its id; the person then +1s again (the same
    address-derived old id comes back); the rerun (the same secret) finds its first re-key at that id: it re-keys the
    new +1 to an id of its own instead of failing ``SupportKeptChanging``, and no row keeps the address."""
    from jobs.retention import boards

    secret = bytes.fromhex('6e' * 32)
    table, old_id, run = _seeded_erasure(aws, secret)
    tables = {'feature_requests': table, 'aggregates': aws['aggregates']}
    boards.BoardEraser(run, tables, None, '', ADDRESS).erase(table.get_item(Key=support_key(REQUEST, old_id))['Item'])
    again = {**support_key(REQUEST, old_id), 'support_id': old_id, 'request_id': REQUEST, 'email': ADDRESS,
             'name': 'Supporter', 'is_reporter': False, 'created_at': '2026-12-01T10:00:00+00:00',
             'updated_at': '2026-12-01T10:00:00+00:00'}
    table.put_item(Item=again)

    boards.BoardEraser(run, tables, None, '', ADDRESS).erase(again)

    rows = _supports(table, None)
    assert len(rows) == 2
    assert _keyed(secret, old_id) in {row['support_id'] for row in rows}
    assert old_id not in {row['support_id'] for row in rows}
    assert ADDRESS not in json.dumps(rows, default=str)
