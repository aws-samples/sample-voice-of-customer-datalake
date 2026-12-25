"""(7.616.00) The Fable retention record as the Agents API reads it for a request (``harness/retention_record.py``):
the SSM parameter the env names, read with a short in-process cache (the window), else the env's own record (the
runtime's token); a failure is the unreadable record (a transient one after a good read: that value, once), cached and
logged once per window, never raised."""
from __future__ import annotations

import logging
from typing import Any

import pytest
from botocore.exceptions import BotoCoreError, ClientError, EndpointConnectionError

from engineering.runtime.harness import model_choice
from engineering.runtime.harness.model_choice import FABLE_RETENTION_ENV, recorded_mode, retention_set
from engineering.runtime.harness.retention_record import (
    FABLE_RETENTION_PARAMETER_ENV,
    RECORD_WINDOW_SECONDS,
    RetentionRecords,
)

NAME = '/voc/engineering-fable/retention-mode'
OTHER = '/b-voc/engineering-fable/retention-mode'
ERRORS = (ClientError, BotoCoreError)


class FakeSsm:
    """GetParameter's answers by name (a value, or an exception raised), every call recorded."""

    def __init__(self, answers: dict[str, Any]) -> None:
        self.answers = answers
        self.calls: list[str] = []

    def get_parameter(self, *, Name: str) -> Any:
        self.calls.append(Name)
        answer = self.answers[Name]
        if isinstance(answer, BaseException):
            raise answer
        return answer


class Clock:
    def __init__(self) -> None:
        self.now = 0.0

    def __call__(self) -> float:
        return self.now


class Log:
    """A logger's ``warning`` alone, recorded."""

    def __init__(self) -> None:
        self.warnings: list[str] = []

    def warning(self, message: str, *args: object) -> None:
        self.warnings.append(message % args)


def _value(value: Any) -> dict[str, Any]:
    return {'Parameter': {'Name': NAME, 'Value': value}}


def _client_error(code: str) -> ClientError:
    return ClientError({'Error': {'Code': code, 'Message': code}}, 'GetParameter')


def _records(ssm: FakeSsm, clock: Clock, log: Log | None = None) -> RetentionRecords:
    return RetentionRecords(lambda: ssm, ERRORS, clock=clock, log=log or Log())


def _env(**extra: str) -> dict[str, str]:
    return {FABLE_RETENTION_ENV: 'aws_review', FABLE_RETENTION_PARAMETER_ENV: NAME, **extra}


def test_the_named_parameter_is_read_and_its_value_is_the_record() -> None:
    ssm = FakeSsm({NAME: _value('inherit')})
    assert _records(ssm, Clock()).record(_env()) == 'inherit'
    assert ssm.calls == [NAME]


def test_a_read_is_cached_for_the_window() -> None:
    ssm, clock = FakeSsm({NAME: _value('inherit')}), Clock()
    records = _records(ssm, clock)
    assert records.record(_env()) == 'inherit'
    ssm.answers[NAME] = _value('aws_review')
    clock.now = RECORD_WINDOW_SECONDS - 0.1
    assert records.record(_env()) == 'inherit'
    assert ssm.calls == [NAME]


def test_the_parameter_is_read_again_once_the_window_ends() -> None:
    ssm, clock = FakeSsm({NAME: _value('inherit')}), Clock()
    records = _records(ssm, clock)
    assert RECORD_WINDOW_SECONDS == 60.0
    assert records.record(_env()) == 'inherit'
    ssm.answers[NAME] = _value('aws_review')
    clock.now = RECORD_WINDOW_SECONDS
    assert records.record(_env()) == 'aws_review'
    assert ssm.calls == [NAME, NAME]


def test_with_no_parameter_named_the_env_record_is_used_and_no_client_is_built() -> None:
    built: list[int] = []

    def client() -> Any:
        built.append(1)
        raise AssertionError('no client without a parameter name')

    records = RetentionRecords(client, ERRORS, clock=Clock(), log=Log())
    assert records.record({FABLE_RETENTION_ENV: 'inherit;put-refused=AccessDeniedException'}) == (
        'inherit;put-refused=AccessDeniedException')
    assert records.record({FABLE_RETENTION_ENV: 'aws_review', FABLE_RETENTION_PARAMETER_ENV: ''}) == 'aws_review'
    assert records.record({}) == ''
    assert built == []


def _odd_client_error() -> ClientError:
    """A ClientError whose ``Error`` is not a mapping (its response replaced after it was made)."""
    error = _client_error('Unused')
    vars(error)['response'] = {'Error': 'not a mapping'}
    return error


