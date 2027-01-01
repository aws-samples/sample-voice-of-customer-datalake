"""voc-workspace-delete's ``engineering_agents`` sweep (docs/multi-workspace.md 3g3-c part 4): the hard delete of the
engineering scope's own workspace (default's id) also takes the voc-agents families the engineering module keys by
that id outside ``WS#{ws}#`` (``CONNECTIONS#{ws}`` with its connections, audit, Apps and issues rows, each connection's
``CONNECTIONS#{ws}#CI#<id>``, ``CONNECTIONS#{ws}#SETUP``, ``ISSUE_RUN#{ws}``, ``ISSUE_TRIAGE#{ws}``), by Query of those
exact partitions, and first the SSM credentials their rows name. The ``default`` originals M2 leaves, another
workspace's families and every other parameter stay; another workspace's delete reaches none of it."""
from __future__ import annotations

import json
import re
from collections.abc import Iterator
from dataclasses import replace
from pathlib import Path
from typing import Any, Final
from unittest.mock import patch

import pytest
from botocore.exceptions import ClientError

from jobs.workspace_delete import handler, sweeps
from jobs.workspace_delete.test import test_engineering_sweep as base
from jobs.workspace_delete.test.conftest import (
    OTHER,
    WS,
    World,
    job_row,
    request_job,
    seed_deployment,
    seed_workspace,
)
from shared.engineering_agents_partitions import connections_audit_pk
from shared.engineering_scope import DEFAULT_ENGINEERING_SCOPE, use_scope
from shared.test.off_the_role import as_the_test
from shared.ws_repo import OutOfScopeError, WorkspaceScope

#: voc-engineering and voc-eng-workspace, the job told both and the parameters' paths; the scope ``WS``'s id
#: (test_engineering_sweep.py's fixtures).
engineering = base.engineering
scope_is_ws = base.scope_is_ws
PARAMETER_PREFIX: Final = base.PARAMETER_PREFIX
TOKEN_PREFIX: Final = base.TOKEN_PREFIX


@pytest.fixture(autouse=True)
def ws_is_the_engineering_scope(monkeypatch: pytest.MonkeyPatch) -> None:
    """``WS`` is the engineering scope's own workspace (``-c engineeringWorkspace``, default's id), whose credentials
    keep the deployment's names (shared/engineering_parameters.py), the ones M2's copies name; an ordinary
    workspace's are under its own segment (test_engineering_credentials_sweep.py, the scope as configured)."""
    from shared import engineering_parameters
    monkeypatch.setattr(engineering_parameters, 'ENGINEERING_SCOPE', WS)

SCOPES: Final = ('default', WS, OTHER)
CONNECTIONS: Final = ('conn-harbor', 'conn-fork')
APP: Final = '123456'
LISTING_ID: Final = '01KDK3Q8Z6W9R4T2Y7V5N3M1BC'
#: A parameter under the connections' path that no row names (the deployment's own, kept).
UNNAMED: Final = f'{PARAMETER_PREFIX}_assistant/key'
#: ``default``'s originals hold the first connection and the App (M2 copied them; the second connection is the
#: scope's own, made after the cut-over): the parameters both name are the deployment's, kept; the second
#: connection's are the scope's alone, deleted.
DEFAULT_CONNECTIONS: Final = CONNECTIONS[:1]
SHARED: Final = sorted([*(f'{PARAMETER_PREFIX}{one}' for one in DEFAULT_CONNECTIONS),
                        *(f'{TOKEN_PREFIX}{one}' for one in DEFAULT_CONNECTIONS),
                        f'{PARAMETER_PREFIX}_github-app/{APP}/key', f'{PARAMETER_PREFIX}_github-app/{APP}/webhook'])
SCOPE_ONLY: Final = sorted(f'{prefix}{one}' for one in CONNECTIONS[1:] for prefix in (PARAMETER_PREFIX, TOKEN_PREFIX))
#: The engineering parameters the scope's delete leaves: the deployment's.
KEPT: Final = sorted([*SHARED, UNNAMED])


