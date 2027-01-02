"""voc-workspace-export's engineering entities (docs/multi-workspace.md 3g3-c parts 3 and 4; 8.00.00): every
workspace's export carries its engineering rows (voc-engineering, ``WS#{ws}#…``, each once and whole but its index
keys) and its engineering objects whole (voc-eng-workspace under ``ws/{ws}/``, as ``engineering_objects/…``), whatever
the deployment's own engineering scope (``ENGINEERING_SCOPE``); nothing of the ``default`` scope's, another
workspace's or the runs' routing rows. Without the engineering agents it reads nothing there, and its manifest says
so."""
from __future__ import annotations

import json
from collections.abc import Iterator
from typing import Any, Final
from unittest.mock import patch

import boto3
import pytest

from jobs.test.engineering_scope_fixtures import (
    ENGINEERING_BUCKET,
    ENGINEERING_TABLE,
    RUN,
    engineering_rows_of,
    row_keys,
)
from jobs.workspace_export import engineering as engineering_entities
from jobs.workspace_export import handler
from jobs.workspace_export.test.conftest import OTHER, WS, Budget, World, seed
from jobs.workspace_export.test.test_handler import _jsonl, _unzip
from jobs.workspace_export.test.test_memory import _run
from shared import ws_repo
from shared.test.export_s3_double import ExportS3
from shared.test.moto_tables import create_pk_sk_table

SCOPES: Final = ('default', WS, OTHER)


def _objects_of(scope: str) -> dict[str, bytes]:
    return {f'ws/{scope}/runs/{RUN}/report.md': b'# Report\n' * 3, f'ws/{scope}/reports/weekly.md': b'week'}


class _Buckets:
    """One S3 client over the raw bucket's double and voc-eng-workspace's: each call goes to the bucket it names."""

    def __init__(self, *doubles: ExportS3) -> None:
        self._doubles = {double.bucket: double for double in doubles}

    def __getattr__(self, name: str) -> Any:
        def call(*args: Any, **kwargs: Any) -> Any:
            bucket = str(kwargs.get('Bucket') or (kwargs.get('Params') or {}).get('Bucket'))
            return getattr(self._doubles[bucket], name)(*args, **kwargs)
        return call


@pytest.fixture
def engineering(world: World) -> Iterator[dict[str, Any]]:
    """voc-engineering (moto) and voc-eng-workspace (the export's S3 double), every scope's rows and objects in them, the
    job told both (the engineering agents on); without the scope set (``ENGINEERING_SCOPE`` ``default``)."""
    table = create_pk_sk_table(ENGINEERING_TABLE, boto3.resource('dynamodb', region_name='us-east-1'))
    bucket = ExportS3(ENGINEERING_BUCKET)
    for scope in SCOPES:
        for row in engineering_rows_of(scope):
            table.put_item(Item={**row, **({'gsi1pk': f'WS#{scope}#RUNS_ACTIVE', 'gsi1sk': RUN}
                                           if row['sk'] == 'META' else {})})
        for key, body in _objects_of(scope).items():
            bucket.seed(key, body)
    with patch.object(handler, 'ENGINEERING_TABLE', ENGINEERING_TABLE), \
            patch.object(handler, 'ENGINEERING_WORKSPACE_BUCKET', ENGINEERING_BUCKET), \
            patch.object(handler, 'get_s3_client', return_value=_Buckets(world.s3, bucket)):
        yield {'table': table, 'bucket': bucket}




def _export(world: World, checks: int | None = None) -> tuple[dict[str, bytes], list[dict[str, Any]]]:
    seed(world)
    payloads = _run(world, checks)
    return _unzip(world), payloads


