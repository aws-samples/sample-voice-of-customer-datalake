"""(8.00.00, G155 x the owner's decision of 2026-12-26) The proposal writer's ``repo_memory`` op on moto: a flow's memory
write of scope ``repo`` made with the store's own ``remember_repository``, on the repository scope's partition alone,
create-only rows and the head's update, never a delete; a request off its shape refused before any write; and the
runtime's ``ProposingMemoryStore`` sending it through the writer, writing nothing itself."""
from __future__ import annotations

from collections.abc import Iterator
from typing import Any

import pytest

from engineering.agent_memory.model import MAX_STATEMENT, Scope
from engineering.agent_memory.repository import TOPICS, RepositoryEntry
from engineering.agent_memory.store import AgentMemoryStore
from engineering.board.test.table import TABLE, engineering_table
from engineering.proposals import wire
from engineering.proposals.stores import ProposalWriter, ProposingMemoryStore, local_sender
from engineering.proposals.test.fixtures import AT, CONN, WS, Recording
from engineering.proposals.writer import answer
from engineering.skills.test.fixtures import RUN

SHA = 'a' * 40
REPO = Scope('repository', CONN)
ENTRIES = (RepositoryEntry('build', 'The repository builds with npm run build.'),
           RepositoryEntry('test', 'Its tests run with npm test.'))


@pytest.fixture
def client() -> Iterator[Recording]:
    with engineering_table() as dynamo:
        yield Recording(dynamo)


def _request(**change: Any) -> dict[str, Any]:
    return {**wire.repo_memory_request(WS, CONN, ENTRIES, run_id=RUN, step='memory', commit=SHA), **change}


def test_a_runs_repository_memory_is_written_on_its_scope_alone_create_only(client: Recording) -> None:
    found = answer(_request(), client, TABLE, now=lambda: AT)
    assert found['ok'] is True
    assert [(item['subject'], item['version'], item['outcome']) for item in found['saved']] == [
        ('build', 1, 'created'), ('test', 1, 'created')]
    partition = REPO.partition(WS)
    assert client.writes
    assert {name for name, _ in client.writes} == {'transact_write_items'}
    for name, body in client.items():
        assert name in {'Put', 'Update'}
        row = body.get('Item') or body.get('Key')
        assert row is not None
        assert row['pk']['S'] == partition
        if name == 'Put':
            assert body['ConditionExpression'] == 'attribute_not_exists(pk)'
    heads = AgentMemoryStore(client.client, TABLE, is_user=lambda _user: False).approved_heads(WS, [REPO])
    assert {head.subject for head in heads} == {'build', 'test'}
    # The same entries again write nothing: each is unchanged.
    client.writes.clear()
    again = answer(_request(), client, TABLE, now=lambda: AT)
    assert [item['outcome'] for item in again['saved']] == ['unchanged', 'unchanged']
    assert client.writes == []


@pytest.mark.parametrize('change', [
    {'entries': []},
    {'entries': [{'subject': 'build', 'statement': 'x'}] * (len(TOPICS) + 1)},
    {'entries': [{'subject': 'build', 'statement': 'x' * (MAX_STATEMENT + 1)}]},
    {'entries': ['build']},
    {'run_id': 'not-a-run'},
    {'run_id': ''},
    {'connection': ''},
    {'step': 's' * (wire.MAX_STEP + 1)},
    {'commit': ''},
    {'ws': 'ws_01JD0000000000000000000000'},
])
def test_a_request_off_its_shape_is_refused_before_any_write(client: Recording, change: dict[str, Any]) -> None:
    assert answer(_request(**change), client, TABLE)['error']['type'] == 'ProposalRefused'
    assert client.writes == []


def test_the_runtimes_store_sends_it_to_the_writer_and_writes_nothing_itself(client: Recording) -> None:
    runtime = Recording(client.client)   # (the runtime's own client: its writes, if any, recorded apart)
    store = ProposingMemoryStore(runtime, TABLE, is_user=lambda _user: False,
                                 writer=ProposalWriter(local_sender(client, TABLE)))
    saved = store.remember_repository(WS, CONN, ENTRIES, run_id=RUN, step='memory', commit=SHA)
    assert [(item.subject, item.version, item.outcome) for item in saved] == [
        ('build', 1, 'created'), ('test', 1, 'created')]
    assert runtime.writes == []
    assert client.writes != []
    assert store.remember_repository(WS, CONN, (), run_id=RUN, step='memory', commit=SHA) == []
