"""The research run's synthesis and validation steps record their own progress on their run's job row in a workspace
(research/research_step_handler.py ``step_synthesize`` / ``step_validate``: ``preparing_synthesis`` /
``preparing_validation``), a test of their own on the release that brought it (7.237.00's Open).

Each of those writes is its step's own, apart from the shared model-call helper's two, and is red when its
``workspace`` is turned to ``None``. The world is test_research_workspace.py's (the job row's calls recorded).
"""
from __future__ import annotations

from jobs.test.workspace_stores import WS
from jobs.test.workspace_stores import scope_of as _scope
from research.test.test_research_workspace import MODEL_STEPS, _state, _stores


def test_the_synthesis_and_validation_steps_record_their_progress_on_the_workspaces_job_row(lambda_context):
    seen = {}
    for step in ('synthesize', 'validate'):
        with _stores() as stores:
            result = _state(step, WS, lambda_context, **MODEL_STEPS[step])
        seen[step] = (list(result.values()), stores.scopes())  # the step ran to its model call, not a short cut
    done = (['MODEL TEXT'], {'status': {_scope(WS)}})
    assert seen == {'synthesize': done, 'validate': done}
