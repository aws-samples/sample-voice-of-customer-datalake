"""The AI judge at an end step that asks for a person (8.00.00, owner: the AI decides before a human).

The built-in "Reviews → Prototype" sends a failed final review to its "Needs a human" end step. Played for real as
test_conductor_judge.py: the conductor, the nodes and the panel on the moto table, the judge's call scripted.
"""
from __future__ import annotations

from collections.abc import Iterator
from unittest.mock import patch

import pytest

from agents import store
from agents.test.conftest import drive, run_row, seed_agent, seed_run
from agents.test.test_conductor_judge import Judge, _answer, _events, _judge_events, _owner_works, _plain_map
from shared import agent_run_decisions, agents_store

FAILED_CHECKS = [{'item': 'Design system', 'ok': False, 'note': 'the prototype uses another blue'},
                 {'item': 'Evidence', 'ok': True, 'note': 'cited'}]
OPEN = 'Design system — the prototype uses another blue'


@pytest.fixture
def judge(runtime_env) -> Iterator[Judge]:
    """The scripted judge, as test_conductor_judge.py's."""
    _, aggregates = runtime_env
    scripted = Judge()
    with patch('agents.llm.converse_detailed', scripted), \
            patch('agents.conductor.gates.optional_aggregates_table', return_value=aggregates):
        yield scripted


@pytest.fixture
def seeded(runtime_env):
    agents_table, aggregates = runtime_env
    seed_agent(agents_table)
    seed_run(agents_table)
    _owner_works(aggregates, 'ai_driven')
    return agents_table


@pytest.fixture
def failing(model):
    """The final review fails one check, so the run reaches "Needs a human"."""
    model.final_pass = False
    model.final_checklist = FAILED_CHECKS
    return model


class TestTheJudgeDecidesAtTheEndStep:
    def test_an_accept_completes_the_run_with_the_open_objections(self, seeded, failing, judge):
        judge.answers = [_answer('accept', 'The design gap is cosmetic; the experience is right.')]

        assert drive(failing) == {'kind': 'finish', 'status': 'completed'}

        run = _plain_map(run_row(seeded))
        assert 'needs_human' not in run
        assert run['decision']['decision'] == 'accept'
        assert run['decision']['by'] == 'ai_judge'
        assert run['judge']['open_objections'] == [OPEN]
        assert agents_store.run_view(run_row(seeded))['judge']['open_objections'] == [OPEN]
        assert _events(seeded)[-1]['summary'] == (
            'The AI judge accepted the work as it is: The design gap is cosmetic; the experience is right. '
            f'Open objections from the final review: {OPEN}.')

    @pytest.mark.usefixtures('seeded')
    def test_it_reads_the_final_review_and_is_never_offered_another_round(self, failing, judge):
        drive(failing)

        prompt = judge.prompts[-1]
        assert 'Gate: Needs a human — reason: end_node.' in prompt
        assert 'Final review: failed. ok' in prompt
        assert f'- {OPEN}' in prompt
        assert '- another_round:' not in prompt
        assert '- accept:' in prompt
        assert '- stop:' in prompt

    def test_a_stop_closes_the_run_with_its_reason(self, seeded, failing, judge):
        judge.answers = [_answer('stop', 'The prototype misses the brand.')]

        assert drive(failing) == {'kind': 'finish', 'status': 'completed'}

        view = agents_store.run_view(run_row(seeded))
        assert (view['decision']['decision'], view['decision']['note'], view['decision']['by']) == (
            'stop', 'The prototype misses the brand.', 'ai_judge')
        assert _events(seeded)[-1]['summary'] == 'The AI judge closed the run: The prototype misses the brand.'

    @pytest.mark.usefixtures('judge')
    def test_the_decision_event_carries_the_evidence(self, seeded, failing):
        drive(failing)

        event = _judge_events(seeded)[-1]
        record = event['judge']
        assert event['node_id'] == 'needs_human'
        assert (record['status'], record['decision'], record['applied']) == ('decided', 'accept', 'ai')
        assert record['open_objections'] == [OPEN]
        assert {a['type'] for a in record['artifacts'] if a['read']} >= {'prfaq', 'prototype'}
        assert record['input_tokens'] == 4200


class TestAPersonDecides:
    @pytest.mark.usefixtures('judge')
    def test_ai_then_human_waits_with_the_recommendation_preselectable(self, runtime_env, failing):
        agents_table, aggregates = runtime_env
        seed_agent(agents_table)
        seed_run(agents_table)
        _owner_works(aggregates, 'ai_assisted')

        assert drive(failing)['status'] == 'needs_human'

        view = agents_store.run_view(run_row(agents_table))
        assert view['needs_human']['reason'] == 'end_node'
        assert (view['needs_human']['judge']['status'], view['needs_human']['judge']['decision']) == (
            'recommended', 'accept')
        assert view['actions'] == ['accept', 'stop']  # the form can pre-select the judge's accept

    def test_a_recommended_stop_leaves_only_stop(self):
        run = {'status': 'needs_human', 'needs_human': {
            'reason': 'end_node', 'node_id': 'n', 'node_title': 'N',
            'judge': {'by': 'ai_judge', 'status': 'recommended', 'decision': 'stop'}}}
        assert agent_run_decisions.allowed_actions(run) == ['stop']

    def test_an_accept_at_the_end_step_closes_rather_than_resumes(self):
        at_end = {'needs_human': {'reason': 'end_node'}}
        at_loop = {'needs_human': {'reason': 'loop_exhausted'}}
        assert agent_run_decisions.closes_run(at_end, 'accept') is True
        assert agent_run_decisions.closes_run(at_end, 'stop') is True
        assert agent_run_decisions.closes_run(at_loop, 'accept') is False
        assert agent_run_decisions.closes_run(at_loop, 'stop') is True

    def test_a_human_option_is_unchanged(self, runtime_env, failing, judge):
        agents_table, aggregates = runtime_env
        seed_agent(agents_table, gate_decider='human')
        seed_run(agents_table)
        _owner_works(aggregates, 'ai_driven')

        assert drive(failing)['status'] == 'needs_human'

        assert judge.prompts == []
        needs = _plain_map(run_row(agents_table)['needs_human'])
        assert 'judge' not in needs
        assert agents_store.run_view(run_row(agents_table))['actions'] == ['stop']

    def test_a_human_driven_owner_is_unchanged(self, runtime_env, failing, judge):
        agents_table, aggregates = runtime_env
        seed_agent(agents_table, gate_decider='ai')
        seed_run(agents_table)
        _owner_works(aggregates, 'human_driven')

        assert drive(failing)['status'] == 'needs_human'

        assert judge.prompts == []
        needs = store.plain(run_row(agents_table)['needs_human'])
        assert needs['judge']['status'] == 'not_asked'
        assert agents_store.run_view(run_row(agents_table))['actions'] == ['stop']
