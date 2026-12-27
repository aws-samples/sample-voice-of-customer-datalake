"""Which harness a launch runs (7.53.00): the native one (the skill's own adapter, the Bedrock Converse loop for every
shipped skill) or Kiro CLI over ACP (``harness/kiro.py``), per deployment and per role.

The deployment's switch is ``-c engineeringHarness`` (lib/stacks/engineering-runtime.ts, to this function as
``ENGINEERING_HARNESS``): ``native`` (the default: nothing changes until a live run proves Kiro), ``kiro`` (every
launchable role), or ``kiro:<role>,<role>`` (only those roles; the others stay native). A launch of a role on Kiro
has its skill's argv rewritten to ``--adapter kiro`` with the pinned kiro-cli version and the deployment's key parameter
(``ENGINEERING_KIRO_KEY_PARAMETER``: ``/[<prefix>-]voc/engineering-kiro/api-key``); its egress gains the Kiro service
and SSM (``egress.kiro_hosts``). The session row keeps the argv, so a continuation runs on the harness its agent
started on, whatever the switch says by then.
"""
from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from typing import Final

from engineering.connectors.identity import AGENT_ROLES
from engineering.runtime.harness.kiro_pin import KEY_PARAMETER_RE, KIRO_CLI_VERSION, kiro_model
from engineering.runtime.harness.model_choice import FABLE_RETENTION_ENV as MODE_ENV
from engineering.runtime.harness.model_choice import (
    KIRO_FABLE,
    bedrock_model,
    listed_fable,
    native_only,
    needs_retention,
    no_listed_fable,
    not_enabled,
    recorded_mode,
    retention_set,
    seat_kiro_fable,
)
from engineering.runtime.interface import RuntimeRefused

HARNESS_ENV: Final = 'ENGINEERING_HARNESS'
KEY_PARAMETER_ENV: Final = 'ENGINEERING_KIRO_KEY_PARAMETER'
NATIVE: Final = 'native'
KIRO: Final = 'kiro'
#: The roles a deployment may run on Kiro: every launchable one (the coach is Learn's, never launched).
KIRO_ROLES: Final = frozenset(AGENT_ROLES - {'coach'})


def kiro_roles(value: str | None) -> frozenset[str]:
    """The roles ``value`` (the switch) runs on Kiro: none for ``native`` (or unset), all for ``kiro``, the named ones
    for ``kiro:<role>,…``; anything else is refused (the stack checks it at synth too)."""
    text = (value or NATIVE).strip()
    if text == NATIVE:
        return frozenset()
    if text == KIRO:
        return KIRO_ROLES
    named = text.removeprefix(f'{KIRO}:')
    roles = frozenset(role.strip() for role in named.split(',') if role.strip())
    if not text.startswith(f'{KIRO}:') or not roles or not roles <= KIRO_ROLES:
        raise RuntimeRefused(f'{HARNESS_ENV} is native, kiro, or kiro:<role>,<role> (roles: {sorted(KIRO_ROLES)})')
    return roles


def is_kiro(argv: Sequence[str]) -> bool:
    """Whether a launch's harness argv runs the Kiro adapter."""
    return any(argv[index] == '--adapter' and argv[index + 1] == KIRO for index in range(len(argv) - 1))


def key_parameter(env: Mapping[str, str]) -> str:
    """The Kiro key's parameter in the running scope (8.00.00: the run's; a workspace's own,
    ``/voc/engineering-kiro/ws/<ws>/api-key``, shared/engineering_parameters.py ``scoped_name``; the deployment's own
    scope keeps ``KEY_PARAMETER_ENV``'s name): '' when the deployment names none. A workspace with no key stored has
    none: its launch on Kiro fails reading it, never reads another scope's."""
    from shared.engineering_parameters import scoped_name
    return scoped_name(env.get(KEY_PARAMETER_ENV, ''))


def harness_for(argv: Sequence[str], role: str, env: Mapping[str, str], model: str = '') -> tuple[str, ...]:
    """The argv a launch of ``role`` runs: its skill's as it is, or (the role on Kiro) the same with ``--adapter kiro``,
    the pinned kiro-cli, the key's parameter (the run's scope's: ``key_parameter``) and (7.58.00) ``--kiro-model`` when
    the launch chose one. Refused when the role is on Kiro without a key parameter, or with an argv that names no
    adapter."""
    if role not in kiro_roles(env.get(HARNESS_ENV)):
        return tuple(argv)
    parameter = key_parameter(env)
    if not KEY_PARAMETER_RE.fullmatch(parameter):
        raise RuntimeRefused(f'the {role} runs on Kiro, but this deployment names no Kiro key parameter')
    if '--adapter' not in argv[:-1]:
        raise RuntimeRefused(f'the {role}\'s harness names no adapter to run on Kiro')
    at = list(argv).index('--adapter')
    return (*argv[:at], '--adapter', KIRO, *argv[at + 2:], '--kiro-version', KIRO_CLI_VERSION,
            '--kiro-key-parameter', parameter, *(('--kiro-model', model) if model else ()))


# -- the model a launch runs (7.58.00) -------------------------------------------------------------------------------

#: The deployment's model prices (``-c engineeringModelPrices`` over ``caps.DEFAULT_TOKEN_PRICES``), the runtime's and
#: the Agents API's environment.
MODEL_PRICES_ENV: Final = 'ENGINEERING_MODEL_PRICES'
#: (7.614.00) This account's Bedrock data retention mode as the deployment's retention resource read it back
#: (lib/stacks/engineering-fable-retention.ts): the runtime's environment, and (7.616.00) the Agents API's for each
#: request, the record read at request time (``model_choices.request_env``, ``harness/retention_record.py``).
FABLE_RETENTION_ENV: Final = MODE_ENV


