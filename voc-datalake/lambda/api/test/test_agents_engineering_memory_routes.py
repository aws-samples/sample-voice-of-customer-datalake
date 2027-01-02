"""The agents' memory curated by a person (8.00.00, G204): ``/agents/engineering/memory/<connection>…``
(shared/agents_engineering_memory_routes.py over engineering/agent_memory/store.py and retention.py).

An administrator of the scope reads a stored connection's memories, writes one (approved at once), approves a draft,
edits (a new version, the old one kept: D1), forgets and restores; the retention pass forgets what is past its review
and deletes nothing. Each write has its audit row (who, what, the ids: never the statement); a refused request writes
nothing, the audit included. Anyone but an administrator acting for themselves gets 403.
"""
from __future__ import annotations

from collections.abc import Iterator
from datetime import UTC, datetime
from typing import Any

import pytest
from agents_handler_fixtures import ADMIN, USER
from agents_handler_fixtures import call as _call
from engineering_skills_fixtures import DELEGATED_ADMIN, engineering_skills

from engineering.agent_memory.model import MemoryInput, Provenance, Scope
from engineering.agent_memory.repository import RepositoryEntry
from engineering.agent_memory.store import AgentMemoryStore
from engineering.board.test.table import TABLE
from engineering.knowledge.store import Actor
from shared import agents_store
from shared.engineering_agent_runs import connection_key

CONN = 'conn-harbor'
MEMORY = f'/agents/engineering/memory/{CONN}'
WS = 'default'
REPOSITORY = Scope('repository', CONN)
MEMBER = Actor('member-sub', 'person')


@pytest.fixture
def client(monkeypatch: pytest.MonkeyPatch) -> Iterator[Any]:
    """The tables on moto with the module on, and the connection stored in the deployment's scope."""
    with engineering_skills(monkeypatch) as (found, _skills):
        agents_store.require_agents_table().put_item(Item={**connection_key(CONN), 'repository': 'example-org/harbor',
                                                           'host': 'github', 'default_branch': 'main'})
        yield found


def _store(client: Any, memory_id: str, now: datetime | None = None) -> AgentMemoryStore:
    return AgentMemoryStore(client, TABLE, is_user=lambda _person: True,
                            now=(lambda: now) if now else (lambda: datetime.now(UTC)), new_id=lambda: memory_id)


def _draft(client: Any, memory_id: str = 'amem_0000000000000002', now: datetime | None = None) -> None:
    """A member's repository memory: a draft, which only an administrator approves."""
    _store(client, memory_id, now).write_agent_memory(WS, REPOSITORY, MemoryInput(
        subject='review habit', kind='reviewer_preference', statement='Reviewers want short commits.',
        provenance=Provenance(person=MEMBER.id)), by=MEMBER, review_texts=())


def _audit() -> list[dict[str, Any]]:
    table = agents_store.require_agents_table()
    return [item for item in table.scan()['Items'] if item['pk'] == 'AUDIT#engineering']


def _rows(client: Any) -> int:
    return client.scan(TableName=TABLE, Select='COUNT')['Count']


def _write(lambda_context: Any, claims: dict[str, Any] = ADMIN, **body: Any) -> tuple[int, dict[str, Any]]:
    return _call(lambda_context, 'POST', MEMORY, claims=claims, body={
        'scope': 'repository', 'subject': 'test runner', 'kind': 'convention',
        'statement': 'Tests run in a container.', **body})


@pytest.mark.usefixtures('client')
def test_an_administrators_memory_is_approved_at_once_and_audited_without_its_statement(lambda_context: Any) -> None:
    status, answer = _write(lambda_context)
    assert status == 201, answer
    memory = answer['memory']
    assert (memory['status'], memory['approved_version'], memory['statement']) == (
        'active', 1, 'Tests run in a container.')
    status, listed = _call(lambda_context, 'GET', MEMORY)
    assert status == 200, listed
    assert [m['memory_id'] for m in listed['scopes'][0]['memories']] == [memory['memory_id']]
    (row,) = _audit()
    assert (row['kind'], row['status'], row['actor'], row['connection'], row['scope']) == (
        'agent_memory.write', 'done', ADMIN['sub'], CONN, 'repository')
    assert 'Tests run' not in str(row)


def test_a_draft_is_approved_and_an_edit_is_a_new_version_the_old_one_kept(lambda_context: Any, client: Any) -> None:
    _draft(client)
    memory_id = 'amem_0000000000000002'
    status, listed = _call(lambda_context, 'GET', MEMORY)
    assert (status, listed['pending']) == (200, 1)
    status, approved = _call(lambda_context, 'POST', f'{MEMORY}/{memory_id}/approve',
                             body={'scope': 'repository', 'version': 1})
    assert (status, approved['memory']['status'], approved['memory']['approved_version']) == (200, 'active', 1)
    status, edited = _call(lambda_context, 'POST', f'{MEMORY}/{memory_id}/edit',
                           body={'scope': 'repository', 'base_version': 1, 'statement': 'Reviewers want one commit.'})
    assert (status, edited['memory']['latest_version'], edited['memory']['statement']) == (
        200, 2, 'Reviewers want one commit.')
    status, detail = _call(lambda_context, 'GET', f'{MEMORY}/{memory_id}', query={'scope': 'repository'})
    assert status == 200, detail
    assert [(v['version'], v['statement']) for v in detail['versions']] == [
        (1, 'Reviewers want short commits.'), (2, 'Reviewers want one commit.')]
    # (a person's versions name no run step or commit)
    assert {(v['provenance']['step'], v['provenance']['commit']) for v in detail['versions']} == {(None, None)}


