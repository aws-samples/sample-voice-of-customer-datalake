"""Which model a surface may run, by the model check (S2a; the owner's rule, the 12-20 rulings).

The pure rules, shared word for word with the stream Lambda (S2b) by one fixture of cases,
shared/test/model_pick_cases.json, which both suites run:

- **No check yet** (no row at all; a row another release stored, by its own ``release`` stamp, none counting as
  another release's: ruling S16-3; or no verdict read in this container yet, its first read failing): every model
  is usable, as before the check, and Bedrock is the judge. The first read starts the check; once this release's row
  exists, its verdicts rule.
- **A model the row holds** is usable if it passes, if its status is transient (``TRANSIENT``: the check could not
  read it, which says nothing lasting about the model; S4's page shows it "not confirmed"), or if its quota is not
  listed (``NOT_LISTED``, ruling S16-2: lasting, but no evidence it cannot be called). It is not usable only for a
  lasting failure (no access, not subscribed, not in the region, no quota). An expired row keeps its passes and fails
  what it says failed.
- **A model the row does not hold** (a custom model, never checked; a model offered since the row) is usable (the
  GET marks a custom model ``checked: false``; S4's page words the rest).
- **The walk:** the resolved model and the surface's capacity fallback order (its chain, as before the check, which
  shared/model_config.py has filtered to the surface's allowlist), each only if usable; and when the resolved model
  itself is not usable (a pick that stopped passing), the surface's home line first (its default's line: enrichment's
  is Haiku's, so a failing Opus pick there never falls to another Opus), newest first (the highest ``rank``), each of
  those line-mates in ``allowed`` (the surface's allowlist), then the chain. A held surface (the web search surface,
  the product extract, a model profile: ``home`` None) takes no home-line step: its own order is its line
  (ruling 4b). Each model once. Nothing usable: the call is refused with ``NO_MODEL``. So while every model passes the
  walk is the capacity fallback's own, unchanged.

``verdicts`` is ``{model id: usable}`` from the stored check (``verdicts_of``), or None for no check. ``ranked`` is
``{model id: (line, rank)}`` from shared/model_config.py's rows (the stream Lambda builds its own from its lockstep
copy of the allowlist: a rank that drifts fails a shared case).
"""
from __future__ import annotations

import os
from collections.abc import Collection, Iterable, Mapping
from typing import Final

from shared.exceptions import ServiceUnavailableError

#: What a call is refused with when no model of its walk is usable.
NO_MODEL: Final = ('No model is available for this right now: check Administration -> AI models '
                   '(GET /settings/model lists what can run).')
#: The stored check's passing status (shared/model_check.py reads it from here).
PASSES: Final = 'available'
#: Statuses that say nothing lasting about the model (the check could not read it): usable on the call path, and kept
#: once over by the check (shared/model_check.py). The GPT probe's ``no_capacity`` is a busy moment.
TRANSIENT: Final = frozenset({'access_unknown', 'quota_unknown', 'throttled', 'no_capacity', 'unavailable', 'not_ready',
                              'error'})
#: A lasting status a call may still run (S16-2): the quota reading names no quota for the model, which is
#: no evidence it cannot be called (its access is read on its own, and Bedrock enforces its quota). The page says so.
NOT_LISTED: Final = 'quota_not_listed'
#: The stored check's row (shared/model_check.py, the one writer; shared/model_config.py reads it with its settings).
CHECK_KEY: Final = {'pk': 'SETTINGS#model_check', 'sk': 'current'}


class NoModelAvailable(ServiceUnavailableError):
    """No model of a call's walk passes the model check: the call is refused, in words a person can act on."""

    def __init__(self) -> None:
        super().__init__(NO_MODEL)


def status_usable(status: object) -> bool:
    """Whether a stored verdict's status lets a call run its model: a pass, a transient read, or a quota not listed.
    A status that is not a string (a list or map in a damaged row) is no verdict, not usable, as shared/model_check.py
    reads it."""
    return isinstance(status, str) and (status in (PASSES, NOT_LISTED) or status in TRANSIENT)


#: The deployment a count names when its Lambda names no aggregates table and its own name says none either.
UNKNOWN_DEPLOYMENT: Final = 'unknown'
#: The dimension every count an alarm reads carries (8.00.00): the model check's, and every Powertools metric's.
DEPLOYMENT_DIMENSION: Final = 'Deployment'
#: The aggregates table's base name (lib/stacks/core-stack.ts): its physical name is ``[<prefix>-]voc-aggregates-
#: <account>-<region>``, as every function's is ``[<prefix>-]<base>-<account>-<region>``.
AGGREGATES_TABLE_BASE_NAME: Final = 'voc-aggregates'


