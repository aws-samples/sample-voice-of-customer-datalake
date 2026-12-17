"""voc-retention's ``erase_gone_copies`` mode (jobs/retention/gone_copies.py; the owner's item 1 of 12-15): default's
copy of a source M3's delta recorded as gone is deleted only when a deployment erasure tombstone covers that source,
its own tombstone first, every version after; every other gone key is counted and kept."""
from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any
from unittest.mock import MagicMock

import pytest
import time_machine
from boto3.dynamodb.conditions import Key
from botocore.exceptions import ClientError

from jobs.retention import gone_copies, handler, migration_hold, runs
from jobs.retention.copies import tombstone_key
from jobs.retention.test.conftest import BUCKET, days_ago
from shared import gone_labels, migration_lock
from shared.app_feedback_tag import FEEDBACK_FORM_SOURCE
from shared.archive_keys import archive_key_stem
from shared.erasure_jobs import job_key
from shared.feedback_keys import feedback_item_id
from shared.migration_freeze import FREEZE_KEY
from shared.platform_workspaces import create_default
from shared.raw_versions import item_folder, version_key
from shared.retention import REKEY_KEY_FIELD
from shared.retention_defaults import RETENTION_DEFAULTS_KEY, STATE_STRIPPED
from shared.test.migrate_scripts import LOADED_BY_MIGRATE_COPY, loaded_script, migrate_copy_script
from shared.test.repo_paths import repo_root
from shared.ws_repo import WorkspaceScope

DELTA = 'cutover-1'
JOB = 'eg_0123456789ab'
FID = 'a' * 32
OTHER_FID = 'b' * 32
SHA = '0123456789abcdef'
OTHER_WS = 'ws_01J0000000000000000000000Z'


def _default(aws: dict[str, Any]) -> str:
    return create_default(aws['workspaces'], '2025-01-01T00:00:00+00:00')


def _records(aws: dict[str, Any], ws: str, family: str, pages: list[list[str]], *, counted: int | None = None) -> None:
    """M3's records of ``family``'s gone sources (one page per list, ``GONE_PART`` keys a part, as
    migrate_copy.py ``objects_gone_records`` writes them) and its checkpoint (``counted`` pages, all by default)."""
    checkpoint = gone_copies.CHECKPOINT_SK.format(family=family, delta=DELTA)
    aws['workspaces'].put_item(Item={'pk': f'WS#{ws}', 'sk': checkpoint, 'pages': len(pages) if counted is None
                                     else counted, 'done': True})
    for number, keys in enumerate(pages, start=1):
        parts = [keys[start:start + 100] for start in range(0, len(keys), 100)] or [[]]
        for part, chunk in enumerate(parts):
            aws['workspaces'].put_item(Item={'pk': f'WS#{ws}', 'sk': f'{checkpoint}#gone#{number:06}#{part:03}',
                                             'gone': chunk, **({'parts': len(parts)} if part == 0 else {})})


def _job(aws: dict[str, Any], ws: str, job_id: str = JOB) -> dict[str, Any]:
    scope = WorkspaceScope(ws)
    aws['aggregates'].put_item(Item={**job_key(job_id, scope), 'job_id': job_id, 'status': 'queued',
                                     'workspace_id': ws, 'kind': gone_copies.MODE, 'delta': DELTA,
                                     'legal_basis': 'Art. 17 request'})
    return {'mode': gone_copies.MODE, 'workspace_id': ws, 'delta': DELTA, 'job_id': job_id}


def _put(aws: dict[str, Any], key: str, versions: int = 1) -> None:
    for n in range(versions):
        aws['s3'].put_object(Bucket=BUCKET, Key=key, Body=f'v{n}'.encode())


def _erased(aws: dict[str, Any], platform: str, feedback_id: str, mode: str = 'erase',
            basis: str | None = None, deleted_at: datetime | None = None) -> None:
    """A deployment tombstone of the item, deleted after the copies a test made (an hour from now, unless given)."""
    at = deleted_at or datetime.now(UTC) + timedelta(hours=1)
    aws['aggregates'].put_item(Item={**tombstone_key(platform, feedback_id), 'mode': mode, 'source': platform,
                                     'deleted_at': at.isoformat(), **({'legal_basis': basis} if basis else {})})



def _erased_world(aws: dict[str, Any], **tombstone: Any) -> tuple[str, str]:
    """Default's workspace, one Silver copy in it whose deployment item a tombstone covers (``_erased``'s fields), and
    M3's record of its gone source: default's id and the source key."""
    ws = _default(aws)
    source = f'silver/web/{FID}/{SHA}.json'
    _put(aws, f'ws/{ws}/{source}')
    _erased(aws, 'web', FID, **tombstone)
    _records(aws, ws, 'silver', [[source]])
    return ws, source


def _two_erased_copies(aws: dict[str, Any]) -> tuple[str, list[str]]:
    """Default's workspace, two Silver copies each a tombstone covers, M3's records of their sources one page each (a
    hand-over between them): default's id and the two source keys."""
    ws = _default(aws)
    keys = [f'silver/web/{n:032x}/{SHA}.json' for n in range(2)]
    for n, key in enumerate(keys):
        _put(aws, f'ws/{ws}/{key}')
        _erased(aws, 'web', f'{n:032x}')
    _records(aws, ws, 'silver', [[keys[0]], [keys[1]]])
    return ws, keys


def _outcome(aws: dict[str, Any], ws: str, source: str, context: Any) -> tuple[Any, Any, int]:
    """The job run on default's records: its copies erased, its copies not erased, and ``source``'s copy's versions
    left (each test asserts them)."""
    result = _run(_job(aws, ws), context)
    return result['gone_copies_erased'], result['gone_not_erased'], _versions(aws, f'ws/{ws}/{source}')

def _source_run(aws: dict[str, Any], source: str, started: datetime, **changed: Any) -> dict[str, str]:
    """A whole-source erasure's run row (runs.py ``write_audit``: ``field: source``), completed; its key."""
    key = {'pk': runs.AUDIT_PK, 'sk': f'{started.isoformat()}#run{source}'}
    aws['aggregates'].put_item(Item={**key, 'run_id': f'run{source}', 'mode': 'erase', 'status': 'completed',
                                     'field': 'source', 'source': source, 'legal_basis': 'Art. 17, whole source',
                                     'started_at': started.isoformat(), 'finished_at': started.isoformat(),
                                     **changed})
    return key


def _versions(aws: dict[str, Any], key: str) -> int:
    page = aws['s3'].list_object_versions(Bucket=BUCKET, Prefix=key)
    return sum(entry['Key'] == key for entry in [*page.get('Versions', []), *page.get('DeleteMarkers', [])])


def _job_row(aws: dict[str, Any], ws: str) -> dict[str, Any]:
    return aws['aggregates'].get_item(Key=job_key(JOB, WorkspaceScope(ws)))['Item']


def _copy_tombstones(aws: dict[str, Any]) -> list[dict[str, Any]]:
    pk = tombstone_key(gone_copies.TOMBSTONE_SOURCE, '')['pk']
    return aws['aggregates'].query(KeyConditionExpression=Key('pk').eq(pk))['Items']


def _run(event: dict[str, Any], context: Any) -> dict[str, Any]:
    return handler.handle_event(event, context)


def test_an_erased_sources_silver_and_raw_copies_go_each_after_its_own_tombstone(aws, worker_context):
    ws = _default(aws)
    silver, raw = f'silver/web/{FID}/{SHA}.json', f'raw/web/2025/01/02/msg-1/{SHA}.json'
    for source in (silver, raw):
        _put(aws, f'ws/{ws}/{source}', versions=2)
    _erased(aws, 'web', FID)
    _erased(aws, 'web', feedback_item_id('web', 'msg-1'))
    _records(aws, ws, 'silver', [[silver]])
    _records(aws, ws, 'raw', [[raw]])
    result = _run(_job(aws, ws), worker_context)
    assert result['status'] == 'completed'
    assert (result['gone_read'], result['gone_copies_erased'], result['gone_unlabelled']) == (2, 2, 0)
    assert _versions(aws, f'ws/{ws}/{silver}') == 0
    assert _versions(aws, f'ws/{ws}/{raw}') == 0
    stones = _copy_tombstones(aws)
    assert sorted(stone['family'] for stone in stones) == ['raw', 'silver']
    for stone in stones:
        assert stone['sk'].startswith(f'{ws}#{stone["family"]}#')
        assert len(stone['sk'].rpartition('#')[2]) == 64
        assert (stone['store'], stone['job_id'], stone['legal_basis']) == ('s3', JOB, 'Art. 17 request')
        assert stone['covered_by']['pk'] == 'AUDIT#tombstone#web'
        assert all(FID not in str(value) and 'msg-1' not in str(value) for name, value in stone.items()
                   if name != 'covered_by')
    row = _job_row(aws, ws)
    assert (row['status'], row['gone_copies_erased']) == ('completed', 2)
    audits = aws['aggregates'].query(KeyConditionExpression=Key('pk').eq(runs.AUDIT_PK))['Items']
    assert [(audit['mode'], audit['gone_copies_erased']) for audit in audits] == [(gone_copies.MODE, 2)]
    assert migration_lock.holder(aws['aggregates'], datetime.now(UTC)) is None


