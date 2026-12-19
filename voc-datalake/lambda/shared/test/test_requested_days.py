"""A request's ``days`` window (7.617.00, shared/api.py ``validate_requested_days``): a whole number is bounded as
``validate_days`` bounds it, absent or null is the default, and a bool or anything else is a 400.
"""
from __future__ import annotations

import pytest

from shared.api import DAYS_NOT_A_NUMBER_MESSAGE, MAX_FEEDBACK_WINDOW_DAYS, validate_requested_days
from shared.exceptions import ValidationError


@pytest.mark.parametrize(('value', 'read'), [
    (45, 45), ('45', 45), (' 7 ', 7), (45.0, 45), (0, 0), (None, 30), (99999, MAX_FEEDBACK_WINDOW_DAYS), (-3, 0),
], ids=['an-int', 'digits', 'padded-digits', 'a-whole-float', 'all-time', 'absent', 'over-the-cap', 'negative'])
def test_a_whole_number_is_bounded_and_absent_is_the_default(value, read):
    assert validate_requested_days(value, default=30) == read


@pytest.mark.parametrize('value', [True, False, 'thirty', '', '4.5', 4.5, [30], {'days': 30}, float('inf'), '+-5',
                                   '--5', '\u00b2'],
                         ids=['true', 'false', 'a-word', 'empty', 'a-decimal-string', 'a-fraction', 'a-list',
                              'an-object', 'infinity', 'two-signs', 'a-double-minus', 'a-superscript'])
def test_a_bool_or_no_whole_number_is_a_400(value):
    with pytest.raises(ValidationError) as refused:
        validate_requested_days(value, default=30)
    assert (str(refused.value), refused.value.status_code) == (DAYS_NOT_A_NUMBER_MESSAGE, 400)