def _families(ws: str, connection_ids: tuple[str, ...] = CONNECTIONS) -> list[dict[str, Any]]:
    """A row of each engineering family of voc-agents under ``ws``, as the engineering module keys them."""
    connections = f'CONNECTIONS#{ws}'
    return [
        *({'pk': connections, 'sk': f'CONNECTION#{one}', 'host': 'github', 'repository': f'owner/{one}'}
          for one in connection_ids),
        {'pk': connections, 'sk': 'LOG#2026-11-20T09:00:00Z#a1b2c3d4', 'action': 'saved'},
        {'pk': connections, 'sk': f'GITHUB_APP#{APP}', 'slug': 'harbor-agent'},
        {'pk': connections, 'sk': 'ISSUES#owner/harbor', 'enabled': True},
        *({'pk': f'{connections}#CI#{one}', 'sk': f'V#00000{n}', 'state': 'attested'}
          for one in connection_ids for n in (1, 2)),
        {'pk': f'{connections}#SETUP', 'sk': 'STATE#' + 'a' * 64, 'purpose': 'install'},
        {'pk': f'ISSUE_RUN#{ws}', 'sk': 'owner/harbor#12', 'engineering_run_id': 'r1'},
        {'pk': f'ISSUE_TRIAGE#{ws}', 'sk': 'owner/harbor#12', 'verdict': 'act'},
        # (W7d) a workspace's Kiro models listing (shared/engineering_kiro_listing.py ``listing_partition``)
        *([{'pk': f'KIRO_LISTING#{ws}', 'sk': LISTING_ID, 'models': ['claude-opus-5.5']}] if ws != 'default' else []),
    ]


def _parameters() -> list[str]:
    """Every engineering parameter the rows name (each connection's and its write token's, the App's two), and one
    no row names. ``default``'s originals name some of the same parameters: they carry no workspace segment."""
    return sorted([*SHARED, *SCOPE_ONLY, UNNAMED])


@pytest.fixture
def families(world: World, engineering: Any) -> None:
    """Every scope's engineering families in the conftest's voc-agents (``default``'s originals with its first
    connection only), and the parameters they name."""
    del engineering  # (the job told the engineering table, bucket and the parameters' paths)
    for scope in SCOPES:
        for row in _families(scope, DEFAULT_CONNECTIONS if scope == 'default' else CONNECTIONS):
            world.agents.put_item(Item=row)
    for name in _parameters():
        world.ssm.put_parameter(Name=name, Value='{"key": "app"}', Type='SecureString')


def _rows(world: World, ws: str) -> list[dict[str, Any]]:
    """``ws``'s engineering families' rows in voc-agents (the test's own Scan, not the job's)."""
    owned = (f'CONNECTIONS#{ws}', f'ISSUE_RUN#{ws}', f'ISSUE_TRIAGE#{ws}', f'KIRO_LISTING#{ws}')
    scanned = world.agents.scan()['Items']
    ours = (row for row in scanned if str(row['pk']) in owned or str(row['pk']).startswith(f'CONNECTIONS#{ws}#'))
    return sorted(ours, key=lambda row: (row['pk'], row['sk']))


def _parameter_names(world: World) -> list[str]:
    """The engineering parameters left (the workspaces' own credentials, under ``voc/ws/``, are the credentials
    sweep's)."""
    return sorted(parameter['Name'] for page in world.ssm.get_paginator('describe_parameters').paginate()
                  for parameter in page['Parameters'] if parameter['Name'].startswith((PARAMETER_PREFIX, TOKEN_PREFIX)))


#: Run ``ws``'s delete to its end (test_engineering_sweep.py's helper); ``ws``'s job row (the conftest's).
_delete = base._delete
_job = job_row


def _swept(world: World) -> handler.DeleteRun:
    """``WS``'s delete past its fence, and its ``engineering_agents`` sweep run alone (the entry alone: no verify pass,
    no second round)."""
    run = base._run_of(world)
    [sweep] = [one for one in sweeps.SWEEPS if one.name == 'engineering_agents']
    run._sweep(sweep)
    return run


@pytest.fixture
def agents_calls(world: World) -> Iterator[list[tuple[str, str]]]:
    """Each call on voc-agents, ``(operation, partition)`` (botocore's before-call events)."""
    calls: list[tuple[str, str]] = []
    table = world.agents.name

    def record(model: Any, params: dict[str, Any], **_kwargs: Any) -> None:
        body = params.get('body') or b''
        text = body.decode() if isinstance(body, bytes) else str(body)
        if table in text:
            calls.append((model.name, text))

    client = handler.get_dynamodb_resource().meta.client
    client.meta.events.register('before-call', record)
    try:
        yield calls
    finally:
        client.meta.events.unregister('before-call', record)


