"""7.604.00, the owner's (d) (2): the rule that keeps an erased item from coming back (shared/erased_items.py), on a
fake voc-aggregates read. Each rule is asserted in the test function that states it."""
from __future__ import annotations

from collections.abc import Mapping
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest

from jobs.retention import copies
from shared import erased_items, erasure_jobs
from shared.erased_items import KIND_REQUEST, KIND_RETENTION, KIND_SOURCE, Judgement, Refusal, judgement, queued_at
from shared.ws_repo import scope_from_message

DELETED = datetime(2026, 12, 15, 12, 0, tzinfo=UTC)
BEFORE, AFTER = DELETED - timedelta(minutes=5), DELETED + timedelta(minutes=5)
WS = 'ws_01M98602E47SBH5HYT2TQGZP8M'


def refusal(*args: Any) -> Refusal | None:
    """``judgement``'s refusal alone (every case below but the tombstone flag's)."""
    return judgement(*args).refused


class Rows:
    """voc-aggregates as a dict of rows by (pk, sk); every key read, in order."""

    def __init__(self, *rows: Mapping[str, Any]) -> None:
        self.rows = {(row['pk'], row['sk']): dict(row) for row in rows}
        self.read: list[tuple[str, str]] = []

    def __call__(self, key: Mapping[str, str], _attributes: tuple[str, ...]) -> Mapping[str, Any] | None:
        self.read.append((key['pk'], key['sk']))
        return self.rows.get((key['pk'], key['sk']))


def _tombstone(**fields: Any) -> dict[str, Any]:
    return {'pk': 'AUDIT#tombstone#web', 'sk': 'f1', 'mode': 'erase', 'deleted_at': DELETED.isoformat(), **fields}


def test_an_item_with_no_tombstone_goes_through():
    assert refusal(Rows(), 'web', 'f1', None, AFTER) is None


@pytest.mark.parametrize('kind', [KIND_REQUEST, KIND_SOURCE, KIND_RETENTION])
def test_a_message_queued_before_the_removal_is_refused_whatever_removed_it(kind):
    rows = Rows(_tombstone(kind=kind))
    assert refusal(rows, 'web', 'f1', None, BEFORE) == Refusal(kind, DELETED.isoformat())


def test_a_message_queued_after_a_persons_erasure_request_is_refused():
    assert refusal(Rows(_tombstone(kind=KIND_REQUEST)), 'web', 'f1', None, AFTER) == Refusal(
        KIND_REQUEST, DELETED.isoformat())


@pytest.mark.parametrize('kind', [KIND_SOURCE, KIND_RETENTION])
def test_a_message_queued_after_a_whole_source_erase_or_a_retention_removal_goes_through(kind):
    assert refusal(Rows(_tombstone(kind=kind)), 'web', 'f1', None, AFTER) is None


@pytest.mark.parametrize(('field', 'expected'), [('email', KIND_REQUEST), ('source', KIND_SOURCE)])
def test_an_old_tombstone_without_its_kind_reads_its_jobs_field(field, expected):
    rows = Rows(_tombstone(job_id='er_0123456789ab'), {'pk': 'JOB#erasure', 'sk': 'er_0123456789ab', 'field': field})
    result = refusal(rows, 'web', 'f1', None, AFTER)
    assert result == (Refusal(KIND_REQUEST, DELETED.isoformat()) if expected == KIND_REQUEST else None)
    assert ('JOB#erasure', 'er_0123456789ab') in rows.read


def test_an_old_workspace_tombstone_reads_its_workspaces_job_when_the_deployments_has_none():
    rows = Rows(_tombstone(sk=f'{WS}#f1', job_id='er_0123456789ab', workspace_id=WS),
                {'pk': f'WS#{WS}#JOB#erasure', 'sk': 'er_0123456789ab', 'field': 'source'})
    assert refusal(rows, 'web', 'f1', WS, AFTER) is None


def test_an_old_erasure_tombstone_whose_job_cannot_be_read_is_refused():
    rows = Rows(_tombstone(job_id='er_0123456789ab'))
    assert refusal(rows, 'web', 'f1', None, AFTER) == Refusal(None, DELETED.isoformat())


def test_an_old_tombstone_with_no_job_and_no_kind_is_a_windows():
    assert refusal(Rows(_tombstone(mode='retention')), 'web', 'f1', None, AFTER) is None


@pytest.mark.parametrize('case', ['no_queued_time', 'no_deleted_at'])
def test_a_time_that_cannot_be_read_refuses(case):
    rows = Rows(_tombstone(kind=KIND_SOURCE, **({'deleted_at': None} if case == 'no_deleted_at' else {})))
    queued = None if case == 'no_queued_time' else AFTER
    assert refusal(rows, 'web', 'f1', None, queued) is not None


