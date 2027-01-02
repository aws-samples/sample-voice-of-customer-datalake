"""shared/mcp_workspace_pin.py ``require_pin``: an MCP credential's project pin is checked in the credential's own
workspace, and a pin of a project that lives elsewhere is refused (3h-S9; docs/multi-workspace.md, the maintainers'
3h decision 4, refined).

A token or an OAuth grant made inside workspace A acts in A, so its pin must be a project of A that its maker can view.
A pin of a project that lives in workspace B, or in the deployment, is refused by name (``PIN_ELSEWHERE``) only when its
maker can view that project where it lives; otherwise it gets the gate's one 404, the same as a missing project, so no
one learns a project exists elsewhere. A credential made outside any workspace is checked in the deployment, as before.
"""
from __future__ import annotations

import json
from collections.abc import Iterator
from pathlib import Path
from typing import Any
from unittest.mock import MagicMock

import pytest
from botocore.exceptions import ClientError, EndpointConnectionError
from moto import mock_aws

from shared import mcp_workspace_pin as pin
from shared import project_request_scope
from shared.exceptions import AuthorizationError, NotFoundError, ServiceError, ValidationError
from shared.project_access import Caller
from shared.project_keys import project_pk
from shared.test.moto_tables import create_pk_sk_table
from shared.workspace import WorkspaceContext
from shared.workspace_ids import WORKSPACE_FIELD
from shared.ws_repo import PROJECT_CLAIM_PREFIX, PROJECT_CLAIM_SORT_KEY, WorkspaceScope

A = WorkspaceScope('ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8')
B = WorkspaceScope('ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9')
IN_A = 'proj_20261127090000_0000000a'
PRIVATE_IN_A = 'proj_20261127090000_000000aa'
IN_B = 'proj_20261127090000_0000000b'
PRIVATE_IN_B = 'proj_20261127090000_000000bb'
DEPLOYMENT = 'proj_20261127090000_000000dd'
PRIVATE_DEPLOYMENT = 'proj_20261127090000_00000ddd'
MISSING = 'proj_20261127090000_ffffffff'
MAKER = 'sub-maker'
OWNER = 'sub-owner'


def _meta(project_id: str, scope: WorkspaceScope | None, visibility: str = 'public') -> dict:
    return {'pk': project_pk(project_id, workspace=scope), 'sk': 'META', 'status': 'active', 'visibility': visibility,
            'owner_sub': OWNER, 'members': {}}


def _claim(project_id: str, scope: WorkspaceScope) -> dict:
    return {'pk': f'{PROJECT_CLAIM_PREFIX}{project_id}', 'sk': PROJECT_CLAIM_SORT_KEY, WORKSPACE_FIELD: scope.ws}


def _context(scope: WorkspaceScope, role: str = 'editor', sub: str = MAKER) -> WorkspaceContext:
    return WorkspaceContext(ws=scope.ws, role=role, name='Team', slug='team', platform_admin=False, sub=sub)


@pytest.fixture(autouse=True)
def flipped(monkeypatch) -> None:
    """The rule takes effect with the flip (``project_request_scope.RESOLVE``): these cases prove it ready, as the
    seam's own suites do; the ones before the flip turn it off again."""
    monkeypatch.setattr(project_request_scope, 'RESOLVE', True)


@pytest.fixture
def table() -> Iterator[MagicMock]:
    with mock_aws():
        projects = create_pk_sk_table('voc-projects-pin-test')
        for item in (_meta(IN_A, A), _meta(IN_B, B), _meta(PRIVATE_IN_B, B, 'private'), _claim(IN_A, A),
                     _claim(IN_B, B), _claim(PRIVATE_IN_B, B), _meta(DEPLOYMENT, None),
                     _meta(PRIVATE_DEPLOYMENT, None, 'private')):
            projects.put_item(Item=item)
        yield MagicMock(wraps=projects)


def _member_of(monkeypatch, scope: WorkspaceScope | None) -> list[tuple[str, str]]:
    """The maker is an editor of ``scope`` alone (None: of no workspace), as ``current_context`` answers; the asks are
    recorded."""
    asked: list[tuple[str, str]] = []

    def current(ws: str, sub: str) -> WorkspaceContext | None:
        asked.append((ws, sub))
        return _context(scope, sub=sub) if scope is not None and ws == scope.ws else None

    monkeypatch.setattr(pin, 'current_context', current)
    return asked


@pytest.fixture
def member_of_b(monkeypatch) -> list[tuple[str, str]]:
    """The maker is an editor of B (``current_context`` answers it); the asks are recorded."""
    return _member_of(monkeypatch, B)


@pytest.fixture
def member_of_none(monkeypatch) -> list[tuple[str, str]]:
    return _member_of(monkeypatch, None)


FAILED = 'Failed to create the token'


def _pin(table: Any, project_id: object, context: WorkspaceContext | None) -> str | None:
    """``require_pin`` for the maker, the route's public error ``FAILED``."""
    return pin.require_pin(table, project_id, Caller(subject=MAKER), context, public_error=FAILED)


