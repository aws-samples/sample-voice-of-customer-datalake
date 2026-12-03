"""Persona generation and research in a workspace, behind the seam (docs/multi-workspace.md, "3h, the switch"; 3h-S8,
the second half of part 5).

``POST /projects/{id}/personas/generate`` and ``POST /projects/{id}/research`` start their job in the request's scope:
the no-feedback pre-check reads the workspace's own feedback, the job row is the workspace's and the worker's event
(or the research state machine's input) names the workspace (api/projects_handler.py ``_job_event``), which the
workers read (jobs/persona_generator/test/test_persona_generation_workspace.py, research/test/
test_research_workspace.py). Research's synchronous fallback (no state machine) reads and saves in the workspace too.
In a workspace a start that asks for the feedback boards' requests (``include_feature_requests``) is a 400 that says
what to do: the boards' one table is the deployment's. Until the flip (3h-S12) ``RESOLVE`` is off, so every job is the
deployment's, exactly as before (pinned below).

The cases build on test_job_work_routes_workspace.py's world (test_jobs_workspace.py's A, B and the deployment's
project and voc-jobs, plus voc-feedback with two reviews in A and one each in B and the deployment), and add the
research state machine's client.
"""
from __future__ import annotations

import json
from collections.abc import Generator
from contextlib import contextmanager
from typing import Any, Final, NamedTuple
from unittest.mock import MagicMock, patch

import pytest
from test_job_work_routes_workspace import world as job_work_world
from test_jobs_workspace import OUTSIDERS, SCOPES, JobWorld
from test_jobs_workspace import world as job_world
from test_product_routes_workspace import DEPLOYMENT_ADMIN as DAN
from test_product_routes_workspace import ED, P_A, P_DEP, VI, WS_A, _pk
from test_product_routes_workspace import world as product_world
from workspace_route_cases import (
    Answer,
    a_job_started_in,
    assert_an_outsider_gets_no_workspace,
    assert_another_workspaces_member_gets_a_missing_projects_404,
    call,
    nothing_changes,
    rows_outside,
    the_one_invoke,
)

import projects
import projects_handler
from shared import project_request_scope

#: The worlds this file's own ``world`` builds on, under the names each one's fixture asks for: the product world
#: (the seam on), voc-jobs beside it and voc-feedback beside that.
products = product_world
jobs_world = job_world
feedback_world = job_work_world

RESEARCH_MACHINE: Final = 'arn:aws:states:us-east-1:123456789012:stateMachine:research'


class Route(NamedTuple):
    """A threaded route of the family: its method, template, path after the project, body and no-feedback answer."""

    method: str
    template: str
    rest: str
    body: dict
    no_feedback: str


#: Each threaded route of the family (projects_handler.PERSONA_RESEARCH_ROUTES) by a short id.
ROUTES: Final[dict[str, Route]] = {
    'generate': Route('POST', '/projects/<project_id>/personas/generate', '/personas/generate', {'persona_count': 2},
                      projects.PERSONA_NO_FEEDBACK_MESSAGE),
    'research': Route('POST', '/projects/<project_id>/research', '/research',
                      {'question': 'Why do refunds take so long?'}, projects.RESEARCH_NO_FEEDBACK_MESSAGE),
}
#: What an outsider's call never reaches: the project gate's read.
GATE_READS: Final = ((projects_handler.project_gate, 'read_gate_meta'),)
NO_BOARDS: Final = ("Feedback board requests aren't available in workspaces yet: leave include_feature_requests "
                    'off.')


@pytest.fixture
def machine(monkeypatch: pytest.MonkeyPatch) -> MagicMock:
    """The research state machine's client (``boto3.client('stepfunctions')``), recorded."""
    client = MagicMock(name='stepfunctions')
    boto = MagicMock(name='boto3')
    boto.client.return_value = client
    monkeypatch.setenv('RESEARCH_STATE_MACHINE_ARN', RESEARCH_MACHINE)
    monkeypatch.setattr(projects_handler, 'boto3', boto)
    return client


