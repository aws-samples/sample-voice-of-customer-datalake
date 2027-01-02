"""Who decides at an agent run's gate (shared/gate_decider.py): the option on a workflow and an agent, the owner's
way of working over it, and the judge's answer (8.00.00)."""
from __future__ import annotations

from unittest.mock import MagicMock

import pytest
from botocore.exceptions import ClientError

from shared import agents_store, gate_decider
from shared.ai_writing import owner_way_of_working
from shared.exceptions import ValidationError
from shared.workflow_schema import SCHEMA_V2, default_template, diff_definitions, validate_definition


class TestTheOption:
    @pytest.mark.parametrize('value', ['human', 'ai', 'ai_then_human'])
    def test_a_workflow_keeps_each_option(self, value):
        result = validate_definition({**default_template(), 'gate_decider': value})

        assert result.valid
        assert result.definition is not None
        assert result.definition['gate_decider'] == value

    @pytest.mark.parametrize('value', ['robot', '', 1, True, ['ai']])
    def test_anything_else_is_refused(self, value):
        result = validate_definition({**default_template(), 'gate_decider': value})

        assert [issue.message for issue in result.errors] == ['gate_decider must be one of human, ai, ai_then_human']

    def test_a_workflow_without_it_is_saved_without_it(self):
        definition = {k: v for k, v in default_template().items() if k != 'gate_decider'}

        result = validate_definition(definition)

        assert result.definition is not None
        assert 'gate_decider' not in result.definition
        assert gate_decider.requested({}, result.definition) == 'human'

    def test_an_engineering_flow_refuses_it(self):
        flow = {'schema': SCHEMA_V2, 'name': 'Fix', 'gate_decider': 'ai', 'loops': [],
                'nodes': [{'id': 's', 'type': 'start', 'position': {'x': 0, 'y': 0}, 'data': {'title': 'S'}},
                          {'id': 'e', 'type': 'end', 'position': {'x': 1, 'y': 0}, 'data': {'title': 'E'}}],
                'edges': [{'id': 'e1', 'source': 's', 'target': 'e'}]}

        messages = [issue.message for issue in validate_definition(flow).errors]

        assert 'only an agents workflow sets who decides at a gate' in messages

    def test_the_built_in_template_lets_the_judge_decide(self):
        assert default_template()['gate_decider'] == 'ai'
        assert validate_definition(default_template()).valid

    def test_a_change_of_it_is_a_meta_change(self):
        before = default_template()

        diff = diff_definitions(before, {**before, 'gate_decider': 'human'})

        assert diff['meta_changed'] == ['gate_decider']
        assert diff['unchanged'] is False


class TestTheAgentOverride:
    def test_an_agent_may_override_its_workflow(self):
        fields = agents_store.normalize_agent({'name': 'A', 'gate_decider': 'ai_then_human'}, [])

        assert fields['gate_decider'] == 'ai_then_human'
        assert gate_decider.requested(fields, {'gate_decider': 'ai'}) == 'ai_then_human'

    def test_an_agent_without_one_takes_its_workflows(self):
        fields = agents_store.normalize_agent({'name': 'A'}, [])

        assert fields['gate_decider'] is None
        assert gate_decider.requested(fields, {'gate_decider': 'ai'}) == 'ai'

    def test_a_wrong_value_is_refused(self):
        with pytest.raises(ValidationError, match='gate_decider must be one of'):
            agents_store.normalize_agent({'name': 'A', 'gate_decider': 'robot'}, [])

    def test_an_engineering_agent_has_none(self):
        with pytest.raises(ValidationError, match='engineering agent has no gate decider'):
            agents_store.normalize_agent({'name': 'A', 'gate_decider': 'ai', 'engineering': {}}, [])

    def test_the_view_shows_it(self):
        view = agents_store.agent_view({'agent_id': 'ag_1', 'gate_decider': 'ai'})

        assert view['gate_decider'] == 'ai'


