"""`shared/plan_env.py`: the approving page's context a plan's steps run in (8.01.00, G183)."""
from __future__ import annotations

import pytest

from shared.exceptions import ValidationError
from shared.plan_env import ENV_MESSAGE, step_env, validated_env


class TestTheApprovalsEnv:
    @pytest.mark.parametrize('value', [None, {}])
    def test_absent_or_empty_is_none(self, value):
        assert validated_env(value) is None

    @pytest.mark.parametrize('value', [
        {'days': 0}, {'days': 9999}, {'days': 30, 'response_language': 'en', 'date_basis': 'imported'},
        {'response_language': 'pt-BR'}, {'response_language': 'zh'}, {'date_basis': 'review'},
    ])
    def test_each_field_within_its_bound_is_kept_as_sent(self, value):
        assert validated_env(value) == value

    @pytest.mark.parametrize('value', [
        [], 'days=30', {'days': -1}, {'days': 10_000}, {'days': True}, {'days': 30.5}, {'days': '30'},
        {'response_language': 'EN'}, {'response_language': 'english-language-tag'}, {'response_language': 3},
        {'date_basis': 'created'}, {'date_basis': None}, {'window': 30}, {'days': 30, 'brief': 'x'},
    ])
    def test_anything_else_is_a_400_naming_the_fields(self, value):
        with pytest.raises(ValidationError) as refused:
            validated_env(value)
        assert refused.value.message == ENV_MESSAGE


class TestTheStepsEnv:
    def test_the_stored_env_is_sent_as_stored(self):
        stored = {'days': 90, 'response_language': 'de', 'date_basis': 'review'}
        assert step_env({'env': stored}) == stored

    @pytest.mark.parametrize('meta', [{}, {'env': None}, {'env': 'x'}, {'env': {}}, {'env': {'days': 'x'}}])
    def test_nothing_to_send_is_none(self, meta):
        assert step_env(meta) is None

    def test_a_stored_value_outside_its_bound_is_dropped_never_failing_the_step(self):
        assert step_env({'env': {'days': -5, 'response_language': 'fr', 'date_basis': 'other', 'x': 1}}) == {
            'response_language': 'fr'}
