"""``scripts/workspaces/migrate_copy.py engineering-objects``: 3g3-c Option A, M2's engineering objects (E2), the
engineering workspace bucket's ``ws/default/…`` objects copied to default's ``ws/{d}/…`` in the same bucket, by the
raw data bucket's object walk (``ENGINEERING_PLAN``), against moto (DynamoDB, KMS and S3).

Each object is read and put only if new (``If-None-Match``), its headers and tags kept, its JSON references re-keyed
in its writer's form (migration_engineering_objects.py), the rewritten bytes what is hashed, put and read back. The
same object already there is ``already``; another stops the step (``object_differs``), nothing overwritten. Paged
by key, checkpointed and digested like the raw data bucket's walk; a deployment without the bucket keeps nothing. The
script is loaded by path."""
from __future__ import annotations

import json
from collections.abc import Iterator
from dataclasses import replace
from types import SimpleNamespace
from typing import Any, Final
from unittest.mock import MagicMock

import pytest

from shared.test.migrate_scripts import (
    LOADED_BY_MIGRATE_COPY,
    MIGRATE_COPY_SCRIPT,
    copy_deployment,
    loaded_script,
    rows_by_key,
    run_copy_step,
    unpacked,
)
from shared.test.migrate_scripts_retention import copy_deployment_with_retention

HOLDER: Final = 'migration-m2-engobj1'
STEP: Final = 'engineering-objects'
BUCKET: Final = 'voc-eng-workspace-test'
CHECKPOINT_SK: Final = 'MIGRATION#eng-workspace-bucket#engineering-objects'
SEED: Final = json.dumps({'patch_key': 'ws/default/runs/r1/_seed/t1/patch.diff'}, separators=(',', ':'),
                         sort_keys=True)
OBJECTS: Final = {
    'ws/default/runs/r1/_seed/t1/seed.json': (SEED.encode(), 'application/json'),
    'ws/default/runs/r1/_seed/t1/patch.diff': (b'diff --git a/x b/x\n', None),
    'ws/default/runs/r1/coder/_transcripts/attempt-1/0001.jsonl': (b'{"key":"ws/default/runs/r1/x"}\n',
                                                                   'application/x-ndjson'),
}
#: Not the step's: another workspace's objects and the bucket's other prefixes.
OTHER: Final = {'ws/ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9/runs/r9/a.json': b'{}', 'readme.txt': b'x'}


@pytest.fixture(scope='module')
def script():
    yield from loaded_script('migrate_copy', MIGRATE_COPY_SCRIPT,
                             (*LOADED_BY_MIGRATE_COPY, 'migration_copy', 'migration_objects',
                              'migration_engineering_objects'))


@pytest.fixture
def deployment(script) -> Iterator[SimpleNamespace]:
    """The shared deployment with an engineering workspace bucket in moto, and the store's bucket reads and copies
    wired to it (as store_for wires them)."""
    import boto3

    for found in copy_deployment_with_retention(script, ()):   # (7.589.00: voc-retention walks default's id)
        s3 = boto3.client('s3', region_name='us-east-1')
        s3.create_bucket(Bucket=BUCKET)
        for key, (body, content_type) in OBJECTS.items():
            s3.put_object(Bucket=BUCKET, Key=key, Body=body, **({'ContentType': content_type} if content_type else {}))
        for key, body in OTHER.items():
            s3.put_object(Bucket=BUCKET, Key=key, Body=body)
        yield SimpleNamespace(**{**vars(found), 'store': _wired(script, found.store, s3)}, s3=s3)


