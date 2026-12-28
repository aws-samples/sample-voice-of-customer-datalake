"""voc-adoption-rollup (jobs/adoption_rollup/handler.py) on moto tables: what it reads (projected Queries only, never a
Scan, never a feedback item), what it writes (one ADOPTION item per scope and day, nothing else) and a rebuild's
idempotence."""
from __future__ import annotations

from collections.abc import Iterator
from datetime import UTC, datetime
from types import SimpleNamespace
from typing import Any
from unittest.mock import patch

import boto3
import pytest
from botocore.exceptions import ClientError
from moto import mock_aws

from jobs.adoption_rollup import handler
from jobs.adoption_rollup.handler import Rollup, RollupIncomplete, handle_event
from shared.indexes import AGENTS_LISTING_INDEX, CONVERSATIONS_BY_KIND_INDEX
from shared.migration_freeze import FREEZE_KEY
from shared.migration_mark import MARK_KEY
from shared.tables import env_tables
from shared.test.moto_tables import create_pk_sk_table, create_table_with_gsi1

ACME = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
BIRCH = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9'
GONE = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7DA'
NOW = datetime(2026, 11, 21, 3, 5, tzinfo=UTC)
PROJECT_IDS = {'deployment': 'proj_000000000000000000000001', ACME: 'proj_000000000000000000000002',
               'deleted': 'proj_000000000000000000000003'}


def _conversations_table(resource: Any) -> Any:
    return resource.create_table(
        TableName='conversations', BillingMode='PAY_PER_REQUEST',
        KeySchema=[{'AttributeName': 'pk', 'KeyType': 'HASH'}, {'AttributeName': 'sk', 'KeyType': 'RANGE'}],
        AttributeDefinitions=[{'AttributeName': name, 'AttributeType': 'S'}
                              for name in ('pk', 'sk', 'kind', 'updated_at')],
        GlobalSecondaryIndexes=[{'IndexName': CONVERSATIONS_BY_KIND_INDEX,
                                 'KeySchema': [{'AttributeName': 'kind', 'KeyType': 'HASH'},
                                               {'AttributeName': 'updated_at', 'KeyType': 'RANGE'}],
                                 'Projection': {'ProjectionType': 'INCLUDE', 'NonKeyAttributes': ['message_count']}}])


