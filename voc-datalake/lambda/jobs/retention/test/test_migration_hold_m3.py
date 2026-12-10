"""voc-retention waits during M3's hold (7.533.00, TENETS.md D5; jobs/retention/migration_hold.py): M3's ``run
--hold`` ends with its freeze row standing and the migration lock free. A run of the deployment's scope that takes the
lock while that hold stands (the freeze row M3's, its ``hold_until`` ahead, at most four hours past the hold's
start) frees it again and waits as for a held lock; past the hold's end it takes the lock and runs; a freeze row that
is not M3's, or holds no hold's end, holds nothing; with no freeze row nothing changes."""
from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any
from unittest.mock import MagicMock, patch

import pytest
from botocore.exceptions import ClientError

from jobs.retention import handler, migration_hold
from jobs.retention.test.conftest import erasure_job, put_feedback
from shared import migration_lock
from shared.migration_freeze import FREEZE_KEY
from shared.retention import ERASURE_JOB_PK

JOB_ID = 'er_00000000b8b8'
M3 = 'migration-m3-run555'


def _freeze(aws: dict[str, Any], *, holder: str = M3, held: timedelta = timedelta(minutes=-10),
            hold: timedelta | None = timedelta(minutes=50)) -> None:
    """M3's freeze row as ``run --hold`` leaves it, frozen three hours ago: ``held`` (its ``held_at``) and ``hold``
    (its ``hold_until``) from now (no ``hold``: a stopped run's)."""
    now = datetime.now(UTC)
    row: dict[str, Any] = {**FREEZE_KEY, 'holder': holder, 'frozen_at': (now - timedelta(hours=3)).isoformat(),
                           'held_at': (now + held).isoformat()}
    if hold is not None:
        row['hold_until'] = (now + hold).isoformat()
    aws['workspaces'].put_item(Item=row)


def _take(aws: dict[str, Any]) -> str:
    return migration_hold.take(aws['aggregates'], {'run_id': 'r1', 'mode': 'erase'}, lambda: True, tries=2,
                               sleep=lambda _s: None, workspaces=aws['workspaces'])


def _lock_holder(aws: dict[str, Any]) -> str | None:
    return migration_lock.holder(aws['aggregates'], datetime.now(UTC))


def test_a_run_waits_while_m3s_hold_stands_and_leaves_the_lock_free(aws):
    _freeze(aws)
    assert _take(aws) == migration_hold.LOCKED_OUT
    assert _lock_holder(aws) is None   # freed again at each try: resume takes it when the operator runs it


def test_a_run_takes_the_lock_once_the_hold_has_ended(aws):
    _freeze(aws, held=timedelta(minutes=-70), hold=timedelta(minutes=-10))
    assert _take(aws) == migration_hold.HELD
    assert _lock_holder(aws) == 'erasure-r1'


def test_with_no_freeze_row_nothing_changes(aws):
    assert _take(aws) == migration_hold.HELD
    assert _lock_holder(aws) == 'erasure-r1'


def test_a_freeze_row_that_is_not_m3s_holds_nothing(aws):
    _freeze(aws, holder='someone-else')
    assert _take(aws) == migration_hold.HELD


def test_a_freeze_row_with_no_hold_holds_nothing(aws):
    """A stopped run's freeze (no ``hold_until``): the scheduled jobs skip the deployment's branch as before, and an
    erasure is never held by a hold nobody recorded."""
    _freeze(aws, hold=None)
    assert _take(aws) == migration_hold.HELD


def test_a_hold_past_the_cap_holds_only_to_the_cap(aws):
    """A hold's end more than four hours past its start (``held_at``) is read as the cap's: already past."""
    _freeze(aws, held=timedelta(hours=-4, minutes=-1), hold=timedelta(hours=20))
    assert _take(aws) == migration_hold.HELD


def test_a_freeze_older_than_the_cap_still_holds_a_hold_recorded_since(aws):
    """The cap counts from when the hold was recorded (``held_at``), never from the freeze (the decision of
    2026-12-10): frozen five hours ago, held ten minutes ago, the erasure waits."""
    _freeze(aws)
    aws['workspaces'].update_item(Key=dict(FREEZE_KEY), UpdateExpression='SET frozen_at = :f',
                                  ExpressionAttributeValues={':f': (datetime.now(UTC) - timedelta(hours=5)).isoformat()})
    assert _take(aws) == migration_hold.LOCKED_OUT


def test_a_naive_hold_end_holds_nothing(aws):
    _freeze(aws)
    aws['workspaces'].update_item(Key=dict(FREEZE_KEY), UpdateExpression='SET hold_until = :u',
                                  ExpressionAttributeValues={':u': '2999-01-01T00:00:00'})
    assert _take(aws) == migration_hold.HELD


def test_a_hold_found_by_a_run_that_already_held_the_lock_frees_it(aws):
    """A hand-over taking its own lock again finds the hold standing: it frees it rather than walk under the hold."""
    migration_lock.take(aws['aggregates'], 'erasure-r1', datetime.now(UTC))
    _freeze(aws)
    assert _take(aws) == migration_hold.LOCKED_OUT
    assert _lock_holder(aws) is None


def test_a_hold_is_never_marked_wanted(aws):
    """A hold is no holder of the lock: nothing for a migration step to yield to."""
    _freeze(aws)
    _take(aws)
    row = aws['aggregates'].get_item(Key=dict(migration_lock.MIGRATION_LOCK_KEY))['Item']
    assert 'wanted_by' not in row


@pytest.mark.usefixtures('invoke_mock')   # the hand-over's invoke, recorded, never sent
def test_an_erasure_waits_through_the_hold_deleting_nothing(aws, worker_context):
    _freeze(aws)
    put_feedback(aws, 'f1', metadata={'email': 'jane@example.com'})
    with patch.object(migration_hold, 'MAX_TRIES', 1):   # one try: held, handed over waiting
        status = handler.handle_event(erasure_job(aws, JOB_ID, 'email', 'jane@example.com', legal_basis='GDPR'),
                                      worker_context)['status']
    job = aws['aggregates'].get_item(Key={'pk': ERASURE_JOB_PK, 'sk': JOB_ID}).get('Item') or {}
    kept = aws['feedback'].get_item(Key={'pk': 'SOURCE#web', 'sk': 'FEEDBACK#f1'}).get('Item')
    assert (status, job.get('status'), job.get('waiting_for'), kept is not None, _lock_holder(aws)) == (
        'waiting', 'running', 'migration_lock', True, None)


def test_a_failed_read_of_the_freeze_row_raises_and_takes_nothing(aws):
    """Fails closed (never read as not held), never hangs, the lock left free."""
    unreadable = MagicMock()
    unreadable.get_item.side_effect = ClientError({'Error': {'Code': 'ThrottlingException'}}, 'GetItem')
    with pytest.raises(ClientError):
        migration_hold.take(aws['aggregates'], {'run_id': 'r1', 'mode': 'erase'}, lambda: True, tries=2,
                            sleep=lambda _s: None, workspaces=unreadable)
    assert _lock_holder(aws) is None


def test_any_fault_of_the_hold_read_frees_the_lock_and_raises_its_own_error(aws):
    """Round 2: not only an AWS error (a fault of any kind never leaves the lock held through M3's hold)."""
    broken = MagicMock()
    broken.get_item.side_effect = KeyError('Item')
    with pytest.raises(KeyError):
        migration_hold.take(aws['aggregates'], {'run_id': 'r1', 'mode': 'erase'}, lambda: True, tries=2,
                            sleep=lambda _s: None, workspaces=broken)
    assert _lock_holder(aws) is None
