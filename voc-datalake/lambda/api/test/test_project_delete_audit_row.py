"""A project's delete has exactly one ``AUDIT#delete`` row, even when it stopped or lost it (7.199.00).

Before 7.199.00 ``delete_project`` wrote its row last, best effort (``record_delete``: a failure was only logged and
counted), after it had marked the project ``deleted``; and a finished delete answered everyone 404, its admins too
(7.198.00), so a lost row could never be written. Now the row is written once (``record_delete_once``'s deterministic
``project#{id}``) right after the fence, before any sweep: it records the decision (its first actor), and a delete
that cannot write it deletes nothing. A deployment admin's retry of a finished delete with no row writes only that
row, saying it is late (``LATE_DELETE_RECORD_REASON``; the delete's own ``deleted_at``, ``recorded_at`` the retry's,
the actor the admin who retried), and writes nothing when the row is there (``recorded`` False, which the route
answers with the project's 404: test_admin_deleted_project_404.py).
"""
from __future__ import annotations

from collections.abc import Iterator
from typing import Any
from unittest.mock import patch

import pytest
from moto import mock_aws
from moto_helpers import projects_module_world
from participant_links_stub import no_participant_links  # noqa: F401 (autouse: the delete's voc-participants)

BUCKET = 'test-raw-data-bucket'
ADMIN = {'sub': 'sub-dan', 'kind': 'admin'}
NOTHING_WRITTEN = {'success': True, 'recorded': False}
OWNER = {'sub': 'sub-owner', 'kind': 'user'}
FINISHED_META = {'pk': 'PROJECT#p1', 'sk': 'META', 'project_id': 'p1', 'status': 'deleted',
                 'deletion_started_at': '2026-11-20T10:00:00+00:00', 'deleted_at': '2026-11-20T10:00:05+00:00'}


@pytest.fixture
def table() -> Iterator[Any]:
    with mock_aws(), projects_module_world(BUCKET) as (projects, _jobs, _s3):
        yield projects


def _delete(actor: dict[str, str]) -> dict:
    import projects

    return projects.delete_project('p1', workspace=None, actor=actor)


def _audit(table: Any) -> list[dict]:
    return [row for row in table.scan(ConsistentRead=True)['Items'] if row['pk'] == 'AUDIT#delete']


def _meta(table: Any) -> dict:
    return table.get_item(Key={'pk': 'PROJECT#p1', 'sk': 'META'}, ConsistentRead=True)['Item']


def test_a_finished_delete_without_its_row_gets_exactly_one_from_the_retry(table):
    import projects

    table.put_item(Item=FINISHED_META)

    assert _delete(ADMIN) == {'success': True, 'recorded': True}

    [row] = _audit(table)
    assert (row['sk'], row['kind'], row['target'], row['actor'], row['reason']) == (
        'project#p1', 'project', {'project_id': 'p1'}, ADMIN, projects.LATE_DELETE_RECORD_REASON)
    # The delete's own time (its META's), and when the row was written beside it.
    assert (row['deleted_at'], row['recorded_at'] > FINISHED_META['deleted_at']) == (FINISHED_META['deleted_at'], True)
    # Nothing else: the finished delete is not reopened (its META as it was, no fence, no sweep).
    assert _meta(table) == FINISHED_META
    assert len(table.scan(ConsistentRead=True)['Items']) == 2


def test_a_retry_when_the_row_is_there_writes_nothing(table):
    table.put_item(Item=FINISHED_META)
    _delete(ADMIN)
    before = table.scan(ConsistentRead=True)['Items']

    assert _delete(ADMIN) == NOTHING_WRITTEN
    assert table.scan(ConsistentRead=True)['Items'] == before


def test_a_row_of_its_own_key_is_found_by_that_key_without_the_audit_partitions_query(table):
    """The audit partition holds every delete of the deployment: it is queried only when the key read finds no row."""
    table.put_item(Item=FINISHED_META)
    _delete(ADMIN)
    with patch.object(table, 'query', side_effect=AssertionError('the audit partition was queried')):
        assert _delete(ADMIN) == NOTHING_WRITTEN


