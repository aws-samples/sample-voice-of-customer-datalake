"""An agent running in a workspace acts on that workspace's projects (8.00.00 live fix; docs/autonomous-agents.md,
docs/multi-workspace.md "Request flow").

The live run: the seeded Autonomous Product agent of every demo workspace failed at "Choose or create the project",
403 "Only a member of this workspace can create a project here: an agent cannot", because the projects' gate refused
every agent in a workspace. An agent's run carries its workspace (``voc:workspace``, agents/principal.py
``agent_claims``); in THAT workspace it creates and acts as its owner's membership (capped at editor, never admin), its
project goes to a handoff target who writes there, else to its own owner, and it keeps edit on what it created. In any
other workspace, or with no run workspace at all, it gets what it got before: nothing (D8). The way-of-working rule
holds as in the deployment: an agent writes a PR/FAQ only for people working AI-driven (shared/ai_writing.py).

Built on test_project_routes_workspace.py's world (two workspaces A and B in moto, the seam on).
"""
from __future__ import annotations

from typing import Any

import pytest
from test_project_routes_workspace import ED, P_A, WS_A, WS_B, World, _rows
from test_project_routes_workspace import world as core_world

from shared import ai_mode, ai_writing, project_access
from shared.tables import get_aggregates_table

#: test_project_routes_workspace.py's world, under the name this file's cases take.
world = core_world

AGENT_ID = 'ag_b57f3f34e611'


def _agent(run_workspace: str | None, **extra: str) -> dict[str, str]:
    """The claims agents/principal.py ``agent_claims`` builds for a run of ``AGENT_ID`` owned by A's editor Ed, in
    ``run_workspace`` (None: the deployment's run, no claim)."""
    claims = {'sub': f'agent:{AGENT_ID}', 'cognito:groups': '', 'email': f'agent:{AGENT_ID}',
              project_access.ACTING_SUBJECT_CLAIM: ED['sub'], **extra}
    if run_workspace is not None:
        claims[project_access.AGENT_WORKSPACE_CLAIM] = run_workspace
    return claims


def _meta(world: World, project_id: str) -> dict[str, Any]:
    return world.table.get_item(Key={'pk': f'WS#{WS_A}#PROJECT#{project_id}', 'sk': 'META'})['Item']


def _create(world: World, claims: dict[str, str]) -> tuple[int, Any]:
    return world('POST', '/projects', claims, ws=WS_A, body={'name': 'Login fixes', 'visibility': 'private'})


def test_an_agent_running_in_the_workspace_creates_a_project_there_for_its_handoff_target(world):
    """The live failure: the run's own workspace admits its agent. The project is A's, owned by the handoff target (A's
    editor Fay), with only A's members as its editors, and the agent keeps edit on it (private, Ed is not on it)."""
    status, answer = _create(world, _agent(WS_A, **{
        project_access.AGENT_OWNER_CLAIM: 'sub-fay',
        project_access.AGENT_EDITORS_CLAIM: 'sub-ada,sub-bramblewood-bea',
    }))
    assert status == 200, answer
    project_id = answer['project']['project_id']
    meta = _meta(world, project_id)
    assert (meta['owner_sub'], sorted(meta['members']), meta[project_access.CREATED_BY_AGENT_ATTRIBUTE]) == (
        'sub-fay', ['sub-ada'], AGENT_ID)
    status, read = world('GET', f'/projects/{project_id}', _agent(WS_A), ws=WS_A)
    assert (status, read['project']['access']['role']) == (200, 'editor'), read
    assert project_id in [p['project_id'] for p in world('GET', '/projects', _agent(WS_A), ws=WS_A)[1]['projects']]


def test_a_handoff_target_who_does_not_write_in_the_workspace_leaves_the_project_with_the_agents_owner(world):
    """A category owner who is not A's member (B's admin) would own a project the gate gives them nothing on, and A's
    viewer may not own one: the agent's own owner, A's editor Ed, owns it instead."""
    for target in ('sub-bramblewood-bea', 'sub-vi'):
        status, answer = _create(world, _agent(WS_A, **{project_access.AGENT_OWNER_CLAIM: target}))
        assert status == 200, answer
        assert _meta(world, answer['project']['project_id'])['owner_sub'] == ED['sub'], target


def test_an_agent_of_another_workspace_or_of_none_creates_nothing_and_reads_nothing_here(world):
    """D8: an agent acts only in its own run's workspace. A run of B (or the deployment's run, no claim) calling with
    A's header is refused the create before anything is written, and gets the one 404 on A's project, although the
    person it acts for is A's editor and on that project."""
    import projects

    before = _rows(world.table)
    for claims in (_agent(WS_B), _agent(None), _agent('')):
        status, answer = _create(world, claims)
        assert (status, answer['error']) == (403, projects.AGENT_CREATE_REFUSED), claims
        assert world('GET', f'/projects/{P_A}', claims, ws=WS_A)[0] == 404, claims
    assert _rows(world.table) == before
    assert world('GET', f'/projects/{P_A}', _agent(WS_A), ws=WS_A)[0] == 200


def _works(sub: str, mode: str) -> None:
    """``sub``'s way of working, in the table the route's gate reads it from."""
    table = get_aggregates_table()
    assert table is not None
    table.put_item(Item={**ai_mode.ai_mode_key(sub), 'mode': mode})


@pytest.mark.usefixtures('real_ai_modes')
def test_an_agent_in_the_workspace_writes_a_prfaq_only_for_people_working_ai_driven(world):
    """The way of working holds in a workspace as in the deployment (tenet 3): the agent's PR/FAQ on its new project is
    refused unless both its owner (Ed) and the project's owner (Fay) work AI-driven. Without the fix the agent got the
    gate's 404 here, never this rule."""
    status, answer = _create(world, _agent(WS_A, **{project_access.AGENT_OWNER_CLAIM: 'sub-fay'}))
    assert status == 200, answer
    project_id = answer['project']['project_id']
    before = _rows(world.table)
    for sub in ('sub-fay', ED['sub']):
        _works(sub, ai_mode.MODE_AI_ASSISTED)
        status, refusal = world('POST', f'/projects/{project_id}/document', _agent(WS_A), ws=WS_A,
                                body={'doc_type': 'prfaq', 'title': 'Login fixes'})
        assert status == 403, refusal
        assert refusal['error'].startswith(ai_writing.AUTONOMOUS_REFUSAL_PREFIX), refusal
        _works(sub, ai_mode.MODE_AI_DRIVEN)
    assert _rows(world.table) == before
