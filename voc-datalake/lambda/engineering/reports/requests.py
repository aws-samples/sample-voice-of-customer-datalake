"""Which reports a run's end asks the report builder for (8.00.00): its commit reports, its pull request's and its goal
report, each one ``{run_id, level, subject[, head]}`` request (reports/handler.py's contract).

voc-engineering-runtime hands them on asynchronously at an ended run's retrospective, once its scorecards are
written (``runtime/handler.py`` ``_reports_at_end``), and asks for the goal report again after each failure its
learning loop learned from (a new version, with that lesson), so a run's reports exist without anyone asking:

- a **commit** report for each commit the run's agents recorded findings under (a finding shard's key names its commit:
  ``workspace/layout.py``), at most ``MAX_COMMIT_REPORTS``, in sha order;
- the **pull request** report for the run's recorded pull request (``run_links.run_pull_request``), its head the commit
  whose gate record the last ended final-go task recorded (the record a PR report needs: reports/build.py); none when
  the run has no pull request or no final go recorded a gate record;
- the **goal** report, always.

Each version is new and create-only (reports/store.py), so asking again writes a new version, never over an old one.
"""
from __future__ import annotations

from collections.abc import Iterable
from typing import Any, Final

from engineering.board.model import Task
from engineering.flow.ledger import GATE_RECORD
from engineering.reports.build import GATE_STATES
from engineering.workspace.layout import SHA, parse_agent_key

#: The commit reports one run's end asks for, at most (a run's commits are few; a bound all the same).
MAX_COMMIT_REPORTS: Final = 20


def _commits(tasks: Iterable[Task]) -> list[str]:
    """The commits the run's agents recorded findings under, sorted."""
    found: set[str] = set()
    for task in tasks:
        for raw in task.result_keys:
            key = parse_agent_key(raw)
            if key is not None and key.package and SHA.fullmatch(key.sha):
                found.add(key.sha)
    return sorted(found)[:MAX_COMMIT_REPORTS]


def gate_head(tasks: Iterable[Task]) -> str:
    """The commit of the gate record the last ended final-go task recorded ('' for none): a PR report's head."""
    best: tuple[tuple[str, int], str] | None = None
    for task in tasks:
        if task.role != 'final-go' or task.state not in GATE_STATES:
            continue
        for raw in task.result_keys:
            key = parse_agent_key(raw)
            if key is None or key.kind != 'gate' or key.name != GATE_RECORD or not SHA.fullmatch(key.sha):
                continue
            order = (task.updated_at, key.attempt)
            if best is None or order >= best[0]:
                best = (order, key.sha)
    return '' if best is None else best[1]


def goal_request(run_id: str) -> dict[str, Any]:
    return {'run_id': run_id, 'level': 'goal', 'subject': run_id}


def end_of_run_requests(run_id: str, tasks: Iterable[Task], pull_request: int | None) -> list[dict[str, Any]]:
    """The reports a run's end asks for (module doc), the goal report last."""
    tasks = tuple(tasks)
    requests = [{'run_id': run_id, 'level': 'commit', 'subject': sha} for sha in _commits(tasks)]
    head = gate_head(tasks)
    if pull_request and head:
        requests.append({'run_id': run_id, 'level': 'pr', 'subject': str(pull_request), 'head': head})
    return [*requests, goal_request(run_id)]
