"""The scope the board's helpers act in when a case calls them outside a request (3h-S3c).

api/projects_handler.py's board helpers read the request's scope (``_request_scope``: the board's partition, its
admin). A case that calls one directly, with no request, has none; ``deployment_board`` gives it the deployment's,
the scope every request has while the projects seam is off, and leaves a case that goes through a request the scope
its middleware resolved. Imported by the board helpers' suites as an autouse fixture.
"""
from __future__ import annotations

import pytest


@pytest.fixture(autouse=True)
def deployment_board(monkeypatch: pytest.MonkeyPatch) -> None:
    """The deployment's board for a helper called outside a request; a request's own scope otherwise."""
    import projects_handler
    from shared.project_request_scope import DEPLOYMENT, SCOPE_CONTEXT_KEY

    held = projects_handler._request_scope
    monkeypatch.setattr(projects_handler, '_request_scope',
                        lambda: held() if SCOPE_CONTEXT_KEY in projects_handler.app.context else DEPLOYMENT)
