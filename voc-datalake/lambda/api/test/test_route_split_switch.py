"""The route split, slice B (7.567.00): the projects' switch on after the move (a mark row and no freeze;
shared/deployment_freeze.py ``deployment_moved``), each reader before and after it and with a mark that cannot be read:

* ``GET /me/workspaces/current``'s ``deployment_shared`` (api/workspaces_handler.py): with the switch on, default no
  longer shares the deployment's stores once moved, as the shared stores' refusal lets default through
  (shared/project_request_scope.py ``refuse_deployment_write_in_workspace``): one rule, ``is_moved_default``, default
  being the workspace slugged ``default`` that the mark names (one that took the slug before 7.110.00 is not, the
  switch on or off); both read one rule, ``shared_refused``; a move that cannot be told reads as not moved; the move
  is read for a workspace slugged ``default`` only;
* the shared stores' refusal's sentences: once moved they point to default, not outside a workspace (which answers
  the move's 409 then), the codes unchanged; where default is a dead end (a workspace slugged ``default``, a
  malformed mark) they ask an administrator, and a malformed mark is logged and counted;
* the projects seam's backstop with the switch on (a governed write that resolved to no workspace): after the move the
  409 ``workspace_required``, not ``moved_into_default``'s "once projects are switched on".
"""
from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import patch

import pytest
import test_workspaces_handler as workspaces_tests
from botocore.exceptions import ClientError
from test_workspaces_handler import ANA, DEFAULT_WS, OTHER_WS, _get

import workspaces_handler
from shared import deployment_freeze, project_request_scope
from shared.deployment_freeze import (
    MOVED_INTO_DEFAULT_CODE,
    PROJECTS_MOVED_MESSAGE,
    WORKSPACE_REQUIRED_CODE,
    WORKSPACE_REQUIRED_MESSAGE,
    MovedIntoDefault,
    WorkspaceRequired,
)
from shared.exceptions import ValidationError
from shared.migration_mark import MalformedMark
from shared.project_request_scope import (
    DEPLOYMENT,
    SHARED_IN_EVERY_WORKSPACE,
    SHARED_IN_EVERY_WORKSPACE_CODE,
    SHARED_IN_EVERY_WORKSPACE_MOVED,
    SHARED_MOVED_ASK_ADMINISTRATOR,
    SHARED_UNTIL_SWITCHED,
    SHARED_UNTIL_SWITCHED_CODE,
    SHARED_UNTIL_SWITCHED_MOVED,
    is_moved_default,
    project_scope,
    refuse_deployment_write_in_workspace,
    shared_refused,
)
from shared.test import freeze_fixtures
from shared.workspace import WorkspaceContext

freeze = freeze_fixtures.freeze
table = workspaces_tests.table   # the workspaces API's moto table, taken by name
with_default = workspaces_tests.with_default
#: The workspace the mark names: default's (test_workspaces_handler.py's ``with_default``).
MARKED = DEFAULT_WS
#: Another workspace a request names.
WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9'
UNREADABLE = ClientError({'Error': {'Code': 'ProvisionedThroughputExceededException'}}, 'GetItem')
MALFORMED = MalformedMark()
MOVE_IDS = ['moved', 'not-moved', 'unreadable']


def _current(table, lambda_context, ws: str, *, resolve: bool) -> bool:
    with patch.object(project_request_scope, 'RESOLVE', resolve):
        status, body = _get(table, lambda_context, '/me/workspaces/current', ANA, {'x-workspace-id': ws})
    assert status == 200, body
    return body['workspace']['deployment_shared']


@pytest.mark.parametrize(('mark', 'shared'), [(MARKED, False), (None, True), (UNREADABLE, True)], ids=MOVE_IDS)
def test_with_the_switch_on_default_stops_sharing_once_moved(with_default, lambda_context, freeze, mark, shared):
    freeze(False, mark=mark)
    assert _current(with_default, lambda_context, DEFAULT_WS, resolve=True) is shared


@pytest.mark.parametrize('mark', [MARKED, None], ids=['moved', 'not-moved'])
def test_another_workspace_shares_either_way_and_the_move_is_not_read(with_default, lambda_context, freeze, mark):
    reads = freeze(False, mark=mark)
    assert _current(with_default, lambda_context, OTHER_WS, resolve=True) is True
    assert reads.count == 0


@pytest.mark.parametrize('mark', [MARKED, None, UNREADABLE], ids=MOVE_IDS)
def test_with_the_switch_off_default_shares_nothing_before_or_after_the_move(with_default, lambda_context, freeze,
                                                                             mark):
    """The real default (the mark's workspace): no note before the move, after it, or when it cannot be told."""
    freeze(False, mark=mark)
    assert _current(with_default, lambda_context, DEFAULT_WS, resolve=False) is False


