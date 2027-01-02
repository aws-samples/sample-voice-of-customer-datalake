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

from shared import migration_lock
from shared.migration_writes import MIGRATED_AT
from shared.test.migrate_scripts import (
    LOADED_BY_MIGRATE_COPY,
    copies_of,
    copy_deployment,
    loaded_script,
    rows_by_key,
    unpacked,
)
from shared.test.repo_paths import repo_root

_SCRIPT = repo_root() / 'scripts' / 'workspaces' / 'migrate_copy.py'
HOLDER = 'migration-m2-abc123'
READY = {'status': 'ready', 'checks': [{'name': 'families_placed', 'passed': True}]}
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
    yield from copy_deployment(script, (*RUNS, *LEFT_ALONE))


def _run(script, store, *, apply: bool = True, max_pages: int = 100) -> dict[str, Any]:
    return script.STEP_RUNS['runs'](store, lambda: READY, apply=apply, holder=HOLDER, now=script.m1.utc_now,
                                    max_pages=max_pages)


_copies = copies_of


ALL_ONE = {'source_runs': 2, 'scraper_runs': 1, 'import_runs': 1, 'circuits': 1, 'web_review_methods': 1}


def test_a_dry_run_counts_each_family_and_writes_nothing(script, deployment):
    before = (rows_by_key(deployment.aggregates), rows_by_key(deployment.workspaces))
    report = _run(script, deployment.store, apply=False)
    assert (report['status'], report.get('outcome'), report['families']) == ('ready', 'would_copy', ALL_ONE)
    assert (rows_by_key(deployment.aggregates), rows_by_key(deployment.workspaces)) == before


def test_an_applied_copy_writes_each_row_under_defaults_keys_and_nothing_else(script, deployment):
    report = _run(script, deployment.store)
    assert (report['status'], report.get('outcome')) == ('ready', 'copied')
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
    found = [digest for row in digests for digest in unpacked(row, script.copier.DIGEST_BYTES)]
    assert (len(found), sum(int(row['count']) for row in digests)) == (len(RUNS), len(RUNS))
    assert all(len(digest) == 64 for digest in found)
    assert 'operator' not in checkpoint  # who ran it is the deployment's run record, never default's rows
    key_row = control[f'WS#{deployment.ws}', 'MIGRATION#key']
    assert set(key_row) == {'pk', 'sk', 'wrapped'}  # the data key only wrapped, never its plaintext


def test_a_rerun_of_a_finished_copy_writes_nothing(script, deployment):
    def data(table) -> dict[tuple[str, str], dict[str, Any]]:  # the lock's and the run records' rows apart
        return {key: row for key, row in rows_by_key(table).items() if not key[0].startswith('MIGRATION#')}

    _run(script, deployment.store)
    after = (data(deployment.aggregates), rows_by_key(deployment.workspaces))
    report = _run(script, deployment.store)
    assert (report['status'], report.get('outcome')) == ('ready', 'copied')
    assert (data(deployment.aggregates), rows_by_key(deployment.workspaces)) == after


def test_a_walk_cut_by_its_page_cap_resumes_from_its_checkpoint(script, deployment):
    paged = replace(deployment.store, scan_page=lambda table, cursor: script.scan_page(
        boto3.resource('dynamodb', region_name='us-east-1').Table(table), cursor, limit=2))
    first = _run(script, paged, max_pages=2)
    assert (first['status'], first.get('outcome'), first.get('pages')) == ('ready', 'more_pages', 2)
    assert migration_lock.holder(deployment.aggregates, script.m1.utc_now()) is None
    done = _run(script, paged)
    assert (done['status'], done.get('outcome')) == ('ready', 'copied')
    assert done['pages'] > first['pages']  # carried over from the checkpoint, never restarted at 1
    assert sum(counts['read'] for counts in done['families'].values()) == len(RUNS)
    assert len(_copies(deployment)) == len(RUNS)
    json.dumps(done)  # the counts read back from the checkpoint are ints: the report can be written
    records = [row for key, row in rows_by_key(deployment.workspaces).items() if '#digests#' in key[1]]
    assert sum(int(row['count']) for row in records) == len(RUNS)  # each item's digest once, across the pages
    again = _run(script, paged)
    assert (again.get('outcome'), again.get('pages')) == ('copied', done.get('pages'))
    json.dumps(again)