@pytest.mark.parametrize(('answer', 'code'), [
    (_client_error('ParameterNotFound'), 'ParameterNotFound'),
    (_client_error('AccessDeniedException'), 'AccessDeniedException'),
    (_client_error('ThrottlingException'), 'ThrottlingException'),
    (EndpointConnectionError(endpoint_url='https://ssm.us-east-1.amazonaws.com'), 'EndpointConnectionError'),
    (_odd_client_error(), 'ClientError'),
    ({'NoParameter': {}}, 'NoStringValue'), ({'Parameter': {}}, 'NoStringValue'), (_value(7), 'NoStringValue'),
    ({'Parameter': None}, 'NoStringValue'), (None, 'NoStringValue'),
], ids=['not-found', 'access-denied', 'throttled', 'no-endpoint', 'error-not-a-mapping', 'no-parameter', 'no-value',
        'non-str', 'null', 'no-response'])
def test_each_failure_with_no_value_read_before_is_the_unreadable_record_never_raised(answer: Any, code: str) -> None:
    """(7.616.00 round 1, P-T1) A failed read is never '' (which says no record: no role runs Fable): it is the
    unreadable record with its code, which refuses Fable (``retention_set``) and shows as ``unknown``."""
    log = Log()
    record = _records(FakeSsm({NAME: answer}), Clock(), log).record(_env())
    assert record == f'unreadable;code={code}'
    assert (retention_set(record), recorded_mode(record), model_choice.unreadable_code(record)) == (False, 'unknown', code)
    assert len(log.warnings) == 1
    assert NAME in log.warnings[0]
    assert code in log.warnings[0]


def test_a_failure_is_logged_once_per_window() -> None:
    ssm, clock, log = FakeSsm({NAME: _client_error('AccessDeniedException')}), Clock(), Log()
    records = _records(ssm, clock, log)
    denied = 'unreadable;code=AccessDeniedException'
    assert [records.record(_env()), records.record(_env())] == [denied, denied]
    assert (len(ssm.calls), len(log.warnings)) == (1, 1)
    assert 'AccessDeniedException' in log.warnings[0]
    clock.now = RECORD_WINDOW_SECONDS
    assert records.record(_env()) == denied
    assert (len(ssm.calls), len(log.warnings)) == (2, 2)


@pytest.mark.parametrize('error', [
    _client_error('ThrottlingException'), EndpointConnectionError(endpoint_url='https://ssm.us-east-1.amazonaws.com'),
], ids=['throttled', 'no-endpoint'])
def test_a_transient_failure_keeps_the_last_value_for_one_more_window(error: Exception) -> None:
    """(7.616.00 round 1, N1) A throttle, a timeout or a connection error after a good read keeps that value for one
    more window (logged); a second one in a row, with no good read between, is the unreadable record."""
    ssm, clock, log = FakeSsm({NAME: _value('aws_review')}), Clock(), Log()
    records = _records(ssm, clock, log)
    assert records.record(_env()) == 'aws_review'
    ssm.answers[NAME] = error
    clock.now = RECORD_WINDOW_SECONDS
    assert records.record(_env()) == 'aws_review'
    assert len(log.warnings) == 1
    assert 'kept' in log.warnings[0]
    clock.now = RECORD_WINDOW_SECONDS * 2 - 0.1
    assert records.record(_env()) == 'aws_review'
    assert len(ssm.calls) == 2
    clock.now = RECORD_WINDOW_SECONDS * 2
    code = type(error).__name__ if not isinstance(error, ClientError) else 'ThrottlingException'
    assert records.record(_env()) == f'unreadable;code={code}'
    assert (len(ssm.calls), len(log.warnings)) == (3, 2)
    # (a good read again resets it: the next transient failure keeps that value once more)
    ssm.answers[NAME] = _value('inherit')
    clock.now = RECORD_WINDOW_SECONDS * 3
    assert records.record(_env()) == 'inherit'
    ssm.answers[NAME] = error
    clock.now = RECORD_WINDOW_SECONDS * 4
    assert records.record(_env()) == 'inherit'


#: (7.616.00 rounds 1-2, N1 and Q2) Every failure that always refuses: its answer, and the code it records.
REFUSING = [(_client_error('ParameterNotFound'), 'ParameterNotFound'),
            (_client_error('AccessDeniedException'), 'AccessDeniedException'),
            (_client_error('AccessDenied'), 'AccessDenied'), (_value(7), 'NoStringValue')]
REFUSING_IDS = ['not-found', 'access-denied-exception', 'access-denied', 'off-shape']
THROTTLED = 'unreadable;code=ThrottlingException'


