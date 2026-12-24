"""A live project for the deployment's admins, in suites whose admin cases are not about a project's existence.

Since 7.197.00 the projects API's middleware reads a project's META for a deployment admin too and answers the
project's 404 when it is missing or deleted (since 7.198.00 in the gate: shared/project_gate.py ``_require_live_for_admin``,
test_admin_deleted_project_404.py). Suites whose admin requests run against a mocked table, with no META, import
this autouse fixture to take that read as finding a live project; nothing else of the gate changes. Where a suite's
admin case is about a missing project (test_projects_handler_mutation_1_1007.py ``TestAJobForAMissingProject``), it
then proves the routes' own second guard (``_require_project_exists``), the middleware's read being the new suite's;
and a suite's "no read before the refusal" means none beyond that one read.
"""
from __future__ import annotations

import pytest

__all__ = ['a_live_project_for_admins']


@pytest.fixture(autouse=True)
def a_live_project_for_admins(monkeypatch: pytest.MonkeyPatch) -> None:
    from shared import project_gate
    monkeypatch.setattr(project_gate, '_require_live_for_admin', lambda *_args, **_kwargs: None)
