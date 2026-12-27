"""A person's curation through the Agents API (8.00.00, G204): a connection's accepted skill version promoted to the
shared skill (a proposal, never applied), a knowledge pack edited (a new draft whose author is the administrator), a
live run's caps raised (through voc-engineering-start, held to the deployment's caps) and the cross-run Learn pass
started by hand (refused while it is off or ran this week). Each write has its audit row; a refused one writes nothing.
"""
from __future__ import annotations

import io
import json
from collections.abc import Iterator
from typing import Any
from unittest.mock import MagicMock, patch

import boto3
import pytest
from agents_handler_fixtures import ADMIN, USER
from agents_handler_fixtures import call as _call
from engineering_skills_fixtures import CONN, DELEGATED_ADMIN, PERSON, WS, engineering_skills

from engineering.board.test.table import TABLE
from engineering.knowledge.notes import Note
from engineering.knowledge.reduce import reduce_package
from engineering.knowledge.store import PackStore
from engineering.skills.model import Reason
from engineering.skills.store import SHARED, SkillStore
from engineering.skills.test.fixtures import FLAKY, INSTRUCTIONS, content
from engineering.workspace.store import WorkspaceStore
from shared import agents_store
from shared.engineering_agent_runs import connection_key

BUCKET = 'voc-eng-workspace-test'
RUN = '01JDA7K3M9Q2R5T8V0W4X6Y1A1'
COMMIT = 'c' * 40
PROMOTE = '/agents/engineering/skills/fixer/versions/1/promote'
EDIT = f'/agents/engineering/knowledge/{CONN}/=2E/versions/1/edit'
GENERAL = {'expected_shared': 0, 'instructions': 'Fix the bug the task names, with a failing test first.',
           'examples': [{'situation': 'A report with no steps', 'action': 'Ask the reporter for them'}],
           'summary': 'The shared Fixer'}


@pytest.fixture
def world(monkeypatch: pytest.MonkeyPatch) -> Iterator[tuple[Any, SkillStore, MagicMock]]:
    """The tables and the workspace bucket on moto with the module on, the connection stored, and the start function
    a double answering each action as voc-engineering-start does once it acted."""
    with engineering_skills(monkeypatch) as (client, skills):
        agents_store.require_agents_table().put_item(Item={**connection_key(CONN), 'repository': 'example-org/harbor',
                                                           'host': 'github', 'default_branch': 'main'})
        s3 = boto3.client('s3', region_name='us-east-1')
        s3.create_bucket(Bucket=BUCKET)
        monkeypatch.setenv('ENGINEERING_WORKSPACE_BUCKET', BUCKET)
        monkeypatch.setenv('ENGINEERING_START_FUNCTION', 'voc-engineering-start')
        start = MagicMock(name='start')
        start.invoke.side_effect = _started
        with patch('shared.aws.get_s3_client', return_value=s3), \
                patch('shared.agents_engineering_caps_routes._start_client', return_value=start), \
                patch('shared.agents_engineering_learn_routes._start_client', return_value=start):
            yield client, skills, start


def _started(**request: Any) -> dict[str, Any]:
    payload = json.loads(request['Payload'])
    answers = {'raise_caps': {'run_id': payload.get('run_id'), 'status': 'raised',
                              'caps': {'max_cost_usd': payload.get('max_cost_usd'), 'max_tokens': None},
                              'was': {'max_cost_usd': 10.0, 'max_tokens': None}},
               'learn_now': {'flow': payload.get('flow'), 'week': '2026-W52', 'status': 'asked'}}
    return {'StatusCode': 200, 'Payload': io.BytesIO(json.dumps(answers[payload['action']]).encode())}


def _audit() -> list[tuple[str, str]]:
    items = agents_store.require_agents_table().scan()['Items']
    return sorted((item['kind'], item['status']) for item in items if item['pk'] == 'AUDIT#engineering')


def _accepted(skills: SkillStore) -> None:
    proposed = skills.propose_version(WS, CONN, 'fixer', content(), proposer=PERSON, base=None,
                                      reason=Reason(comment='The harbor Fixer.'))
    skills.accept_version(WS, CONN, 'fixer', proposed.version.version, PERSON)