def _seed(tables: dict[str, Any]) -> None:
    workspaces, projects = tables['workspaces'], tables['projects']
    for ws, status in ((ACME, 'active'), (BIRCH, 'active'), (GONE, 'deleting')):
        workspaces.put_item(Item={'pk': 'WORKSPACES', 'sk': f'{ws}#{ws}', 'workspace_id': ws, 'status': status,
                                  'name': f'Example {ws[-2:]}'})
    deployment, acme, deleted = PROJECT_IDS['deployment'], PROJECT_IDS[ACME], PROJECT_IDS['deleted']
    projects.put_item(Item={'pk': 'PROJECT_IDS', 'sk': deployment, 'created_at': '2026-10-01T00:00:00+00:00'})
    projects.put_item(Item={'pk': 'PROJECT_IDS', 'sk': deleted, 'deleted_at': '2026-11-01T00:00:00+00:00'})
    projects.put_item(Item={'pk': f'WS#{ACME}#PROJECT_IDS', 'sk': acme})
    rows = {
        f'PROJECT#{deployment}': [
            {'sk': 'META', 'created_at': '2026-10-01T00:00:00+00:00', 'name': 'Secret plan', 'owner_email': 'a@x.io'},
            {'sk': f'PRD#{deployment}a', 'document_type': 'prd', 'created_at': '2026-10-08T00:00:00+00:00',
             'job_id': 'j1', 'content': 'Long customer text'},
            {'sk': 'DOC#dec1', 'document_type': 'decision', 'created_at': '2026-11-02T00:00:00+00:00',
             'decision': {'verdict': 'pursue', 'decided_at': '2026-11-02T00:00:00+00:00', 'rationale': 'Because',
                          'evidence': {'document_ids': [], 'feedback_ids': ['fb1']}}},
        ],
        f'WS#{ACME}#PROJECT#{acme}': [
            {'sk': 'META', 'created_at': '2026-11-03T00:00:00+00:00'},
            {'sk': 'PERSONA#p1', 'created_at': '2026-11-04T00:00:00+00:00', 'name': 'Ana'},
        ],
        f'PROJECT#{deleted}': [{'sk': 'META', 'created_at': '2026-11-01T00:00:00+00:00'}],
    }
    for pk, items in rows.items():
        for item in items:
            projects.put_item(Item={'pk': pk, **item})
    conversations = tables['conversations']
    for pk, updated in (('USER#sub-ada', '2026-11-02T10:00:00+00:00'), ('USER#sub-bob', '2026-10-02T10:00:00+00:00'),
                        (f'WS#{ACME}#USER#sub-ada', '2026-11-05T10:00:00+00:00'),
                        (f'WS#{BIRCH}#USER#sub-bea', '2026-11-05T10:00:00+00:00')):
        conversations.put_item(Item={'pk': pk, 'sk': f'CONV#{updated}', 'kind': 'assistant', 'updated_at': updated,
                                     'title': 'private', 'message_count': 3})
    agents = tables['agents']
    agents.put_item(Item={'pk': 'AGENT#ag1', 'sk': 'META', 'gsi1pk': 'AGENTS', 'gsi1sk': 'Scout', 'instructions': 'x'})
    for run, started in (('r1', '2026-11-01T00:00:00+00:00'), ('r2', '2026-10-01T00:00:00+00:00')):
        agents.put_item(Item={'pk': 'AGENT#ag1', 'sk': f'RUN#{run}', 'started_at': started, 'status': 'succeeded'})
    # 8.00.00: Acme's own agent with two runs in November, in its keys (W1); none in Birch.
    agents.put_item(Item={'pk': f'WS#{ACME}#AGENT#ag2', 'sk': 'META', 'gsi1pk': f'WS#{ACME}#AGENTS', 'gsi1sk': 'Ws'})
    for run in ('r3', 'r4'):
        agents.put_item(Item={'pk': f'WS#{ACME}#AGENT#ag2', 'sk': f'RUN#{run}',
                              'started_at': '2026-11-06T00:00:00+00:00', 'status': 'succeeded'})


@pytest.fixture
def tables() -> Iterator[dict[str, Any]]:
    with mock_aws():
        resource = boto3.resource('dynamodb', region_name='us-east-1')
        made = {'aggregates': create_pk_sk_table('aggregates', resource),
                'projects': create_pk_sk_table('projects', resource),
                'workspaces': create_pk_sk_table('workspaces', resource),
                'conversations': _conversations_table(resource),
                'agents': create_table_with_gsi1(resource, 'agents', AGENTS_LISTING_INDEX)}
        _seed(made)
        yield made


def _rollup(tables: dict[str, Any], **overrides: Any) -> Rollup:
    return Rollup(aggregates=tables['aggregates'], projects=tables['projects'], workspaces=tables['workspaces'],
                  conversations=tables['conversations'], agents=tables['agents'], now=lambda: NOW, **overrides)


