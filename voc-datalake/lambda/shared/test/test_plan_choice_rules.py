"""The choosing step's rules (shared/plan_schema.py, mirroring stream/src/assistant/plan/choice-rules.ts).

A ``think`` step with ``choose_from`` picks one of 2-8 candidates the user approved on the plan card. Its outputs are
the chosen candidate's own text, and each fills only the one field it was written for: a ``feature_idea`` only
``generate_document.feature_idea``, a ``custom_instructions`` only ``generate_personas.custom_instructions``. Its
``reason`` is model text, so like any think output it fills only a free-text field, and its ``choice`` (the
candidate's id) fills nothing.
"""
import copy

import pytest

from shared.plan_schema import CHOICE_FIELDS, validate_plan
from shared.test.plan_rule_kit import ALL_PACKS
from shared.test.plan_rule_kit import errors_of as _errors
from shared.test.plan_rule_kit import fixture as _fixture

INTO_FEATURE_ONLY = 'the feature_idea a choosing step outputs may only fill generate_document.feature_idea'


def _filling(field: str, output: str) -> dict:
    plan = _fixture('valid-choose-feature-idea')
    plan['steps'][2]['write']['args'][field] = f'{{{{s2.{output}}}}}'
    return plan


def test_the_contract_names_the_two_fields_a_choice_may_fill():
    assert CHOICE_FIELDS == {'generate_document': ['feature_idea'], 'generate_personas': ['custom_instructions']}


def test_a_pick_whose_approved_feature_idea_becomes_the_prfaqs_is_valid():
    plan, errors = validate_plan(_fixture('valid-choose-feature-idea'), is_admin=True, packs_allowed=ALL_PACKS)
    assert errors == []
    assert plan is not None
    assert [c['id'] for c in plan['steps'][1]['think']['choose_from']] == ['refunds', 'tracking']


def test_a_chosen_text_fills_only_the_one_field_it_was_written_for():
    assert _errors(_fixture('invalid-choice-into-another-field')) == [
        {'step': 's3', 'field': 'write.args.title', 'message': INTO_FEATURE_ONLY}]
    assert _errors(_fixture('invalid-choice-into-another-tool')) == [
        {'step': 's3', 'field': 'write.args.custom_instructions', 'message': INTO_FEATURE_ONLY}]


def test_the_picks_id_fills_nothing_and_its_reason_only_a_free_text_field():
    assert _errors(_filling('title', 'choice')) == [{
        'step': 's3', 'field': 'write.args.title',
        'message': 'the choice a choosing step outputs is its candidate id: it fills no argument'}]
    assert _errors(_filling('doc_type', 'reason')) == [{
        'step': 's3', 'field': 'write.args.doc_type',
        'message': 'the text output of think step s2 may only fill a free-text field'}]
    assert _errors(_filling('title', 'reason')) == []  # generate_document.title is a free-text field


def test_a_choosing_step_produces_only_what_every_candidate_carries():
    assert {'step': 's2', 'field': 'produces',
            'message': 'every candidate of a choosing step must carry the custom_instructions it produces'} in _errors(
        _fixture('invalid-choice-output-not-in-every-candidate'))
    plan = _fixture('valid-choose-feature-idea')
    plan['steps'][1]['produces'] = ['choice', 'summary']
    assert {'step': 's2', 'field': 'produces',
            'message': 'a choosing step produces only choice, feature_idea, custom_instructions or reason'} in _errors(plan)


@pytest.mark.parametrize('produces', [['choice', 'reason'], None])
def test_a_choosing_step_produces_a_text_the_pick_fills(produces):
    plan = _fixture('valid-choose-feature-idea')
    if produces is None:
        del plan['steps'][1]['produces']
    else:
        plan['steps'][1]['produces'] = produces
    assert {'step': 's2', 'field': 'produces', 'message': 'a choosing step must produce the feature_idea or custom_instructions it picks'} in _errors(plan)


def test_a_candidates_approved_text_holds_no_placeholder():
    plan = _fixture('valid-choose-feature-idea')
    plan['steps'][1]['think']['choose_from'][0]['feature_idea'] = '{{s1.project_id}}'
    assert {'step': 's2', 'field': 'think.choose_from.0.feature_idea', 'message': "a candidate's text is approved as written: it may not contain {{ or }}"} in _errors(plan)


def test_a_chosen_text_fills_its_field_whole_never_a_part_of_it():
    plan = _fixture('valid-choose-feature-idea')
    plan['steps'][2]['write']['args']['feature_idea'] = ['{{s2.feature_idea}}']
    assert _errors(plan) == [{'step': 's3', 'field': 'write.args.feature_idea.0', 'message': INTO_FEATURE_ONLY}]


@pytest.mark.parametrize(('candidate', 'fields'), [
    ({'id': 'Bad Id'}, ['think.choose_from.1.id', 'think.choose_from.1']),  # a regex miss lets zod's refine run
    ({'id': 5}, ['think.choose_from.1.id']),  # a wrong type stops it
    ({'id': 'ok', 'note': 'x'}, ['think.choose_from.1']),  # so does an unknown key (the strict object's own issue)
])
def test_a_bad_candidate_is_reported_as_zod_reports_it(candidate, fields):
    plan = _fixture('valid-choose-feature-idea')
    plan['steps'][1]['think']['choose_from'][1] = candidate
    found = [e.get('field') for e in _errors(plan) if e.get('field', '').startswith('think.choose_from')]
    assert found == fields
    if candidate.get('note'):
        assert [e['message'] for e in _errors(plan) if e.get('field') == 'think.choose_from.1'] == ['unknown keys: note']


def test_only_a_choosing_step_produces_choice():
    """So the finished step labels a pick only where one was made from approved options."""
    plan = _fixture('valid-choose-feature-idea')
    plan['steps'][1]['think'] = {'brief': 'Summarise the delivery reviews.'}
    plan['steps'][1]['produces'] = ['choice']
    assert {'step': 's2', 'field': 'produces', 'message': 'only a choosing step produces choice'} in _errors(plan)


@pytest.mark.parametrize('count', [1, 9])
def test_two_to_eight_candidates_with_distinct_ids(count):
    plan = _fixture('valid-choose-feature-idea')
    plan['steps'][1]['think']['choose_from'] = [
        {'id': f'c{n}', 'feature_idea': f'Idea {n}'} for n in range(count)]
    assert {'step': 's2', 'field': 'think.choose_from', 'message': 'must be a list of 2-8 candidates'} in _errors(plan)


def test_a_repeated_candidate_id_is_refused():
    assert {'step': 's2', 'field': 'think.choose_from', 'message': 'candidate id refunds is used more than once'} in (
        _errors(_fixture('invalid-choose-duplicate-candidate')))


def test_a_candidate_names_a_text_and_keeps_to_its_fields_bounds():
    plan = _fixture('valid-choose-feature-idea')
    base = copy.deepcopy(plan)
    for candidate, field in [({'id': 'empty'}, 'think.choose_from.1'),
                             ({'id': 'long', 'feature_idea': 'x' * 4001}, 'think.choose_from.1.feature_idea'),
                             ({'id': 'big', 'custom_instructions': 'x' * 2001}, 'think.choose_from.1.custom_instructions'),
                             ({'id': 'Bad Id', 'feature_idea': 'Idea'}, 'think.choose_from.1.id')]:
        plan = copy.deepcopy(base)
        plan['steps'][1]['think']['choose_from'][1] = candidate
        assert ('s2', field) in [(e.get('step'), e.get('field')) for e in _errors(plan)], candidate
