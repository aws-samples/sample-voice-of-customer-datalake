"""The Bedrock data retention resource (7.614.00; lib/stacks/engineering-fable-retention.ts, docs/deployment.md
``engineeringFableRetention``, the design note's section 7).

Claude Fable 5.2 runs only in an account whose Bedrock data retention mode in the region is ``aws_review`` (botocore's
API docs: "Amazon Web Services may review the request data. The data is not shared with the model provider. A model
must support this mode to be invoked under it."; AWS's data-retention page, read 2026-12-17: AWS keeps Fable's inputs
and outputs within AWS for up to 30 days, flagged traffic may be reviewed by people at AWS, nothing goes to the model's
provider, other models are not retained more for it, and the setting covers the region, account-wide). The
deployment sets it, on by default, and never lowers it:

- **Create and Update, the switch on** (``setMode`` ``'true'``): the mode is read (``GetAccountDataRetention``); from a
  mode below ``aws_review`` (``LOWER``: ``inherit``, ``default``) ``aws_review`` is put
  (``PutAccountDataRetention``; ``put_mode`` refuses any other mode before the call, the only guard: no IAM condition
  key on the mode is known); from ``aws_review``, ``none`` (an owner's choice of no retention: the lead's ruling of
  12-17), ``provider_data_share`` or a mode this code does not know, nothing is put (the mode is left as found, and
  readiness names it). The mode is read back and must be the one expected (the one put, else the one found; after a
  put up to ``READ_BACK_TRIES`` reads, a short wait between). An AccessDenied is tried ``DENIED_TRIES`` times backing
  off, no wait and no call cutting into the run's last ``MIN_LEFT_SECONDS``. After the property checks nothing fails
  the deploy, on a Create as on an Update (the lead's ruling of 12-18: a deploy never fails for an optional model; a
  rollback is an Update, so it never sticks); the notice says only what is known: a put refused with a code that shows
  it took no effect (``NO_EFFECT_CODES``) records the mode found and the code (``putRefused``,
  ``PUT_REFUSED_NOTICE``, ``PUT_REFUSED_CAUSES``), also when it was denied and not tried again for time; any other
  failure of a put that was sent may have taken effect (``OUTCOME_UNKNOWN``, ``put`` ``unknown``); a put the time
  check stopped was not sent (``_PutNotTried``); after a put, a read-back that gave another mode or did not complete
  says aws_review was set; a missing SDK operation points at the layer (``SDK_FIX``); any other failure is "Not done
  (the <call>: <why>)". What is recorded (``_failure_mode``) keeps each notice true of what readers decide:
  ``unknown`` unless the read-back completed, or the last read was ``aws_review`` ("Fable runs"); ``agreement`` is
  then ``NOT_TRIED``. Then, only where the mode read back is
  ``aws_review``, Fable's agreement: its availability is read, and only when it is not ``AVAILABLE`` its offer is
  listed and accepted; the availability is read back. Best effort: a failure there is logged and reported
  ``UNAVAILABLE``, never a failed deploy.
- **The switch off** (``'false'``): the mode and the availability are read, never a put nor an agreement; a read
  that fails never fails the deploy: the mode is recorded ``unknown`` (Fable stays refused).
- ``notice`` (Data): the stack's sentence (property ``notice``) when it set the mode, "Left as found: <mode>." when it
  left it, else the failure's notice above; switched on at ``aws_review``, what the agreement step did, after the
  sentence or after "Left as found: aws_review;": a create sent and returned is "accepted" (found at aws_review,
  "Fable 5.2's model agreement accepted."; after the sentence nothing more), or, its status not ``AVAILABLE``,
  "Fable 5.2's model agreement accepted (<status>: it may take a few minutes); re-read to confirm."; a create that
  raised with a code that does not show it took no effect (``NO_EFFECT_CODES``), or a failure after the create,
  "Fable 5.2's model agreement may have been accepted (the create: <why> | the read-back: <why>); re-read to
  confirm."; no offer token, a failure before the create, a create the time check stopped (nothing sent) or one
  refused with ``AccessDeniedException`` or ``ValidationException``, "Fable 5.2's model agreement was not accepted
  (<status>): accept it in the Bedrock console, then re-read."
- **Delete**: no call at all (the mode and the agreement stay as found; the owner's decision).

Before any call, a ``region`` other than this function's own and a ``fableModelId`` other than Fable's one foundation
model are refused. The resource runs again only when one of its properties changes (a new ``-c
modelAgreementRetry=<value>``, or a release that changes the deploy sentence, its ``notice``, makes it run on the
next deploy), so what it recorded is the mode at its last run.

Its answer (``Data``): ``mode`` (read back), ``modeFound``, ``put`` (``'true'``/``'false'``, ``'unknown'`` when a sent
put may have taken effect) and ``agreement`` (the
availability read back), which the stack hands to the runtime (``ENGINEERING_FABLE_RETENTION``) and outputs;
``record`` (the mode, with ``PUT_REFUSED_MARK`` and the code after a refused put), which the SSM record holds for the
Agents API; ``putRefused`` (the code) after a refused put only.

The SDK: the Lambda Python runtime's botocore (1.43.127) may predate the retention operations, so this function ships
its own matched boto3 and botocore in a layer of its own (lambda/layers/bedrock-sdk-deps); at its start (Create and
Update) it checks that the loaded bedrock service model has both operations, and records ``unknown`` naming any
missing and the layer.

Standard library and boto3 only; the client comes from ``client_factory`` (a test passes a fake: no network).
"""
from __future__ import annotations

