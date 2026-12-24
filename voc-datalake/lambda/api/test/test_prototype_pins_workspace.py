"""A prototype's pins in a workspace, behind the seam (docs/multi-workspace.md, "3h, the switch"; 3h-S7, part 1).

The pin routes (the list, the series' feedback, a reply, resolve and reopen, and the two batch moves) take the
request's scope from shared/project_request_scope.py ``project_scope``: the prototype's row is read in the
workspace's project partition and its pins in the workspace's own pin partition in voc-aggregates
(``WS#{ws}#PINS#{form_id}``, shared/prototype_pins.py ``pins_pk``), never the deployment's. Until the flip (3h-S12)
``RESOLVE`` is off, so ``X-Workspace-Id`` is ignored and every pin is the deployment's, exactly as before (pinned
below). These cases turn ``RESOLVE`` on, in moto, with two workspaces, A and B, each with a project holding a
prototype of the same id and a pin of the same id, and the deployment's project beside them with the same.
"""
from __future__ import annotations

from contextlib import ExitStack
from dataclasses import dataclass
from typing import Any, Final
from unittest.mock import patch

import pytest
from moto_helpers import pk_sk_table
from test_board_routes_workspace import BoardWorld
from test_decision_routes_workspace import OTTO, WS_NONE
from test_decision_routes_workspace import world as decision_world
from test_project_routes_workspace import BEA, ED, NOW, P_A, P_B, P_DEP, UNKNOWN, VI, WS_A, WS_B, World
from test_project_routes_workspace import DEPLOYMENT_ADMIN as DAN
from test_project_routes_workspace import world as core_world

import projects_handler
from shared import prototype_pins

#: test_project_routes_workspace.py's world (the seam on), under the name test_decision_routes_workspace.py's builds on,
#: and that one (Otto on A's project's members map) under the name this file's own ``world`` builds on.
seam_world = core_world
decisions = decision_world

#: The one prototype id every scope's project holds, and its pin form (a pure function of the id).
DOC: Final = 'proto1'
FORM: Final = prototype_pins.pin_form_id(DOC)
#: The one pin id every scope's pin form holds.
PIN: Final = 'pin_20261127090000000000abc123'

#: Each scope's project partition and pin partition.
SCOPES: Final = {
    'A': (f'WS#{WS_A}#PROJECT#{P_A}', f'WS#{WS_A}#PINS#{FORM}'),
    'B': (f'WS#{WS_B}#PROJECT#{P_B}', f'WS#{WS_B}#PINS#{FORM}'),
    'deployment': (f'PROJECT#{P_DEP}', f'PINS#{FORM}'),
}


@dataclass(frozen=True)
class PinWorld(BoardWorld):
    """The decisions' world (its ``call`` and projects table) and the moto voc-aggregates holding the pins."""

    def pin(self, scope: str) -> dict:
        return self.aggregates.get_item(Key={'pk': SCOPES[scope][1], 'sk': f'PIN#{PIN}'}, ConsistentRead=True)['Item']

    def all_rows(self) -> list[dict]:
        rows = [*self.world.table.scan(ConsistentRead=True)['Items'],
                *self.aggregates.scan(ConsistentRead=True)['Items']]
        return sorted(rows, key=lambda row: (row['pk'], row['sk']))


def _seed(projects: Any, aggregates: Any) -> None:
    for scope, (project_pk, pins_pk) in SCOPES.items():
        projects.put_item(Item={'pk': project_pk, 'sk': f'PROTOTYPE#{DOC}', 'document_id': DOC,
                                'document_type': 'prototype', 'title': f'{scope} checkout', 'created_at': NOW})
        aggregates.put_item(Item={'pk': pins_pk, 'sk': f'PIN#{PIN}', 'pin_id': PIN, 'form_id': FORM,
                                  'document_id': DOC, 'status': prototype_pins.STATUS_OPEN, 'flagged': False,
                                  'comment': f'{scope} pin', 'anchor': {'selector': '#pay', 'route': '/'},
                                  'replies': [], 'created_at': NOW, 'updated_at': NOW})