def test_a_source_no_erasure_covers_is_counted_and_its_copy_kept(aws, worker_context):
    """No tombstone and no whole-source run, a hashed stem, a whole file, the S3 import originals and every key of
    the other families: counted, never deleted, never tombstoned."""
    ws = _default(aws)
    untombstoned, retained = f'silver/web/{OTHER_FID}/{SHA}.json', f'silver/csv/{FID}/{SHA}.json'
    hashed, whole = f'raw/web/2025/01/02/h.{"c" * 64}/{SHA}.json', 'raw/web/uploads/file.csv'
    imported = f'raw/s3_import/2025/01/02/msg-2/{SHA}.json'
    _erased(aws, 's3_import', feedback_item_id('s3_import', 'msg-2'))
    silver_and_raw = {'silver': [untombstoned, retained], 'raw': [hashed, whole, imported]}
    others = {'memory-imports': ['memory-imports/imp-1.json'], 'processed': ['processed/src/file.csv'],
              'engineering': ['ws/default/runs/r1/report.json']}
    for family, keys in {**silver_and_raw, **others}.items():
        _records(aws, ws, family, [keys])
    for key in [*silver_and_raw['silver'], *silver_and_raw['raw'], 'memory-imports/imp-1.json']:
        _put(aws, f'ws/{ws}/{key}')
    result = _run(_job(aws, ws), worker_context)
    # the two labelled Silver keys no tombstone covers apart from the six that name no item
    counted = ('status', 'gone_read', 'gone_unlabelled', 'gone_not_erased', 'gone_copies_erased')
    assert tuple(result[name] for name in counted) == ('completed', 8, 6, 2, 0)
    assert all(_versions(aws, f'ws/{ws}/{key}') == 1 for key in [*silver_and_raw['silver'], *silver_and_raw['raw']])
    assert _copy_tombstones(aws) == []


def test_a_source_back_or_a_copy_already_gone_is_skipped_and_counted(aws, worker_context):
    ws = _default(aws)
    back, absent = f'silver/web/{FID}/{SHA}.json', f'silver/web/{OTHER_FID}/{SHA}.json'
    _put(aws, back)   # the source has a current version again
    _put(aws, f'ws/{ws}/{back}')
    _erased(aws, 'web', FID)
    _erased(aws, 'web', OTHER_FID)
    _records(aws, ws, 'silver', [[back, absent]])
    result = _run(_job(aws, ws), worker_context)
    assert (result['gone_copy_source_back'], result['gone_copy_absent'], result['gone_copies_erased']) == (1, 1, 0)
    assert _versions(aws, f'ws/{ws}/{back}') == 1
    assert _copy_tombstones(aws) == []


def test_a_source_under_a_delete_marker_is_still_gone(aws, worker_context):
    _put(aws, f'silver/web/{FID}/{SHA}.json')   # the deployment's own source, then gone (a delete marker)
    aws['s3'].delete_object(Bucket=BUCKET, Key=f'silver/web/{FID}/{SHA}.json')
    ws, source = _erased_world(aws)
    assert _outcome(aws, ws, source, worker_context) == (1, 0, 0)


def test_only_the_pages_and_parts_m3_counted_are_read(aws, worker_context):
    """A page past the checkpoint's ``pages`` and a part past its part 0's ``parts`` are an earlier walk's leftovers."""
    ws = _default(aws)
    keys = [f'silver/web/{n:032x}/{SHA}.json' for n in range(3)]
    for n, key in enumerate(keys):
        _put(aws, f'ws/{ws}/{key}')
        _erased(aws, 'web', f'{n:032x}')
    _records(aws, ws, 'silver', [[keys[0]], [keys[1]]], counted=1)
    checkpoint = gone_copies.CHECKPOINT_SK.format(family='silver', delta=DELTA)
    aws['workspaces'].put_item(Item={'pk': f'WS#{ws}', 'sk': f'{checkpoint}#gone#000001#001', 'gone': [keys[2]]})
    result = _run(_job(aws, ws), worker_context)
    assert (result['gone_read'], result['gone_copies_erased']) == (1, 1)
    assert [_versions(aws, f'ws/{ws}/{key}') for key in keys] == [0, 1, 1]


def test_another_passes_records_are_never_read(aws, worker_context):
    ws, source = _erased_world(aws)
    event = {**_job(aws, ws), 'delta': 'cutover-2'}
    aws['aggregates'].update_item(Key=job_key(JOB, WorkspaceScope(ws)), UpdateExpression='SET #d = :d',
                                  ExpressionAttributeNames={'#d': 'delta'},
                                  ExpressionAttributeValues={':d': 'cutover-2'})
    result = _run(event, worker_context)
    assert (result['status'], result['gone_read']) == ('completed', 0)
    assert _versions(aws, f'ws/{ws}/{source}') == 1


@pytest.mark.parametrize('case', ['frozen', 'lock_held', 'another_workspace', 'active_default'])
def test_it_runs_only_for_the_migrating_default_unfrozen_and_holding_the_lock(aws, worker_context, case):
    ws, source = _erased_world(aws)
    event = _job(aws, ws)
    if case == 'frozen':
        aws['workspaces'].put_item(Item={**FREEZE_KEY, 'holder': 'migration-m3-1'})
    elif case == 'lock_held':
        migration_lock.take(aws['aggregates'], 'migration-m3-1', datetime.now(UTC) - timedelta(minutes=1))
    elif case == 'another_workspace':
        event = {**event, 'workspace_id': OTHER_WS}
    else:
        aws['workspaces'].update_item(Key={'pk': f'WS#{ws}', 'sk': 'META'}, UpdateExpression='SET #s = :a',
                                      ExpressionAttributeNames={'#s': 'status'},
                                      ExpressionAttributeValues={':a': 'active'})
    reason = {'frozen': 'frozen', 'lock_held': 'migration_lock_held'}.get(case, 'not_the_migrating_default')
    assert _run(event, worker_context) == {'status': 'refused', 'reason': reason}
    assert _versions(aws, f'ws/{ws}/{source}') == 1
    row = _job_row(aws, ws)
    # the refused job's row reads failed with why (another workspace's event names no row of this one: it stays)
    assert (row['status'], row.get('error')) == (('queued', None) if case == 'another_workspace'
                                                 else ('failed', f'Stopped: {reason}'))
    assert 'Item' not in aws['aggregates'].get_item(Key=job_key(JOB, WorkspaceScope(OTHER_WS)))   # none made


@pytest.mark.parametrize('event', [
    {'workspace_id': 'default', 'delta': DELTA, 'job_id': JOB},
    {'delta': 'a#b', 'job_id': JOB},
    {'delta': DELTA, 'job_id': 'er_0123456789ab'},
    {'delta': DELTA},
    {'delta': DELTA, 'job_id': JOB, 'run': {'generation': 'one'}},
    {'delta': DELTA, 'job_id': JOB, 'run': {'cursor': {'family': 'raw', 'page': 0}}},
])
def test_an_event_it_cannot_run_is_ignored(aws, worker_context, event):
    ws = _default(aws)
    assert _run({'mode': gone_copies.MODE, 'workspace_id': ws, **event}, worker_context) == {'status': 'ignored'}


