"""The AI judge at a run's gate (8.00.00, agents/conductor/gates.py, agents/judge.py, shared/gate_decider.py).

The whole run plays for real (conductor → nodes → panel on the moto table, as test_conductor_resume.py); the judge's
model call is scripted (``agents.llm.converse_detailed``) and the owner's way of working is a row in the aggregates
table the conductor reads.
"""
from __future__ import annotations

import json
from collections.abc import Iterator
from dataclasses import dataclass, field
from types import SimpleNamespace
from typing import Any
from unittest.mock import patch

import pytest

from agents import artifacts, store
from agents import judge as judge_module
from agents.conductor import handler as conductor
from agents.test.conftest import AGENT_ID, OWNER, RUN_ID, drive, partition, run_row, seed_agent, seed_run
from shared import agents_store, gate_decider
from shared.converse import ConverseResult
from shared.mcp_delegate import DelegationUnavailable

JUDGE_MODEL = 'global.anthropic.claude-opus-test-v1:0'


@dataclass
class Judge:
    """The scripted judge: one answer per call (the last one repeats); every prompt kept."""

    answers: list[Any] = field(default_factory=lambda: [_answer('accept')])
    prompts: list[str] = field(default_factory=list)
    surfaces: list[str | None] = field(default_factory=list)

    def __call__(self, prompt: str, **kwargs: Any) -> ConverseResult:
        assert kwargs.get('step_name') == 'agent_ai_judge'
        self.prompts.append(prompt)
        self.surfaces.append(kwargs.get('surface'))
        answer = self.answers[min(len(self.prompts) - 1, len(self.answers) - 1)]
        text = answer if isinstance(answer, str) else json.dumps(answer)
        return ConverseResult(text=text, model_id=JUDGE_MODEL, input_tokens=4200, output_tokens=310)


def _answer(decision: str, rationale: str = 'The objections are minor and the PR/FAQ answers the problem.') -> dict:
    return {'decision': decision, 'rationale': rationale, 'objections_addressed': ['Too many steps'],
            'confidence': 0.7}


@pytest.fixture
def judge(runtime_env) -> Iterator[Judge]:
    _, aggregates = runtime_env
    scripted = Judge()
    with patch('agents.llm.converse_detailed', scripted), \
            patch('agents.conductor.gates.optional_aggregates_table', return_value=aggregates):
        yield scripted


def _owner_works(aggregates, mode: str) -> None:
    aggregates.put_item(Item={'pk': f'USERFLAGS#{OWNER}', 'sk': 'ai_mode', 'mode': mode})


@pytest.fixture
def seeded(runtime_env):
    agents_table, aggregates = runtime_env
    seed_agent(agents_table)
    seed_run(agents_table)
    _owner_works(aggregates, 'ai_driven')
    return agents_table


def _events(table, kind: str | None = None) -> list[dict]:
    return [store.plain(e) for e in partition(table, 'EVT#') if kind is None or e['kind'] == kind]


def _plain_map(value: object) -> dict[str, Any]:
    """``store.plain`` of a stored map (a run row, its ``needs_human``), held to be a dict before a membership test."""
    plain = store.plain(value)
    assert isinstance(plain, dict)
    return plain


def _judge_events(table) -> list[dict]:
    return [e for e in _events(table, 'decision') if isinstance(e.get('judge'), dict)]


