"""voc-retention: an erasure by email takes the person off the agents' and workflows' rows that record who created,
saved, paused, archived or started them (VBF-2 part b, TENETS.md D5; jobs/retention/person_fields.py, walked in
board_ballots.py's walk).

End to end in moto (voc-agents with its listing index, as core-stack.ts), the user pool a stand-in:

- an agent's META ``created_by`` / ``updated_by`` / ``paused_by``, a LOG row's ``by`` / ``username``, a RUN row's
  ``requested_by`` and its decision's ``by_sub`` / ``by_username``, a workflow's CURRENT ``created_by`` /
  ``updated_by_username`` / ``archived_by`` / ``saved_by`` / ``saved_by_username`` and a revision's ``saved_by`` /
  ``saved_by_username`` (each row in the store's own shape) are cleared when they name the person (an id removed, a
  name a view shows set to "Team member") (their ``sub`` or their username), every
  other field as it was, on the deployment's rows and on every listed workspace's by the deployment's job, on its own
  workspace's only by a workspace's own job; an archived agent is reached too;
- another person's rows, a namesake's and the heartbeat's ``requested_by`` are left (an account named ``heartbeat``
  too); a rerun finds nothing.
"""
from __future__ import annotations

from collections.abc import Iterator
from typing import Any, Final
from unittest.mock import patch

import boto3
import pytest

from jobs.retention import handler
from jobs.retention.test import test_board_ballots as ballots
from jobs.retention.test.test_board_ballots import ADDRESS, OTHER_ADDRESS, SECOND_JOB, STAMP, _account, _erase
from jobs.retention.test.test_named_workspace_erasure import _job_row as workspace_job_row
from jobs.retention.test.test_project_erasure import _list_workspace
from jobs.retention.test.test_radar_people_fields import _job, erase_in_ws
from jobs.retention.test.test_workspace_erasure import WS, WS_TWO
from shared import agents_store
from shared.test.layout_marks import seed_layout_marks
from shared.test.moto_tables import create_table_with_gsi1
from shared.ws_repo import WORKSPACE_FIELD, scope_from_message

CLEARED: Final = 'agent_people_fields_cleared'
AGENTS_TABLE: Final = 'test-agents-people'
USERNAME: Final = 'avery'
AGENT: Final = 'ag_0000000000a1'
WORKFLOW: Final = 'wf_0000000000a1'
RUN: Final = 'ar_0000000000a1'
LOG_SK: Final = 'LOG#2026-11-20T09:00:00.000000+00:00#0a1b2c3d'

#: The user pool, the handler pointed at it (test_board_ballots.py's fixture).
pool = ballots.pool


@pytest.fixture
def agents(aws) -> Iterator[Any]:
    """voc-agents with its listing index (core-stack.ts), the handler pointed at it."""
    resource = boto3.resource('dynamodb', region_name='us-east-1')
    table = create_table_with_gsi1(resource, AGENTS_TABLE, agents_store.AGENTS_INDEX)
    seed_layout_marks(table)   # (8.00.00, G113) backfilled: no window here starts the layout backfills
    del aws
    with patch.object(handler, 'AGENTS_TABLE', AGENTS_TABLE):
        yield table


def _scope(ws: str | None) -> Any:
    return None if ws is None else scope_from_message({WORKSPACE_FIELD: ws})


def _listing(ws: str | None, kind: str) -> str:
    return kind if ws is None else f'WS#{ws}#{kind}'


def _agent_rows(table: Any, ws: str | None, person: str, username: str, *, archived: bool = False) -> None:
    """An agent of ``ws`` created, saved and paused by ``person`` (its LOG row theirs), with a run they started."""
    scope = _scope(ws)
    table.put_item(Item={**agents_store.agent_key(AGENT, workspace=scope), 'agent_id': AGENT, 'name': 'Triage',
                         'gsi1pk': _listing(ws, 'AGENTS'), 'gsi1sk': 'Triage', 'enabled': True, 'paused': True,
                         'status': 'archived' if archived else 'active', 'created_by': person,
                         'created_at': STAMP, 'updated_by': person, 'updated_at': STAMP, 'paused_at': STAMP,
                         'paused_by': username})
    table.put_item(Item={'pk': agents_store.agent_key(AGENT, workspace=scope)['pk'], 'sk': LOG_SK, 'event': 'paused',
                         'by': person, 'username': username, 'at': STAMP, 'via': 'route'})
    # A run they started and then closed by their decision (shared/agent_run_resume.py ``decision_record``).
    table.put_item(Item={**agents_store.run_key(AGENT, RUN, workspace=scope), 'run_id': RUN, 'status': 'completed',
                         'trigger': 'manual', 'requested_by': person, 'started_at': STAMP,
                         'decision': {'decision': 'stop', 'note': 'Done.', 'by_username': username, 'by_sub': person,
                                      'at': STAMP}})