@pytest.fixture
def world(decisions: World, monkeypatch: pytest.MonkeyPatch) -> PinWorld:
    """The decisions' world (the two workspaces and the deployment project with the seam ON, Otto on A's project's
    members map), and here: a prototype ``proto1`` in each scope's project and a pin of the same id in each scope's
    pin partition of a moto voc-aggregates."""
    aggregates = pk_sk_table('aggregates')
    _seed(decisions.table, aggregates)
    monkeypatch.setattr(projects_handler, 'get_aggregates_table', lambda: aggregates)
    return PinWorld(decisions, aggregates)


_PROTO = '/projects/<project_id>/prototypes/<document_id>'

#: Each threaded pin route (projects_handler.PIN_ROUTES) by a short id: its method, template, the path after the
#: project and a body valid in A.
PIN_REQUESTS: Final[dict[str, tuple[str, str, str, dict | None]]] = {
    'list': ('GET', f'{_PROTO}/pins', f'/prototypes/{DOC}/pins', None),
    'feedback': ('GET', f'{_PROTO}/feedback', f'/prototypes/{DOC}/feedback', None),
    'reply': ('POST', f'{_PROTO}/pins/<pin_id>/replies', f'/prototypes/{DOC}/pins/{PIN}/replies',
              {'text': 'Thanks, we will look'}),
    'resolve': ('POST', f'{_PROTO}/pins/<pin_id>/resolve', f'/prototypes/{DOC}/pins/{PIN}/resolve', {}),
    'reopen': ('POST', f'{_PROTO}/pins/<pin_id>/reopen', f'/prototypes/{DOC}/pins/{PIN}/reopen', {}),
    'addressed': ('POST', f'{_PROTO}/pins/addressed', f'/prototypes/{DOC}/pins/addressed',
                  {'pin_ids': [PIN], 'revision_document_id': 'proto2'}),
    'resolve-addressed': ('POST', f'{_PROTO}/pins/resolve', f'/prototypes/{DOC}/pins/resolve', {'pin_ids': [PIN]}),
}


def _call(world: PinWorld, name: str, claims: dict, project_id: str, ws: str | None) -> tuple[int, Any]:
    method, _template, rest, body = PIN_REQUESTS[name]
    return world(method, f'/projects/{project_id}{rest}', claims, ws=ws, body=body)


def test_every_threaded_pin_route_has_its_isolation_case():
    routes = {(method, template) for method, template, _rest, _body in PIN_REQUESTS.values()}
    assert routes == projects_handler.PIN_ROUTES
    assert projects_handler.THREADED_FAMILIES['test_prototype_pins_workspace.py'] == projects_handler.PIN_ROUTES
    assert projects_handler.PIN_ROUTES <= projects_handler.THREADED_ROUTES
    assert projects_handler.PIN_ROUTES.isdisjoint(projects_handler.NOT_YET)


# ── Isolation: the one 404, before any read ──────────────────────────────────────────────────────────────────────

def _no_reads() -> ExitStack:
    """The gate's META read and the pins table answer a 500 instead (so a case expecting a 404 fails on either)."""
    refuse = AssertionError('read before the refusal')
    stack = ExitStack()
    stack.enter_context(patch.object(projects_handler.project_gate, 'read_gate_meta', side_effect=refuse))
    stack.enter_context(patch.object(projects_handler, 'get_aggregates_table', side_effect=refuse))
    return stack


def _assert_the_404_of_no_workspace_before_any_read(world: PinWorld, name: str, claims: dict, ws: str) -> None:
    before = world.all_rows()
    with _no_reads():
        refused = _call(world, name, claims, P_A, ws)
        nowhere = _call(world, name, claims, P_A, WS_NONE)
    assert refused == nowhere
    assert (refused[0], refused[1].get('error')) == (404, 'Workspace not found')
    assert world.all_rows() == before