import logging
import os
import time
from collections.abc import Callable, Mapping
from typing import Any, Final

logger = logging.getLogger()
logger.setLevel(logging.INFO)

#: The modes from which ``aws_review`` is put (botocore's DataRetentionMode enum: default, none, aws_review,
#: provider_data_share, inherit). Not ``none``: an owner who chose no retention keeps it (Fable is then refused by name).
#: botocore's docs say ``inherit`` means "No data retention mode is set at this scope" (a request resolves project, then
#: account, then the model's default), so the put replaces no choice made at the account.
LOWER: Final = ('inherit', 'default')
#: The one mode the resource ever puts, and the one Fable needs.
AWS_REVIEW: Final = 'aws_review'
#: The retention operations the loaded SDK must know (the bedrock control plane, ``PUT/GET /data-retention``).
OPERATIONS: Final = ('GetAccountDataRetention', 'PutAccountDataRetention')
#: An agreement already accepted (``GetFoundationModelAvailability``'s ``agreementAvailability.status``).
AVAILABLE: Final = 'AVAILABLE'
#: What ``agreement`` says when the agreement step failed (best effort: the deploy goes on).
UNAVAILABLE: Final = 'UNAVAILABLE'
#: What ``agreement`` says when a run could not finish (the mode not set and read back, a refused put, or, switched
#: off, a client that could not be built): no agreement was tried.
NOT_TRIED: Final = 'NOT_TRIED'
#: How to read the mode again (engineering/runtime/harness/model_choice.py ``REREAD_HOW``, word for word).
REREAD_HOW: Final = ('Run your usual full deploy (npm run deploy:infra with the same -c flags, not CDK_DEPLOY_CHANGED=1) '
                     'with a new -c modelAgreementRetry=<value> (letters, digits, . _ -; e.g. 20261218); with the '
                     'switch on, inherit or default is set to aws_review; add -c engineeringFableRetention=false to '
                     'only read it.')
#: Fable 5.2's one foundation model: the only ``fableModelId`` taken.
FABLE_MODEL_ID: Final = 'anthropic.claude-fable-5-2'
#: Every mode this code knows (botocore's DataRetentionMode enum); another is left as found and warned of.
KNOWN_MODES: Final = (*LOWER, AWS_REVIEW, 'none', 'provider_data_share')
#: What is recorded when the mode is not known: a read that failed, a run that failed before its read-back completed
#: (after a put, until it is read back), switched on or off (Fable stays refused).
UNKNOWN: Final = 'unknown'
#: The reads of the mode after a put before a read-back that differs is recorded, and the wait between them.
READ_BACK_TRIES: Final = 3
READ_BACK_WAIT_SECONDS: Final = 2.0
#: The tries of a denied read or put before it is recorded as denied, and the first wait between them, doubled each
#: time (2, 4, 8, 16 s: 30 s of waits per call at most); a wait that would leave under ``MIN_LEFT_SECONDS`` of the run
#: is not made: the denial is recorded, well inside the function's 5-minute timeout.
DENIED_TRIES: Final = 5
DENIED_WAIT_SECONDS: Final = 2.0
#: The run's time (the Lambda context's remaining time) no wait may cut into and under which no call starts: one call
#: takes at most ``CLIENT_CONFIG``'s 2 tries of 3 + 10 s and a backoff (``BACKOFF_ALLOWANCE_SECONDS``): about 28 s.
MIN_LEFT_SECONDS: Final = 30.0
#: The switch off: it stops the attempt (it never makes Fable run).
WAY_OUT: Final = 'deploy with -c engineeringFableRetention=false to stop the attempt'
#: The client's own limits: short timeouts and botocore's standard retries, 2 tries in all (``total_max_attempts``; its
#: ``max_attempts`` counts the retries alone), so every call fits under ``MIN_LEFT_SECONDS``.
_CONNECT_TIMEOUT: Final = 3
_READ_TIMEOUT: Final = 10
_TRIES: Final = 2
CLIENT_CONFIG: Final = {'connect_timeout': _CONNECT_TIMEOUT, 'read_timeout': _READ_TIMEOUT,
                        'retries': {'mode': 'standard', 'total_max_attempts': _TRIES}}
