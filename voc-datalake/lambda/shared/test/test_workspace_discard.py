"""shared/workspace_deletes.py ``request_discard`` (M4, docs/multi-workspace.md "The discard"): the migration's
``default``, still ``migrating``, handed to the workspace's hard delete under the migration lock; and the refusals
around it: the cancel of a discard, and the route's ``request_delete`` of a ``migrating`` workspace (moto)."""
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any
from unittest.mock import MagicMock, patch

import boto3
import pytest
from moto import mock_aws

from shared import migration_lock
from shared import workspace_deletes as deletes
from shared.exceptions import AuthorizationError, ConflictError, ValidationError
from shared.migration_freeze import FREEZE_KEY
from shared.migration_mark import MARK_KEY
from shared.platform_workspaces import create_default, migrating_default
from shared.test.moto_tables import create_pk_sk_table
from shared.workspace import WorkspaceContext
from shared.ws_repo import WorkspaceTable, scope_from_message

SHA = 'a' * 64
REQUEST = deletes.DiscardRequest(legal_basis='The controller abandons the copy it made (M4 discard)',
                                 operator='op-ana', reviewer='CR-1234', report_sha256=SHA)


@dataclass
class World:
    workspaces: Any
    aggregates: Any
    default: str
    invoke: MagicMock

    @property
    def jobs(self) -> WorkspaceTable:
        return WorkspaceTable(scope_from_message({'workspace_id': self.default}), self.aggregates)

    def discard(self, request: deletes.DiscardRequest = REQUEST, now: datetime | None = None) -> dict[str, Any]:
        return deletes.request_discard(self.workspaces, self.aggregates, self.jobs, request, self.invoke,
                                       now or datetime.now(UTC))

    def item(self, table: Any, pk: str, sk: str) -> dict[str, Any]:
        return table.get_item(Key={'pk': pk, 'sk': sk}).get('Item') or {}

    def meta(self) -> dict[str, Any]:
        return self.item(self.workspaces, f'WS#{self.default}', 'META')

    def listing(self) -> dict[str, Any]:
        rows = self.workspaces.query(KeyConditionExpression='pk = :pk',
                                     ExpressionAttributeValues={':pk': 'WORKSPACES'})['Items']
        return next(row for row in rows if row.get('workspace_id') == self.default)

    def job(self) -> dict[str, Any]:
        return self.item(self.workspaces, 'WSDELETE', self.default)

    def lock(self) -> dict[str, Any]:
        return self.item(self.aggregates, 'MIGRATION#lock', 'LOCK')

    def partition(self, pk: str) -> list[dict[str, Any]]:
        return self.workspaces.query(KeyConditionExpression='pk = :pk',
                                     ExpressionAttributeValues={':pk': pk})['Items']


@pytest.fixture
def world() -> Iterator[World]:
    with mock_aws(), patch.dict('os.environ', {'WORKSPACE_HARD_DELETE': 'true'}):
        resource = boto3.resource('dynamodb', region_name='us-east-1')
        workspaces = create_pk_sk_table('voc-workspaces', resource)
        aggregates = create_pk_sk_table('voc-aggregates', resource)
        default = create_default(workspaces, '2020-01-01T00:00:00+00:00')
        yield World(workspaces, aggregates, default, MagicMock())


def _nothing_written(world: World) -> None:
    assert (world.meta()['status'], world.listing()['status'], world.job()) == ('migrating', 'migrating', {})
    assert world.partition(f'AUDIT#WS#{world.default}')[1:] == []  # the creation's own row only
    assert world.partition('AUDIT#workspace-deletes') == []
    assert world.invoke.call_count == 0


def _lock_free_of_the_discard(world: World) -> None:
    lock = world.lock()
    assert not deletes.is_discard_holder(lock.get('job_id'), world.default) or lock.get('released_at')


def _refused_in_the_transaction(world: World, key: dict[str, str]) -> None:
    """M3's row ``key`` there (not read before the transaction): the transaction's own check refuses, nothing is
    written and every lock the request took is freed."""
    world.workspaces.put_item(Item={**key, 'workspace_id': world.default})
    with patch.object(deletes, 'CONFIRM_FAILURE_WAIT_SECONDS', 0), pytest.raises(ConflictError):
        world.discard()
    _nothing_written(world)
    _lock_free_of_the_discard(world)
    for kind in ('export', 'erasure'):
        assert world.item(world.aggregates, f'WS#{world.default}#JOB#{kind}', 'LOCK').get('released_at')


