"""Pieces the projects' workspace suites share: a world that wraps another, and the outsider cases' parametrize."""
from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping
from contextlib import ExitStack
from typing import Any
from unittest.mock import patch

import pytest


class WrappedWorld:
    """A world over another one (its ``world``): ``wrapper(method, path, claims, **options)`` is the inner world's
    call."""

    world: Any

    def __call__(self, method: str, path: str, claims: dict, **options: Any) -> tuple[int, Any]:
        return self.world(method, path, claims, **options)


def refusing_reads(*targets: tuple[Any, str]) -> ExitStack:
    """Each ``(owner, attribute)`` raising ``read before the refusal`` instead (so a case expecting a 404 fails on any
    of them), patched at once; ``with`` undoes them."""
    refuse = AssertionError('read before the refusal')
    stack = ExitStack()
    for owner, name in targets:
        stack.enter_context(patch.object(owner, name, side_effect=refuse))
    return stack


#: The answer to a workspace id naming no workspace the caller may enter (missing, malformed, or theirs not).
NO_WORKSPACE = (404, {'success': False, 'error': 'Workspace not found'})


def assert_no_workspace_before_any_read(call: Callable[[str], tuple[int, Any]], headers: Iterable[str],
                                        reads: ExitStack, rows: Callable[[], Any]) -> None:
    """``call(header)`` answers ``NO_WORKSPACE`` for each of ``headers`` while ``reads`` (``refusing_reads``) refuses
    every read, and ``rows()`` (the table's rows) is as it was: nothing read, nothing written."""
    before = rows()
    with reads:
        answers = {header: call(header) for header in headers}
    wrong = {header: answer for header, answer in answers.items() if answer != NO_WORKSPACE}
    if wrong:
        raise AssertionError(f'not the 404 of no workspace: {wrong}')
    if rows() != before:
        raise AssertionError('the refused calls changed the table')


def each_route_and_outsider(routes: Mapping[str, Any], outsiders: Mapping[str, tuple[dict, str]]) -> Any:
    """Parametrize a test with ``name, claims, ws``: every route of ``routes`` for every outsider (``{label: (claims,
    the workspace their request names)}``), its id ``<route>-<outsider>``."""
    cases = [pytest.param(name, *outsiders[outsider], id=f'{name}-{outsider}')
             for outsider in sorted(outsiders) for name in sorted(routes)]
    return pytest.mark.parametrize(('name', 'claims', 'ws'), cases)