#: The most the standard retry's one backoff, between the two tries, may wait.
BACKOFF_ALLOWANCE_SECONDS: Final = 2.0
#: One call's worst time: every try timing out, and the backoff between. The floor is held to it here, at import: a
#: call started at the floor always ends before the run does.
WORST_CALL_SECONDS: Final = _TRIES * (_CONNECT_TIMEOUT + _READ_TIMEOUT) + BACKOFF_ALLOWANCE_SECONDS


def worst_call_fits(worst: float, floor: float) -> None:
    """Refused (``RuntimeError``) unless one call's worst time ``worst`` ends before the run's ``floor``."""
    if worst >= floor:
        raise RuntimeError(f'one call may take {worst} s, over the {floor} s floor')


worst_call_fits(WORST_CALL_SECONDS, MIN_LEFT_SECONDS)
#: The AWS codes that show a put took no effect (refused before it ran): only they record ``putRefused``.
NO_EFFECT_CODES: Final = frozenset({'AccessDeniedException', 'ValidationException'})
#: What the notice says of a put that was sent and whose failure does not show it took no effect.
OUTCOME_UNKNOWN: Final = ('Outcome unknown: the put of aws_review failed ({why}) and may have taken effect; recorded as '
                          '{mode}. Fable stays refused until a re-read records aws_review: ' + REREAD_HOW)
#: Why a put was refused, by its code (readiness's ``PUT_REFUSED_CAUSES``, word for word).
PUT_REFUSED_CAUSES: Final = {'AccessDeniedException': "the role's policy, an SCP or a permissions boundary denies it",
                             'ValidationException': 'the region or account refused aws_review'}
#: What the notice says when a put was refused (``refusal``: "the put was refused (<code>)", or "… denied (<code>) and
#: not tried again (<N> s left)"; readiness's fix says the same: engineering/readiness.py).
PUT_REFUSED_NOTICE: Final = ('Not set: {refusal}: {cause}; left as found: {mode}. Fable stays refused: set it '
                             'yourself, then re-read; or deploy with -c engineeringFableRetention=false to stop the '
                             'attempt.')
#: What a missing SDK operation points at (the layer that ships the SDK, not a re-read).
SDK_FIX: Final = 'ship a boto3 and botocore that know it (lambda/layers/bedrock-sdk-deps/README.md).'
#: The record's mark of a refused put (``record``: ``<mode>;put-refused=<code>``), which the Agents API reads
#: (engineering/runtime/harness/model_choice.py ``PUT_REFUSED_MARK``).
PUT_REFUSED_MARK: Final = ';put-refused='
_SWITCH: Final = {'true': True, 'false': False}
#: What a logged failure says happens now: it is recorded, and how to read the mode again or stop the attempt.
_AGAIN: Final = f'recorded, never a failed deploy; {REREAD_HOW} Or {WAY_OUT}.'


class RetentionRefused(RuntimeError):
    """A step the resource could not do (the property checks raise it as a failed deploy; after them, a failure is
    recorded: ``apply``); ``why``: the short reason the notice gives."""

    def __init__(self, message: str, why: str = '') -> None:
        super().__init__(message)
        self.why = why or message


class AwsRefused(RetentionRefused):
    """The read or the put refused with an AWS error code (``code``); ``left``: the run's seconds left when a denied
    call was not tried again (``None`` when it was tried to the end)."""

    def __init__(self, message: str, code: str, left: float | None = None) -> None:
        super().__init__(message, code)
        self.code, self.left = code, left


class _PutUnknown(RetentionRefused):
    """A put that was sent and whose failure does not show it took no effect (``OUTCOME_UNKNOWN``)."""

    def __init__(self, why: str) -> None:
        super().__init__(f'Outcome unknown: the put of aws_review failed ({why}) and may have taken effect', why)


class _SdkMissing(RetentionRefused):
    """The loaded SDK lacks a retention operation (its fix is the layer's: ``SDK_FIX``)."""


