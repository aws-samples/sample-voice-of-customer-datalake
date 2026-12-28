"""An agent that is on with no owner to run as (7.462.00, VBF-2 part b2: an erasure of its owner that raced its
turn-off, or an agent older than owners): the heartbeat skips it, named ``no_owner``, before any trigger is read.

Without the skip, its due trigger would start nothing (agents_store.start_run holds its lock to an agent with an owner,
in the same transaction as the trigger's state), so the trigger would stay due and be read again every tick (up to 30
days of reviews for ``new_reviews``), silently. Moto, as test_heartbeat.py."""
from datetime import timedelta
from unittest.mock import patch

from agents.heartbeat import engineering
from agents.heartbeat import handler as hb
from agents.heartbeat.test import test_heartbeat_engineering as eng
from agents.heartbeat.test.test_heartbeat import NOW, _agent, _context, _review, _stored_agent
from agents.heartbeat.test.tick_env import tick_env
from shared import agents_store as store


def _owner_removed(env, agent_id: str) -> None:
    env.agents.update_item(Key=store.agent_key(agent_id, workspace=None), UpdateExpression='REMOVE owner_sub')


class TestAnAgentOnWithNoOwner:
    def test_it_is_skipped_named_before_its_trigger_is_read(self):
        with tick_env() as env:
            agent = _agent(env, triggers=[{'kind': 'schedule', 'every': '12h'}])
            _owner_removed(env, agent['agent_id'])

            with patch.object(hb, 'evaluate', side_effect=AssertionError('a trigger was read')) as evaluate:
                result = hb.run_heartbeat(_context(), now=NOW)

            stored = _stored_agent(env, agent['agent_id'])
            assert (result['outcomes'], stored['last_skip_reason'], evaluate.call_count) == (
                {hb.NO_OWNER: 1}, hb.NO_OWNER, 0)
            assert ('active_run_id' in stored, env.sfn.start_execution.call_count) == (False, 0)

    def test_new_reviews_are_not_read_again_every_tick(self):
        with tick_env() as env:
            agent = _agent(env)
            _owner_removed(env, agent['agent_id'])
            for name in ('a', 'b', 'c'):
                _review(env, name, at=NOW - timedelta(minutes=5))

            outcomes = [hb.run_heartbeat(_context(), now=NOW + timedelta(minutes=15 * tick))['outcomes']
                        for tick in range(2)]

            assert outcomes == [{hb.NO_OWNER: 1}, {hb.NO_OWNER: 1}]
            assert env.sfn.start_execution.call_count == 0

    def test_an_engineering_agent_is_skipped_before_its_readiness_and_trigger(self):
        """The same skip, before engineering.ready (its connection) and evaluate (its issues or reviews)."""
        with eng._env() as (env, feedback, client):
            agent = eng._agent(env)
            env.agents.update_item(Key=store.agent_key(agent['agent_id'], workspace=None),
                                   UpdateExpression='REMOVE owner_sub, owner_username')
            eng._issue(feedback, 42, at=eng.NOW - timedelta(hours=2))

            with patch.object(engineering, 'ready', side_effect=AssertionError('its readiness was read')), \
                    patch.object(hb, 'evaluate', side_effect=AssertionError('a trigger was read')):
                result = hb.run_heartbeat(eng._context(), now=eng.NOW)

            assert (result['outcomes'], client.sent) == ({hb.NO_OWNER: 1}, [])
            assert _stored_agent(env, agent['agent_id'])['last_skip_reason'] == hb.NO_OWNER

    def test_it_runs_again_once_it_has_an_owner(self):
        with tick_env() as env:
            agent = _agent(env, triggers=[{'kind': 'schedule', 'every': '12h'}])
            _owner_removed(env, agent['agent_id'])
            assert hb.run_heartbeat(_context(), now=NOW)['outcomes'] == {hb.NO_OWNER: 1}
            env.agents.update_item(Key=store.agent_key(agent['agent_id'], workspace=None),
                                   UpdateExpression='SET owner_sub = :owner', ExpressionAttributeValues={':owner': 'b'})

            assert hb.run_heartbeat(_context(), now=NOW)['started'] == 1
