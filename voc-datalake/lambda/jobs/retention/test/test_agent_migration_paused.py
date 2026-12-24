"""voc-retention: an erasure by email takes the pauser off a migration copy's ``migration_paused`` (7.452.00, VBF-2's
follow-up; jobs/retention/person_fields.py ``_NESTED``).

7.428.00's agents copy (scripts/workspaces/migration_agents.py ``_copied_off``) copies an agent that was on and paused
into default turned off, its pause ended: the top-level ``paused``, ``paused_at`` and ``paused_by`` give way to
``migration_paused`` (``{at, by}``), kept for 3g3-r to restore with the agent (not built yet). Its ``by`` is the pauser's username,
so the erasure sets it to "Team member", as it sets ``paused_by``; its ``at`` stays. Another person's is left.
"""
from __future__ import annotations

from typing import Any, Final

from jobs.retention.test import test_agent_people_fields as e2e
from jobs.retention.test import test_board_ballots as ballots
from jobs.retention.test.test_agent_people_fields import AGENT, CLEARED, TEAM_MEMBER, USERNAME, _scope
from jobs.retention.test.test_board_ballots import ADDRESS, OTHER_ADDRESS, STAMP, _account, _erase
from jobs.retention.test.test_project_erasure import _list_workspace
from jobs.retention.test.test_radar_people_fields import _job
from shared import agents_store

#: Default's workspace id once the migration copied the deployment's agents into it (made up).
DEFAULT_WS: Final = 'ws_01JD8X6V3KQ0Z5R7T9W2M4N6PA'

pool = ballots.pool
agents = e2e.agents


def _copied_paused_agent(table: Any, pauser: str) -> dict[str, str]:
    """Default's copy of an agent that was on and paused by ``pauser``, as ``_copied_off`` writes it; its key."""
    key = agents_store.agent_key(AGENT, workspace=_scope(DEFAULT_WS))
    table.put_item(Item={**key, 'agent_id': AGENT, 'name': 'Triage', 'gsi1pk': f'WS#{DEFAULT_WS}#AGENTS',
                         'gsi1sk': 'Triage', 'enabled': False, 'migration_enabled': True, 'paused': False,
                         'status': 'active', 'migration_paused': {'at': STAMP, 'by': pauser}})
    return key


def test_the_erasure_takes_the_pauser_off_a_copy_s_migration_paused(aws, pool, agents, worker_context):
    _account(pool, ADDRESS, username=USERNAME)
    _list_workspace(aws, DEFAULT_WS, 'Default')
    key = _copied_paused_agent(agents, USERNAME)

    assert _erase(aws, worker_context)['status'] == 'completed'

    row = agents.get_item(Key=key, ConsistentRead=True)['Item']
    assert row['migration_paused'] == {'at': STAMP, 'by': TEAM_MEMBER}
    assert _job(aws).get(CLEARED) == 1


def test_another_person_s_migration_paused_is_left(aws, pool, agents, worker_context):
    _account(pool, ADDRESS, username=USERNAME)
    _account(pool, OTHER_ADDRESS, username='blake')
    _list_workspace(aws, DEFAULT_WS, 'Default')
    key = _copied_paused_agent(agents, 'blake')

    assert _erase(aws, worker_context)['status'] == 'completed'

    assert agents.get_item(Key=key, ConsistentRead=True)['Item']['migration_paused'] == {'at': STAMP, 'by': 'blake'}
    assert CLEARED not in _job(aws)