def _workflow_rows(table: Any, ws: str | None, person: str, username: str) -> None:
    """A workflow of ``ws`` created, saved and archived by ``person``, with its first revision, as the store writes
    them (shared/agents_store.py ``create_workflow``: CURRENT carries its latest revision's attributes too)."""
    scope = _scope(ws)
    table.put_item(Item={**agents_store.workflow_current_key(WORKFLOW, workspace=scope), 'workflow_id': WORKFLOW,
                         'gsi1pk': _listing(ws, 'WORKFLOWS'), 'gsi1sk': 'Weekly', 'name': 'Weekly', 'revision': 1,
                         'status': 'archived', 'created_by': person, 'created_at': STAMP,
                         'updated_by_username': username, 'updated_at': STAMP, 'archived_by': person,
                         'archived_at': STAMP, 'saved_at': STAMP, 'saved_by': person, 'saved_by_username': username})
    table.put_item(Item={**agents_store.workflow_revision_key(WORKFLOW, 1, workspace=scope), 'revision': 1,
                         'name': 'Weekly', 'saved_at': STAMP, 'saved_by': person, 'saved_by_username': username})


def _row(table: Any, ws: str | None, which: str) -> dict[str, Any]:
    scope = _scope(ws)
    keys = {'meta': agents_store.agent_key(AGENT, workspace=scope),
            'log': {'pk': agents_store.agent_key(AGENT, workspace=scope)['pk'], 'sk': LOG_SK},
            'run': agents_store.run_key(AGENT, RUN, workspace=scope),
            'current': agents_store.workflow_current_key(WORKFLOW, workspace=scope),
            'revision': agents_store.workflow_revision_key(WORKFLOW, 1, workspace=scope)}
    return table.get_item(Key=keys[which], ConsistentRead=True)['Item']


#: Each row's people fields, in order (``decision.…``: in the run's decision map).
FIELDS: Final = {'meta': ('created_by', 'updated_by', 'paused_by'), 'log': ('by', 'username'),
                 'run': ('requested_by', 'decision.by_sub', 'decision.by_username'),
                 'current': ('created_by', 'updated_by_username', 'archived_by', 'saved_by', 'saved_by_username'),
                 'revision': ('saved_by', 'saved_by_username')}
#: How many fields one agent and one workflow seeded by ``_seed`` name the person.
SEEDED: Final = sum(len(fields) for fields in FIELDS.values())


def _field(row: dict[str, Any], path: str) -> Any:
    value: Any = row
    for part in path.split('.'):
        value = value.get(part) if isinstance(value, dict) else None
    return value


def named(table: Any, ws: str | None) -> dict[str, tuple[Any, ...]]:
    """Who each of the scope's agent and workflow rows names, field by field (None where it names nobody)."""
    return {which: tuple(_field(_row(table, ws, which), field) for field in fields) for which, fields in FIELDS.items()}


#: The names a view shows, which the erasure sets to "Team member" (person_fields.py ``_LABEL_PATHS``); every other
#: field is an id, removed.
LABELS: Final = frozenset({'paused_by', 'username', 'updated_by_username', 'saved_by_username', 'archived_by',
                           'decision.by_username'})
TEAM_MEMBER: Final = 'Team member'
NOBODY: Final = {which: tuple(TEAM_MEMBER if field in LABELS else None for field in fields)
                 for which, fields in FIELDS.items()}


