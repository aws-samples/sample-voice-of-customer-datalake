"""The roles' and the runs' model choices as the Agents API shows, checks and saves them (7.58.00).

A choice is ``runtime/harness/model_choice.py``'s (``auto``, ``opus``, ``sonnet``, ``haiku``; since 7.607.00 ``fable``,
on both harnesses (8.00.00: on Kiro, the Fable model the scope's Kiro key listing names), and ``sol``, ``terra``,
``luna``, Kiro's alone; or another model id). Each
role has at most one in this deployment (the Registry's, ``settings.py`` ``ROLE_MODELS_KEY``), over its card's
``model.id`` (the default: a card names no choice); a run may name one for every role (Run now's ``model``). Which harness a role runs on is the deployment's switch (``-c engineeringHarness``,
``runtime/harness_switch.py``), so a choice is checked for it:

- the shape, always (``ModelChoiceError``, 400);
- on the native harness, a choice's Bedrock model must be one this deployment grants and prices
  (``harness_switch.native_models``, from the Agents API's own ``ENGINEERING_MODEL_PRICES``): refused when it is saved,
  and again at the run's start (``runtime/handler.py`` ``_start_models``), never by widening a grant; and one the
  model check passes now (``failing_now``: shared/model_config.py ``check_verdicts``, the deployment's stored check),
  refused in the check's words (``check_refusal``) and listed with the refused models;
- on Kiro, any id Kiro's model service takes: Kiro checks it when the session starts (``harness/kiro.py``); (8.00.00)
  a Fable choice only while the scope's Kiro key listing names a Fable model (``check``'s ``listed``,
  ``kiro_listing``), checked again at the start and at each launch (``runtime/handler.py``).

(7.616.00) The account's Fable retention record is read for each request (``request_env``: the record's SSM
parameter, cached 60 s in the warm function, ``harness/retention_record.py``): each route builds that env once and
passes it to every reader here, so one request sees one value.
"""
from __future__ import annotations

import os
from collections.abc import Callable, Iterable, Mapping
from functools import cache
from typing import Any, Literal

from botocore.exceptions import BotoCoreError, ClientError

from engineering.runtime.harness.effort import CLAUDE_EFFORT
from engineering.runtime.harness.kiro_pin import KIRO_EFFORT, kiro_model
from engineering.runtime.harness.model_choice import (
    ModelChoiceError,
    bedrock_model,
    checked,
    listed_fable,
    native_only,
    no_listed_fable,
    not_enabled,
    recorded_mode,
)
from engineering.runtime.harness.retention_record import PRICE_RECORD, RetentionRecords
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


@cache
def _retention_ssm() -> Any:
    """(7.616.00) SSM for the retention record's one GetParameter, with short timeouts and one attempt (a request
    waits at most about 3 s on it; a failure is the unreadable record, or once the last value, read again after the
    window)."""
    import boto3
    from botocore.config import Config

    return boto3.client('ssm', config=Config(connect_timeout=1, read_timeout=2, retries={'total_max_attempts': 1}))


#: (7.616.00) The Agents API's one reader of the record (its warm function's cache).
RECORDS = RetentionRecords(_retention_ssm, (ClientError, BotoCoreError))


def request_env() -> dict[str, str]:
    """(7.616.00) The Agents API's environment for one request, its ``ENGINEERING_FABLE_RETENTION`` the record read
    now (``RECORDS``: the parameter the env names, cached; else the env's own): built once per request and passed to
    every reader, so one request sees one value."""
    return RECORDS.env_with_record(os.environ)


#: (7.617.00) The readiness route's reader of the Fable price record (``harness/retention_record.py`` ``PRICE_RECORD``:
#: its own parameter, the same window and cache rules).
PRICE_RECORDS = RetentionRecords(_retention_ssm, (ClientError, BotoCoreError), names=PRICE_RECORD)


def readiness_env() -> dict[str, str]:
    """(7.617.00) ``request_env`` with the Fable price record read too (``ENGINEERING_MODEL_PRICE_READ``, from the
    parameter ``ENGINEERING_FABLE_PRICE_PARAMETER`` names, cached): only readiness reads it (its ``fable_price``)."""
    return PRICE_RECORDS.env_with_record(request_env())


def on_kiro(env: Mapping[str, str]) -> frozenset[str]:
    """The roles this deployment runs on Kiro (none for a switch off its shape: the stack refuses one at synth)."""
    try:
        return kiro_roles(env.get(HARNESS_ENV))
    except RuntimeRefused:
        return frozenset()