def test_a_finished_job_runs_nothing(aws, worker_context):
    ws = _default(aws)
    event = _job(aws, ws)
    aws['aggregates'].update_item(Key=job_key(JOB, WorkspaceScope(ws)), UpdateExpression='SET #s = :c',
                                  ExpressionAttributeNames={'#s': 'status'},
                                  ExpressionAttributeValues={':c': 'completed'})
    assert _run(event, worker_context) == {'status': 'nothing_to_do'}
    assert migration_lock.holder(aws['aggregates'], datetime.now(UTC)) is None


def test_it_hands_over_with_its_cursor_and_counts_and_the_next_invocation_ends_it(aws, worker_context, invoke_mock):
    ws, keys = _two_erased_copies(aws)
    worker_context.get_remaining_time_in_millis.side_effect = [900_000, 1_000]
    assert _run(_job(aws, ws), worker_context)['status'] == 'continued'
    assert [_versions(aws, f'ws/{ws}/{key}') for key in keys] == [0, 1]
    ((function, payload), _) = invoke_mock.call_args
    assert function == 'voc-retention'
    assert payload['run']['cursor']['family'] == 'silver'
    assert payload['run']['gone_copies_erased'] == 1
    assert migration_lock.holder(aws['aggregates'], datetime.now(UTC)) is not None
    worker_context.get_remaining_time_in_millis.side_effect = None
    result = _run(payload, worker_context)
    assert (result['status'], result['gone_read'], result['gone_copies_erased']) == ('completed', 2, 2)
    assert [_versions(aws, f'ws/{ws}/{key}') for key in keys] == [0, 0]
    assert len(_copy_tombstones(aws)) == 2


def test_a_hand_over_inside_a_page_of_several_parts_reads_its_other_parts(aws, worker_context, invoke_mock):
    """A page of more than ``GONE_PART`` keys is several records: one handed over after its part 0 resumes at part 1."""
    ws = _default(aws)
    keys = [f'silver/web/{n:032x}/{SHA}.json' for n in range(150)]
    for n, key in enumerate(keys):
        _put(aws, f'ws/{ws}/{key}')
        _erased(aws, 'web', f'{n:032x}')
    _records(aws, ws, 'silver', [keys])
    worker_context.get_remaining_time_in_millis.side_effect = [900_000, 1_000]
    assert _run(_job(aws, ws), worker_context)['status'] == 'continued'
    ((_, payload), _) = invoke_mock.call_args
    worker_context.get_remaining_time_in_millis.side_effect = None
    result = _run(payload, worker_context)
    assert (result['status'], result['gone_read'], result['gone_copies_erased']) == ('completed', 150, 150)
    assert sum(_versions(aws, f'ws/{ws}/{key}') for key in keys) == 0


def test_a_rerun_of_a_key_keeps_its_first_tombstone(aws):
    """The same job's secret gives a key the same tombstone: written once (a retried page never adds a second)."""
    ws = _default(aws)
    source = f'silver/web/{FID}/{SHA}.json'
    _erased(aws, 'web', FID)
    _records(aws, ws, 'silver', [[source]])
    run = gone_copies.parse_event(_job(aws, ws))
    assert run is not None
    walk = gone_copies.Walk({'aggregates': aws['aggregates'], 'workspaces': aws['workspaces']}, aws['s3'], BUCKET,
                            run, 'ab' * 32, 'basis', lambda: True)
    walk.tombstone('silver', f'ws/{ws}/{source}', {'pk': 'AUDIT#tombstone#web', 'sk': FID})
    first = _copy_tombstones(aws)
    walk.tombstone('silver', f'ws/{ws}/{source}', {'pk': 'AUDIT#tombstone#web', 'sk': FID})
    assert _copy_tombstones(aws) == first


@pytest.mark.parametrize(('family', 'source', 'label'), [
    ('silver', f'silver/h.{"d" * 64}/{FID}/{SHA}.json', None),
    ('silver', f'silver/web/{FID}', None),
    ('raw', 'raw/web/2025/01/02/msg-1.json', ('web', feedback_item_id('web', 'msg-1'))),
    ('raw', 'raw/web/uploads/file.csv', None),
    ('raw', f'ws/{OTHER_WS}/raw/web/2025/01/02/msg-1/{SHA}.json', None),
])
def test_label_of_names_an_item_only_for_a_key_that_holds_its_id(family, source, label):
    """The cases the deleting reader leans on that shared/test/test_gone_labels.py leaves out (a hashed platform, a
    Silver key too short, a flat raw archive, a raw folder that is no date, another workspace's key)."""
    assert gone_labels.label_of(family, source) == label


def test_only_raw_and_silver_copies_are_ever_deletable():
    """The mode's own families (``DELETABLE``), never the labelling rule's, so a family M3's readers add for a report
    cannot widen what this mode deletes; LOCKSTEP shared/retention.py ``migration_copy_key``."""
    assert {'raw', 'silver'} == set(gone_copies.DELETABLE)
    scope = WorkspaceScope(OTHER_WS)
    for family in ('memory-imports', 'processed', 'engineering'):
        assert gone_copies.candidates(family, [f'{family}/a.json'], scope) == ([], 1)


@pytest.fixture(scope='module')
def copy_script():
    yield from migrate_copy_script()


def test_the_families_and_the_record_keys_are_m3s_own(copy_script):
    """LOCKSTEP with the script that writes the records (loaded by path, as the scripts' own tests do)."""
    copy, gone = copy_script, copy_script.objects_gone
    assert tuple(walk.family for walk in gone.WALKS) == gone_copies.FAMILIES
    for family in gone_copies.FAMILIES:
        key = copy.objects_gone_key(OTHER_WS, family, DELTA)
        assert key['sk'] == gone_copies.CHECKPOINT_SK.format(family=family, delta=DELTA)
        assert copy.objects_gone_records(key, 1, ['x'])[0]['sk'].startswith(key['sk'] + gone_copies.GONE_MARK)


def test_a_failed_read_fails_the_job_by_its_type_and_frees_the_lock(aws, worker_context, monkeypatch):
    ws, source = _erased_world(aws)

    def unreadable(*_args: Any) -> None:
        raise ClientError({'Error': {'Code': 'SlowDown', 'Message': source}}, 'ListObjectVersions')

    monkeypatch.setattr(gone_copies, '_versions', unreadable)
    assert _run(_job(aws, ws), worker_context)['status'] == 'failed'
    row = _job_row(aws, ws)
    assert (row['status'], row['error']) == ('failed', 'Run failed (ClientError)')
    assert source not in str(row)
    assert _versions(aws, f'ws/{ws}/{source}') == 1
    assert migration_lock.holder(aws['aggregates'], datetime.now(UTC)) is None


def test_a_run_past_its_hand_over_cap_fails_named(aws, worker_context):
    ws = _default(aws)
    event = {**_job(aws, ws), 'run': {'generation': gone_copies.MAX_GENERATIONS}}
    assert _run(event, worker_context)['status'] == 'failed'
    assert _job_row(aws, ws)['error'] == 'Stopped after too many hand-overs'


def _one_erased_copy(aws: dict[str, Any]) -> tuple[str, str]:
    """Default, one erased source's Silver copy and its record: ``(ws, the copy's key)``."""
    ws, source = _erased_world(aws)
    return ws, f'ws/{ws}/{source}'


def _aws_fault(*_args: Any, **_kwargs: Any) -> Any:
    raise ClientError({'Error': {'Code': 'InternalError', 'Message': 'fault'}}, 'Fault')


def test_the_tombstone_is_written_before_the_delete(aws, worker_context, monkeypatch):
    """A delete that fails leaves the copy's tombstone written; a tombstone that cannot be written deletes nothing."""
    ws, copy = _one_erased_copy(aws)
    monkeypatch.setattr(gone_copies, 'delete_key_versions', _aws_fault)
    assert _run(_job(aws, ws), worker_context)['status'] == 'failed'
    assert len(_copy_tombstones(aws)) == 1
    assert _versions(aws, copy) == 1


def test_a_tombstone_not_written_deletes_nothing(aws, worker_context, monkeypatch):
    ws, copy = _one_erased_copy(aws)
    monkeypatch.setattr(gone_copies.Walk, 'tombstone', _aws_fault)
    assert _run(_job(aws, ws), worker_context)['status'] == 'failed'
    assert _versions(aws, copy) == 1