OLDER_ROW = {'pk': 'AUDIT#delete', 'sk': '2026-11-20T10:00:05+00:00#0123abcd', 'kind': 'project',
             'target': {'project_id': 'p1'}, 'actor': OWNER, 'deleted_at': '2026-11-20T10:00:05+00:00'}


@pytest.mark.parametrize(('older_row', 'older_row_counts'), [
    pytest.param(OLDER_ROW, True, id='this-projects-row'),
    pytest.param({**OLDER_ROW, 'target': {'project_id': 'p10'}}, False, id='another-projects-row'),
    pytest.param({**OLDER_ROW, 'kind': 'review_link', 'target': {'project_id': 'p1', 'link_digest': 'x'}}, False,
                 id='another-kinds-row'),
    pytest.param({**OLDER_ROW, 'target': {'project_id': 'p1', 'workspace': 'ws1'}}, False,
                 id='a-workspaces-project'),
    pytest.param({**OLDER_ROW, 'sk': '2026-11-20T10:12:00+00:00#0123abcd'}, True, id='minutes-after-its-finish'),
    pytest.param({**OLDER_ROW, 'sk': '2026-11-19T09:00:00+00:00#0123abcd'}, False, id='a-day-before-its-finish'),
    pytest.param({**OLDER_ROW, 'sk': '2026-11-21T09:00:00+00:00#0123abcd'}, False, id='a-day-after-its-finish'),
])
def test_an_older_deletes_row_counts_only_for_its_own_project(table, older_row, older_row_counts):
    """A delete before 7.199.00 wrote its row under ``{iso}#{uuid}`` at the end of the run that finished it (whose
    start is the META's ``deleted_at``): the retry finds it by kind and project in the deployment, in a window around
    that time (the query's key condition: never the whole partition, nor its deterministic keys)."""
    table.put_item(Item=FINISHED_META)
    table.put_item(Item=older_row)
    assert _delete(ADMIN) == {'success': True, 'recorded': not older_row_counts}
    assert len(_audit(table)) == (1 if older_row_counts else 2)


@pytest.mark.parametrize('older_row_there', [True, False], ids=['an-older-row', 'no-row'])
@pytest.mark.parametrize('finished_at', [None, 'not a time', '9999-12-31T23:59:00+00:00'],
                         ids=['none', 'unparsable', 'end-of-time'])
def test_a_finished_delete_with_no_time_reads_every_older_row(table, older_row_there, finished_at):
    """Never written so (the finish writes ``deleted_at``), but if it were: every timestamped key, not a wrong 404,
    and a late row that says its delete's time is unknown."""
    meta = {key: value for key, value in FINISHED_META.items() if key != 'deleted_at'}
    table.put_item(Item={**meta, **({'deleted_at': finished_at} if finished_at else {})})
    if older_row_there:
        table.put_item(Item={**OLDER_ROW, 'sk': '2026-01-02T03:04:05+00:00#0123abcd'})
    assert _delete(ADMIN) == {'success': True, 'recorded': not older_row_there}
    late = [(row['deleted_at'], 'recorded_at' in row) for row in _audit(table) if row['sk'] == 'project#p1']
    assert late == ([] if older_row_there else [('unknown', True)])


def test_a_finish_time_in_another_zone_is_read_in_utc(table):
    """The keys are UTC: a ``deleted_at`` with another offset still finds its older row."""
    table.put_item(Item={**FINISHED_META, 'deleted_at': '2026-11-20T12:00:05+02:00'})
    table.put_item(Item=OLDER_ROW)
    assert _delete(ADMIN) == NOTHING_WRITTEN


def test_a_delete_stopped_in_a_sweep_keeps_the_actor_who_decided_it(table):
    """The owner's delete stops in its object sweep; an admin's retry finishes it: the one row names the owner."""
    import projects

    table.put_item(Item={'pk': 'PROJECT#p1', 'sk': 'META', 'project_id': 'p1'})
    with patch.object(projects, '_sweep_project_objects', side_effect=RuntimeError('S3 down')), \
            pytest.raises(RuntimeError):
        _delete(OWNER)
    assert _delete(ADMIN) == {'success': True}
    assert [(row['actor'], 'reason' in row) for row in _audit(table)] == [(OWNER, False)]