@pytest.mark.parametrize('name', sorted(PIN_REQUESTS))
def test_another_workspaces_header_gets_the_404_of_no_workspace_before_any_read(world, name):
    """A's editor naming B (where they are no member)."""
    _assert_the_404_of_no_workspace_before_any_read(world, name, ED, WS_B)


@pytest.mark.parametrize('name', sorted(PIN_REQUESTS))
def test_a_non_member_gets_the_404_of_no_workspace_before_any_read(world, name):
    """Otto, on A's project's members map but in no workspace, naming A."""
    _assert_the_404_of_no_workspace_before_any_read(world, name, OTTO, WS_A)


@pytest.mark.parametrize('name', sorted(PIN_REQUESTS))
def test_another_workspaces_member_gets_a_missing_projects_404_for_a_pin(world, name):
    """B's admin, in B, addressing A's project: the 404 of a project id that exists nowhere, nothing changed."""
    before = world.all_rows()
    refused = _call(world, name, BEA, P_A, WS_B)
    unknown = _call(world, name, BEA, UNKNOWN, WS_B)
    assert refused == unknown
    assert refused[0] == 404
    assert world.all_rows() == before


@pytest.mark.parametrize('name', sorted(PIN_REQUESTS))
def test_the_deployments_admins_get_no_pin_in_a_workspace(world, name):
    """In the deployment's ``admins``, in no workspace: A's 404, as for a workspace that does not exist."""
    before = world.all_rows()
    status, answer = _call(world, name, DAN, P_A, WS_A)
    assert (status, answer.get('error')) == (404, 'Workspace not found')
    assert world.all_rows() == before


@pytest.mark.parametrize('name', sorted(PIN_REQUESTS))
def test_a_workspace_viewer_neither_reads_nor_moves_a_pin(world, name):
    """Vi is an editor on A's project's members map but A's viewer: the workspace's role caps it, and a pin needs
    EDIT even to read (it may quote what a tester typed): 403, nothing changed."""
    before = world.all_rows()
    assert _call(world, name, VI, P_A, WS_A)[0] == 403
    assert world.all_rows() == before


@pytest.mark.parametrize('name', sorted(PIN_REQUESTS))
def test_a_prototype_only_another_scope_holds_is_not_found_in_the_workspace(world, name):
    """A's project without ``proto1``: B's prototype of that id, and one the deployment holds under A's very project
    id, are not A's (404), and no pin of any scope moves."""
    world.world.table.delete_item(Key={'pk': SCOPES['A'][0], 'sk': f'PROTOTYPE#{DOC}'})
    world.world.table.put_item(Item={'pk': f'PROJECT#{P_A}', 'sk': f'PROTOTYPE#{DOC}', 'document_id': DOC,
                                     'document_type': 'prototype', 'title': 'deployment twin', 'created_at': NOW})
    before = world.all_rows()
    status, answer = _call(world, name, ED, P_A, WS_A)
    assert (status, answer.get('error')) == (404, 'Prototype not found')
    assert world.all_rows() == before


# ── In the workspace ─────────────────────────────────────────────────────────────────────────────────────────────

def _untouched_outside_a(world: PinWorld) -> None:
    for scope in ('B', 'deployment'):
        pin = world.pin(scope)
        assert (pin['status'], pin['replies'], pin['updated_at']) == (prototype_pins.STATUS_OPEN, [], NOW)


def test_a_members_pin_list_is_their_workspaces_pins_only(world):
    status, answer = _call(world, 'list', ED, P_A, WS_A)
    assert status == 200
    assert [(pin['pin_id'], pin['comment']) for pin in answer['pins']] == [(PIN, 'A pin')]