def _review_refused(world: World, field: str, value: str, says: str) -> None:
    """The request with ``field`` at ``value``: a 400 saying ``says``, before any lock or write."""
    with pytest.raises(ValidationError, match=says):
        world.discard(deletes.DiscardRequest(**{**REQUEST.__dict__, field: value}))
    _nothing_written(world)
    assert world.lock() == {}


class TestTheDiscard:
    def test_migrating_default_turns_deleting_its_job_marked_discard_under_the_migration_lock(self, world):
        view = world.discard()

        assert (view['job_id'], view['status'], view['phase']) == (world.default, 'waiting', 'fence')
        assert (world.meta()['status'], world.listing()['status']) == ('deleting', 'deleting')
        job = world.job()
        assert job[deletes.DISCARD_FIELD] is True
        assert (job['legal_basis'], job['reviewer'], job['report_sha256']) == (REQUEST.legal_basis, 'CR-1234', SHA)
        assert (job['requested_by_sub'], job['platform_admin'], job['slug']) == ('op-ana', False, 'default')
        assert job['workspace_id'] == world.default
        # Held for the discard from the flip to the worker's first page (the worker takes it as the same holder).
        lock = world.lock()
        assert (lock['job_id'], lock.get('released_at')) == (job['lock_holder'], None)
        assert deletes.discard_lock_holder(job) == job['lock_holder']
        assert world.invoke.call_args.args[0] == {'workspace_id': world.default}

    def test_both_audit_rows_name_the_discard_the_operator_the_reviewer_the_basis_and_the_report(self, world):
        world.discard()
        workspace_rows = [row for row in world.partition(f'AUDIT#WS#{world.default}')
                          if row['kind'] == deletes.MIGRATION_DISCARD_REQUESTED]
        platform_rows = world.partition('AUDIT#workspace-deletes')
        assert [row['kind'] for row in platform_rows] == [deletes.DISCARD_REQUESTED]
        for row in (*workspace_rows, *platform_rows):
            assert (row['actor'], row['reviewer'], row['legal_basis'], row['report_sha256']) == (
                'op-ana', 'CR-1234', REQUEST.legal_basis, SHA)
        assert len(workspace_rows) == 1

    def test_once_deleting_default_is_out_of_the_erasures_reach_the_named_d5_window(self, world):
        """TENETS.md D5's named window (7.518.00): the erasure walks reach the migration's default through
        ``migrating_default``, which no longer finds it once the discard flips it, so the delete's own sweep is what
        removes every copy left; the lock held from the flip to the first page keeps a deployment erasure out."""
        assert migrating_default(world.workspaces) == world.default
        world.discard()
        assert migrating_default(world.workspaces) is None

    def test_a_repeat_answers_the_same_discard_and_invokes_once(self, world):
        first = world.discard()
        again = world.discard()
        assert (again['job_id'], again['requested_at']) == (first['job_id'], first['requested_at'])
        assert world.invoke.call_count == 1

    def test_a_workspace_that_does_not_read_migrating_is_refused_and_nothing_written(self, world):
        world.workspaces.update_item(Key={'pk': f'WS#{world.default}', 'sk': 'META'},
                                     UpdateExpression='SET #s = :a', ExpressionAttributeNames={'#s': 'status'},
                                     ExpressionAttributeValues={':a': 'active'})
        with pytest.raises(ConflictError, match='not the migration'):
            world.discard()
        assert (world.meta()['status'], world.job(), world.lock()) == ('active', {}, {})
        assert world.invoke.call_count == 0

    @pytest.mark.parametrize('holder', ['migration-m3-1208', 'erasure-r1', 'migration-copy-feedback'])
    def test_the_migration_lock_held_by_another_refuses_naming_it_and_nothing_written(self, world, holder):
        migration_lock.take(world.aggregates, holder, datetime.now(UTC))
        with pytest.raises(deletes.DeleteBlocked, match='migration lock'):
            world.discard()
        _nothing_written(world)
        assert world.lock()['job_id'] == holder

    def test_a_mark_refuses_in_the_transaction_itself_and_frees_every_lock(self, world):
        _refused_in_the_transaction(world, MARK_KEY)

    def test_a_freeze_refuses_in_the_transaction_itself_and_frees_every_lock(self, world):
        _refused_in_the_transaction(world, FREEZE_KEY)

    def test_the_lock_lost_before_the_transaction_refuses_it(self, world):
        real_take = migration_lock.take

        def take_then_lose(table, holder_id, now, **kwargs):
            real_take(table, holder_id, now, **kwargs)
            table.put_item(Item={'pk': 'MIGRATION#lock', 'sk': 'LOCK', 'job_id': 'erasure-r2',
                                 'locked_at': now.isoformat()})

        with patch.object(deletes.migration_lock, 'take', take_then_lose), \
                patch.object(deletes, 'CONFIRM_FAILURE_WAIT_SECONDS', 0), pytest.raises(ConflictError):
            world.discard()
        _nothing_written(world)
        assert world.lock()['job_id'] == 'erasure-r2'

    @pytest.mark.parametrize('kind', ['export', 'erasure'])
    def test_an_export_or_an_erasure_of_default_refuses_and_frees_the_migration_lock(self, world, kind):
        world.aggregates.put_item(Item={'pk': f'WS#{world.default}#JOB#{kind}', 'sk': 'LOCK',
                                        'job_id': f'{kind}-x', 'locked_at': datetime.now(UTC).isoformat()})
        with pytest.raises(deletes.DeleteBlocked):
            world.discard()
        assert (world.meta()['status'], world.job()) == ('migrating', {})
        _lock_free_of_the_discard(world)
        assert world.lock().get('released_at')

    @pytest.mark.parametrize('value', [None, 'false'])
    def test_the_hard_delete_off_refuses_before_anything_is_read_or_written(self, world, value):
        with patch.dict('os.environ', {} if value is None else {'WORKSPACE_HARD_DELETE': value}):
            if value is None:
                del deletes.os.environ['WORKSPACE_HARD_DELETE']
            with pytest.raises(AuthorizationError):
                world.discard()
        _nothing_written(world)
        assert world.lock() == {}

    def test_past_the_cut_over_default_reads_active_and_is_never_discarded_nothing_written(self, world):
        """The case the engineering scope's own workspace is in (its id set only at the cut-over): default reads
        ``active``, so the library refuses it as not migrating, before any lock or write. The script's
        ``engineering_scope`` refusal names it first, from the delete job's own environment."""
        world.workspaces.update_item(Key={'pk': f'WS#{world.default}', 'sk': 'META'}, UpdateExpression='SET #s = :a',
                                     ExpressionAttributeNames={'#s': 'status'},
                                     ExpressionAttributeValues={':a': 'active'})
        with pytest.raises(ConflictError, match="not the migration's default copy"):
            world.discard()
        assert (world.job(), world.lock(), world.invoke.call_count) == ({}, {}, 0)
        assert world.partition('AUDIT#workspace-deletes') == []

    def test_a_request_with_no_operator_is_refused_before_anything(self, world):
        _review_refused(world, 'operator', ' ', 'operator is required')

    def test_a_request_with_no_reviewer_is_refused_before_anything(self, world):
        # Its own message (what to do): the basis's rule, checked after it, would refuse an empty one too.
        _review_refused(world, 'reviewer', '', 'someone other than the operator, who reviewed the dry run')

    def test_a_request_with_no_reports_sha256_is_refused_before_anything(self, world):
        _review_refused(world, 'report_sha256', 'A' * 64, 'report_sha256 is required')

    def test_a_request_with_no_legal_basis_is_refused_before_anything(self, world):
        _review_refused(world, 'legal_basis', '', 'legal_basis is required')

    @pytest.mark.parametrize('reviewer', ['ben@example.com', 'Ben Doe', 'op-ben'])
    def test_a_reviewer_that_is_not_a_review_ticket_is_refused_it_would_stay_on_kept_audit_rows(self, world,
                                                                                                reviewer):
        with pytest.raises(ValidationError, match="the review's ticket id"):
            world.discard(deletes.DiscardRequest(**{**REQUEST.__dict__, 'reviewer': reviewer}))
        _nothing_written(world)
        assert world.lock() == {}

    def test_a_reviewer_who_is_the_operator_is_refused(self, world):
        # A ticket-shaped operator, so only the equality check can refuse it (the ticket's rule would pass it).
        with pytest.raises(ValidationError, match='someone other than the operator'):
            world.discard(deletes.DiscardRequest(**{**REQUEST.__dict__, 'operator': 'CR-1234', 'reviewer': ' CR-1234 '}))
        _nothing_written(world)

    def test_a_second_request_meanwhile_is_refused_by_the_firsts_hold_and_never_frees_it(self, world):
        world.discard()
        first = world.job()['lock_holder']
        world.workspaces.update_item(Key={'pk': f'WS#{world.default}', 'sk': 'META'}, UpdateExpression='SET #s = :m',
                                     ExpressionAttributeNames={'#s': 'status'},
                                     ExpressionAttributeValues={':m': 'migrating'})  # as a second shell read it
        with pytest.raises(deletes.DeleteBlocked, match='migration lock'):
            world.discard(deletes.DiscardRequest(**{**REQUEST.__dict__, 'report_sha256': 'b' * 64}))
        assert (world.lock()['job_id'], world.lock().get('released_at')) == (first, None)

    def test_a_failure_whose_confirming_read_fails_keeps_the_lock_the_transaction_may_have_committed(self, world):
        fault = deletes.ClientError({'Error': {'Code': 'InternalServerError'}}, 'TransactWriteItems')
        read_fault = deletes.ClientError({'Error': {'Code': 'ProvisionedThroughputExceededException'}}, 'GetItem')
        with patch.object(deletes, '_send_request', side_effect=fault), \
                patch.object(deletes, '_read_job', side_effect=read_fault), pytest.raises(deletes.ClientError):
            world.discard()
        lock = world.lock()
        assert deletes.is_discard_holder(lock['job_id'], world.default)
        assert not lock.get('released_at')

    def test_a_failure_confirmed_after_both_reads_frees_the_lock(self, world):
        fault = deletes.ClientError({'Error': {'Code': 'InternalServerError'}}, 'TransactWriteItems')
        with patch.object(deletes, '_send_request', side_effect=fault), \
                patch.object(deletes, 'CONFIRM_FAILURE_WAIT_SECONDS', 0), pytest.raises(deletes.ClientError):
            world.discard()
        _nothing_written(world)
        assert world.lock().get('released_at')

    def test_a_failure_that_finds_another_requests_job_answers_it_and_frees_this_requests_hold(self, world):
        """The repeat path (``_after_failed_request`` answers the job another request began): this request's own
        hold is not that job's, so it is freed, never left to block M2, an erasure and that job's own worker for the
        lock's hour."""
        other = {'pk': 'WSDELETE', 'sk': world.default, 'status': 'running', 'request_token': 'another',
                 'requested_at': '2026-12-09T18:00:00+00:00', deletes.DISCARD_FIELD: True}
        fault = deletes.ClientError({'Error': {'Code': 'InternalServerError'}}, 'TransactWriteItems')

        def refused_after_another_landed(*_args: Any, **_kwargs: Any) -> None:
            world.workspaces.put_item(Item=other)
            raise fault

        with patch.object(deletes, '_send_request', side_effect=refused_after_another_landed):
            view = world.discard()
        assert view['requested_at'] == other['requested_at']
        lock = world.lock()
        assert deletes.is_discard_holder(lock['job_id'], world.default)
        assert lock.get('released_at')
        assert world.invoke.call_count == 0

    def test_an_unexpected_error_before_the_transaction_frees_the_lock(self, world):
        with patch.object(deletes, '_request_items', side_effect=TypeError('a bug')), pytest.raises(TypeError):
            world.discard()
        _nothing_written(world)
        assert world.lock().get('released_at')

    def test_a_failed_invoke_leaves_the_job_failed_for_a_resume(self, world):
        world.invoke.side_effect = deletes.ClientError({'Error': {'Code': 'ServiceException'}}, 'Invoke')
        with pytest.raises(deletes.ServiceError):
            world.discard()
        assert (world.meta()['status'], world.job()['status']) == ('deleting', 'failed')


class TestTheCancel:
    def test_a_discard_is_never_cancelled_back_to_active_and_nothing_changes(self, world):
        world.discard()
        before = world.workspaces.scan()['Items'], world.aggregates.scan()['Items']
        with pytest.raises(ConflictError, match='cannot be cancelled'):
            deletes.cancel_delete(world.workspaces, lambda _scope: world.jobs, world.default, 'pat',
                                  datetime.now(UTC) + timedelta(minutes=1))
        assert (world.workspaces.scan()['Items'], world.aggregates.scan()['Items']) == before
        assert world.meta()['status'] == 'deleting'


class TestTheRouteRequest:
    def test_the_routes_delete_still_refuses_a_migrating_workspace_and_frees_its_locks(self, world):
        context = WorkspaceContext(ws=world.default, role='admin', name='Default', slug='default',
                                   platform_admin=True)
        with patch.object(deletes, 'CONFIRM_FAILURE_WAIT_SECONDS', 0), \
                pytest.raises(ConflictError, match='changed while'):
            deletes.request_delete(world.workspaces, world.jobs, context, 'pat',
                                   deletes.DeleteRequest(confirm_slug='default', legal_basis='x' * 12),
                                   world.invoke, datetime.now(UTC))
        _nothing_written(world)
