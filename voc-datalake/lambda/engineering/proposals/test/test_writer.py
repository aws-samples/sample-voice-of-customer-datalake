"""voc-engineering-proposals on moto (8.00.00, G155): the learning loop's writes made with the stores' own code, each
create-only or a counter's ADD, never an accepted version or HEAD's current_version written; a request off its shape,
of another run's coach, of another scope or of a closed workspace refused; the handler in its event's scope."""
from __future__ import annotations

from collections.abc import Iterator
from typing import Any

import pytest

from engineering import workspace_fence
from engineering.board.test.table import TABLE, engineering_table
from engineering.knowledge.store import Actor
from engineering.proposals import handler as proposals_handler
from engineering.proposals import wire
from engineering.proposals.test.fixtures import (
    AT,
    CASE,
    COACH,
    CONN,
    LESSON,
    LINE,
    MADE,
    NO_GO,
    RUN_CONTEXT,
    RUN_RECORD,
    SCOPE,
    WS,
    Recording,
    seed_run,
    shared_v1,
)
from engineering.proposals.writer import WRITES, answer
from engineering.skills.store import HEAD, PROPOSED, SkillRef, SkillStore
from engineering.skills.test.fixtures import RUN, stricter
from shared.engineering_scope import SCOPE_FIELD, use_scope

SKILL_PK = f'WS#{WS}#SKILL#{CONN}#fixer'
OTHER_WS = 'ws_01JD0000000000000000000000'


@pytest.fixture
def client() -> Iterator[Recording]:
    with engineering_table() as dynamo:
        seed_run(dynamo, TABLE)
        yield Recording(dynamo)


def _skill(base: SkillRef | None, proposer: Actor = COACH) -> dict[str, Any]:
    return wire.skill_request(WS, CONN, 'fixer', stricter(), proposer=proposer, reason=NO_GO, base=base,
                              benchmark=None, expected_case=CASE, made_with=MADE)


def _item(client: Recording, pk: str, sk: str) -> dict[str, Any] | None:
    answered = client.client.get_item(TableName=TABLE, Key={'pk': {'S': pk}, 'sk': {'S': sk}})
    found: dict[str, Any] | None = answered.get('Item')
    return found


def test_the_writer_makes_exactly_the_wires_operations() -> None:
    assert set(WRITES) == set(wire.OPS)


def test_a_coachs_proposal_is_written_create_only_and_never_moves_head(client: Recording) -> None:
    v1 = shared_v1(client.client, TABLE)
    client.writes.clear()
    found = answer(_skill(v1.ref), client, TABLE, now=lambda: AT)
    assert found == {'ok': True, 'version': 1}
    version = SkillStore(client.client, TABLE).version(WS, CONN, 'fixer', 1)
    assert (version.status, version.proposed_by, version.proposed_by_kind, version.base) == (
        PROPOSED, COACH.id, 'agent', v1.ref)
    head = _item(client, SKILL_PK, HEAD)
    assert head is not None
    assert 'current_version' not in head
    assert head['versions']['N'] == '1'
    # Every write: a create-only Put (never HEAD), or the counter's ADD on HEAD alone.
    for kind, request in client.items():
        if kind == 'Put':
            assert request['ConditionExpression'] == 'attribute_not_exists(pk)'
            assert request['Item']['sk']['S'] != HEAD
        else:
            assert kind == 'Update'
            assert (request['Key']['sk']['S'], request['UpdateExpression']) == (HEAD, 'ADD versions :one')


def test_an_accepted_version_is_never_written_over(client: Recording) -> None:
    """A version row the counter has not counted (the counter behind) is refused, never replaced."""
    v1 = shared_v1(client.client, TABLE)
    client.client.put_item(TableName=TABLE, Item={'pk': {'S': SKILL_PK}, 'sk': {'S': 'VER#000001'},
                                                  'status': {'S': 'accepted'}})
    found = answer(_skill(v1.ref), client, TABLE)
    assert found['error'] == {'type': 'SkillConflict', 'message': 'version 1 already has a row: the counter is behind'}
    kept = _item(client, SKILL_PK, 'VER#000001')
    assert kept is not None
    assert kept == {'pk': {'S': SKILL_PK}, 'sk': {'S': 'VER#000001'}, 'status': {'S': 'accepted'}}


def test_a_proposal_names_its_runs_coach_and_an_agent_only(client: Recording) -> None:
    v1 = shared_v1(client.client, TABLE)
    other = _skill(v1.ref, Actor('coach-01JD0000000000000000000099', 'agent', connection=CONN))
    assert answer(other, client, TABLE)['error']['type'] == 'ProposalRefused'
    # The wire carries no kind: the writer always rebuilds an agent, so a person's id is refused as not the coach.
    person = {**_skill(v1.ref), 'proposer': {'id': 'admin-sub-1', 'connection': ''}}
    assert answer(person, client, TABLE)['error']['type'] == 'ProposalRefused'
    with pytest.raises(wire.ProposalRefused, match="an agent's proposals only"):
        _skill(v1.ref, Actor('admin-sub-1', 'person', admin=True))
    assert _item(client, SKILL_PK, 'VER#000001') is None


def test_the_stores_own_refusals_are_answered_by_name(client: Recording) -> None:
    v1 = shared_v1(client.client, TABLE)
    assert answer(_skill(v1.ref), client, TABLE)['ok'] is True
    again = answer(_skill(v1.ref), client, TABLE)
    assert again['error']['type'] == 'SkillConflict'
    assert 'proposed a version' in again['error']['message']


