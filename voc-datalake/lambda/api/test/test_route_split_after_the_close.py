"""The route split after M3's close (slice A of (e4), 7.566.00; shared/deployment_freeze.py, docs/multi-workspace.md,
the cut-over's preconditions (e4)), against moto: M3's mark written and its close run through their own writers
(scripts/workspaces/migrate_cutover.py ``mark_writer``, ``closer``), so default is active, the freeze row gone and the
mark kept; then the settings API's requests, through a real ``FreezeCache`` reading that moto voc-workspaces (not
lambda/conftest.py's stand-in):

* a moved write naming no workspace answers 409 ``workspace_required`` and writes nothing anywhere;
* with default's header it goes on, writing default's ``WS#{d}#…`` row;
* a shared route goes on without a header;
* a deployment erasure by a field that stays the deployment's answers 409 ``moved_into_default``, nothing written;
* a malformed mark is moved too; a mark that cannot be read refuses a moved write with the retryable 503 and lets a
  shared one through;
* the moved answer is sticky: one mark read for the container's life, the freeze row still read every 30 seconds;
* a room vote on the deployment's board answers as an unknown session, nothing written.

(A route that ignores the header, refused with one too: lambda/shared/test/test_api_freeze.py.)
"""
from __future__ import annotations

from collections.abc import Callable, Iterator
from contextlib import ExitStack
from dataclasses import dataclass
from typing import Any
from unittest.mock import patch

import boto3
import pytest
import test_ballots_routes_workspace as votes
from cross_workspace_worlds import _caller, _domain_resolution, table_snapshot
from moto_helpers import pk_sk_table
from test_project_routes_workspace import DEPLOYMENT_ADMIN as DAN
from test_project_routes_workspace import ED, WS_A

from shared import deployment_freeze, migration_lock
from shared.deployment_freeze import FreezeCache
from shared.migration_freeze import FREEZE_KEY, deployment_frozen
from shared.migration_mark import MARK_KEY, MIGRATED_TO, mark_names
from shared.platform_workspaces import create_default, guard_default
from shared.test import freeze_fixtures
from shared.test.migrate_scripts import LOADED_BY_MIGRATE_COPY, loaded_script
from shared.test.repo_paths import repo_root
from shared.test.test_migrate_mark_writer import HOLDER, NOW
from shared.workspace_settings import settings_key

seam_world = votes.seam_world   # the room votes' world takes it by name
world = votes.world
freeze = freeze_fixtures.freeze

REQUIRED = {'success': False, 'code': 'workspace_required',
            'error': 'This deployment has moved into its default workspace: open a workspace first.'}


@pytest.fixture(scope='module')
def script() -> Iterator[Any]:
    yield from loaded_script('migrate_cutover', repo_root() / 'scripts' / 'workspaces' / 'migrate_cutover.py',
                             (*LOADED_BY_MIGRATE_COPY, 'migrate_cutover'))


class _Counted:
    """A read, counted."""

    def __init__(self, read: Callable[[], Any]) -> None:
        self.read, self.count = read, 0

    def __call__(self) -> Any:
        self.count += 1
        return self.read()


@dataclass(frozen=True)
class Closed:
    """The world after M3's close: ``call`` (the settings API as ``ADA``), ``default`` (its id), the moto tables,
    and ``marks`` (the real cache's mark reads, counted)."""

    call: Callable[..., tuple[int, Any]]
    default: str
    workspaces: Any
    aggregates: Any
    marks: _Counted


def _mark_and_close(script: Any, workspaces: Any, aggregates: Any, default: str) -> None:
    """M3's mark and its close, each through its own writer, as the cut-over writes them."""
    workspaces.put_item(Item={**FREEZE_KEY, 'holder': HOLDER})
    migration_lock.take(aggregates, HOLDER, NOW)
    writer, closer = script.mark_writer, script.closer
    row = writer.mark_row_for(default, HOLDER, NOW, release='7.566.0', operator='op', summary={'families': 3})
    marked = writer.write_mark(workspaces.meta.client.transact_write_items,
                               writer.mark_items(row, workspaces_table=workspaces.name,
                                                 aggregates_table=aggregates.name, freeze_holder=HOLDER,
                                                 holder=HOLDER, now=NOW), HOLDER)
    assert marked is None
    name = str(workspaces.get_item(Key={'pk': f'WS#{default}', 'sk': 'META'})['Item']['name'])
    items = closer.close_items(default, closer.listing_key(default, name), workspaces_table=workspaces.name,
                               aggregates_table=aggregates.name, freeze_holder=HOLDER, holder=HOLDER, now=NOW)
    assert closer.write_close(workspaces.meta.client.transact_write_items, items, HOLDER) is None
    assert (deployment_frozen(workspaces), mark_names(workspaces)) == (False, default)


