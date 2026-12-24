"""(7.616.00) The Fable retention record a request sees: the one reader of ``ENGINEERING_FABLE_RETENTION`` for the
Agents API (``model_choices.request_env``), beside ``model_choice.py``, where the record's rules live.

The Agents API (VocApiStack) gets the record's SSM parameter by name (``ENGINEERING_FABLE_RETENTION_PARAMETER``:
``/[<prefix>-]voc/engineering-fable/retention-mode``, which VocProcessingStack's retention resource writes:
lib/stacks/engineering-fable-retention.ts) and reads it at request time with ``ssm:GetParameter`` on that one ARN, never
a template parameter CloudFormation resolves at deploy (stale until VocApiStack deployed again, and a deploy or rollback
of VocApiStack failing once the parameter is gone). The runtime, the start and the delivery functions are in the
resource's own stack: they keep ``ENGINEERING_FABLE_RETENTION`` itself, and with no parameter named, ``record`` is the
env's, as before.

- A read is cached in the warm process for ``RECORD_WINDOW_SECONDS`` (60 s): at most one GetParameter per function
  instance per window, so the mode the resource records reaches the API within a minute of its deploy (within three
  after a throttle: below).
- A failed read is never raised to the request and never '' (which says no parameter named: no role runs Fable here).
  A missing parameter (ParameterNotFound), a denied read (AccessDenied) or an answer off its shape is the unreadable
  record, ``unreadable;code=<code>`` (``model_choice.unreadable``): Fable refused (``retention_set``), readiness's
  ``fable_retention`` and ``bedrock_models`` name the cause and what to check, the Registry shows the mode ``unknown``.
  Any other of the client's ``errors`` is transient (a throttle, a timeout, an endpoint or connection error, and also a
  credential or validation error, which no code here tells apart: so they too keep a value, for one window at most):
  it keeps the last value read for that parameter for one more window, once (logged), only if that value was read at
  most two windows before (``KEPT_AGE_WINDOWS``: its own window and the one the failure began in, so a function idle
  for longer never revives an old value); with none, an older one, or a second failure in a row, it is the
  unreadable record too. Every failure, refusing or transient, clears the kept value. So a kept value is served at
  most three windows after it was read (two to the failure, one more kept). The windows are ``clock``'s, by default
  ``time.monotonic``, which is assumed to advance while Lambda freezes the function between requests.
- A failure is cached for the window like a value, so it is logged once per window per warm function and the
  parameter is not asked again at every request; the same window applies to recovering from it (a parameter made
  again, or a read allowed again, is seen within 60 s).
- The cache is bounded: one slot, keyed by the parameter's name (the env names one; another name replaces it and is
  never served the first's value).

The same reader, with the same rules, reads the Fable price record for readiness (``RecordNames``, ``PRICE_RECORD``:
``ENGINEERING_FABLE_PRICE_PARAMETER`` names ``/[<prefix>-]voc/engineering-fable/price-read``, which the price resource
writes, lib/stacks/engineering-fable-price.ts; its value goes in ``ENGINEERING_MODEL_PRICE_READ``); a failed read of
it is readiness's ``fable_price`` to name, never a refusal.

Standard library only, as ``model_choice.py``: the client factory, the client's error types, the clock and the log are
the caller's (``engineering/model_choices.py``).
"""
from __future__ import annotations

import logging
import time
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Any, Final, Protocol

from engineering.runtime.harness.model_choice import FABLE_RETENTION_ENV, unreadable

#: The record's SSM parameter, by name (the Agents API's environment: engineering-fable-retention.ts).
FABLE_RETENTION_PARAMETER_ENV: Final = 'ENGINEERING_FABLE_RETENTION_PARAMETER'
#: (7.617.00) The Fable price record's SSM parameter, by name (the Agents API's environment:
#: engineering-fable-price.ts).
FABLE_PRICE_PARAMETER_ENV: Final = 'ENGINEERING_FABLE_PRICE_PARAMETER'
#: How long a read (or a failure) stands in the warm process.
RECORD_WINDOW_SECONDS: Final = 60.0
#: The codes that always give the unreadable record, never the last value: the parameter gone, the read denied, or an
#: answer off its shape (``OFF_SHAPE``). Any other failure (a throttle, a timeout, an endpoint or connection error) is
#: transient.
OFF_SHAPE: Final = 'NoStringValue'
REFUSING_CODES: Final = frozenset({'ParameterNotFound', 'AccessDeniedException', 'AccessDenied', OFF_SHAPE})
#: How old, in windows, the last value may be when a transient failure keeps it: read in its own window and the next
#: (the one the failure began in), never a value a function idle for longer would revive.
KEPT_AGE_WINDOWS: Final = 2

_LOG: Final = logging.getLogger(__name__)


class _Warns(Protocol):
    def warning(self, msg: str, /, *args: object) -> object: ...