@pytest.fixture
def world(feedback_world: JobWorld, machine: MagicMock) -> JobWorld:
    del machine  # requested so every case runs research through the state machine, as a deployment does
    return feedback_world


def _start(world: JobWorld, name: str, claims: dict = ED, *, project_id: str = P_A, ws: str | None = WS_A,
           **fields: Any) -> Answer:
    """``name``'s start on ``project_id`` as ``claims`` in ``ws`` (A's editor on A's project by default), its body
    with ``fields`` on top."""
    route = ROUTES[name]
    return call(world, route, claims, project_id, ws, {**route.body, **fields})


@contextmanager
def _nothing_starts(world: JobWorld, machine: MagicMock) -> Generator[None, None, None]:
    """No row changes anywhere, no worker is invoked and no research execution starts."""
    with nothing_changes(world):
        yield
    machine.start_execution.assert_not_called()


def _worker_input(world: JobWorld, machine: MagicMock, name: str) -> dict:
    """What the one started work was handed: the persona generator's event, or the research execution's input."""
    if name == 'generate':
        function, event = the_one_invoke(world)
        assert function == projects_handler.PERSONA_GENERATOR_FUNCTION
        return event
    world.invoke.assert_not_called()
    started = machine.start_execution.call_args.kwargs
    machine_input = json.loads(started['input'])
    assert started['name'] == machine_input['job_id']
    return machine_input


def _without_reviews(ws: str) -> None:
    """``ws``'s reviews removed from voc-feedback (the other scopes keep theirs)."""
    feedback = projects.feedback_table
    for row in feedback.scan(ConsistentRead=True)['Items']:
        if row['pk'].startswith(f'WS#{ws}#'):
            feedback.delete_item(Key={'pk': row['pk'], 'sk': row['sk']})


def test_every_threaded_persona_and_research_route_has_its_isolation_case():
    assert {(route.method, route.template) for route in ROUTES.values()} == projects_handler.PERSONA_RESEARCH_ROUTES
    assert projects_handler.PERSONA_RESEARCH_ROUTES <= projects_handler.THREADED_ROUTES
    assert projects_handler.PERSONA_RESEARCH_ROUTES.isdisjoint(projects_handler.NOT_YET)
    assert projects_handler.THREADED_FAMILIES['test_persona_research_routes_workspace.py'] == \
        projects_handler.PERSONA_RESEARCH_ROUTES


# ── Isolation: the one 404, before any read ──────────────────────────────────────────────────────────────────────

@pytest.mark.parametrize('outsider', sorted(OUTSIDERS))
@pytest.mark.parametrize('name', sorted(ROUTES))
def test_a_caller_outside_the_workspace_gets_the_404_of_no_workspace_and_nothing_is_touched(world, machine, name,
                                                                                            outsider):
    assert_an_outsider_gets_no_workspace(GATE_READS, world, ROUTES[name], outsider)
    machine.start_execution.assert_not_called()


@pytest.mark.parametrize('name', sorted(ROUTES))
def test_another_workspaces_member_gets_a_missing_projects_404(world, machine, name):
    """B's admin, in B, addressing A's project: what a project id that exists nowhere gets, nothing started."""
    assert_another_workspaces_member_gets_a_missing_projects_404(world, ROUTES[name])
    machine.start_execution.assert_not_called()


# ── In the workspace ─────────────────────────────────────────────────────────────────────────────────────────────

@pytest.mark.parametrize('name', sorted(ROUTES))
def test_a_members_start_is_their_workspaces_job_and_its_work_names_the_workspace(world, machine, name):
    """The job row is A's; the generator's event or the research execution's input names A and the job; nothing of B
    or the deployment changes."""
    others = rows_outside(world, WS_A)
    job_id, row = a_job_started_in(world, 'A', _start(world, name), 'sub-ed')
    assert row['gsi1pk'] == f'WS#{WS_A}#STATUS#{row["status"]}'
    handed = _worker_input(world, machine, name)
    assert (handed.get('workspace_id'), handed['project_id'], handed['job_id']) == (WS_A, P_A, job_id)
    assert rows_outside(world, WS_A) == others