@pytest.mark.usefixtures('engineering')
class TestAWorkspacesEngineeringExport:
    def test_carries_every_engineering_row_of_the_workspace_once(self, world):
        files, _payloads = _export(world)

        assert row_keys(_jsonl(files, 'engineering')) == row_keys(engineering_rows_of(WS))

    def test_carries_nothing_of_defaults_or_another_workspaces_rows(self, world):
        files, _payloads = _export(world)

        rows = _jsonl(files, 'engineering')
        assert all(row['pk'].startswith(f'WS#{WS}#') for row in rows)
        assert 'kept by default' not in json.dumps(rows)
        assert f'kept by {OTHER}' not in json.dumps(rows)

    def test_carries_each_row_whole_but_its_index_keys(self, world):
        files, _payloads = _export(world)

        [meta] = [row for row in _jsonl(files, 'engineering') if row['sk'] == 'META']
        assert meta == {'pk': f'WS#{WS}#RUN#{RUN}', 'sk': 'META', 'body': f'kept by {WS}'}

    def test_a_hand_over_inside_the_rows_exports_each_row_once(self, world):
        with patch.object(engineering_entities, 'PAGE_LIMIT', 2):
            files, payloads = _export(world, checks=3)

        assert any(payload['run']['phase'] == 'engineering' and payload['run']['cursor'] is not None
                   for payload in payloads)
        assert row_keys(_jsonl(files, 'engineering')) == row_keys(engineering_rows_of(WS))
        assert json.loads(files['manifest.json'])['entities']['engineering']['count'] == len(engineering_rows_of(WS))

    def test_scans_the_tables_keys_alone_and_reads_its_own_rows_by_key(self, world):
        """(8.00.00 review, cdk-iam-07) the Scan reaches every scope's keys, never a row's content: the role's Scan is
        keys-only, and the rows come by BatchGetItem, which IAM holds to one workspace id's partitions."""
        scans: list[dict[str, Any]] = []
        gets: list[list[dict[str, Any]]] = []
        real_scan, real_get = ws_repo.WorkspaceTable.scan, ws_repo.WorkspaceTable.batch_get_item

        def scan(view: Any, **kwargs: Any) -> dict:
            scans.append(kwargs)
            return real_scan(view, **kwargs)

        def batch_get(view: Any, keys: Any, **kwargs: Any) -> list[dict]:
            gets.append([dict(one) for one in keys])
            return real_get(view, gets[-1], **kwargs)

        with patch.object(ws_repo.WorkspaceTable, 'scan', scan), \
                patch.object(ws_repo.WorkspaceTable, 'batch_get_item', batch_get):
            files, _payloads = _export(world)

        assert scans
        assert all(kwargs['Select'] == 'SPECIFIC_ATTRIBUTES' for kwargs in scans)
        assert all(kwargs['ProjectionExpression'] == '#pk, #sk' for kwargs in scans)
        assert all(one['pk'].startswith(f'WS#{WS}#') for keys in gets for one in keys)
        assert row_keys(_jsonl(files, 'engineering')) == row_keys(engineering_rows_of(WS))

    def test_a_row_gone_between_the_scan_and_its_read_is_left_out(self, world, engineering):
        real_get = ws_repo.WorkspaceTable.batch_get_item
        gone = {'pk': f'WS#{WS}#RUN#{RUN}', 'sk': 'META'}

        def batch_get(view: Any, keys: Any, **kwargs: Any) -> list[dict]:
            engineering['table'].delete_item(Key=gone)
            return real_get(view, keys, **kwargs)

        with patch.object(ws_repo.WorkspaceTable, 'batch_get_item', batch_get):
            files, _payloads = _export(world)

        assert row_keys(_jsonl(files, 'engineering')) == row_keys(
            [row for row in engineering_rows_of(WS) if {'pk': row['pk'], 'sk': row['sk']} != gone])

    def test_carries_each_engineering_object_whole_under_its_own_folder(self, world):
        """3g3-c part 4: the objects' bytes, as engineering_objects/<key without ws/<id>/> (no listing rows)."""
        files, _payloads = _export(world)

        copied = {name: body for name, body in files.items() if name.startswith('engineering_objects/')}
        assert copied == {f'engineering_objects/{key.removeprefix(f"ws/{WS}/")}': body
                          for key, body in _objects_of(WS).items()}
        assert not [name for name in copied if name.endswith('.jsonl')]   # (no listing rows any more)

    def test_reads_none_of_defaults_or_another_workspaces_objects(self, world, engineering):
        _export(world)

        read = [key for method, key in engineering['bucket'].calls if method == 'get_object']
        assert sorted(read) == sorted(_objects_of(WS))

    def test_a_hand_over_between_objects_copies_each_once(self, world, engineering):
        more = {f'ws/{WS}/runs/{RUN}/notes-{n}.md': f'note {n}'.encode() for n in range(3)}
        for key, body in more.items():
            engineering['bucket'].seed(key, body)

        files, payloads = _export(world, checks=3)

        assert any(payload['run']['phase'] == 'engineering_objects'
                   and payload['run']['engineering_objects']['after'] is not None for payload in payloads)
        wanted = {**_objects_of(WS), **more}
        names = [name for name in files if name.startswith('engineering_objects/')]
        assert sorted(names) == sorted(f'engineering_objects/{key.removeprefix(f"ws/{WS}/")}' for key in wanted)
        assert all(files[f'engineering_objects/{key.removeprefix(f"ws/{WS}/")}'] == body
                   for key, body in wanted.items())
        assert json.loads(files['manifest.json'])['engineering']['objects']['count'] == len(wanted)

    def test_its_manifest_says_the_engineering_data_and_its_objects_are_in_it(self, world):
        files, _payloads = _export(world)

        manifest = json.loads(files['manifest.json'])
        assert manifest['engineering']['exported'] is True
        assert manifest['engineering']['note'] == engineering_entities.NOTE
        assert manifest['entities']['engineering_objects']['count'] == len(_objects_of(WS))
        assert manifest['entities']['engineering_objects']['files'] == ['engineering_objects/']
        objects = manifest['engineering']['objects']
        assert (objects['count'], objects['bytes'], objects['not_included']) == (
            len(_objects_of(WS)), sum(len(body) for body in _objects_of(WS).values()), [])

    def test_an_object_whose_key_cannot_be_a_file_name_is_listed_not_copied(self, world, engineering):
        engineering['bucket'].seed(f'ws/{WS}/runs/a:b.md', b'colon')

        files, _payloads = _export(world)

        [skipped] = json.loads(files['manifest.json'])['engineering']['objects']['not_included']
        assert (skipped['key'], skipped['reason']) == ('runs/a:b.md', 'bad_name')
        assert not [name for name in files if name.endswith('a:b.md')]


