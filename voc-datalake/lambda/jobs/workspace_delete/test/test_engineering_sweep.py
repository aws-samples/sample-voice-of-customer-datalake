"""voc-workspace-delete's ``engineering`` sweep (docs/multi-workspace.md 3g3-c part 3): the hard delete of the one
workspace whose id is the engineering scope (shared/engineering_scope.py ``ENGINEERING_SCOPE``, default's id once
``ENGINEERING_WORKSPACE`` names it) takes its engineering rows (voc-engineering, ``WS#{ws}#…``) and objects
(voc-eng-workspace, every version and delete marker under ``ws/{ws}/``), and nothing else: the literal ``default``
scope's rows and objects that M2 leaves, another workspace's, and a key that only starts like the workspace's all stay.
The delete of any other workspace reads and deletes nothing there. The keys-only Scan resumes from its cursor across
hand-overs, and a key outside the workspace is refused before anything is deleted."""
from __future__ import annotations

import json
from collections.abc import Iterator
from dataclasses import replace
from typing import Any, Final
from unittest.mock import MagicMock, call, patch

import boto3
import pytest

from jobs.workspace_delete import handler, sweeps
from jobs.workspace_delete.test.conftest import (
    OTHER,
    WS,
    Budget,
    World,
    request_job,
    run_to_the_end,
    seed_deployment,
    seed_workspace,
    snapshot,
)
from shared import workspace_deletes
from shared.test.moto_tables import create_pk_sk_table
from shared.ws_repo import OutOfScopeError, WorkspaceScope, WorkspaceTable

ENGINEERING_TABLE: Final = 'test-engineering'
ENGINEERING_BUCKET: Final = 'test-eng-workspace'
RUN: Final = '01JD0000000000000000000001'
#: The scopes the engineering module ever wrote under: the literal ``default`` (until M2's cleanup) and two
#: workspaces' ids (``OTHER``'s rows stand for any key of another id: none is ever written, c1's 409).
SCOPES: Final = ('default', WS, OTHER)
#: A key that only starts like the deleted workspace's partitions (no ``#`` after its id): never its.
NEAR_MISS: Final = {'pk': f'WS#{WS}', 'sk': 'META', 'body': 'not a partition of the workspace'}


def _rows_of(scope: str) -> list[dict[str, Any]]:
    """A row of each kind the engineering module keeps under ``scope`` (core-stack.ts' layout of voc-engineering)."""
    # jscpd:ignore-start — the engineering scope (7.424.00) restates these lines beside their twin, kept per file
    return [{'pk': pk, 'sk': sk, 'body': f'kept by {scope}'} for pk, sk in (
        (f'WS#{scope}#RUN#{RUN}', 'META'), (f'WS#{scope}#RUN#{RUN}', 'MSG#00000001'),
        (f'WS#{scope}#RUN#{RUN}', 'TASK#t1'), (f'WS#{scope}#RUNLIST#2026-11', f'2026-11-20T09:00:00#{RUN}'),
        (f'WS#{scope}#REPO#conn-1', 'KPACK#style'), (f'WS#{scope}#AMEM#PERSON#sub-ada', 'MEM#m1'),
        (f'WS#{scope}#SPEND#2026-11', 'TOTAL'))]


def _objects_of(scope: str) -> tuple[str, str]:
    # jscpd:ignore-end of the engineering scope's restated lines
    return f'ws/{scope}/runs/{RUN}/report.md', f'ws/{scope}/reports/weekly.md'


@pytest.fixture
def engineering(world: World) -> Iterator[Any]:
    """voc-engineering and the versioned voc-eng-workspace in the conftest's moto, the job told both (the engineering
    agents on), each holding every scope's rows and objects; voc-engineering's table."""
    table = create_pk_sk_table(ENGINEERING_TABLE, boto3.resource('dynamodb', region_name='us-east-1'))
    world.s3.create_bucket(Bucket=ENGINEERING_BUCKET)
    world.s3.put_bucket_versioning(Bucket=ENGINEERING_BUCKET, VersioningConfiguration={'Status': 'Enabled'})
    for scope in SCOPES:
        for row in _rows_of(scope):
            table.put_item(Item=row)
        report, weekly = _objects_of(scope)
        for body in (b'first', b'second'):
            world.s3.put_object(Bucket=ENGINEERING_BUCKET, Key=report, Body=body)
        world.s3.put_object(Bucket=ENGINEERING_BUCKET, Key=weekly, Body=b'week')
        world.s3.delete_object(Bucket=ENGINEERING_BUCKET, Key=weekly)  # a delete marker
    table.put_item(Item=NEAR_MISS)
    with patch.object(handler, 'ENGINEERING_TABLE', ENGINEERING_TABLE), \
            patch.object(handler, 'ENGINEERING_WORKSPACE_BUCKET', ENGINEERING_BUCKET):
        yield table


