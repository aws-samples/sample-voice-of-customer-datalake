"""The run control's pre-write read never keeps a run from its decision point, nor from its draft (7.180.00, 7.149.00's
deferred should-fix): ``TableRunControl.needs_human`` reads the run first to tell an arrival at a flow's decision point
from a run already waiting there (``_waiting_at``). A read that fails there is logged, the run still goes to its point,
and it counts as an arrival, so the approval hook is called (a run waiting at its approval step never ends: a skipped
hook would leave it with no draft; one call too many drafts nothing, the draft being once per run). Before, the read
sat outside any guard and its failure raised into the supervisor's tick before the decision point was written."""
from typing import Any

import pytest
from botocore.exceptions import ClientError

from engineering.runtime.runs import RunStore, TableRunControl
from engineering.runtime.test.conftest import RUN
from engineering.runtime.test.test_engineering_run_approval import _mapped


def test_a_failed_pre_write_read_still_sends_the_run_to_its_point_and_calls_the_hook_once(
        aws: Any, monkeypatch: pytest.MonkeyPatch) -> None:
    runs = _mapped(aws[1])
    reached: list[str] = []
    control = TableRunControl(runs, clock=lambda: 90_000.0, on_approval=reached.append)
    real_get = RunStore.get
    calls = {'n': 0}

    def first_read_fails(store: RunStore, run_id: str) -> Any:
        calls['n'] += 1
        if calls['n'] == 1:
            raise ClientError({'Error': {'Code': 'ProvisionedThroughputExceededException', 'Message': 'slow down'}},
                              'GetItem')
        return real_get(store, run_id)

    monkeypatch.setattr(RunStore, 'get', first_read_fails)
    control.needs_human(RUN, 'flow:approval')
    control.needs_human(RUN, 'flow:approval')   # (read again, it waits there already: no second call)
    run = runs.get(RUN)
    assert run is not None
    assert ((run.status, run.waiting_at), reached) == (('needs_human', 'flow:approval'), [RUN])