@pytest.fixture
def closed(script, lambda_context, monkeypatch) -> Iterator[Closed]:
    import settings_handler

    with ExitStack() as stack:
        _domain_resolution(stack)
        workspaces = boto3.resource('dynamodb', region_name='us-east-1').Table('workspaces')
        aggregates = pk_sk_table('aggregates')
        stack.enter_context(patch.object(settings_handler, 'aggregates_table', aggregates))
        aggregates.put_item(Item={**settings_handler.BRAND_KEY, 'brand_name': 'Before the move'})
        default = create_default(workspaces, '2026-12-01T00:00:00+00:00')
        _mark_and_close(script, workspaces, aggregates, default)
        # Ada is default's admin (the member pass made the deployment's admins default's).
        workspaces.put_item(Item={'pk': f'WS#{default}', 'sk': 'MEMBER#sub-ada', 'role': 'admin',
                                  'email': 'ada@example.com', 'name': 'sub-ada'})
        workspaces.put_item(Item={'pk': 'USER#sub-ada', 'sk': f'WS#{default}', 'name': 'Default', 'slug': 'default',
                                  'role': 'admin'})
        marks = _Counted(lambda: mark_names(workspaces))
        monkeypatch.setattr(deployment_freeze, 'FREEZE', FreezeCache(
            lambda: deployment_frozen(workspaces), read_mark=marks, read_guard=lambda: guard_default(workspaces)))
        yield Closed(_caller(settings_handler, lambda_context), default, workspaces, aggregates, marks)


def test_a_moved_write_naming_no_workspace_is_refused_409_and_writes_nothing(closed):
    before = table_snapshot()
    assert closed.call('PUT', '/settings/brand', ws=None, body={'brand_name': 'After'}) == (409, REQUIRED)
    assert table_snapshot() == before


def test_with_defaults_header_the_write_goes_to_defaults_keys(closed):
    import settings_handler

    status, answer = closed.call('PUT', '/settings/brand', ws=closed.default, body={'brand_name': 'Default Brand'})
    assert status == 200, answer
    row = closed.aggregates.get_item(Key=settings_key(closed.default, settings_handler.BRAND_KIND))['Item']
    assert row['pk'].startswith(f'WS#{closed.default}#')
    assert row['brand_name'] == 'Default Brand'
    # The deployment's old row is as it was.
    assert closed.aggregates.get_item(Key=settings_handler.BRAND_KEY)['Item']['brand_name'] == 'Before the move'


def test_a_shared_route_goes_on_without_a_header(closed):
    status, answer = closed.call('PUT', '/settings/my-onboarding', ws=None, body={'playbook': 'product'})
    assert status == 200, answer


def _erase(closed: Closed, body: dict[str, Any]) -> tuple[int, Any, Any]:
    """A deployment erasure (no header) as the deployment's admin, the worker's invoke stood in for."""
    import settings_handler

    with patch.object(settings_handler, 'RETENTION_FUNCTION', 'voc-retention'), \
            patch.object(settings_handler, 'invoke_lambda_async') as invoke:
        status, answer = closed.call('POST', '/settings/erasure', ws=None,
                                     body={'value': 'x', 'legal_basis': 'erasure_request', **body})
    return status, answer, invoke


@pytest.mark.parametrize('body', [{'field': 'author'}, {'field': 'source_id', 'source': 'webscraper'},
                                  {'field': 'csv_row_id', 'source': 'manual_import'}],
                         ids=['author', 'source_id', 'csv_row_id'])
def test_a_deployment_erasure_by_a_field_that_stays_the_deployments_is_refused_and_writes_nothing(closed, body):
    """The worker would fail it past the move (jobs/retention/handler.py ``DeploymentMoved``): refused at the route."""
    import settings_handler

    before = table_snapshot()
    status, answer, invoke = _erase(closed, body)
    assert (status, answer['code'], answer['error']) == (409, 'moved_into_default',
                                                          settings_handler.ERASURE_PAST_THE_MOVE)
    invoke.assert_not_called()
    assert table_snapshot() == before