def _after_a_good_read(answer: Any) -> tuple[FakeSsm, Clock, RetentionRecords]:
    """A reader that read ``aws_review`` at 0 s, its parameter answering ``answer`` from then on."""
    ssm, clock = FakeSsm({NAME: _value('aws_review')}), Clock()
    records = _records(ssm, clock)
    assert records.record(_env()) == 'aws_review'
    ssm.answers[NAME] = answer
    return ssm, clock, records


@pytest.mark.parametrize(('answer', 'code'), REFUSING, ids=REFUSING_IDS)
def test_a_missing_or_denied_parameter_refuses_fable_at_once_even_after_a_good_read(answer: Any, code: str) -> None:
    """(7.616.00 round 1, N1) The parameter gone or denied, or a value off its shape, is never covered by the last
    value."""
    _ssm, clock, records = _after_a_good_read(answer)
    clock.now = RECORD_WINDOW_SECONDS
    assert records.record(_env()) == f'unreadable;code={code}'


@pytest.mark.parametrize(('answer', 'code'), REFUSING, ids=REFUSING_IDS)
def test_a_refusing_failure_clears_the_kept_value(answer: Any, code: str) -> None:
    """(7.616.00 round 2, Q1) After a refusing failure, a throttle a window later has no value to keep: the value read
    before the refusal is gone, though it would still be recent enough."""
    ssm, clock, records = _after_a_good_read(answer)
    clock.now = RECORD_WINDOW_SECONDS / 2
    records.record(_env())   # (still cached: nothing read)
    clock.now = RECORD_WINDOW_SECONDS
    assert records.record(_env()) == f'unreadable;code={code}'
    ssm.answers[NAME] = _client_error('ThrottlingException')
    clock.now = RECORD_WINDOW_SECONDS * 2
    assert records.record(_env()) == THROTTLED


def test_a_value_read_for_another_name_is_never_kept_for_this_one() -> None:
    ssm, clock = FakeSsm({NAME: _value('aws_review'), OTHER: _client_error('ThrottlingException')}), Clock()
    records = _records(ssm, clock)
    assert records.record(_env()) == 'aws_review'
    assert records.record(_env(**{FABLE_RETENTION_PARAMETER_ENV: OTHER})) == THROTTLED
    # (7.616.00 round 2, Q1: OTHER's failure cleared NAME's value too, so NAME throttled next keeps nothing)
    ssm.answers[NAME] = _client_error('ThrottlingException')
    assert records.record(_env()) == THROTTLED


@pytest.mark.parametrize(('failed_at', 'kept'), [(RECORD_WINDOW_SECONDS * 2, True),
                                                 (RECORD_WINDOW_SECONDS * 2 + 0.1, False)],
                         ids=['within-a-window-of-its-expiry', 'older'])
def test_the_last_value_is_kept_only_if_it_was_read_recently(failed_at: float, kept: bool) -> None:
    """(7.616.00 round 2, S1) A transient failure keeps the last value only when it was read at most two windows
    before (its own window, then the one the failure began in); an older value, from a function that served no request
    for a while, is never revived: the unreadable record."""
    _ssm, clock, records = _after_a_good_read(_client_error('ThrottlingException'))
    clock.now = failed_at
    assert records.record(_env()) == ('aws_review' if kept else THROTTLED)


def test_another_parameter_name_is_never_served_the_first_ones_value() -> None:
    ssm = FakeSsm({NAME: _value('inherit'), OTHER: _value('aws_review')})
    records = _records(ssm, Clock())
    assert records.record(_env()) == 'inherit'
    assert records.record(_env(**{FABLE_RETENTION_PARAMETER_ENV: OTHER})) == 'aws_review'
    assert ssm.calls == [NAME, OTHER]


def test_env_with_record_overlays_the_record_and_leaves_env_alone() -> None:
    env = _env(OTHER_SETTING='kept')
    before = dict(env)
    seen = _records(FakeSsm({NAME: _value('inherit')}), Clock()).env_with_record(env)
    assert seen == {**before, FABLE_RETENTION_ENV: 'inherit'}
    assert env == before
    assert seen is not env


def test_the_default_log_is_this_modules_logger(caplog: pytest.LogCaptureFixture) -> None:
    records = RetentionRecords(lambda: FakeSsm({NAME: _client_error('ParameterNotFound')}), ERRORS, clock=Clock())
    with caplog.at_level(logging.WARNING, logger='engineering.runtime.harness.retention_record'):
        assert records.record(_env()) == 'unreadable;code=ParameterNotFound'
    assert [record.name for record in caplog.records] == ['engineering.runtime.harness.retention_record']