@pytest.fixture
def scope_is_ws() -> Iterator[None]:
    """The deployment with ``-c engineeringWorkspace=<WS>``: the engineering scope is ``WS``'s id, and the sweep runs
    as it will once 3g3-c part 4 lifts the refusal of that workspace's delete (shared/workspace_deletes.py
    ``ENGINEERING_SCOPE_DELETE_REFUSED``; ``TestTheScopesDeleteIsRefusedUntilPart4`` keeps it on)."""
    with patch.object(sweeps, 'ENGINEERING_SCOPE', WS), patch.object(workspace_deletes, 'ENGINEERING_SCOPE', WS), \
            patch.object(workspace_deletes, 'ENGINEERING_SCOPE_DELETE_REFUSED', False):
        yield


@pytest.fixture
def scope_is_ws_refused() -> Iterator[None]:
    """``-c engineeringWorkspace=<WS>`` as deployed in 3g3-c part 3: the refusal of ``WS``'s delete on."""
    with patch.object(sweeps, 'ENGINEERING_SCOPE', WS), patch.object(workspace_deletes, 'ENGINEERING_SCOPE', WS):
        yield


def _rows(table: Any) -> list[dict[str, Any]]:
    scanned, kwargs = [], {}
    while True:
        page = table.scan(**kwargs)
        scanned.extend(page['Items'])
        if 'LastEvaluatedKey' not in page:
            return sorted(scanned, key=lambda row: (row['pk'], row['sk']))
        kwargs['ExclusiveStartKey'] = page['LastEvaluatedKey']


def _versions(world: World) -> list[tuple[str, str]]:
    listed = world.s3.list_object_versions(Bucket=ENGINEERING_BUCKET)
    return sorted((entry['Key'], entry['VersionId']) for part in ('Versions', 'DeleteMarkers')
                  for entry in listed.get(part) or [])


def _delete(world: World, ws: str = WS, **options: Any) -> list[dict[str, Any]]:
    seed_workspace(world, ws, status='deleting')
    seed_workspace(world, OTHER if ws == WS else WS, status='active')
    seed_deployment(world)
    return run_to_the_end(world, request_job(world, ws), **options)


def _job(world: World, ws: str = WS) -> dict[str, Any]:
    return world.workspaces.get_item(Key={'pk': 'WSDELETE', 'sk': ws})['Item']


@pytest.mark.usefixtures('scope_is_ws')
class TestTheEngineeringScopesDelete:
    def test_takes_every_engineering_row_of_the_workspace(self, world, engineering):
        outcomes = _delete(world)

        assert outcomes[-1] == {'status': 'completed', 'workspace_id': WS}
        assert [row for row in _rows(engineering) if row['pk'].startswith(f'WS#{WS}#')] == []

    @pytest.mark.usefixtures('engineering')
    def test_takes_every_version_and_delete_marker_of_its_engineering_objects(self, world):
        _delete(world)

        assert [key for key, _version in _versions(world) if key.startswith(f'ws/{WS}/')] == []

    def test_leaves_defaults_another_workspaces_and_a_near_miss_row_as_they_were(self, world, engineering):
        before = [row for row in _rows(engineering) if not row['pk'].startswith(f'WS#{WS}#')]

        _delete(world)

        assert _rows(engineering) == before
        assert NEAR_MISS in before

    @pytest.mark.usefixtures('engineering')
    def test_leaves_defaults_and_another_workspaces_objects_as_they_were(self, world):
        before = [version for version in _versions(world) if not version[0].startswith(f'ws/{WS}/')]

        _delete(world)

        assert _versions(world) == before
        assert {key.split('/')[1] for key, _version in before} == {'default', OTHER}

    @pytest.mark.usefixtures('engineering')
    def test_counts_what_it_deleted(self, world):
        _delete(world)

        counts = _job(world)['counts']
        # Seven rows, and each scope's three object versions and one delete marker.
        assert (counts['engineering_rows'], counts['engineering_objects']) == (len(_rows_of(WS)), 4)
        assert counts['engineering'] == len(_rows_of(WS)) + 4

    def test_resumes_its_scan_from_its_cursor_across_hand_overs(self, world, engineering):
        seed_workspace(world, WS, status='deleting')
        seed_deployment(world)
        event, checkpoints = request_job(world), []
        with patch.object(sweeps, 'ENGINEERING_SCAN_LIMIT', 2):
            for _ in range(600):
                world.invoke.reset_mock()
                handler.handle_event(event, Budget(3))
                if not world.invoke.called:
                    break
                event = world.invoke.call_args.args[1]
                checkpoints.append(_job(world)['checkpoint'])

        assert _job(world)['status'] == 'completed'
        assert any(run['phase'] == 'engineering' and (run['cursor'] or {}).get('start') is not None
                   for run in checkpoints)
        assert [row for row in _rows(engineering) if row['pk'].startswith(f'WS#{WS}#')] == []
        assert len([row for row in _rows(engineering) if not row['pk'].startswith(f'WS#{WS}#')]) == (
            2 * len(_rows_of(WS)) + 1)