def _context(slug: str, ws: str) -> WorkspaceContext:
    return WorkspaceContext(ws=ws, role='editor', name='Default' if slug == 'default' else 'Acme', slug=slug,
                            platform_admin=False)


def _resolved(slug: str, ws: str = WS):
    return patch.object(project_request_scope, 'request_workspace', return_value=SimpleNamespace(slug=slug, ws=ws))


@pytest.mark.parametrize(('mark', 'resolve'), [(MARKED, True), (MARKED, False), (None, True), (None, False)],
                         ids=['moved-switch-on', 'moved-switch-off', 'not-moved', 'not-moved-switch-off'])
def test_a_workspace_that_took_the_slug_default_is_not_the_moved_default(freeze, mark, resolve):
    """Slugged ``default`` before 7.110.00 reserved it, but not the workspace the mark names: after the move its write
    to the shared stores is refused, and its banner shows, as for any other workspace, the switch on or off (with the
    switch off before the move it reads as default, as before). Once moved its refusal asks an administrator:
    "in the default workspace" would send it to itself."""
    freeze(False, mark=mark)
    squatter = _context('default', WS)
    refused = resolve or mark is MARKED
    with patch.object(project_request_scope, 'RESOLVE', resolve), _resolved('default', WS):
        if refused:
            with pytest.raises(ValidationError) as raised:
                refuse_deployment_write_in_workspace({'headers': {'X-Workspace-Id': WS}})
            sentence = SHARED_MOVED_ASK_ADMINISTRATOR if mark else SHARED_IN_EVERY_WORKSPACE
            code = SHARED_IN_EVERY_WORKSPACE_CODE if resolve else SHARED_UNTIL_SWITCHED_CODE
            assert (str(raised.value), raised.value.code) == (sentence, code)
        else:
            assert refuse_deployment_write_in_workspace({'headers': {'X-Workspace-Id': WS}}) is None
        assert workspaces_handler.deployment_shared(squatter) is refused


#: (slug, id) of the workspaces the one rule is read for: another, the real default (the mark's), one that took the
#: slug before 7.110.00.
WORKSPACES = [('acme', WS), ('default', DEFAULT_WS), ('default', WS)]
#: Whether each is refused (and shows the banner), by the switch and the mark: (resolve, mark) -> per WORKSPACES.
REFUSED = {
    (True, MARKED): (True, False, True), (True, None): (True, True, True), (True, UNREADABLE): (True, True, True),
    (True, MALFORMED): (True, True, True),
    (False, MARKED): (True, False, True), (False, None): (True, False, False), (False, UNREADABLE): (True, False, False),
    (False, MALFORMED): (True, True, True),
}


@pytest.mark.parametrize('resolve', [True, False], ids=['switch-on', 'switch-off'])
@pytest.mark.parametrize('mark', [MARKED, None, UNREADABLE, MALFORMED], ids=[*MOVE_IDS, 'malformed'])
def test_the_banner_and_the_refusal_are_one_rule(freeze, resolve, mark):
    """``deployment_shared`` and the shared stores' refusal both read ``shared_refused``: for each workspace, switch
    and move they answer the same, and that answer is the rule's."""
    for (slug, ws), expected in zip(WORKSPACES, REFUSED[resolve, mark], strict=True):
        freeze(False, mark=mark)
        context = _context(slug, ws)
        with patch.object(project_request_scope, 'RESOLVE', resolve), _resolved(slug, ws):
            try:
                refuse_deployment_write_in_workspace({'headers': {'X-Workspace-Id': ws}})
                refused: bool | str = False
            except ValidationError:
                refused = True
            except deployment_freeze.DeploymentMoving:
                refused = 'retry'
            shown = workspaces_handler.deployment_shared(context)
            rule = shared_refused(context, deployment_freeze.move_state())
        # where the rule lets a write through but cannot tell the move, the write is the retryable 503 instead
        # (fail closed), the banner still the rule's
        written = 'retry' if mark is UNREADABLE and not expected else expected
        assert (refused, shown, rule) == (written, expected, expected), (slug, ws)