def granted_and_priced(env: Mapping[str, str]) -> frozenset[str]:
    """The models the agents' roles are granted here (the inference scope's) that the deployment also prices."""
    from engineering.runtime.caps import model_prices
    from shared.model_config import agent_model_ids, inference_scope
    return agent_model_ids(inference_scope(env)) & frozenset(model_prices(env.get(MODEL_PRICES_ENV)).prices)


def refusal(model: str, env: Mapping[str, str]) -> str:
    """(7.614.00) Why the native harness cannot run ``model`` here (``model_choice.not_enabled``): for Fable, the
    retention's sentence with the recorded mode where this deployment's inference scope grants it, else that it is not
    offered (eu); a Fable id not granted and priced here, that it is not enabled."""
    from shared.model_config import inference_scope
    try:
        held = model in granted_and_priced(env)
    except RuntimeRefused:
        held = True   # (a price setting off its shape: the retention, as before, is what is said)
    return not_enabled(model, granted=inference_scope(env) != 'eu',
                       mode=recorded_mode(env.get(FABLE_RETENTION_ENV, '')), held=held)


def retention_held(env: Mapping[str, str]) -> frozenset[str]:
    """(7.614.00) The granted and priced models held back only by the account's data retention: those that need
    ``aws_review`` (``model_choice.needs_retention``) while the recorded mode is anything else, or none."""
    if retention_set(env.get(FABLE_RETENTION_ENV, '')):
        return frozenset()
    return frozenset(model for model in granted_and_priced(env) if needs_retention(model))


def native_models(env: Mapping[str, str]) -> frozenset[str]:
    """The Bedrock models the native harness may run here: the ones the agents' roles are granted (the Claude
    allowlist, ``shared/model_config.py`` ``ALLOWED_MODEL_IDS``, in lockstep with the stacks' grant) that the deployment
    also prices (``caps.model_prices``), so no model is run that the cost caps cannot price, and no grant is widened for
    one; a model that does not think adaptively runs too (7.58.01: the Converse loop asks only the ones that do for
    their thinking, ``converse_loop.model_request_fields``). Any other is ``model_choice.not_enabled``. (7.607.00) The
    agents' own models (``AGENT_ONLY_MODELS``: Fable 5.2) are granted to the agents' roles too, but only under an
    inference scope with their profile (``agent_model_ids``: global, never eu), so only there are they run. (7.614.00)
    Fable, priced by default, only where the account's data retention reads ``aws_review`` (``retention_held``)."""
    return granted_and_priced(env) - retention_held(env)


def argv_model(argv: Sequence[str]) -> str:
    """The ``--model`` an argv names ('' for none)."""
    items = list(argv)
    return items[items.index('--model') + 1] if '--model' in items[:-1] else ''


def reads_listing(role: str, env: Mapping[str, str], choice: str) -> bool:
    """(8.00.00) Whether ``choice`` for ``role`` is a person's Fable choice on Kiro (``model_choice.native_only``, never
    the judgement seats' mark), whose launch, and the start that records it, read the scope's Kiro key listing for the
    Fable name to run (``with_model``'s ``listed``)."""
    return (bool(choice) and not choice.startswith(KIRO_FABLE) and native_only(choice)
            and role in kiro_roles(env.get(HARNESS_ENV)))


def with_model(argv: Sequence[str], role: str, env: Mapping[str, str], choice: str,
               listed: Iterable[str] = ()) -> tuple[tuple[str, ...], str]:
    """A launch's argv with the model ``choice`` applied (``model_choice.py``), and the model it asks for: on Kiro,
    ``harness_for`` with the choice's Kiro model (``kiro_pin.kiro_model``; no choice: none, and the session asks for
    Kiro's name for the skill's model, or stops when Kiro has none: ``harness/kiro.py``); (8.00.00) a Fable choice on
    Kiro, the Fable model the scope's Kiro key ``listed`` (``model_choice.listed_fable``), refused while it names none;
    on the native harness, the skill's argv with ``--model`` the choice's Bedrock model, refused (``RuntimeRefused``)
    unless the deployment grants and prices it (``native_models``). No choice: the argv as before 7.58.00."""
    default = argv_model(argv)
    on_kiro = role in kiro_roles(env.get(HARNESS_ENV))
    if choice.startswith(KIRO_FABLE):
        # (7.616.00) A judgement seat's Fable on Kiro, the listed name after the mark (engineering/judgement_fable.py):
        # the mark is lifted only for a judgement seat and only on Kiro.
        if not on_kiro or not seat_kiro_fable(role, choice):
            raise RuntimeRefused(f'the {role} may not run the judgement seats\' Fable mark: only a judgement seat, on '
                                 'Kiro, under the "Use Fable for the judgement seats" setting')
        name = choice[len(KIRO_FABLE):]
        return harness_for(argv, role, env, name), name
    if on_kiro:
        if reads_listing(role, env, choice):
            # (8.00.00, the owner's "allow it": a person's Fable runs the key's listed Fable name, never a guess)
            listed_name = listed_fable(listed, choice)
            if listed_name is None:
                raise RuntimeRefused(no_listed_fable(choice))
            return harness_for(argv, role, env, listed_name), listed_name
        chosen = (kiro_model(choice, chosen=True) or '') if choice else ''
        return harness_for(argv, role, env, chosen), chosen or kiro_model(default) or default
    model = bedrock_model(choice, default)
    if model == default:
        return tuple(argv), default
    if model not in native_models(env):
        raise RuntimeRefused(refusal(model, env))
    if not default:
        raise RuntimeRefused(f'the {role}\'s harness names no model to replace with {model}')
    items = list(argv)
    items[items.index('--model') + 1] = model
    return tuple(items), model