@pytest.mark.usefixtures('scope_is_ws', 'families')
class TestTheEngineeringScopesDelete:
    def test_takes_every_engineering_family_of_the_workspace(self, world):
        outcomes = _delete(world)

        assert outcomes[-1] == {'status': 'completed', 'workspace_id': WS}
        assert _rows(world, WS) == []

    def test_leaves_defaults_and_another_workspaces_families_as_they_were(self, world):
        before = {scope: _rows(world, scope) for scope in ('default', OTHER)}

        _delete(world)

        assert {scope: _rows(world, scope) for scope in ('default', OTHER)} == before
        assert all(before.values())

    def test_keeps_the_workspaces_connections_audit_partition_for_good(self, world):
        """(8.00.00, stream A2; TENETS.md D4) The connections' audit rows written since the release are in an audit
        partition of their own, ``WS#{ws}#AUDIT#engineering#connections``, which the audit-row guard denies every role
        to change or remove: the delete keeps it, as the workspace's other audit trails, and completes."""
        audit = {'pk': connections_audit_pk(WS), 'sk': 'LOG#2027-01-02T09:00:00Z#e5f6a7b8', 'action': 'removed'}
        world.agents.put_item(Item=audit)

        outcomes = _delete(world)

        assert outcomes[-1] == {'status': 'completed', 'workspace_id': WS}
        assert world.agents.get_item(Key={'pk': audit['pk'], 'sk': audit['sk']}).get('Item') == audit
        assert 'agents_audit' in handler.KEPT   # (and the completed audit row says so)

    def test_deletes_the_parameters_its_rows_name_but_those_a_default_original_names_too(self, world):
        _delete(world)

        assert _parameter_names(world) == KEPT

    def test_a_parameter_a_default_original_also_names_is_kept(self, world):
        """The scope's copy of a connection and of the App names the same parameters as its ``default`` original: the
        deployment's, so they stay (red when the sweep deletes every name its rows give)."""
        _delete(world)

        assert [name for name in SHARED if name in _parameter_names(world)] == SHARED

    def test_a_parameter_only_the_scope_names_is_still_deleted(self, world):
        _delete(world)

        assert [name for name in SCOPE_ONLY if name in _parameter_names(world)] == []

    def test_counts_what_it_deleted_and_what_it_kept(self, world):
        _delete(world)

        counts = _job(world)['counts']
        assert counts['engineering_agents_rows'] == len(_families(WS))
        assert counts['engineering_credentials'] == len(SCOPE_ONLY)
        assert counts['engineering_shared_credentials_kept'] == len(SHARED)
        # default's one connection and its App: the originals this delete leaves.
        assert counts['engineering_default_originals_kept'] == len(DEFAULT_CONNECTIONS) + 1

    def test_reads_by_query_of_its_exact_partitions_never_a_scan(self, world, agents_calls):
        _delete(world)

        engineering = [(operation, text) for operation, text in agents_calls if 'CONNECTIONS#' in text
                       or 'ISSUE_RUN#' in text or 'ISSUE_TRIAGE#' in text]
        assert engineering
        assert {operation for operation, _text in engineering} == {'Query', 'DeleteItem'}
        assert not any(operation == 'Scan' for operation, _text in agents_calls)
        queried = {json.loads(text)['ExpressionAttributeValues'][':pk']['S']
                   for operation, text in engineering if operation == 'Query'}
        # default's own connections are read (keys only, for the parameters they name), never deleted.
        assert queried == {f'CONNECTIONS#{WS}', *(f'CONNECTIONS#{WS}#CI#{one}' for one in CONNECTIONS),
                           f'CONNECTIONS#{WS}#SETUP', f'ISSUE_RUN#{WS}', f'ISSUE_TRIAGE#{WS}', 'CONNECTIONS#default'}
        assert not [text for operation, text in engineering if operation == 'DeleteItem' and '#default' in text]

    def test_resumes_across_hand_overs_a_row_a_page(self, world):
        seed_workspace(world, WS, status='deleting')
        seed_workspace(world, OTHER, status='active')
        seed_deployment(world)
        event = request_job(world)
        with patch.object(sweeps, 'PAGE', 1):
            checkpoints = base._checkpoints_to_the_end(world, event, checks=4, limit=400)

        assert _job(world)['status'] == 'completed'
        inside = [point['cursor'] for point in checkpoints
                  if point['phase'] == 'engineering_agents' and point['cursor'] is not None]
        assert inside, 'no hand-over stopped inside engineering_agents'
        # The cursor went through the job row (a DynamoDB round trip) and survives JSON, as the next event carries it.
        assert all(json.loads(json.dumps(cursor)) == cursor for cursor in inside)
        # The resume came from the cursor, mid-partition or with an attestations partition queued: not a fresh start.
        assert any(cursor.get('start') or any('#CI#' in one for one in cursor.get('todo') or []) for cursor in inside)
        assert _rows(world, WS) == []
        assert _parameter_names(world) == KEPT

    def test_a_connection_and_an_app_written_after_the_sweep_began_lose_their_parameters_and_attestations(
            self, world):
        """Credentials follow their rows: each page of CONNECTIONS#{ws} names the parameters and attestations of the
        rows it holds, so a connection or App written while the partition is being drained (after its first page was
        read, under keys its next pages reach) is not left behind. A run that took its credentials anywhere else (a
        listing made before the drain, say) would leave the late ones."""
        # Both keys sort after the partition's first rows (CONNECTION#conn-fork, …#conn-harbor): the next pages reach
        # them.
        late = [{'pk': f'CONNECTIONS#{WS}', 'sk': 'CONNECTION#conn-late', 'host': 'github'},
                {'pk': f'CONNECTIONS#{WS}', 'sk': 'GITHUB_APP#777'},
                {'pk': f'CONNECTIONS#{WS}#CI#conn-late', 'sk': 'V#000001', 'state': 'attested'}]
        late_parameters = [f'{PARAMETER_PREFIX}conn-late', f'{TOKEN_PREFIX}conn-late',
                           f'{PARAMETER_PREFIX}_github-app/777/key', f'{PARAMETER_PREFIX}_github-app/777/webhook']
        read_page = sweeps._agents_page
        injected: list[bool] = []

        first = {'pk': f'CONNECTIONS#{WS}', 'sk': 'CONNECTION#conn-fork'}

        def read_then_inject(ctx: sweeps.Context, partition: str, cursor_start: object, **options: Any) -> Any:
            # Once the drain has deleted the partition's first page (its first row gone), and before its next read.
            # (the test's own look and the connections API's late writes: not judged as the delete worker's role)
            if not injected and partition == f'CONNECTIONS#{WS}' and 'Item' not in as_the_test(
                    lambda: world.agents.get_item(Key=first)):
                injected.append(True)
                assert cursor_start is not None
                for row in late:
                    as_the_test(lambda row=row: world.agents.put_item(Item=row))
                for name in late_parameters:
                    world.ssm.put_parameter(Name=name, Value='{"key": "app"}', Type='SecureString')
            return read_page(ctx, partition, cursor_start, **options)

        with patch.object(sweeps, 'PAGE', 1), patch.object(sweeps, '_agents_page', side_effect=read_then_inject):
            outcomes = _delete(world)

        assert injected
        assert outcomes[-1] == {'status': 'completed', 'workspace_id': WS}
        assert _parameter_names(world) == KEPT
        assert _rows(world, WS) == []

    def test_the_attestations_are_drained_in_the_same_pass_as_their_connections(self, world):
        """The fixed partitions fit one inventory page, read before CONNECTIONS#{ws}: the attestations its rows name
        are reached by the cursor's queue, not by a second round of the verify pass."""
        _swept(world)

        assert [row for row in _rows(world, WS) if '#CI#' in row['pk']] == []
        assert _rows(world, WS) == []

    def test_the_attestations_are_listed_for_the_verify_pass(self, world):
        """A row written into an attestations partition after the sweep drained it is found by the verify pass: the
        partition was listed in the inventory when its connection's page was read."""
        run = _swept(world)
        world.agents.put_item(Item={'pk': f'CONNECTIONS#{WS}#CI#{CONNECTIONS[0]}', 'sk': 'V#000009'})

        found, cursor = 0, None
        for _ in range(10):
            left, cursor = handler.engineering_agents_left(run, cursor)
            found += left
            if cursor is None:
                break

        assert found == 1

    def test_the_credentials_go_before_the_connections_rows(self, world):
        """The first delete of an engineering parameter fails: the job stops with every row of CONNECTIONS#{ws} still
        there, so a rerun can still name what to delete (no row goes before the credentials it names)."""
        before = [row for row in _rows(world, WS) if row['pk'] == f'CONNECTIONS#{WS}']
        real, failed = world.ssm.delete_parameters, []

        def first_engineering_call_fails(**request: Any) -> Any:
            if not failed and all(name.startswith((PARAMETER_PREFIX, TOKEN_PREFIX)) for name in request['Names']):
                failed.append(request['Names'])
                raise ClientError({'Error': {'Code': 'InternalServerError', 'Message': 'boom'}}, 'DeleteParameters')
            return real(**request)

        with patch.object(world.ssm, 'delete_parameters', side_effect=first_engineering_call_fails):
            outcomes = _delete(world)

        assert failed
        assert outcomes[-1] == {'status': 'failed', 'workspace_id': WS}
        assert [row for row in _rows(world, WS) if row['pk'] == f'CONNECTIONS#{WS}'] == before

    def test_default_originals_past_the_read_cap_fail_the_job_before_any_parameter_delete(self, world):
        """More ``default`` connections than ``DEFAULT_ORIGINALS_PAGES`` pages hold: the job fails rather than delete
        a parameter one of the unread ones might name (red without the cap's failure)."""
        world.agents.put_item(Item={'pk': 'CONNECTIONS#default', 'sk': 'CONNECTION#conn-zz', 'host': 'github'})
        sent: list[list[str]] = []
        real = world.ssm.delete_parameters

        def record(**request: Any) -> Any:
            if all(name.startswith((PARAMETER_PREFIX, TOKEN_PREFIX)) for name in request['Names']):
                sent.append(request['Names'])
            return real(**request)

        with patch.object(sweeps, 'DEFAULT_ORIGINALS_PAGES', 1), patch.object(sweeps, 'PAGE', 1), \
                patch.object(world.ssm, 'delete_parameters', side_effect=record):
            outcomes = _delete(world)

        assert outcomes[-1] == {'status': 'failed', 'workspace_id': WS}
        # Failed for this reason: the cap's RuntimeError in this entry, not some other sweep's error.
        assert _job(world)['error'] == 'The delete failed in engineering_agents (RuntimeError)'
        assert sent == []
        assert _parameter_names(world) == sorted(_parameters())

    def test_a_failed_read_of_defaults_originals_stops_the_job_before_any_parameter_call(self, world):
        """voc-agents refuses the Query of ``CONNECTIONS#default`` (AccessDenied): the job fails with every
        engineering parameter in place and no DeleteParameters sent."""
        def refuse(params: dict[str, Any], **_kwargs: Any) -> None:
            if 'CONNECTIONS#default' in str(params.get('KeyConditionExpression', '')) + json.dumps(
                    params.get('ExpressionAttributeValues', {}), default=str):
                raise ClientError({'Error': {'Code': 'AccessDeniedException', 'Message': 'no'}}, 'Query')

        events = handler.get_dynamodb_resource().meta.client.meta.events
        events.register('provide-client-params.dynamodb.Query', refuse)
        try:
            with patch.object(world.ssm, 'delete_parameters', wraps=world.ssm.delete_parameters) as sent:
                outcomes = _delete(world)
        finally:
            events.unregister('provide-client-params.dynamodb.Query', refuse)

        assert outcomes[-1] == {'status': 'failed', 'workspace_id': WS}
        # Failed for this reason: the refused read in this entry.
        assert _job(world)['error'] == 'The delete failed in engineering_agents (ClientError)'
        assert [one for one in sent.call_args_list
                if all(name.startswith((PARAMETER_PREFIX, TOKEN_PREFIX)) for name in one.kwargs['Names'])] == []
        assert _parameter_names(world) == sorted(_parameters())

    def test_a_restart_from_the_first_page_sets_the_originals_count_again_not_twice(self, world):
        """The entry's first page run twice (a run restarted before its cursor was saved) leaves the count of
        ``default``'s connection and App rows as it is (red when it is added each time)."""
        ctx = _ctx(world)

        for _ in range(2):
            sweeps._engineering_agents_pages(ctx, None)

        assert ctx.counts['engineering_default_originals_kept'] == len(DEFAULT_CONNECTIONS) + 1