class _PutNotTried(RetentionRefused):
    """A put the run's time check stopped before it was sent (``left``: the seconds left)."""

    def __init__(self, left: float) -> None:
        super().__init__(f'Not done: the put of aws_review was not tried ({left:.0f} s of the run left, under '
                         f'{MIN_LEFT_SECONDS:.0f}): {_AGAIN}', f'the put was not tried: {left:.0f} s of the run left')


class _ReadBackDiffers(RetentionRefused):
    """A read-back that completed with another mode than the one expected."""


def _why(error: BaseException) -> str:
    """An error's short reason (``RetentionRefused.why``, else its type)."""
    return error.why if isinstance(error, RetentionRefused) else type(error).__name__


def _bedrock(region: str) -> Any:
    import boto3  # (here, so a test's fake never needs it)
    from botocore.config import Config

    return boto3.client('bedrock', region_name=region, config=Config(**CLIENT_CONFIG))


def check_sdk(client: Any) -> None:
    """Refused unless the client's bedrock service model has both retention operations (``OPERATIONS``)."""
    names = set(client.meta.service_model.operation_names)
    missing = [operation for operation in OPERATIONS if operation not in names]
    if missing:
        raise _SdkMissing(f'the bundled SDK\'s bedrock service model has no {", ".join(missing)}: {SDK_FIX}',
                          f'the SDK has no {", ".join(missing)}')


class _OutOfTime(RetentionRefused):
    """A wait or a call not made: it would have cut into the run's last ``MIN_LEFT_SECONDS`` (``left``: the seconds
    left now; ``what``: the call not tried)."""

    def __init__(self, left: float, what: str = '') -> None:
        said = f'{what}: not tried, ' if what else ''
        super().__init__(f'{said}{left:.0f} s of the run left, under {MIN_LEFT_SECONDS:.0f}: {_AGAIN}',
                         f'{left:.0f} s of the run left')
        self.left = left


class RunPace:
    """``sleep`` with the run's ``remaining`` seconds: a wait that would leave under ``MIN_LEFT_SECONDS`` is not made,
    and no call starts under it (``before_call``): ``_OutOfTime`` instead."""

    def __init__(self, sleep: Callable[[float], object], remaining: Callable[[], float]) -> None:
        self.sleep, self.remaining = sleep, remaining

    def __call__(self, seconds: float) -> object:
        left = self.remaining()
        if left - seconds < MIN_LEFT_SECONDS:
            raise _OutOfTime(left)
        return self.sleep(seconds)

    def before_call(self, what: str) -> None:
        left = self.remaining()
        if left < MIN_LEFT_SECONDS:
            raise _OutOfTime(left, what)


def _before_call(sleep: Callable[[float], object], what: str) -> None:
    """The run's time checked before a call (only a ``RunPace`` knows it: a bare sleep has no limit)."""
    if isinstance(sleep, RunPace):
        sleep.before_call(what)


def _remaining(context: object) -> Callable[[], float]:
    """The run's remaining seconds, from the Lambda context (none given: no limit)."""
    millis = getattr(context, 'get_remaining_time_in_millis', None)
    if not callable(millis):
        return lambda: float('inf')
    read: Callable[[], Any] = millis
    return lambda: float(read()) / 1000


def _error_code(error: Exception) -> str | None:
    """An AWS answer's error code (botocore's ``ClientError`` shape, read without importing it); None for any other."""
    response: Any = getattr(error, 'response', None)
    try:
        code = response['Error']['Code']
    except (KeyError, TypeError):
        return None
    return str(code) if code else None


def _retention_call(call: Callable[[], Mapping[str, Any]], what: str,
                    sleep: Callable[[float], object]) -> Mapping[str, Any]:
    """``call``'s answer. Any error raises naming its AWS code (else its type) and the way out (an AWS code:
    ``AwsRefused``); an AccessDenied is tried ``DENIED_TRIES`` times first (``DENIED_WAIT_SECONDS``, doubled each
    time, between: a new role's grant may take a moment), unless a wait or the next try would cut into the run's last
    seconds: then it is the AccessDenied, with the seconds left (``AwsRefused.left``)."""
    for attempt in range(1, DENIED_TRIES + 1):
        try:
            _before_call(sleep, what)
        except _OutOfTime as late:
            if attempt == 1:
                raise
            raise AwsRefused(f'{what} was denied and not tried again ({late.left:.0f} s of the run left): {_AGAIN}',
                             'AccessDeniedException', late.left) from late
        try:
            return call()
        except Exception as error:
            code = _error_code(error)
            denied = code == 'AccessDeniedException'
            left = None
            if denied and attempt < DENIED_TRIES:
                try:
                    sleep(DENIED_WAIT_SECONDS * 2 ** (attempt - 1))
                    continue
                except _OutOfTime as late:
                    left = late.left
            short = '' if left is None else f', {left:.0f} s of the run left'
            message = f'{what} failed ({code or type(error).__name__}: {error}{short}): {_AGAIN}'
            if code:
                raise AwsRefused(message, code, left) from error
            raise RetentionRefused(message, type(error).__name__) from error
    raise AssertionError('unreachable: the last try returns or raises')