class TestTheJudgeDecides:
    def test_an_accept_goes_on_past_the_gate_without_waiting(self, seeded, model, judge):
        model.persona_scores = [2, 2, 2, 5]  # the PR/FAQ loop exhausts; the prototype review then agrees

        assert drive(model) == {'kind': 'finish', 'status': 'completed'}

        run = _plain_map(run_row(seeded))
        assert 'needs_human' not in run
        assert len(judge.prompts) == 1
        assert judge.surfaces == ['agent_reviewer']  # the agent's reviewer surface, never a model id of its own
        started = [e['node_id'] for e in _events(seeded, 'node_started')]
        assert started[started.index('prfaq_review') + 1:].count('prd') == 1
        assert 'AI judge at Persona review of the PR/FAQ' in [e['summary'] for e in _events(seeded, 'node_started')]
        assert run['judge_decisions'] == 1
        assert int(run['judge_calls']) == 1
        assert _events(seeded)[-1]['summary'] == 'Workflow completed; the AI judge decided at 1 gate.'

    @pytest.mark.usefixtures('judge')
    def test_the_decision_event_carries_the_evidence(self, seeded, model):
        model.persona_scores = [2, 2, 2, 5]

        drive(model)

        (event,) = _judge_events(seeded)
        record = event['judge']
        assert event['summary'].startswith('Decided by the AI judge: accept — The objections are minor')
        assert (record['by'], record['status'], record['decision'], record['requested'], record['applied'],
                record['owner_mode']) == ('ai_judge', 'decided', 'accept', 'ai', 'ai', 'ai_driven')
        assert (record['model_id'], record['input_tokens'], record['output_tokens']) == (JUDGE_MODEL, 4200, 310)
        assert record['confidence'] == 0.7
        assert record['objections_addressed'] == ['Too many steps']
        (prfaq,) = [a for a in record['artifacts'] if a['type'] == 'prfaq']
        assert prfaq['read'] is True
        assert len(prfaq['sha256']) == 16
        view = agents_store.run_view(run_row(seeded))
        assert view['judge']['decision'] == 'accept'
        assert view['judge_decisions'] == 1

    @pytest.mark.usefixtures('seeded')
    def test_it_reads_the_artifact_the_objections_the_history_and_the_goal(self, model, judge):
        model.persona_scores = [2, 2, 2, 5]

        drive(model)

        prompt = judge.prompts[0]
        assert '# prfaq content' in prompt                  # the document under review, whole
        assert 'Too many steps' in prompt                    # the open objections
        assert 'History of the rounds' in prompt
        assert '[verdict]' in prompt
        assert 'Focus on checkout friction.' in prompt       # the agent's instructions
        assert 'Reviews → Prototype' in prompt               # the workflow's goal
        assert '- another_round:' in prompt                  # a loop gate offers another round

    def test_another_round_runs_one_more_round_and_its_rationale_reaches_the_brief(self, seeded, model, judge):
        model.persona_scores = [2, 2, 2, 2, 5]
        judge.answers = [_answer('another_round', 'Cut the checkout to one screen.'), _answer('accept')]

        assert drive(model)['status'] == 'completed'

        assert len(judge.prompts) == 2
        briefs = [m['text'] for m in partition(seeded, 'MATE#')
                  if m['direction'] == 'to_mate' and m['node_id'] == 'prfaq_revise']
        assert [('Note from the AI judge: Cut the checkout to one screen.' in text) for text in briefs] == [
            False, False, True]
        assert int(store.plain(run_row(seeded))['judge_rounds']) == 1

    def test_past_its_rounds_the_judge_only_recommends(self, seeded, model, judge):
        model.persona_scores = [2]
        judge.answers = [_answer('another_round')]

        assert drive(model)['status'] == 'needs_human'

        assert len(judge.prompts) == gate_decider.MAX_JUDGE_ROUNDS + 1
        needs = store.plain(run_row(seeded)['needs_human'])
        assert needs['reason'] == 'loop_exhausted'
        assert (needs['judge']['status'], needs['judge']['decision'], needs['judge']['rounds_spent']) == (
            'recommended', 'another_round', True)
        assert agents_store.run_view(run_row(seeded))['actions'] == ['accept', 'another_round', 'stop']

    def test_a_stop_closes_the_run_as_decided_by_the_judge(self, seeded, model, judge):
        model.persona_scores = [2]
        judge.answers = [_answer('stop', 'The problem is not one this agent should solve.')]

        assert drive(model) == {'kind': 'finish', 'status': 'completed'}

        view = agents_store.run_view(run_row(seeded))
        assert view['decision'] == {'decision': 'stop', 'note': 'The problem is not one this agent should solve.',
                                    'by_username': 'AI judge', 'at': view['decision']['at'], 'by': 'ai_judge'}
        assert view['actions'] == []
        assert _events(seeded)[-1]['summary'] == (
            'The AI judge closed the run: The problem is not one this agent should solve.')


class TestTheOwnersWayOfWorking:
    def test_a_human_driven_owner_gets_a_person_whatever_the_option(self, runtime_env, model, judge):
        agents_table, aggregates = runtime_env
        seed_agent(agents_table, gate_decider='ai')
        seed_run(agents_table)
        _owner_works(aggregates, 'human_driven')
        model.persona_scores = [2]

        assert drive(model)['status'] == 'needs_human'

        assert judge.prompts == []
        assert _judge_events(agents_table) == []
        needs = store.plain(run_row(agents_table)['needs_human'])
        assert (needs['judge']['status'], needs['judge']['applied'], needs['judge']['owner_mode']) == (
            'not_asked', 'human', 'human_driven')

    def test_an_ai_assisted_owner_waits_with_the_recommendation(self, runtime_env, model, judge):
        agents_table, aggregates = runtime_env
        seed_agent(agents_table)
        seed_run(agents_table)
        _owner_works(aggregates, 'ai_assisted')
        model.persona_scores = [2]

        assert drive(model)['status'] == 'needs_human'

        assert len(judge.prompts) == 1
        view = agents_store.run_view(run_row(agents_table))
        assert (view['needs_human']['judge']['status'], view['needs_human']['judge']['decision'],
                view['needs_human']['judge']['applied']) == ('recommended', 'accept', 'ai_then_human')
        assert view['actions'] == ['accept', 'another_round', 'stop']
        (event,) = _judge_events(agents_table)
        assert event['summary'].startswith('The AI judge recommends: accept — ')

    def test_an_agent_that_asks_for_a_person_gets_one(self, runtime_env, model, judge):
        agents_table, aggregates = runtime_env
        seed_agent(agents_table, gate_decider='human')
        seed_run(agents_table)
        _owner_works(aggregates, 'ai_driven')
        model.persona_scores = [2]

        assert drive(model)['status'] == 'needs_human'

        assert judge.prompts == []
        assert 'judge' not in _plain_map(run_row(agents_table)['needs_human'])