def _value(answer: object) -> str | None:
    """GetParameter's ``Parameter.Value`` when it is a string, else None (an answer off its shape)."""
    parameter = answer.get('Parameter') if isinstance(answer, Mapping) else None
    value = parameter.get('Value') if isinstance(parameter, Mapping) else None
    return value if isinstance(value, str) else None


def _code(error: Exception) -> str:
    """A failed call's AWS error code (a ClientError's ``Error.Code``), else the exception's class name."""
    response = getattr(error, 'response', None)
    details = response.get('Error') if isinstance(response, Mapping) else None
    found = details.get('Code', '') if isinstance(details, Mapping) else ''
    return str(found) or type(error).__name__


@dataclass(frozen=True)
class RecordNames:
    """(7.617.00) Which record a ``RetentionRecords`` reads: the env naming its parameter, the env its value goes in,
    what the log calls it, and what the log says a failed read means. The retention record's by default; the Fable
    price record's (``PRICE_RECORD``) for readiness's ``fable_price``."""

    parameter_env: str = FABLE_RETENTION_PARAMETER_ENV
    value_env: str = FABLE_RETENTION_ENV
    label: str = 'Fable retention record'
    refused: str = 'Fable is refused'


#: (7.617.00) The Fable price record (lib/stacks/engineering-fable-price.ts): its parameter's name, and its value as the
#: runtime has it (``caps.MODEL_PRICE_READ_ENV``, written out here: this module ships in the images, caps does not;
#: test_readiness_fable_price.py holds the two equal); a failed read is readiness's to name, never a refusal.
PRICE_RECORD: Final = RecordNames(FABLE_PRICE_PARAMETER_ENV, 'ENGINEERING_MODEL_PRICE_READ', 'Fable price record',
                                  'readiness names it')


class RetentionRecords:
    """The record for a request (the module's header): ``client`` builds the SSM client (only when a parameter is
    named), ``errors`` are its failures, each the unreadable record (or, a transient one, the last value once);
    ``names`` (7.617.00): which record (the retention record's by default)."""

    def __init__(self, client: Callable[[], Any], errors: tuple[type[Exception], ...], *,
                 clock: Callable[[], float] = time.monotonic, window: float = RECORD_WINDOW_SECONDS,
                 log: _Warns = _LOG, names: RecordNames = RecordNames()) -> None:
        self._client, self._errors, self._clock, self._window, self._log = client, errors, clock, window, log
        self._names = names
        #: The one slot: (the parameter's name, its record, the clock's time it stands until).
        self._slot: tuple[str, str, float] | None = None
        #: The last value read for a name and when, which one transient failure may keep for one more window, if it
        #: was read within the window before the failure's (``KEPT_AGE_WINDOWS``); any failure clears it.
        self._kept: tuple[str, str, float] | None = None

    def record(self, env: Mapping[str, str]) -> str:
        """The record ``env`` gives: its parameter's value, read or cached, when it names one, else its own
        ``ENGINEERING_FABLE_RETENTION`` (the names' ``value_env``; '' for none)."""
        name = env.get(self._names.parameter_env, '')
        if not name:
            return env.get(self._names.value_env, '')
        now = self._clock()
        if self._slot is not None and self._slot[0] == name and now < self._slot[2]:
            return self._slot[1]
        found = self._read(name, now)
        self._slot = (name, found, now + self._window)
        return found

    def _read(self, name: str, now: float) -> str:
        try:
            value = _value(self._client().get_parameter(Name=name))
        except self._errors as error:
            return self._failed(name, _code(error), now)
        if value is None:
            return self._failed(name, OFF_SHAPE, now)
        self._kept = (name, value, now)
        return value

    def _failed(self, name: str, code: str, now: float) -> str:
        """A failed read's record (the module's header): a transient failure keeps the last value read for ``name``
        once, if it was read recently; else, and always for a missing or denied parameter, the unreadable record. Any
        failure clears the kept value. Logged, once per window."""
        kept, self._kept = self._kept, None
        if (code not in REFUSING_CODES and kept is not None and kept[0] == name
                and now - kept[2] <= KEPT_AGE_WINDOWS * self._window):
            self._log.warning('engineering: the %s %s could not be read (%s): kept the last value read, %s, for %.0f s '
                              'more', self._names.label, name, code, kept[1], self._window)
            return kept[1]
        self._log.warning('engineering: the %s %s could not be read (%s): %s, read again in %.0f s',
                          self._names.label, name, code, self._names.refused, self._window)
        return unreadable(code)

    def env_with_record(self, env: Mapping[str, str]) -> dict[str, str]:
        """A copy of ``env`` with ``ENGINEERING_FABLE_RETENTION`` (the names' ``value_env``) the record
        (``record``): the one env a request passes to every reader, so one request sees one value."""
        return {**env, self._names.value_env: self.record(env)}
