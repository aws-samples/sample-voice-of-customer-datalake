"""An agent an erasure left ownerless (7.462.00, VBF-2 part b2; jobs/retention/person_fields.py ``_turned_off`` turns
it off and clears ``owner_sub``): turning it on makes the administrator who does it its owner
(api/agents_handler.py ``_owner_when_turned_on``; voc-lead, 12-08: the Agents page has no owner picker yet), and no
run starts while it has none (Run now, a decided run's resume: 409 ``OWNER_FIRST``), so no run acts as no one. A
route write that keeps the owner it read never undoes an erasure since the read (409 ``OWNER_MOVED``). Route tests
against moto tables, as test_agents_handler.py."""
from typing import Any, Final
from unittest.mock import patch

import pytest
from agents_handler_fixtures import api as _api
from agents_handler_fixtures import call as _call
from agents_handler_fixtures import create as _create
from test_agents_decision_route import _decide, _needs_human_run

import agents_handler
from shared import agent_run_resume
from shared import agents_store as store

ADMIN: Final = 'admin-sub'


def _ownerless(env: Any, agent_id: str, *, enabled: bool = False) -> None:
    """The agent as the erasure leaves it (off, no owner), or ``enabled``."""
    env.agents.update_item(Key=store.agent_key(agent_id, workspace=None),
                           UpdateExpression='SET enabled = :on REMOVE owner_sub, owner_username',
                           ExpressionAttributeValues={':on': enabled})


def _stored(env: Any, agent_id: str) -> dict:
    stored = store.get_agent(env.agents, agent_id, workspace=None)
    assert stored is not None
    return stored


#: The two ways to turn an agent on: (method, the path after /agents/{id}, the body).
TURN_ON: Final = (('POST', '/enable', None), ('PUT', '', {'enabled': True}))


class TestTurningOnAnOwnerlessAgent:
    @pytest.mark.parametrize(('method', 'suffix', 'request_body'), TURN_ON, ids=['enable', 'put'])
    def test_turning_it_on_makes_the_administrator_its_owner(self, lambda_context, method, suffix, request_body):
        with _api() as env:
            agent_id = _create(lambda_context, owner_sub='first-owner-sub')['agent_id']
            _ownerless(env, agent_id)

            status, body = _call(lambda_context, method, f'/agents/{agent_id}{suffix}', body=request_body)

            assert (status, body['agent']['enabled'], body['agent']['owner_sub']) == (200, True, ADMIN)
            assert _stored(env, agent_id)['owner_sub'] == ADMIN

    def test_an_owner_the_update_names_is_the_one_it_takes(self, lambda_context):
        with _api() as env:
            agent_id = _create(lambda_context)['agent_id']
            _ownerless(env, agent_id)

            status, body = _call(lambda_context, 'PUT', f'/agents/{agent_id}',
                                 body={'owner_sub': 'new-owner-sub', 'enabled': True})

            assert (status, body['agent']['owner_sub']) == (200, 'new-owner-sub')

    def test_an_agent_with_an_owner_keeps_it_when_turned_on(self, lambda_context):
        with _api() as env:
            agent_id = _create(lambda_context, owner_sub='first-owner-sub')['agent_id']

            assert _call(lambda_context, 'POST', f'/agents/{agent_id}/enable')[1]['agent']['owner_sub'] == (
                'first-owner-sub')
            assert _stored(env, agent_id)['owner_sub'] == 'first-owner-sub'

    def test_an_edit_that_does_not_turn_it_on_leaves_it_ownerless(self, lambda_context):
        """Only turning it on adopts it: an edit of an ownerless agent, off or on, names no one."""
        with _api() as env:
            agent_id = _create(lambda_context)['agent_id']
            for enabled in (False, True):
                _ownerless(env, agent_id, enabled=enabled)

                status, _ = _call(lambda_context, 'PUT', f'/agents/{agent_id}', body={'instructions': 'Be brief'})

                assert (status, _stored(env, agent_id).get('owner_sub')) == (200, None)   # (the store's null)


class TestAStoredNullOwner:
    def test_an_agent_whose_owner_is_null_is_edited_then_adopted(self, lambda_context):
        """An edit of an ownerless agent stores ``owner_sub`` as NULL (the store's set_clause): the next writes are
        held to "no owner", which NULL is, and turning it on adopts it."""
        with _api() as env:
            agent_id = _create(lambda_context)['agent_id']
            env.agents.update_item(Key=store.agent_key(agent_id, workspace=None),
                                   UpdateExpression='SET owner_sub = :none, enabled = :off',
                                   ExpressionAttributeValues={':none': None, ':off': False})

            assert _call(lambda_context, 'PUT', f'/agents/{agent_id}', body={'instructions': 'Be brief'})[0] == 200
            status, body = _call(lambda_context, 'POST', f'/agents/{agent_id}/enable')

            assert (status, body['agent']['owner_sub']) == (200, ADMIN)


class TestTheEngineeringPath:
    def test_an_engineering_agent_keeps_its_own_enabler_path(self):
        """An engineering agent takes its enabler through ``_run_as`` (owner_sub and owner_username), never here."""
        caller = agents_handler.Caller(subject=ADMIN, is_admin=True, username='admin')
        assert agents_handler._owner_when_turned_on({'owner_sub': None, 'engineering': {'connection': 'c'}},
                                                    caller) == {}
        assert agents_handler._owner_when_turned_on({'owner_sub': None, 'engineering': None}, caller) == {
            'owner_sub': ADMIN}