def _written(tables: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {item['pk']: item for item in tables['aggregates'].scan()['Items']}


def test_one_item_per_active_scope_under_its_fixed_key_with_no_ttl(tables):
    assert handle_event({'mode': 'scheduled'}, _rollup(tables)) == {'scopes': 3, 'written': 3, 'partial': 0,
                                                                   'kept': 0}
    written = _written(tables)
    assert set(written) == {'ADOPTION#ROLLUP', f'WS#{ACME}#ADOPTION#ROLLUP', f'WS#{BIRCH}#ADOPTION#ROLLUP'}
    assert {item['sk'] for item in written.values()} == {'latest'}
    assert not any('ttl' in item for item in written.values())


def test_the_deployment_counts_its_live_projects_conversations_and_agent_runs(tables):
    handle_event({}, _rollup(tables))
    item = _written(tables)['ADOPTION#ROLLUP']
    months = item['months']
    assert (item['first_month'], item['last_month'], item['projects'], item['complete']) == (
        '2024-12', '2026-11', 1, True)
    assert months['2026-10']['projects_started'] == 1
    assert months['2026-10']['artifacts'] == {'prd': {'ai': 1}}
    assert months['2026-11']['decisions'] == {'pursue': 1}
    assert (months['2026-11']['assistant_conversations'], months['2026-10']['assistant_conversations']) == (1, 1)
    assert (months['2026-11']['agent_runs'], item['agent_runs_counted']) == (1, True)


def test_a_workspace_counts_only_its_own_including_its_agents_runs(tables):
    handle_event({}, _rollup(tables))
    written = _written(tables)
    item = written[f'WS#{ACME}#ADOPTION#ROLLUP']
    assert item['months']['2026-11'] == {'projects_started': 1, 'with': {'personas': 1},
                                         'artifacts': {'personas': {'ai': 1}}, 'assistant_conversations': 1,
                                         'agent_runs': 2}
    assert item['agent_runs_counted'] is True
    # Birch has no agent: it counts none of Acme's or the deployment's runs; the deployment none of Acme's.
    assert 'agent_runs' not in written[f'WS#{BIRCH}#ADOPTION#ROLLUP']['months'].get('2026-11', {})
    assert written['ADOPTION#ROLLUP']['months']['2026-11']['agent_runs'] == 1


def test_the_items_hold_no_name_text_or_person(tables):
    handle_event({}, _rollup(tables))
    text = repr(_written(tables))
    for value in ('Secret plan', 'a@x.io', 'Long customer text', 'Because', 'fb1', 'Ana', 'sub-ada', 'private'):
        assert value not in text


def test_a_rebuild_the_same_day_writes_the_same_items(tables):
    handle_event({}, _rollup(tables))
    first = _written(tables)
    handle_event({}, _rollup(tables))
    second = _written(tables)
    for item in (*first.values(), *second.values()):
        item.pop('rolled_up_at')
    assert first == second


def test_it_only_queries_the_four_tables_and_only_puts_to_the_aggregates(tables):
    """Each table the rollup is handed exposes the one call it may make: a Scan, a GetItem or any write to a read
    table, or a read of voc-aggregates, would raise AttributeError (voc-workspaces' two GetItems: the migration's
    freeze row, then the cut-over's mark, 7.581.00, each key checked). No feedback table is handed to it at all."""
    queried: list[str] = []
    read: list[dict] = []

    def only_queries(table: Any) -> SimpleNamespace:
        def query(**kwargs: Any) -> Any:
            queried.append(table.name)
            return table.query(**kwargs)

        return SimpleNamespace(query=query, name=table.name)

    def freeze_read(**request: Any) -> Any:
        # voc-workspaces' GetItems: the migration's freeze row (3h-M3s-6), then the mark (7.581.00), no other key.
        read.append(request['Key'])
        assert request['Key'] in (FREEZE_KEY, MARK_KEY)
        return tables['workspaces'].get_item(**request)

    workspaces = SimpleNamespace(**vars(only_queries(tables['workspaces'])), get_item=freeze_read)
    rollup = Rollup(aggregates=SimpleNamespace(put_item=tables['aggregates'].put_item, name='aggregates'),
                    projects=only_queries(tables['projects']), workspaces=workspaces,
                    conversations=only_queries(tables['conversations']), agents=only_queries(tables['agents']),
                    now=lambda: NOW)
    assert handle_event({}, rollup)['written'] == 3
    assert set(queried) == {'projects', 'workspaces', 'conversations', 'agents'}
    assert read == [FREEZE_KEY, MARK_KEY]


def test_every_project_query_is_projected(tables):
    calls: list[dict[str, Any]] = []
    real = tables['projects'].query

    def query(**kwargs: Any) -> Any:
        calls.append(kwargs)
        return real(**kwargs)

    with patch.object(tables['projects'], 'query', query):
        handle_event({}, _rollup(tables))
    assert calls
    assert all(call.get('Select') == 'SPECIFIC_ATTRIBUTES' and call.get('ProjectionExpression') for call in calls)


def test_a_scope_aws_refuses_is_not_written_and_the_run_raises_after_the_others(tables):
    real = tables['projects'].query

    def query(**kwargs: Any) -> Any:
        if str(kwargs.get('ExpressionAttributeValues', {}).get(':p', '')).startswith(f'WS#{ACME}#'):
            raise ClientError({'Error': {'Code': 'AccessDeniedException', 'Message': 'no'}}, 'Query')
        return real(**kwargs)

    with patch.object(tables['projects'], 'query', query), pytest.raises(RollupIncomplete) as raised:
        handle_event({}, _rollup(tables))
    assert raised.value.scopes == {ACME: 'AccessDeniedException'}
    assert f'WS#{ACME}#ADOPTION#ROLLUP' not in _written(tables)
    assert 'ADOPTION#ROLLUP' in _written(tables)


def test_out_of_time_the_first_scope_is_written_partial_and_the_rest_handed_over(tables):
    """(8.00.00) The deployment had the whole invocation: it is written partial; the workspaces are not left to the
    next day, they are handed over to a new invocation, from the first of them."""
    handed: list[dict[str, Any]] = []
    with patch.object(handler, 'RESERVE_SECONDS', 0.0):
        outcome = handle_event({}, _rollup(tables, remaining=lambda: 0.0, hand_over=handed.append))
    complete = {item['pk']: item['complete'] for item in _written(tables).values()}
    assert complete == {'ADOPTION#ROLLUP': False}
    assert handed == [{'mode': 'continue', 'from': ACME, 'hand_overs': 1}]
    assert outcome['handed_over'] == ACME


def test_a_run_cut_short_keeps_the_last_complete_figures(tables):
    """Review round 1 (F4, Q20): a partial run never replaces a complete item; the next full run does."""
    handle_event({}, _rollup(tables))
    before = _written(tables)
    with patch.object(handler, 'RESERVE_SECONDS', 0.0):
        outcome = handle_event({}, _rollup(tables, remaining=lambda: 0.0, hand_over=lambda _event: None))
    assert (outcome['kept'], outcome['written'], outcome['handed_over']) == (1, 0, ACME)
    after = _written(tables)
    assert after['ADOPTION#ROLLUP'] == before['ADOPTION#ROLLUP']
    assert after['ADOPTION#ROLLUP']['complete'] is True


def test_an_invocation_has_one_deadline():
    """F9 (7.71.01), F2 (7.71.03): no per-scope share of the time; a scope may use its invocation's whole time, and
    the deadline still stops it (since 8.00.00 the scopes after it are handed over: test_adoption_rollup_hand_over.py)."""
    ticks = iter([0.0, 150.0, 181.0])
    rollup = Rollup(aggregates=None, projects=None, workspaces=None, conversations=None, agents=None,
                    remaining=lambda: 180.0 + handler.RESERVE_SECONDS, monotonic=lambda: next(ticks))
    clock = handler._Clock(rollup)
    assert clock.has_time()      # at 150 s of 180
    assert not clock.has_time()  # at 181 s


def test_the_handler_needs_every_table(monkeypatch):
    for name in ('AGGREGATES_TABLE', 'PROJECTS_TABLE', 'WORKSPACES_TABLE', 'CONVERSATIONS_TABLE', 'AGENTS_TABLE'):
        monkeypatch.delenv(name, raising=False)
    with pytest.raises(Exception, match='Missing table configuration'):
        env_tables(handler._TABLE_ENVS)