def runs_on(role: str, env: Mapping[str, str]) -> Harness:
    return 'kiro' if role in on_kiro(env) else 'native'


def check_refusal(model: str) -> str:
    """What a choice of a model the model check fails is refused with, and why the Registry greys it."""
    return (f'{model} does not pass the model check now (it cannot be called in this account): check Administration '
            '-> AI models (GET /settings/model lists what can run)')


def failing_now() -> frozenset[str]:
    """The models the deployment's model check fails now (shared/model_config.py ``check_verdicts``, read with the
    model settings on their cache): none with no check yet, another release's row, or ``-c modelCheckEnforce=false``."""
    from shared.model_config import check_verdicts

    return frozenset(model for model, passes in (check_verdicts() or {}).items() if not passes)


def enabled_models(env: Mapping[str, str]) -> list[str]:
    """The Bedrock models the native harness may run here, sorted: granted, priced and passing the model check ([]
    when the price setting is off its shape)."""
    try:
        return sorted(native_models(env) - failing_now())
    except RuntimeRefused:
        return []


def refused_models(env: Mapping[str, str]) -> dict[str, str]:
    """(7.614.00) The models this deployment grants and prices but holds back, each with why, as the Registry shows
    them greyed beside ``enabled_models`` ({} when the price setting is off its shape): for the account's data retention
    (Fable 5.2 until the mode reads ``aws_review``: ``harness_switch.retention_held``), and those the model check fails
    now (``check_refusal``)."""
    try:
        mode = recorded_mode(env.get(FABLE_RETENTION_ENV, ''))
        held = {model: not_enabled(model, mode=mode) for model in retention_held(env)}
        failing = {model: check_refusal(model) for model in native_models(env) & failing_now() if model not in held}
        return dict(sorted({**held, **failing}.items()))
    except RuntimeRefused:
        return {}


def retention_mode(env: Mapping[str, str]) -> str:
    """(7.614.00) The account's data retention mode the deployment recorded (``unknown`` when none is), as the Registry
    says it beside ``refused_models``."""
    return recorded_mode(env.get(FABLE_RETENTION_ENV, '')) or 'unknown'


def _none_listed() -> tuple[str, ...]:
    """No Kiro listing (``check``'s default: a Fable choice for a role on Kiro is refused without one)."""
    return ()


def kiro_listing(table: Any) -> Callable[[], tuple[str, ...]]:
    """(8.00.00) ``check``'s reader of the request's scope's stored Kiro key listing (shared/engineering_kiro_key.py
    ``stored_listing``, the listing the judgement seats' setting reads: none listed when there is none, or no key
    now), read at most once and only when ``check`` needs it; none for no table (a deployment without voc-agents)."""
    @cache
    def read() -> tuple[str, ...]:
        if table is None:
            return ()
        from shared.engineering_kiro_key import stored_listing
        return tuple(str(name) for name in stored_listing(table)['models'])
    return read


def check(value: object, roles: Iterable[str], env: Mapping[str, str],
          listed: Callable[[], Iterable[str]] = _none_listed) -> str:
    """``value`` as a choice for ``roles`` ('' for none), or ``ModelChoiceError``: off its shape, or a Bedrock model
    this deployment does not enable when one of the roles runs on the native harness; (8.00.00) or Fable when one of
    them runs on Kiro and the scope's Kiro key listing (``listed``, read only then: ``kiro_listing``; none by default)
    names no Fable model (``model_choice.no_listed_fable``). A read of the listing that fails raises as it is (the route
    answers 503)."""
    choice = checked(value)
    if (choice and native_only(choice) and set(roles) & on_kiro(env)
            and listed_fable(listed(), choice) is None):
        raise ModelChoiceError(no_listed_fable(choice))
    if not choice or set(roles) <= on_kiro(env):
        return choice
    model = bedrock_model(choice, '')
    if model and model not in enabled_models(env):
        raise ModelChoiceError(check_refusal(model) if _granted(model, env) else refusal(model, env))
    return choice


def _granted(model: str, env: Mapping[str, str]) -> bool:
    """Whether ``model`` is granted and priced here (so a refusal of it is the model check's, not the grant's)."""
    try:
        return model in native_models(env)
    except RuntimeRefused:
        return False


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
    if not isinstance(effort, str):
        return None
    harness: Harness = 'kiro' if card.get('runs_on') == 'kiro' else 'native'
    return effort if effort_applies(str(card.get('model', '')), str(card.get('model_choice') or ''), harness) else None
