"""voc-workspace-export's engineering entities (docs/multi-workspace.md 3g3-c part 3): the export of the one workspace
whose id is the engineering scope (shared/engineering_scope.py ``ENGINEERING_SCOPE``) carries its engineering rows
(voc-engineering, ``WS#{ws}#…``, each once and whole but its index keys) and lists its engineering objects
(voc-eng-workspace under ``ws/{ws}/``, each with its size); nothing of the literal ``default`` scope's or another
workspace's. Any other workspace's export reads nothing there, and its manifest says so."""
from __future__ import annotations

import json
from collections.abc import Iterator
from typing import Any, Final
from unittest.mock import patch

import boto3
import pytest

from jobs.workspace_export import engineering as engineering_entities
from jobs.workspace_export import handler
from jobs.workspace_export.test.conftest import OTHER, WS, World, seed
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

    def test_lists_its_engineering_objects_with_their_sizes(self, world):
        files, _payloads = _export(world)

        listed = _jsonl(files, 'engineering_objects')
        assert sorted(listed, key=lambda entry: entry['key']) == sorted(
            ({'key': key.removeprefix(f'ws/{WS}/'), 'size': len(body)} for key, body in _objects_of(WS).items()),
            key=lambda entry: entry['key'])

    def test_its_manifest_says_the_engineering_data_is_in_it(self, world):
        files, _payloads = _export(world)

        manifest = json.loads(files['manifest.json'])
        assert manifest['engineering']['exported'] is True
        assert manifest['engineering']['note'] == engineering_entities.NOTE
        assert manifest['entities']['engineering_objects']['count'] == len(_objects_of(WS))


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


def test_the_engineering_entities_come_last():
    """Appended after every earlier entity, so a running export's checkpoint never shifts onto another."""
    from jobs.workspace_export import entities
    assert entities.ENTITIES[-2:] == engineering_entities.ENTITIES == ('engineering', 'engineering_objects')


def test_a_carried_object_cursor_outside_the_workspace_fails_the_job_as_malformed():
    from shared.ws_repo import WorkspaceScope
    carried = {'run': {'generation': 1, 'phase': 'engineering_objects', 'cursor': {'after': 'ws/default/x'}}}
    with pytest.raises(ValueError, match='engineering'):
        handler.RunState.from_event(carried, WorkspaceScope(WS))