def test_a_deployment_whole_source_erasure_is_refused_with_its_own_sentence(closed):
    """It no longer runs from the deployment: it is started from default, where it reaches default's own keys only
    (TENETS D5, 7.475.00), and the sentence says so, and that the deployment's originals stay until the cleanup
    (slice B, 7.567.00), which the deployment's operator runs (M4's, operator-run after the 30 days)."""
    import settings_handler

    before = table_snapshot()
    status, answer, invoke = _erase(closed, {'field': 'source', 'value': 'webscraper'})
    assert (status, answer['code'], answer['error']) == (409, 'moved_into_default',
                                                          settings_handler.WHOLE_SOURCE_PAST_THE_MOVE)
    assert "original copies of that source's data stay until the move's cleanup" in answer['error']
    assert "which your deployment's operator runs after the move's 30 days" in answer['error']
    assert 'administrator' not in answer['error']   # only the deployment's admins reach this route
    invoke.assert_not_called()
    assert table_snapshot() == before


def test_a_deployment_erasure_by_email_goes_on_after_the_move(closed):
    """By email it reaches every workspace, default's copies too (shared/retention.py ``reaches_workspaces``)."""
    status, answer, invoke = _erase(closed, {'field': 'email', 'value': 'someone@example.com'})
    assert status == 202, answer
    invoke.assert_called_once()


def _the_mark_cannot_be_read(closed, monkeypatch) -> None:
    """The deployment's freeze cache over the closed world, its mark read failing (throttled) on every call."""
    def unreadable() -> Any:
        raise RuntimeError('throttled')

    monkeypatch.setattr(deployment_freeze, 'FREEZE', FreezeCache(
        lambda: deployment_frozen(closed.workspaces), read_mark=unreadable,
        read_guard=lambda: guard_default(closed.workspaces)))


def test_a_deployment_erasure_while_the_mark_cannot_be_read_is_the_retryable_503(closed, monkeypatch):
    _the_mark_cannot_be_read(closed, monkeypatch)
    with patch('shared.logging.metrics') as metrics:
        status, answer, invoke = _erase(closed, {'field': 'author'})
    assert (status, answer['code']) == (503, 'deployment_moving')
    invoke.assert_not_called()
    # counted, as the middleware's is (deployment_moved with a reason)
    assert 'DeploymentFreezeUnreadable' in [c.kwargs['name'] for c in metrics.add_metric.call_args_list]


def test_the_moved_answer_is_sticky_one_mark_read(closed, monkeypatch):
    """A clock stepped past the 30 seconds: the freeze row is read again, the mark never."""
    clock = freeze_fixtures.Clock()
    freezes = _Counted(lambda: deployment_frozen(closed.workspaces))
    monkeypatch.setattr(deployment_freeze, 'FREEZE', FreezeCache(
        freezes, read_mark=closed.marks, read_guard=lambda: guard_default(closed.workspaces), clock=clock))
    assert closed.call('PUT', '/settings/brand', ws=None, body={'brand_name': 'After'})[0] == 409
    clock.now += 31
    closed.workspaces.delete_item(Key=dict(MARK_KEY))   # nothing removes a mark after writes open; if it did,
    assert closed.call('PUT', '/settings/brand', ws=None, body={'brand_name': 'After'})[0] == 409   # still moved
    assert (freezes.count, closed.marks.count) == (2, 1)


def test_a_malformed_mark_counts_as_moved(closed):
    closed.workspaces.put_item(Item={**MARK_KEY, MIGRATED_TO: 'not-a-workspace'})
    assert closed.call('PUT', '/settings/brand', ws=None, body={'brand_name': 'After'}) == (409, REQUIRED)


def test_with_a_malformed_mark_and_a_log_that_always_fails_a_write_is_the_409_and_writes_nothing(closed):
    """The malformed mark's log (the cache's, after its answer is kept) raising every time, the metrics broken for
    good: the log never changes the answer, so a moved write is the move's 409 each time, never a raw 500 nor an
    unknown answer, the mark read once, and nothing is written anywhere."""
    closed.workspaces.put_item(Item={**MARK_KEY, MIGRATED_TO: 'not-a-workspace'})
    before = table_snapshot()
    with patch.object(deployment_freeze, '_logged', side_effect=RuntimeError('the metrics are broken')):
        for _ in range(2):
            assert closed.call('PUT', '/settings/brand', ws=None, body={'brand_name': 'After'}) == (409, REQUIRED)
    assert table_snapshot() == before
    assert closed.marks.count == 1


