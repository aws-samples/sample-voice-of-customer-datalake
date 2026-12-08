"""voc-retention: an erasure by email that reaches an agent's owner turns the agent off and clears who it runs as
(VBF-2 part b2, TENETS.md D5; jobs/retention/person_fields.py ``_turned_off``, walked in board_ballots.py's walk).

An agent runs as its owner (``owner_sub``, and an engineering agent's ``owner_username`` beside it), and Run now
still runs a paused agent, so the erasure turns it off: one update, conditioned on the owner it read, sets ``enabled``
and ``paused`` false and REMOVEs ``owner_sub``, ``owner_username``, ``paused_at`` and ``paused_by`` (an agent that is
off is not paused, 7.52.00), counted in ``agents_turned_off`` when it was on. The administrator who turns it on
again becomes its owner (api/agents_handler.py, test_agents_owner_first.py). End to end in moto, as
test_agent_people_fields.py:

- an agent the person owns, by their ``sub`` or (with no ``owner_sub``) by their username, is turned off and
  ownerless, every other field as it was (its other people fields cleared as before), on the deployment's rows and a
  listed workspace's; one already off is left ownerless and not counted;
- another person's agent stays on with its owner, a stale ``owner_username`` of the person beside it removed; an owner
  changed between the read and the update is left; a workspace's own erasure reaches its own agents only; a rerun
  turns nothing off;
- the Query and the update name only attributes RetentionPeopleFieldsPolicy grants each
  (lib/stacks/retention-people-fields.ts).
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Final

import pytest

from jobs.retention.test import test_agent_people_fields as people
from jobs.retention.test.test_board_ballots import ADDRESS, OTHER_ADDRESS, SECOND_JOB, STAMP, _account, _erase
from jobs.retention.test.test_named_workspace_erasure import _job_row as workspace_job_row
from jobs.retention.test.test_project_erasure import _list_workspace
from jobs.retention.test.test_radar_people_fields import _job, erase_in_ws
from jobs.retention.test.test_workspace_erasure import WS, WS_TWO
from shared import agents_store

TURNED_OFF: Final = 'agents_turned_off'
USERNAME: Final = people.USERNAME
AGENT: Final = people.AGENT
#: The fields the turn-off REMOVEs.
GONE: Final = ('owner_sub', 'owner_username', 'paused_at', 'paused_by')
PEOPLE_FIELDS: Final = Path(__file__).resolve().parents[4] / 'lib' / 'stacks' / 'retention-people-fields.ts'

pool = people.pool
agents = people.agents


def _owned_agent(table: Any, ws: str | None, owner: str | None, owner_username: str | None,
                 creator: str = 'sub-of-casey') -> None:
    """An agent of ``ws`` that is on and paused, run as ``owner`` (its ``owner_username`` too, as an engineering
    agent's), created and saved by ``creator``."""
    item = {**agents_store.agent_key(AGENT, workspace=people._scope(ws)), 'agent_id': AGENT, 'name': 'Triage',
            'gsi1pk': people._listing(ws, 'AGENTS'), 'gsi1sk': 'Triage', 'enabled': True, 'paused': True,
            'status': 'active', 'created_by': creator, 'created_at': STAMP, 'updated_by': creator,
            'updated_at': STAMP, 'paused_at': STAMP, 'paused_by': 'casey', 'instructions': 'Sort the week.'}
    if owner is not None:
        item['owner_sub'] = owner
    if owner_username is not None:
        item['owner_username'] = owner_username
    table.put_item(Item=item)


def _meta(table: Any, ws: str | None = None) -> dict[str, Any]:
    return table.get_item(Key=agents_store.agent_key(AGENT, workspace=people._scope(ws)), ConsistentRead=True)['Item']


def _off_and_ownerless(meta: dict[str, Any]) -> tuple[Any, ...]:
    return (meta.get('enabled'), meta.get('paused'), *(field in meta for field in GONE))


OFF: Final = (False, False, False, False, False, False)


class TestAnAgentThePersonOwns:
    def test_it_is_turned_off_and_ownerless_its_other_fields_kept(self, aws, pool, agents, worker_context):
        avery = _account(pool, ADDRESS, username=USERNAME)
        _owned_agent(agents, None, avery, USERNAME)

        assert _erase(aws, worker_context)['status'] == 'completed'

        meta = _meta(agents)
        assert _off_and_ownerless(meta) == OFF
        assert (meta['name'], meta['instructions'], meta['created_by'], meta['status']) == (
            'Triage', 'Sort the week.', 'sub-of-casey', 'active')
        assert _job(aws).get(TURNED_OFF) == 1

    def test_it_is_reached_by_the_owner_s_username_alone(self, aws, pool, agents, worker_context):
        _account(pool, ADDRESS, username=USERNAME)
        _owned_agent(agents, None, None, USERNAME)

        _erase(aws, worker_context)

        assert _off_and_ownerless(_meta(agents)) == OFF

    def test_its_creator_s_fields_are_still_cleared_beside(self, aws, pool, agents, worker_context):
        avery = _account(pool, ADDRESS, username=USERNAME)
        _owned_agent(agents, None, avery, None, creator=avery)

        _erase(aws, worker_context)

        meta = _meta(agents)
        assert ('created_by' in meta, 'updated_by' in meta) == (False, False)
        assert _job(aws).get(people.CLEARED) == 2

    def test_its_pauser_removed_with_the_pause_is_counted_when_it_was_the_person(self, aws, pool, agents,
                                                                                  worker_context):
        avery = _account(pool, ADDRESS, username=USERNAME)
        _owned_agent(agents, None, avery, None)
        agents.update_item(Key=agents_store.agent_key(AGENT, workspace=None), UpdateExpression='SET paused_by = :me',
                           ExpressionAttributeValues={':me': USERNAME})

        _erase(aws, worker_context)

        assert ('paused_by' in _meta(agents), _job(aws).get(people.CLEARED)) == (False, 1)

    def test_a_listed_workspace_s_agent_is_reached(self, aws, pool, agents, worker_context):
        avery = _account(pool, ADDRESS, username=USERNAME)
        _list_workspace(aws, WS, 'Acme')
        _owned_agent(agents, WS, avery, None)

        _erase(aws, worker_context)

        assert _off_and_ownerless(_meta(agents, WS)) == OFF

    def test_a_rerun_turns_nothing_off(self, aws, pool, agents, worker_context):
        avery = _account(pool, ADDRESS, username=USERNAME)
        _owned_agent(agents, None, avery, USERNAME)
        _erase(aws, worker_context)

        assert _erase(aws, worker_context, job_id=SECOND_JOB)['status'] == 'completed'

        assert (_job(aws).get(TURNED_OFF), TURNED_OFF in _job(aws, SECOND_JOB)) == (1, False)


class TestAnotherPersonsAgent:
    def test_it_stays_on_with_its_owner(self, aws, pool, agents, worker_context):
        _account(pool, ADDRESS, username=USERNAME)
        blake = _account(pool, OTHER_ADDRESS, username='blake')
        _owned_agent(agents, None, blake, 'blake')

        assert _erase(aws, worker_context)['status'] == 'completed'

        meta = _meta(agents)
        assert (meta['enabled'], meta['paused'], meta['owner_sub'], meta['owner_username']) == (
            True, True, blake, 'blake')
        assert TURNED_OFF not in _job(aws)

    def test_a_stale_username_of_the_person_beside_it_is_removed_and_it_stays_on(self, aws, pool, agents,
                                                                                  worker_context):
        """An agent once enabled by the person as an engineering agent, then given another owner by hand: it runs as
        its ``owner_sub``, so only the person's leftover ``owner_username`` goes."""
        _account(pool, ADDRESS, username=USERNAME)
        blake = _account(pool, OTHER_ADDRESS, username='blake')
        _owned_agent(agents, None, blake, USERNAME)

        assert _erase(aws, worker_context)['status'] == 'completed'

        meta = _meta(agents)
        assert (meta['enabled'], meta['owner_sub'], 'owner_username' in meta) == (True, blake, False)
        assert TURNED_OFF not in _job(aws)

    @pytest.mark.parametrize('by_sub', [True, False], ids=['by-sub', 'by-username'])
    def test_an_owner_changed_between_the_read_and_the_update_is_left(self, aws, pool, agents, worker_context,
                                                                       by_sub):
        """By ``owner_username``, the turn-off holds only while the agent still has no ``owner_sub``."""
        avery = _account(pool, ADDRESS, username=USERNAME)
        _owned_agent(agents, None, avery if by_sub else None, None if by_sub else USERNAME)
        self._hand_over_during_the_turn_off(aws, agents, worker_context)

        meta = _meta(agents)
        assert (meta['enabled'], meta['owner_sub']) == (True, 'dana')
        assert TURNED_OFF not in _job(aws)

    @staticmethod
    def _hand_over_during_the_turn_off(aws: Any, agents: Any, worker_context: Any) -> None:
        """The erasure run, its agent handed to ``dana`` just before the turn-off's update lands."""
        moved: list[bool] = []

        def hand_over(params: dict[str, Any], **_kwargs: Any) -> None:
            names = params.get('ExpressionAttributeNames', {})
            if 'enabled' in names.values() and not moved:   # (the turn-off, before it lands)
                moved.append(True)
                agents.update_item(Key=agents_store.agent_key(AGENT, workspace=None),
                                   UpdateExpression='SET owner_sub = :new', ExpressionAttributeValues={':new': 'dana'})

        events = aws['aggregates'].meta.client.meta.events   # (the handler's client, test_engineering_erasure.py's)
        events.register('provide-client-params.dynamodb.UpdateItem', hand_over)
        try:
            assert _erase(aws, worker_context)['status'] == 'completed'
        finally:
            events.unregister('provide-client-params.dynamodb.UpdateItem', hand_over)
        assert moved == [True]


class TestAnAgentWithAnEmptyOwner:
    def test_it_is_reached_by_the_owner_s_username(self, aws, pool, agents, worker_context):
        """An ``owner_sub`` of ``''`` names no one, as a missing one."""
        _account(pool, ADDRESS, username=USERNAME)
        _owned_agent(agents, None, '', USERNAME)

        _erase(aws, worker_context)

        assert _off_and_ownerless(_meta(agents)) == OFF

    def test_a_null_owner_is_no_owner_too(self, aws, pool, agents, worker_context):
        """An edit of an ownerless agent stores ``owner_sub`` as NULL (the store's set_clause)."""
        _account(pool, ADDRESS, username=USERNAME)
        _owned_agent(agents, None, None, USERNAME)
        agents.update_item(Key=agents_store.agent_key(AGENT, workspace=None), UpdateExpression='SET owner_sub = :none',
                           ExpressionAttributeValues={':none': None})

        _erase(aws, worker_context)

        assert _off_and_ownerless(_meta(agents)) == OFF


class TestAnAgentAlreadyOff:
    def test_it_is_left_ownerless_and_not_counted(self, aws, pool, agents, worker_context):
        avery = _account(pool, ADDRESS, username=USERNAME)
        _owned_agent(agents, None, avery, None)
        agents.update_item(Key=agents_store.agent_key(AGENT, workspace=None), UpdateExpression='SET enabled = :off',
                           ExpressionAttributeValues={':off': False})

        _erase(aws, worker_context)

        assert _off_and_ownerless(_meta(agents)) == OFF
        assert TURNED_OFF not in _job(aws)


class TestAWorkspacesOwnErasure:
    def test_it_turns_off_its_own_agent_only(self, aws, pool, agents, worker_context):
        avery = _account(pool, ADDRESS, username=USERNAME)
        for ws in (None, WS, WS_TWO):
            _owned_agent(agents, ws, avery, None)

        erase_in_ws(aws, worker_context)

        assert _off_and_ownerless(_meta(agents, WS)) == OFF
        for ws in (None, WS_TWO):
            assert (_meta(agents, ws)['enabled'], _meta(agents, ws)['owner_sub']) == (True, avery)
        assert workspace_job_row(aws).get(TURNED_OFF) == 1


def _granted_attributes(constant: str) -> set[str]:
    """The attributes a list of retention-people-fields.ts names: its own, and those of a list it spreads."""
    source = PEOPLE_FIELDS.read_text(encoding='utf-8')
    found = re.search(rf'const {constant} = \[(.*?)\];', source, re.DOTALL)
    assert found is not None
    spread = re.findall(r'\.\.\.(\w+)', found.group(1))
    return set(re.findall(r"'([^']+)'", found.group(1))).union(*(_granted_attributes(name) for name in spread))


def _top_level(request: dict[str, Any]) -> set[str]:
    """The top-level attributes a request names (``dynamodb:Attributes`` is about those: a nested map's keys, as a
    decision's ``by_sub``, are inside its one attribute)."""
    text = ' '.join(str(request.get(part, '')) for part in
                    ('ProjectionExpression', 'UpdateExpression', 'ConditionExpression'))
    names = request.get('ExpressionAttributeNames', {})
    return {names[placeholder] for placeholder in re.findall(r'(?<![.\w#])#\w+', text)}


def test_the_query_and_the_turn_off_name_only_attributes_the_policy_grants(aws, pool, agents, worker_context):
    """The partition Query names only AGENT_PEOPLE_ATTRIBUTES (its read), the updates only
    AGENT_PEOPLE_WRITE_ATTRIBUTES; a turn-off is among them."""
    avery = _account(pool, ADDRESS, username=USERNAME)
    _owned_agent(agents, None, avery, USERNAME, creator=avery)
    requests: list[tuple[str, dict[str, Any]]] = []

    def record(model: Any, params: dict[str, Any], **_kwargs: Any) -> None:
        body = json.loads(params.get('body') or b'{}')
        if body.get('TableName') == people.AGENTS_TABLE and model.name in ('Query', 'UpdateItem'):
            requests.append((model.name, body))

    events = aws['aggregates'].meta.client.meta.events   # (the handler's client, test_engineering_erasure.py's)
    events.register('before-call.dynamodb', record)
    try:
        _erase(aws, worker_context)
    finally:
        events.unregister('before-call.dynamodb', record)

    def named(operation: str) -> set[str]:
        return {name for op, request in requests if op == operation and 'IndexName' not in request
                for name in _top_level(request)}

    assert {'enabled', 'paused_at'} <= named('UpdateItem')
    read, written = _granted_attributes('AGENT_PEOPLE_ATTRIBUTES'), _granted_attributes('AGENT_PEOPLE_WRITE_ATTRIBUTES')
    assert (named('Query') - read, named('UpdateItem') - written) == (set(), set())
