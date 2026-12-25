"""7.627.00, the voice matches the persona: the gender the persona plan gives is handed to that persona's own call and
kept over what the call says; the generator's gender is kept with the persona it states it for (none it does not); and
its avatar prompt names it and never infers one from the name."""
from __future__ import annotations

from datetime import UTC, datetime
from unittest.mock import MagicMock, patch

import projects


class TestThePlannedGender:
    def test_the_plan_s_gender_is_read_and_anything_else_is_none(self):
        planned = projects._plan_entries(
            '[{"name": "Ada Obi", "gender": "female"}, {"name": "Bo Lin", "gender": "woman"}, {"name": "Cy Ro"}]', 3)
        assert [entry.gender for entry in planned] == ['female', None, None]

    def test_the_persona_s_own_call_is_told_its_planned_gender(self):
        ada = projects._PlannedPersona('Ada Obi', 'The Planner', 'Segment 1', 'Review #1', 'female')
        bo = projects._PlannedPersona('Bo Lin', 'The Tester', 'Segment 2', 'Review #2')
        assert ('"gender": "female"' in projects._assignment_section(ada, [ada, bo]),
                '"gender"' in projects._assignment_section(bo, [ada, bo])) == (True, False)

    def test_the_planned_gender_is_kept_over_the_one_the_call_writes(self):
        ada = projects._PlannedPersona('Ada Obi', 'The Planner', 'Segment 1', 'Review #1', 'female')
        bo = projects._PlannedPersona('Bo Lin', 'The Tester', 'Segment 2', 'Review #2')
        reply = MagicMock(text='{"name": "Someone Else", "gender": "male", "identity": {"occupation": "Pilot"}}')
        with patch.object(projects, '_run_persona_step', return_value=reply):
            written = [projects._write_one_persona({'user': '{previous}'}, 'analysis', entry, [ada, bo]).persona
                       for entry in (ada, bo)]
        assert [(p or {}).get('gender') for p in written] == ['female', 'male']


class TestTheGeneratedPersona:
    def _items(self, persona: dict) -> list[tuple[str, dict, dict]]:
        return projects._build_persona_items(
            'p1', [persona], [{'feedback_id': 'fb1'}], persona_count=1, source_breakdown={}, llm_time=1,
            now_dt=datetime(2026, 12, 21, tzinfo=UTC), model_id='m', date_basis='imported', workspace=None)

    def test_keeps_the_gender_it_was_generated_with_and_none_it_was_not(self):
        stated, unstated = self._items({'name': 'Carlos Ruiz', 'gender': 'male'}), self._items({'name': 'Sam Lee'})
        assert (stated[0][2].get('gender'), 'gender' in unstated[0][2]) == ('male', False)

    def test_its_avatar_prompt_names_the_stated_gender_and_never_infers_one(self):
        from shared.avatar import generate_avatar_prompt_with_llm
        converse = MagicMock(return_value='p')
        with patch('shared.converse.converse', converse):
            generate_avatar_prompt_with_llm({'name': 'Sofia Rossi', 'gender': 'male', 'identity': {'occupation': 'Pilot'}})
            generate_avatar_prompt_with_llm({'name': 'Sofia Rossi', 'identity': {'occupation': 'Pilot'}})
        prompts = [call.kwargs['prompt'] for call in converse.call_args_list]
        system = converse.call_args.kwargs['system_prompt']
        assert (['Gender: a man' in prompts[0], 'Gender: not stated' in prompts[1]],
                'never infer one from the name' in system, 'Infer gender from the name' in system) == (
            [True, True], True, False)
