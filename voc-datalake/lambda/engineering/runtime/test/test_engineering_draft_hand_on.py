"""The approval step's pack draft is only ever handed on (7.149.00, ``handler._hand_on``): in voc-engineering-runtime
(its function name known) as an asynchronous invocation of its own; with no function name (a local run, or the start
and delivery functions, which build the supervisor too but hold none of the draft's stores) nothing is run or handed
on, and the run's end still drafts. Other hand-ons are unchanged."""
import ast
from pathlib import Path
from typing import Any

import pytest

from engineering.runtime import delivery as delivery_module
from engineering.runtime import handler
from engineering.runtime import supervisor as supervisor_module
from engineering.runtime.interface import RuntimeRefused
from shared import aws as shared_aws

RUN = '01JD3R4NZXQ7Y2W8K4M6P9T0AB'
DRAFT = {'action': 'draft_pack', 'run_id': RUN}


@pytest.fixture
def calls(monkeypatch: pytest.MonkeyPatch) -> list[tuple[str, Any]]:
    """What a hand-on did: each asynchronous invocation, and each step run here."""
    seen: list[tuple[str, Any]] = []
    monkeypatch.setattr(shared_aws, 'invoke_lambda_async', lambda name, event: seen.append(('invoked ' + name, event)))
    monkeypatch.setattr(handler, 'retrospective', lambda event: seen.append(('ran retrospective', event)))
    monkeypatch.setattr(handler, 'draft_pack_action', lambda event: seen.append(('ran draft_pack', event)))
    return seen


def test_in_the_runtime_function_the_draft_is_an_invocation_of_its_own(
        calls: list[tuple[str, Any]], monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(handler, '_function_name', 'voc-engineering-runtime')
    handler._hand_on(DRAFT)
    assert calls == [('invoked voc-engineering-runtime', DRAFT)]


def test_with_no_function_name_the_draft_is_never_run_here(
        calls: list[tuple[str, Any]], monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(handler, '_function_name', '')
    handler._hand_on(DRAFT)
    assert calls == []


def _methods(tree: ast.Module, cls: str) -> dict[str, ast.FunctionDef]:
    (found,) = [node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == cls]
    return {item.name: item for item in found.body if isinstance(item, ast.FunctionDef)}


def _self_calls(function: ast.FunctionDef) -> set[str]:
    return {node.func.attr for node in ast.walk(function) if isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute) and isinstance(node.func.value, ast.Name)
            and node.func.value.id == 'self'}


def _sends_to_a_flow_point(function: ast.FunctionDef) -> bool:
    """``self.control.needs_human(<run>, <a point that is not a string constant>)``: a flow's decision point (every
    other decision point the supervisor names is a constant or a module name, ``'coordinator'``, ``BUDGET_POINT``)."""
    for node in ast.walk(function):
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == 'needs_human'
                and isinstance(node.func.value, ast.Attribute) and node.func.value.attr == 'control'
                and len(node.args) > 1 and not isinstance(node.args[1], ast.Constant | ast.Name)):
            return True
    return False


def test_only_the_supervisors_tick_sends_a_run_to_a_flows_decision_point() -> None:
    """Where the hook can fire: ``TableRunControl.needs_human`` at a ``flow:`` point is called by the supervisor alone,
    from ``_flow_point`` and ``_coordinator_done``, and of its public methods only ``tick`` reaches them."""
    tree = ast.parse(Path(supervisor_module.__file__).read_text(encoding='utf-8'))
    methods = _methods(tree, 'Supervisor')
    senders = {name for name, function in methods.items() if _sends_to_a_flow_point(function)}
    assert senders == {'_flow_point', '_coordinator_done'}
    reaching: set[str] = set(senders)
    while True:
        more = {name for name, function in methods.items() if _self_calls(function) & reaching} - reaching
        if not more:
            break
        reaching |= more
    assert {name for name in reaching if not name.startswith('_')} == {'tick'}


def test_only_the_runtime_functions_tick_action_ticks() -> None:
    """``Supervisor.tick`` is called by ``handler.tick`` alone, the ``tick`` action of ``lambda_handler`` (the runtime
    function, which names ``_function_name``): the start function refuses every action but its own, and the delivery
    function only wakes sessions (``delivery.deliver`` calls ``supervisor.wake``)."""
    source = Path(handler.__file__).read_text(encoding='utf-8')
    callers = [node.name for node in ast.walk(ast.parse(source)) if isinstance(node, ast.FunctionDef)
               and any(isinstance(call, ast.Call) and isinstance(call.func, ast.Attribute) and call.func.attr == 'tick'
                       for call in ast.walk(node))]
    assert callers == ['tick']
    assert handler.ACTIONS['tick'] is handler.tick
    delivery_source = Path(delivery_module.__file__).read_text(encoding='utf-8')
    called = {node.func.attr for node in ast.walk(ast.parse(delivery_source)) if isinstance(node, ast.Call)
              and isinstance(node.func, ast.Attribute) and isinstance(node.func.value, ast.Name)
              and node.func.value.id == 'supervisor'}
    assert called == {'wake'}
    with pytest.raises(RuntimeRefused):
        handler.start_handler({'action': 'tick'}, None)


def test_with_no_function_name_a_retrospective_still_runs_here(
        calls: list[tuple[str, Any]], monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(handler, '_function_name', '')
    event = {'action': 'retrospective', 'run_id': RUN}
    handler._hand_on(event)
    assert calls == [('ran retrospective', event)]
