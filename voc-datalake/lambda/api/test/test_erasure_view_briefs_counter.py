"""An erasure's job view shows the morning-brief rows it redacted (8.00.00, docs/briefing.md#erasure): the counter is
one of the shared optional counters the settings API reads, so ``GET /settings/erasure`` names it once above 0 and
never before, and the job and audit rows carry that same list (jobs/retention/runs.py)."""
from __future__ import annotations

from jobs.retention import briefs, runs
from settings_handler import erasure_job_view
from shared.retention import BRIEFS_COUNTER, ERASURE_OPTIONAL_COUNTERS


def test_the_briefs_counter_is_a_shared_optional_counter_the_job_rows_carry():
    assert BRIEFS_COUNTER == briefs.BRIEFS_COUNTER == 'briefs_redacted'
    assert BRIEFS_COUNTER in ERASURE_OPTIONAL_COUNTERS
    assert runs.OPTIONAL_COUNTERS == ERASURE_OPTIONAL_COUNTERS


def test_the_job_view_shows_the_briefs_redacted_once_above_zero():
    assert erasure_job_view({'job_id': 'er_1', BRIEFS_COUNTER: 3})[BRIEFS_COUNTER] == 3


def test_the_job_view_names_no_briefs_counter_for_a_run_that_redacted_none():
    assert BRIEFS_COUNTER not in erasure_job_view({'job_id': 'er_1', BRIEFS_COUNTER: 0})
    assert BRIEFS_COUNTER not in erasure_job_view({'job_id': 'er_1'})