@pytest.mark.usefixtures('scope_is_ws', 'families')
class TestAnyOtherWorkspacesDelete:
    def test_reads_and_deletes_only_its_own_engineering_partitions(self, world, agents_calls):
        """(8.00.00, W4) Another workspace's delete sweeps its own engineering partitions, never WS's or the
        deployment's (D8), nor any engineering parameter of theirs."""
        rows, parameters = {scope: _rows(world, scope) for scope in SCOPES if scope != OTHER}, _parameter_names(world)

        outcomes = _delete(world, OTHER)

        assert outcomes[-1] == {'status': 'completed', 'workspace_id': OTHER}
        assert not [text for _operation, text in agents_calls if f'#{WS}' in text]
        assert {scope: _rows(world, scope) for scope in SCOPES if scope != OTHER} == rows
        assert _rows(world, OTHER) == [] if OTHER in SCOPES else True
        assert 'engineering_agents_not_its_scope' not in _job(world, OTHER)['counts']
        assert [name for name in parameters if f'/ws/{OTHER}/' not in name] == [
            name for name in _parameter_names(world) if f'/ws/{OTHER}/' not in name]


def _ctx(world: World, ws: str = WS) -> sweeps.Context:
    seed_workspace(world, ws, status='deleting')
    request_job(world, ws)
    row = _job(world, ws)
    return handler.DeleteRun(WorkspaceScope(ws), row, handler.RunState(), None).ctx


