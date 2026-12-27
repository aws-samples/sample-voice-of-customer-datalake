"""One rule for which erasures reach the feedback boards (7.550.00, 7.548.00's follow-up: a review's nit;
shared/feature_requests_raw.py ``erasure_reaches_boards``).

The worker's boards phase (jobs/retention/boards.py ``applies``, which also takes the re-key secret) reads it here; the
restart's lookup (api/settings_handler.py ``_restart_source``) in api/test/test_erasure_stable_id_rule.py. So neither can
drift from the other.
"""
from __future__ import annotations

import pytest

from jobs.retention import boards
from shared.feature_requests_raw import erasure_reaches_boards

CASES = [('email', None), ('email', ''), ('email', 'feature_requests'), ('email', 'webscraper'), ('author', None),
         ('author', 'feature_requests'), ('source_id', 'feature_requests')]


@pytest.mark.parametrize(('field', 'source'), CASES)
def test_the_boards_phase_reads_the_rule(field, source):
    assert boards.applies({'mode': 'erase', 'field': field, 'source': source}) is erasure_reaches_boards(field, source)


def test_the_rule_reaches_exactly_an_erasure_by_email_or_name_unlimited_or_limited_to_the_boards():
    # 8.00.00 (G65): an erasure by name (author) reaches the boards' reporter and supporter names too.
    assert [erasure_reaches_boards(field, source) for field, source in CASES] == [
        True, True, True, False, True, True, False]
