"""voc-workspace-delete's ``engineering`` sweep (docs/multi-workspace.md 3g3-c parts 3 and 4): the hard delete of the
one workspace whose id is the engineering scope (shared/engineering_scope.py ``ENGINEERING_SCOPE``, default's id once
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

from jobs.test.engineering_scope_fixtures import ENGINEERING_BUCKET, ENGINEERING_TABLE, RUN, engineering_rows_of
from jobs.workspace_delete import handler, sweeps
from jobs.workspace_delete.test.conftest import (
    OTHER,
    WS,
    Budget,
    World,
    job_row,
    object_versions,
    request_job,
    run_to_the_end,
    scanned_rows,
    seed_deployment,
    seed_requested_delete,
    seed_workspace,
)
from shared import workspace_deletes
from shared.test.moto_tables import create_pk_sk_table
from shared.ws_repo import OutOfScopeError, WorkspaceScope, WorkspaceTable

#: The scopes the engineering module ever wrote under: the literal ``default`` (until M2's cleanup) and two
#: workspaces' ids (``OTHER``'s rows stand for any key of another id: none is ever written, c1's 409).
SCOPES: Final = ('default', WS, OTHER)
#: A key that only starts like the deleted workspace's partitions (no ``#`` after its id): never its.
NEAR_MISS: Final = {'pk': f'WS#{WS}', 'sk': 'META', 'body': 'not a partition of the workspace'}


def _objects_of(scope: str) -> tuple[str, str]:
    return f'ws/{scope}/runs/{RUN}/report.md', f'ws/{scope}/reports/weekly.md'


@pytest.fixture
def engineering(world: World) -> Iterator[Any]:
    """voc-engineering and the versioned voc-eng-workspace in the conftest's moto, the job told both (the engineering
    agents on), each holding every scope's rows and objects; voc-engineering's table."""
    table = create_pk_sk_table(ENGINEERING_TABLE, boto3.resource('dynamodb', region_name='us-east-1'))
    world.s3.create_bucket(Bucket=ENGINEERING_BUCKET)
    world.s3.put_bucket_versioning(Bucket=ENGINEERING_BUCKET, VersioningConfiguration={'Status': 'Enabled'})
    for scope in SCOPES:
        for row in engineering_rows_of(scope):
            table.put_item(Item=row)
        report, weekly = _objects_of(scope)
        for body in (b'first', b'second'):
            world.s3.put_object(Bucket=ENGINEERING_BUCKET, Key=report, Body=body)
        world.s3.put_object(Bucket=ENGINEERING_BUCKET, Key=weekly, Body=b'week')
        world.s3.delete_object(Bucket=ENGINEERING_BUCKET, Key=weekly)  # a delete marker
    table.put_item(Item=NEAR_MISS)
    with patch.object(handler, 'ENGINEERING_TABLE', ENGINEERING_TABLE), \
            patch.object(handler, 'ENGINEERING_WORKSPACE_BUCKET', ENGINEERING_BUCKET), \
            patch.object(handler, 'ENGINEERING_PARAMETER_PREFIX', PARAMETER_PREFIX), \
            patch.object(handler, 'ENGINEERING_TOKEN_PARAMETER_PREFIX', TOKEN_PREFIX):
        yield table


#: The engineering parameters' two paths, as the stack names them on an unprefixed deployment (engineering-broker.ts).
PARAMETER_PREFIX: Final = '/voc/engineering/'
TOKEN_PREFIX: Final = '/voc/engineering-token/'


@pytest.fixture
def scope_is_ws() -> None:
    """Since 8.00.00 (W4) every workspace's engineering data is its own delete's (no setting): kept as a fixture so
    the cases read as before."""


def _rows(table: Any) -> list[dict[str, Any]]:
    return sorted(scanned_rows(table), key=lambda row: (row['pk'], row['sk']))


def _versions(world: World) -> list[tuple[str, str]]:
    return object_versions(world, ENGINEERING_BUCKET)


def _delete(world: World, ws: str = WS, **options: Any) -> list[dict[str, Any]]:
    return run_to_the_end(world, seed_requested_delete(world, ws), **options)


def _left_after_the_delete(world: World, engineering: Any) -> list[dict[str, Any]]:
    """``WS``'s delete run to its end (it completes): the engineering rows of ``WS`` it left."""
    outcomes = _delete(world)
    assert outcomes[-1] == {'status': 'completed', 'workspace_id': WS}
    return [row for row in _rows(engineering) if row['pk'].startswith(f'WS#{WS}#')]