def test_a_members_feedback_groups_their_workspaces_pins_only(world):
    status, answer = _call(world, 'feedback', ED, P_A, WS_A)
    assert status == 200
    assert answer['pin_count'] == 1
    [group] = answer['groups']
    assert [pin['text'] for item in group['items'] for pin in item['pins']] == ['A pin']


def test_a_members_reply_lands_on_their_workspaces_pin_only(world):
    status, answer = _call(world, 'reply', ED, P_A, WS_A)
    assert status == 200
    assert [reply['text'] for reply in answer['pin']['replies']] == ['Thanks, we will look']
    assert [reply['text'] for reply in world.pin('A')['replies']] == ['Thanks, we will look']
    _untouched_outside_a(world)


def test_a_members_resolve_and_reopen_move_their_workspaces_pin_only(world):
    assert _call(world, 'resolve', ED, P_A, WS_A)[0] == 200
    assert world.pin('A')['status'] == prototype_pins.STATUS_RESOLVED
    _untouched_outside_a(world)
    assert _call(world, 'reopen', ED, P_A, WS_A)[0] == 200
    assert world.pin('A')['status'] == prototype_pins.STATUS_OPEN
    _untouched_outside_a(world)


def test_a_members_batch_moves_reach_their_workspaces_pin_only(world):
    assert world.pin('A').get('status') == prototype_pins.STATUS_OPEN  # what the moves start from
    status, answer = _call(world, 'addressed', ED, P_A, WS_A)
    assert (status, answer.get('changed'), answer.get('skipped')) == (200, [PIN], [])
    assert (world.pin('A')['status'], world.pin('A')['addressed_by']) == (prototype_pins.STATUS_ADDRESSED, 'proto2')
    _untouched_outside_a(world)
    status, answer = _call(world, 'resolve-addressed', ED, P_A, WS_A)
    assert (status, answer['changed']) == (200, [PIN])
    assert world.pin('A')['status'] == prototype_pins.STATUS_RESOLVED
    _untouched_outside_a(world)


def test_a_pin_only_another_scope_holds_cannot_be_moved_in_the_workspace(world):
    """A's pin partition without the pin: the deployment's and B's pins of that id are not A's (409, the answer of a
    pin that does not exist), and none of them moves."""
    world.aggregates.delete_item(Key={'pk': SCOPES['A'][1], 'sk': f'PIN#{PIN}'})
    before = world.all_rows()
    assert _call(world, 'resolve', ED, P_A, WS_A)[0] == 409
    assert _call(world, 'reply', ED, P_A, WS_A)[0] == 409
    assert _call(world, 'addressed', ED, P_A, WS_A)[1]['skipped'] == [PIN]
    assert world.all_rows() == before


# ── The seam off: production, unchanged ──────────────────────────────────────────────────────────────────────────

def test_with_the_seam_off_the_pins_are_the_deployments_whatever_the_header(world, monkeypatch):
    from shared import project_request_scope

    monkeypatch.setattr(project_request_scope, 'RESOLVE', False)
    status, listed = _call(world, 'list', DAN, P_DEP, WS_A)
    assert (status, [pin.get('comment') for pin in listed.get('pins', [])]) == (200, ['deployment pin'])
    assert _call(world, 'list', DAN, P_DEP, None) == (status, listed)
    assert _call(world, 'reply', DAN, P_DEP, WS_A)[0] == 200
    assert [reply['text'] for reply in world.pin('deployment')['replies']] == ['Thanks, we will look']
    assert _call(world, 'resolve', DAN, P_DEP, WS_A)[0] == 200
    assert world.pin('deployment')['status'] == prototype_pins.STATUS_RESOLVED
    for scope in ('A', 'B'):
        assert (world.pin(scope)['status'], world.pin(scope)['replies']) == (prototype_pins.STATUS_OPEN, [])
    # A's project is not reachable from the deployment's scope, header or not.
    assert _call(world, 'list', ED, P_A, WS_A)[0] == 404
