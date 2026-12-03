"""The checks every threaded job-starting route family's workspace suite runs (3h-S8): the call by route, "nothing
changes", the outsider's and another workspace member's 404s, a job started in A and a job started as the
deployment's. Each family's suite (test_generator_routes_workspace.py, test_job_work_routes_workspace.py,
test_persona_research_routes_workspace.py) keeps its own route table and its cases, and calls these on
test_jobs_workspace.py's world.
"""
from __future__ import annotations

from collections.abc import Generator, Sequence
from contextlib import ExitStack, contextmanager
from typing import Any, Protocol
from unittest.mock import patch

from test_jobs_workspace import NO_WORKSPACE, OUTSIDERS, SCOPES, WS_NONE, JobWorld
from test_product_routes_workspace import BEA, P_A, UNKNOWN, WS_B

#: One call's answer: its status and its body.
Answer = tuple[int, Any]


class Route(Protocol):
    """A threaded route as a suite's table holds it: its method, its path after the project and its body."""

    @property
    def method(self) -> str: ...

    @property
    def rest(self) -> str: ...

    @property
    def body(self) -> dict | None: ...


def call(world: JobWorld, route: Route, claims: dict, project_id: str, ws: str | None,
         body: dict | None = None) -> Answer:
    """``route`` on ``project_id`` as ``claims`` in ``ws``, with its own body unless ``body`` is given."""
    return world(route.method, f'/projects/{project_id}{route.rest}', claims, ws=ws,
                 body=route.body if body is None else body)


@contextmanager
def nothing_changes(world: JobWorld) -> Generator[None, None, None]:
    """The block writes no row anywhere and starts no job."""
    before = world.all_rows()
    yield
    assert world.all_rows() == before
    world.invoke.assert_not_called()


def rows_outside(world: JobWorld, ws: str) -> tuple[list[dict], list[dict]]:
    """The job rows and the project rows of every scope but ``ws``'s."""
    prefix = f'WS#{ws}#'
    return ([row for row in world.job_rows() if not row['pk'].startswith(prefix)],
            [row for row in world.world.rows() if not row['pk'].startswith(prefix)])


def assert_an_outsider_gets_no_workspace(never_read: Sequence[tuple[Any, str]], world: JobWorld, route: Route,
                                         outsider: str) -> None:
    """``outsider`` (OUTSIDERS), in its workspace and in one that does not exist, gets the 404 of no workspace on A's
    project's ``route``, before any of ``never_read`` (object, attribute) is read, nothing changed."""
    claims, ws = OUTSIDERS[outsider]
    with nothing_changes(world), ExitStack() as reads:
        for owner, attribute in never_read:
            reads.enter_context(patch.object(owner, attribute, side_effect=AssertionError(f'{attribute} read')))
        assert [call(world, route, claims, P_A, each) for each in (ws, WS_NONE)] == [NO_WORKSPACE, NO_WORKSPACE]


def assert_another_workspaces_member_gets_a_missing_projects_404(world: JobWorld, route: Route) -> None:
    """B's admin, in B, addressing A's project's ``route``: what a project id that exists nowhere gets, nothing
    changed."""
    with nothing_changes(world):
        refused, nowhere = (call(world, route, BEA, project_id, WS_B) for project_id in (P_A, UNKNOWN))
    assert (refused[0], refused) == (404, nowhere)


def the_one_invoke(world: JobWorld) -> tuple[str, dict]:
    """The one worker invoked: its function and its event."""
    [(function, event)] = [entry.args for entry in world.invoke.call_args_list]
    return function, event


def a_job_started_in(world: JobWorld, scope: str, answer: Answer, initiated_by: str) -> tuple[str, dict]:
    """``answer`` started a job whose row is ``scope``'s (SCOPES), by ``initiated_by``: its id and its row."""
    status, body = answer
    assert status in (200, 202), body
    job_id = body['job_id']
    row = world.jobs.get_item(Key={'pk': SCOPES[scope][0], 'sk': f'JOB#{job_id}'})['Item']
    assert row['initiated_by'] == initiated_by
    return job_id, row


def assert_the_deployments_job_started(world: JobWorld, answer: Answer) -> None:
    """With the seam off: the job row is the deployment's and the worker's event names no workspace."""
    status, body = answer
    assert status in (200, 202), body
    assert world.jobs.get_item(Key={'pk': SCOPES['deployment'][0], 'sk': f'JOB#{body["job_id"]}'}).get('Item')
    assert 'workspace_id' not in the_one_invoke(world)[1]