@pytest.mark.parametrize('change', [
    {'op': 'accept'}, {'op': 'skill', 'record': 'not an object'}, {'ws': ''},
])
def test_a_request_off_its_shape_is_refused(client: Recording, change: dict[str, Any]) -> None:
    v1 = shared_v1(client.client, TABLE)
    client.writes.clear()
    found = answer({**_skill(v1.ref), **change}, client, TABLE)
    assert found['ok'] is False
    assert found['error']['type'] in {'ProposalRefused', 'SkillError'}
    assert client.writes == []


def test_a_write_names_the_scope_its_invocation_runs_in(client: Recording) -> None:
    v1 = shared_v1(client.client, TABLE)
    client.writes.clear()
    with use_scope(OTHER_WS):
        found = answer(_skill(v1.ref), client, TABLE)
    assert found['error'] == {'type': 'ProposalRefused', 'message': 'a write is of the scope its invocation runs in'}
    assert client.writes == []


def test_nothing_is_written_in_a_closed_workspace(client: Recording, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(workspace_fence, 'STATUS', lambda _ws: False)
    request = {**_skill(None), 'ws': OTHER_WS}
    with use_scope(OTHER_WS):
        found = answer(request, client, TABLE)
    assert found['error'] == {'type': 'ProposalRefused', 'message': workspace_fence.NOT_ACTIVE_MESSAGE}
    assert client.writes == []


def test_a_lesson_is_drafted_once_then_confirmed(client: Recording) -> None:
    request = wire.lesson_request(WS, SCOPE, LESSON, run=RUN_CONTEXT, review_texts=())
    first = answer(request, client, TABLE, now=lambda: AT)
    again = answer(request, client, TABLE, now=lambda: AT)
    assert (first['ok'], first['confirmed'], again['confirmed']) == (True, False, True)
    assert first['memory_id'] == again['memory_id']
    for kind, body in client.items():
        if kind == 'Put':
            assert body['ConditionExpression'] == 'attribute_not_exists(pk)'
            assert body['Item']['pk']['S'] == SCOPE.partition(WS)
        else:
            assert (kind, body['UpdateExpression']) == ('Update', 'ADD confirmations :one')


def test_a_lesson_is_a_roles_and_learned_by_its_runs_coach(client: Recording) -> None:
    request = wire.lesson_request(WS, SCOPE, LESSON, run=RUN_CONTEXT, review_texts=())
    other = {**request, 'run': {**request['run'], 'agent_id': 'coach-01JD0000000000000000000099'}}
    assert answer(other, client, TABLE)['error']['type'] == 'ProposalRefused'
    # A scope on the wire is always rebuilt as a role's: a repository's or a person's memory is never written.
    repo = {**request, 'scope': {'connection': CONN, 'role': ''}}
    assert answer(repo, client, TABLE)['error']['type'] == 'AgentMemoryError'
    assert client.writes == []


def test_a_scorecard_row_is_written_once(client: Recording) -> None:
    request = {'op': wire.SCORECARD, 'ws': WS, 'run': wire.run_of(WS, RUN, CONN, 'done', '2026-11-16T08:00:00Z',
                                                                   '2026-11-16T09:00:00Z'),
               'line': wire.line_of(LINE)}
    assert answer(request, client, TABLE, now=lambda: AT) == {'ok': True, 'written': True}
    assert answer(request, client, TABLE, now=lambda: AT) == {'ok': True, 'written': False}
    row = _item(client, f'WS#{WS}#SCORE#{CONN}#fixer#fixer@1', f'RUN#{RUN}')
    assert row is not None
    assert (row['tasks_done']['N'], row['cost_usd']['N']) == ('2', '1.25')
    another = {**request, 'run': {**request['run'], 'ws': OTHER_WS}}
    assert answer(another, client, TABLE)['error']['type'] == 'ProposalRefused'


def test_a_human_edits_row_is_written_once(client: Recording) -> None:
    request = {'op': wire.SCORECARD_HUMAN, 'ws': WS, 'run': wire.run_of(
        RUN_RECORD.ws, RUN_RECORD.run_id, RUN_RECORD.connection, RUN_RECORD.status, RUN_RECORD.started_at,
        RUN_RECORD.ended_at), 'role': 'fixer', 'version': 'fixer@1', 'read_at': '2026-11-19T09:00:00Z',
        'changes_requested': 1, 'people_commits_after_merge': 0, 'reverted': False}
    assert answer(request, client, TABLE) == {'ok': True, 'written': True}
    assert answer(request, client, TABLE) == {'ok': True, 'written': False}
    assert answer({**request, 'reverted': 'no'}, client, TABLE)['error']['type'] == 'ProposalRefused'


def test_the_handler_writes_in_its_events_scope(client: Recording, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(proposals_handler, 'get_dynamodb_client', lambda: client)
    monkeypatch.setenv('ENGINEERING_TABLE', TABLE)
    v1 = shared_v1(client.client, TABLE)
    assert proposals_handler.lambda_handler(_skill(v1.ref), None) == {'ok': True, 'version': 1}
    # An event naming a workspace runs there: a request for the deployment's rows is then refused.
    refused = proposals_handler.lambda_handler({**_skill(v1.ref), SCOPE_FIELD: OTHER_WS}, None)
    assert refused['error']['type'] == 'ProposalRefused'