@pytest.mark.usefixtures('scope_is_ws', 'families')
class TestAPartitionOutsideTheScope:
    @pytest.mark.parametrize('partition', ['CONNECTIONS#default', f'CONNECTIONS#{OTHER}', f'ISSUE_RUN#{OTHER}',
                                           f'CONNECTIONS#{WS}#CI#Not_An_Id', f'CONNECTIONS#{WS}#CI#',
                                           f'ISSUE_TRIAGE#{WS}x', f'WS#{WS}#AGENT_REGISTRY', None])
    def test_is_refused(self, world, partition):
        with pytest.raises(OutOfScopeError):
            sweeps.own_engineering_agents_partition(_ctx(world), partition)

    def test_a_foreign_row_refuses_the_page_before_any_delete(self, world):
        ctx, before = _ctx(world), {scope: _rows(world, scope) for scope in SCOPES}
        page = sweeps.Batch([{'pk': f'ISSUE_RUN#{WS}', 'sk': 'owner/harbor#12', 'stage': 'partitions'},
                             {'pk': 'ISSUE_RUN#default', 'sk': 'owner/harbor#12', 'stage': 'partitions'}], None)

        with pytest.raises(OutOfScopeError):
            sweeps.delete_engineering_agents(ctx, page)

        assert {scope: _rows(world, scope) for scope in SCOPES} == before

    def test_an_id_of_the_wrong_shape_names_no_parameter(self, world):
        ctx = _ctx(world)

        assert sweeps.engineering_parameter_names(ctx, ['../x', 'Conn', 'ok-1']) == [
            f'{PARAMETER_PREFIX}ok-1', f'{TOKEN_PREFIX}ok-1']
        assert sweeps.engineering_parameter_names(ctx, [], ['0123', '12/key', '7']) == [
            f'{PARAMETER_PREFIX}_github-app/7/key', f'{PARAMETER_PREFIX}_github-app/7/webhook']

    @pytest.mark.parametrize('name', ['/voc/ws/ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8/credentials/webscraper',
                                      '/voc/engineeringx/conn-1', '/other/conn-1', ''])
    def test_a_parameter_outside_the_two_paths_refuses_the_call_before_it_is_sent(self, world, name):
        ctx = _ctx(world)

        with patch.object(world.ssm, 'delete_parameters') as sent, pytest.raises(OutOfScopeError):
            sweeps.delete_engineering_parameters(ctx, [f'{PARAMETER_PREFIX}conn-harbor', name])

        assert sent.call_count == 0
        assert f'{PARAMETER_PREFIX}conn-harbor' in _parameter_names(world)

    def test_without_the_parameters_paths_it_fails_rather_than_leave_them(self, world):
        ctx = replace(_ctx(world), engineering_token_prefix='')

        with pytest.raises(RuntimeError, match="parameters' paths"):
            sweeps.engineering_agents_reachable(ctx)


