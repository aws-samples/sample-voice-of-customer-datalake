"""The model an engineering agent runs on (7.58.00): one choice per role (and per run), for both harnesses.

A choice is a string: one of the named choices (``auto``, ``opus``, ``sonnet``, ``haiku``, ``fable``, ``sol``, ``terra``, ``luna``), or another model id a
person typed ("Other model…", ``MODEL_ID``: letters, digits and ``._:/-``, at most 128 characters, no spaces and no
``//``, so never a URL). '' is no choice: the role's default, as before 7.58.00. Each harness maps it its own way:

- **Kiro** (``kiro_pin.kiro_model(choice, chosen=True)``): the named ones to Kiro's own ids (``claude-opus-5.5``…, and
  ``auto``, Kiro choosing per task), a Claude Bedrock id to Kiro's name for it, another id as it is. Kiro checks it
  when the session starts (``session/set_config_option`` ``model``): ``harness/kiro.py`` stops the step for a person
  when Kiro does not take it (``ModelRefused``), never running another model.
- **Native** (``bedrock_model``, the Bedrock Converse loop): the named ones to the Claude 5.5 global inference
  profiles; ``auto`` is Kiro's alone, so on the native harness it is the role's default; another id as it is, which
  the launch refuses unless the deployment both grants it (the agents' Claude allowlist) and prices it
  (``runtime/caps.py`` ``DEFAULT_TOKEN_PRICES`` and ``-c engineeringModelPrices``): least privilege, never a wider
  grant.
- (7.607.00) ``fable`` (Fable 5.2), the agents' own model (granted only under the global inference scope): on the native
  harness, Bedrock's Fable profile. (8.00.00, the owner's decision of 2026-12-26: "allow it") On Kiro, a person's
  Fable choice, by the named choice or by any id naming it (``native_only``), runs the Fable model the scope's Kiro key
  listing names (``listed_fable``: the choice itself where the listing names it, else the listing's first Fable name),
  the same matching and listing as "Use Fable for the judgement seats" (``KIRO_FABLE``, engineering/judgement_fable.py),
  in the key's Kiro region; refused only while the listing names no Fable model, or there is no listing yet
  (``no_listed_fable``: Refresh models on the Kiro CLI card), at the save, the start and the launch. Such a call goes
  through Kiro, under Kiro's terms, outside the account's Bedrock data retention mode. ``sol``, ``terra`` and ``luna``
  (GPT 5.6 by Kiro's names) are Kiro's alone (``KIRO_ONLY``; ``not_enabled`` says so on the native harness).
- (7.614.00) Fable is priced by default, and runs only where the account's Bedrock data retention reads ``aws_review``
  (``needs_retention``; ``harness_switch.native_models``): until then ``not_enabled`` says ``FABLE_RETENTION``.

Standard library only, as ``kiro_pin.py``: the harness in each image and the Lambdas that launch an agent, check one
(readiness) or save a choice (the Agents API) share it.
"""
from __future__ import annotations

import re
from collections.abc import Iterable, Mapping
from typing import Final

#: Kiro's own choice per task (the named choices with their Kiro names: ``kiro_pin.KIRO_CHOICES``).
AUTO: Final = 'auto'
#: Each named choice on the native harness (Bedrock's global inference profiles; ``auto`` has none: the default).
#: (7.607.00) ``fable``: Fable 5.2, the agents' own model (``shared/model_config.py`` ``AGENT_ONLY_MODELS``), run only
#: where the deployment grants it (the global inference scope) and prices it, as any other.
BEDROCK_MODELS: Final[Mapping[str, str]] = {'opus': 'global.anthropic.claude-opus-5-5',
                                            'sonnet': 'global.anthropic.claude-sonnet-5-5',
                                            'haiku': 'global.anthropic.claude-haiku-5-5',
                                            'fable': 'global.anthropic.claude-fable-5-2'}