def test_a_completed_job_spends_its_secret_and_a_failed_one_keeps_it(aws, worker_context, monkeypatch):
    ws, _copy = _one_erased_copy(aws)
    rekey = {'pk': job_key(JOB, WorkspaceScope(ws))['pk'], 'sk': f'{runs.REKEY_ROW_PREFIX}{JOB}'}
    assert _run(_job(aws, ws), worker_context)['status'] == 'completed'
    assert REKEY_KEY_FIELD not in aws['aggregates'].get_item(Key=rekey)['Item']
    other = 'eg_ba9876543210'
    monkeypatch.setattr(gone_copies, '_versions', _aws_fault)
    assert _run(_job(aws, ws, other), worker_context)['status'] == 'failed'
    row = aws['aggregates'].get_item(Key={**rekey, 'sk': f'{runs.REKEY_ROW_PREFIX}{other}'})['Item']
    assert len(row[REKEY_KEY_FIELD]) == 64


def test_a_hand_over_writes_its_counts_on_the_running_job(aws, worker_context, invoke_mock):
    ws, _keys = _two_erased_copies(aws)
    worker_context.get_remaining_time_in_millis.side_effect = [900_000, 1_000]
    assert _run(_job(aws, ws), worker_context)['status'] == 'continued'
    row = _job_row(aws, ws)
    assert (row['status'], row['gone_copies_erased'], row['phase']) == ('running', 1, 'silver')
    assert invoke_mock.call_count == 1


@pytest.mark.parametrize('case', ['frozen', 'lock_taken'])
def test_a_hand_over_that_is_refused_ends_its_job_failed_and_frees_the_lock(aws, worker_context, case):
    """The run held the lock and its job is running: a refusal at a later invocation ends it, named."""
    ws, copy = _one_erased_copy(aws)
    event = _job(aws, ws)
    aws['aggregates'].update_item(Key=job_key(JOB, WorkspaceScope(ws)), UpdateExpression='SET #s = :r',
                                  ExpressionAttributeNames={'#s': 'status'},
                                  ExpressionAttributeValues={':r': 'running'})
    holder = 'migration-m3-1' if case == 'lock_taken' else f'erasure-{JOB}'
    migration_lock.take(aws['aggregates'], holder, datetime.now(UTC))
    if case == 'frozen':
        aws['workspaces'].put_item(Item={**FREEZE_KEY, 'holder': 'migration-m3-1'})
    result = _run({**event, 'run': {'run_id': JOB, 'generation': 1}}, worker_context)
    reason = {'frozen': 'frozen', 'lock_taken': 'migration_lock_held'}[case]
    assert result['status'] == 'failed'
    assert _job_row(aws, ws)['error'] == f'Stopped: {reason}'
    assert _versions(aws, copy) == 1
    assert migration_lock.holder(aws['aggregates'], datetime.now(UTC)) == (
        'migration-m3-1' if case == 'lock_taken' else None)


def test_a_failed_invoke_or_a_lock_it_cannot_renew_ends_the_job_failed(aws, worker_context, invoke_mock, monkeypatch):
    ws, _keys = _two_erased_copies(aws)
    invoke_mock.side_effect = _aws_fault
    worker_context.get_remaining_time_in_millis.side_effect = [900_000, 1_000]
    assert _run(_job(aws, ws), worker_context)['status'] == 'failed'
    assert _job_row(aws, ws)['error'] == 'Run failed (ClientError)'
    assert migration_lock.holder(aws['aggregates'], datetime.now(UTC)) is None
    other = 'eg_ba9876543210'
    monkeypatch.setattr(migration_lock, 'renew', lambda *_args: False)
    worker_context.get_remaining_time_in_millis.side_effect = None
    assert _run(_job(aws, ws, other), worker_context)['status'] == 'failed'
    row = aws['aggregates'].get_item(Key=job_key(other, WorkspaceScope(ws)))['Item']
    assert (row['error'], row['gone_read']) == ('Run failed (LockLost)', 1)


def test_a_part_its_page_counts_but_not_there_fails_the_job(aws, worker_context):
    ws = _default(aws)
    checkpoint = gone_copies.CHECKPOINT_SK.format(family='silver', delta=DELTA)
    aws['workspaces'].put_item(Item={'pk': f'WS#{ws}', 'sk': checkpoint, 'pages': 1})
    aws['workspaces'].put_item(Item={'pk': f'WS#{ws}', 'sk': f'{checkpoint}#gone#000001#000', 'gone': [], 'parts': 2})
    assert _run(_job(aws, ws), worker_context)['status'] == 'failed'
    assert _job_row(aws, ws)['error'] == 'Run failed (RecordMissing)'


def test_a_page_its_checkpoint_counts_with_no_part_zero_fails_the_job(aws, worker_context):
    """M3 writes every counted page's part 0 (an empty page's too): one not there is lost records, never no keys."""
    ws, copy = _one_erased_copy(aws)
    checkpoint = gone_copies.CHECKPOINT_SK.format(family='silver', delta=DELTA)
    aws['workspaces'].put_item(Item={'pk': f'WS#{ws}', 'sk': checkpoint, 'pages': 2})
    assert _run(_job(aws, ws), worker_context)['status'] == 'failed'
    assert _job_row(aws, ws)['error'] == 'Run failed (RecordMissing)'
    assert _versions(aws, copy) == 0   # page 1's copy went before page 2 was found missing


@pytest.mark.parametrize('fault', ['freeze_read', 'claim'])
def test_a_read_or_a_claim_that_faults_after_the_lock_frees_it(aws, worker_context, monkeypatch, fault):
    ws, copy = _one_erased_copy(aws)
    target = 'deployment_frozen' if fault == 'freeze_read' else 'claim_erasure_job'
    monkeypatch.setattr(gone_copies, target, _aws_fault)
    with pytest.raises(ClientError):
        _run(_job(aws, ws), worker_context)
    assert migration_lock.holder(aws['aggregates'], datetime.now(UTC)) is None
    assert _versions(aws, copy) == 1


def test_the_dry_runs_count_reads_what_the_mode_would_erase_and_writes_nothing(aws, erase_script):
    """The operator's dry run (release (ii)): per family, the gone keys, those an erase tombstone covers, the labelled
    ones none covers and the unlabelled ones; bounded by records, never a key; nothing deleted or written."""
    ws, copy = _one_erased_copy(aws)
    _records(aws, ws, 'raw', [[f'raw/web/2025/01/02/msg-9/{SHA}.json', 'raw/web/uploads/file.csv']])
    _records(aws, ws, 'processed', [['processed/src/file.csv']])
    before = aws['aggregates'].scan()['Items'], aws['workspaces'].scan()['Items']
    found = erase_script.counted(aws['workspaces'], aws['aggregates'], ws, DELTA, max_records=10)
    assert found == {'more': False, 'families': {
        'raw': {'gone': 2, 'would_erase': 0, 'would_erase_if_copied_before_its_run': 0, 'gone_not_erased': 1,
                'gone_unlabelled': 1},
        'silver': {'gone': 1, 'would_erase': 1, 'would_erase_if_copied_before_its_run': 0, 'gone_not_erased': 0,
                   'gone_unlabelled': 0},
        'memory-imports': dict.fromkeys(erase_script.DRY_RUN_COUNTS, 0),
        'processed': {'gone': 1, 'would_erase': 0, 'would_erase_if_copied_before_its_run': 0, 'gone_not_erased': 0,
                      'gone_unlabelled': 1},
        'engineering': dict.fromkeys(erase_script.DRY_RUN_COUNTS, 0)}}
    assert _versions(aws, copy) == 1
    assert (aws['aggregates'].scan()['Items'], aws['workspaces'].scan()['Items']) == before
    bounded = erase_script.counted(aws['workspaces'], aws['aggregates'], ws, DELTA, max_records=1)
    assert (bounded['more'], bounded['families']['raw']['gone'], 'silver' in bounded['families']) == (True, 2, True)
    assert bounded['families']['silver']['gone'] == 0


@pytest.mark.parametrize('field', ['delta', 'workspace_id'])
def test_a_job_row_that_names_another_pass_or_workspace_is_failed_and_never_walked(aws, worker_context, field):
    ws, copy = _one_erased_copy(aws)
    event = _job(aws, ws)
    aws['aggregates'].update_item(Key=job_key(JOB, WorkspaceScope(ws)), UpdateExpression='SET #f = :v',
                                  ExpressionAttributeNames={'#f': field},
                                  ExpressionAttributeValues={':v': 'cutover-0' if field == 'delta' else OTHER_WS})
    assert _run(event, worker_context)['status'] == 'failed'
    assert _job_row(aws, ws)['error'] == 'Stopped: job_mismatch'
    assert _versions(aws, copy) == 1


