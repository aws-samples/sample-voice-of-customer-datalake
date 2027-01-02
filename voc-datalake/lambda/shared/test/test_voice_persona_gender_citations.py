"""7.627.00, the voice persona's citations and voice, the Python side: the gender a persona is generated with (shared/persona_gender.py) picks
its default voice ("male" matthew, "female" tiffany; "nonbinary" or none: today's hash pick; a chosen voice wins); and a
persona session's input names the model its turns are cited with, the utility surface's walked through the model check,
none when no model passes. (Its generation and avatar prompt: api/test/test_persona_gender_generation.py.)"""
from __future__ import annotations

from unittest.mock import patch

from shared import model_pick
from shared import voice_sessions as voice
from shared.persona_gender import avatar_gender, persona_gender
from shared.test import test_voice_sessions as base

# (the voice tests' stores, by its name)
stores = base.stores
CITE_MODEL = 'global.anthropic.claude-haiku-4-5-20251001-v1:0'


class TestTheStatedGender:
    def test_is_female_male_or_nonbinary_and_anything_else_none(self):
        assert [persona_gender(v) for v in ('female', ' Male ', 'nonbinary', 'woman', '', None, 3)] == [
            'female', 'male', 'nonbinary', None, None, None, None]

    def test_is_how_the_avatar_prompt_names_the_person(self):
        assert [avatar_gender(v) for v in ('female', 'male', 'nonbinary', None)] == [
            'a woman', 'a man', 'a non-binary person', 'not stated']


class TestTheDefaultVoice:
    def test_a_masculine_persona_gets_matthew_and_a_feminine_one_tiffany(self):
        assert [voice.persona_voice({'persona_id': 'persona_1', 'gender': g}) for g in ('male', 'female')] == [
            'matthew', 'tiffany']

    def test_a_nonbinary_or_unstated_persona_keeps_the_hash_pick_and_a_chosen_voice_wins(self):
        ids = [f'persona_{n}' for n in range(40)]
        one = ids[0]
        other = next(i for i in ids if voice.default_voice(i) != voice.default_voice(one))
        assert [[voice.persona_voice({'persona_id': i, 'gender': 'nonbinary'}), voice.persona_voice({'persona_id': i})]
                for i in (one, other)] == [[voice.default_voice(i)] * 2 for i in (one, other)]
        assert voice.persona_voice({'persona_id': one, 'gender': 'male', 'voice_id': 'amy'}) == 'amy'


class TestTheCitationModel:
    def test_is_the_utility_surface_s_first_usable_model_and_none_when_nothing_passes(self):
        with patch.object(voice.model_config, 'resolved_model_id', return_value='asked') as resolved:
            with patch.object(voice.model_config, 'fallback_chain', return_value=(CITE_MODEL, 'other')) as chain:
                picked = voice.cite_model()
            with patch.object(voice.model_config, 'fallback_chain', side_effect=model_pick.NoModelAvailable()):
                none = voice.cite_model()
        assert (picked, chain.call_args.args, resolved.call_args.args, none) == (
            CITE_MODEL, ('asked', 'utility'), ('utility',), None)

    def test_is_none_when_the_check_cannot_be_read(self):
        with patch.object(voice.model_config, 'resolved_model_id', side_effect=RuntimeError('settings unreadable')):
            assert voice.cite_model() is None

    def test_a_persona_session_s_input_names_it_and_none_when_no_model_passes(self, stores):
        store, _ = stores
        with patch.object(voice, 'cite_model', return_value=CITE_MODEL):
            cited = base._evidence_of(store, base._mint(store)['session_id'])
        with patch.object(voice, 'cite_model', return_value=None):
            uncited = base._evidence_of(store, base._mint(store)['session_id'])
        assert (cited.get('cite_model_id'), 'cite_model_id' in uncited) == (CITE_MODEL, False)

    def test_a_product_interview_s_input_names_none(self, stores):
        store, _ = stores
        with patch.object(voice, 'cite_model', return_value=CITE_MODEL):
            sid = base._mint_product(store)['session_id']
        assert 'cite_model_id' not in base._evidence_of(store, sid)