class TestNoAnswerIsAPerson:
    @pytest.mark.parametrize('answer', ['I think it is fine.', {'decision': 'merge', 'rationale': 'x', 'confidence': 1},
                                        {'decision': 'accept', 'rationale': '', 'confidence': 0.5}])
    def test_an_unparseable_answer_waits_for_a_person(self, seeded, model, judge, answer):
        model.persona_scores = [2]
        judge.answers = [answer]

        assert drive(model)['status'] == 'needs_human'

        needs = store.plain(run_row(seeded)['needs_human'])
        assert needs['judge']['status'] == 'no_answer'
        assert 'decision' not in needs['judge']
        (event,) = _judge_events(seeded)
        assert event['summary'] == 'The AI judge gave no usable answer; a person decides.'


    def test_a_projects_lambda_that_fails_the_read_waits_for_a_person(self, seeded, model, judge):
        # review 8.00.00 agents-01: a transport fault or a timeout of the projects Lambda raised past the gate and
        # failed the run (which cannot be resumed); the judge never decides on work it could not read.
        def unreachable(*_args: Any, **_kwargs: Any) -> tuple[str, str]:
            raise DelegationUnavailable('ReadTimeoutError')

        model.persona_scores = [2]
        reads = SimpleNamespace(load_text=unreachable, ArtifactUnavailable=artifacts.ArtifactUnavailable)
        with patch.object(judge_module, 'artifacts', reads):
            assert drive(model)['status'] == 'needs_human'

        assert judge.prompts == []
        needs = store.plain(run_row(seeded)['needs_human'])
        assert (needs['reason'], needs['judge']['status']) == ('loop_exhausted', 'no_answer')


class TestTheHistory:
    @pytest.mark.usefixtures('seeded')
    def test_it_reads_the_newest_rounds_in_time_order(self):
        for n in range(1, 6):
            store.append_event(AGENT_ID, RUN_ID, 'verdict', f'round {n}')

        with patch.object(judge_module, 'HISTORY_EVENTS', 2):
            history = judge_module._history(RUN_ID)

        assert history == '- [verdict] round 4\n- [verdict] round 5'


class TestASpentBudget:
    @pytest.fixture
    def spent(self, runtime_env):
        agents_table, aggregates = runtime_env
        seed_agent(agents_table, budget={'max_model_calls_per_run': 2})
        seed_run(agents_table)
        _owner_works(aggregates, 'ai_driven')
        return agents_table

    def test_the_judge_is_never_offered_another_round(self, spent, model, judge):
        judge.answers = [_answer('another_round')]

        assert drive(model)['status'] == 'needs_human'

        assert '- another_round:' not in judge.prompts[0]
        needs = store.plain(run_row(spent)['needs_human'])
        assert (needs['reason'], needs['judge']['status']) == ('budget', 'no_answer')

    @pytest.mark.usefixtures('judge')
    def test_an_accept_closes_the_run_with_what_exists(self, spent, model):
        assert drive(model) == {'kind': 'finish', 'status': 'completed'}

        run = store.plain(run_row(spent))
        assert run['decision']['decision'] == 'accept'
        assert run['decision']['by'] == 'ai_judge'
        # The judge's call is its own: the crew's two calls, then the judge's, never a third crew call.
        assert int(run['model_calls']) == 3
        assert int(run['judge_calls']) == 1
        assert _events(spent)[-1]['summary'].startswith('The AI judge accepted the work as it is: ')


class TestBounds:
    def test_the_judge_allowance_is_bounded(self, seeded):
        agent = store.get_agent(AGENT_ID)
        assert agent is not None
        seeded.update_item(Key={'pk': f'AGENT#{AGENT_ID}', 'sk': f'RUN#{RUN_ID}'},
                           UpdateExpression='SET #s = :r', ExpressionAttributeNames={'#s': 'status'},
                           ExpressionAttributeValues={':r': 'running'})
        for expected in range(1, gate_decider.MAX_JUDGE_CALLS_PER_RUN + 1):
            assert store.reserve_judge_call(agent, RUN_ID) == expected
        with pytest.raises(store.BudgetExhausted):
            store.reserve_judge_call(agent, RUN_ID)

    def test_a_run_that_already_waits_is_left_as_it_is(self, runtime_env, judge):
        agents_table, _ = runtime_env
        seed_agent(agents_table)
        agents_table.put_item(Item={
            'pk': f'AGENT#{AGENT_ID}', 'sk': f'RUN#{RUN_ID}', 'run_id': RUN_ID, 'agent_id': AGENT_ID,
            'status': 'needs_human', 'needs_human': {'reason': 'loop_exhausted', 'node_id': 'prfaq_review',
                                                      'node_title': 'Persona review', 'loop_index': 0,
                                                      'max_rounds': 3, 'verdicts': []}})

        assert conductor.handle({'action': 'advance', 'agent_id': AGENT_ID, 'run_id': RUN_ID, 'run_scope': {},
                                 'node': {}})['status'] == 'needs_human'

        assert judge.prompts == []
        view = agents_store.run_view(run_row(agents_table))
        assert view['judge'] is None
        assert view['actions'] == ['accept', 'another_round', 'stop']