class TestTheOwnersWayOfWorking:
    @pytest.mark.parametrize(('option', 'mode', 'expected'), [
        ('ai', 'ai_driven', 'ai'),
        ('ai_then_human', 'ai_driven', 'ai_then_human'),
        ('ai', 'ai_assisted', 'ai_then_human'),
        ('ai_then_human', 'ai_assisted', 'ai_then_human'),
        ('ai', 'human_driven', 'human'),
        ('ai_then_human', 'human_driven', 'human'),
        ('ai', None, 'human'),
        ('human', 'ai_driven', 'human'),
    ])
    def test_the_mode_bounds_the_option(self, option, mode, expected):
        assert gate_decider.applied(option, mode) == expected

    def test_the_owners_stored_mode_is_read(self):
        table = MagicMock()
        table.get_item.return_value = {'Item': {'mode': 'ai_assisted'}}

        assert owner_way_of_working(table, 'owner-sub') == 'ai_assisted'
        table.get_item.assert_called_once_with(Key={'pk': 'USERFLAGS#owner-sub', 'sk': 'ai_mode'}, ConsistentRead=True)

    def test_no_row_is_ai_driven_as_everywhere(self):
        table = MagicMock()
        table.get_item.return_value = {}

        assert owner_way_of_working(table, 'owner-sub') == 'ai_driven'

    @pytest.mark.parametrize('subject', ['', None, 'agent:ag_1', 'mcp:t1'])
    def test_no_person_is_no_mode(self, subject):
        assert owner_way_of_working(MagicMock(), subject) is None

    def test_an_unreadable_mode_is_no_mode(self):
        table = MagicMock()
        table.get_item.side_effect = ClientError({'Error': {'Code': 'InternalServerError'}}, 'GetItem')

        assert owner_way_of_working(table, 'owner-sub') is None

    def test_no_table_is_no_mode(self):
        assert owner_way_of_working(None, 'owner-sub') is None


_GOOD = {'decision': 'accept', 'rationale': '  The objections were met.  ',
         'objections_addressed': ['Too many steps', '  '], 'confidence': 0.8}


class TestTheAnswer:

    def test_a_good_answer_is_kept(self):
        answer = gate_decider.parse_answer(_GOOD, ('accept', 'stop'))

        assert answer is not None
        assert (answer.decision, answer.rationale, answer.objections_addressed, answer.confidence) == (
            'accept', 'The objections were met.', ['Too many steps'], 0.8)

    @pytest.mark.parametrize('raw', [
        None, 'accept', {}, {**_GOOD, 'decision': 'merge'}, {**_GOOD, 'rationale': '   '},
        {**_GOOD, 'confidence': 1.5}, {**_GOOD, 'confidence': 'high'}, {**_GOOD, 'objections_addressed': 'x'},
        {k: v for k, v in _GOOD.items() if k != 'rationale'},
    ])
    def test_anything_else_is_no_answer(self, raw):
        assert gate_decider.parse_answer(raw, ('accept', 'stop')) is None

    def test_a_decision_it_may_not_take_is_no_answer(self):
        assert gate_decider.parse_answer({**_GOOD, 'decision': 'another_round'}, ('accept', 'stop')) is None

    def test_a_spent_budget_never_offers_another_round(self):
        assert gate_decider.options_for({'reason': 'budget', 'loop_index': 0}) == ('accept', 'stop')

    def test_a_loop_offers_another_round(self):
        assert gate_decider.options_for({'reason': 'loop_exhausted', 'loop_index': 0}) == (
            'accept', 'another_round', 'stop')

    def test_no_fail_path_offers_accept_or_stop(self):
        assert gate_decider.options_for({'reason': 'no_fail_path'}) == ('accept', 'stop')

    def test_the_view_drops_anything_not_the_judges(self):
        assert gate_decider.view({'by': 'alice', 'decision': 'accept'}) is None
        assert gate_decider.view({'by': 'ai_judge', 'decision': 'accept', 'secret': 1}) == {
            'by': 'ai_judge', 'decision': 'accept'}