def test_a_different_item_at_defaults_key_stops_the_family_and_keeps_it(script, deployment):
    theirs = {'pk': f'WS#{deployment.ws}#CIRCUIT#webscraper', 'sk': 'STATE', 'open': True}
    deployment.aggregates.put_item(Item=theirs)
    report = _run(script, deployment.store)
    assert (report['status'], report.get('reason'), report.get('family')) == ('refused', 'family_differs', 'circuits')
    assert rows_by_key(deployment.aggregates)[theirs['pk'], 'STATE'] == theirs
    checkpoint = rows_by_key(deployment.workspaces).get((f'WS#{deployment.ws}', 'MIGRATION#voc-aggregates#runs'))
    assert checkpoint is None or not checkpoint['done']
    # The report's counts are the checkpointed ones (none yet), never the stopped page's half count.
    assert all(counts == {'read': 0, 'copied': 0, 'already': 0, 'changed': 0} for counts in report['families'].values())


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
    assert (report['operator'], report.get('run_recorded')) == ('arn:aws:iam::111122223333:role/Operator', True)
    assert 'lock_released' not in report  # said only when a release failed
    assert [(run['step'], run.get('outcome')) for run in recorded] == [('runs', 'copied')]
    assert migration_lock.holder(deployment.aggregates, script.m1.utc_now()) is None
    # A step with work left meets a held lock at its first page; a finished one needs none (it writes nothing).
    deployment.workspaces.delete_item(Key={'pk': f'WS#{deployment.ws}', 'sk': 'MIGRATION#voc-aggregates#runs'})
    migration_lock.take(deployment.aggregates, 'erasure-job-1', script.m1.utc_now())
    held = _run(script, deployment.store)
    assert (held['status'], held.get('reason'), held.get('run_recorded')) == ('refused', 'migration_lock', True)
    runs = [row for key, row in rows_by_key(deployment.aggregates).items() if key[0] == 'MIGRATION#runs']
    assert [(run['status'], run.get('reason')) for run in runs] == [('refused', 'migration_lock')]  # its run recorded
    assert migration_lock.wanted(deployment.aggregates, script.m1.utc_now()) is None  # a step refused never marks
    assert _run(script, deployment.store).get('reason') == 'migration_lock'  # nothing changed meanwhile


def test_no_default_refuses_before_reading_anything(script, deployment):
    store = replace(deployment.store, default_holder=lambda: None)
    report = _run(script, store)
    assert (report['status'], report.get('reason')) == ('refused', 'no_default')


# ── Edge cases: each one pins one rule of the copy ───────────────────────────

def _never_scanned(*_args: Any) -> Any:
    raise AssertionError('the step read the table before its refusals')


@pytest.mark.parametrize('apply', [True, False])
def test_a_default_that_is_not_the_migrations_own_refuses_and_copies_nothing(script, deployment, apply):
    store = replace(deployment.store, meta=lambda _ws: {'status': 'active', 'created_by': 'sub-admin'},
                    scan_page=_never_scanned)
    report = _run(script, store, apply=apply)
    assert (report['status'], report.get('reason')) == ('refused', 'default_taken')
    assert _copies(deployment) == {}


