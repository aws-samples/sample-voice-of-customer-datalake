"""(7.607.00, the engineering model plan's part A) The skills store keeps a card's effort: a stored version of a role
whose card names one runs at it, as the template does (a version is the template's record, read back); it is a
person's field, as the model is, so a coach's answer never changes it."""
from __future__ import annotations

import pytest

from engineering.coach.answer import CoachError, _check_fields
from engineering.skills.model import PERSON_ONLY_FIELDS, Skill, SkillError

RECORD = {'schema': 'voc-skill/1', 'name': 'coordinator', 'version': 10, 'instructions': 'Coordinate.',
          'examples': [], 'tool_policy': ['finish'], 'model': 'global.anthropic.claude-opus-5-5',
          'harness': 'converse'}


def test_a_stored_version_keeps_its_cards_effort():
    skill = Skill.from_record({**RECORD, 'effort': 'high'})
    assert (skill.content.effort, skill.to_record()['effort']) == ('high', 'high')


def test_a_stored_version_without_an_effort_runs_at_its_models_level():
    skill = Skill.from_record(RECORD)
    assert (skill.content.effort, 'effort' in skill.to_record()) == (None, False)


@pytest.mark.parametrize('effort', ['extreme', 3])
def test_a_stored_version_refuses_an_effort_outside_claudes_levels(effort):
    with pytest.raises(SkillError):
        Skill.from_record({**RECORD, 'effort': effort})


def test_the_effort_is_a_persons_field_and_a_coachs_answer_never_names_it():
    # (the person-only refusal itself, not the unknown-field one any other field would get)
    with pytest.raises(CoachError, match='the answer would change effort: only a person changes it'):
        _check_fields({'instructions': 'x', 'examples': [], 'why': 'y', 'expected_case': 'z', 'effort': 'max'})
    assert 'effort' in PERSON_ONLY_FIELDS
