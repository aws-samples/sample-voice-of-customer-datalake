"""The roles' and the runs' model choices as the Agents API shows, checks and saves them (7.58.00).

A choice is ``runtime/harness/model_choice.py``'s (``auto``, ``opus``, ``sonnet``, ``haiku``; since 7.607.00 ``fable``,
the native harness's alone, and ``sol``, ``terra``, ``luna``, Kiro's alone; or another model id). Each
role has at most one in this deployment (the Registry's, ``settings.py`` ``ROLE_MODELS_KEY``), over its card's
``model.id`` (the default: a card names no choice); a run may name one for every role (Run now's ``model``). Which harness a role runs on is the deployment's switch (``-c engineeringHarness``,
``runtime/harness_switch.py``), so a choice is checked for it:

- the shape, always (``ModelChoiceError``, 400);
- on the native harness, a choice's Bedrock model must be one this deployment grants and prices
  (``harness_switch.native_models``, from the Agents API's own ``ENGINEERING_MODEL_PRICES``): refused when it is saved,
  and again at the run's start (``runtime/handler.py`` ``_start_models``), never by widening a grant;
- on Kiro, any id Kiro's model service takes: Kiro checks it when the session starts (``harness/kiro.py``).
"""
from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Any, Literal

from engineering.runtime.harness.effort import CLAUDE_EFFORT
from engineering.runtime.harness.kiro_pin import KIRO_EFFORT, kiro_model
from engineering.runtime.harness.model_choice import (
    ModelChoiceError,
    bedrock_model,
    checked,
    native_only,
    not_enabled,
    not_on_kiro,
    recorded_mode,
)
from engineering.runtime.harness_switch import (
    FABLE_RETENTION_ENV,
    HARNESS_ENV,
    kiro_roles,
    native_models,
    refusal,
    retention_held,
)
from engineering.runtime.interface import RuntimeRefused
from engineering.settings import RoleModel

Harness = Literal['native', 'kiro']


def on_kiro(env: Mapping[str, str]) -> frozenset[str]:
    """The roles this deployment runs on Kiro (none for a switch off its shape: the stack refuses one at synth)."""
    try:
        return kiro_roles(env.get(HARNESS_ENV))
    except RuntimeRefused:
        return frozenset()


def runs_on(role: str, env: Mapping[str, str]) -> Harness:
    return 'kiro' if role in on_kiro(env) else 'native'


def enabled_models(env: Mapping[str, str]) -> list[str]:
    """The Bedrock models the native harness may run here, sorted ([] when the price setting is off its shape)."""
    try:
        return sorted(native_models(env))
    except RuntimeRefused:
        return []


def refused_models(env: Mapping[str, str]) -> dict[str, str]:
    """(7.614.00) The models this deployment grants and prices but holds back for the account's data retention (Fable
    5.2 until the mode reads ``aws_review``: ``harness_switch.retention_held``), each with why, as the Registry shows
    them greyed beside ``enabled_models`` ({} when the price setting is off its shape)."""
    try:
        mode = recorded_mode(env.get(FABLE_RETENTION_ENV, ''))
        return {model: not_enabled(model, mode=mode) for model in sorted(retention_held(env))}
    except RuntimeRefused:
        return {}


def retention_mode(env: Mapping[str, str]) -> str:
    """(7.614.00) The account's data retention mode the deployment recorded (``unknown`` when none is), as the Registry
    says it beside ``refused_models``."""
    return recorded_mode(env.get(FABLE_RETENTION_ENV, '')) or 'unknown'


def check(value: object, roles: Iterable[str], env: Mapping[str, str]) -> str:
    """``value`` as a choice for ``roles`` ('' for none), or ``ModelChoiceError``: off its shape, or a Bedrock model
    this deployment does not enable when one of the roles runs on the native harness; (7.607.00) or Fable when one
    of them runs on Kiro (``model_choice.native_only``)."""
    choice = checked(value)
    if choice and native_only(choice) and set(roles) & on_kiro(env):
        raise ModelChoiceError(not_on_kiro(choice))
    if not choice or set(roles) <= on_kiro(env):
        return choice
    model = bedrock_model(choice, '')
    if model and model not in enabled_models(env):
        raise ModelChoiceError(refusal(model, env))
    return choice


def effort_applies(card_model: str, choice: str, harness: Harness) -> bool:
    """(7.607.00) Whether a card's own effort reaches the model its role runs with ``choice`` ('' for none): a model
    ``effort.CLAUDE_EFFORT`` names (by its Kiro name on Kiro, ``auto`` never), as the harness applies it; else the
    model runs at its own default."""
    if harness == 'kiro':
        name = kiro_model(choice, chosen=True) if choice else kiro_model(card_model)
        return bool(name) and name in KIRO_EFFORT
    return bedrock_model(choice, card_model) in CLAUDE_EFFORT


def deployment_choices(stored: Mapping[str, RoleModel]) -> dict[str, str]:
    """Each role's choice here (the Registry's); only the roles that have one."""
    return {role: model.choice for role, model in stored.items() if model.choice}


def card_fields(role: str, stored: Mapping[str, RoleModel], env: Mapping[str, str]) -> dict[str, Any]:
    """What a Registry card says of its role's model choice (a made card: its base role's)."""
    found = stored.get(role)
    return {'model_choice': found.choice if found is not None and found.choice else None,
            'model_choice_updated_at': found.updated_at if found is not None else None,
            'model_choice_updated_by': found.updated_by if found is not None else None,
            'runs_on': runs_on(role, env)}


def card_effort(card: Mapping[str, Any]) -> str | None:
    """(7.607.00) The effort a Registry card says (``card_fields`` merged in): its skill's, only where it reaches the
    model the role runs with its choice (``effort_applies``); None where that model runs at its own default."""
    effort = card.get('effort')
    if not isinstance(effort, str) or card.get('harness') == 'cli':
        return None   # (the cli harness, Claude Code's, takes no effort: its model runs at its own)
    harness: Harness = 'kiro' if card.get('runs_on') == 'kiro' else 'native'
    return effort if effort_applies(str(card.get('model', '')), str(card.get('model_choice') or ''), harness) else None