@pytest.fixture(scope='module')
def erase_script():
    yield from loaded_script('erase_gone_copies', repo_root() / 'scripts' / 'workspaces' / 'erase_gone_copies.py',
                             (*LOADED_BY_MIGRATE_COPY, 'migrate_hold_alarm'))


def test_the_worker_runs_the_job_row_the_operators_command_writes(aws, worker_context, erase_script):
    """The command's own row (scripts/workspaces/erase_gone_copies.py ``job_row``), as written, claimed and run."""
    ws, copy = _one_erased_copy(aws)
    row = erase_script.job_row(ws, JOB, delta=DELTA, legal_basis='Art. 17 request', operator='operator-role',
                               at='2026-12-15T12:00:00+00:00')
    erase_script.put_job(aws['aggregates'], row)
    result = _run({'mode': gone_copies.MODE, 'workspace_id': ws, 'delta': DELTA, 'job_id': JOB}, worker_context)
    assert (result['status'], result['gone_copies_erased']) == ('completed', 1)
    assert _versions(aws, copy) == 0
    assert _job_row(aws, ws)['status'] == 'completed'


def test_a_feedback_forms_archive_is_labelled_by_its_feedback_id_as_the_writers_build_it():
    """LOCKSTEP with shared/feedback_form_raw.py: a submission's archive's stem is its ``feedback_id``."""
    feedback_id = '0f8fad5b-d9cb-469f-a165-70867728950e'
    folder = item_folder(FEEDBACK_FORM_SOURCE, datetime(2025, 1, 2, tzinfo=UTC).date(), archive_key_stem(feedback_id))
    assert gone_labels.label_of('raw', version_key(folder, SHA)) == (FEEDBACK_FORM_SOURCE, feedback_id)


def test_a_retention_windows_tombstone_covers_its_source_and_lends_the_copy_its_basis(aws, worker_context):
    """The owner's A (12-15 08:56): the deployment's own retention removed the source; its copy goes the same way."""
    ws, source = _erased_world(aws, mode='retention', basis='Retention policy: 365 days')
    assert _outcome(aws, ws, source, worker_context) == (1, 0, 0)
    (stone,) = _copy_tombstones(aws)
    assert (stone['legal_basis'], stone['covered_by']['sk'], stone['covered_by']['mode']) == (
        'Retention policy: 365 days', FID, 'retention')


def test_an_erasure_tombstone_lends_the_copy_its_basis_else_the_jobs(aws, worker_context):
    ws = _default(aws)
    with_basis, without = f'silver/web/{FID}/{SHA}.json', f'silver/web/{OTHER_FID}/{SHA}.json'
    for key in (with_basis, without):
        _put(aws, f'ws/{ws}/{key}')
    _erased(aws, 'web', FID, basis='Art. 17 request 4411')
    _erased(aws, 'web', OTHER_FID)
    _records(aws, ws, 'silver', [[with_basis, without]])
    assert _run(_job(aws, ws), worker_context)['gone_copies_erased'] == 2
    bases = {stone['covered_by']['sk']: stone['legal_basis'] for stone in _copy_tombstones(aws)}
    assert bases == {FID: 'Art. 17 request 4411', OTHER_FID: 'Art. 17 request'}


def test_a_whole_source_run_covers_its_sources_copies_made_before_it_and_only_those(aws, worker_context):
    """The owner's B (12-15 08:56): a completed whole-source erasure of the deployment covers every gone key under its
    source's raw and Silver folders, labelled or not, whose copy was made before the run started; the copy's
    tombstone cites the run row and its basis. A copy made after it, or under another source, is kept."""
    ws = _default(aws)
    item, hashed = f'silver/web/{FID}/{SHA}.json', f'raw/web/2025/01/02/h.{"c" * 64}/{SHA}.json'
    whole, other = 'raw/web/uploads/file.csv', f'silver/csv/{FID}/{SHA}.json'
    for key in (item, hashed, whole, other):
        _put(aws, f'ws/{ws}/{key}')
    run = _source_run(aws, 'web', datetime.now(UTC) + timedelta(hours=1))
    _records(aws, ws, 'silver', [[item, other]])
    _records(aws, ws, 'raw', [[hashed, whole]])
    result = _run(_job(aws, ws), worker_context)
    assert (result['gone_copies_erased'], result['gone_not_erased'], result['gone_unlabelled']) == (3, 1, 0)
    assert [_versions(aws, f'ws/{ws}/{key}') for key in (item, hashed, whole, other)] == [0, 0, 0, 1]
    stones = _copy_tombstones(aws)
    assert {(stone['covered_by']['pk'], stone['covered_by']['sk'], stone['covered_by']['mode'],
             stone['covered_by']['field'], stone['legal_basis']) for stone in stones} == {
        (run['pk'], run['sk'], 'erase', 'source', 'Art. 17, whole source')}
    assert len(stones) == 3


@pytest.mark.parametrize('case', ['after_the_copy', 'failed', 'a_workspaces', 'a_default_job', 'a_retention_run',
                                  'by_name'])
def test_a_run_row_that_is_no_completed_whole_source_erasure_of_the_deployment_before_the_copy_covers_nothing(
        aws, worker_context, case):
    ws = _default(aws)
    source = f'raw/web/2025/01/02/h.{"c" * 64}/{SHA}.json'
    _put(aws, f'ws/{ws}/{source}')
    started = datetime.now(UTC) + (timedelta(hours=-1) if case == 'after_the_copy' else timedelta(hours=1))
    changed = {'failed': {'status': 'failed'}, 'a_workspaces': {'workspace_id': OTHER_WS},
               'a_default_job': {'job_workspace_id': OTHER_WS},
               'a_retention_run': {'mode': 'retention'}, 'by_name': {'field': 'name'}}.get(case, {})
    _source_run(aws, 'web', started, **changed)
    _records(aws, ws, 'raw', [[source]])
    result = _run(_job(aws, ws), worker_context)
    # under its source's run but copied after it: not erased; no run covering its source at all: it names no item
    expected = {'gone_not_erased': 1} if case == 'after_the_copy' else {'gone_unlabelled': 1}
    assert (result['gone_copies_erased'], {name: result[name] for name in expected}) == (0, expected)
    assert _versions(aws, f'ws/{ws}/{source}') == 1
    assert _copy_tombstones(aws) == []


def test_a_copy_with_a_version_made_after_the_run_is_kept(aws, worker_context):
    """A source made again at the same key after its erasure, copied again and gone again: the copy's newest version
    is not the erasure's to delete, so the copy is kept, every version."""
    ws = _default(aws)
    source = f'raw/web/2025/01/02/h.{"c" * 64}/{SHA}.json'
    _put(aws, f'ws/{ws}/{source}')
    started = datetime.now(UTC) + timedelta(seconds=1)
    _source_run(aws, 'web', started)
    with time_machine.travel(started + timedelta(hours=1), tick=False):
        _put(aws, f'ws/{ws}/{source}')
    _records(aws, ws, 'raw', [[source]])
    assert _outcome(aws, ws, source, worker_context) == (0, 1, 2)


def test_the_dry_runs_count_takes_a_whole_source_run_and_a_retention_tombstone(aws, erase_script):
    ws = _default(aws)
    under_run, retained = f'raw/web/2025/01/02/h.{"c" * 64}/{SHA}.json', f'silver/csv/{FID}/{SHA}.json'
    _source_run(aws, 'web', datetime.now(UTC) + timedelta(hours=1))
    _erased(aws, 'csv', FID, mode='retention')
    _records(aws, ws, 'raw', [[under_run, 'raw/other/uploads/file.csv']])
    _records(aws, ws, 'silver', [[retained]])
    found = erase_script.counted(aws['workspaces'], aws['aggregates'], ws, DELTA, max_records=10)['families']
    assert found['raw'] == {'gone': 2, 'would_erase': 0, 'would_erase_if_copied_before_its_run': 1,
                            'gone_not_erased': 0, 'gone_unlabelled': 1}
    assert found['silver'] == {'gone': 1, 'would_erase': 1, 'would_erase_if_copied_before_its_run': 0,
                               'gone_not_erased': 0, 'gone_unlabelled': 0}