def _refusal(table: Any, project_id: str, context: WorkspaceContext | None) -> tuple[type, str]:
    """The refusal ``require_pin`` raises, as (type, message)."""
    try:
        _pin(table, project_id, context)
    except (NotFoundError, ValidationError, AuthorizationError) as error:
        return type(error), str(error)
    return type(None), 'no refusal'


# ── In its own workspace ─────────────────────────────────────────────────────

def test_a_pin_in_its_own_workspace_is_checked_there(table, member_of_none):
    assert _pin(table, IN_A, _context(A)) == IN_A
    # The workspace's META, never the deployment's; no claim read and nobody else's membership asked.
    keys = [call.kwargs['Key']['pk'] for call in table.get_item.call_args_list]
    assert keys == [project_pk(IN_A, workspace=A)]
    assert member_of_none == []


def test_a_project_of_its_own_workspace_the_maker_cannot_view_is_the_one_404_asking_no_one_else(table, member_of_b):
    table.put_item(Item={**_meta(PRIVATE_IN_A, A, 'private')})
    table.put_item(Item=_claim(PRIVATE_IN_A, A))
    assert _refusal(table, PRIVATE_IN_A, _context(A)) == (NotFoundError, 'Project not found')
    # It lives here: no other workspace's membership is read, and no second look at the gate.
    assert member_of_b == []
    assert [call.kwargs['Key']['pk'] for call in table.get_item.call_args_list] == [
        project_pk(PRIVATE_IN_A, workspace=A), f'{PROJECT_CLAIM_PREFIX}{PRIVATE_IN_A}']


@pytest.mark.usefixtures('member_of_none')
def test_no_pin_is_no_pin_in_a_workspace_too(table):
    assert _pin(table, None, _context(A)) is None
    assert _pin(table, '', _context(A)) is None


# ── A project that lives elsewhere ───────────────────────────────────────────

def test_a_pin_of_another_workspace_the_maker_can_view_there_is_refused_by_name(table, member_of_b):
    refusal = _refusal(table, IN_B, _context(A))
    assert refusal == (ValidationError, pin.PIN_ELSEWHERE)
    # Never the other workspace's id or name: the maker is told only that it is elsewhere.
    assert B.ws not in refusal[1]
    assert 'Team' not in refusal[1]
    assert member_of_b == [(B.ws, MAKER)]


def test_a_pin_of_another_workspace_the_maker_is_not_a_member_of_is_a_missing_project(table, member_of_none):
    assert _refusal(table, IN_B, _context(A)) == _refusal(table, MISSING, _context(A)) == (
        NotFoundError, 'Project not found')
    assert member_of_none == [(B.ws, MAKER)]


@pytest.mark.usefixtures('member_of_b')
def test_a_member_of_the_other_workspace_who_cannot_view_the_project_gets_the_one_404(table):
    # B's private project: the maker is an editor of B but not one of the project's people.
    assert _refusal(table, PRIVATE_IN_B, _context(A)) == (NotFoundError, 'Project not found')


def test_a_pin_of_a_deployment_project_the_maker_can_view_is_refused_by_name(table, member_of_none):
    assert _refusal(table, DEPLOYMENT, _context(A)) == (ValidationError, pin.PIN_ELSEWHERE)
    assert member_of_none == []


@pytest.mark.usefixtures('member_of_none')
def test_a_pin_of_a_deployment_project_the_maker_cannot_view_is_a_missing_project(table):
    assert _refusal(table, PRIVATE_DEPLOYMENT, _context(A)) == (NotFoundError, 'Project not found')


def test_a_missing_project_stays_the_one_404(table, member_of_b):
    assert _refusal(table, MISSING, _context(A)) == (NotFoundError, 'Project not found')
    assert member_of_b == []


@pytest.mark.usefixtures('member_of_b')
def test_a_claim_naming_no_workspace_reads_as_the_one_404(table):
    table.put_item(Item={'pk': f'{PROJECT_CLAIM_PREFIX}{MISSING}', 'sk': PROJECT_CLAIM_SORT_KEY, WORKSPACE_FIELD: ''})
    assert _refusal(table, MISSING, _context(A)) == (NotFoundError, 'Project not found')


_FAULT = ClientError({'Error': {'Code': 'ProvisionedThroughputExceededException', 'Message': 'slow down'}}, 'GetItem')


@pytest.mark.parametrize('read', ['project_claim', 'current_context'])
def test_a_failed_read_of_where_a_project_lives_is_the_routes_own_error(table, monkeypatch, read):
    """A fault on the elsewhere check's reads (the claim, the other workspace's membership) is the route's public
    error, as ``pinned_context`` answers its own; never a raw AWS error, and never a 404 or the named refusal."""
    for fault in (_FAULT, EndpointConnectionError(endpoint_url='https://dynamodb.invalid')):
        def failing(*_args: object, fault: Exception = fault) -> None:
            raise fault
        monkeypatch.setattr(pin, read, failing)
        with pytest.raises(ServiceError) as raised:
            _pin(table, IN_B, _context(A))
        assert (str(raised.value), raised.value.__cause__) == (FAILED, fault)


