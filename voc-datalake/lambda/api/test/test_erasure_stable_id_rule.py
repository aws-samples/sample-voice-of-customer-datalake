"""The restart's lookup reads the one rule for which erasures reach the feedback boards (7.550.00;
api/settings_handler.py ``_restart_source``, shared/feature_requests_raw.py ``erasure_reaches_boards``; the worker's
boards phase reads it in jobs/retention/test/test_boards_erasure_rule.py): such an erasure reads as unlimited, so a
restart between its unlimited and its boards-limited form shares its secret; every other source stays its own.
"""
from __future__ import annotations

import pytest

import settings_handler
from jobs.retention.test.test_boards_erasure_rule import CASES  # (the same cases as the boards phase's)
from shared.feature_requests_raw import erasure_reaches_boards


@pytest.mark.parametrize(('field', 'source'), CASES)
def test_the_restarts_lookup_reads_the_rule(field, source):
    expected = None if erasure_reaches_boards(field, source) or not source else source

    assert settings_handler._restart_source(field, source) == expected
