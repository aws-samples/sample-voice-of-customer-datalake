"""(8.00.00, the PR #606 review, cdk-04) A run's knowledge drafts through voc-engineering-proposals, on moto
(proposals/knowledge_writes.py, knowledge_stores.py): the tenets draft and a pack refresh's rows are written by the
writer with the stores' own code, the counters only moved (never a counter row replaced, so an acceptance or an approval
stays), every other row create-only; a request of a run that is not the connection's, a person's or another
connection's author, or a pack edit, refused before any write; and the runtime's proposing stores sending each write
through the writer, its objects still its own."""
from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

import pytest

from engineering.board.test.table import TABLE
from engineering.knowledge.notes import Note
from engineering.knowledge.reduce import reduce_package
from engineering.knowledge.store import Actor, PackStore
from engineering.knowledge.tenets import TenetsStore
from engineering.knowledge.test.fixtures import SHA_A, pack_tables
from engineering.proposals import wire
from engineering.proposals.knowledge_stores import ProposingPackStore, ProposingTenetsStore
from engineering.proposals.knowledge_writes import knowledge_request
from engineering.proposals.stores import ProposalWriter, local_sender
from engineering.proposals.test.fixtures import Recording
from engineering.proposals.wire import ProposalRefused
from engineering.proposals.writer import answer
from engineering.workspace.store import WorkspaceStore

WS, CONN, OTHER = 'default', 'conn-harbor', 'conn-other'
RUN = '01JD3R4NZXQ7Y2W8K4M6P9T0AB'
WEB = 'packages/web'
AGENT = Actor('understander-1', 'agent', connection=CONN)
ADMIN = Actor('admin-sub-1', 'person', admin=True)
AT = datetime(2026, 12, 20, 9, 0, tzinfo=UTC)
RECORD = {'tenets': [{'id': 'T1', 'title': 'Fail closed', 'statement': 'An unknown state refuses.'}]}


@dataclass
class World:
    client: Recording
    workspace: WorkspaceStore


@pytest.fixture
def world() -> Iterator[World]:
    with pack_tables() as (client, _s3, workspace):
        client.put_item(TableName=TABLE, Item={'pk': {'S': f'WS#{WS}#RUN#{RUN}'}, 'sk': {'S': 'META'},
                                               'run_id': {'S': RUN}, 'connection': {'S': CONN}})
        yield World(Recording(client), workspace)


def _writer(world: World) -> ProposalWriter:
    return ProposalWriter(local_sender(world.client, TABLE))


def _repo_rows(world: World) -> dict[str, dict[str, Any]]:
    items = world.client.client.query(TableName=TABLE, KeyConditionExpression='pk = :pk',
                                      ExpressionAttributeValues={':pk': {'S': f'WS#{WS}#REPO#{CONN}'}})['Items']
    return {item['sk']['S']: item for item in items}


def _counters_only_moved(world: World) -> None:
    """No write replaced a counter row: every Put is create-only, and the counters are Updates."""
    for kind, body in world.client.items():
        assert kind in {'Put', 'Update'}
        if kind == 'Put':
            assert body['ConditionExpression'] == 'attribute_not_exists(pk)'
            assert body['Item']['sk']['S'] not in {'TENETS', f'KPACK#{WEB}'}


def test_a_runs_tenets_draft_is_written_by_the_writer_and_an_acceptance_stays(world: World) -> None:
    tenets = TenetsStore(world.client.client, TABLE, now=lambda: AT)
    accepted = tenets.draft(WS, CONN, RECORD, author=AGENT, run_id='01JD3R4NZXQ7Y2W8K4M6P9T0AZ')
    assert accepted is not None
    tenets.accept(WS, CONN, accepted.version, ADMIN)
    store = ProposingTenetsStore(world.client.client, TABLE, now=lambda: AT, writer=_writer(world))
    drafted = store.draft(WS, CONN, RECORD, author=AGENT, run_id=RUN)
    assert drafted is not None
    assert (drafted.version, drafted.status, drafted.run_id) == (2, 'draft', RUN)
    assert store.draft(WS, CONN, RECORD, author=AGENT, run_id=RUN) is None   # (once a run)
    assert tenets.head(WS, CONN).accepted_version == 1
    _counters_only_moved(world)


def test_a_pack_refresh_writes_its_rows_through_the_writer_and_its_objects_itself(world: World) -> None:
    store = ProposingPackStore(world.client.client, TABLE, world.workspace, now=lambda: AT, writer=_writer(world),
                               run_id=RUN)
    assert store.claim_run(WS, CONN, RUN, packages=[WEB], unreadable=[]) is True
    pack = reduce_package(WEB, [Note('convention', WEB, 'Two spaces.', (SHA_A,), 'style')])
    version = store.publish(WS, CONN, pack, author=AGENT, reason='refresh', built_from=SHA_A)
    store.record_outcome(WS, CONN, RUN, WEB, drafted=True)
    assert (version.version, version.status, version.author) == (1, 'draft', 'understander-1')
    rows = _repo_rows(world)
    assert rows['KPACK#packages=2Fweb']['versions']['N'] == '1'
    assert rows[f'KPACKRUN#{RUN}']['drafted']['SS'] == [WEB]
    assert store.claim_run(WS, CONN, RUN, packages=[WEB], unreadable=[]) is False
    _counters_only_moved(world)


@pytest.mark.parametrize(('op', 'fields'), [
    (wire.TENETS_DRAFT, {'record': RECORD}),
    (wire.PACK_COUNT, {'package': WEB}),
    (wire.PACK_CLAIM, {'packages': [WEB], 'unreadable': []}),
    (wire.PACK_OUTCOME, {'package': WEB, 'drafted': True}),
])
@pytest.mark.parametrize(('connection', 'run_id'), [(OTHER, RUN), (CONN, '01JD3R4NZXQ7Y2W8K4M6P9T0AC')],
                         ids=['another connection', 'no such run'])
def test_a_request_of_a_run_that_is_not_the_connections_writes_nothing(world: World, op: str, fields: dict[str, Any],
                                                                      connection: str, run_id: str) -> None:
    author = Actor('understander-1', 'agent', connection=connection)
    found = answer(knowledge_request(op, WS, connection, run_id, author=author, **fields), world.client, TABLE)
    assert (found['ok'], found['error']['type']) == (False, 'ProposalRefused')
    assert world.client.writes == []


def test_a_pack_edit_and_another_connections_author_are_refused(world: World) -> None:
    base = {'package': WEB, 'version': 1, 'built_from': SHA_A, 'base_version': 0, 'flagged': 0}
    edit = answer(knowledge_request(wire.PACK_VERSION, WS, CONN, RUN, author=AGENT, reason='edit', **base),
                  world.client, TABLE)
    stranger = answer(knowledge_request(wire.TENETS_DRAFT, WS, CONN, RUN, record=RECORD,
                                        author=Actor('understander-1', 'agent', connection=OTHER)), world.client, TABLE)
    assert [edit['ok'], stranger['ok']] == [False, False]
    assert world.client.writes == []


def test_a_persons_draft_is_never_sent() -> None:
    with pytest.raises(ProposalRefused):
        knowledge_request(wire.TENETS_DRAFT, WS, CONN, RUN, record=RECORD, author=ADMIN)


def test_the_writers_pack_store_names_no_bucket(world: World) -> None:
    """(the writer makes rows only: a publish there, which writes objects, has nowhere to write them)"""
    store = PackStore(world.client.client, TABLE, WorkspaceStore(None, ''))
    assert store.next_version(WS, CONN, WEB) == 1
