"""``scripts/workspaces/migrate_copy.py runs``: 3h-M2d, the first family copy (docs/multi-workspace.md, "Counts,
digests and checkpoints"; the row families' "Runs, imports and learned methods"), against moto (DynamoDB and KMS).
The script is loaded by path."""
from __future__ import annotations

import json
from dataclasses import replace
from types import SimpleNamespace
from typing import Any

import boto3
import pytest
from moto import mock_aws

from shared import migration_lock
from shared.migration_writes import MIGRATED_AT
from shared.platform_workspaces import create_default
from shared.test.migrate_scripts import LOADED_BY_MIGRATE_COPY, loaded_script, rows_by_key
from shared.test.moto_tables import create_pk_sk_table
from shared.test.repo_paths import repo_root

_SCRIPT = repo_root() / 'scripts' / 'workspaces' / 'migrate_copy.py'
HOLDER = 'migration-m2-abc123'
READY = {'status': 'ready', 'checks': [{'name': 'families_placed', 'passed': True}]}
OPERATOR_ARN = 'arn:aws:sts::111122223333:assumed-role/Operator/someone@example.com'
RUNS = [
    {'pk': 'SOURCE_RUN#src_1', 'sk': 'RUN#2026-12-01', 'status': 'done'},
    {'pk': 'SOURCE_RUN#src_1', 'sk': 'RUN#2026-12-02', 'status': 'failed'},
    {'pk': 'SCRAPER_RUN#scr_1', 'sk': 'LATEST', 'pages': 3},
    {'pk': 'IMPORT_RUN', 'sk': 'imp_1', 'state': 'complete', 'source': 'csv_upload'},  # data, never a key here
    {'pk': 'CIRCUIT#webscraper', 'sk': 'STATE', 'open': False},
    {'pk': 'WEB_REVIEWS#METHODS', 'sk': 'site_1', 'method': 'auto'},
]
LEFT_ALONE = [
    {'pk': 'SETTINGS#brand', 'sk': 'config', 'name': 'Brand'},  # another family: its own step
    {'pk': 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9#SOURCE_RUN#src_9', 'sk': 'RUN#x'},  # a workspace's row
]


@pytest.fixture(scope='module')
def script():
    yield from loaded_script('migrate_copy', _SCRIPT, (*LOADED_BY_MIGRATE_COPY, 'migration_copy'))


@pytest.fixture
def deployment(script):
    with mock_aws():
        workspaces, aggregates = create_pk_sk_table('voc-workspaces'), create_pk_sk_table('voc-aggregates')
        for item in (*RUNS, *LEFT_ALONE):
            aggregates.put_item(Item=item)
        kms = boto3.client('kms', region_name='us-east-1')
        cmk = kms.create_key()['KeyMetadata']['KeyId']
        ws = create_default(workspaces, '2025-03-01T10:00:00+00:00')
        dynamodb = boto3.resource('dynamodb', region_name='us-east-1')
        clients = {'kms': kms, 'sts': SimpleNamespace(get_caller_identity=lambda: {'Arn': OPERATOR_ARN})}
        aws = SimpleNamespace(resource=lambda _name: dynamodb, client=clients.__getitem__)
        found = script.m1.Deployment(
            resources=[{'ResourceType': 'AWS::KMS::Key', 'LogicalResourceId': 'VocKmsKey1A2B3C4D',
                        'PhysicalResourceId': cmk}],
            tables={'workspaces': 'voc-workspaces'},
            family_tables={'voc-aggregates': 'voc-aggregates', 'voc-feedback': 'voc-feedback'})
        yield SimpleNamespace(store=script.store_for(aws, found), ws=ws, workspaces=workspaces,
                              aggregates=aggregates)


def _run(script, store, *, apply: bool = True, max_pages: int = 100) -> dict[str, Any]:
    return script.STEP_RUNS['runs'](store, lambda: READY, apply=apply, holder=HOLDER, now=script.m1.utc_now,
                                    max_pages=max_pages)


def _copies(dep) -> dict[tuple[str, str], dict[str, Any]]:
    return {key: row for key, row in rows_by_key(dep.aggregates).items() if key[0].startswith(f'WS#{dep.ws}#')}


ALL_ONE = {'source_runs': 2, 'scraper_runs': 1, 'import_runs': 1, 'circuits': 1, 'web_review_methods': 1}


def test_a_dry_run_counts_each_family_and_writes_nothing(script, deployment):
    before = (rows_by_key(deployment.aggregates), rows_by_key(deployment.workspaces))
    report = _run(script, deployment.store, apply=False)
    assert (report['status'], report['outcome'], report['families']) == ('ready', 'would_copy', ALL_ONE)
    assert (rows_by_key(deployment.aggregates), rows_by_key(deployment.workspaces)) == before


def test_an_applied_copy_writes_each_row_under_defaults_keys_and_nothing_else(script, deployment):
    report = _run(script, deployment.store)
    assert (report['status'], report['outcome']) == ('ready', 'copied')
    assert report['families'] == {name: {'read': n, 'copied': n, 'already': 0, 'changed': 0}
                                  for name, n in ALL_ONE.items()}
    copies = _copies(deployment)
    assert set(copies) == {(f'WS#{deployment.ws}#{row["pk"]}', row['sk']) for row in RUNS}
    assert copies[f'WS#{deployment.ws}#IMPORT_RUN', 'imp_1']['source'] == 'csv_upload'
    first = copies[f'WS#{deployment.ws}#SOURCE_RUN#src_1', 'RUN#2026-12-01']
    assert (first['status'], first['migrated_from'], MIGRATED_AT in first) == (
        'done', {'pk': 'SOURCE_RUN#src_1', 'sk': 'RUN#2026-12-01'}, True)
    sources = rows_by_key(deployment.aggregates)
    assert all((row['pk'], row['sk']) in sources for row in (*RUNS, *LEFT_ALONE))  # nothing deleted, M2's rule
    assert not any(key[0].startswith(f'WS#{deployment.ws}#SETTINGS') for key in copies)


def test_the_checkpoint_the_digests_and_the_key_are_defaults_control_rows(script, deployment):
    _run(script, deployment.store)
    control = {key: row for key, row in rows_by_key(deployment.workspaces).items() if key[0] == f'WS#{deployment.ws}'}
    checkpoint = control[f'WS#{deployment.ws}', 'MIGRATION#voc-aggregates#runs']
    assert (checkpoint['done'], int(checkpoint['pages']), 'cursor' in checkpoint) == (True, 1, False)
    digests = [row for key, row in control.items() if '#digests#' in key[1]]
    unpacked = [digest for row in digests for digest in script.copier.unpacked(row)]
    assert (len(unpacked), sum(int(row['count']) for row in digests)) == (len(RUNS), len(RUNS))
    assert all(len(digest) == 64 for digest in unpacked)
    assert 'operator' not in checkpoint  # who ran it is the deployment's run record, never default's rows
    key_row = control[f'WS#{deployment.ws}', 'MIGRATION#key']
    assert set(key_row) == {'pk', 'sk', 'wrapped'}  # the data key only wrapped, never its plaintext


def test_a_rerun_of_a_finished_copy_writes_nothing(script, deployment):
    def data(table) -> dict[tuple[str, str], dict[str, Any]]:  # the lock's and the run records' rows apart
        return {key: row for key, row in rows_by_key(table).items() if not key[0].startswith('MIGRATION#')}

    _run(script, deployment.store)
    after = (data(deployment.aggregates), rows_by_key(deployment.workspaces))
    report = _run(script, deployment.store)
    assert (report['status'], report['outcome']) == ('ready', 'copied')
    assert (data(deployment.aggregates), rows_by_key(deployment.workspaces)) == after


def test_a_walk_cut_by_its_page_cap_resumes_from_its_checkpoint(script, deployment):
    paged = replace(deployment.store, scan_page=lambda table, cursor: script.scan_page(
        boto3.resource('dynamodb', region_name='us-east-1').Table(table), cursor, limit=2))
    first = _run(script, paged, max_pages=2)
    assert (first['status'], first['outcome'], first['pages']) == ('ready', 'more_pages', 2)
    assert migration_lock.holder(deployment.aggregates, script.m1.utc_now()) is None
    done = _run(script, paged)
    assert (done['status'], done['outcome']) == ('ready', 'copied')
    assert done['pages'] > first['pages']  # carried over from the checkpoint, never restarted at 1
    assert sum(counts['read'] for counts in done['families'].values()) == len(RUNS)
    assert len(_copies(deployment)) == len(RUNS)
    json.dumps(done)  # the counts read back from the checkpoint are ints: the report can be written
    records = [row for key, row in rows_by_key(deployment.workspaces).items() if '#digests#' in key[1]]
    assert sum(int(row['count']) for row in records) == len(RUNS)  # each item's digest once, across the pages
    again = _run(script, paged)
    assert (again['outcome'], again['pages']) == ('copied', done['pages'])
    json.dumps(again)


def test_a_different_item_at_defaults_key_stops_the_family_and_keeps_it(script, deployment):
    theirs = {'pk': f'WS#{deployment.ws}#CIRCUIT#webscraper', 'sk': 'STATE', 'open': True}
    deployment.aggregates.put_item(Item=theirs)
    report = _run(script, deployment.store)
    assert (report['status'], report['reason'], report['family']) == ('refused', 'family_differs', 'circuits')
    assert rows_by_key(deployment.aggregates)[theirs['pk'], 'STATE'] == theirs
    checkpoint = rows_by_key(deployment.workspaces).get((f'WS#{deployment.ws}', 'MIGRATION#voc-aggregates#runs'))
    assert checkpoint is None or not checkpoint['done']


def test_the_migration_key_is_made_once_and_unwrapped_after(deployment):
    store = deployment.store
    assert store.migration_key(deployment.ws, False) == b''
    made = store.migration_key(deployment.ws, True)
    assert len(made) == 32
    assert store.migration_key(deployment.ws, True) == made
    assert store.migration_key(deployment.ws, False) == made


def test_the_copy_runs_under_the_lock_and_is_recorded(script, deployment):
    recorded: list[dict[str, Any]] = []
    store = replace(deployment.store, record_run=lambda _holder, run: recorded.append(dict(run)) or True)
    report = _run(script, store)
    assert (report['operator'], report['run_recorded']) == ('arn:aws:iam::111122223333:role/Operator', True)
    assert [(run['step'], run['outcome']) for run in recorded] == [('runs', 'copied')]
    assert migration_lock.holder(deployment.aggregates, script.m1.utc_now()) is None
    migration_lock.take(deployment.aggregates, 'erasure-job-1', script.m1.utc_now())
    held = _run(script, deployment.store)
    assert (held['status'], held['reason']) == ('refused', 'migration_lock')


def test_no_default_refuses_before_reading_anything(script, deployment):
    store = replace(deployment.store, default_holder=lambda: None)
    report = _run(script, store)
    assert (report['status'], report['reason']) == ('refused', 'no_default')


# ── The review's mutants: each one red here ──────────────────────────────────

def _never_scanned(*_args: Any) -> Any:
    raise AssertionError('the step read the table before its refusals')


@pytest.mark.parametrize('apply', [True, False])
def test_a_default_that_is_not_the_migrations_own_refuses_and_copies_nothing(script, deployment, apply):
    store = replace(deployment.store, meta=lambda _ws: {'status': 'active', 'created_by': 'sub-admin'},
                    scan_page=_never_scanned)
    report = _run(script, store, apply=apply)
    assert (report['status'], report['reason']) == ('refused', 'default_taken')
    assert _copies(deployment) == {}


@pytest.mark.parametrize('apply', [True, False])
def test_a_dry_run_that_is_not_ready_refuses_and_copies_nothing(script, deployment, apply):
    refused = {'status': 'refused', 'checks': [{'name': 'migration_lock', 'passed': False}]}
    report = script.STEP_RUNS['runs'](replace(deployment.store, scan_page=_never_scanned), lambda: refused,
                                      apply=apply, holder=HOLDER, now=script.m1.utc_now)
    assert (report['status'], report['reason']) == ('refused', 'dry_run_refused')
    assert _copies(deployment) == {}


def _paged(script, store, limit: int = 2):
    table = boto3.resource('dynamodb', region_name='us-east-1').Table
    return replace(store, scan_page=lambda name, cursor: script.scan_page(table(name), cursor, limit=limit))


def test_a_dry_run_counts_over_every_page_and_a_cap_reached_refuses_by_name(script, deployment):
    assert _run(script, _paged(script, deployment.store), apply=False)['families'] == ALL_ONE
    capped = _run(script, _paged(script, deployment.store), apply=False, max_pages=1)
    assert (capped['status'], capped['reason'], 'families' in capped) == ('refused', 'page_cap', False)


def test_a_put_that_fails_for_another_reason_is_raised_never_read_as_taken(script, deployment):
    from botocore.exceptions import ClientError

    throttled = ClientError({'Error': {'Code': 'ProvisionedThroughputExceededException', 'Message': 'slow'}},
                            'PutItem')
    table = SimpleNamespace(put_item=lambda **_request: (_ for _ in ()).throw(throttled))
    with pytest.raises(ClientError):
        script.put_new(table, {'pk': 'p', 'sk': 's'})
    recorded: list[dict[str, Any]] = []
    store = replace(deployment.store, put_copy=lambda _table, item: script.put_new(table, item),
                    record_run=lambda _holder, run: recorded.append(dict(run)) or True)
    with pytest.raises(ClientError):
        _run(script, store)
    assert [run['status'] for run in recorded] == ['error']  # a fault, recorded; never a family_differs


def test_a_pages_digest_records_are_written_before_its_checkpoint(script, deployment):
    written: list[str] = []

    def put_checkpoint(row: Any, records: Any) -> None:
        written.extend(record['sk'].split('#digests#')[0] + '#digests' for record in records)
        written.append(row['sk'])
        script.put_checkpoint(deployment.workspaces, row, records)

    _run(script, replace(deployment.store, put_checkpoint=put_checkpoint))
    assert written[-1] == 'MIGRATION#voc-aggregates#runs'
    assert written[:-1]

    failing = SimpleNamespace(put_item=lambda **request: (_ for _ in ()).throw(RuntimeError('lost'))
                              if '#digests#' in request['Item']['sk'] else deployment.workspaces.put_item(**request))
    with pytest.raises(RuntimeError):
        script.put_checkpoint(failing, {'pk': 'p', 'sk': 'MIGRATION#t#s'}, [{'pk': 'p', 'sk': 'MIGRATION#t#s#digests#1'}])
    assert ('p', 'MIGRATION#t#s') not in rows_by_key(deployment.workspaces)  # no checkpoint past lost digests


def test_a_redone_page_overwrites_its_digest_records_and_leaves_none_behind(script, deployment):
    paged = _paged(script, deployment.store, limit=3)
    real = paged.put_checkpoint
    calls = {'n': 0}

    def crash_after_first_records(row: Any, records: Any) -> None:
        calls['n'] += 1
        if calls['n'] == 1:  # the records land, then the run dies before its checkpoint
            for record in records:
                deployment.workspaces.put_item(Item=dict(record))
            raise RuntimeError('died')
        real(row, records)

    with pytest.raises(RuntimeError):
        _run(script, replace(paged, put_checkpoint=crash_after_first_records))
    done = _run(script, paged)
    assert done['outcome'] == 'copied'
    records = [row for key, row in rows_by_key(deployment.workspaces).items() if '#digests#' in key[1]]
    assert sum(int(row['count']) for row in records) == len(RUNS)  # every digest once: nothing stale counted twice


def test_the_migration_key_is_taken_from_a_second_takers_row_and_other_errors_raise(script, deployment):
    from botocore.exceptions import ClientError

    first = deployment.store.migration_key(deployment.ws, True)
    reads = {'n': 0}

    def late_get(**request: Any) -> Any:  # the other taker's put lands between this one's read and its put
        reads['n'] += 1
        return {} if reads['n'] == 1 else deployment.workspaces.get_item(**request)

    racing = SimpleNamespace(get_item=late_get, put_item=deployment.workspaces.put_item)
    kms = boto3.client('kms', region_name='us-east-1')
    cmk = kms.list_keys()['Keys'][0]['KeyId']
    assert script.migration_key(racing, kms, cmk, deployment.ws, True) == first
    denied = ClientError({'Error': {'Code': 'AccessDeniedException', 'Message': 'no'}}, 'PutItem')
    failing = SimpleNamespace(get_item=lambda **_request: {},
                              put_item=lambda **_request: (_ for _ in ()).throw(denied))
    with pytest.raises(ClientError):
        script.migration_key(failing, kms, cmk, deployment.ws, True)
    with pytest.raises(script.m1.SetupError, match='VocKmsKey'):
        script.migration_key(SimpleNamespace(get_item=lambda **_request: {}), kms, None, 'ws_x', True)


def test_a_key_wrapped_for_default_never_unwraps_for_another_workspace(script, deployment):
    kms = boto3.client('kms', region_name='us-east-1')
    deployment.store.migration_key(deployment.ws, True)
    row = rows_by_key(deployment.workspaces)[f'WS#{deployment.ws}', 'MIGRATION#key']
    other = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9'
    moved = SimpleNamespace(get_item=lambda **_request: {'Item': {**row, 'pk': f'WS#{other}'}})
    with pytest.raises(Exception, match='InvalidCiphertext'):
        script.migration_key(moved, kms, None, other, False)


def test_an_item_naming_a_workspace_refuses_by_name_and_the_lock_is_renewed_each_page(script, deployment):
    renewed: list[str] = []
    deployment.aggregates.put_item(Item={'pk': 'CIRCUIT#bad', 'sk': 'STATE', 'metric_type': f'WS#{deployment.ws}#x'})
    report = _run(script, replace(deployment.store, renew_lock=renewed.append))
    assert (report['status'], report['reason'], report['family']) == ('refused', 'item_names_workspace', 'circuits')
    deployment.aggregates.delete_item(Key={'pk': 'CIRCUIT#bad', 'sk': 'STATE'})
    done = _run(script, replace(_paged(script, deployment.store), renew_lock=renewed.append))
    assert done['outcome'] == 'copied'
    assert renewed
    assert set(renewed) == {HOLDER}
    assert len(renewed) == done['pages']


def test_the_wired_scan_reads_at_most_scan_limit_items_a_page(script):
    """The cap that keeps one page's digest record of a family under DynamoDB's item size (the mutation run's N03)."""
    asked: list[dict[str, Any]] = []
    table = SimpleNamespace(scan=lambda **request: asked.append(request) or {'Items': []})
    dynamodb = SimpleNamespace(Table=lambda _name: table)
    found = script.m1.Deployment(resources=[], tables={'workspaces': 'w'},
                                 family_tables={'voc-aggregates': 'a', 'voc-feedback': 'f'})
    store = script.store_for(SimpleNamespace(resource=lambda _name: dynamodb, client=lambda _name: None), found)
    assert store.scan_page('voc-aggregates', None) == ([], None)
    assert (asked[0]['Limit'], asked[0]['ConsistentRead']) == (script.copier.SCAN_LIMIT, True)