def _seed(table: Any, ws: str | None, person: str) -> None:
    _agent_rows(table, ws, person, USERNAME)
    _workflow_rows(table, ws, person, USERNAME)


class TestTheDeploymentsErasure:
    def test_it_takes_the_person_off_the_deployments_agents_and_workflows(self, aws, pool, agents, worker_context):
        avery = _account(pool, ADDRESS, username=USERNAME)
        _seed(agents, None, avery)

        assert _erase(aws, worker_context)['status'] == 'completed'

        assert named(agents, None) == NOBODY
        assert _row(agents, None, 'meta')['name'] == 'Triage'
        assert _row(agents, None, 'revision')['saved_at'] == STAMP
        assert _row(agents, None, 'run')['decision'] == {'decision': 'stop', 'note': 'Done.', 'at': STAMP,
                                                          'by_username': TEAM_MEMBER}
        assert _job(aws).get(CLEARED) == SEEDED

    def test_it_reaches_every_listed_workspace(self, aws, pool, agents, worker_context):
        avery = _account(pool, ADDRESS, username=USERNAME)
        _list_workspace(aws, WS, 'Acme')
        _seed(agents, WS, avery)

        assert _erase(aws, worker_context)['status'] == 'completed'

        assert named(agents, WS) == NOBODY

    def test_an_archived_agent_is_reached_too(self, aws, pool, agents, worker_context):
        avery = _account(pool, ADDRESS, username=USERNAME)
        _agent_rows(agents, None, avery, USERNAME, archived=True)
        _workflow_rows(agents, None, avery, USERNAME)

        _erase(aws, worker_context)

        assert named(agents, None)['meta'] == NOBODY['meta']

    def test_another_person_a_namesake_and_the_heartbeat_are_left(self, aws, pool, agents, worker_context):
        _account(pool, ADDRESS, username=USERNAME, name='Avery Reviewer')
        blake = _account(pool, OTHER_ADDRESS, username='blake')
        _agent_rows(agents, None, blake, 'Avery Reviewer')
        agents.update_item(Key=agents_store.run_key(AGENT, RUN, workspace=None), UpdateExpression='SET requested_by = :h',
                           ExpressionAttributeValues={':h': 'heartbeat'})
        _workflow_rows(agents, None, blake, 'blake')
        before = named(agents, None)

        assert _erase(aws, worker_context)['status'] == 'completed'

        assert named(agents, None) == before
        assert CLEARED not in _job(aws)

    def test_an_account_named_heartbeat_never_takes_the_scheduled_runs(self, aws, pool, agents, worker_context):
        """A run's ``requested_by`` is a sub or the heartbeat's literal, matched by the subs alone."""
        _account(pool, ADDRESS, username='heartbeat')
        blake = _account(pool, OTHER_ADDRESS, username='blake')
        _agent_rows(agents, None, blake, 'blake')
        agents.update_item(Key=agents_store.run_key(AGENT, RUN, workspace=None), UpdateExpression='SET requested_by = :h',
                           ExpressionAttributeValues={':h': 'heartbeat'})

        assert _erase(aws, worker_context)['status'] == 'completed'

        assert _row(agents, None, 'run')['requested_by'] == 'heartbeat'

    def test_a_rerun_finds_nothing(self, aws, pool, agents, worker_context):
        avery = _account(pool, ADDRESS, username=USERNAME)
        _seed(agents, None, avery)
        _erase(aws, worker_context)

        assert _erase(aws, worker_context, job_id=SECOND_JOB)['status'] == 'completed'

        assert (_job(aws).get(CLEARED), CLEARED in _job(aws, SECOND_JOB)) == (SEEDED, False)


class TestAWorkspacesOwnErasure:
    def test_it_reaches_that_workspace_s_rows_only(self, aws, pool, agents, worker_context):
        avery = _account(pool, ADDRESS, username=USERNAME)
        for ws in (None, WS, WS_TWO):
            _seed(agents, ws, avery)

        erase_in_ws(aws, worker_context)

        assert named(agents, WS) == NOBODY
        for ws in (None, WS_TWO):
            assert named(agents, ws)['current'] == (avery, USERNAME, avery, avery, USERNAME)
        assert workspace_job_row(aws).get(CLEARED) == SEEDED