def _checkpoints_to_the_end(world: World, event: dict[str, Any], checks: int, limit: int) -> list[dict[str, Any]]:
    """Invoke ``WS``'s job with ``checks`` clock checks an invocation, then every hand-over it invokes, until it stops
    (at most ``limit`` invocations); the job row's checkpoint after each hand-over, in order."""
    checkpoints: list[dict[str, Any]] = []
    for _ in range(limit):
        world.invoke.reset_mock()
        handler.handle_event(event, Budget(checks))
        if not world.invoke.called:
            return checkpoints
        event = world.invoke.call_args.args[1]
        checkpoints.append(job_row(world)['checkpoint'])
    return checkpoints


@pytest.mark.usefixtures('scope_is_ws')
class TestTheEngineeringScopesDelete:
    def test_takes_every_engineering_row_of_the_workspace(self, world, engineering):
        outcomes = _delete(world)

        assert outcomes[-1] == {'status': 'completed', 'workspace_id': WS}
        assert [row for row in _rows(engineering) if row['pk'].startswith(f'WS#{WS}#')] == []

    def test_keeps_its_host_writes_audit_rows_for_good_and_still_completes(self, world, engineering):
        # (8.00.00, the owner's decision #9: engineering/connectors/records.py hostwrite_pk; the audit-row guard denies
        # this role their delete, so a batch holding one would be refused whole: the sweep and its check leave them)
        audit = {'pk': f'WS#{WS}#AUDIT#hostwrite#WRITES#{RUN}', 'sk': 'HOSTWRITE#1700000000250#push_bundle#00000000',
                 'op': 'push_bundle', 'at': 1_700_000_000, 'actor': '{"role": "committer"}', 'target': '{}'}
        engineering.put_item(Item=audit)

        assert _left_after_the_delete(world, engineering) == [audit]
        assert 'engineering_audit' in handler.KEPT

    def test_keeps_its_runs_history_rows_for_good(self, world, engineering):
        # (8.00.00, stream A5: engineering/run_history.py history_pk) a run's history rows are audit rows; the person's
        # typed note beside them is a row of the run's own partition, taken with it
        history = {'pk': f'WS#{WS}#AUDIT#engineering#run#{RUN}', 'sk': 'RUNLOG#2026-11-21T09:00:00Z#signal#00aa11bb',
                   'kind': 'signal', 'signal': 'pause', 'actor': 'admin-sub', 'at': '2026-11-21T09:00:00Z',
                   'note_sk': 'NOTE#RUNLOG#2026-11-21T09:00:00Z#signal#00aa11bb'}
        note = {'pk': f'WS#{WS}#RUN#{RUN}', 'sk': history['note_sk'], 'note': 'Holding for the review'}
        for item in (history, note):
            engineering.put_item(Item=item)

        assert _left_after_the_delete(world, engineering) == [history]
        assert 'AUDIT#engineering#run#' in handler.KEPT['engineering_audit']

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

        counts = job_row(world)['counts']
        # Seven rows, and each scope's three object versions and one delete marker.
        assert (counts['engineering_rows'], counts['engineering_objects']) == (len(engineering_rows_of(WS)), 4)
        assert counts['engineering'] == len(engineering_rows_of(WS)) + 4

    def test_resumes_its_scan_from_its_cursor_across_hand_overs(self, world, engineering):
        seed_workspace(world, WS, status='deleting')
        seed_deployment(world)
        event = request_job(world)
        with patch.object(sweeps, 'ENGINEERING_SCAN_LIMIT', 2):
            checkpoints = _checkpoints_to_the_end(world, event, checks=3, limit=600)

        assert job_row(world)['status'] == 'completed'
        assert any(run['phase'] == 'engineering' and (run['cursor'] or {}).get('start') is not None
                   for run in checkpoints)
        assert [row for row in _rows(engineering) if row['pk'].startswith(f'WS#{WS}#')] == []
        assert len([row for row in _rows(engineering) if not row['pk'].startswith(f'WS#{WS}#')]) == (
            2 * len(engineering_rows_of(WS)) + 1)