@pytest.mark.parametrize('apply', [True, False])
def test_a_dry_run_that_is_not_ready_refuses_and_copies_nothing(script, deployment, apply):
    refused = {'status': 'refused', 'checks': [{'name': 'migration_lock', 'passed': False}]}
    report = script.STEP_RUNS['runs'](replace(deployment.store, scan_page=_never_scanned), lambda: refused,
                                      apply=apply, holder=HOLDER, now=script.m1.utc_now)
    assert (report['status'], report.get('reason')) == ('refused', 'dry_run_refused')
    assert _copies(deployment) == {}


def _paged(script, store, limit: int = 2):
    table = boto3.resource('dynamodb', region_name='us-east-1').Table
    return replace(store, scan_page=lambda name, cursor: script.scan_page(table(name), cursor, limit=limit))


def test_a_dry_run_counts_over_every_page_and_a_cap_reached_refuses_by_name(script, deployment):
    assert _run(script, _paged(script, deployment.store), apply=False)['families'] == ALL_ONE
    capped = _run(script, _paged(script, deployment.store), apply=False, max_pages=1)
    assert (capped['status'], capped.get('reason'), 'families' in capped) == ('refused', 'page_cap', False)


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
    assert done.get('outcome') == 'copied'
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


def test_an_item_naming_a_workspace_refuses_by_name(script, deployment):
    deployment.aggregates.put_item(Item={'pk': 'CIRCUIT#bad', 'sk': 'STATE', 'metric_type': f'WS#{deployment.ws}#x'})
    report = _run(script, deployment.store)
    assert (report['status'], report.get('reason'), report.get('family')) == ('refused', 'item_names_workspace', 'circuits')
    assert migration_lock.holder(deployment.aggregates, script.m1.utc_now()) is None  # released after the page


def test_a_page_with_an_item_naming_a_workspace_writes_none_of_its_rows(script, deployment):
    """Every row's key rewrite runs before the page's first write in --apply, as in the dry run (migrate_copy.py
    ``_rewrite_page``): the page's other runs are not copied before the bad item is met."""
    deployment.aggregates.put_item(Item={'pk': 'CIRCUIT#bad', 'sk': 'STATE', 'metric_type': f'WS#{deployment.ws}#x'})
    report = _run(script, deployment.store)
    assert (report['status'], report.get('reason')) == ('refused', 'item_names_workspace')
    assert copies_of(deployment) == {}


def _lock_calls(store, calls: list[str]):
    """``store`` with its lock's takes and releases recorded in ``calls``, then made."""
    def take(holder: str) -> None:
        calls.append(f'take {holder}')
        store.take_lock(holder)

    def release(holder: str) -> None:
        calls.append(f'release {holder}')
        store.release_lock(holder)
    return replace(store, take_lock=take, release_lock=release)


def test_each_page_holds_the_lock_and_lets_it_go_so_an_erasure_takes_it_between_two(script, deployment):
    calls: list[str] = []
    done = _run(script, _lock_calls(_paged(script, deployment.store), calls))
    assert done.get('outcome') == 'copied'
    assert calls == [f'take {HOLDER}', f'release {HOLDER}'] * done['pages']  # one hold per page, never the step's


def test_an_erasure_that_takes_the_lock_between_pages_stops_the_step_and_a_rerun_resumes(script, deployment):
    paged = _paged(script, deployment.store)
    releases = {'n': 0}

    def release_then_an_erasure_takes_it(holder: str) -> None:
        paged.release_lock(holder)
        releases['n'] += 1
        if releases['n'] == 1:
            migration_lock.take(deployment.aggregates, 'erasure-job-1', script.m1.utc_now())

    stopped = _run(script, replace(paged, release_lock=release_then_an_erasure_takes_it))
    assert (stopped['status'], stopped.get('reason'), stopped.get('pages')) == ('refused', 'migration_lock', 1)
    checkpoint = rows_by_key(deployment.workspaces)[f'WS#{deployment.ws}', 'MIGRATION#voc-aggregates#runs']
    assert (int(checkpoint['pages']), checkpoint['done']) == (1, False)
    assert stopped['families'] == checkpoint['families']  # the report says what the checkpoint holds
    migration_lock.release(deployment.aggregates, 'erasure-job-1', script.m1.utc_now())
    done = _run(script, paged)
    assert (done.get('outcome'), len(copies_of(deployment))) == ('copied', len(RUNS))


