"""The runtime's side of the proposal writer (8.00.00, G155): the proposing stores answer what the stores answer, their
refusals raised as the stores' own classes; their writes go to voc-engineering-proposals (an invoke, in the current
scope, never retried), or to its code on this process's client when no function is named."""
from __future__ import annotations

import json
from collections.abc import Iterator, Mapping
from typing import Any

import pytest
from botocore.exceptions import ClientError

from engineering.agent_memory.model import Scope
from engineering.agent_memory.store import AgentMemoryError, AgentMemoryStore
from engineering.agent_memory.test.pending import pending_drafts
from engineering.board.test.table import TABLE, engineering_table
from engineering.knowledge.notes import CitationRules
from engineering.proposals import stores as proposal_stores
from engineering.proposals import wire
from engineering.proposals.stores import (
    FUNCTION_ENV,
    ProposalWriter,
    ProposingMemoryStore,
    ProposingScorecardStore,
    ProposingSkillStore,
    invoke_sender,
    local_sender,
    proposal_writer,
)
from engineering.proposals.test.fixtures import (
    ADMIN,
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
from engineering.skills.store import PROPOSED, SkillConflict, SkillForbidden, SkillStore
from engineering.skills.test.fixtures import stricter
from engineering.test.run_fixture import LambdaClient
from shared.engineering_scope import SCOPE_FIELD, use_scope

OTHER_WS = 'ws_01JD0000000000000000000000'


@pytest.fixture
def client() -> Iterator[Recording]:
    with engineering_table() as dynamo:
        seed_run(dynamo, TABLE)
        yield Recording(dynamo)


def _writer(client: Any) -> ProposalWriter:
    return ProposalWriter(local_sender(client, TABLE))


def _propose(store: SkillStore, base: Any) -> Any:
    return store.propose_version(WS, CONN, 'fixer', stricter(), proposer=COACH, reason=NO_GO, base=base,
                                 expected_case=CASE, made_with=MADE)


def test_a_proposal_through_the_writer_answers_what_the_store_answers(client: Recording) -> None:
    v1 = shared_v1(client.client, TABLE)
    store = ProposingSkillStore(client.client, TABLE, writer=_writer(client.client))
    proposed = _propose(store, v1.ref)
    assert proposed.version == SkillStore(client.client, TABLE).version(WS, CONN, 'fixer', 1)
    assert (proposed.version.status, proposed.version.proposed_by_kind) == (PROPOSED, 'agent')
    assert (proposed.announcement.type, proposed.announcement.to_version.version) == ('skill.proposed', 1)
    # (the coach's guard is read back as the store reads it)
    assert store.coach_proposed(WS, CONN, 'fixer', NO_GO)
    with pytest.raises(SkillConflict, match='proposed a version'):
        _propose(store, v1.ref)


def test_a_persons_proposal_is_never_sent(client: Recording) -> None:
    v1 = shared_v1(client.client, TABLE)
    sent: list[Mapping[str, Any]] = []

    def record(request: Mapping[str, Any]) -> Mapping[str, Any]:
        sent.append(request)
        return {'ok': True}

    store = ProposingSkillStore(client.client, TABLE, writer=ProposalWriter(record))
    with pytest.raises(SkillForbidden, match="a coach's version only"):
        store.propose_version(WS, CONN, 'fixer', stricter(), proposer=ADMIN, reason=NO_GO, base=v1.ref)
    assert sent == []


def test_a_lesson_through_the_writer_is_drafted_then_confirmed(client: Recording) -> None:
    store = ProposingMemoryStore(client.client, TABLE, is_user=lambda _user: False, writer=_writer(client.client))
    first = store.learn_agent_memory(WS, SCOPE, LESSON, run=RUN_CONTEXT, review_texts=())
    again = store.learn_agent_memory(WS, SCOPE, LESSON, run=RUN_CONTEXT, review_texts=())
    assert (first.confirmed, again.confirmed, first.memory.memory_id) == (False, True, again.memory.memory_id)
    direct = AgentMemoryStore(client.client, TABLE, is_user=lambda _user: False)
    pending = pending_drafts(direct, WS, SCOPE, by=ADMIN)
    assert [(head.memory_id, version.status) for head, version in pending] == [(first.memory.memory_id, 'draft')]


def test_only_a_roles_lesson_is_learned_through_the_writer(client: Recording) -> None:
    store = ProposingMemoryStore(client.client, TABLE, is_user=lambda _user: False, writer=_writer(client.client))
    with pytest.raises(wire.ProposalRefused, match="a role's lessons only"):
        store.learn_agent_memory(WS, Scope('repository', connection=CONN), LESSON, run=RUN_CONTEXT, review_texts=())
    with pytest.raises(AgentMemoryError, match="a run's lessons only"):
        store.learn_agent_memory(WS, SCOPE, LESSON, run=RUN_CONTEXT, review_texts=(),
                                 rules=CitationRules('github', 'https://github.com/example-air/harbor'))
    assert client.writes == []


def test_a_scorecard_through_the_writer_is_written_once(client: Recording) -> None:
    store = ProposingScorecardStore(client.client, TABLE, writer=_writer(client.client))
    first, again = store.write(RUN_RECORD, LINE), store.write(RUN_RECORD, LINE)
    assert (first, again) == (True, False)
    assert store.version_card(WS, CONN, 'fixer', 'fixer@1').tasks_done == 2
    human = {'changes_requested': 1, 'people_commits_after_merge': 2, 'reverted': True}
    assert store.write_human(RUN_RECORD, 'fixer', 'fixer@1', '2026-11-19T09:00:00Z', **human) is True
    assert store.version_card(WS, CONN, 'fixer', 'fixer@1').reverts == 1


WRITTEN = {'ok': True, 'written': True}


def test_the_writer_is_invoked_by_name_and_waited_for_in_the_current_scope() -> None:
    fake = LambdaClient(WRITTEN)
    writer = ProposalWriter(invoke_sender(fake, 'voc-engineering-proposals'))
    assert writer({'op': wire.SCORECARD, 'ws': WS}) == {'ok': True, 'written': True}
    with use_scope(OTHER_WS):
        writer({'op': wire.SCORECARD, 'ws': OTHER_WS})
    first, second = (json.loads(call['Payload']) for call in fake.requests)
    assert [call['InvocationType'] for call in fake.requests] == ['RequestResponse', 'RequestResponse']
    assert {call['FunctionName'] for call in fake.requests} == {'voc-engineering-proposals'}
    assert SCOPE_FIELD not in first
    assert second[SCOPE_FIELD] == OTHER_WS


def test_a_refusal_comes_back_as_its_own_class() -> None:
    fake = LambdaClient({'ok': False, 'error': {'type': 'SkillConflict', 'message': 'proposed already'}})
    with pytest.raises(SkillConflict, match='proposed already'):
        ProposalWriter(invoke_sender(fake, 'voc-engineering-proposals'))({'op': wire.SKILL})


@pytest.mark.parametrize('fake', [
    LambdaClient({'errorType': 'RuntimeError'}, 'Unhandled'),
    LambdaClient(WRITTEN, error=ClientError({'Error': {'Code': 'TooManyRequestsException', 'Message': 'slow down'}},
                                            'Invoke')),
    LambdaClient({'ok': False, 'error': {'type': 'ValueError', 'message': 'a class the wire does not name'}}),
    LambdaClient(['not an object']),
])
def test_a_writer_that_fails_or_answers_off_its_shape_is_a_failure(fake: LambdaClient) -> None:
    with pytest.raises(wire.ProposalWriterFailed):
        ProposalWriter(invoke_sender(fake, 'voc-engineering-proposals'))({'op': wire.SCORECARD, 'ws': WS})


def test_the_runtime_asks_the_named_function_and_else_the_writers_own_code(
        client: Recording, monkeypatch: pytest.MonkeyPatch) -> None:
    fake = LambdaClient(WRITTEN)
    monkeypatch.setattr(proposal_stores, '_lambda_client', lambda: fake)
    monkeypatch.setenv(FUNCTION_ENV, 'voc-engineering-proposals')
    through_the_function = ProposingScorecardStore(
        client.client, TABLE, writer=proposal_writer(client, TABLE)).write(RUN_RECORD, LINE)
    assert through_the_function is True
    assert len(fake.requests) == 1
    assert client.writes == []
    monkeypatch.delenv(FUNCTION_ENV)
    in_process = ProposingScorecardStore(client.client, TABLE, writer=proposal_writer(client, TABLE)).write(
        RUN_RECORD, LINE)
    assert in_process is True
    assert len(fake.requests) == 1
    assert [name for name, _request in client.writes] == ['put_item']