@pytest.mark.usefixtures('scope_is_ws', 'families')
class TestTheVerifyPass:
    def test_it_counts_each_partition_left_across_inventory_pages(self):
        run = handler.DeleteRun(WorkspaceScope(WS), {}, handler.RunState(), None)
        sweeps.note(run.ctx, sweeps.AGENTS_PARTITIONS_KIND,
                    [f'CONNECTIONS#{WS}#CI#{one}' for one in CONNECTIONS])

        steps, cursor = [], None
        with patch.object(sweeps, 'PAGE', 1):
            for _ in range(10):
                found, cursor = handler.engineering_agents_left(run, cursor)
                steps.append(found)
                if cursor is None:
                    break

        # The five fixed partitions (W7d: with the Kiro listings), then one inventory page a step (a page of one row:
        # more than one page).
        assert cursor is None
        assert steps[0] == 5
        assert len(steps) >= 3
        assert sum(steps[1:]) == 2

    def test_it_reads_each_fixed_partition_once_though_the_inventory_lists_it(self):
        """The sweep's first page lists the fixed partitions in the inventory: the verify pass reads them in its first
        step only (red when the inventory's pages read them again: 5 more)."""
        run = handler.DeleteRun(WorkspaceScope(WS), {}, handler.RunState(), None)
        listed = [*sweeps.fixed_engineering_agents_partitions(WS),
                  *(f'CONNECTIONS#{WS}#CI#{one}' for one in CONNECTIONS)]
        sweeps.note(run.ctx, sweeps.AGENTS_PARTITIONS_KIND, listed)

        steps, cursor = [], None
        for _ in range(10):
            found, cursor = handler.engineering_agents_left(run, cursor)
            steps.append(found)
            if cursor is None:
                break

        assert cursor is None
        assert (steps[0], sum(steps[1:])) == (5, 2)

    def test_it_reads_only_another_workspaces_own_partitions(self, agents_calls):
        run = handler.DeleteRun(WorkspaceScope(OTHER), {}, handler.RunState(), None)

        assert handler.engineering_agents_left(run, None)[0] > 0
        assert not [text for _operation, text in agents_calls if f'#{WS}' in text]


