"""The effort each Claude model runs at, on every harness: Converse sends it (``output_config.effort``), Kiro selects
it (``session/set_config_option`` ``effortLevel``). Standard library only.

Effort is Claude's main control for how much it thinks, and with it quality, latency and cost. Without one, each harness
falls back to its own default, and those differ (Bedrock's is the model's API default; Kiro's followed the session's
earlier choices), so the same role could think more on one harness than on the other. Each level here is the model's
API default (https://platform.claude.com/docs/en/build-with-claude/effort): what the Converse loop ran before it was
pinned. Change one only with an eval sweep that shows quality holds at the new level.
"""
from __future__ import annotations

from typing import Final

#: Each Claude model's effort, by its Bedrock id; a model not named runs at its own default. The table is its own bound
#: (7.58.01): each level is one Claude takes, as a test holds.
CLAUDE_EFFORT: Final = {
    'global.anthropic.claude-opus-5-5': 'medium',
    'global.anthropic.claude-sonnet-5-5': 'high',
    'global.anthropic.claude-haiku-5-5': 'medium',
    # (7.607.00) Fable 5.2's API default, high: a choice, never a card's.
    'global.anthropic.claude-fable-5-2': 'high',
}


#: Claude's effort levels, lowest first (``shared/model_config.py`` ``_EVERY_EFFORT``, which a test holds this to: the
#: harness ships alone in the images, so it keeps its own copy). A card's ``model.effort`` is one of them.
EFFORT_LEVELS: Final = ('low', 'medium', 'high', 'xhigh', 'max')


def claude_effort(model_id: str, card: str | None = None) -> str | None:
    """The effort ``model_id`` runs at: ``card``, the role's card's own (7.607.00, ``model: {id, effort}``), for a model
    this table names (each takes every level), else the table's level; None for a model it does not name, whatever the
    card says (a Registry choice may swap one in: it runs at its own default, and some refuse the field)."""
    if model_id not in CLAUDE_EFFORT:
        return None
    return card or CLAUDE_EFFORT[model_id]
