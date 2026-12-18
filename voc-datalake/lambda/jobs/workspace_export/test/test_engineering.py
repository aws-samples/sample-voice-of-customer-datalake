"""voc-workspace-export's engineering entities (docs/multi-workspace.md 3g3-c parts 3 and 4): the export of the one
workspace whose id is the engineering scope (shared/engineering_scope.py ``ENGINEERING_SCOPE``) carries its engineering
rows (voc-engineering, ``WS#{ws}#…``, each once and whole but its index keys) and, since part 4, its engineering
objects whole (voc-eng-workspace under ``ws/{ws}/``, as ``engineering_objects/…``); nothing of the literal
``default`` scope's or another workspace's. Any other workspace's export reads nothing there, and its manifest says
so."""
from __future__ import annotations

import json
from collections.abc import Iterator
from typing import Any, Final
from unittest.mock import patch

import boto3
import pytest

from jobs.workspace_export import engineering as engineering_entities
from jobs.workspace_export import handler
from jobs.workspace_export.test.conftest import OTHER, WS, Budget, World, seed
from jobs.workspace_export.test.test_handler import _jsonl, _unzip
from jobs.workspace_export.test.test_memory import _run
from shared.test.export_s3_double import ExportS3
from shared.test.moto_tables import create_pk_sk_table

ENGINEERING_TABLE: Final = 'test-engineering'
ENGINEERING_BUCKET: Final = 'test-eng-workspace'
RUN: Final = '01JD0000000000000000000001'
SCOPES: Final = ('default', WS, OTHER)


def _rows_of(scope: str) -> list[dict[str, Any]]:
    return [{'pk': pk, 'sk': sk, 'body': f'kept by {scope}'} for pk, sk in (
        (f'WS#{scope}#RUN#{RUN}', 'META'), (f'WS#{scope}#RUN#{RUN}', 'MSG#00000001'),
        (f'WS#{scope}#RUN#{RUN}', 'TASK#t1'), (f'WS#{scope}#RUNLIST#2026-11', f'2026-11-20T09:00:00#{RUN}'),
        (f'WS#{scope}#REPO#conn-1', 'KPACK#style'), (f'WS#{scope}#AMEM#PERSON#sub-ada', 'MEM#m1'),
        (f'WS#{scope}#SPEND#2026-11', 'TOTAL'))]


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
        for row in _rows_of(scope):
            table.put_item(Item={**row, **({'gsi1pk': f'WS#{scope}#RUNS_ACTIVE', 'gsi1sk': RUN}
                                           if row['sk'] == 'META' else {})})
        for key, body in _objects_of(scope).items():
            bucket.seed(key, body)
    with patch.object(handler, 'ENGINEERING_TABLE', ENGINEERING_TABLE), \
            patch.object(handler, 'ENGINEERING_WORKSPACE_BUCKET', ENGINEERING_BUCKET), \
            patch.object(handler, 'get_s3_client', return_value=_Buckets(world.s3, bucket)):
        yield {'table': table, 'bucket': bucket}


@pytest.fixture
def scope_is_ws() -> Iterator[None]:
    """The deployment with ``-c engineeringWorkspace=<WS>``: the engineering scope is the exported workspace's id."""
    with patch.object(engineering_entities, 'ENGINEERING_SCOPE', WS):
        yield


def _export(world: World, checks: int | None = None) -> tuple[dict[str, bytes], list[dict[str, Any]]]:
    seed(world)
    payloads = _run(world, checks)
    return _unzip(world), payloads


@pytest.mark.usefixtures('engineering', 'scope_is_ws')
class TestTheEngineeringScopesExport:
    def test_carries_every_engineering_row_of_the_workspace_once(self, world):
        files, _payloads = _export(world)

        rows = _jsonl(files, 'engineering')
        assert sorted((row['pk'], row['sk']) for row in rows) == sorted(
            (row['pk'], row['sk']) for row in _rows_of(WS))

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
                   # jscpd:ignore-start — the engineering scope (7.424.00) restates these lines beside their twin, kept per file
                   for payload in payloads)
        rows = _jsonl(files, 'engineering')
        assert sorted((row['pk'], row['sk']) for row in rows) == sorted(
            (row['pk'], row['sk']) for row in _rows_of(WS))
        assert json.loads(files['manifest.json'])['entities']['engineering']['count'] == len(_rows_of(WS))
                   # jscpd:ignore-end of the engineering scope's restated lines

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


class TestAnyOtherWorkspacesExport:
    @pytest.mark.usefixtures('engineering')
    def test_reads_nothing_engineering_without_the_setting(self, world):
        files, _payloads = _export(world)

        assert (_jsonl(files, 'engineering'), _jsonl(files, 'engineering_objects')) == ([], [])

    def test_another_workspaces_export_sends_no_call_there(self, world, engineering):
        scans: list[Any] = []
        with patch.object(engineering_entities, 'ENGINEERING_SCOPE', OTHER), \
                patch.object(handler.WorkspaceTable, 'scan', autospec=True,
                             side_effect=lambda *_args, **kwargs: scans.append(kwargs) or {'Items': []}):
            files, _payloads = _export(world)

        assert scans == []
        assert engineering['bucket'].calls == []
        assert json.loads(files['manifest.json'])['engineering'] == {
            'exported': False, 'note': engineering_entities.NOT_THE_SCOPE}

    @pytest.mark.usefixtures('scope_is_ws')
    def test_without_the_engineering_agents_the_scopes_export_holds_none(self, world):
        """No voc-engineering in this deployment (the job told no table and no bucket)."""
        files, _payloads = _export(world)

        manifest = json.loads(files['manifest.json'])
        assert manifest['engineering'] == {'exported': False, 'note': engineering_entities.NOT_DEPLOYED}
        assert manifest['entities']['engineering']['count'] == 0


def test_the_engineering_entities_come_after_every_earlier_one_and_the_settings_after_them():
    """Each appended after every earlier entity, so a running export's checkpoint never shifts onto another: the
    engineering ones (3g3-c), then the settings and the Radar (7.614.00)."""
    from jobs.workspace_export import entities
    assert (entities.ENTITIES[-4:-2], entities.ENTITIES[-2:]) == (
        engineering_entities.ENTITIES, ('settings', 'radar')) == (('engineering', 'engineering_objects'),
                                                                  ('settings', 'radar'))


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


@pytest.mark.usefixtures('engineering', 'scope_is_ws')
def test_a_part_3_checkpoint_past_the_objects_fails_its_export_saying_so(world):
    from jobs.workspace_export.test.conftest import EXPORT_ID
    from jobs.workspace_export.test.test_handler import _row
    event = _part_3_hand_over(world, 'objects', None, 2)

    assert handler.handle_event(event, Budget()) == {'status': 'failed', 'export_id': EXPORT_ID}
    assert _row(world)['error'] == handler.OLD_ENGINEERING_CHECKPOINT


@pytest.mark.usefixtures('engineering', 'scope_is_ws')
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