def test_the_wired_scan_reads_at_most_scan_limit_items_a_page(script):
    """The cap that keeps one page's digest record of a family under DynamoDB's item size."""
    asked: list[dict[str, Any]] = []
    table = SimpleNamespace(scan=lambda **request: asked.append(request) or {'Items': []})
    dynamodb = SimpleNamespace(Table=lambda _name: table)
    found = script.m1.Deployment(resources=[], tables={'workspaces': 'w'},
                                 family_tables={'voc-aggregates': 'a', 'voc-feedback': 'f'})
    store = script.store_for(SimpleNamespace(resource=lambda _name: dynamodb, client=lambda _name: None), found)
    assert store.scan_page('voc-aggregates', None) == ([], None)
    assert (asked[0]['Limit'], asked[0]['ConsistentRead']) == (script.copier.SCAN_LIMIT, True)


# ── 7.344.00: the lock per page, and yielding to a waiting erasure ───────────

def _refused(script, deployment, taker: str) -> None:
    with pytest.raises(migration_lock.MigrationLockHeld):
        migration_lock.take(deployment.aggregates, taker, script.m1.utc_now())


def test_the_wired_store_yields_only_to_an_erasure_refused_the_lock(script, deployment):
    """The yield as production wires it: the store's check reads the lock row's mark."""
    store = deployment.store
    assert store.erasure_waiting() is False
    migration_lock.take(deployment.aggregates, HOLDER, script.m1.utc_now())
    _refused(script, deployment, 'migration-m2-another-run')
    assert store.erasure_waiting() is False  # another step's mark: never yielded to (both would stop)
    _refused(script, deployment, 'migration-m3-freeze')
    assert store.erasure_waiting() is False  # any migration step's, M3's and a rollback's too
    _refused(script, deployment, 'erasure-job-1')
    assert store.erasure_waiting() is True
    migration_lock.release(deployment.aggregates, HOLDER, script.m1.utc_now())
    migration_lock.take(deployment.aggregates, 'erasure-job-1', script.m1.utc_now())
    assert store.erasure_waiting() is False  # it took the lock: it cleared its own mark


def test_a_mark_older_than_wanted_for_is_not_yielded_to(script, deployment):
    """An erasure that stopped trying (its invocation gave up) no longer holds the copy back."""
    now = script.m1.utc_now()
    migration_lock.take(deployment.aggregates, HOLDER, now)
    _refused(script, deployment, 'erasure-job-1')
    assert script.erasure_waiting(deployment.aggregates, now + migration_lock.WANTED_FOR) is True
    later = now + migration_lock.WANTED_FOR + migration_lock.WANTED_FOR
    assert script.erasure_waiting(deployment.aggregates, later) is False


def test_a_copy_yields_to_a_waiting_erasure_before_its_next_page_and_a_rerun_resumes(script, deployment):
    paged = _paged(script, deployment.store)
    checks = {'n': 0}

    def waiting_after_the_first_page() -> bool:
        checks['n'] += 1
        return checks['n'] == 2

    stopped = _run(script, replace(paged, erasure_waiting=waiting_after_the_first_page))
    assert (stopped['status'], stopped.get('reason'), stopped.get('pages')) == ('refused', 'erasure_waiting', 1)
    assert migration_lock.holder(deployment.aggregates, script.m1.utc_now()) is None  # yielded, never kept
    done = _run(script, paged)
    assert (done.get('outcome'), len(copies_of(deployment))) == ('copied', len(RUNS))


