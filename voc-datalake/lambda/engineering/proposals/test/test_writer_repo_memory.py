"""(8.00.00, G155 x the owner's decision of 2026-12-26) The proposal writer's ``repo_memory`` op on moto: a flow's memory
write of scope ``repo`` made with the store's own ``remember_repository``, on the repository scope's partition alone,
create-only rows and the head's update, never a delete; a request off its shape, or of a run that is not the
connection's (none, another connection's, another workspace's, a row naming another run), refused before any write,
the run's row read projected to its run id and connection; and the runtime's ``ProposingMemoryStore`` sending it
through the writer, writing nothing itself."""
from __future__ import annotations

from collections.abc import Iterator
from typing import Any

import pytest

from engineering.agent_memory.model import MAX_STATEMENT, Scope
from engineering.agent_memory.repository import TOPICS, RepositoryEntry
from engineering.agent_memory.store import AgentMemoryStore
from engineering.board.test.table import TABLE, engineering_table
from engineering.proposals import wire
from engineering.proposals.knowledge_writes import RUN_META_ATTRIBUTES
from engineering.proposals.stores import ProposalWriter, ProposingMemoryStore, local_sender
from engineering.proposals.test.fixtures import AT, CONN, WS, Recording, seed_run
from engineering.proposals.writer import answer
from engineering.skills.test.fixtures import RUN
from shared.review_sentences import review_hashes

SHA = 'a' * 40
REPO = Scope('repository', CONN)
ENTRIES = (RepositoryEntry('build', 'The repository builds with npm run build.'),
           RepositoryEntry('test', 'Its tests run with npm test.'))


def _seed_run(dynamo: Any, **change: str) -> None:
    seed_run(dynamo, TABLE, **change)


@pytest.fixture
def bare() -> Iterator[Recording]:
    """The table with no run in it."""
    with engineering_table() as dynamo:
        yield Recording(dynamo)


@pytest.fixture
def client(bare: Recording) -> Recording:
    """The table holding the run, started on ``CONN`` in ``WS``."""
    _seed_run(bare.client)
    return bare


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
    {'review_hashes': ['a review sentence, not its hash']},
    {'review_hashes': ['7:' + 'a' * 32] * (wire.MAX_REVIEW_HASHES + 1)},
])
def test_a_request_off_its_shape_is_refused_before_any_write(client: Recording, change: dict[str, Any]) -> None:
    assert answer(_request(**change), client, TABLE)['error']['type'] == 'ProposalRefused'
    assert client.writes == []


def test_the_runs_cited_review_hashes_reach_the_writer_which_refuses_an_entry_quoting_one(client: Recording) -> None:
    quote = 'Checkout froze on the last step and charged my card twice for one order.'
    store = ProposingMemoryStore(Recording(client.client), TABLE, is_user=lambda _user: False,
                                 writer=ProposalWriter(local_sender(client, TABLE)))
    saved = store.remember_repository(WS, CONN, (RepositoryEntry('build', f'CI prints: {quote}'),), run_id=RUN,
                                      step='memory', commit=SHA, review_hashes=review_hashes(quote))
    assert [(item.subject, item.outcome.startswith('not saved: a memory never quotes')) for item in saved] == [
        ('build', True)]
    assert AgentMemoryStore(client.client, TABLE, is_user=lambda _user: False).approved_heads(WS, [REPO]) == []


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


@pytest.mark.parametrize('seed', [
    {},                                                    # (no run at all)
    {'connection': 'conn-other'},                          # another connection's run
    {'ws': 'ws_01JD0000000000000000000000'},               # the same run id in another workspace
    {'names': '01JD0000000000000000000001'},               # a row naming another run is no run
])
def test_a_run_that_is_not_the_connections_is_refused_before_any_write(bare: Recording, seed: dict[str, str]) -> None:
    if seed:
        _seed_run(bare.client, **seed)
    found = answer(_request(), bare, TABLE)
    assert found['error'] == {'type': 'ProposalRefused',
                              'message': 'a repository memory is written by a run of that connection'}
    assert bare.writes == []
    assert AgentMemoryStore(bare.client, TABLE, is_user=lambda _user: False).approved_heads(WS, [REPO]) == []


def test_the_run_is_read_projected_to_its_run_id_and_connection(client: Recording) -> None:
    reads: list[dict[str, Any]] = []
    get_item = client.client.get_item

    def recorded(**kwargs: Any) -> Any:
        reads.append(kwargs)
        return get_item(**kwargs)

    client.client.get_item = recorded
    assert answer(_request(), client, TABLE, now=lambda: AT)['ok'] is True
    meta = [read for read in reads if read['Key']['sk']['S'] == 'META']
    assert len(meta) == 1
    assert meta[0]['Key']['pk']['S'] == f'WS#{WS}#RUN#{RUN}'
    assert meta[0]['ConsistentRead'] is True
    assert sorted(meta[0]['ExpressionAttributeNames'].values()) == sorted(RUN_META_ATTRIBUTES)