def test_a_promotion_is_a_shared_proposal_never_applied(lambda_context: Any, world: Any) -> None:
    _client, skills, _start = world
    _accepted(skills)
    status, answer = _call(lambda_context, 'POST', PROMOTE, query={'connection': CONN}, body=GENERAL)
    assert status == 201, answer
    assert (answer['connection'], answer['version']['status']) == ('', 'proposed')
    stored = skills.version(WS, SHARED, 'fixer', 1)
    assert stored.provenance == 'promotion'
    head = skills.head(WS, SHARED, 'fixer')
    assert (head.current_version if head else 0) == 0   # (proposed only: a person accepts it)
    assert _audit() == [('skill.promote', 'done')]


def test_a_promotion_that_copies_the_connections_own_text_is_400_and_writes_nothing(lambda_context: Any,
                                                                                    world: Any) -> None:
    _client, skills, _start = world
    _accepted(skills)
    copied = {**GENERAL, 'instructions': INSTRUCTIONS,
              'examples': [{'situation': FLAKY.situation, 'action': FLAKY.action}]}
    assert _call(lambda_context, 'POST', PROMOTE, query={'connection': CONN}, body=copied)[0] == 400
    assert _audit() == []


@pytest.mark.usefixtures('world')
def test_a_promotion_of_a_version_the_connection_does_not_hold_is_404(lambda_context: Any) -> None:
    assert _call(lambda_context, 'POST', PROMOTE, query={'connection': CONN}, body=GENERAL)[0] == 404
    assert _call(lambda_context, 'POST', PROMOTE, query={'connection': ''}, body=GENERAL)[0] == 400
    assert _audit() == []


def _pack(client: Any) -> None:
    """The root package's pack on the connection, v1, a refresh's draft."""
    packs = PackStore(client, TABLE, WorkspaceStore(boto3.client('s3', region_name='us-east-1'), BUCKET))
    pack = reduce_package('.', [Note('convention', '.', 'The code indents by four spaces.', (COMMIT,), 'indent')])
    packs.publish(WS, CONN, pack, author=PERSON, reason='refresh', built_from=COMMIT)


def test_a_pack_edit_is_a_new_draft_by_the_administrator_on_the_same_commit(lambda_context: Any, world: Any) -> None:
    client, _skills, _start = world
    _pack(client)
    status, answer = _call(lambda_context, 'POST', EDIT, body={
        'edits': [{'kind': 'convention', 'claim': 'The code is formatted by the build.', 'subject': 'format'}]})
    assert status == 201, answer
    version = answer['version']
    assert (version['version'], version['status'], version['author'], version['reason'], version['base_version'],
            version['built_from']) == (2, 'draft', ADMIN['sub'], 'edit', 1, COMMIT)
    assert _audit() == [('knowledge.edit', 'done')]


@pytest.mark.parametrize('body', [{'edits': []}, {'edits': [{'kind': 'nothing', 'claim': 'x'}]},
                                  {'edits': [{'kind': 'convention', 'claim': 7}]},
                                  {'edits': [{'kind': 'convention', 'claim': 'x', 'replaces': 'not-an-id'}]}],
                         ids=['no edit', 'an unknown kind', 'a claim that is no text', 'a replaces off its shape'])
def test_a_pack_edit_off_its_shape_is_400_and_writes_nothing(lambda_context: Any, world: Any,
                                                             body: dict[str, Any]) -> None:
    _pack(world[0])
    assert _call(lambda_context, 'POST', EDIT, body=body)[0] == 400
    assert _audit() == []


def _seed_run(client: Any, cost: float = 10.0) -> None:
    from engineering.runtime.runs import meta_key
    key = meta_key(RUN)
    client.put_item(TableName=TABLE, Item={'pk': {'S': key['pk']}, 'sk': {'S': key['sk']}, 'status': {'S': 'active'},
                                           'max_cost_usd': {'S': str(cost)}})