class TestWhateverTheDeploymentsScope:
    @pytest.mark.usefixtures('engineering')
    @pytest.mark.parametrize('deployment_scope', ['default', OTHER])
    def test_a_workspace_carries_its_own_engineering_rows_and_objects(self, world, deployment_scope):
        # (8.00.00: every workspace has its own engineering agents; the deployment's scope, `default` or with
        # -c engineeringWorkspace another id, changes nothing for a workspace's export)
        with patch('shared.engineering_scope.ENGINEERING_SCOPE', deployment_scope):
            files, _payloads = _export(world)

        assert row_keys(_jsonl(files, 'engineering')) == row_keys(engineering_rows_of(WS))
        assert json.loads(files['manifest.json'])['engineering']['exported'] is True

    @pytest.mark.usefixtures('engineering')
    def test_leaves_out_the_runs_routing_rows_and_says_why(self, world, engineering):
        engineering['table'].put_item(Item={'pk': f'RUN_SCOPE#{RUN}', 'sk': 'META', 'scope': WS})
        engineering['table'].put_item(Item={'pk': 'RUN_SCOPES', 'sk': f'{WS}#RUN#{RUN}'})
        files, _payloads = _export(world)

        assert {row['pk'] for row in _jsonl(files, 'engineering')} <= {row['pk'] for row in engineering_rows_of(WS)}
        not_exported = json.loads(files['manifest.json'])['not_exported']
        assert {'engineering_setup_states', 'engineering_routing', 'engineering_kiro_key'} <= set(not_exported)
        assert 'engineering_connections' not in not_exported   # (W7d: in engineering_agents)

    def test_without_the_engineering_agents_the_export_holds_none(self, world):
        """No voc-engineering in this deployment (the job told no table and no bucket)."""
        files, _payloads = _export(world)

        manifest = json.loads(files['manifest.json'])
        assert manifest['engineering'] == {'exported': False, 'note': engineering_entities.NOT_DEPLOYED}
        assert manifest['entities']['engineering']['count'] == 0


def test_the_engineering_entities_come_after_every_earlier_one_and_the_settings_after_them():
    """Each appended after every earlier entity, so a running export's checkpoint never shifts onto another: the
    engineering ones (3g3-c), then the settings and the Radar (7.614.00); later ones (8.00.00) after the Radar."""
    from jobs.workspace_export import entities
    first = entities.ENTITIES.index('engineering')
    assert entities.ENTITIES[first:first + 5] == (*engineering_entities.ENTITIES, 'settings', 'radar') == (
        'engineering', 'engineering_agents', 'engineering_objects', 'settings', 'radar')


@pytest.mark.parametrize('old', [{'phase': 'engineering_objects', 'cursor': {'after': f'ws/{WS}/reports/weekly.md'}},
                                 {'phase': 'engineering_objects', 'cursor': {'after': 'ws/default/x'}},
                                 {'phase': 'engineering_objects', 'cursor': None, 'counts': {'engineering_objects': 1}},
                                 # (its listing done, handed over in the raw objects or later: the zip would hold the
                                 # listing and none of the bytes)
                                 {'phase': 'objects', 'counts': {'engineering_objects': 2}},
                                 {'phase': 'memory_counts', 'counts': {'engineering_objects': 2}}])
def test_a_part_3_checkpoint_at_or_past_the_objects_is_refused_by_name(old):
    """7.424.00 until 7.509.00 listed the objects as JSONL rows (a cursor ``after``, a count): never resumed into the
    copy, nor past it."""
    from shared.ws_repo import WorkspaceScope
    carried = {'run': {'generation': 1, **old}}
    with pytest.raises(handler.OldEngineeringCheckpoint, match='Start a new export'):
        handler.RunState.from_event(carried, WorkspaceScope(WS))


