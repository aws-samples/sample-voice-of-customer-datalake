"""voc-retention's freeze check (7.603.00, precondition (j), jobs/retention/migration_hold.py ``check_freeze``): a
cut-over run's one-time schedule, pushed forward while the run renews its hold, invokes the worker in
``migration_freeze_check`` mode with the freeze it was made for; the worker prints the hold alarm's metric as
``freeze_left_standing`` once, only while that freeze row stands with no hold recorded and no live M3 holder of
the migration lock (the run's own, or a resumed run's). A failed read is counted (``freeze_unread``), then raises."""
from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta
from typing import Any
from unittest.mock import MagicMock

import pytest
from botocore.exceptions import ClientError

from jobs.retention import handler, migration_hold
from shared import migration_lock
from shared.migration_freeze import FREEZE_KEY

M3 = 'migration-m3-run555'
NOW = datetime.now(UTC)


def _row(aws: dict[str, Any], **changed: str) -> None:
    aws['workspaces'].put_item(Item={**FREEZE_KEY, 'holder': M3, 'frozen_at': (NOW - timedelta(hours=2)).isoformat(),
                                     **changed})


def _event(**changed: str) -> dict[str, str]:
    return {'mode': 'migration_freeze_check', 'freeze_holder': M3, **changed}


def _check(aws: dict[str, Any], event: dict[str, str] | None = None) -> dict[str, str]:
    return migration_hold.check_freeze(aws['workspaces'], aws['aggregates'], event or _event(), NOW)


def _emitted(capsys) -> list[dict[str, Any]]:
    return [json.loads(line) for line in capsys.readouterr().out.splitlines()
            if line.startswith('{') and 'MigrationHoldPastMax' in line]


def test_a_freeze_left_standing_with_no_hold_and_no_live_run_emits_once(aws, capsys):
    _row(aws)
    assert _check(aws) == {'status': 'freeze_left_standing'}
    assert [(line.get('MigrationHoldPastMax'), line.get('error_type')) for line in _emitted(capsys)] == [
        (1, 'freeze_left_standing')]


def test_a_lock_gone_stale_or_taken_by_another_since_still_emits(aws, capsys):
    _row(aws)
    migration_lock.take(aws['aggregates'], M3, NOW - timedelta(hours=2))   # its last renewal two hours ago: stale
    assert _check(aws).get('status') == 'freeze_left_standing'
    migration_lock.take(aws['aggregates'], 'retention-window-1', NOW)   # another took it since
    assert _check(aws).get('status') == 'freeze_left_standing'
    assert len(_emitted(capsys)) == 2


def test_a_run_of_m3_holding_the_lock_emits_nothing_its_own_or_a_resumed_runs(aws, capsys):
    """A resumed run keeps the row's first holder but holds the lock as its own: any live M3 holder is a live run."""
    _row(aws)
    migration_lock.take(aws['aggregates'], M3, NOW - timedelta(minutes=5))
    assert _check(aws) == {'status': 'nothing_to_do'}
    migration_lock.release(aws['aggregates'], M3, NOW)
    migration_lock.take(aws['aggregates'], 'migration-m3-resumed', NOW - timedelta(minutes=5))
    assert _check(aws) == {'status': 'nothing_to_do'}
    assert _emitted(capsys) == []


@pytest.mark.parametrize('case', ['lifted', 'another_run', 'held', 'no_holder', 'no_table'])
def test_a_freeze_gone_another_held_or_nothing_named_emits_nothing(aws, capsys, case):
    """The row lifted, another run's row, a hold recorded on it (the hold's own alarm covers it), an event naming no
    freeze, a deployment with no voc-workspaces."""
    if case == 'another_run':
        _row(aws, holder='migration-m3-other')
    elif case == 'held':
        _row(aws, hold_until=(NOW + timedelta(hours=1)).isoformat(), held_at=NOW.isoformat())
    elif case != 'lifted':
        _row(aws)
    event = {'mode': 'migration_freeze_check'} if case == 'no_holder' else _event()
    workspaces = None if case == 'no_table' else aws['workspaces']
    assert migration_hold.check_freeze(workspaces, aws['aggregates'], event, NOW) == {'status': 'nothing_to_do'}
    assert _emitted(capsys) == []


def test_a_read_that_fails_is_counted_then_raises(aws, capsys):
    failing = MagicMock()
    failing.get_item.side_effect = ClientError({'Error': {'Code': 'AccessDeniedException'}}, 'GetItem')
    with pytest.raises(ClientError):
        migration_hold.check_freeze(failing, aws['aggregates'], _event(), NOW)
    assert [line.get('error_type') for line in _emitted(capsys)] == ['freeze_unread']


def test_the_worker_runs_the_check_in_its_own_mode(aws, capsys):
    _row(aws)
    assert handler.handle_event(_event(), MagicMock()) == {'status': 'freeze_left_standing'}
    assert len(_emitted(capsys)) == 1