def test_a_raise_is_asked_of_the_start_function_with_the_person_and_their_reason(lambda_context: Any,
                                                                                 world: Any) -> None:
    client, _skills, start = world
    _seed_run(client)
    status, answer = _call(lambda_context, 'POST', f'/agents/engineering/{RUN}/caps',
                           body={'max_cost_usd': 20, 'reason': 'More room for the fix.'})
    assert status == 200, answer
    sent = json.loads(start.invoke.call_args.kwargs['Payload'])
    assert {name: sent[name] for name in ('action', 'run_id', 'actor', 'max_cost_usd', 'reason')} == {
        'action': 'raise_caps', 'run_id': RUN, 'actor': ADMIN['sub'], 'max_cost_usd': 20.0,
        'reason': 'More room for the fix.'}
    assert answer['ceiling'] == {'max_cost_usd': 50.0, 'max_tokens': 10_000_000}
    assert _audit() == [('run.caps_raised', 'done')]


@pytest.mark.parametrize('body', [{'max_cost_usd': 51, 'reason': 'Why'}, {'max_tokens': 10_000_001, 'reason': 'Why'},
                                  {'max_cost_usd': 20}, {'reason': 'Why'}, {'max_cost_usd': True, 'reason': 'Why'}],
                         ids=["past the deployment's cost cap", "past the deployment's token cap", 'no reason',
                              'no cap', 'a flag'])
def test_a_raise_off_its_shape_or_past_the_deployment_is_400_and_asks_nothing(lambda_context: Any, world: Any,
                                                                              body: dict[str, Any]) -> None:
    client, _skills, start = world
    _seed_run(client)
    assert _call(lambda_context, 'POST', f'/agents/engineering/{RUN}/caps', body=body)[0] == 400
    assert (start.invoke.call_count, _audit()) == (0, [])


def test_a_raise_of_a_run_the_scope_does_not_hold_is_404(lambda_context: Any, world: Any) -> None:
    assert _call(lambda_context, 'POST', f'/agents/engineering/{RUN}/caps',
                 body={'max_cost_usd': 20, 'reason': 'Why'})[0] == 404
    assert world[2].invoke.call_count == 0


def test_a_learn_start_is_handed_to_the_start_function(lambda_context: Any, world: Any) -> None:
    status, answer = _call(lambda_context, 'POST', '/agents/engineering/learn', body={'flow': 'wf_0123456789ab'})
    assert (status, answer['status']) == (202, 'asked')
    sent = json.loads(world[2].invoke.call_args.kwargs['Payload'])
    assert (sent['action'], sent['flow'], sent['actor']) == ('learn_now', 'wf_0123456789ab', ADMIN['sub'])
    assert _audit() == [('learn.started', 'done')]


def test_a_learn_start_is_refused_while_the_pass_is_off(lambda_context: Any, world: Any,
                                                        monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv('ENGINEERING_CROSS_RUN_LEARN', 'off')
    status, answer = _call(lambda_context, 'POST', '/agents/engineering/learn', body={'flow': 'wf_0123456789ab'})
    assert (status, answer['code'], world[2].invoke.call_count, _audit()) == (409, 'learn_off', 0, [])


@pytest.mark.usefixtures('world')
@pytest.mark.parametrize('claims', [USER, DELEGATED_ADMIN], ids=['plain user', 'MCP credential of an admin'])
def test_each_is_403_for_anyone_but_an_administrator(lambda_context: Any, claims: dict[str, Any]) -> None:
    assert _call(lambda_context, 'POST', PROMOTE, query={'connection': CONN}, body=GENERAL, claims=claims)[0] == 403
    assert _call(lambda_context, 'POST', EDIT, body={'edits': []}, claims=claims)[0] == 403
    assert _call(lambda_context, 'POST', f'/agents/engineering/{RUN}/caps', body={'reason': 'Why'},
                 claims=claims)[0] == 403
    assert _call(lambda_context, 'POST', '/agents/engineering/learn', body={'flow': 'f'}, claims=claims)[0] == 403