#: (7.607.00) The model a session goes on with, in a new conversation, when its own declines: Fable 5.2's is Opus 5.5
#: (Bedrock has no server-side fallback; ``converse_loop._fall_back``). (7.616.00) Here, so the supervisor keeps a
#: reported fallback only where it is this one (``supervisor.fallback_seen``: the status report is the session's own).
FALLBACK: Final[Mapping[str, str]] = {BEDROCK_MODELS['fable']: BEDROCK_MODELS['opus']}
#: (7.614.00, 7.616.00) Why a session fell back (the transcript's ``model_fallback`` and the status report's ``why``):
#: its model declined the task, or Bedrock refused it for the account's data retention (the supervisor keeps a reported
#: fallback with no other: ``supervisor.fallback_seen``).
FALLBACK_REFUSAL: Final = 'refusal'
FALLBACK_RETENTION: Final = 'retention_mode'
FALLBACK_WHYS: Final = (FALLBACK_REFUSAL, FALLBACK_RETENTION)
#: (7.607.00) The named choices only Kiro runs, by Kiro's names (``kiro_pin.KIRO_CHOICES`` holds them too): GPT 5.6
#: through kiro-cli (the owner's option B). On the native harness, which runs Claude alone, each is refused in its
#: own words (``not_enabled``).
KIRO_ONLY: Final[Mapping[str, str]] = {'sol': 'gpt-5.6-sol', 'terra': 'gpt-5.6-terra', 'luna': 'gpt-5.6-luna'}
#: Another model id a person typed: the shape of ``runtime/caps.py`` ``MODEL_ID``, at most 128 characters.
MODEL_ID: Final = re.compile(r'[A-Za-z0-9][A-Za-z0-9._:/-]{0,127}\Z')
SHAPE: Final = ('a model is auto, opus, sonnet, haiku, fable, sol, terra or luna, or a model id (letters, digits and '
                '._:/-, at most 128 characters, no spaces, no URL)')
#: (7.616.00) A judgement seat's Fable on Kiro, the listed Kiro name after it (engineering/judgement_fable.py):
#: applied at a start, never stored as a choice (``checked`` refuses it), and lifted for a judgement seat on Kiro alone
#: (harness_switch.py ``with_model``). (8.00.00) A person's Fable choice for a role on Kiro needs no mark: its launch
#: reads the key's listing and runs the listed name (``listed_fable``).
KIRO_FABLE: Final = 'kiro-fable:'
#: (7.616.00) The judgement seats, the only roles the mark is lifted for (engineering/judgement_fable.py ``SEATS``).
JUDGEMENT_SEATS: Final = frozenset({'commit-reviewer', 'coordinator', 'final-go', 'hunter', 'plan-reviewer',
                                    'pr-reviewer'})


def seat_kiro_fable(role: str, choice: str) -> bool:
    """(7.616.00) Whether ``choice`` is the judgement seats' setting's Fable on Kiro for ``role``: the mark, a name after
    it, and a judgement seat. Every other use of the mark is refused (``checked``; harness_switch.py ``with_model``)."""
    return role in JUDGEMENT_SEATS and choice.startswith(KIRO_FABLE) and len(choice) > len(KIRO_FABLE)


_FABLE = re.compile(r'(?:\A|[^a-z])fable(?:[^a-z]|\Z)')
#: (7.614.00) The account's Bedrock data retention mode Fable 5.2 runs only at (the design note's section 7: the
#: retention resource sets ``aws_review`` from ``inherit`` or ``default`` and records what it read back,
#: ``harness_switch.FABLE_RETENTION_ENV``). Any other mode, or none recorded, refuses it by name (``needs_retention``).
RETENTION_MODE: Final = 'aws_review'
#: (7.614.00) The environment variable the recorded mode comes in (the retention resource's read-back); the Agents API
#: (7.616.00) has its parameter's name instead and reads it per request (``retention_record.py``).
FABLE_RETENTION_ENV: Final = 'ENGINEERING_FABLE_RETENTION'
#: (7.614.00) The record's mark of an Update whose put was refused (``<mode>;put-refused=<code>``: the retention
#: resource's ``PUT_REFUSED_MARK``; the Agents API's record only, the runtime gets the mode alone).
PUT_REFUSED_MARK: Final = ';put-refused='


def retention_set(record: str) -> bool:
    """(7.614.00) Whether Fable may run: the record is exactly ``aws_review`` (one rule for every reader)."""
    return record == RETENTION_MODE


def recorded_mode(record: str) -> str:
    """(7.614.00) The mode a retention record holds, for display only (the record without a refused put's mark):
    whether Fable may run is ``retention_set``'s. (7.616.00) An unreadable record (``UNREADABLE_MARK``) shows as
    ``unknown``: no mode was read."""
    if record.startswith(UNREADABLE_MARK):
        return 'unknown'
    return record.partition(PUT_REFUSED_MARK)[0]


