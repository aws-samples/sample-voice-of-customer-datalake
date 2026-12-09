"""voc-retention: an erasure's live engineering runs have their own flag, ``engineering_runs_complete`` (7.526.00, train
34's deferral to 7.499.00's author; jobs/retention/runs.py ``board_ballots_fields``).

Since 7.499.00 an engineering run under way that names the person (``engineering_runs_under_way``) also made
``board_ballots_complete`` false, so the job's row said its prioritization ballots were not fully erased, and the
erasure panel told the admin to submit the erasure again for the ballots, though the ballots were erased and only a
run had to end first. Now the ballots' flag reads the ballots alone again (no account holding the address unverified),
and the runs have a flag of their own: ``engineering_runs_complete``, true once the walk ended with no run under way
naming the person; the panel gives it its own step (stop or finish the run, then submit again,
erasureOutcome.ts ``engineeringRuns``) and a later run of the same erasure proves it done by the flag true.

End to end in moto, as test_engineering_actor_erasure.py runs the job.
"""
from __future__ import annotations

from typing import Final

from jobs.retention import runs
from jobs.retention.test import test_engineering_erasure as erasure
from jobs.retention.test.test_engineering_actor_erasure import NOVEMBER, RUN_ENDED, RUN_LIVE, _ended_by, _started
from jobs.retention.test.test_engineering_erasure import ADDRESS, OTHER_ADDRESS, SECOND_JOB, _account, _erase
from jobs.retention.test.test_radar_people_fields import _job
from shared.retention import BOARD_BALLOTS_NOT_ERASED_COUNTER, ENGINEERING_RUNS_UNDER_WAY_COUNTER

engineering = erasure.engineering   # (voc-engineering, voc-agents and the user pool: the fixture)

BALLOTS: Final = 'board_ballots_complete'
RUNS: Final = 'engineering_runs_complete'


def _flags(job: dict[str, object]) -> tuple[object, object]:
    return job.get(BALLOTS), job.get(RUNS)


class TestTheJobRow:
    def test_a_live_run_naming_the_person_leaves_the_ballots_complete_and_the_runs_not(self, aws, engineering,
                                                                                         worker_context):
        dana = _account(engineering, ADDRESS, username='dana')
        _started(engineering, RUN_LIVE, dana)

        assert _erase(aws, worker_context)['status'] == 'completed'

        assert _flags(_job(aws)) == (True, False)

    def test_once_the_run_ends_a_rerun_reads_both_complete(self, aws, engineering, worker_context):
        dana = _account(engineering, ADDRESS, username='dana')
        store = _started(engineering, RUN_LIVE, dana)
        _erase(aws, worker_context)
        assert _flags(_job(aws))[1] is False   # (the first run waited for it)
        store.end(RUN_LIVE, 'done', now=NOVEMBER + 300, actor=dana)

        _erase(aws, worker_context, job_id=SECOND_JOB)

        assert _flags(_job(aws, SECOND_JOB)) == (True, True)

    def test_with_no_live_run_both_are_complete(self, aws, engineering, worker_context):
        dana = _account(engineering, ADDRESS, username='dana')
        oscar = _account(engineering, OTHER_ADDRESS, username='oscar')
        _ended_by(engineering, RUN_ENDED, dana)
        _started(engineering, RUN_LIVE, oscar)   # (another person's live run: not theirs to wait for)

        _erase(aws, worker_context)

        assert _flags(_job(aws)) == (True, True)


class TestTheFields:
    """``board_ballots_fields`` on its own, every count combination."""

    def test_each_flag_reads_its_own_count(self):
        due = {runs.BOARD_BALLOTS_DUE: True, runs.BOARD_BALLOTS_WALKED: True}
        cases = [({}, (True, True)), ({BOARD_BALLOTS_NOT_ERASED_COUNTER: 1}, (False, True)),
                 ({ENGINEERING_RUNS_UNDER_WAY_COUNTER: 2}, (True, False)),
                 ({BOARD_BALLOTS_NOT_ERASED_COUNTER: 1, ENGINEERING_RUNS_UNDER_WAY_COUNTER: 2}, (False, False))]

        assert [_flags(runs.board_ballots_fields({**due, **counts})) for counts, _ in cases] == [
            expected for _, expected in cases]

    def test_a_walk_not_ended_is_complete_for_neither(self):
        fields = runs.board_ballots_fields({runs.BOARD_BALLOTS_DUE: True})

        assert _flags(fields) == (False, False)

    def test_a_run_that_does_not_walk_the_ballots_says_neither(self):
        assert runs.board_ballots_fields({}) == {}


def test_the_job_view_passes_the_flag_and_a_row_without_it_has_none():
    """The admin's erasure list (api/settings_handler.py ``erasure_job_view``) shows it as the row holds it."""
    from api import settings_handler

    views = [settings_handler.erasure_job_view({'job_id': 'er_000000000001', RUNS: value}) for value in (False, True)]
    bare = settings_handler.erasure_job_view({'job_id': 'er_000000000002'})

    assert [view[RUNS] for view in views] == [False, True]
    assert RUNS not in bare