@pytest.mark.parametrize('cannot_tell', ['mark', 'freeze'])
@pytest.mark.parametrize(('slug', 'ws'), WORKSPACES[1:], ids=['default', 'took-the-slug'])
def test_with_the_switch_off_a_move_that_cannot_be_told_refuses_a_default_shared_write_503(freeze, slug, ws,
                                                                                           cannot_tell):
    """With the switch off a workspace slugged ``default`` goes on unless moved (the squatter) or under a malformed
    mark: a move that cannot be told (the mark, or the freeze row, unreadable) may be either, so its write to the
    shared stores is the retryable 503, logged and counted as a write, never let through; its banner says nothing."""
    if cannot_tell == 'mark':
        freeze(False, mark=UNREADABLE)
    else:
        freeze(UNREADABLE)
    with patch.object(project_request_scope, 'RESOLVE', False), _resolved(slug, ws), \
            patch.object(deployment_freeze, '_logged') as logged, pytest.raises(deployment_freeze.DeploymentMoving):
        refuse_deployment_write_in_workspace({'headers': {'X-Workspace-Id': ws}})
    logged.assert_called_once()
    assert (logged.call_args.kwargs['metric'], logged.call_args.kwargs['reason']) == (
        'DeploymentFreezeUnreadable', 'write')
    assert workspaces_handler.deployment_shared(_context(slug, ws)) is False


@pytest.mark.parametrize('resolve', [True, False], ids=['switch-on', 'switch-off'])
def test_with_a_malformed_mark_and_a_log_that_raises_default_is_still_refused(freeze, resolve):
    """The malformed mark's log (the cache's) raising: the answer stands (moved to no workspace), so default's write
    to the shared stores is refused as under any malformed mark, the switch on or off, never let through on an
    unknown answer."""
    freeze(False, mark=MALFORMED)
    with patch.object(project_request_scope, 'RESOLVE', resolve), _resolved('default', DEFAULT_WS), \
            patch.object(deployment_freeze, '_logged', side_effect=RuntimeError('the metrics are broken')), \
            pytest.raises(ValidationError) as raised:
        refuse_deployment_write_in_workspace({'headers': {'X-Workspace-Id': DEFAULT_WS}})
    assert str(raised.value) == SHARED_MOVED_ASK_ADMINISTRATOR


@pytest.mark.parametrize('resolve', [True, False], ids=['switch-on', 'switch-off'])
@pytest.mark.parametrize(('slug', 'ws'), WORKSPACES, ids=['another', 'default', 'took-the-slug'])
def test_with_a_malformed_mark_the_refusal_asks_an_administrator_and_is_logged(freeze, resolve, slug, ws):
    """A malformed mark names no workspace, so default is refused too: no refusal points to default (a dead end), each
    asks an administrator, the code the switch's; and the malformed mark is logged and counted, so the operator
    knows."""
    freeze(False, mark=MALFORMED)
    with patch.object(project_request_scope, 'RESOLVE', resolve), _resolved(slug, ws), \
            patch.object(deployment_freeze, '_logged') as logged, pytest.raises(ValidationError) as raised:
        refuse_deployment_write_in_workspace({'headers': {'X-Workspace-Id': ws}})
    code = SHARED_IN_EVERY_WORKSPACE_CODE if resolve else SHARED_UNTIL_SWITCHED_CODE
    assert (str(raised.value), raised.value.code) == (SHARED_MOVED_ASK_ADMINISTRATOR, code)
    assert 'do this in the default workspace' not in str(raised.value)
    logged.assert_called_once()
    assert logged.call_args.kwargs == {'metric': 'DeploymentFreezeUnreadable', 'error_type': 'MalformedMark'}


@pytest.mark.parametrize(('state', 'moved'), [
    (deployment_freeze.FreezeState(frozen=False, marked=DEFAULT_WS, moved=True), True),
    (deployment_freeze.FreezeState(frozen=False, marked=None, moved=True), False),   # a malformed mark: no id
    (deployment_freeze.FreezeState(frozen=False, marked=WS, moved=True), False),     # the mark names another
    (deployment_freeze.FreezeState(frozen=False, moved=False), False),
    (deployment_freeze.FreezeState(frozen=False, moved=None), False),
    (deployment_freeze.FreezeState(frozen=True, marked=DEFAULT_WS, guarded=DEFAULT_WS), False),
    (None, False),   # the freeze could not be read
], ids=['moved', 'malformed', 'another', 'not-moved', 'unreadable-mark', 'frozen', 'unreadable'])
def test_default_is_moved_only_by_the_marks_own_workspace(state, moved):
    default = _context('default', DEFAULT_WS)
    assert is_moved_default(default, state) is moved
    # a workspace of another slug never is, whatever the mark names
    assert is_moved_default(_context('acme', DEFAULT_WS), state) is False