class TestNoRunActsAsNoOne:
    def test_run_now_of_an_ownerless_agent_is_refused(self, lambda_context):
        with _api() as env:
            agent_id = _create(lambda_context)['agent_id']
            _ownerless(env, agent_id, enabled=True)

            status, body = _call(lambda_context, 'POST', f'/agents/{agent_id}/run')

            assert (status, body['error']) == (409, agents_handler.OWNER_FIRST)
            env.sfn.start_execution.assert_not_called()

    def test_no_start_takes_an_ownerless_agent_whatever_it_read(self, lambda_context):
        """The scheduler, Run now and an engineering start go through store.start_run, which holds its write to an
        agent that still has an owner: a start that read the agent before the erasure starts nothing."""
        with _api() as env:
            agent_id = _create(lambda_context)['agent_id']
            read = _stored(env, agent_id)
            _ownerless(env, agent_id, enabled=True)

            run = store.start_run(env.agents, read, store.RunStart(
                trigger=store.TRIGGER_MANUAL, requested_by='heartbeat', workflow_revision=1), now=store.utc_now())

            assert (run, 'active_run_id' in _stored(env, agent_id)) == (None, False)

    def test_a_resume_that_read_the_agent_before_the_erasure_starts_nothing(self, lambda_context):
        """A decided run's resume takes the run lock in its own write (shared/agent_run_resume.py), held to an agent
        that still has an owner."""
        with _api() as env:
            agent_id, run_id = _needs_human_run(env, lambda_context)
            read, run = _stored(env, agent_id), store.get_run(env.agents, agent_id, run_id, workspace=None)
            assert run is not None
            _ownerless(env, agent_id)
            record = agent_run_resume.decision_record('accept', None, username='admin', sub=ADMIN,
                                                      now=store.utc_now())

            with pytest.raises(agent_run_resume.ResumeRefused):
                agent_run_resume.resume_run(env.agents, read, run, record, now=store.utc_now(), workspace=None)

            assert 'active_run_id' not in _stored(env, agent_id)
            env.sfn.start_execution.assert_not_called()

    def test_a_decided_run_of_an_ownerless_agent_is_not_resumed(self, lambda_context):
        with _api() as env:
            agent_id, run_id = _needs_human_run(env, lambda_context)
            _ownerless(env, agent_id)

            status, body = _decide(lambda_context, agent_id, run_id, {'decision': 'accept'})

            assert (status, body['error']) == (409, agents_handler.OWNER_FIRST)
            env.sfn.start_execution.assert_not_called()


class TestAnEditRacingTheErasure:
    """The erasure's turn-off (off, no owner) landing between a route's read of the agent and its write, simulated
    just before the write: a write that keeps the owner it read is refused, never undoing it."""

    @staticmethod
    def _erased_meanwhile(env: Any, agent_id: str) -> Any:
        real_update = store.update_agent

        def erased_meanwhile(*args: Any, **kwargs: Any) -> dict:
            _ownerless(env, agent_id)
            return real_update(*args, **kwargs)

        return patch.object(store, 'update_agent', side_effect=erased_meanwhile)

    @pytest.mark.parametrize(('was_on', 'method', 'suffix', 'request_body'), [
        (True, 'PUT', '', {'instructions': 'Be brief'}),
        # (``owner_sub: null`` restates the stored owner: normalize_agent fills it in)
        (False, 'PUT', '', {'owner_sub': None, 'enabled': True}),
        (False, 'PUT', '', {'enabled': True}),
        (False, 'POST', '/enable', None),
        (True, 'POST', '/enable', None),
    ], ids=['an-edit', 'a-null-owner-turning-it-on', 'a-put-turning-it-on', 'an-enable', 'an-enable-of-one-on'])
    def test_a_write_keeping_the_owner_read_before_it_is_refused(self, lambda_context, was_on, method, suffix,
                                                                 request_body):
        with _api() as env:
            agent_id = _create(lambda_context)['agent_id']
            if was_on:
                assert _call(lambda_context, 'POST', f'/agents/{agent_id}/enable')[0] == 200

            with self._erased_meanwhile(env, agent_id):
                status, body = _call(lambda_context, method, f'/agents/{agent_id}{suffix}', body=request_body)

            stored = _stored(env, agent_id)
            assert (status, body.get('error'), stored['enabled'], 'owner_sub' in stored) == (
                409, store.OWNER_MOVED, False, False)

    def test_a_new_owner_named_is_written_whatever_was_read(self, lambda_context):
        """A write that sets a fresh owner is not held to the one read: the admin's pick stands."""
        with _api() as env:
            agent_id = _create(lambda_context)['agent_id']

            with self._erased_meanwhile(env, agent_id):
                status, body = _call(lambda_context, 'PUT', f'/agents/{agent_id}',
                                     body={'owner_sub': 'new-owner-sub', 'enabled': True})

            assert (status, body['agent']['owner_sub'], body['agent']['enabled']) == (200, 'new-owner-sub', True)