def test_whole_source_runs_past_the_read_cap_fail_the_job_by_name(aws, worker_context, monkeypatch):
    ws = _default(aws)
    source = f'raw/web/2025/01/02/h.{"c" * 64}/{SHA}.json'
    _put(aws, f'ws/{ws}/{source}')
    _records(aws, ws, 'raw', [[source]])
    _source_run(aws, 'web', datetime.now(UTC) + timedelta(hours=1))
    monkeypatch.setattr(gone_labels, 'MAX_SOURCE_RUNS', 0)   # (the rule's cap: shared/gone_labels.py)
    assert _run(_job(aws, ws), worker_context)['status'] == 'failed'
    assert _job_row(aws, ws)['error'] == 'Run failed (SourceRunsTooMany)'
    assert _versions(aws, f'ws/{ws}/{source}') == 1


def test_a_copy_whose_every_version_predates_the_run_goes(aws, worker_context):
    """The rule is every version, not one: a copy of two versions both made before the run is the run's."""
    ws = _default(aws)
    source = f'raw/web/2025/01/02/h.{"c" * 64}/{SHA}.json'
    _put(aws, f'ws/{ws}/{source}', versions=2)
    _source_run(aws, 'web', datetime.now(UTC) + timedelta(hours=1))
    _records(aws, ws, 'raw', [[source]])
    assert _outcome(aws, ws, source, worker_context) == (1, 0, 0)


@pytest.mark.parametrize('case', ['before_the_copy', 'no_time'])
def test_a_tombstone_older_than_the_copys_newest_version_or_with_no_time_does_not_cover_it(aws, worker_context, case):
    """voc-lead's 14:16 (rule A's time bound): a copy made after its item's erasure (ingested again, removed by hand)
    is not that erasure's: kept, counted, and still stops M3."""
    ws = _default(aws)
    source = f'silver/web/{FID}/{SHA}.json'
    _put(aws, f'ws/{ws}/{source}')
    if case == 'before_the_copy':
        _erased(aws, 'web', FID, deleted_at=datetime.now(UTC) - timedelta(hours=1))
    else:
        aws['aggregates'].put_item(Item={**tombstone_key('web', FID), 'mode': 'erase', 'source': 'web'})
    _records(aws, ws, 'silver', [[source]])
    assert _outcome(aws, ws, source, worker_context) == (0, 1, 1)
    assert _copy_tombstones(aws) == []


def test_a_tombstone_after_the_copys_newest_version_covers_it(aws, worker_context):
    ws = _default(aws)
    source = f'silver/web/{FID}/{SHA}.json'
    _put(aws, f'ws/{ws}/{source}', versions=2)
    _erased(aws, 'web', FID, deleted_at=datetime.now(UTC) + timedelta(minutes=5))
    _records(aws, ws, 'silver', [[source]])
    assert _outcome(aws, ws, source, worker_context) == (1, 0, 0)


@pytest.mark.parametrize('mode', ['workspace_delete', 'deidentify', 'migration_copy', 'Erase'])
def test_a_tombstone_of_any_other_mode_deletes_nothing(aws, worker_context, mode):
    """(Rebased on gone_labels.py) Only an erasure's or a retention window's tombstone covers a copy
    (``ERASED_MODES``, the rule M3's readers share): a mode added there for a report can never quietly widen what this
    mode deletes, as this goes red."""
    ws, source = _erased_world(aws, mode=mode)
    assert _outcome(aws, ws, source, worker_context) == (0, 1, 1)
    assert _copy_tombstones(aws) == []


def test_a_copy_with_a_version_made_after_its_items_tombstone_is_kept(aws, worker_context):
    """Rule A's twin of rule B's: the copy's newest version, not its oldest, is what the tombstone must postdate."""
    ws = _default(aws)
    source = f'silver/web/{FID}/{SHA}.json'
    _put(aws, f'ws/{ws}/{source}')
    deleted = datetime.now(UTC) + timedelta(minutes=5)
    _erased(aws, 'web', FID, deleted_at=deleted)
    with time_machine.travel(deleted + timedelta(hours=1), tick=False):
        _put(aws, f'ws/{ws}/{source}')
    _records(aws, ws, 'silver', [[source]])
    assert _outcome(aws, ws, source, worker_context) == (0, 1, 2)


def test_a_tombstone_too_old_for_the_copy_leaves_it_to_its_sources_run(aws, worker_context):
    """A stale tombstone covers nothing, but a whole-source run that came after the copy still does."""
    ws = _default(aws)
    source = f'silver/web/{FID}/{SHA}.json'
    _put(aws, f'ws/{ws}/{source}')
    _erased(aws, 'web', FID, deleted_at=datetime.now(UTC) - timedelta(hours=1))
    run = _source_run(aws, 'web', datetime.now(UTC) + timedelta(hours=1))
    _records(aws, ws, 'silver', [[source]])
    assert _run(_job(aws, ws), worker_context)['gone_copies_erased'] == 1
    (stone,) = _copy_tombstones(aws)
    assert (stone['covered_by']['pk'], stone['covered_by']['sk']) == (run['pk'], run['sk'])


ERASURE = 'erasure-er_0123456789ab'   # another erasure's holder, waiting for the lock


def _running(aws: dict[str, Any], ws: str) -> dict[str, Any]:
    """The job's event, its row running (a hand-over's)."""
    event = _job(aws, ws)
    aws['aggregates'].update_item(Key=job_key(JOB, WorkspaceScope(ws)), UpdateExpression='SET #s = :r',
                                  ExpressionAttributeNames={'#s': 'status'},
                                  ExpressionAttributeValues={':r': 'running'})
    return event


def _wanted_after_the_first_record(aws: dict[str, Any], monkeypatch: pytest.MonkeyPatch) -> None:
    """An erasure tries the lock (and marks it wanted) while the walk's first record is read."""
    record = gone_copies.Walk.record
    tried: list[int] = []

    def wanted_then_record(walk: Any, family: str, sources: Any) -> None:
        record(walk, family, sources)
        if not tried:
            tried.append(1)
            with pytest.raises(migration_lock.MigrationLockHeld):
                migration_lock.take(aws['aggregates'], ERASURE, datetime.now(UTC))

    monkeypatch.setattr(gone_copies.Walk, 'record', wanted_then_record)


@pytest.mark.usefixtures('invoke_mock')
def test_an_erasure_wanting_the_lock_gets_it_at_the_next_record(aws, worker_context, monkeypatch):
    """(7.612.00, TENETS D5) The job yields to a waiting erasure as M2's steps do: at the record after the erasure's
    try it frees the lock and hands over, so the erasure's next try takes it."""
    ws, _keys = _two_erased_copies(aws)
    _wanted_after_the_first_record(aws, monkeypatch)

    assert _run(_job(aws, ws), worker_context)['status'] == 'continued'

    assert migration_lock.holder(aws['aggregates'], datetime.now(UTC)) is None
    migration_lock.take(aws['aggregates'], ERASURE, datetime.now(UTC))   # the erasure's next try


def test_a_yielding_run_hands_over_with_its_cursor_after_the_record(aws, worker_context, invoke_mock, monkeypatch):
    ws, keys = _two_erased_copies(aws)
    _wanted_after_the_first_record(aws, monkeypatch)

    _run(_job(aws, ws), worker_context)

    ((_function, payload), _) = invoke_mock.call_args
    assert [_versions(aws, f'ws/{ws}/{key}') for key in keys] == [0, 1]   # the first record done, the second left
    assert payload.get('run', {}).get(gone_copies.YIELDED) is True
    migration_lock.take(aws['aggregates'], ERASURE, datetime.now(UTC))   # the erasure runs (its mark cleared)
    migration_lock.release(aws['aggregates'], ERASURE, datetime.now(UTC))
    result = _run(payload, worker_context)   # the erasure done, the lock free: it resumes after the first record
    assert (result.get('status'), result.get('gone_read'), result.get('gone_copies_erased')) == ('completed', 2, 2)