def put_refused(record: str) -> str:
    """(7.614.00) The AWS code of an Update's refused put the record names ('' when none)."""
    return record.partition(PUT_REFUSED_MARK)[2]


#: (7.616.00) The record the Agents API's reader gives when it could not read the record's parameter
#: (``retention_record.py``): ``unreadable;code=<code>``, never '' (no record named: no role runs Fable here) and never
#: ``aws_review``, so Fable stays refused (``retention_set``) and readiness names the cause, not a mode to set.
UNREADABLE_MARK: Final = 'unreadable;code='


def unreadable(code: str) -> str:
    """(7.616.00) The unreadable record for a failed read's ``code``."""
    return f'{UNREADABLE_MARK}{code}'


def unreadable_code(record: str) -> str:
    """(7.616.00) The code of an unreadable record ('' for any other record)."""
    return record.removeprefix(UNREADABLE_MARK) if record.startswith(UNREADABLE_MARK) else ''


#: (7.614.00) The recorded mode is the retention resource's read at the last full deploy that ran it (it runs again only
#: when one of its properties changes; since 7.616.00 the Agents API reads its SSM parameter at request time, within a
#: minute: ``retention_record.py``): how to read it again, and what that deploy does. (A deploy of the changed stacks
#: alone, CDK_DEPLOY_CHANGED=1, runs it too since 7.616.00: a new -c modelAgreementRetry changes VocProcessingStack.)
#: LOCKSTEP word for word: custom_resources/fable_retention/fable_retention.py, the nine locales' ``fableRetention``.
REREAD_HOW: Final = ('Run your usual full deploy (npm run deploy:infra with the same -c flags) '
                     'with a new -c modelAgreementRetry=<value> (letters, digits, . _ -; e.g. 20261218); with the '
                     'switch on, inherit or default is set to aws_review; add -c engineeringFableRetention=false to '
                     'only read it.')
REDEPLOY: Final = 'Changed since? ' + REREAD_HOW
#: Why Fable is not run, as a person reads it (the launch, the Registry's save and greyed note and readiness all say
#: it, ``fable_retention``; the pointer is where readiness always shows, the automation's Set up drawer): the frontend's
#: ``modelChoice.issues.fableRetention`` (en) is this, word for word, its ``{{mode}}`` this ``{mode}``.
FABLE_RETENTION: Final = ("Fable needs this account's Bedrock data retention set to aws_review (Agent orchestration → "
                          'Automations → Set up or Change setup… → Before it can run), or choose another model; '
                          'recorded as {mode} at the last deploy. ' + REDEPLOY)
#: (7.614.00) Why Fable is not run under ``-c inferenceScope=eu``: no ``eu.`` profile, so no role is granted it, and the
#: account's retention has nothing to do with it.
FABLE_NOT_OFFERED: Final = ('Fable 5.2 is not offered under -c inferenceScope=eu: Amazon Bedrock has no eu. inference '
                            'profile for it, so this deployment grants it to no role.')
#: (7.614.00) What a fix says of the mode it names (readiness).
RETENTION_REREAD: Final = "The mode shown is the one the deployment's retention resource read at the last deploy. " + REDEPLOY


def fable_retention(mode: str) -> str:
    """(7.614.00) Why Fable is not run here, with the recorded ``mode`` ('' when none: ``unknown``)."""
    return FABLE_RETENTION.format(mode=mode or 'unknown')


def fable_retention_changed() -> str:
    """(7.614.00) Why a session's Fable fell back on Opus when Bedrock refused it for the data retention (the Converse
    loop's ``model_fallback`` detail; its fix is ``REREAD_HOW``): the session has no recorded mode (AgentCore sets
    none), and it ran only because the deployment recorded aws_review, so the retention changed since."""
    return ('Bedrock refused Fable in this session although the deployment recorded aws_review: the account\'s data '
            "retention may have changed since (or a narrower scope's setting applies).")


def needs_retention(model: str) -> bool:
    """(7.614.00) Whether ``model`` waits on the account's data retention: any id naming Fable (``native_only``'s token
    match: ``global.``, ``us.`` or a bare ``fable-5.2``), never one that merely contains the word."""
    return native_only(model)