@pytest.mark.parametrize('apply', [True, False])
@pytest.mark.parametrize('named', [None, 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9'])
def test_until_voc_retention_walks_defaults_id_it_is_refused_and_copies_nothing(script, apply, named):
    """7.589.00 (the hold lifted): as the engineering rows' steps, refused erasure_not_ready, a dry run too, while
    voc-retention's -c migrationDefault is unset or names another id, nothing copied; with it naming default's id the
    copy goes on (every test below)."""
    import boto3

    for found in copy_deployment_with_retention(script, (), migration_default=named):
        s3 = boto3.client('s3', region_name='us-east-1')
        s3.create_bucket(Bucket=BUCKET)
        for key, (body, content_type) in OBJECTS.items():
            s3.put_object(Bucket=BUCKET, Key=key, Body=body, **({'ContentType': content_type} if content_type else {}))
        deployment = SimpleNamespace(**{**vars(found), 'store': _wired(script, found.store, s3)}, s3=s3)
        before = _keys(deployment)

        report = _run(script, deployment.store, apply=apply)

        assert (report['status'], report.get('reason'), report.get('workspace_id')) == (
            'refused', 'erasure_not_ready', deployment.ws)
        assert _keys(deployment) == before


def _wired(script, store, s3, page: int | None = None):
    objects = script.objects

    def listed(bucket: str, prefix: str, after: str | None):
        return objects.listing_page(s3, bucket, prefix, after, **({'limit': page} if page else {}))

    return replace(store, engineering_bucket=lambda: BUCKET, bucket_page=listed,
                   bucket_object=lambda bucket, family, entry: objects.read_listed(s3, bucket, family, entry),
                   bucket_copy=lambda bucket, ws, family, entry, renew, target, rewrite: objects.copy_object(
                       s3, bucket, ws, family, entry, renew, target=target, placed=objects.placed_by_caller,
                       rewrite=rewrite))


def _run(script, store, *, apply: bool = True, max_pages: int = 100) -> dict[str, Any]:
    return run_copy_step(script, STEP, store, HOLDER, apply=apply, max_pages=max_pages)


def _keys(dep) -> set[str]:
    return {entry['Key'] for entry in dep.s3.list_objects_v2(Bucket=BUCKET).get('Contents', [])}


def _body(dep, key: str) -> bytes:
    return dep.s3.get_object(Bucket=BUCKET, Key=key)['Body'].read()


def _moved(dep, key: str) -> str:
    return f'ws/{dep.ws}/{key.removeprefix("ws/default/")}'


def test_a_dry_run_counts_the_objects_and_writes_nothing(script, deployment):
    before = _keys(deployment)
    report = _run(script, deployment.store, apply=False)
    size = sum(len(body) for body, _kind in OBJECTS.values())
    assert (report['status'], report.get('outcome'), report.get('families')) == (
        'ready', 'would_copy', {'engineering': {'objects': len(OBJECTS), 'bytes': size}})
    assert 'left_behind' not in report  # nothing is left behind: no count
    assert _keys(deployment) == before
    assert not any(sk.startswith('MIGRATION#eng') for _pk, sk in rows_by_key(deployment.workspaces))


def test_each_object_moves_to_defaults_id_re_keyed_where_its_readers_follow(script, deployment):
    report = _run(script, deployment.store)
    assert (report['status'], report.get('outcome')) == ('ready', 'copied')
    assert report.get('families') == {'engineering': {'read': 3, 'copied': 3, 'already': 0, 'changed': 0}}
    assert 'left_behind' not in report
    ws = deployment.ws
    assert _keys(deployment) == {*OBJECTS, *OTHER, *(_moved(deployment, key) for key in OBJECTS)}
    seed = _body(deployment, f'ws/{ws}/runs/r1/_seed/t1/seed.json')
    assert seed == json.dumps({'patch_key': f'ws/{ws}/runs/r1/_seed/t1/patch.diff'}, separators=(',', ':'),
                              sort_keys=True).encode()
    for key in ('runs/r1/_seed/t1/patch.diff', 'runs/r1/coder/_transcripts/attempt-1/0001.jsonl'):
        assert _body(deployment, f'ws/{ws}/{key}') == OBJECTS[f'ws/default/{key}'][0]  # byte for byte
    assert all(_body(deployment, key) == body for key, (body, _type) in OBJECTS.items())  # M2 deletes nothing


def test_a_copy_keeps_its_content_type(script, deployment):
    _run(script, deployment.store)
    for key, (_, kind) in OBJECTS.items():
        copied = deployment.s3.head_object(Bucket=BUCKET, Key=_moved(deployment, key))
        assert copied['ContentType'] == (kind or deployment.s3.head_object(Bucket=BUCKET, Key=key)['ContentType'])


def test_a_report_is_written_in_its_writers_form_with_its_scope_renamed(script, deployment):
    """reports/store.py: sorted, indented by one; its ``ws`` names default's id, its text quoting a path kept."""
    report = {'ws': 'default', 'run_id': 'r1', 'summary': 'see src/ws/default/index.ts',
              'keys': ['ws/default/runs/r1/coder/out.json']}
    key = 'ws/default/reports/r1/run/r1/v0001.json'
    deployment.s3.put_object(Bucket=BUCKET, Key=key, Body=json.dumps(report, sort_keys=True, indent=1).encode())
    _run(script, deployment.store)
    ws = deployment.ws
    assert _body(deployment, _moved(deployment, key)) == json.dumps(
        {**report, 'ws': ws, 'keys': [f'ws/{ws}/runs/r1/coder/out.json']}, sort_keys=True, indent=1).encode()


def test_a_json_object_with_nothing_to_re_key_is_copied_byte_for_byte(script, deployment):
    key = 'ws/default/runs/r1/_gate/g1/record.json'
    body = b'{ "ws": "default",  "n": 1 }'  # no writer's form, but nothing to re-key: as it is
    deployment.s3.put_object(Bucket=BUCKET, Key=key, Body=body)
    report = _run(script, deployment.store)
    assert report.get('outcome') == 'copied'
    assert _body(deployment, _moved(deployment, key)) == body


def test_the_walk_resumes_page_by_page_and_redone_writes_nothing_twice(script, deployment):
    store = _wired(script, deployment.store, deployment.s3, page=2)
    first = _run(script, store, max_pages=1)
    assert (first.get('outcome'), first['families']['engineering']['copied'], first.get('pages')) == (
        'more_pages', 2, 1)
    rest = _run(script, store)
    assert (rest.get('outcome'), rest['families']['engineering']['copied'], rest.get('pages')) == ('copied', 3, 2)
    deployment.workspaces.delete_item(Key={'pk': f'WS#{deployment.ws}', 'sk': CHECKPOINT_SK})
    before = deployment.s3.list_object_versions(Bucket=BUCKET).get('Versions', [])
    redone = _run(script, deployment.store)
    assert redone.get('families') == {'engineering': {'read': 3, 'copied': 0, 'already': 3, 'changed': 0}}
    assert len(deployment.s3.list_object_versions(Bucket=BUCKET).get('Versions', [])) == len(before)


def test_each_page_writes_its_digest_record_and_checkpoint(script, deployment):
    _run(script, deployment.store)
    rows = rows_by_key(deployment.workspaces)
    base = f'WS#{deployment.ws}', CHECKPOINT_SK
    assert rows[base]['done'] is True
    assert 'left_behind' not in rows[base]
    record = rows[base[0], f'{base[1]}#digests#000001#engineering']
    assert (record['count'], len(unpacked(record))) == (3, 3)


def test_each_page_digests_its_own_objects_copied_or_already_there(script, deployment):
    """One record per page, holding that page's digests only, a redone page's ``already`` objects too, the same."""
    store = _wired(script, deployment.store, deployment.s3, page=2)
    _run(script, store)
    base = f'WS#{deployment.ws}', CHECKPOINT_SK

    def digests() -> list[list[str]]:
        rows = rows_by_key(deployment.workspaces)
        return [unpacked(rows[base[0], f'{base[1]}#digests#{page:06}#engineering']) for page in (1, 2)]

    first = digests()
    deployment.workspaces.delete_item(Key={'pk': base[0], 'sk': base[1]})
    _run(script, store)
    assert ([len(page) for page in first], digests()) == ([2, 1], first)


def test_a_checkpoint_another_run_moved_stops_this_one_writing_nothing(script, deployment):
    reads: list[int] = []
    real = deployment.store.checkpoint

    def moved_on_the_second_read(key):
        reads.append(1)
        row = real(key)
        return {**(row or {}), 'pages': 7} if len(reads) == 2 else row

    before = _keys(deployment)
    report = _run(script, replace(deployment.store, checkpoint=moved_on_the_second_read))
    assert (report['status'], report.get('reason')) == ('refused', 'checkpoint_moved')
    assert _keys(deployment) == before


def test_a_hold_lost_within_a_page_stops_it_before_the_next_write(script, deployment):
    """The hold is renewed right before each write: a renewal that finds it lost stops the page there (a rerun
    redoes it, what was put counted ``already``)."""
    answers = iter([True])
    report = _run(script, replace(deployment.store, renew_lock=lambda _holder: next(answers, False)))
    assert (report['status'], report.get('reason')) == ('refused', 'migration_lock')
    assert len(_keys(deployment)) == len(OBJECTS) + len(OTHER) + 1  # the first object put, then the stop
    redone = _run(script, deployment.store)
    assert redone['families']['engineering'] == {'read': 3, 'copied': 2, 'already': 1, 'changed': 0}


def test_a_dry_run_past_its_page_cap_never_counts_part(script, deployment):
    report = _run(script, _wired(script, deployment.store, deployment.s3, page=2), apply=False, max_pages=1)
    assert (report['status'], report.get('reason')) == ('refused', 'page_cap')


def test_the_dry_run_reads_only_the_json_objects_and_never_a_target(script, deployment):
    """A session archive may be tens of MB: an object the rules never parse is read only when it is copied."""
    read: list[str] = []
    real = deployment.store.bucket_object

    def reading(bucket: str, family: str, entry):
        read.append(entry.key)
        return real(bucket, family, entry)

    def never(*_args):
        raise AssertionError('the dry run copies nothing')

    _run(script, replace(deployment.store, bucket_object=reading, bucket_copy=never), apply=False)
    assert read == ['ws/default/runs/r1/_seed/t1/seed.json']


def test_a_json_object_changed_after_the_dry_runs_listing_refuses_it(script, deployment):
    """The dry run reads a listed JSON object by the version it listed (``IfMatch``): one replaced meanwhile stops it,
    named, as ``--apply`` would; nothing is written."""
    real = deployment.store.bucket_page

    def listed_then_replaced(bucket: str, prefix: str, after: str | None):
        page = real(bucket, prefix, after)
        deployment.s3.put_object(Bucket=BUCKET, Key='ws/default/runs/r1/_seed/t1/seed.json', Body=b'{"replaced":1}')
        return page

    before = _keys(deployment)
    report = _run(script, replace(deployment.store, bucket_page=listed_then_replaced), apply=False)
    assert (report['status'], report.get('reason'), report.get('family')) == ('refused', 'object_changed',
                                                                              'engineering')
    assert _keys(deployment) == before


def test_the_operators_page_cap_reaches_the_object_steps(script):
    assert {'engineering-objects', 'objects'} <= script.PAGED_STEPS
    assert script.STEP_RUNS['engineering-objects'] is script.engineering_objects_step


def test_the_same_body_under_another_content_type_is_not_the_same_object(script, deployment):
    key = 'ws/default/runs/r1/coder/_transcripts/attempt-1/0001.jsonl'
    deployment.s3.put_object(Bucket=BUCKET, Key=_moved(deployment, key), Body=OBJECTS[key][0], ContentType='text/plain')
    report = _run(script, deployment.store)
    assert (report['status'], report.get('reason'), report.get('family')) == ('refused', 'object_differs',
                                                                              'engineering')


@pytest.mark.parametrize('apply', [True, False])
def test_another_object_at_a_key_the_step_writes_stops_it_and_is_kept(script, deployment, apply):
    theirs = _moved(deployment, 'ws/default/runs/r1/_seed/t1/patch.diff')
    deployment.s3.put_object(Bucket=BUCKET, Key=theirs, Body=b'not the deployment\'s')
    report = _run(script, deployment.store, apply=apply)
    if apply:
        assert (report['status'], report.get('reason'), report.get('family')) == ('refused', 'object_differs',
                                                                                  'engineering')
    else:  # the dry run reads no target: it counts what --apply would try
        assert report.get('outcome') == 'would_copy'
    assert _body(deployment, theirs) == b'not the deployment\'s'


@pytest.mark.parametrize('apply', [True, False])
def test_an_object_the_rule_cannot_copy_refuses_before_any_write_of_its_page(script, deployment, apply):
    deployment.s3.put_object(Bucket=BUCKET, Key='ws/default/runs/r1/_seed/t2/seed.json',
                             Body=b'{"patch_key":  "ws/default/runs/r1/_seed/t2/p.diff"}')
    before = _keys(deployment)
    report = _run(script, deployment.store, apply=apply)
    assert (report['status'], report.get('reason'), report.get('family')) == ('refused', 'unknown_json_form',
                                                                              'engineering')
    assert _keys(deployment) == before


@pytest.mark.parametrize('apply', [True, False])
def test_a_rewritten_object_past_the_single_put_size_is_refused_before_any_write(script, deployment, monkeypatch,
                                                                                 apply):
    """A rewrite reads its object whole: one past SINGLE_PUT_MAX is never rewritten (nor read)."""
    monkeypatch.setattr(script.objects, 'SINGLE_PUT_MAX', len(SEED) - 1)
    before = _keys(deployment)
    report = _run(script, deployment.store, apply=apply)
    assert (report['status'], report.get('reason'), report.get('family')) == (
        'refused', 'object_too_large_to_rewrite', 'engineering')
    assert _keys(deployment) == before


def test_a_rewritten_body_is_what_is_put_compared_and_read_back(script, deployment, monkeypatch):
    """The engine's ``rewrite``: one put of the rewritten bytes (even grown past SINGLE_PUT_MAX), its SHA-256 the
    digest's, read back at its own size; the same call again finds it ``already``."""
    import hashlib

    objects = script.objects
    key = 'ws/default/runs/r1/_seed/t1/seed.json'
    head = deployment.s3.head_object(Bucket=BUCKET, Key=key)
    listed = objects.Listed(key, int(head['ContentLength']), head['ETag'])
    monkeypatch.setattr(objects, 'SINGLE_PUT_MAX', listed.size)
    s3 = MagicMock(wraps=deployment.s3)
    target = f'ws/{deployment.ws}/x/seed.json'
    copied = objects.copy_object(s3, BUCKET, deployment.ws, 'engineering', listed, target=target,
                                 placed=objects.placed_by_caller, rewrite=lambda body: body * 2)
    assert copied.outcome == objects.COPIED
    assert _body(deployment, target) == SEED.encode() * 2
    assert copied.sha256 == hashlib.sha256(SEED.encode() * 2).hexdigest()
    assert s3.create_multipart_upload.call_count == 0
    again = objects.copy_object(deployment.s3, BUCKET, deployment.ws, 'engineering', listed, target=target,
                                placed=objects.placed_by_caller, rewrite=lambda body: body * 2)
    assert (again.outcome, again.sha256) == (objects.ALREADY, copied.sha256)


def test_a_rewrite_of_an_object_past_the_single_put_size_reads_nothing(script):
    objects = script.objects
    s3 = MagicMock()
    listed = objects.Listed('ws/default/a.json', objects.SINGLE_PUT_MAX + 1, '"e1"')
    with pytest.raises(objects.ObjectRefused) as refused:
        objects.copy_object(s3, BUCKET, 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9', 'engineering', listed,
                            target='ws/ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9/a.json', placed=objects.placed_by_caller,
                            rewrite=lambda body: body)
    assert (refused.value.family, refused.value.reason) == ('engineering', 'object_too_large_to_rewrite')
    with pytest.raises(objects.ObjectRefused):
        objects.read_listed(s3, BUCKET, 'engineering', listed)
    assert s3.get_object.call_count == 0


@pytest.mark.parametrize('apply', [True, False])
def test_a_deployment_without_the_bucket_says_so_and_keeps_nothing(script, apply):
    for dep in copy_deployment(script, ()):
        report = _run(script, dep.store, apply=apply)
        assert (report['status'], report.get('outcome'), report.get('workspace_id')) == (
            'ready', 'bucket_not_deployed', dep.ws)
        assert not any('eng-workspace-bucket' in sk for _pk, sk in rows_by_key(dep.workspaces))


def test_the_bucket_is_the_stacks_engineering_workspace_bucket(script):
    """store_for finds it as M1 does (migrate_default.py ``blocker_bucket``), by its logical id."""
    def bucket(logical: str, name: str) -> dict[str, str]:
        return {'ResourceType': 'AWS::S3::Bucket', 'LogicalResourceId': f'{logical}0A1B2C3D', 'PhysicalResourceId': name}

    resources = [bucket('RawDataBucket', 'raw'), bucket('S3ImportBucket', 'import')]
    aws = SimpleNamespace(resource=lambda _name: MagicMock(), client=lambda _name: MagicMock())
    tables = {'voc-aggregates': 'a', 'voc-feedback': 'f'}

    def found(listed: list[dict[str, str]]) -> str | None:
        deployed = script.m1.Deployment(resources=listed, tables={'workspaces': 'w'}, family_tables=tables)
        return script.store_for(aws, deployed).engineering_bucket()

    assert found(resources) is None
    assert found([*resources, bucket('EngineeringWorkspaceBucketOld', 'old')]) is None  # the exact logical id only
    assert found([*resources, bucket('EngineeringWorkspaceBucket', 'eng')]) == 'eng'


def test_main_s_wiring_lists_reads_and_copies_on_the_engineering_bucket(script, deployment):
    """store_for's own bucket reads and copy, on the S3 client it is given."""
    import boto3

    resources = [{'ResourceType': 'AWS::S3::Bucket', 'LogicalResourceId': 'EngineeringWorkspaceBucket0A1B2C3D',
                  'PhysicalResourceId': BUCKET}]
    deployed = script.m1.Deployment(resources=resources, tables={'workspaces': 'voc-workspaces'},
                                    family_tables={'voc-aggregates': 'voc-aggregates', 'voc-feedback': 'voc-feedback'})
    dynamodb = boto3.resource('dynamodb', region_name='us-east-1')
    aws = SimpleNamespace(resource=lambda _name: dynamodb,
                          client=lambda name: deployment.s3 if name == 's3' else MagicMock())
    store = script.store_for(aws, deployed)
    listed, last = store.bucket_page(store.engineering_bucket(), 'ws/default/runs/r1/_seed/', None)
    assert ([entry.key for entry in listed], last) == (sorted(k for k in OBJECTS if '/_seed/' in k), None)
    seed = next(entry for entry in listed if entry.key.endswith('seed.json'))
    assert store.bucket_object(BUCKET, 'engineering', seed) == SEED.encode()
    copied = store.bucket_copy(BUCKET, deployment.ws, 'engineering', seed, lambda: None, 'ws/x/seed.json',
                               lambda body: body.upper())
    assert (copied.outcome, _body(deployment, 'ws/x/seed.json')) == ('copied', SEED.encode().upper())


def test_the_raw_walk_keeps_its_own_names(script):
    """The raw data bucket's plan is today's step: its checkpoint, its prefixes, its left-behind count."""
    plan = script.RAW_PLAN
    assert (plan.step, plan.store_name, dict(plan.prefixes), plan.rewrite) == (
        'objects', 'raw-bucket', {'raw': 'raw/', 'silver': 'silver/'}, None)
    assert plan.left_behind('raw/s3_import/a.csv')
    assert not plan.left_behind('raw/web/a.json')
    engineering = script.ENGINEERING_PLAN
    assert (engineering.step, engineering.store_name, dict(engineering.prefixes), engineering.left_behind) == (
        'engineering-objects', 'eng-workspace-bucket', {'engineering': 'ws/default/'}, None)