def test_the_queued_time_is_the_earlier_of_the_bodys_and_sqs():
    """A DLQ redrive: SQS's time is newer than the erasure, the body's older: the earlier wins, so it is refused."""
    sent = str(int(AFTER.timestamp() * 1000))
    assert queued_at(BEFORE.isoformat().replace('+00:00', 'Z'), sent) == BEFORE
    assert queued_at(AFTER.isoformat(), str(int(BEFORE.timestamp() * 1000))) == BEFORE
    assert queued_at('not a time', None) is None
    assert queued_at('2026-12-15T12:00:00', None) is None   # no offset: never read as UTC


def test_sqs_time_alone_is_no_queued_time():
    """voc-lead's 18:58: without the body's own time, a fresh SentTimestamp (a redrive's) proves nothing."""
    assert queued_at(None, str(int(AFTER.timestamp() * 1000))) is None


@pytest.mark.parametrize(('mode', 'field', 'kind'), [
    ('retention', None, KIND_RETENTION), ('erase', 'source', KIND_SOURCE), ('erase', 'email', KIND_REQUEST),
    ('erase', 'author', KIND_REQUEST),
])
def test_a_tombstones_kind_is_told_by_its_runs_mode_and_field(mode, field, kind):
    assert erased_items.tombstone_kind(mode, field) == kind


def test_an_erasure_tombstone_with_neither_kind_nor_job_refuses_after_it_too():
    """A hard delete's, or a malformed erasure's: no kind it can tell, so it fails closed."""
    assert refusal(Rows(_tombstone()), 'web', 'f1', None, AFTER) == Refusal(None, DELETED.isoformat())


def test_a_message_queued_at_the_removals_own_instant_is_not_before_it():
    """Queued at ``deleted_at`` itself: the rule for after applies (a whole-source erase lets it through)."""
    assert refusal(Rows(_tombstone(kind=KIND_SOURCE)), 'web', 'f1', None, DELETED) is None
    assert refusal(Rows(_tombstone(kind=KIND_REQUEST)), 'web', 'f1', None, DELETED) is not None


def test_an_sqs_time_it_cannot_read_leaves_the_bodys():
    """Round 3: a SentTimestamp that is no epoch in milliseconds (a digit that is not ASCII, one past the calendar)
    never raises: the body's time alone."""
    assert queued_at(AFTER.isoformat(), '\uff11') == AFTER   # a full-width one: int() reads it, SQS never sends it
    assert queued_at(AFTER.isoformat(), '9' * 30) == AFTER
    assert queued_at(AFTER.isoformat(), int(BEFORE.timestamp() * 1000)) == BEFORE   # an int, read


def test_the_key_is_the_one_voc_retention_writes():
    """LOCKSTEP jobs/retention/copies.py ``tombstone_key``: a deployment item's, a workspace item's."""
    scope = scope_from_message({'workspace_id': WS})
    assert erased_items.tombstone_key('webscraper', 'f1', None) == copies.tombstone_key('webscraper', 'f1')
    assert erased_items.tombstone_key('webscraper', 'f1', WS) == copies.tombstone_key('webscraper', 'f1', scope)


def test_the_judgement_says_whether_a_removal_left_a_tombstone():
    """Round 4: a removal the rule lets the message write over is still a tombstone (the processor processes a stored
    answer again for it); no tombstone is none."""
    tombstone = {'pk': 'AUDIT#tombstone#webscraper', 'sk': 'f1', 'kind': KIND_SOURCE, 'deleted_at': DELETED.isoformat()}
    assert judgement(lambda _key, _attributes: tombstone, 'webscraper', 'f1', None, AFTER) == Judgement(
        tombstone=True, refused=None)
    assert judgement(lambda _key, _attributes: None, 'webscraper', 'f1', None, AFTER) == Judgement(
        tombstone=False, refused=None)


def test_an_old_workspace_tombstone_reads_its_job_where_the_erasure_wrote_it():
    """(7.610.00) The workspace's job row at ``erasure_jobs.job_key``, the key the erasure itself writes: the two never
    drift apart (a whole-source erase's job there lets a re-import through)."""
    key = erasure_jobs.job_key('er_0123456789ab', scope_from_message({'workspace_id': WS}))
    rows = Rows(_tombstone(sk=f'{WS}#f1', job_id='er_0123456789ab', workspace_id=WS), {**key, 'field': 'source'})
    assert refusal(rows, 'web', 'f1', WS, AFTER) is None
    assert (key['pk'], key['sk']) in rows.read


def test_an_old_tombstone_naming_no_workspace_id_reads_the_deployments_job_only():
    """(7.610.00) A ``workspace_id`` that is no workspace id is read as no workspace: the deployment's job partition
    only, never an error that would retry the message for good; with no job there, it is refused."""
    rows = Rows(_tombstone(job_id='er_0123456789ab', workspace_id='not a workspace'))
    assert refusal(rows, 'web', 'f1', None, AFTER) == Refusal(None, DELETED.isoformat())
    assert [pk for pk, _sk in rows.read if pk.endswith('JOB#erasure')] == ['JOB#erasure']
