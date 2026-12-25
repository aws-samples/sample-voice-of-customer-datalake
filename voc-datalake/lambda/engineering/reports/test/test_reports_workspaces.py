"""The report builder per workspace (8.00.00, W4): a report reads its run's record in the workspace the run was started
in (its routing row), never the deployment's or another workspace's."""
from __future__ import annotations

from typing import Any

import pytest

from engineering.board.test.table import TABLE
from engineering.reports import handler as handler_module
from engineering.reports.handler import handler
from engineering.reports.test.test_reports import RUN, SHA, Run, run
from shared import engineering_run_scopes as run_scopes
from shared.engineering_scope import current_scope

WS_A = 'ws_01JD3R4NZXQ7Y2W8K4M6P9T0AA'
PR = {'run_id': RUN, 'level': 'pr', 'subject': '42', 'head': SHA}
__all__ = ['run']   # (the fixture, used by name: its run's record is under the deployment's keys)


@pytest.fixture(autouse=True)
def _fresh_cache() -> Any:
    run_scopes._cache.clear()  # the warm container's routing rows: a fresh start
    yield
    run_scopes._cache.clear()  # the warm container's routing rows: a fresh start


def _route_to(run: Run, ws: str) -> None:
    run.client.put_item(TableName=TABLE, Item={name: {'S': value}
                                               for name, value in run_scopes.route_item(RUN, ws, 'at').items()})


def test_a_report_reads_its_runs_record_in_the_runs_own_workspace_only(run: Run, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(handler_module, '_reports', run.reports)
    _route_to(run, WS_A)
    # The run's routing row says it is A's: the record under the deployment's keys is not read, so there is no run.
    assert handler(PR, None) == {'status': 'refused', 'reason': 'no such run'}


def test_a_report_of_the_deployments_run_is_built_as_before(run: Run, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(handler_module, '_reports', run.reports)
    seen: list[str] = []
    build = run.reports.build

    def recorded(*args: Any) -> dict[str, Any]:
        seen.append(current_scope())
        return build(*args)

    monkeypatch.setattr(run.reports, 'build', recorded)
    assert handler(PR, None)['status'] == 'published'
    assert seen == ['default']