def test_a_runs_repository_memory_shows_the_step_and_the_commit_that_wrote_it(lambda_context: Any,
                                                                              client: Any) -> None:
    # (8.00.00: a flow's memory write of scope repo records its run, step and commit on the version)
    run_id, commit = '01JD0000000000000000000000', 'a1' * 20
    (saved,) = _store(client, 'amem_0000000000000003').remember_repository(
        WS, CONN, [RepositoryEntry('build', 'The build is make.')], run_id=run_id, step='memory', commit=commit)
    status, detail = _call(lambda_context, 'GET', f'{MEMORY}/{saved.memory_id}', query={'scope': 'repository'})
    assert status == 200, detail
    (version,) = detail['versions']
    assert version['provenance'] == {'run_id': run_id, 'task_id': None, 'comment_url': None, 'person': None,
                                     'step': 'memory', 'commit': commit}


def test_forget_and_restore_archive_and_bring_back_never_delete(lambda_context: Any, client: Any) -> None:
    memory_id = _write(lambda_context)[1]['memory']['memory_id']
    rows = _rows(client)
    status, forgot = _call(lambda_context, 'POST', f'{MEMORY}/{memory_id}/forget', body={'scope': 'repository'})
    assert (status, forgot['memory']['status']) == (200, 'archived')
    status, back = _call(lambda_context, 'POST', f'{MEMORY}/{memory_id}/restore', body={'scope': 'repository'})
    assert (status, back['memory']['status']) == (200, 'active')
    assert _rows(client) > rows   # (two log rows more: nothing removed)


def test_the_retention_pass_previews_then_forgets_what_is_past_its_review_and_deletes_nothing(
        lambda_context: Any, client: Any) -> None:
    _draft(client, 'amem_0000000000000009', now=datetime(2025, 1, 6, tzinfo=UTC))
    rows = _rows(client)
    status, preview = _call(lambda_context, 'POST', f'{MEMORY}/retention', body={'apply': False})
    assert status == 200, preview
    assert ([(d['memory_id'], d['due']) for d in preview['due']], preview['hidden']) == (
        [('amem_0000000000000009', 'unapproved_draft')], [])
    assert (_rows(client), _audit()) == (rows, [])
    status, applied = _call(lambda_context, 'POST', f'{MEMORY}/retention', body={'apply': True})
    assert (status, applied['hidden'], applied['more']) == (200, ['amem_0000000000000009'], False)
    detail = _call(lambda_context, 'GET', f'{MEMORY}/amem_0000000000000009', query={'scope': 'repository'})[1]
    assert detail['memory']['status'] == 'archived'
    assert _rows(client) > rows
    assert [row['kind'] for row in _audit()] == ['agent_memory.retention']


@pytest.mark.usefixtures('client')
def test_a_refused_write_writes_nothing_the_audit_included(lambda_context: Any) -> None:
    status, _answer = _call(lambda_context, 'POST', f'{MEMORY}/amem_0000000000000001/forget',
                            body={'scope': 'repository'})
    assert status == 404
    assert _audit() == []


@pytest.mark.usefixtures('client')
@pytest.mark.parametrize('route', ['/agents/engineering/memory/conn-other',
                                   '/agents/engineering/memory/conn-other/amem_0000000000000001'])
def test_a_connection_the_scope_does_not_hold_is_404(lambda_context: Any, route: str) -> None:
    assert _call(lambda_context, 'GET', route, query={'scope': 'repository'})[0] == 404


@pytest.mark.usefixtures('client')
@pytest.mark.parametrize('body', [{'scope': 'person'}, {'scope': 'role'}, {'scope': 'role', 'role': 'nobody'},
                                  {'review_by': 'soon'}, {'statement': 7}, {'extra': 1}],
                         ids=['a person scope', 'a role scope with no role', 'an unknown role', 'a bad day',
                              'a statement that is no text', 'an extra field'])
def test_a_body_off_its_shape_is_400(lambda_context: Any, body: dict[str, Any]) -> None:
    assert _write(lambda_context, **body)[0] == 400
    assert _audit() == []


@pytest.mark.usefixtures('client')
@pytest.mark.parametrize('claims', [USER, DELEGATED_ADMIN], ids=['plain user', 'MCP credential of an admin'])
def test_every_route_is_403_for_anyone_but_an_administrator(lambda_context: Any, claims: dict[str, Any]) -> None:
    assert _call(lambda_context, 'GET', MEMORY, claims=claims)[0] == 403
    assert _write(lambda_context, claims)[0] == 403
    assert _call(lambda_context, 'POST', f'{MEMORY}/retention', claims=claims, body={'apply': True})[0] == 403