def _run_of(world: World, ws: str = WS) -> handler.DeleteRun:
    """One invocation's run of ``ws``'s delete, past its fence (its views of every table and bucket)."""
    seed_workspace(world, ws, status='deleting')
    request_job(world, ws)
    row = _job(world, ws)
    return handler.DeleteRun(WorkspaceScope(ws), row, handler.RunState(), Budget())


@pytest.mark.usefixtures('scope_is_ws')
class TestAKeyOutsideTheWorkspace:
    def test_a_row_outside_its_partitions_is_refused_before_any_delete(self, world, engineering):
        delete, before = _run_of(world), _rows(engineering)
        foreign = sweeps.Batch([{'pk': f'WS#{WS}#RUN#{RUN}', 'sk': 'META', 'stage': 'rows'},
                                {'pk': f'WS#default#RUN#{RUN}', 'sk': 'META', 'stage': 'rows'}], None)

        with pytest.raises(OutOfScopeError):
            sweeps.delete_engineering(delete.ctx, foreign)

        assert _rows(engineering) == before

    @pytest.mark.usefixtures('engineering')
    def test_the_near_miss_key_is_refused_too(self, world):
        delete = _run_of(world)

        with pytest.raises(OutOfScopeError):
            sweeps.delete_engineering(delete.ctx, sweeps.Batch([{**NEAR_MISS, 'stage': 'rows'}], None))

    @pytest.mark.usefixtures('engineering')
    def test_an_object_outside_its_folder_is_refused_before_any_delete(self, world):
        delete, before = _run_of(world), _versions(world)
        [(key, version)] = [entry for entry in before if entry[0] == _objects_of('default')[0]][:1]

        with pytest.raises(OutOfScopeError):
            sweeps.delete_engineering(delete.ctx, sweeps.Batch(
                [{'key': key, 'version_id': version, 'stage': 'objects'}], {'stage': 'objects', 'objects': {}}))

        assert _versions(world) == before

    @pytest.mark.usefixtures('engineering')
    def test_a_scanned_row_outside_the_workspace_never_reaches_the_delete(self, world):
        """The layer's Scan answers the workspace's rows only (shared/ws_repo.py ``WorkspaceTable.scan``): one the
        table hands back outside it refuses the page."""
        backing = MagicMock()
        backing.scan.return_value = {'Items': [{'pk': f'WS#default#RUN#{RUN}', 'sk': 'META'}]}
        ctx = replace(_run_of(world).ctx, engineering=WorkspaceTable(WorkspaceScope(WS), backing))

        with pytest.raises(OutOfScopeError):
            sweeps.engineering_key_page(ctx, None)

        assert backing.scan.call_count == 1
        assert backing.method_calls == [call.scan(**backing.scan.call_args.kwargs)]


@pytest.fixture
def recorded(world: World) -> Iterator[list[str]]:
    """Each call naming voc-engineering or voc-eng-workspace, by operation (botocore's before-call events)."""
    calls: list[str] = []

    def record(model: Any, params: dict[str, Any], **_kwargs: Any) -> None:
        body = params.get('body') or b''
        text = body.decode() if isinstance(body, bytes) else str(body)
        if ENGINEERING_TABLE in text or ENGINEERING_BUCKET in json.dumps(params.get('url', ''), default=str):
            calls.append(model.name)

    clients = [handler.get_dynamodb_resource().meta.client, world.s3]
    for client in clients:
        client.meta.events.register('before-call', record)
    try:
        yield calls
    finally:
        for client in clients:
            client.meta.events.unregister('before-call', record)