def read_mode(client: Any, sleep: Callable[[float], object] = time.sleep, *, put: bool = False) -> str:
    """The account's data retention mode in the client's region; an answer with no ``mode`` raises, saying whether
    ``aws_review`` was set before the read (``put``), as every failure of it does (``apply`` records it)."""
    what = ("reading back the account's Bedrock data retention (aws_review was set)" if put
            else "reading the account's Bedrock data retention")
    answer = _retention_call(client.get_account_data_retention, what, sleep)
    mode = answer.get('mode')
    if not isinstance(mode, str) or not mode:
        done = 'aws_review was set before this read' if put else 'nothing was changed'
        raise RetentionRefused(f"GetAccountDataRetention answered no 'mode' ({sorted(answer)}): {done}; {_AGAIN}",
                               'GetAccountDataRetention answered no mode')
    return mode


def put_mode(client: Any, mode: str, sleep: Callable[[float], object] = time.sleep) -> None:
    """Puts ``mode``, which may only be ``aws_review``: any other is refused before any call."""
    if mode != AWS_REVIEW:
        raise RetentionRefused(f'the retention resource puts only aws_review, never {mode!r}')
    _retention_call(lambda: client.put_account_data_retention(mode=mode),
                    "setting the account's Bedrock data retention to aws_review", sleep)


def read_back(client: Any, expected: str, found: str, tries: int, sleep: Callable[[float], object], *,
              put: bool = False, seen: dict[str, str] | None = None) -> str:
    """The mode read back, up to ``tries`` reads (``READ_BACK_WAIT_SECONDS`` between: a put may take a moment to show)
    until it is ``expected``; still another one raises ``_ReadBackDiffers`` naming both (after a put, saying
    ``aws_review`` was set; ``apply`` records it). Each mode read is kept in ``seen['mode']``."""
    seen = {} if seen is None else seen
    mode = seen['mode'] = read_mode(client, sleep, put=put)
    for _ in range(tries - 1):
        if mode == expected:
            break
        try:
            sleep(READ_BACK_WAIT_SECONDS)
        except _OutOfTime as late:
            if not put:
                raise
            raise _OutOfTime(late.left, "reading back the account's Bedrock data retention (aws_review was set)"
                             ) from None
        mode = seen['mode'] = read_mode(client, sleep, put=put)
    if mode != expected:
        done = 'aws_review was set; ' if put else ''
        raise _ReadBackDiffers(f'the account\'s Bedrock data retention read back {mode!r}, expected {expected!r} '
                               f'(found {found!r}): {done}{_AGAIN}',
                               f'not {expected} after {tries} read{"s" if tries > 1 else ""}')
    return mode


def _availability(client: Any, model_id: str, sleep: Callable[[float], object] = time.sleep) -> str:
    _before_call(sleep, "reading Fable's agreement")
    answer = client.get_foundation_model_availability(modelId=model_id)
    return str(answer.get('agreementAvailability', {}).get('status', 'UNKNOWN'))


class _AfterCreate(Exception):
    """The agreement's create was sent and may have taken: it raised with a code that does not show it took no effect,
    or it returned and the read after it failed (``step``: the create or the read-back; ``why``)."""

    def __init__(self, step: str, why: str) -> None:
        super().__init__(f'{step}: {why}')
        self.step, self.why = step, why


def accept_agreement(client: Any, model_id: str, sleep: Callable[[float], object] = time.sleep) -> tuple[str, bool]:
    """``model_id``'s agreement accepted when its availability is not ``AVAILABLE`` (its first offer), and the
    availability read back, with whether the create was sent and returned (that alone says "accepted"); an offer
    without a token is left unaccepted, read back as it is. A read-back that fails after the create is
    ``_AfterCreate``. No call starts under the run's last seconds (``sleep``, a ``RunPace``)."""
    if _availability(client, model_id, sleep) == AVAILABLE:
        return AVAILABLE, False
    _before_call(sleep, "listing Fable's agreement offers")
    offers = client.list_foundation_model_agreement_offers(modelId=model_id).get('offers', [])
    token = offers[0].get('offerToken') if offers else None
    if not token:
        logger.warning('No agreement offer with a token for %s: accept it in the Bedrock console', model_id)
        return _availability(client, model_id, sleep), False
    _before_call(sleep, "accepting Fable's agreement")   # (out of time here: nothing sent, not accepted)
    try:
        client.create_foundation_model_agreement(modelId=model_id, offerToken=token)
    except Exception as error:
        code = _error_code(error)
        if code in NO_EFFECT_CODES:
            raise   # (refused: it took no effect, not accepted)
        raise _AfterCreate('the create', code or _why(error)) from error
    try:
        return _availability(client, model_id, sleep), True
    except Exception as error:   # (the create returned: said as may have taken, never a failed deploy)
        raise _AfterCreate('the read-back', _why(error)) from error


