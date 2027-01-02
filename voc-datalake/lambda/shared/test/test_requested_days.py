"""A request's ``days`` window (7.617.00, shared/api.py ``validate_requested_days``): a whole number of 0 or more, as
an int, a whole float or at most six digits, is bounded as ``validate_days`` bounds it; absent or null is the default;
a bool, a negative, a sign, digits past six or anything else is a 400 (7.618.00: never a silent all-time window),
with a message naming the range it accepts.
"""
from __future__ import annotations

import pytest

from shared.api import DAYS_NOT_A_NUMBER_MESSAGE, MAX_FEEDBACK_WINDOW_DAYS, validate_requested_days
from shared.exceptions import ValidationError


@pytest.mark.parametrize(('value', 'read'), [
    (45, 45), ('45', 45), (' 7 ', 7), (45.0, 45), (0, 0), (None, 30), (99999, MAX_FEEDBACK_WINDOW_DAYS),
    ('999999', MAX_FEEDBACK_WINDOW_DAYS), (999999, MAX_FEEDBACK_WINDOW_DAYS),
], ids=['an-int', 'digits', 'padded-digits', 'a-whole-float', 'all-time', 'absent', 'over-the-cap', 'six-digits',
        'a-six-digit-int'])
def test_a_whole_number_is_bounded_and_absent_is_the_default(value, read):
    assert validate_requested_days(value, default=30) == read


@pytest.mark.parametrize('value', [True, False, 'thirty', '', '4.5', 4.5, [30], {'days': 30}, float('inf'), '+-5',
                                   '--5', '\u00b2', -3, '-3', -3.0, '+5', '1234567', '9' * 5000, 1234567, 1e300],
                         ids=['true', 'false', 'a-word', 'empty', 'a-decimal-string', 'a-fraction', 'a-list',
                              'an-object', 'infinity', 'two-signs', 'a-double-minus', 'a-superscript', 'negative',
                              'negative-digits', 'a-negative-float', 'a-sign', 'seven-digits', 'five-thousand-digits',
                              'a-seven-digit-int', 'a-huge-float'])
def test_a_bool_or_no_whole_number_is_a_400(value):
    with pytest.raises(ValidationError) as refused:
        validate_requested_days(value, default=30)
    assert (str(refused.value), refused.value.status_code) == (DAYS_NOT_A_NUMBER_MESSAGE, 400)
    assert DAYS_NOT_A_NUMBER_MESSAGE == 'days must be a whole number from 0 to 999999 (0 = all time)'