def test_a_second_run_that_moved_the_checkpoint_stops_this_one_writing_nothing(script, deployment):
    paged = _paged(script, deployment.store)
    releases = {'n': 0}

    def release_then_the_other_run_copies_a_page(holder: str) -> None:
        paged.release_lock(holder)
        releases['n'] += 1
        if releases['n'] == 1:  # between this run's two pages, another run of the step writes its checkpoint
            _run(script, paged, max_pages=1)

    stopped = _run(script, replace(paged, release_lock=release_then_the_other_run_copies_a_page))
    assert (stopped['status'], stopped.get('reason')) == ('refused', 'checkpoint_moved')
    checkpoint = rows_by_key(deployment.workspaces)[f'WS#{deployment.ws}', 'MIGRATION#voc-aggregates#runs']
    assert int(checkpoint['pages']) == 2  # the other run's second page, never overwritten by this one
    done = _run(script, paged)
    assert (done.get('outcome'), len(copies_of(deployment))) == ('copied', len(RUNS))
    assert sum(counts['read'] for counts in done['families'].values()) == len(RUNS)


def test_a_failed_release_is_said_in_the_report(script, deployment):
    from botocore.exceptions import ClientError

    def failing(_holder: str) -> None:
        raise ClientError({'Error': {'Code': 'ProvisionedThroughputExceededException', 'Message': 'x'}}, 'UpdateItem')

    report = _run(script, replace(deployment.store, release_lock=failing))
    assert (report.get('outcome'), report.get('lock_released')) == ('copied', False)


def _failing_release(_holder: str) -> None:
    from botocore.exceptions import ClientError
    raise ClientError({'Error': {'Code': 'ProvisionedThroughputExceededException', 'Message': 'x'}}, 'UpdateItem')


def test_a_failed_release_is_said_when_the_walk_is_cut_by_its_cap(script, deployment):
    report = _run(script, replace(_paged(script, deployment.store), release_lock=_failing_release), max_pages=1)
    assert (report.get('outcome'), report.get('lock_released')) == ('more_pages', False)


def test_a_failed_release_is_said_when_the_step_yields_after_it(script, deployment):
    checks = {'n': 0}

    def waiting_after_the_first_page() -> bool:
        checks['n'] += 1
        return checks['n'] == 2

    store = replace(_paged(script, deployment.store), release_lock=_failing_release,
                    erasure_waiting=waiting_after_the_first_page)
    report = _run(script, store)
    assert (report.get('reason'), report.get('pages'), report.get('lock_released')) == ('erasure_waiting', 1, False)


def test_a_failed_release_is_said_when_a_page_stops_the_family(script, deployment):
    deployment.aggregates.put_item(Item={'pk': f'WS#{deployment.ws}#CIRCUIT#webscraper', 'sk': 'STATE', 'open': True})
    report = _run(script, replace(deployment.store, release_lock=_failing_release))
    assert (report.get('reason'), report.get('lock_released')) == ('family_differs', False)


def _moved_on_the_reread(store, change):
    """The store with the checkpoint read under the lock (each page's second read) changed by ``change``."""
    reads = {'n': 0}

    def checkpoint(key):
        reads['n'] += 1
        row = store.checkpoint(key)
        return change(dict(row)) if reads['n'] == 2 and row else row

    return replace(store, checkpoint=checkpoint)


@pytest.mark.parametrize('change', [
    pytest.param(lambda row: {**row, 'pages': int(row['pages']) + 1}, id='only_the_pages'),
    pytest.param(lambda row: {**row, 'cursor': {'pk': 'SOURCE_RUN#src_0', 'sk': 'RUN#0'}}, id='only_the_cursor'),
])
def test_a_checkpoint_moved_in_one_field_alone_stops_the_run(script, deployment, change):
    paged = _paged(script, deployment.store)
    _run(script, paged, max_pages=1)  # a checkpoint with a cursor, a page walked
    stopped = _run(script, _moved_on_the_reread(paged, change))
    assert (stopped['status'], stopped.get('reason')) == ('refused', 'checkpoint_moved')
