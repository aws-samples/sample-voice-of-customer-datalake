"""The research route's own rules in a workspace (``POST /projects/{id}/research``, api/projects_handler.py
``api_run_research``), one test each, so each rule has a test of its own on the release that brought it (7.237.00's
Open: only the persona route's cases of the shared parametrized tests are registered).

In a workspace the route refuses a request for the feedback boards' requests, reads the workspace's own feedback for
its no-feedback pre-check, and reads the workspace's own project for its methodology assessment; each of the three is
red when its ``workspace`` is turned to ``None``. The world is test_persona_research_routes_workspace.py's (the seam
on, A's project, the research state machine's client recorded).
"""
from __future__ import annotations

from test_persona_research_routes_workspace import (
    NO_BOARDS,
    ROUTES,
    _nothing_starts,
    _start,
    _without_reviews,
    feedback_world,
    jobs_world,
    machine,
    products,
    world,
)
from test_product_routes_workspace import P_A, WS_A, _pk

import projects_handler

#: The fixtures this file's cases ask for by name (pytest finds them in the module's namespace).
__all__ = ['feedback_world', 'jobs_world', 'machine', 'products', 'world']

#: A persona A's project keeps (its methodology's upstream step for research).
PERSONA_SK = 'PERSONA#p_kept'


def test_research_in_a_workspace_refuses_a_request_for_the_boards_requests(world, machine):
    with _nothing_starts(world, machine):
        status, answer = _start(world, 'research', include_feature_requests=True)
    assert (status, answer.get('error')) == (400, NO_BOARDS)


def test_researchs_no_feedback_check_reads_the_workspaces_feedback(world, machine):
    """A's reviews removed, the deployment's kept: the 400 of no feedback, before any job row or execution."""
    _without_reviews(WS_A)
    with _nothing_starts(world, machine):
        status, answer = _start(world, 'research')
    assert (status, answer.get('error')) == (400, ROUTES['research'].no_feedback)


def test_researchs_methodology_reads_the_workspaces_project(world):
    """A's project keeps a persona the request does not select: A's assessment says it was not selected; the
    deployment's partition of the same id has none, which would read as missing."""
    table = projects_handler.get_projects_table()
    assert not [row for row in table.scan(ConsistentRead=True)['Items']
                if row['pk'] == _pk(None, P_A) and row['sk'].startswith('PERSONA#')]
    table.put_item(Item={'pk': _pk(WS_A, P_A), 'sk': PERSONA_SK, 'persona_id': 'p_kept'})
    status, answer = _start(world, 'research')
    assert status in (200, 202), answer
    assert answer['methodology']['skipped'] == [{'step': 'personas', 'reason': 'not_selected'}]
