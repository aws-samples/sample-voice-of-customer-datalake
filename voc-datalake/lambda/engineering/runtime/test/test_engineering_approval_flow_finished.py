"""The real run control, unpatched, at the Understand template's approval step (7.149.00): its flow is not finished
(``TableRunControl.flow_finished`` False, the conductor's plan at a person), so a finished coordinator's run goes to
the step's decision point (where the draft is handed on) and is never ended done instead; once a person decides the
step, the flow is finished. The end-to-end test (test_engineering_approval_end_to_end.py) stands this answer in with a
patch; this pins that the conductor gives it."""
from typing import Any

from engineering.runtime.runs import TableRunControl
from engineering.runtime.test.conftest import RUN
from engineering.runtime.test.test_engineering_run_approval import _mapped


def test_at_the_approval_step_the_flow_is_not_finished_and_the_run_waits_there(aws: Any) -> None:
    runs = _mapped(aws[1])
    control = TableRunControl(runs, clock=lambda: 90_000.0)
    stop = control.flow_stop(RUN)
    assert (control.flow_finished(RUN), stop.point if stop else None) == (False, 'flow:approval')


def test_once_a_person_decides_the_approval_step_the_flow_is_finished(aws: Any) -> None:
    runs = _mapped(aws[1])
    control = TableRunControl(runs, clock=lambda: 90_000.0)
    control.needs_human(RUN, 'flow:approval')
    runs.resume(RUN, now=90_100, actor='admin-1')
    assert control.flow_finished(RUN) is True