def _resumed_rows(table: Any, stopped_meta: dict) -> list[tuple]:
    table.put_item(Item={'pk': 'PROJECT#p1', 'sk': 'META', 'project_id': 'p1',
                         'deletion_started_at': '2026-11-20T10:00:00+00:00', **stopped_meta})
    assert _delete(ADMIN) == {'success': True}
    return [(row['actor'], row.get('reason'), row['deleted_at'], 'recorded_at' in row) for row in _audit(table)]


def test_a_stopped_delete_resumed_without_its_row_says_who_resumed_it(table):
    """A delete stopped before 7.199.00 (or whose row's write failed) has no row: its retry's row says the actor is
    who resumed it, not necessarily who decided it, and its time is the delete's own start."""
    import projects

    assert _resumed_rows(table, {'status': 'deleting'}) == [
        (ADMIN, projects.RESUMED_DELETE_RECORD_REASON, '2026-11-20T10:00:00+00:00', True)]


def test_a_delete_has_begun_when_its_fences_mark_is_there_whatever_its_status(table):
    """As ``is_project_tombstone`` reads it: the fence's ``deletion_started_at`` alone is a begun delete."""
    import projects

    assert [reason for _actor, reason, _at, _recorded in _resumed_rows(table, {})] == [
        projects.RESUMED_DELETE_RECORD_REASON]


def test_a_delete_that_cannot_write_its_row_deletes_nothing(table):
    """The row comes first: a failed write (not the row already there) stops the delete before any sweep."""
    from botocore.exceptions import ClientError

    table.put_item(Item={'pk': 'PROJECT#p1', 'sk': 'META', 'project_id': 'p1'})
    table.put_item(Item={'pk': 'PROJECT#p1', 'sk': 'PERSONA#persona_1'})
    real_put = table.put_item

    def audit_down(**kwargs: Any) -> Any:
        if kwargs['Item']['pk'] == 'AUDIT#delete':
            raise ClientError({'Error': {'Code': 'ProvisionedThroughputExceededException', 'Message': 'x'}}, 'PutItem')
        return real_put(**kwargs)

    with patch.object(table, 'put_item', side_effect=audit_down), pytest.raises(ClientError):
        _delete(OWNER)
    assert _meta(table)['status'] == 'deleting'
    assert table.get_item(Key={'pk': 'PROJECT#p1', 'sk': 'PERSONA#persona_1'}).get('Item') is not None
    assert _audit(table) == []


def test_a_concurrent_retry_that_finds_the_row_written_writes_nothing(table):
    """Two retries both found no row: the second's put is refused (the deterministic key), so it writes nothing."""
    table.put_item(Item=FINISHED_META)
    real_get = table.get_item

    def audit_row_unseen(**kwargs: Any) -> Any:
        return {} if kwargs['Key']['pk'] == 'AUDIT#delete' else real_get(**kwargs)

    # A finished delete's only query is of the audit partition: both retries see it empty.
    with patch.object(table, 'get_item', side_effect=audit_row_unseen), \
            patch.object(table, 'query', return_value={'Items': []}):
        assert _delete(ADMIN) == {'success': True, 'recorded': True}
        assert _delete(ADMIN) == NOTHING_WRITTEN
    assert len(_audit(table)) == 1


def test_the_row_is_written_before_the_delete_is_marked_finished(table):
    """A stop between the row and the finish leaves the delete stopped with its row; the retry finishes it, one row."""
    table.put_item(Item={'pk': 'PROJECT#p1', 'sk': 'META', 'project_id': 'p1'})
    real_update = table.update_item

    def stop_at_the_finish(**kwargs: Any) -> Any:
        if kwargs.get('ExpressionAttributeValues', {}).get(':deleted') == 'deleted':
            raise RuntimeError('stopped')
        return real_update(**kwargs)

    with patch.object(table, 'update_item', side_effect=stop_at_the_finish), pytest.raises(RuntimeError):
        _delete(OWNER)
    assert (_meta(table)['status'], [row['actor'] for row in _audit(table)]) == ('deleting', [OWNER])

    assert _delete(ADMIN) == {'success': True}

    [row] = _audit(table)
    assert (_meta(table)['status'], row['sk'], row['actor'], 'reason' in row) == (
        'deleted', 'project#p1', OWNER, False)
