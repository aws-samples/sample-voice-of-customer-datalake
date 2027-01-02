"""(7.603.00; voc-lead's 10:06 of 12-15, voc-eval2's condition) The migration tests' generic fail-by-name checks in
shared/test/migrate_scripts.py, which hold no expectation of the rule a test judges: ``answered`` (a call whose rule is
that a fault is answered, never raised), ``written`` and ``object_written`` (what the code under test wrote is there).
Each fails the test with an AssertionError naming what went wrong, never hides a red, and passes a value through
unchanged."""
from __future__ import annotations

import pytest

from shared.test.migrate_scripts import answered, object_written, written


class _Escaped(RuntimeError):
    """A fault a rule says is answered."""


def _raises(fault: BaseException):
    def call() -> None:
        raise fault
    return call


def test_an_escaped_fault_fails_naming_the_check_and_the_fault_kept_as_its_cause():
    fault = _Escaped('the walk ran too long')

    with pytest.raises(AssertionError) as failed:
        answered(_raises(fault), _Escaped, 'the walk too long')

    assert str(failed.value) == 'the walk too long: _Escaped escaped instead of an answer: the walk ran too long'
    assert failed.value.__cause__ is fault


def test_a_returned_value_passes_through_unchanged():
    answer = {'status': 'refused', 'reason': 'objects_gone_walk_too_long'}

    assert answered(lambda: answer, _Escaped, 'the walk too long') is answer


def test_a_fault_it_was_not_asked_about_is_raised_as_it_is():
    with pytest.raises(KeyError):
        answered(_raises(KeyError('reason')), _Escaped, 'the walk too long')


def test_written_fails_naming_what_is_missing_and_passes_a_value_through():
    row = {'pk': 'WS#d', 'sk': 'MIGRATION#x'}

    assert written(row, 'the checkpoint') is row
    with pytest.raises(AssertionError, match='not written: the checkpoint'):
        written(None, 'the checkpoint')


def test_object_written_fails_on_a_missing_object_naming_it():
    class _S3:
        class exceptions:   # the client's own shape
            class NoSuchKey(Exception):
                """S3's modelled error."""

        def get_object(self, **request: str) -> dict[str, str]:
            if request['Key'] == 'there.json':
                return {'Body': 'x', 'ContentLength': '1'}
            raise self.exceptions.NoSuchKey(request['Key'])

    assert object_written(_S3(), 'b', 'there.json') == {'Body': 'x', 'ContentLength': '1'}
    with pytest.raises(AssertionError, match=r'not written: s3://b/missing\.json'):
        object_written(_S3(), 'b', 'missing.json')