class ModelChoiceError(ValueError):
    """A choice off its shape."""


def checked(value: object) -> str:
    """``value`` as a choice ('' for none: None or ''), stripped; ``ModelChoiceError`` for anything off its shape."""
    if value is None:
        return ''
    if not isinstance(value, str):
        raise ModelChoiceError(SHAPE)
    text = value.strip()
    if text and (not MODEL_ID.fullmatch(text) or '//' in text):
        raise ModelChoiceError(SHAPE)
    if text.startswith(KIRO_FABLE):   # (7.616.00: the judgement seats' setting's mark alone, never a person's choice)
        raise ModelChoiceError(SHAPE)
    return text


def bedrock_model(choice: str, default: str) -> str:
    """The model a native session runs: a named choice's profile, ``default`` (the role's) for none or ``auto``, else
    the id itself (``harness_switch.native_models`` says whether the deployment may run it)."""
    if not choice or choice == AUTO:
        return default
    return BEDROCK_MODELS.get(choice, choice)


def not_enabled(model: str, *, granted: bool = True, mode: str = '', held: bool = True) -> str:
    """Why a native session cannot run ``model``, as a person reads it: (7.607.00) a Kiro-only choice is Kiro's;
    (7.614.00) Fable, priced by default, waits on the account's data retention (``fable_retention``, with the recorded
    ``mode``) where the deployment grants it (``granted``: its inference scope has Fable's profile), else is not offered
    at all (``FABLE_NOT_OFFERED``, an eu deployment: ``harness_switch.refusal`` says which); a Fable id this deployment
    does not grant and price (``held`` False: a typed ``us.`` id under the global scope, say) is not enabled, as any
    other model."""
    if needs_retention(model) and not granted:
        return FABLE_NOT_OFFERED
    if needs_retention(model) and held:
        return fable_retention(mode)
    if model in KIRO_ONLY:
        return (f'{model} is a Kiro model ({KIRO_ONLY[model]}): it runs only for a role on the Kiro harness '
                '(-c engineeringHarness, docs/deployment.md).')
    return (f"{model} isn't enabled in this deployment. An admin adds it with -c engineeringModelPrices "
            '(docs/deployment.md).')


def native_only(choice: str) -> bool:
    """(7.607.00) ``choice`` names Fable (``fable``, or an id with a ``fable`` token: ``claude-fable-5.2``, ``fable-5.2``).
    On the native harness, Bedrock's Fable; (8.00.00) on Kiro, the Fable model the key's listing names
    (``listed_fable``), refused while it names none (``no_listed_fable``). (The name is 7.607.00's, when a person's
    Fable ran natively alone.)"""
    return choice == 'fable' or _FABLE.search(choice.lower()) is not None


def listed_fable(listed: Iterable[str], choice: str = '') -> str | None:
    """(8.00.00) The Fable model a Kiro key's ``listed`` models name, which a Fable call on Kiro runs: ``choice`` itself
    where the listing names it and it names Fable (an id typed as Kiro lists it), else the first listed name that names
    Fable (``native_only``'s token match); None when the listing names none. The one matching for a person's Fable on
    Kiro and the judgement seats' (engineering/judgement_fable.py)."""
    names = list(listed)
    if choice and choice in names and native_only(choice):
        return choice
    return next((name for name in names if native_only(name)), None)


#: (8.00.00) Where a deployment administrator lists the Kiro key's models again (the SPA's Kiro CLI card).
REFRESH_HOW: Final = ('refresh them on the Kiro CLI card (Administration → Engineering agents → Kiro CLI → Refresh '
                      'models) once the key offers a Fable model')


def no_listed_fable(choice: str) -> str:
    """(8.00.00) Why a role on Kiro cannot run ``choice`` (``native_only``) now, as a person reads it: its Kiro key's
    listing names no Fable model, or the key has not been listed yet."""
    return (f"{choice} names Fable, which a role on Kiro runs as the Fable model its Kiro key's listing names, and this "
            f"key's models list none (or have not been listed yet): {REFRESH_HOW}, or choose another model.")


def chosen(run_choice: str, role_choice: str) -> str:
    """The choice a launch applies: the run's (one model for every role), else the role's (the Registry's); '' for
    none (the role's default, its card's ``model.id``: a card names no choice)."""
    return run_choice or role_choice
