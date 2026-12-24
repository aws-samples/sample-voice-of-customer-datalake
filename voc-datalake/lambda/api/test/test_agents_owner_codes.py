"""The owner refusals' codes and the races they name (7.462.00's follow-up, VBF-2 part b2; api/agents_handler.py
``OWNER_FIRST`` / ``_run_refused``, shared/agents_store.py ``OWNER_MOVED`` / ``update_agent``'s ``owner_read``).

- ``OWNER_FIRST`` (409, ``agent_owner_missing``): a run of an agent with no owner; also a start or a resume whose lock
  an erasure won between the route's read and the start (the lock is held to an agent with an owner), never "already
  has a run in progress";
- ``OWNER_MOVED`` (409, ``agent_owner_moved``): a write keeping the owner it read when the owner changed meanwhile; an
  agent archived or deleted meanwhile answers 404, as before.
Route tests against moto tables, as test_agents_owner_first.py."""
from typing import Any
from unittest.mock import patch

from agents_handler_fixtures import api as _api
from agents_handler_fixtures import call as _call
from agents_handler_fixtures import create as _create
from test_agents_decision_route import _decide, _needs_human_run

import agents_handler
from shared import agent_run_resume
from shared import agents_store as store


def _ownerless(env: Any, agent_id: str) -> None:
    env.agents.update_item(Key=store.agent_key(agent_id, workspace=None), UpdateExpression='REMOVE owner_sub')


def _first_then(real: Any, before: Any) -> Any:
    """``real``, ``before()`` done first: what lands between the route's read and its write."""
    def wrapped(*args: Any, **kwargs: Any) -> Any:
        before()
        return real(*args, **kwargs)

    return wrapped


class TestOwnerFirst:
    def test_run_now_of_an_ownerless_agent_names_its_code(self, lambda_context):
        with _api() as env:
            agent_id = _create(lambda_context)['agent_id']
            _ownerless(env, agent_id)

            status, body = _call(lambda_context, 'POST', f'/agents/{agent_id}/run')

            assert (status, body['code']) == (409, agents_handler.OWNER_FIRST_CODE)

    def test_a_run_now_an_erasure_beat_to_the_lock_says_no_owner_not_busy(self, lambda_context):
        with _api() as env:
            agent_id = _create(lambda_context)['agent_id']
            racing = _first_then(store.start_run, lambda: _ownerless(env, agent_id))

            with patch.object(store, 'start_run', side_effect=racing):
                status, body = _call(lambda_context, 'POST', f'/agents/{agent_id}/run')

            assert (status, body['error'], body['code']) == (
                409, agents_handler.OWNER_FIRST, agents_handler.OWNER_FIRST_CODE)

    def test_a_resume_an_erasure_beat_to_the_lock_says_no_owner_not_busy(self, lambda_context):
        with _api() as env:
            agent_id, run_id = _needs_human_run(env, lambda_context)
            racing = _first_then(agent_run_resume.resume_run, lambda: _ownerless(env, agent_id))

            with patch.object(agent_run_resume, 'resume_run', side_effect=racing):
                status, body = _decide(lambda_context, agent_id, run_id, {'decision': 'accept'})

            assert (status, body['code']) == (409, agents_handler.OWNER_FIRST_CODE)

    def test_a_run_now_refused_by_another_run_still_says_busy(self, lambda_context):
        with _api():
            agent_id = _create(lambda_context)['agent_id']
            assert _call(lambda_context, 'POST', f'/agents/{agent_id}/run')[0] == 202

            status, body = _call(lambda_context, 'POST', f'/agents/{agent_id}/run')

            assert (status, body['error']) == (409, agents_handler.RUN_IN_PROGRESS)


class TestOwnerMoved:
    def test_an_owner_moved_meanwhile_names_its_code(self, lambda_context):
        with _api() as env:
            agent_id = _create(lambda_context)['agent_id']
            racing = _first_then(store.update_agent, lambda: _ownerless(env, agent_id))

            with patch.object(store, 'update_agent', side_effect=racing):
                status, body = _call(lambda_context, 'PUT', f'/agents/{agent_id}', body={'instructions': 'Be brief'})

            assert (status, body['code']) == (409, store.OWNER_MOVED_CODE)

    def test_an_agent_archived_meanwhile_is_404_not_owner_moved(self, lambda_context):
        with _api() as env:
            agent_id = _create(lambda_context)['agent_id']
            archive = lambda: env.agents.update_item(  # noqa: E731
                Key=store.agent_key(agent_id, workspace=None), UpdateExpression='SET #s = :a',
                ExpressionAttributeNames={'#s': 'status'}, ExpressionAttributeValues={':a': 'archived'})
            racing = _first_then(store.update_agent, archive)

            with patch.object(store, 'update_agent', side_effect=racing):
                status, _ = _call(lambda_context, 'PUT', f'/agents/{agent_id}', body={'instructions': 'Be brief'})

            assert status == 404