@pytest.mark.parametrize('name', sorted(ROUTES))
def test_the_no_feedback_check_reads_the_workspaces_feedback_not_the_deployments(world, machine, name):
    """A's reviews removed (B and the deployment keep one each): the 400 of no feedback, before any job row or work,
    though the deployment's project of another id has a review that matches."""
    _without_reviews(WS_A)
    with _nothing_starts(world, machine):
        status, answer = _start(world, name)
    assert (status, answer.get('error')) == (400, ROUTES[name].no_feedback)


@pytest.mark.parametrize('name', sorted(ROUTES))
def test_a_workspace_start_asking_for_board_requests_is_refused_and_nothing_starts(world, machine, name):
    """The boards' one table is the deployment's (shared/feature_boards_store.py has no workspace path): a 400 that
    says what to do, before any job row or work."""
    with _nothing_starts(world, machine):
        status, answer = _start(world, name, include_feature_requests=True)
    assert (status, answer.get('error')) == (400, NO_BOARDS)


@pytest.mark.parametrize('name', sorted(ROUTES))
def test_a_workspace_start_with_board_requests_off_starts_without_them(world, machine, name):
    job_id, _row = a_job_started_in(world, 'A', _start(world, name, include_feature_requests=False), 'sub-ed')
    handed = _worker_input(world, machine, name)
    config = handed['filters'] if name == 'generate' else handed['research_config']
    assert (handed.get('workspace_id'), handed['job_id'], config['include_feature_requests']) == (WS_A, job_id, False)


@pytest.mark.parametrize('name', sorted(ROUTES))
def test_a_workspace_viewer_starts_none(world, machine, name):
    with _nothing_starts(world, machine):
        assert _start(world, name, VI)[0] == 403


# ── Research's synchronous fallback (no state machine) in the workspace ─────────────────────────────────────────────

def test_the_research_fallback_reads_and_saves_in_the_workspace(world, monkeypatch):
    """Without a state machine the route runs the research itself: it reads A's project and A's reviews only, and
    saves its document (and counts it) in A; nothing of B or the deployment changes."""
    monkeypatch.delenv('RESEARCH_STATE_MACHINE_ARN')
    prompts: list[str] = []

    def chain(steps: list[dict], **_options: Any) -> list[str]:
        prompts.extend(str(step.get('user', '')) for step in steps)
        return ['ANALYSIS', 'SYNTHESIS', 'VALIDATION']

    others = rows_outside(world, WS_A)
    with patch.object(projects, 'converse_chain', chain):
        status, answer = _start(world, 'research')
    assert status == 200, answer
    document = answer['document']
    assert (document['pk'], document['document_type']) == (_pk(WS_A, P_A), 'research')
    assert world.world.row(WS_A, P_A, document['sk']) is not None
    text = '\n'.join(prompts)
    assert [scope for scope in (f'f-{WS_A}-0', 'f-dep-0') if scope in text] == [f'f-{WS_A}-0']
    assert rows_outside(world, WS_A) == others


# ── The seam off: production, unchanged ──────────────────────────────────────────────────────────────────────────

@pytest.mark.parametrize('name', sorted(ROUTES))
def test_with_the_seam_off_a_start_asking_for_board_requests_is_the_deployments_as_before(world, machine, monkeypatch,
                                                                                          name):
    """The header changes nothing, and the deployment's start may still ask for the boards' requests."""
    monkeypatch.setattr(project_request_scope, 'RESOLVE', False)
    status, answer = _start(world, name, DAN, project_id=P_DEP, include_feature_requests=True)
    assert status in (200, 202), answer
    assert world.jobs.get_item(Key={'pk': SCOPES['deployment'][0], 'sk': f'JOB#{answer["job_id"]}'}).get('Item')
    handed = _worker_input(world, machine, name)
    config = handed['filters'] if name == 'generate' else handed['research_config']
    assert ('workspace_id' in handed, config['include_feature_requests']) == (False, True)
