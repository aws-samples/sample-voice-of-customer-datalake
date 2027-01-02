"""Two erasures of the deployment's scope never run at once (8.00.00, G82's 3g2-serial; jobs/retention/migration_hold.py,
shared/migration_lock.py; docs/multi-workspace.md).

Each run takes the migration lock before the first phase of every invocation (a hand-over takes it again as its own),
and a second run waits while the first holds it. The lock is free to another taker only once it is ``STALE_AFTER``
old; a live run's lock never is: an invocation runs at most the worker's timeout and its hand-over is dropped past the
worker's ``maxEventAge`` (lib/stacks/retention-function.ts, retention-invoke.ts), so a live run takes it again within
their sum, under the hour; a late hand-over that finds its job an hour old fails the job by name (``JobStalled``,
test_stalled_hand_over.py). These tests pin that sum and the lock's behaviour at its edge.
"""
from __future__ import annotations

import re
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from typing import Any, Final

import pytest

from shared import migration_lock
from shared.source_erasure import STALE_AFTER
from shared.test.moto_tables import moto_pk_sk_table
from shared.test.repo_paths import repo_root

FIRST, SECOND = 'er_0123456789ab', 'er_0123456789ac'
AT: Final = datetime(2026, 12, 28, 10, tzinfo=UTC)


def _minutes(path: str, pattern: str) -> int:
    found = re.search(pattern, (repo_root() / path).read_text(encoding='utf-8'))
    assert found is not None, f'{pattern} not in {path}'
    return int(found.group(1))


def _live_window() -> timedelta:
    """The longest a live run goes between two takes: the worker's timeout plus its hand-over's ``maxEventAge``. The
    timeout is ``RETENTION_TIMEOUT`` (a constant since 9a80bfd41, cdk-iam-06: the rewrite queue's visibility derives
    from it too), which the function's ``timeout`` must name."""
    path = 'lib/stacks/retention-function.ts'
    assert re.search(r'^\s*timeout: RETENTION_TIMEOUT,$', (repo_root() / path).read_text(encoding='utf-8'),
                     re.MULTILINE), f'the worker does not take its timeout from RETENTION_TIMEOUT in {path}'
    timeout = _minutes(path, r'RETENTION_TIMEOUT = cdk\.Duration\.minutes\((\d+)\);')
    event_age = _minutes('lib/stacks/retention-invoke.ts', r'RETENTION_MAX_EVENT_AGE_MINUTES = (\d+);')
    return timedelta(minutes=timeout + event_age)


def test_a_live_runs_next_take_lands_before_its_lock_could_go_stale():
    assert _live_window() < STALE_AFTER


@pytest.fixture
def table() -> Iterator[Any]:
    yield from moto_pk_sk_table('voc-aggregates')


def test_a_second_run_cannot_take_the_lock_while_the_first_takes_it_back_within_its_window(table):
    migration_lock.take(table, FIRST, AT)
    latest_take = AT + _live_window()   # the first run's next invocation, at the latest
    with pytest.raises(migration_lock.MigrationLockHeld):
        migration_lock.take(table, SECOND, latest_take, mark=False)
    migration_lock.take(table, FIRST, latest_take)   # its own: taken again, its time moved
    with pytest.raises(migration_lock.MigrationLockHeld):
        migration_lock.take(table, SECOND, latest_take + _live_window(), mark=False)
    assert migration_lock.holder(table, latest_take + _live_window()) == FIRST
