"""voc-workspace-delete and a workspace's participant tokens (7.480.00, working), on moto: a token row (``TOKEN#{sha}``
/ ``RESPONSE``, ``UNSUB``, shared/participants_asks.py) is deployment-wide by design, and the one thing that finds a
workspace's is its row in the workspace's index (``WS#{ws}#PARTICIPANTS`` / ``TOKEN#{sha}``). The participant_tokens
entry releases each listed token only while it names the workspace, then its index row, before the participants
entry drops the index (sweeps.py ``_release_tokens``); the deployment's tokens and another workspace's stay."""
from __future__ import annotations

from typing import Any, Final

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
)
from shared.participants_asks import (
    RESPONSE_SK,
    UNSUBSCRIBE_SK,
    create_ask,
    mint_response_token,
    mint_unsubscribe_token,
    resolve_token,
)
from shared.participants_keys import participants_index_pk
from shared.participants_store import create_person
from shared.ws_repo import WorkspaceScope

SCOPE: Final = WorkspaceScope(WS)


def _tokens(world: World, scope: WorkspaceScope | None, email: str) -> list[tuple[str, str]]:
    """A person of ``scope`` sent a form ask: its response token and its unsubscribe token, each with its kind."""
    person = create_person(world.participants, email=email, email_lc=email, fields={}, origin='manual',
                           created_by='sub-ada', workspace=scope)
    person_id = str(person['person_id'])
    ask = create_ask(world.participants, {'subject': 'How did it go?'}, [person_id], 'sub-ada', workspace=scope)
    return [(mint_response_token(world.participants, ask, person_id, workspace=scope), RESPONSE_SK),
            (mint_unsubscribe_token(world.participants, person_id, workspace=scope), UNSUBSCRIBE_SK)]


def _live(world: World, token: tuple[str, str]) -> bool:
    return resolve_token(world.participants, token[0], token[1]) is not None


def _listed_tokens(world: World) -> list[dict[str, Any]]:
    return world.participants.query(
        KeyConditionExpression='pk = :pk AND begins_with(sk, :t)', ConsistentRead=True,
        ExpressionAttributeValues={':pk': participants_index_pk(workspace=SCOPE), ':t': 'TOKEN#'})['Items']


@pytest.fixture
def tokens(world: World) -> dict[str, Any]:
    """The deleted workspace's two people's tokens (a response and an unsubscribe token each), another workspace's
    and the deployment's, and one index row of the deleted workspace not shaped like a token's."""
    seed_workspace(world, WS, status='deleting')
    seed_workspace(world, OTHER, status='active')
    seed_deployment(world)
    mine = [token for email in ('kim@example.com', 'lee@example.com') for token in _tokens(world, SCOPE, email)]
    kept = [*_tokens(world, WorkspaceScope(OTHER), 'kim@example.com'), *_tokens(world, None, 'kim@example.com')]
    world.participants.put_item(Item={'pk': participants_index_pk(workspace=SCOPE), 'sk': 'TOKEN#not-a-hash'})
    return {'event': request_job(world), 'mine': mine, 'kept': kept}


def test_the_token_sweep_releases_the_workspaces_tokens_and_no_other(world, tokens):
    row = world.workspaces.get_item(Key={'pk': 'WSDELETE', 'sk': WS})['Item']
    delete = handler.DeleteRun(SCOPE, row, handler.RunState(phase='participant_tokens'), Budget())
    delete._sweep(next(sweep for sweep in sweeps.SWEEPS if sweep.name == 'participant_tokens'))

    assert [_live(world, token) for token in tokens['mine']] == [False] * 4
    assert [_live(world, token) for token in tokens['kept']] == [True] * 4
    assert _listed_tokens(world) == []   # the malformed row too, its count kept
    # Each listed token counted once, released (its own kind's row named the workspace); none counted as not
    # released for the kind it lacks (7.495.00).
    assert (delete.ctx.counts.get('participant_tokens_released'), delete.ctx.counts.get('participant_tokens_not_released'),
            delete.ctx.counts.get('participant_token_rows_malformed')) == (4, None, 1)


def test_a_whole_delete_leaves_no_token_of_the_workspace(world, tokens):
    assert run_to_the_end(world, tokens['event'])[-1] == {'status': 'completed', 'workspace_id': WS}
    assert [_live(world, token) for token in tokens['mine']] == [False] * 4
    assert [_live(world, token) for token in tokens['kept']] == [True] * 4


def test_the_token_sweep_runs_before_the_participants_index_is_dropped():
    names = [sweep.name for sweep in sweeps.SWEEPS]
    assert names.index('participant_tokens') < names.index('participants')


@pytest.mark.usefixtures('tokens')
def test_a_listed_token_naming_no_row_of_the_workspace_counts_once_as_not_released(world):
    """An index row whose token is gone already (or was never the workspace's) releases nothing: counted once."""
    world.participants.put_item(Item={'pk': participants_index_pk(workspace=SCOPE), 'sk': f'TOKEN#{"e" * 64}'})
    row = world.workspaces.get_item(Key={'pk': 'WSDELETE', 'sk': WS})['Item']
    delete = handler.DeleteRun(SCOPE, row, handler.RunState(phase='participant_tokens'), Budget())
    delete._sweep(next(sweep for sweep in sweeps.SWEEPS if sweep.name == 'participant_tokens'))

    assert (delete.ctx.counts.get('participant_tokens_released'),
            delete.ctx.counts.get('participant_tokens_not_released')) == (4, 1)
