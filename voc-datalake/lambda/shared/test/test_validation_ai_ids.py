"""shared/validation_ai.py: an id in a model's answer is matched only when it is text (8.00.00 review, documents-10).

A list or an object as an id raised ``TypeError: unhashable type`` at the set test, so one malformed answer failed the
plan job (instead of its 400) or sank the whole synthetic run (instead of that one persona)."""
from __future__ import annotations

import json
from typing import Any

import pytest

from shared import validation_ai as ai

PERSONA = {'persona_id': 'pe_1', 'name': 'Ada'}
UNHASHABLE: list[Any] = [['c1'], {'t': 1}]


@pytest.mark.parametrize('bad', UNHASHABLE)
def test_a_verdict_naming_an_id_that_is_not_text_keeps_the_rest(bad: Any) -> None:
    reply = json.dumps({'tasks': [{'id': bad, 'outcome': 'completed'}, {'id': 't1', 'outcome': 'completed'}],
                        'criteria': [{'id': bad, 'rating': 4}, {'id': 'c1', 'rating': 4}]})

    verdict = ai.parse_persona_verdict(reply, PERSONA, {'t1'}, {'c1'})

    assert verdict is not None
    assert (list(verdict['tasks']), list(verdict['criteria'])) == (['t1'], ['c1'])


@pytest.mark.parametrize('bad', UNHASHABLE)
def test_a_guide_entry_or_probe_naming_an_id_that_is_not_text_is_left_out(bad: Any) -> None:
    answer = {'guide': [{'criterion_id': bad, 'questions': ['Why?']},
                        {'criterion_id': 'c1', 'questions': ['How fast?'],
                         'probes': [{'persona_id': bad, 'probe': 'Ask Ada'}, {'persona_id': 'pe_1', 'probe': 'Ask'}]}]}

    guide = ai._guide(answer, {'c1'}, {'pe_1'})

    assert [entry['criterion_id'] for entry in guide] == ['c1']
    assert guide[0]['probes'] == [{'persona_id': 'pe_1', 'probe': 'Ask'}]