def test_a_run_nobody_waits_for_never_yields(aws, worker_context, invoke_mock):
    ws, _keys = _two_erased_copies(aws)

    result = _run(_job(aws, ws), worker_context)

    assert (result['status'], invoke_mock.call_count) == ('completed', 0)


def _yielded(aws: dict[str, Any], ws: str, **carried: Any) -> dict[str, Any]:
    """A yielded run's next event: its job running, its cursor at the start."""
    return {**_running(aws, ws), 'run': {'run_id': JOB, 'generation': 1, gone_copies.YIELDED: True, **carried}}


def test_a_yielded_run_takes_the_lock_back_and_ends_its_job(aws, worker_context):
    ws, keys = _two_erased_copies(aws)

    result = _run(_yielded(aws, ws), worker_context)

    assert (result['status'], [_versions(aws, f'ws/{ws}/{key}') for key in keys]) == ('completed', [0, 0])
    assert migration_lock.holder(aws['aggregates'], datetime.now(UTC)) is None


def test_a_yielded_run_waits_while_the_erasure_holds_the_lock(aws, worker_context, invoke_mock, monkeypatch):
    """It tries every ``WAIT_SECONDS`` while the invocation has time, then hands over unchanged (its generation
    unmoved, one wait counted), never failing its job for the erasure it yielded to."""
    ws, keys = _two_erased_copies(aws)
    migration_lock.take(aws['aggregates'], ERASURE, datetime.now(UTC))
    slept: list[float] = []
    monkeypatch.setattr(gone_copies, '_sleep', slept.append)

    result = _run(_yielded(aws, ws), worker_context)

    ((_function, payload), _) = invoke_mock.call_args
    assert (result['status'], payload['run']['generation'], payload['run'][gone_copies.LOCK_WAITS]) == (
        'waiting', 1, 1)
    assert slept == [gone_copies.WAIT_SECONDS] * (gone_copies.MAX_TRIES - 1)
    assert (_job_row(aws, ws)['status'], [_versions(aws, f'ws/{ws}/{key}') for key in keys]) == ('running', [1, 1])


@pytest.mark.usefixtures('invoke_mock')
def test_a_yielded_run_stops_waiting_when_its_invocation_runs_out(aws, worker_context, monkeypatch):
    ws, _keys = _two_erased_copies(aws)
    migration_lock.take(aws['aggregates'], ERASURE, datetime.now(UTC))
    worker_context.get_remaining_time_in_millis.return_value = 1_000
    slept: list[float] = []
    monkeypatch.setattr(gone_copies, '_sleep', slept.append)

    assert (_run(_yielded(aws, ws), worker_context)['status'], slept) == ('waiting', [])


@pytest.mark.usefixtures('invoke_mock')
def test_a_yielded_run_past_its_waits_fails_named(aws, worker_context, monkeypatch):
    ws, _keys = _two_erased_copies(aws)
    migration_lock.take(aws['aggregates'], ERASURE, datetime.now(UTC))
    monkeypatch.setattr(gone_copies, '_sleep', lambda _seconds: None)

    result = _run(_yielded(aws, ws, **{gone_copies.LOCK_WAITS: gone_copies.MAX_LOCK_WAITS}), worker_context)

    assert (result['status'], _job_row(aws, ws)['error']) == ('failed', 'Stopped: waited_too_long')
    assert migration_lock.holder(aws['aggregates'], datetime.now(UTC)) == ERASURE   # never freed from its holder


def test_a_yielded_run_that_finds_the_freeze_on_its_return_ends_failed(aws, worker_context):
    """Back with the lock, it reads the freeze and default again before any record: M3 may have run meanwhile."""
    ws, keys = _two_erased_copies(aws)
    aws['workspaces'].put_item(Item={**FREEZE_KEY, 'holder': 'migration-m3-1'})

    result = _run(_yielded(aws, ws), worker_context)

    assert (result.get('status'), _job_row(aws, ws).get('error')) == ('failed', 'Stopped: frozen')
    assert [_versions(aws, f'ws/{ws}/{key}') for key in keys] == [1, 1]


@pytest.mark.usefixtures('invoke_mock')
def test_a_yielded_run_leaves_a_free_lock_to_the_erasure_that_has_not_tried_again(aws, worker_context,
                                                                                   monkeypatch):
    """The race a yield must win for the erasure: the next invocation starts at once, while the erasure's next try is
    up to ``WAIT_SECONDS`` away. The lock free but still marked wanted, the run waits and never takes it."""
    ws, _keys = _two_erased_copies(aws)
    migration_lock.take(aws['aggregates'], 'migration-m3-1', datetime.now(UTC))
    with pytest.raises(migration_lock.MigrationLockHeld):
        migration_lock.take(aws['aggregates'], ERASURE, datetime.now(UTC))   # the erasure's try marks it wanted
    migration_lock.release(aws['aggregates'], 'migration-m3-1', datetime.now(UTC))   # free, the mark standing
    monkeypatch.setattr(gone_copies, '_sleep', lambda _seconds: None)

    result = _run(_yielded(aws, ws), worker_context)

    assert (result['status'], migration_lock.holder(aws['aggregates'], datetime.now(UTC))) == ('waiting', None)
    migration_lock.take(aws['aggregates'], ERASURE, datetime.now(UTC))   # the erasure's next try gets it


def test_a_waiting_runs_failed_hand_over_ends_its_job_failed(aws, worker_context, invoke_mock, monkeypatch):
    """A wait's invoke that fails is never a job left running with no one holding or waiting: failed, named."""
    ws, _keys = _two_erased_copies(aws)
    migration_lock.take(aws['aggregates'], ERASURE, datetime.now(UTC))
    monkeypatch.setattr(gone_copies, '_sleep', lambda _seconds: None)
    invoke_mock.side_effect = _aws_fault

    result = _run(_yielded(aws, ws), worker_context)

    assert (result.get('status'), _job_row(aws, ws).get('error')) == ('failed', 'Run failed (ClientError)')


@pytest.mark.usefixtures('invoke_mock')
def test_a_waiting_runs_job_row_says_it_waits(aws, worker_context, monkeypatch):
    """The row moves while the run waits (its phase, ``progress_at``, the waits), as an erasure's does: never a
    stalled ``running`` row an operator would take for dead."""
    ws, _keys = _two_erased_copies(aws)
    migration_lock.take(aws['aggregates'], ERASURE, datetime.now(UTC))
    monkeypatch.setattr(gone_copies, '_sleep', lambda _seconds: None)

    _run(_yielded(aws, ws), worker_context)

    row = _job_row(aws, ws)
    assert (row.get('phase'), row.get(gone_copies.LOCK_WAITS), 'progress_at' in row) == (
        gone_copies.WAITING_PHASE, 1, True)


@pytest.mark.usefixtures('invoke_mock')
def test_a_wait_whose_read_faults_ends_its_job_failed(aws, worker_context, monkeypatch):
    """A fault reading or taking the lock while it waits fails the job by its type: never left running, unheld."""
    ws, _keys = _two_erased_copies(aws)
    monkeypatch.setattr(migration_lock, 'wanted', _aws_fault)

    result = _run(_yielded(aws, ws), worker_context)

    assert (result['status'], _job_row(aws, ws)['error']) == ('failed', 'Run failed (ClientError)')


def test_a_migration_steps_mark_never_makes_the_job_yield(aws, worker_context, invoke_mock, monkeypatch):
    """Only an erasure is yielded to (discard_lock.py's rule): a mark a migration holder left is not one."""
    ws, _keys = _two_erased_copies(aws)
    monkeypatch.setattr(migration_lock, 'wanted', lambda *_args: migration_lock.MIGRATION_HOLDER_PREFIX + 'm2-1')

    result = _run(_job(aws, ws), worker_context)

    assert (result['status'], invoke_mock.call_count) == ('completed', 0)


@pytest.mark.usefixtures('invoke_mock')
def test_a_migration_steps_mark_never_holds_a_yielded_run_back(aws, worker_context, monkeypatch):
    ws, _keys = _two_erased_copies(aws)
    monkeypatch.setattr(migration_lock, 'wanted', lambda *_args: migration_lock.MIGRATION_HOLDER_PREFIX + 'm2-1')
    monkeypatch.setattr(gone_copies, '_sleep', lambda _seconds: None)   # a regression fails at once, never sleeps

    assert _run(_yielded(aws, ws), worker_context)['status'] == 'completed'


