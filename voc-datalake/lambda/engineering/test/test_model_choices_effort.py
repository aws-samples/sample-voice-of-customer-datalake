"""(7.607.00) A card's own effort reaches the model its role runs only where the harness applies it: a model
``effort.CLAUDE_EFFORT`` names (by its Kiro name on Kiro; ``auto`` never), so the Registry says it only there."""
from __future__ import annotations

import pytest

from engineering.model_choices import card_effort, effort_applies

OPUS = 'global.anthropic.claude-opus-5-5'


@pytest.mark.parametrize(('choice', 'harness', 'applies'), [
    ('', 'native', True), ('opus', 'native', True), ('sonnet', 'native', True), ('auto', 'native', True),
    ('global.anthropic.claude-opus-5', 'native', False),
    ('', 'kiro', True), ('haiku', 'kiro', True), ('auto', 'kiro', False), ('claude-opus-5', 'kiro', False),
])
def test_a_cards_effort_reaches_only_a_model_the_table_names(choice, harness, applies):
    assert effort_applies(OPUS, choice, harness) is applies


def test_a_cards_effort_never_reaches_auto_on_kiro_nor_a_model_the_table_does_not_name():
    assert [effort_applies(OPUS, choice, 'kiro') for choice in ('', 'haiku', 'auto', 'claude-opus-5')] == [
        True, True, False, False]
    assert [effort_applies(OPUS, choice, 'native') for choice in ('auto', 'global.anthropic.claude-opus-5')] == [
        True, False]


def test_the_registry_says_a_cards_effort_only_where_it_reaches_the_model():
    card = {'model': OPUS, 'effort': 'high', 'runs_on': 'native'}
    assert ([card_effort({**card, 'model_choice': choice}) for choice in (None, 'global.anthropic.claude-opus-5')],
            card_effort({**card, 'effort': None}), card_effort({**card, 'harness': 'cli'})) == (
        ['high', None], None, None)


def test_on_kiro_the_registry_says_a_cards_effort_for_its_model_and_never_for_auto():
    card = {'model': OPUS, 'effort': 'high', 'runs_on': 'kiro'}
    assert [card_effort({**card, 'model_choice': choice}) for choice in (None, 'auto')] == ['high', None]