@pytest.mark.parametrize('phase', ['objects', 'memory_counts'])
def test_a_new_checkpoint_past_the_objects_resumes(phase):
    """This release's own checkpoint (it carries ``engineering_objects``) resumes past the phase, its count named."""
    from shared.ws_repo import WorkspaceScope
    carried = {'run': {'generation': 1, 'phase': phase, 'counts': {'engineering_objects': 2},
                       'engineering_objects': {'after': f'ws/{WS}/runs/{RUN}/report.md'}}}
    assert handler.RunState.from_event(carried, WorkspaceScope(WS)).phase == phase


@pytest.mark.parametrize('old', [{'phase': 'engineering_objects', 'cursor': None},
                                 {'phase': 'objects', 'counts': {'feedback': 3}}])
def test_a_part_3_checkpoint_that_listed_no_object_resumes(old):
    """A part-3 checkpoint that wrote none of the objects' listing (at the phase's start, its cursor None, or past it
    with no ``engineering_objects`` count) holds nothing the copy could double: it resumes (red when the guard refuses
    every part-3 checkpoint at or past the phase)."""
    from shared.ws_repo import WorkspaceScope
    carried = {'run': {'generation': 1, **old}}
    assert handler.RunState.from_event(carried, WorkspaceScope(WS)).phase == old['phase']


def _part_3_hand_over(world: World, phase: str, cursor: dict[str, Any] | None, objects: int) -> dict[str, Any]:
    """A queued export's first hand-over event, its run state as a release from 7.424.00 until 7.509.00 wrote it: at
    ``phase`` and ``cursor``, the objects' count ``objects``, and no ``engineering_objects`` checkpoint of its own."""
    from jobs.workspace_export.test.conftest import queue
    seed(world)
    assert handler.handle_event(queue(world), Budget(6))['status'] == 'continued'
    [(_, following)] = [call.args for call in world.invoke.call_args_list]
    old = {**following['run'], 'phase': phase, 'cursor': cursor,
           'counts': {**following['run']['counts'], 'engineering_objects': objects}}
    old.pop('engineering_objects')
    return {**following, 'run': old}


@pytest.mark.usefixtures('engineering')
def test_a_part_3_checkpoint_past_the_objects_fails_its_export_saying_so(world):
    from jobs.workspace_export.test.conftest import EXPORT_ID
    from jobs.workspace_export.test.test_handler import _row
    event = _part_3_hand_over(world, 'objects', None, 2)

    assert handler.handle_event(event, Budget()) == {'status': 'failed', 'export_id': EXPORT_ID}
    assert _row(world)['error'] == handler.OLD_ENGINEERING_CHECKPOINT


@pytest.mark.usefixtures('engineering')
def test_a_part_3_checkpoint_fails_its_export_saying_so_and_a_new_export_starts_clean(world):
    from jobs.workspace_export.test.conftest import EXPORT_ID
    from jobs.workspace_export.test.test_handler import _lock, _row
    event = _part_3_hand_over(world, 'engineering_objects', {'after': f'ws/{WS}/reports/weekly.md'}, 1)

    result = handler.handle_event(event, Budget())

    assert result == {'status': 'failed', 'export_id': EXPORT_ID}
    assert (_row(world)['status'], _row(world)['error']) == ('failed', handler.OLD_ENGINEERING_CHECKPOINT)
    assert 'released_at' in _lock(world)
    # A new export of the workspace runs from the start and copies the objects.
    world.invoke.reset_mock()
    files, _payloads = _export(world)
    assert sorted(name for name in files if name.startswith('engineering_objects/')) == sorted(
        f'engineering_objects/{key.removeprefix(f"ws/{WS}/")}' for key in _objects_of(WS))


@pytest.mark.parametrize('after', ['ws/default/runs/x.md', f'ws/{OTHER}/runs/x.md', 7])
def test_a_carried_objects_checkpoint_outside_the_workspace_fails_the_job_as_malformed(after):
    """3g3-c part 4: the engineering objects' own checkpoint (the run state's ``engineering_objects``)."""
    from shared.ws_repo import WorkspaceScope
    carried = {'run': {'generation': 1, 'phase': 'engineering_objects', 'engineering_objects': {'after': after}}}
    if not isinstance(after, str):
        # (a key that is not a string is left out, as objects.py ObjectsState reads the raw objects' own)
        assert handler.RunState.from_event(carried, WorkspaceScope(WS)).engineering_objects.after is None
        return
    with pytest.raises(ValueError, match='engineering'):
        handler.RunState.from_event(carried, WorkspaceScope(WS))


def test_the_objects_checkpoint_round_trips_through_a_hand_over():
    from shared.ws_repo import WorkspaceScope
    run = handler.RunState(phase='engineering_objects')
    run.engineering_objects.after = f'ws/{WS}/runs/{RUN}/report.md'
    run.engineering_objects.copied_bytes = 27

    again = handler.RunState.from_event({'run': json.loads(json.dumps(run.to_json()))}, WorkspaceScope(WS))

    assert again.engineering_objects == run.engineering_objects