@pytest.mark.parametrize('flip', [True, False], ids=['flipped', 'before-the-flip'])
@pytest.mark.parametrize('context', [_context(A), None], ids=['in-a-workspace', 'deployment'])
def test_a_failed_read_of_the_pinned_project_fails_closed(monkeypatch, flip, context):
    """The gate's own read (the project's META) failing, a ClientError or a BotoCoreError, in every branch: the gate's
    own retry error (shared/gate_reads.py), never the pin's 404 or the named refusal, and never the raw AWS error."""
    monkeypatch.setattr(project_request_scope, 'RESOLVE', flip)
    for fault in (_FAULT, EndpointConnectionError(endpoint_url='https://dynamodb.invalid')):
        table = MagicMock()
        table.get_item.side_effect = fault
        with pytest.raises(ServiceError) as raised:
            _pin(table, DEPLOYMENT, context)
        assert (str(raised.value), raised.value.__cause__) == ('Could not verify project access. Please retry.', fault)


# ── Before the flip (3h-S12): every project is the deployment's ─────────────

def test_before_the_flip_a_workspace_credential_pins_a_deployment_project_as_before(table, monkeypatch,
                                                                                  member_of_b):
    """Until ``RESOLVE`` turns on, no workspace project exists and the picker lists the deployment's: a pin made inside
    a workspace is checked in the deployment, as before 3h-S9, never refused as elsewhere."""
    monkeypatch.setattr(project_request_scope, 'RESOLVE', False)
    assert _pin(table, DEPLOYMENT, _context(A)) == DEPLOYMENT
    # The deployment's META only: no claim read, nobody else's membership asked.
    keys = [call.kwargs['Key']['pk'] for call in table.get_item.call_args_list]
    assert keys == [project_pk(DEPLOYMENT, workspace=None)]
    assert member_of_b == []


@pytest.mark.usefixtures('member_of_b')
def test_before_the_flip_a_pin_the_maker_cannot_view_is_the_pins_404(table, monkeypatch):
    monkeypatch.setattr(project_request_scope, 'RESOLVE', False)
    assert _refusal(table, PRIVATE_DEPLOYMENT, _context(A)) == _refusal(table, MISSING, _context(A)) == (
        NotFoundError, 'Project not found')
    with pytest.raises(NotFoundError) as raised:
        _pin(table, MISSING, _context(A))
    assert raised.value.code == pin.PIN_NOT_FOUND_CODE


# ── A credential made outside any workspace ──────────────────────────────────

def test_a_deployment_credential_is_checked_in_the_deployment_as_before(table, member_of_b):
    assert _pin(table, DEPLOYMENT, None) == DEPLOYMENT
    assert _refusal(table, IN_B, None) == (NotFoundError, 'Project not found')
    # Unchanged: one META read of the deployment's, no claim, nobody's membership.
    keys = [call.kwargs['Key']['pk'] for call in table.get_item.call_args_list]
    assert keys == [project_pk(DEPLOYMENT, workspace=None), project_pk(IN_B, workspace=None)]
    assert member_of_b == []


@pytest.mark.usefixtures('member_of_b')
def test_a_malformed_pin_is_refused_before_any_read(table):
    assert _refusal(table, 'not a project', _context(A))[0] is ValidationError
    assert table.get_item.call_count == 0


# ── The outcomes the dev mock copies (lambda/shared/test/fixtures/mcp-pin-outcomes.json) ──────────────────────────

OUTCOMES = json.loads((Path(__file__).parent / 'fixtures' / 'mcp-pin-outcomes.json').read_text(encoding='utf-8'))
PIN_OF = {'own': IN_A, 'other': IN_B, 'deployment': DEPLOYMENT, 'missing': MISSING}


@pytest.mark.usefixtures('member_of_b')
@pytest.mark.parametrize('outcome', OUTCOMES['outcomes'], ids=lambda outcome: outcome['pin'])
def test_the_outcomes_the_mock_copies_are_require_pins(table, outcome):
    """The table frontend/scripts/mock-connect-pin.test.mjs holds the mock to: status, code and message, from the
    server's own decision (an ApiError's status and ``code``; the message the constant names)."""
    project_id = PIN_OF[outcome['pin']]
    if outcome['status'] == 200:
        expected = (200, None, project_id)
    else:
        message = getattr(pin, outcome['error_constant']) if 'error_constant' in outcome else outcome['error']
        expected = (outcome['status'], outcome.get('code'), message)
    assert _answer(table, project_id) == expected


def _answer(table, project_id):
    """``require_pin``'s answer as (status, code, the pinned project or the message) for a credential made in A."""
    try:
        pinned = _pin(table, project_id, _context(A))
    except (NotFoundError, ValidationError) as error:
        return error.status_code, error.code, str(error)
    return 200, None, pinned