def test_the_cdk_grant_reads_the_same_default_partition_the_sweep_reads():
    """lib/stacks/workspace-delete-engineering.ts ``DEFAULT_ENGINEERING_CONNECTIONS`` (the delete role's keys-only
    Query of the ``default`` originals) is the partition ``_default_originals`` reads."""
    source = (Path(__file__).resolve().parents[4] / 'lib/stacks/workspace-delete-engineering.ts').read_text(
        encoding='utf-8')
    found = re.search(r"export const DEFAULT_ENGINEERING_CONNECTIONS = '([^']+)';", source)
    assert found is not None
    assert found.group(1) == sweeps.connections_pk(DEFAULT_ENGINEERING_SCOPE)


@pytest.mark.usefixtures('engineering')
def test_the_keys_are_the_engineering_modules_own(world: World):
    """The bundle builds the keys itself (it ships no engineering module): held to the builders here, in the scope
    those read at import (``default``, no ``ENGINEERING_WORKSPACE``)."""
    from engineering.connectors import attestations, connections, github_apps
    from shared import agents_store

    assert sweeps.connections_pk('default') == connections.partition()
    assert sweeps.attestations_pk('default', 'conn-1') == attestations.attestation_pk('conn-1')
    assert sweeps.setup_pk('default') == github_apps.setup_partition()
    assert sweeps.fixed_engineering_agents_partitions('default')[1:3] == (agents_store.issue_run_pk(),
                                                                          agents_store.issue_triage_pk())
    assert (sweeps.CONNECTION_ROW, sweeps.APP_ROW) == (connections.ROW_PREFIX, github_apps.APP_ROW_PREFIX)
    assert sweeps.CONNECTION_ID.pattern == connections.CONNECTION_ID.pattern
    assert sweeps.APP_ID.pattern == connections.APP_NUMBER.pattern
    # (8.00.00, W5b) both build an App's names with shared/engineering_parameters.py, the deployment's and an ordinary
    # workspace's alike (OTHER: this file's WS is the engineering scope's own workspace, whose names are the
    # deployment's)
    ctx = _ctx(world)
    for scope in ('default', OTHER):
        with use_scope(scope):
            built = (connections.app_key_parameter(PARAMETER_PREFIX, '7'),
                     connections.app_webhook_parameter(PARAMETER_PREFIX, '7'))
        assert sweeps.engineering_parameter_names(ctx, (), ('7',), scope=scope) == list(built)
