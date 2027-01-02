"""voc-workspace-delete and a workspace's MCP credentials (8.00.00, G111), on moto: a personal MCP token and an OAuth
grant minted or approved inside a workspace name it (``workspace``, shared/mcp_global_tokens.py) and live in
voc-projects' one ``MCPGTOKEN`` partition, keyed by no workspace, a token with its creator pointer beside it. The
``mcp_tokens`` entry (jobs/workspace_delete/mcp_tokens.py) deletes the workspace's, pointer first, each row only while
it names the workspace; another workspace's, the deployment's and every audit trail stay, and no page reads a
``secret_hash``."""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Final
from unittest.mock import patch

import pytest

from jobs.workspace_delete import handler, mcp_tokens, sweeps
from jobs.workspace_delete.test.conftest import (
    OTHER,
    WS,
    Budget,
    World,
    request_job,
    run_to_the_end,
    seed_deployment,
    seed_workspace,
)
from shared import mcp_global_tokens as gt
from shared.ws_repo import WorkspaceScope

SCOPE: Final = WorkspaceScope(WS)
ROOT: Final = Path(__file__).resolve().parents[4]
GRANTS: Final = ROOT / 'lib/utils/workspace-delete-grants.ts'
#: The credential row's attribute naming the workspace it acts in.
WORKSPACE: Final = gt.WORKSPACE_ATTRIBUTE


def _token(world: World, token_id: str, workspace: str | None, creator: str = 'sub-ada') -> list[dict[str, str]]:
    """A credential row as the mint (or the consent) writes it, a personal token's creator pointer beside it; their
    keys."""
    row: dict[str, Any] = {'pk': gt.GLOBAL_TOKEN_PK, 'sk': gt.token_sk(token_id), 'token_id': token_id,
                           'created_by': creator, 'created_at': '2026-12-01T00:00:00+00:00', 'scope': 'read',
                           'expires_at': '2027-01-01T00:00:00+00:00', 'secret_hash': 'f' * 64}
    if workspace is not None:
        row[WORKSPACE] = workspace
    world.projects.put_item(Item=row)
    keys = [{'pk': row['pk'], 'sk': row['sk']}]
    if token_id.startswith('tok_'):
        pointer = gt.creator_index_item(creator, token_id, str(row['created_at']))
        world.projects.put_item(Item=pointer)
        keys.append({'pk': pointer['pk'], 'sk': pointer['sk']})
    return keys


def _there(world: World, keys: list[dict[str, str]]) -> list[bool]:
    return ['Item' in world.projects.get_item(Key=key) for key in keys]


@pytest.fixture
def credentials(world: World) -> dict[str, Any]:
    """The deleted workspace's personal token, OAuth grant and a row of it whose id is not shaped like one; another
    workspace's token, the deployment's token, and the deleted token's audit row in voc-jobs."""
    seed_workspace(world, WS, status='deleting')
    seed_workspace(world, OTHER, status='active')
    seed_deployment(world)
    audit = {'pk': gt.audit_pk('tok_' + 'a' * 16), 'sk': '2026-12-01T10:00:00+00:00#x', 'tool': 'feedback_search',
             'outcome': 'ok'}
    world.jobs.put_item(Item=audit)
    world.projects.put_item(Item={'pk': gt.GLOBAL_TOKEN_PK, 'sk': gt.token_sk('tok_bad'), WORKSPACE: WS})
    return {
        'event': request_job(world),
        'mine': [*_token(world, 'tok_' + 'a' * 16, WS), *_token(world, 'oag_' + 'b' * 40, WS),
                 {'pk': gt.GLOBAL_TOKEN_PK, 'sk': gt.token_sk('tok_bad')}],
        'kept': [*_token(world, 'tok_' + 'c' * 16, OTHER), *_token(world, 'tok_' + 'd' * 16, None, 'sub-vic')],
        'audit': {'pk': audit['pk'], 'sk': audit['sk']},
    }


def _sweep_run(world: World) -> handler.DeleteRun:
    """The job's run, its ``mcp_tokens`` sweep run alone: the run (its counts)."""
    row = world.workspaces.get_item(Key={'pk': 'WSDELETE', 'sk': WS})['Item']
    delete = handler.DeleteRun(SCOPE, row, handler.RunState(phase='mcp_tokens'), Budget())
    delete._sweep(next(sweep for sweep in sweeps.SWEEPS if sweep.name == 'mcp_tokens'))
    return delete