#: What the agreement step did, for the notice: accepted by this run, maybe accepted (the create raised with a code that
#: does not show it took no effect, or the read-back after it failed), or neither (accepted already, not tried, or not
#: accepted).
ACCEPTED: Final = 'accepted'
MAYBE: Final = 'maybe'


def agreement_step(client: Any, model_id: str, accept: bool,
                   sleep: Callable[[float], object] = time.sleep) -> tuple[str, str, str]:
    """Fable's agreement: accepted (``accept``: the switch on and the mode read back ``aws_review``) or only read; the
    availability, what the step did (``ACCEPTED``, ``MAYBE`` or ''), and, after ``MAYBE``, which call failed and why
    ("the create: <why>", "the read-back: <why>"). Best effort: any failure is logged and reported ``UNAVAILABLE``,
    never a failed deploy (the mode is set already)."""
    try:
        if not accept:
            return _availability(client, model_id, sleep), '', ''
        status, sent = accept_agreement(client, model_id, sleep)
    except _AfterCreate as after:
        logger.warning('Agreement for %s may have been accepted (%s): re-read to confirm', model_id, after)
        return UNAVAILABLE, MAYBE, str(after)
    except Exception as error:  # noqa: BLE001 - best effort: the agreement never fails the retention's deploy
        logger.warning('Agreement step for %s failed (%s: %s): accept it in the Bedrock console', model_id,
                       type(error).__name__, error)
        return UNAVAILABLE, '', ''
    else:
        return status, ACCEPTED if sent else '', ''


def _agreement_said(agreement: str, did: str, why: str) -> str:
    """What the notice adds of the agreement step, switched on at ``aws_review``: '' when it was accepted already."""
    if did == MAYBE:
        return f"Fable 5.2's model agreement may have been accepted ({why}); re-read to confirm."
    if did == ACCEPTED:
        if agreement == AVAILABLE:
            return "Fable 5.2's model agreement accepted."
        return f"Fable 5.2's model agreement accepted ({agreement}: it may take a few minutes); re-read to confirm."
    if agreement == AVAILABLE:
        return ''
    return (f"Fable 5.2's model agreement was not accepted ({agreement}): accept it in the Bedrock console, then "
            're-read.')


def _notice(put: bool, mode: str, sentence: str, agreement: str = AVAILABLE, did: str = '', why: str = '') -> str:
    """What the deploy output says: the sentence when it set the mode, else the mode it left as found, and, but at
    ``aws_review``, that Fable stays refused and what to do; at ``aws_review`` switched on, what the agreement step did
    (``_agreement_said``; after a put a plain "accepted" is not said: the sentence says it accepts the agreement)."""
    said = _agreement_said(agreement, did, why)
    if put:
        return sentence if not said or (did == ACCEPTED and agreement == AVAILABLE) else f'{sentence} {said}'
    if mode == AWS_REVIEW:
        return f'Left as found: {mode}; {said}' if said else f'Left as found: {mode}.'
    return (f'Left as found: {mode}. Fable stays refused unless it is aws_review: set it yourself, then re-read '
            f'({REREAD_HOW})')


def read_only(make_client: Callable[[], Any], model_id: str,
              sleep: Callable[[float], object] = time.sleep) -> dict[str, str]:
    """Switched off: the mode and the agreement read, and nothing more; a client that cannot be built or a read that
    fails (denied, an SDK without the operation, any error, no mode) never fails the deploy: it records ``unknown``
    (Fable stays refused) and logs why."""
    client, failed = None, ''
    try:
        client = make_client()
        check_sdk(client)
        found = read_mode(client, sleep)
    except Exception as error:  # noqa: BLE001 - switched off, a failed read never fails the deploy
        logger.warning('Switched off, the mode could not be read (%s: %s): recorded as unknown',
                       type(error).__name__, error)
        found, failed = UNKNOWN, _why(error)
    agreement = NOT_TRIED if client is None else agreement_step(client, model_id, False, sleep)[0]
    data = {'mode': found, 'modeFound': found, 'put': 'false', 'agreement': agreement, 'record': found}
    if failed:
        data['notice'] = f'The read failed ({failed}); recorded as unknown. Fable stays refused.'
    return data


