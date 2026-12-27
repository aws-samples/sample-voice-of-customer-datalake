"""voc-retention's memory_sources (8.00.00, W7b item 6), on moto: the reviews a memory written before 8.00.00 cites,
from what it was learned from: a session (its owner's, by the memory's partition or its extraction cursor, in the
memory's own scope), an agent run's journal (the deployment's alone), nothing for an import or a source it cannot
read."""
from __future__ import annotations

from collections.abc import Iterator
from typing import Any

import boto3
import pytest
from moto import mock_aws

from jobs.retention.memory_sources import memory_cited_ids
from shared.ws_repo import WorkspaceScope

WS = WorkspaceScope('ws_01JD0000000000000000000000')


def _table(name: str) -> Any:
    return boto3.resource('dynamodb', region_name='us-east-1').create_table(
        TableName=name, BillingMode='PAY_PER_REQUEST',
        KeySchema=[{'AttributeName': 'pk', 'KeyType': 'HASH'}, {'AttributeName': 'sk', 'KeyType': 'RANGE'}],
        AttributeDefinitions=[{'AttributeName': 'pk', 'AttributeType': 'S'},
                              {'AttributeName': 'sk', 'AttributeType': 'S'}])


@pytest.fixture
def tables() -> Iterator[dict[str, Any]]:
    with mock_aws():
        yield {'memory': _table('memory'), 'conversations': _table('conversations'), 'agents': _table('agents')}


def _session(sources: list[Any], pk: str = 'MEM#user#alice') -> dict[str, Any]:
    return {'pk': pk, 'sk': 'MEM#m1', 'sources': sources}


def test_a_personal_memorys_session_is_its_owners_and_its_citations_are_read(tables: dict[str, Any]) -> None:
    tables['conversations'].put_item(Item={'pk': 'USER#alice', 'sk': 'CONV#s1', 'title': 'About [fb:r1]',
                                           'messages_json': '[{"feedback_id": "r2"}, {"feedback_id": "r1"}]'})
    assert memory_cited_ids(tables, _session([{'type': 'session', 'ref': 's1'}]), None) == ['r2', 'r1']


def test_a_company_memorys_session_is_its_cursors_owners(tables: dict[str, Any]) -> None:
    tables['memory'].put_item(Item={'pk': 'MEMCURSOR', 'sk': 'SESSION#s2', 'owner_sub': 'bob'})
    tables['conversations'].put_item(Item={'pk': 'USER#bob', 'sk': 'CONV#s2', 'messages': 'Seen [fb:r3]'})
    assert memory_cited_ids(tables, _session([{'type': 'session', 'ref': 's2'}], pk='MEM#company'), None) == ['r3']


def test_a_session_with_no_owner_or_no_stored_conversation_cites_nothing(tables: dict[str, Any]) -> None:
    company = _session([{'type': 'session', 'ref': 'gone'}], pk='MEM#company')
    assert memory_cited_ids(tables, company, None) == []   # (no cursor: no owner)
    assert memory_cited_ids(tables, _session([{'type': 'session', 'ref': 'gone'}]), None) == []   # (no conversation)
    without = {'memory': tables['memory'], 'agents': tables['agents']}
    tables['conversations'].put_item(Item={'pk': 'USER#alice', 'sk': 'CONV#s1', 'title': '[fb:r1]'})
    assert memory_cited_ids(without, _session([{'type': 'session', 'ref': 's1'}]), None) == []


def test_a_workspace_memory_reads_its_owners_session_in_the_workspace(tables: dict[str, Any]) -> None:
    tables['conversations'].put_item(Item={'pk': 'USER#carol', 'sk': 'CONV#s3', 'title': 'Deployment [fb:no]'})
    tables['conversations'].put_item(Item={'pk': WS.key('USER', 'carol'), 'sk': 'CONV#s3', 'title': 'Here [fb:r4]'})
    row = _session([{'type': 'session', 'ref': 's3'}], pk=f'{WS.prefix}MEM#user#carol')
    assert memory_cited_ids(tables, row, WS) == ['r4']
    tables['memory'].put_item(Item={'pk': WS.key('MEMCURSOR'), 'sk': 'SESSION#s3', 'owner_sub': 'carol'})
    assert memory_cited_ids(tables, _session([{'type': 'session', 'ref': 's3'}], pk=WS.key('MEM', 'company')),
                            WS) == ['r4']


def test_an_agent_runs_journal_is_read_once_each_for_the_deployment_alone(tables: dict[str, Any]) -> None:
    for seq, summary in enumerate(('Read [fb:r5]', 'Then [fb:r6] and [fb:r5]', 'Nothing cited')):
        tables['agents'].put_item(Item={'pk': 'RUN#run1', 'sk': f'EVT#{seq:04d}', 'kind': 'step', 'summary': summary})
    row = _session([{'type': 'agent_run', 'ref': 'run1'}, {'type': 'agent_run', 'ref': 'run1'}], pk='MEM#company')
    assert memory_cited_ids(tables, row, None) == ['r5', 'r6']
    assert memory_cited_ids(tables, row, WS) == []   # (no workspace run is learned from)
    assert memory_cited_ids({'memory': tables['memory']}, row, None) == []   # (no agents table)


@pytest.mark.parametrize('sources', [None, 'session', [], [{'type': 'import', 'ref': 'doc.pdf'}],
                                     ['s1', {'type': 'session'}, {'type': 'session', 'ref': ''},
                                      {'type': 'session', 'ref': 7}]])
def test_an_import_a_malformed_source_or_none_cites_nothing(tables: dict[str, Any], sources: Any) -> None:
    tables['conversations'].put_item(Item={'pk': 'USER#alice', 'sk': 'CONV#s1', 'title': '[fb:r1]'})
    assert memory_cited_ids(tables, _session(sources), None) == []
