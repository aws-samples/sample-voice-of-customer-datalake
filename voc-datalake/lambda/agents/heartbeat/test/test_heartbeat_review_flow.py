"""(8.00.00) An engineering automation saved on a flow that reviews a pull request before its save was refused: only an
administrator starts such a flow (Start a run, with the pull request's number), so every due tick is the named skip
``review_flow``, recorded on the agent, never an error, and nothing is written (no run, lock or issue claim); a start
refused for it (a flow that calls one, found once its calls are expanded) is the same skip."""
from __future__ import annotations

from datetime import timedelta
from typing import Any
from unittest.mock import patch

from agents.heartbeat import handler as hb
from agents.heartbeat.test import test_heartbeat_engineering as fixtures
from agents.heartbeat.test.test_heartbeat_engineering import NOW, REPO, _agent, _context, _env, _issue, _runs
from shared import agents_store as store
from shared import engineering_agent_runs as eng_runs
from shared import workflow_schema
from shared.agent_seed import seeded_flow
from shared.exceptions import ConflictError
from shared.test.agents_fixtures import stored_agent

#: A flow that reviews a pull request: the Bug fixer's with a pull request input, as the PR review flow declares one.
REVIEWING = {**seeded_flow('bug-fixer'), 'inputs': {'pull_request': {'type': eng_runs.PULL_REQUEST_INPUT,
                                                                    'required': True}}}


def _reviewing_agent(env: Any) -> dict:
    with patch.object(fixtures, 'seeded_flow', return_value=dict(REVIEWING)):
        return _agent(env)


def test_an_automation_on_a_review_flow_is_skipped_by_name_on_every_due_tick() -> None:
    with _env() as (env, feedback, client):
        agent = _reviewing_agent(env)
        _issue(feedback, 42, at=NOW - timedelta(hours=2))
        assert hb.run_heartbeat(_context(), now=NOW)['outcomes'] == {eng_runs.REVIEW_FLOW_SKIP: 1}
        stored = stored_agent(env.agents, agent['agent_id'])
        assert (_runs(env, agent), client.sent, stored.get('active_run_id'), stored['last_skip_reason']) == (
            [], [], None, 'review_flow')
        assert not store.issue_claimed(env.agents, REPO, 42)
        assert hb.run_heartbeat(_context(), now=NOW + timedelta(hours=1))['outcomes'] == {'review_flow': 1}


def test_a_start_refused_for_a_review_flow_is_the_same_skip_never_an_error() -> None:
    refused = ConflictError(eng_runs.REVIEW_BY_START, code=eng_runs.REVIEW_FLOW_CODE)
    with _env() as (env, feedback, client), patch.object(eng_runs, 'start_agent_run', side_effect=refused):
        agent = _agent(env)
        _issue(feedback, 42, at=NOW - timedelta(hours=2))
        assert hb.run_heartbeat(_context(), now=NOW)['outcomes'] == {'review_flow': 1}
        assert (client.sent, stored_agent(env.agents, agent['agent_id'])['last_skip_reason']) == ([], 'review_flow')


def test_a_stored_flow_reviews_by_its_pull_request_input() -> None:
    # (the CURRENT row's definition as stored: its JSON text; one that does not decode, or none, reviews nothing)
    assert eng_runs.stored_flow_reviews({'definition': workflow_schema.encode_definition(REVIEWING)})
    assert not eng_runs.stored_flow_reviews({'definition': workflow_schema.encode_definition(seeded_flow('bug-fixer'))})
    assert not eng_runs.stored_flow_reviews({'definition': 'not json'})
    assert not eng_runs.stored_flow_reviews(None)