def test_the_sweep_deletes_the_workspaces_credentials_and_no_other(world, credentials):
    delete = _sweep_run(world)

    assert _there(world, credentials['mine']) == [False] * 4
    assert _there(world, credentials['kept']) == [True] * 4
    assert (delete.ctx.counts.get('mcp_tokens'), delete.ctx.counts.get('mcp_token_ids_malformed'),
            delete.ctx.counts.get('mcp_tokens_not_its')) == (3, 1, None)


def test_a_whole_delete_leaves_no_credential_of_the_workspace_and_keeps_the_audit_trail(world, credentials):
    assert run_to_the_end(world, credentials['event'])[-1] == {'status': 'completed', 'workspace_id': WS}
    assert _there(world, credentials['mine']) == [False] * 4
    assert _there(world, credentials['kept']) == [True] * 4
    assert 'Item' in world.jobs.get_item(Key=credentials['audit'])
    completed = world.workspaces.query(KeyConditionExpression='pk = :pk',
                                       ExpressionAttributeValues={':pk': 'AUDIT#workspace-deletes'})['Items']
    assert completed[-1]['counts']['mcp_tokens'] == 3
    assert 'mcp_audit' in completed[-1]['kept']


@pytest.mark.usefixtures('credentials')
def test_the_partition_is_paged_and_another_workspaces_rows_are_read_once(world):
    """Pages of one row, many other credentials among the workspace's (most pages hold none of its rows, the filter
    running after the read): the sweep goes on by its cursor to the end, every one of the workspace's goes and each
    other one stays."""
    others = [key for n in range(6) for key in _token(world, f'tok_{n:016x}', OTHER)]
    with patch.object(sweeps, 'PAGE', 1):
        _sweep_run(world)

    assert _there(world, others) == [True] * len(others)
    left = world.projects.query(KeyConditionExpression='pk = :pk', FilterExpression='#ws = :ws',
                                ExpressionAttributeNames={'#ws': WORKSPACE},
                                ExpressionAttributeValues={':pk': gt.GLOBAL_TOKEN_PK, ':ws': WS})['Items']
    assert left == []


@pytest.mark.usefixtures('credentials')
def test_a_page_reads_no_secret_hash_and_only_what_the_role_may_read(world):
    seen: list[dict[str, Any]] = []
    real = world.projects.query

    def recorded(**kwargs: Any) -> Any:
        seen.append(kwargs)
        return real(**kwargs)

    with patch.object(world.projects, 'query', recorded):
        rows, _following = mcp_tokens.token_page(world.projects, WS, None, 100)

    assert all('secret_hash' not in row for row in rows)
    assert rows
    read = {seen[0]['ExpressionAttributeNames'][name.strip()] for name in seen[0]['ProjectionExpression'].split(',')}
    assert read == set(mcp_tokens.TOKEN_FIELDS)
    block = re.search(r'MCP_TOKEN_ATTRIBUTES[^=]*=\s*\[(.*?)\]', GRANTS.read_text(encoding='utf-8'), re.DOTALL)
    assert block is not None
    assert re.findall(r"'([a-z_]+)'", block.group(1)) == list(mcp_tokens.TOKEN_FIELDS)


@pytest.mark.usefixtures('credentials')
def test_a_row_that_moved_to_another_workspace_meanwhile_is_kept_and_counted(world):
    """The condition holds the delete to a row naming this workspace when it is deleted, not when it was read."""
    rows, _following = mcp_tokens.token_page(world.projects, WS, None, 100)
    moved = next(row for row in rows if row['sk'] == gt.token_sk('oag_' + 'b' * 40))
    world.projects.update_item(Key={'pk': moved['pk'], 'sk': moved['sk']}, UpdateExpression='SET #ws = :o',
                               ExpressionAttributeNames={'#ws': WORKSPACE}, ExpressionAttributeValues={':o': OTHER})
    counts: dict[str, int] = {}

    def count(name: str, n: int) -> None:
        counts[name] = counts.get(name, 0) + n

    deleted = mcp_tokens.release_tokens(world.projects, WS, rows, count, lambda call: call())

    assert (deleted, counts.get('mcp_tokens_not_its')) == (2, 1)
    assert _there(world, [{'pk': moved['pk'], 'sk': moved['sk']}]) == [True]


@pytest.mark.usefixtures('credentials')
def test_the_verify_pass_counts_a_credential_still_naming_the_workspace(world):
    check = dict(handler.VERIFY_CHECKS)['mcp_tokens']
    row = world.workspaces.get_item(Key={'pk': 'WSDELETE', 'sk': WS})['Item']
    before = handler.DeleteRun(SCOPE, row, handler.RunState(), Budget())
    assert check(before, None) == (3, None)

    after = _sweep_run(world)
    assert check(after, None) == (0, None)