def _refusal(slug: str) -> ValidationError:
    with _resolved(slug), pytest.raises(ValidationError) as raised:
        refuse_deployment_write_in_workspace({'headers': {'X-Workspace-Id': WS}})
    return raised.value


@pytest.mark.parametrize(('resolve', 'mark', 'sentence', 'code'), [
    (True, MARKED, SHARED_IN_EVERY_WORKSPACE_MOVED, SHARED_IN_EVERY_WORKSPACE_CODE),
    (True, None, SHARED_IN_EVERY_WORKSPACE, SHARED_IN_EVERY_WORKSPACE_CODE),
    (True, UNREADABLE, SHARED_IN_EVERY_WORKSPACE, SHARED_IN_EVERY_WORKSPACE_CODE),
    (False, MARKED, SHARED_UNTIL_SWITCHED_MOVED, SHARED_UNTIL_SWITCHED_CODE),
    (False, None, SHARED_UNTIL_SWITCHED, SHARED_UNTIL_SWITCHED_CODE),
    (False, UNREADABLE, SHARED_UNTIL_SWITCHED, SHARED_UNTIL_SWITCHED_CODE),
], ids=['on-moved', 'on-not-moved', 'on-unreadable', 'off-moved', 'off-not-moved', 'off-unreadable'])
def test_once_moved_another_workspaces_refusal_points_to_default(freeze, resolve, mark, sentence, code):
    freeze(False, mark=mark)
    with patch.object(project_request_scope, 'RESOLVE', resolve):
        refused = _refusal('acme')
    assert (str(refused), refused.code) == (sentence, code)
    # once moved it never sends the person outside a workspace (where the move's 409 answers), and before the move
    # it does; what is shared reads the same either way
    assert ('outside a workspace' in str(refused)) is (mark is not MARKED)
    assert ('in the default workspace' in str(refused)) is (resolve is False or mark is MARKED)


@pytest.mark.parametrize('resolve', [True, False], ids=['switch-on', 'switch-off'])
def test_the_refusals_sentence_reads_the_move_only_when_refusing(freeze, resolve):
    reads = freeze(False, mark=MARKED)
    with patch.object(project_request_scope, 'RESOLVE', resolve), _resolved('acme'), pytest.raises(ValidationError):
        refuse_deployment_write_in_workspace({'headers': {'X-Workspace-Id': WS}})
    assert reads.count == 1


def _seam_scope(resolve: bool) -> object:
    """A governed write that named a workspace (the middleware's mark) reaching the seam with no workspace resolved:
    with the switch off, always the deployment's; with it on, a backstop (the resolver answers none). Its scope, or
    the seam's refusal raised."""
    with patch.object(project_request_scope, 'RESOLVE', resolve), \
            patch.object(project_request_scope, 'request_workspace', return_value=None), \
            deployment_freeze.deployment_write_pending():
        return project_scope({'headers': {'X-Workspace-Id': WS}}, fresh=True)


@pytest.mark.parametrize(('resolve', 'refusal', 'code', 'message'), [
    (True, WorkspaceRequired, WORKSPACE_REQUIRED_CODE, WORKSPACE_REQUIRED_MESSAGE),
    (False, MovedIntoDefault, MOVED_INTO_DEFAULT_CODE, PROJECTS_MOVED_MESSAGE),
], ids=['switch-on', 'switch-off'])
def test_after_the_move_the_seams_refusal_says_what_helps(freeze, resolve, refusal, code, message):
    freeze(False, mark=MARKED)
    with pytest.raises(refusal) as raised:
        _seam_scope(resolve)
    assert (raised.value.code, raised.value.message) == (code, message)


@pytest.mark.parametrize('resolve', [True, False], ids=['switch-on', 'switch-off'])
def test_before_the_move_the_seams_backstop_lets_the_write_through(freeze, resolve):
    """Before the move (no freeze, no mark) the write goes on in the deployment's scope, the switch on or off: a
    refusal is this test's failure, said here, never a crash before its assert."""
    freeze(False, mark=None)
    try:
        scope = _seam_scope(resolve)
    except (WorkspaceRequired, MovedIntoDefault, deployment_freeze.DeploymentMoving) as refused:
        pytest.fail(f'the seam refused a write before the move: {refused.code}')
    else:
        assert scope == DEPLOYMENT


def test_with_the_switch_on_a_mark_that_cannot_be_read_is_the_retryable_503(freeze):
    freeze(False, mark=UNREADABLE)
    with pytest.raises(deployment_freeze.DeploymentMoving):
        _seam_scope(True)