def _run_of(world: World, ws: str = WS) -> handler.DeleteRun:
    """One invocation's run of ``ws``'s delete, past its fence (its views of every table and bucket)."""
    seed_workspace(world, ws, status='deleting')
    request_job(world, ws)
    row = job_row(world, ws)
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
    def test_another_workspaces_delete_deletes_none_of_ws_engineering_rows(self, world, engineering):
        """(8.00.00, W4) Another workspace's delete sweeps its own engineering keys only: WS's rows and objects stay
        as they were (D8)."""
        def not_others(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
            return [row for row in rows if not str(row.get('pk', '')).startswith(f'WS#{OTHER}#')]

        rows, versions = not_others(_rows(engineering)), _versions(world)

        outcomes = _delete(world, OTHER)

        assert outcomes[-1] == {'status': 'completed', 'workspace_id': OTHER}
        assert (not_others(_rows(engineering)), [row for row in _rows(engineering) if row not in not_others(
            _rows(engineering))]) == (rows, [])
        assert [key for key in _versions(world) if f'ws/{OTHER}/' not in key[0]] == [
            key for key in versions if f'ws/{OTHER}/' not in key[0]]
        assert 'engineering_not_its_scope' not in job_row(world, OTHER)['counts']

    @pytest.mark.usefixtures('scope_is_ws')
    def test_without_the_engineering_agents_the_scopes_delete_reads_nothing_and_says_so(self, world):
        """No voc-engineering in this deployment (the job told no table and no bucket): nothing to delete, counted."""
        _delete(world)

        counts = job_row(world)['counts']
        assert counts['engineering_not_deployed'] == 1
        assert job_row(world)['status'] == 'completed'


class TestTheRefusalIsLifted:
    """3g3-c part 4: the engineering scope's own workspace's delete is no longer refused (part 3's
    ``ENGINEERING_SCOPE_NOT_YET``): it runs every sweep and completes, as any other workspace's does."""

    @pytest.mark.usefixtures('scope_is_ws', 'engineering')
    def test_the_scopes_delete_runs_past_its_fence_and_completes(self, world):
        outcomes = _delete(world)

        assert outcomes[-1] == {'status': 'completed', 'workspace_id': WS}
        job = job_row(world)
        assert (job['status'], job['phase']) == ('completed', 'complete')
        assert 'error' not in job

    def test_the_refusal_is_gone(self):
        for name in ('ENGINEERING_SCOPE_DELETE_REFUSED', 'ENGINEERING_SCOPE_NOT_YET', 'engineering_scope_refused',
                     'refuse_engineering_scope'):
            assert not hasattr(workspace_deletes, name), name


@pytest.mark.usefixtures('scope_is_ws', 'engineering')
class TestTheVerifyPass:
    def test_it_counts_an_engineering_row_left(self, world):
        delete = _run_of(world)

        found, following = handler.engineering_left(delete, None)

        assert following is not None
        while following is not None:
            more, following = handler.engineering_left(delete, following)
            found += more
        assert found == len(engineering_rows_of(WS)) + 4

    def test_it_counts_another_workspaces_own_rows_left(self, world):
        """(8.00.00, W4) The verify pass of another workspace counts its own engineering rows (none of WS's)."""
        delete = _run_of(world, OTHER)

        assert handler.engineering_left(delete, None)[0] > 0