def _put(client: Any, found: str, sleep: Callable[[float], object]) -> AwsRefused | None:
    """Puts ``aws_review``: None once put. A put refused with a code that shows it took no effect (``NO_EFFECT_CODES``)
    is logged and returned (the mode found is recorded, Fable stays refused by name). Any other failure of a put that
    was sent may have taken effect: ``_PutUnknown``; one the run's time check stopped before it was sent:
    ``_PutNotTried``."""
    try:
        put_mode(client, AWS_REVIEW, sleep)
    except _OutOfTime as late:
        raise _PutNotTried(late.left) from late
    except AwsRefused as refused:
        if refused.code not in NO_EFFECT_CODES:
            raise _PutUnknown(f'the put: {refused.code}') from refused
        logger.warning('Not set: the put was refused, so the mode found (%r) is recorded and Fable stays refused: %s',
                       found, refused)
        return refused
    except RetentionRefused as failed:
        raise _PutUnknown(f'the put: {failed.why}') from failed
    return None


def _refusal(refused: AwsRefused) -> str:
    """What a refused put's notice says of the refusal."""
    if refused.left is None:
        return f'the put was refused ({refused.code})'
    return f'the put was denied ({refused.code}) and not tried again ({refused.left:.0f} s left)'


def _set_mode(make_client: Callable[[], Any], model_id: str, sleep: Callable[[float], object], sentence: str,
              seen: dict[str, str]) -> dict[str, str]:
    """The switch on (the module docstring): each mode read kept in ``seen`` (``found``, ``mode``), whether the put
    was made (``put``) and the step under way (``step``: the client, the read, the put, the read-back)."""
    seen['step'] = 'client'
    client = make_client()
    check_sdk(client)
    seen['step'] = 'read'
    found = seen['found'] = seen['mode'] = read_mode(client, sleep)
    seen['step'] = 'put'
    refused = _put(client, found, sleep) if found in LOWER else None
    if refused is not None:
        # (a put that took no effect changed nothing: the mode found stands, no read-back to wait for)
        return {'mode': found, 'modeFound': found, 'put': 'false', 'agreement': NOT_TRIED, 'putRefused': refused.code,
                'notice': PUT_REFUSED_NOTICE.format(refusal=_refusal(refused), cause=PUT_REFUSED_CAUSES[refused.code],
                                                    mode=found) + f' {REREAD_HOW}',
                'record': f'{found}{PUT_REFUSED_MARK}{refused.code}'}
    put = found in LOWER
    if put:
        seen['put'], seen['mode'] = 'true', UNKNOWN
    seen['step'] = 'read-back'
    mode = read_back(client, AWS_REVIEW if put else found, found, READ_BACK_TRIES if put else 1, sleep, put=put,
                     seen=seen)
    if found not in KNOWN_MODES:
        logger.warning('Data retention mode %r is not one this resource knows: left as found', found)
    accept = mode == AWS_REVIEW
    agreement, did, why = agreement_step(client, model_id, accept, sleep)
    notice = _notice(put, mode, sentence, agreement, did, why) if accept else _notice(put, mode, sentence)
    return {'mode': mode, 'modeFound': found, 'put': 'true' if put else 'false', 'agreement': agreement,
            'notice': notice, 'record': mode}


def _failure_mode(error: BaseException, seen: Mapping[str, str]) -> str:
    """What a run that could not finish records, so that its notice is true of what readers decide (Fable runs only
    at exactly ``aws_review``): the last mode read when it was ``aws_review`` (no put was made: after one the mode is
    ``unknown`` until read back), or when the read-back completed with another mode (``_ReadBackDiffers``); else
    ``unknown``."""
    last = seen.get('mode', UNKNOWN)
    if last == AWS_REVIEW:
        return AWS_REVIEW
    return last if isinstance(error, _ReadBackDiffers) else UNKNOWN


