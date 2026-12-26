"""The coach's proposal handed on to its benchmark (8.00.00, G249; runtime/handler.py ``_benchmark_at_proposal``): one
asynchronous ``benchmark`` invocation of the runtime for a proposed version, none for no proposal, and never raised."""
from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest

from engineering.runtime import handler
from engineering.runtime.benchmark_run import State
from engineering.runtime.test.conftest import RUN
from shared import aws as shared_aws

FUNCTION = 'voc-engineering-runtime'


@pytest.fixture
def sent(monkeypatch: pytest.MonkeyPatch) -> list[tuple[str, dict[str, Any]]]:
    calls: list[tuple[str, dict[str, Any]]] = []
    monkeypatch.setattr(shared_aws, 'invoke_lambda_async', lambda name, event: calls.append((name, event)) or {})
    monkeypatch.setattr(handler, '_function_name', FUNCTION)
    monkeypatch.setattr(handler, 'clock', lambda: 1_800_000_000.5)
    monkeypatch.setattr(handler, '_runs', lambda: SimpleNamespace(
        get=lambda run_id: SimpleNamespace(connection='conn-harbor') if run_id == RUN else None))
    return calls


def test_a_proposed_version_is_handed_on_to_its_benchmark(sent: list[tuple[str, dict[str, Any]]]) -> None:
    handler._benchmark_at_proposal(RUN, 't-1#1#no_go', 'fixer', 7)
    [(name, event)] = sent
    assert name == FUNCTION
    assert State.from_event(event) == State(run_id=RUN, failure='t-1#1#no_go', connection='conn-harbor',
                                            role='fixer', version=7, started_at=1_800_000_000)


@pytest.mark.parametrize(('role', 'version'), [('fixer', 0), ('', 7)], ids=['no-version', 'no-role'])
def test_nothing_is_handed_on_without_a_proposal(sent: list[tuple[str, dict[str, Any]]], role: str,
                                                 version: int) -> None:
    handler._benchmark_at_proposal(RUN, 't-1#1#no_go', role, version)
    assert sent == []


def test_outside_the_runtime_function_nothing_is_handed_on(sent: list[tuple[str, dict[str, Any]]],
                                                          monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(handler, '_function_name', '')
    handler._benchmark_at_proposal(RUN, 't-1#1#no_go', 'fixer', 7)
    assert sent == []


def test_a_hand_on_that_fails_is_logged_never_raised(monkeypatch: pytest.MonkeyPatch,
                                                     sent: list[tuple[str, dict[str, Any]]]) -> None:
    def refuse(_name: str, _event: dict[str, Any]) -> None:
        raise OSError('the function could not be reached')
    monkeypatch.setattr(shared_aws, 'invoke_lambda_async', refuse)
    handler._benchmark_at_proposal(RUN, 't-1#1#no_go', 'fixer', 7)   # (no exception)
    assert sent == []


def test_the_runtime_names_the_benchmark_action() -> None:
    assert handler.ACTIONS['benchmark'] is handler.benchmark_action