def _named_after_service(env: Mapping[str, str]) -> str:
    """The aggregates table's name told by the function's own (``AWS_LAMBDA_FUNCTION_NAME``, Lambda's), when that is
    ``[<prefix>-]<its Powertools service>-<account>-<region>``: the service swapped for the table's base name. '' when
    the name is not of that shape (lib/stacks/dlq-alarms-deployment.test.ts holds each alarmed function to it)."""
    name, service = env.get('AWS_LAMBDA_FUNCTION_NAME', '').strip(), env.get('POWERTOOLS_SERVICE_NAME', '').strip()
    if not name or not service:
        return ''
    at = name.find(f'{service}-')
    if at < 0 or (at > 0 and name[at - 1] != '-'):
        return ''
    return f'{name[:at]}{AGGREGATES_TABLE_BASE_NAME}{name[at + len(service):]}'


def deployment_of(env: Mapping[str, str] | None = None) -> str:
    """The deployment a count names (its ``Deployment`` dimension) and its alarms read (ruling F1): the aggregates
    table's name, unique per deployment (its prefix, account and region; an internal name, already in the account's
    own CloudWatch), which every Lambda that resolves a model reads its settings from; on a function that names no
    aggregates table, the same name told by the function's own (``_named_after_service``, 8.00.00: no variable is
    added, so no function's environment grows). ``unknown`` without either: no alarm reads that value."""
    source = os.environ if env is None else env
    return source.get('AGGREGATES_TABLE', '').strip() or _named_after_service(source) or UNKNOWN_DEPLOYMENT


def deployment_dimensions(env: Mapping[str, str] | None = None) -> dict[str, str]:
    """``{'Deployment': <deployment_of>}``: the default dimension of the Powertools metrics (shared/logging.py), so
    two deployments in one account and region (a ``deploymentPrefix`` beside another) never count into each other's
    series, nor fire each other's alarms (shared/ops_alerts.py)."""
    return {DEPLOYMENT_DIMENSION: deployment_of(env)}


def release_now() -> str:
    """This Lambda's release (``APP_VERSION``: lib/utils/app-version-env.ts sets it on every function naming
    ``AGGREGATES_TABLE``, the settings API and its worker twin among them)."""
    return os.environ.get('APP_VERSION', '') or 'unknown'


def of_this_release(item: object, release: str) -> bool:
    """Whether a stored check row was written by ``release``, by its own ``release`` stamp (a row with none is another
    release's; never judged by its age). Another release's verdicts are no check yet on the call path and the pickers
    until this release's check lands (S16-3): calls run as before the check, and Bedrock is the judge."""
    return isinstance(item, Mapping) and item.get('release') == release


def verdicts_of(item: object) -> dict[str, bool] | None:
    """``{model id: usable}`` of a stored check row, or None for no row (no check yet)."""
    if not isinstance(item, Mapping):
        return None
    models = item.get('models')
    if not isinstance(models, Mapping):
        return {}
    return {str(model_id): isinstance(entry, Mapping) and status_usable(entry.get('status'))
            for model_id, entry in models.items()}


def usable(verdicts: Mapping[str, bool] | None, model_id: str) -> bool:
    """Whether a call may run ``model_id``: always with no check yet, and for a model the check does not hold; else by
    its verdict."""
    return verdicts is None or verdicts.get(model_id, True)


def line_mates(model_id: str, ranked: Mapping[str, tuple[str, int]]) -> list[str]:
    """``model_id``'s line, newest first, itself included (none for a model with no line: a custom model)."""
    line = ranked.get(model_id)
    if line is None:
        return []
    return [other for other, (other_line, _rank) in sorted(ranked.items(), key=lambda kv: kv[1][1], reverse=True)
            if other_line == line[0]]


def walk(primary: str, fallbacks: Iterable[str], verdicts: Mapping[str, bool] | None,
         ranked: Mapping[str, tuple[str, int]], allowed: Collection[str] | None, *,
         home: str | None) -> tuple[str, ...]:
    """The models a call tries, in order: ``primary`` and ``fallbacks``, only the usable, each once; when ``primary``
    is not usable, the home line first (``home``'s: the surface default's), newest first; ``home`` None, no home-line
    step (a held surface, whose own order is its line: ruling 4b). Each line-mate is in ``allowed`` when
    given (None: no limit); ``fallbacks`` come filtered (shared/model_config.py's chain, the one filter of each
    chain). Empty: nothing usable (refused, ``NO_MODEL``)."""
    mates = [] if home is None or usable(verdicts, primary) else line_mates(home, ranked)
    mates = [model_id for model_id in mates if allowed is None or model_id in allowed]  # (the line-mates' limit)
    chain: list[str] = []
    for model_id in [primary, *mates, *fallbacks]:
        if model_id and model_id not in chain and usable(verdicts, model_id):
            chain.append(model_id)
    return tuple(chain)