def _failure_notice(error: BaseException, mode: str, seen: Mapping[str, str]) -> str:
    """What a run that could not finish says: only what is known, the call named."""
    why = error.why if isinstance(error, _PutNotTried | _SdkMissing) else f'the {seen.get("step")}: {_why(error)}'
    if mode == AWS_REVIEW:
        return f'Not done ({why}); recorded as aws_review, as last read: Fable runs. {REREAD_HOW}'
    if isinstance(error, _PutUnknown):
        return OUTCOME_UNKNOWN.format(why=error.why, mode=mode)
    if 'put' in seen:
        said = f'gave {mode}' if isinstance(error, _ReadBackDiffers) else 'did not complete'
        return f'aws_review was set; the read-back {said} ({_why(error)}); {_refused_as(mode, REREAD_HOW)}'
    return f'Not done ({why}); {_refused_as(mode, SDK_FIX if isinstance(error, _SdkMissing) else REREAD_HOW)}'


def _refused_as(mode: str, fix: str) -> str:
    """The notice's end when Fable stays refused: the mode recorded, then what to do."""
    return f'recorded as {mode}. Fable stays refused: {fix}'


def apply(make_client: Callable[[], Any], set_mode: bool, model_id: str, sleep: Callable[[float], object],
          sentence: str = '') -> dict[str, str]:
    """The resource's work on Create and Update (the module docstring), its answer's ``Data``; the client is built
    here (``make_client``), inside the guarded work. Any failure of the switched-on work, on a Create as on an Update
    (a rollback is one), records what ``_failure_mode`` says, logs it and never fails the deploy (a deploy never fails
    for an optional model, and a rollback can never stick); its notice says only what is known
    (``_failure_notice``), its agreement is ``NOT_TRIED`` and its ``put`` is ``unknown`` when a sent put may have
    taken effect."""
    if not set_mode:
        data = read_only(make_client, model_id, sleep)
        return {'notice': _notice(False, data['mode'], sentence), **data}
    seen: dict[str, str] = {}
    try:
        return _set_mode(make_client, model_id, sleep, sentence, seen)
    except Exception as error:  # noqa: BLE001 - recorded, never a failed deploy (the lead's ruling of 12-18)
        mode = _failure_mode(error, seen)
        put = 'unknown' if isinstance(error, _PutUnknown) else seen.get('put', 'false')
        logger.warning('Not done, recorded as %r (%s: %s)', mode, type(error).__name__, error)
        return {'mode': mode, 'modeFound': seen.get('found', UNKNOWN), 'put': put, 'agreement': NOT_TRIED,
                'notice': _failure_notice(error, mode, seen), 'record': mode}


def _checked_properties(properties: Mapping[str, Any], function_region: str | None) -> tuple[str, bool, str]:
    """The region, the switch and the model, each refused before any call when off its shape: a region other than
    this function's own (``AWS_REGION``), a model other than Fable's one foundation model."""
    region = str(properties.get('region', ''))
    own = os.environ.get('AWS_REGION', '') if function_region is None else function_region
    if region != own:
        raise RetentionRefused(f'region {region!r} is not this function\'s own ({own!r}): nothing was changed')
    model_id = str(properties.get('fableModelId', ''))
    if model_id != FABLE_MODEL_ID:
        raise RetentionRefused(f'fableModelId is {FABLE_MODEL_ID!r}, never {model_id!r}: nothing was changed')
    switch = _SWITCH.get(str(properties.get('setMode', '')))
    if switch is None:
        raise RetentionRefused('setMode is \'true\' or \'false\' (-c engineeringFableRetention)')
    return region, switch, model_id


def handler(event: Mapping[str, Any], context: object, client_factory: Callable[[str], Any] = _bedrock,
            sleep: Callable[[float], object] = time.sleep, function_region: str | None = None) -> dict[str, Any]:
    """The custom resource's entry point (``fable_retention.handler``); ``client_factory``, ``sleep`` and
    ``function_region`` (``AWS_REGION`` by default) are injected so a test runs it with no network and no wait. Every
    wait and every call goes through a ``RunPace`` with the run's remaining time (``context``'s: one deadline for all
    its calls)."""
    sleep = RunPace(sleep, _remaining(context))
    request = str(event.get('RequestType', ''))
    properties = event.get('ResourceProperties', {})
    physical = str(event.get('PhysicalResourceId') or f'fable-retention-{properties.get("region", "")}')
    if request == 'Delete':
        logger.info('Delete: the account\'s data retention and agreements stay as found')
        return {'PhysicalResourceId': physical}
    if request not in ('Create', 'Update'):
        raise RetentionRefused(f'unknown request type {request!r}')
    region, switch, model_id = _checked_properties(properties, function_region)
    data = apply(lambda: client_factory(region), switch, model_id, sleep, str(properties.get('notice', '')))
    logger.info('Data retention in %s: %s', region, data)
    return {'PhysicalResourceId': f'fable-retention-{region}', 'Data': data}
