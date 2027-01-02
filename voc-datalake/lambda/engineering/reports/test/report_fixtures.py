"""Test support: a report as the renderer reads it (test_reports.py, test_reports_learning.py)."""
from __future__ import annotations

from typing import Any


def goal_report(run_id: str, status: str, **parts: Any) -> dict[str, Any]:
    """Run ``run_id``'s goal report with nothing counted (no tasks, cost, time, agents, findings or flow), the run
    ``status``, and ``parts`` added or in their place."""
    return {'level': 'goal', 'subject': run_id, 'version': 1, 'run_id': run_id,
            'run': {'goal': 'g', 'repo': 'r', 'flow': 'f', 'status': status}, 'tasks': {'by_state': {}},
            'cost': {'usd': '0', 'input_tokens': 0, 'output_tokens': 0, 'microvm_seconds': 0, 'events': 0,
                     'budget': None},
            'time': {'started_at': '', 'ended_at': '', 'seconds': None}, 'agents': [],
            'findings': {'total': 0, 'skipped_lines': 0, 'by_severity': {}, 'top': []}, 'flow': None, **parts}