class TestAnyOtherWorkspacesDelete:
    @pytest.mark.usefixtures('scope_is_ws', 'engineering')
    def test_the_recorder_sees_the_scopes_own_delete_scan_and_batch_write(self, world, recorded):
        """The positive control of the tests below: the recorder does see the engineering calls when they are made."""
        recorded.clear()

        _delete(world)

        assert {'Scan', 'BatchWriteItem'} <= set(recorded)

    @pytest.mark.usefixtures('scope_is_ws')
    def test_another_workspaces_delete_reads_and_deletes_nothing_engineering(self, world, engineering, recorded):
        rows, versions = _rows(engineering), _versions(world)
        recorded.clear()  # this test's own reads of the bucket are not the job's

        outcomes = _delete(world, OTHER)

        assert outcomes[-1] == {'status': 'completed', 'workspace_id': OTHER}
        assert list(recorded) == []
        assert (_rows(engineering), _versions(world)) == (rows, versions)

    @pytest.mark.usefixtures('scope_is_ws', 'engineering')
    def test_another_workspaces_delete_counts_its_engineering_sweep_as_none(self, world):
        _delete(world, OTHER)

        counts = _job(world, OTHER)['counts']
        assert counts['engineering_not_its_scope'] == 1
        assert 'engineering_rows' not in counts

    def test_without_the_setting_no_workspaces_delete_reaches_the_engineering_rows(self, world, engineering, recorded):
        """The scope ``default`` (no ``ENGINEERING_WORKSPACE``): no workspace id is ``default``, so no delete reads
        or deletes anything engineering."""
        rows, versions = _rows(engineering), _versions(world)
        recorded.clear()  # this test's own reads of the bucket are not the job's

        _delete(world)

        assert sweeps.ENGINEERING_SCOPE == 'default'
        assert recorded == []
        assert (_rows(engineering), _versions(world)) == (rows, versions)

    @pytest.mark.usefixtures('scope_is_ws')
    def test_without_the_engineering_agents_the_scopes_delete_reads_nothing_and_says_so(self, world):
        """No voc-engineering in this deployment (the job told no table and no bucket): nothing to delete, counted."""
        _delete(world)

        counts = _job(world)['counts']
        assert counts['engineering_not_deployed'] == 1
        assert _job(world)['status'] == 'completed'


@pytest.mark.usefixtures('scope_is_ws_refused')
class TestTheScopesDeleteIsRefusedUntilPart4:
    """3g3-c part 3: the engineering scope's own workspace's delete fails before any sweep (its export cannot yet carry,
    nor its delete take, all of its engineering data); another workspace's delete runs."""

    def test_the_scopes_delete_fails_before_anything_is_deleted(self, world, engineering, recorded):
        seed_workspace(world, WS, status='deleting')
        seed_workspace(world, OTHER, status='active')
        seed_deployment(world)
        event = request_job(world, WS)
        before = snapshot(world), _rows(engineering), _versions(world)
        recorded.clear()

        outcomes = run_to_the_end(world, event)

        assert outcomes == [{'status': 'failed', 'workspace_id': WS}]
        job = _job(world)
        assert (job['status'], job['phase'], job['error']) == (
            'failed', 'fence', workspace_deletes.ENGINEERING_SCOPE_NOT_YET)
        assert recorded == []
        after = snapshot(world), _rows(engineering), _versions(world)
        # Only the job row moved (waiting -> failed): every other row, object and parameter as it was.
        assert _without_job(after[0]) == _without_job(before[0])
        assert after[1:] == before[1:]

    @pytest.mark.usefixtures('engineering')
    def test_another_workspaces_delete_is_not_refused(self, world):
        outcomes = _delete(world, OTHER)

        assert outcomes[-1] == {'status': 'completed', 'workspace_id': OTHER}

    def test_the_refusal_names_why(self):
        assert workspace_deletes.engineering_scope_refused(WS)
        assert not workspace_deletes.engineering_scope_refused(OTHER)
        with pytest.raises(workspace_deletes.ConflictError, match=r'cannot be fully exported and deleted yet'):
            workspace_deletes.refuse_engineering_scope(WS)


def test_without_the_setting_no_workspaces_delete_is_refused():
    """The scope ``default`` (no ``ENGINEERING_WORKSPACE``): no workspace id is ``default``."""
    assert workspace_deletes.ENGINEERING_SCOPE == 'default'
    assert not workspace_deletes.engineering_scope_refused(WS)
    assert not workspace_deletes.engineering_scope_refused(OTHER)


def _without_job(rows: dict[str, list]) -> dict[str, list]:
    """``snapshot``'s rows without the delete's job row (the one the refusal fails)."""
    return {name: [row for row in listed if not (isinstance(row, dict) and row.get('pk') == 'WSDELETE')]
            for name, listed in rows.items()}


@pytest.mark.usefixtures('scope_is_ws', 'engineering')
class TestTheVerifyPass:
    def test_it_counts_an_engineering_row_left(self, world):
        delete = _run_of(world)

        found, following = handler.engineering_left(delete, None)

        assert following is not None
        while following is not None:
            more, following = handler.engineering_left(delete, following)
            found += more
        assert found == len(_rows_of(WS)) + 4

    def test_it_reads_nothing_for_another_workspace(self, world, recorded):
        delete = _run_of(world, OTHER)

        assert handler.engineering_left(delete, None) == (0, None)
        assert recorded == []