def _window_seed(aws: dict[str, Any]) -> None:
    """A platform window of 30 days and one review past it, the window's one item to delete."""
    window = {'id': 'tickets', 'retention_days': 30, 'retention_legal_basis': 'Support terms'}
    aws['aggregates'].put_item(Item={**RETENTION_DEFAULTS_KEY, 'windows': [window], 'state': STATE_STRIPPED,
                                     'written_at': '2026-12-01T00:00:00+00:00'})
    aws['feedback'].put_item(Item={'pk': 'SOURCE#tickets', 'sk': 'FEEDBACK#old', 'feedback_id': 'old',
                                   'source_id': 'old', 'source_platform': 'tickets', 'date': days_ago(31)})


def _window_meets_the_job(aws: dict[str, Any], worker_context: Any, invoke_mock: Any,
                          monkeypatch: pytest.MonkeyPatch) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """The gone-copies job holds the lock between two records when the daily window starts: the window's sleep
    between its tries runs the job's next invocation (as the Lambda would beside it). The window's result, and what
    the job's invocations answered."""
    ws, _keys = _two_erased_copies(aws)
    _window_seed(aws)
    job_context = MagicMock(function_name='voc-retention')
    job_context.get_remaining_time_in_millis.side_effect = [900_000, 1_000]
    assert _run(_job(aws, ws), job_context)['status'] == 'continued'   # holding the lock, one record left
    job_context.get_remaining_time_in_millis.side_effect = None
    job_context.get_remaining_time_in_millis.return_value = 900_000
    answers: list[dict[str, Any]] = []

    def the_job_runs_meanwhile(_seconds: float) -> None:
        if not answers:
            answers.append(_run(invoke_mock.call_args.args[1], job_context))

    monkeypatch.setattr(migration_hold.time, 'sleep', the_job_runs_meanwhile)
    return handler.handle_event({'mode': 'retention'}, worker_context), answers


@pytest.mark.usefixtures('invoke_mock')
def test_a_window_finding_the_jobs_lock_marks_it_wanted(aws, worker_context, monkeypatch):
    """(7.612.00, voc-lead's 05:48) A daily window starting tries again and marks the lock wanted, as an erasure does,
    rather than skip its day at the first try."""
    _two_erased_copies(aws)
    _window_seed(aws)
    migration_lock.take(aws['aggregates'], f'erasure-{JOB}', datetime.now(UTC))   # the job's hold
    monkeypatch.setattr(migration_hold.time, 'sleep', lambda _seconds: None)
    worker_context.get_remaining_time_in_millis.side_effect = [900_000, 900_000, 1_000]

    handler.handle_event({'mode': 'retention'}, worker_context)

    waiting = migration_lock.wanted(aws['aggregates'], datetime.now(UTC)) or ''
    # the window's mark, not the job's own
    assert (waiting.startswith('erasure-'), waiting == f'erasure-{JOB}') == (True, False)


def test_the_job_frees_the_lock_for_a_window_at_the_next_record(aws, worker_context, invoke_mock, monkeypatch):
    _result, answers = _window_meets_the_job(aws, worker_context, invoke_mock, monkeypatch)

    assert answers[0]['status'] == 'continued'   # it yielded after its record
    assert invoke_mock.call_args_list[1].args[1]['run'][gone_copies.YIELDED] is True


def test_the_window_then_runs_the_same_day(aws, worker_context, invoke_mock, monkeypatch):
    """The window takes the lock within its own invocation once the job yields: it deletes what is past its window
    that day, never ``skipped: migration_lock``."""
    result, _answers = _window_meets_the_job(aws, worker_context, invoke_mock, monkeypatch)

    assert result['status'] == 'completed'
    assert [item['feedback_id'] for item in aws['feedback'].scan()['Items']] == []
    audits = aws['aggregates'].query(KeyConditionExpression=Key('pk').eq('AUDIT#retention'))['Items']
    assert [row.get('skipped') for row in audits if row.get('mode') != gone_copies.MODE] == [None]


def test_a_window_taking_the_lock_late_hands_over_holding_it_and_runs_next(aws, worker_context, invoke_mock,
                                                                           monkeypatch):
    """(7.612.00) Taken on a later try with too little of its invocation left (``HELD_LATE``), a starting window
    hands over holding the lock, unchanged; its next invocation, a window starting still, takes its own lock again
    and runs: the same day, never ``skipped``."""
    _window_seed(aws)
    migration_lock.take(aws['aggregates'], 'migration-m2-1', datetime.now(UTC))   # a holder that yields

    def the_holder_yields_as_time_runs_low(_seconds: float) -> None:
        migration_lock.release(aws['aggregates'], 'migration-m2-1', datetime.now(UTC))
        worker_context.get_remaining_time_in_millis.return_value = 1_000

    monkeypatch.setattr(migration_hold.time, 'sleep', the_holder_yields_as_time_runs_low)

    assert handler.handle_event({'mode': 'retention'}, worker_context)['status'] == 'continued'
    handed = invoke_mock.call_args.args[1]
    holder = migration_lock.holder(aws['aggregates'], datetime.now(UTC)) or ''
    assert holder.startswith('erasure-')   # still the window's
    worker_context.get_remaining_time_in_millis.return_value = 900_000
    assert handler.handle_event(handed, worker_context)['status'] == 'completed'
    assert [item['feedback_id'] for item in aws['feedback'].scan()['Items']] == []


def test_a_job_at_its_last_record_never_yields_for_nothing(aws, worker_context, invoke_mock, monkeypatch):
    """(7.612.00, voc-lead's 07:16) A waiter marking the lock during the last record: the job finishes, freeing the
    lock at its end, rather than yield, hand over and wait for nothing."""
    ws, copy = _one_erased_copy(aws)
    _wanted_after_the_first_record(aws, monkeypatch)

    result = _run(_job(aws, ws), worker_context)

    assert (result.get('status'), invoke_mock.call_count, _versions(aws, copy)) == ('completed', 0, 0)
    assert migration_lock.holder(aws['aggregates'], datetime.now(UTC)) is None


def _a_waiter_and_no_time_after_the_first_record(aws: dict[str, Any], worker_context: Any,
                                                 monkeypatch: pytest.MonkeyPatch) -> None:
    """While the walk's first record is read, an erasure tries the lock (marking it wanted) and the invocation's
    time runs out: both hold at the next record."""
    _wanted_after_the_first_record(aws, monkeypatch)
    marked = gone_copies.Walk.record

    def then_no_time(walk: Any, family: str, sources: Any) -> None:
        marked(walk, family, sources)
        worker_context.get_remaining_time_in_millis.return_value = 1_000   # under the hand-over's reserve

    monkeypatch.setattr(gone_copies.Walk, 'record', then_no_time)


def test_a_waiter_and_the_time_out_at_one_record_yield_the_lock(aws, worker_context, invoke_mock, monkeypatch):
    """(7.612.00, voc-eval's 08:13) The waiter's mark is read before the time: the run hands over ``yielded``, the
    lock free, and the waiter takes it at its next try (never a hand-over that still holds what the waiter wants)."""
    ws, _keys = _two_erased_copies(aws)
    _a_waiter_and_no_time_after_the_first_record(aws, worker_context, monkeypatch)

    assert _run(_job(aws, ws), worker_context).get('status') == 'continued'

    ((_function, payload), _) = invoke_mock.call_args
    assert payload.get('run', {}).get(gone_copies.YIELDED) is True
    assert migration_lock.holder(aws['aggregates'], datetime.now(UTC)) is None
    migration_lock.take(aws['aggregates'], ERASURE, datetime.now(UTC))   # the waiter's next try


def test_a_yield_across_a_page_boundary_resumes_at_the_next_pages_first_part(aws, worker_context, invoke_mock,
                                                                             monkeypatch):
    """(7.612.00, voc-eval's 08:13) The first record is page 1's only part: the yield before the next record carries
    ``(2, 0)``, the next page's first part, never ``(1, 1)``."""
    ws, _keys = _two_erased_copies(aws)
    _wanted_after_the_first_record(aws, monkeypatch)

    _run(_job(aws, ws), worker_context)

    ((_function, payload), _) = invoke_mock.call_args
    assert payload.get('run', {}).get('cursor') == {'family': 'silver', 'page': 2, 'part': 0}