def test_a_mark_that_cannot_be_read_refuses_a_moved_write_503_and_a_shared_one_goes_on(closed, monkeypatch):
    _the_mark_cannot_be_read(closed, monkeypatch)
    status, answer = closed.call('PUT', '/settings/brand', ws=None, body={'brand_name': 'After'})
    assert (status, answer['code']) == (503, 'deployment_moving')
    status, answer = closed.call('PUT', '/settings/my-onboarding', ws=None, body={'playbook': 'product'})
    assert status == 200, answer


@pytest.mark.usefixtures('closed')
def test_refuse_while_frozen_stays_the_freezes_after_the_move():
    """After the close (the moved deployment, no freeze) the freeze's own check refuses nothing in the deployment's
    scope: the move's refusal is ``refuse_after_the_move``'s. ``refuse_while_frozen`` answers by raising, so a break
    of that rule (the freeze's 503 or either 409 of the move) is caught and failed here, at the test's own line,
    before the other two checks."""
    try:
        deployment_freeze.refuse_while_frozen()
    except (deployment_freeze.DeploymentMoving, deployment_freeze.WorkspaceRequired,
            deployment_freeze.MovedIntoDefault) as refused:
        pytest.fail(f"refuse_while_frozen refused the deployment's scope after the move: {refused.code}")
    assert deployment_freeze.refusal(None) is None
    assert deployment_freeze.deployment_moved() is True


def test_after_the_move_a_ballot_on_the_deployments_board_answers_as_an_unknown_session(world, freeze):
    """Its room vote's board moved into default (a session lives a day, its ttl): the phone's ballot and its config
    answer as an unknown session, and nothing is written; a workspace's session goes on."""
    session_id = votes._open(world, DAN, votes.ROW_DEP, None)
    workspace_session = votes._open(world, ED, votes.ROW_A, WS_A)
    freeze(False, mark=WS_A)
    before = votes._items(world)
    status, answer = world('POST', f'/voting-sessions/{session_id}/submit', None, body={'impact': 5})
    assert (status, answer['reason']) == (404, 'not_found')
    assert votes._items(world) == before
    status, answer = world('GET', f'/voting-sessions/{session_id}/config', None)
    assert (status, answer['session']['open'], answer['session']['reason']) == (200, False, 'not_found')
    status, answer = world('POST', f'/voting-sessions/{workspace_session}/submit', None, body={'reach': 4})
    assert status == 200, answer


def test_a_ballot_while_the_mark_cannot_be_read_is_the_503_logged_and_counted_once_as_a_write(world, freeze):
    """The room vote's routing read only says less (``deployment_moved`` without a reason): the ballot's own check
    (``refuse_row_routed``) refuses it with the retryable 503 and is the one log line and count, a write's, never the
    "read's own write is skipped" of a read that writes nothing; nothing is written."""
    session_id = votes._open(world, DAN, votes.ROW_DEP, None)
    freeze(False, mark=RuntimeError('throttled'))
    before = votes._items(world)
    with patch('shared.logging.logger') as logger, patch('shared.logging.metrics') as metrics:
        status, answer = world('POST', f'/voting-sessions/{session_id}/submit', None, body={'impact': 5})
    assert (status, answer['code']) == (503, 'deployment_moving')
    assert [c.args[0] for c in logger.warning.call_args_list] == [
        "The cut-over's mark could not be read with no freeze: the write naming no workspace is refused"]
    assert [c.kwargs['name'] for c in metrics.add_metric.call_args_list].count('DeploymentFreezeUnreadable') == 1
    assert votes._items(world) == before


def test_a_sessions_config_read_while_the_mark_cannot_be_read_logs_and_counts_nothing(world, freeze):
    """The config's read writes nothing, so a mark it cannot read is neither logged nor counted: it answers as the
    deployment's session, as before the move."""
    session_id = votes._open(world, DAN, votes.ROW_DEP, None)
    reads = freeze(False, mark=RuntimeError('throttled'))
    with patch('shared.logging.logger') as logger, patch('shared.logging.metrics') as metrics:
        status, answer = world('GET', f'/voting-sessions/{session_id}/config', None)
    assert status == 200, answer
    assert answer['session']['open'] is True   # answered as the deployment's session
    assert reads.marks is not None
    assert reads.marks.count == 1              # the route did read the mark, and failed to
    logger.warning.assert_not_called()
    metrics.add_metric.assert_not_called()
