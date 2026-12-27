"""The approval step's hook is set only by the runtime function's ``tick`` (7.149.00, ``handler._hook_approval``): on
the supervisor's own ``TableRunControl``, before the tick sends any run to its flow's decision points. The supervisor
the start and delivery functions build has no hook, so neither reaches the draft's code (the env-contract audit's
finding on its first cut)."""
from types import SimpleNamespace
from typing import Any, cast

import pytest

from engineering.runtime import handler
from engineering.runtime.runs import RunStore, TableRunControl


def _control() -> TableRunControl:
    """A run control on a store this test never reads (setting the hook reads nothing)."""
    return TableRunControl(cast(RunStore, SimpleNamespace()))


def test_the_tick_hooks_the_draft_on_its_supervisors_run_control(monkeypatch: pytest.MonkeyPatch) -> None:
    control = _control()
    seen: list[object] = []

    def ticked(_now: int) -> dict[str, int]:
        seen.append(control.on_approval)
        return {}

    monkeypatch.setattr(handler, '_supervisor', lambda: SimpleNamespace(control=control, tick=ticked))
    monkeypatch.setattr(handler, '_finish_stops', lambda _now: None)
    # (8.00.00: the tick walks every scope with a watched run; here the deployment's own alone)
    monkeypatch.setattr(handler, '_scopes_with_runs', lambda: ['default'])
    monkeypatch.setattr(handler, '_release_settled', lambda: None)
    # (8.00.00: and gives back the budget holds of runs that died, reading the scope's runs)
    monkeypatch.setattr(handler, '_reap_holds', lambda _now: None)
    monkeypatch.setattr(handler, '_switch_off_when_idle', lambda: None)
    handler.tick({'action': 'tick'})
    assert seen == [handler._draft_at_approval]


def test_a_control_built_for_the_supervisor_starts_with_no_hook() -> None:
    assert _control().on_approval is None


def test_another_run_control_is_left_as_it_is() -> None:
    other = SimpleNamespace(on_approval=None)
    handler._hook_approval(cast(Any, SimpleNamespace(control=other)))
    assert other.on_approval is None
