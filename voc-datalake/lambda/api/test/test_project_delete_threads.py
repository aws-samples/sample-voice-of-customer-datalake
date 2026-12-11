"""A project's delete takes its documents' comment threads with it (7.200.00; the owner's D5 answer).

Before 7.200.00 ``delete_project`` left every series' comment partition (``DCOMMENTS#{project}#{series}``: the
reviewers' and members' threads, their names and addresses) and its series registry row (``COMMENT_SERIES_IDS`` /
``{project}#{series}``), kept for an erasure by email. Now it deletes them after the review links, each series
recorded once (``AUDIT#delete`` kind ``comment_series``, its ids and ``threads_deleted``, never content), its threads,
then its registry row last (shared/comment_series_delete.py).

The cases drive the real handler through test_document_review_routes.py's world (project ``p1`` with a PR/FAQ series,
its owner, a reviewer on the board pool) for the threads, and call ``delete_project`` itself for the delete, its S3 and
voc-jobs sweeps stubbed (test_project_delete_lifecycle_moto.py proves those).
"""
from __future__ import annotations

from typing import Any
from unittest.mock import patch

import pytest
from botocore.exceptions import ClientError
from participant_links_stub import no_participant_links  # noqa: F401 (autouse: the delete's voc-participants)
from test_document_review_routes import _comment, _review_path, _reviewer, _share, call, table

import projects
from shared import document_comments as comments
from shared.delete_audit import record_delete_once
from shared.exceptions import NotFoundError
from shared.project_keys import DEPLOYMENT_SERIES_REGISTRY_PK, deployment_series_registry_key

__all__ = ['call', 'table']

OWNER_ACTOR = {'sub': 'owner-sub', 'kind': 'user'}
#: A series of another project whose id shares ``p1``'s as a prefix, and a series only the registry still names.
NEIGHBOUR, LISTED_ONLY, NEIGHBOURS_SERIES = 'p10', 'ser_' + 'b' * 24, 'ser_' + 'd' * 24


def _delete_project(table: Any) -> None:
    with patch.object(projects, 'projects_table', table), \
            patch.object(projects, '_sweep_project_objects'), patch.object(projects, '_delete_project_job_rows'):
        projects.delete_project('p1', workspace=None, actor=OWNER_ACTOR)


def _rows(table: Any) -> list[dict]:
    return table.scan(ConsistentRead=True)['Items']


def _partitions(table: Any, project_id: str = 'p1') -> list[dict]:
    """Every row of the project's comment partitions (its threads, a link's ``SHARE`` pointer)."""
    return [row for row in _rows(table) if row['pk'].startswith(f'DCOMMENTS#{project_id}#')]


def _threads(table: Any, project_id: str = 'p1') -> list[dict]:
    return [row for row in _partitions(table, project_id) if row['sk'].startswith('C#')]


def _listed(table: Any, project_id: str = 'p1') -> list[str]:
    return [row['sk'] for row in _rows(table)
            if row['pk'] == DEPLOYMENT_SERIES_REGISTRY_PK and row['sk'].startswith(f'{project_id}#')]


def _series_audits(table: Any) -> list[dict]:
    return [row for row in _rows(table) if row['pk'] == 'AUDIT#delete' and row.get('kind') == 'comment_series']


@pytest.fixture
def commented(call) -> dict:
    """``p1``'s series with a member's thread and a reviewer's own thread through its link."""
    _comment(call, text='Owner note')
    share = _share(call)
    return _comment(call, _reviewer(), text='Reviewer note', path=_review_path(share, 'comments'))


def _seed_series(table: Any, project_id: str, series_id: str) -> None:
    """A series with one thread and its registry row, put directly (another project's, or one whose documents are
    gone)."""
    table.put_item(Item={'pk': f'DCOMMENTS#{project_id}#{series_id}', 'sk': 'C#c0', 'comment_id': 'c0',
                         'text': 'kept?', 'author': {'email': 'someone@partner.example'}})
    # A row of the partition that is not a thread (a pointer naming no link the delete finds): never counted as one.
    table.put_item(Item={'pk': f'DCOMMENTS#{project_id}#{series_id}', 'sk': 'SHARE', 'share_id': 'not-a-link'})
    table.put_item(Item={**deployment_series_registry_key(project_id, series_id), 'project_id': project_id,
                         'series_id': series_id})


@pytest.mark.usefixtures('commented')
def test_the_delete_removes_every_thread_and_the_series_registry_row(table):
    assert (len(_threads(table)), len(_listed(table))) == (2, 1)
    _delete_project(table)
    assert (_partitions(table), _listed(table)) == ([], [])


def test_each_series_is_recorded_once_with_its_thread_count_and_no_content(table, commented):
    series_id = commented['series_id']
    _delete_project(table)
    audits = _series_audits(table)
    assert [(row['sk'], row['target'], row['threads_deleted'], row['actor']) for row in audits] == [
        (f'comment_series#p1#{series_id}', {'project_id': 'p1', 'series_id': series_id}, 2, OWNER_ACTOR)]
    assert [text for text in ('Owner note', 'Reviewer note', 'rev@partner.example') if text in str(audits)] == []


def test_a_series_only_the_registry_names_goes_too_and_a_neighbours_stays(table, commented):
    """Its documents already gone, the registry still names it; another project's id with ``p1`` as a prefix is never
    reached."""
    commented_series = commented['series_id']
    _seed_series(table, 'p1', LISTED_ONLY)
    _seed_series(table, NEIGHBOUR, NEIGHBOURS_SERIES)
    _delete_project(table)
    assert (_partitions(table), _listed(table)) == ([], [])
    assert (len(_partitions(table, NEIGHBOUR)), _listed(table, NEIGHBOUR)) == (2, [f'{NEIGHBOUR}#{NEIGHBOURS_SERIES}'])
    # One record per series of p1's own, each counting its threads only (not the pointer row).
    assert sorted((row['target']['series_id'], row['threads_deleted']) for row in _series_audits(table)) == sorted(
        [(commented_series, 2), (LISTED_ONLY, 1)])


def test_a_series_its_documents_name_goes_without_its_registry_row(table, commented):
    """A series made before 7.48.00 on a deployment whose backfill never ran: found through the project's documents."""
    table.delete_item(Key=deployment_series_registry_key('p1', commented['series_id']))
    _delete_project(table)
    assert _threads(table) == []


def test_a_delete_stopped_before_the_registry_row_finds_the_series_again_and_records_it_once(table, commented):
    """The registry row goes last: a stop right before it leaves the series listed, so the retry finishes it."""
    registry_key = deployment_series_registry_key('p1', commented['series_id'])
    real_delete = table.delete_item

    def registry_down(**kwargs: Any) -> Any:
        if kwargs.get('Key') == registry_key:
            raise RuntimeError('stopped')
        return real_delete(**kwargs)

    with patch.object(table, 'delete_item', side_effect=registry_down), pytest.raises(RuntimeError):
        _delete_project(table)
    assert (_threads(table), _listed(table)) == ([], [registry_key['sk']])
    _delete_project(table)
    # One record, with the first attempt's count (its threads, deleted by then).
    assert (_listed(table), [row['threads_deleted'] for row in _series_audits(table)]) == ([], [2])


@pytest.mark.usefixtures('commented')
def test_a_series_whose_record_cannot_be_written_keeps_its_threads(table):
    def series_record_down(*args: Any, **kwargs: Any) -> bool:
        if kwargs.get('kind') == 'comment_series':
            raise RuntimeError('audit down')
        return record_delete_once(*args, **kwargs)

    with patch('shared.comment_series_delete.record_delete_once', side_effect=series_record_down), \
            pytest.raises(RuntimeError):
        _delete_project(table)
    assert (len(_threads(table)), len(_listed(table))) == (2, 1)


def _late_thread(series_id: str) -> dict:
    return comments.thread_item(project_id='p1', series_id=series_id, document={'document_id': 'd1', 'version': 1},
                                author={'kind': 'reviewer', 'email': 'late@partner.example'}, text='Late note',
                                anchor=None, workspace=None)


@pytest.mark.parametrize('listed', [False, True], ids=['a-reviewer', 'a-persona-review-listed-already'])
def test_a_thread_written_while_the_delete_runs_is_refused_and_never_left_unlisted(table, commented, listed):
    """A writer that read the series' registry row before the delete removed it puts its thread in the window between
    the partition's read and the registry row's delete: the project's fence (set before) refuses it, so no thread
    outlives its registry row (an erasure by email would never find it)."""
    series_id = commented['series_id']
    registry_key = deployment_series_registry_key('p1', series_id)
    real_delete, refused = table.delete_item, []

    def writer_in_the_window(**kwargs: Any) -> Any:
        if kwargs.get('Key') == registry_key:
            try:
                comments.put_thread(table, _late_thread(series_id), workspace=None, series_listed=listed)
            except NotFoundError as error:
                refused.append(error)
        return real_delete(**kwargs)

    with patch.object(table, 'delete_item', side_effect=writer_in_the_window):
        _delete_project(table)
    assert (len(refused), _partitions(table), _listed(table)) == (1, [], [])


def _cancelled(code: str) -> ClientError:
    return ClientError({'Error': {'Code': 'TransactionCanceledException', 'Message': 'x'},
                        'CancellationReasons': [{'Code': code}, {'Code': 'None'}]}, 'TransactWriteItems')


def test_a_thread_put_cancelled_for_another_reason_is_raised_at_once(table):
    """Only a conflict is tried again: throttling (or anything else) is raised as it came, after one try."""
    calls = []

    def throttled(*_args: Any, **_kwargs: Any) -> None:
        calls.append(1)
        raise _cancelled('ThrottlingError')

    with patch.object(table.meta.client, 'transact_write_items', side_effect=throttled), pytest.raises(ClientError):
        comments.put_thread(table, _late_thread(LISTED_ONLY), workspace=None)
    assert len(calls) == 1


@pytest.mark.parametrize(('conflicts', 'written'), [pytest.param(2, True, id='twice-then-written'),
                                                    pytest.param(3, False, id='every-try-raised')])
def test_a_thread_put_meeting_a_meta_write_is_tried_again(table, conflicts, written):
    """Another write of the project's META at that moment cancels the transaction (nothing written): up to
    ``CONFLICT_TRIES`` tries, then the conflict is raised as it came."""
    real, calls = table.meta.client.transact_write_items, []

    def conflicting(*args: Any, **kwargs: Any) -> Any:
        calls.append(1)
        if len(calls) <= conflicts:
            raise _cancelled('TransactionConflict')
        return real(*args, **kwargs)

    item = _late_thread(LISTED_ONLY)
    with patch.object(table.meta.client, 'transact_write_items', side_effect=conflicting):
        if written:
            comments.put_thread(table, item, workspace=None)
        else:
            with pytest.raises(ClientError):
                comments.put_thread(table, item, workspace=None)
    assert (len(calls), [row['sk'] for row in _threads(table) if row['sk'] == item['sk']]) == (
        conflicts + 1 if written else comments.CONFLICT_TRIES, [item['sk']] if written else [])


def test_a_thread_of_a_live_project_with_no_meta_row_is_still_written(table):
    """The check is the delete's fence alone: a project the check cannot find answers elsewhere (its gate), as before."""
    try:
        comments.put_thread(table, {**_late_thread(LISTED_ONLY), 'project_id': 'p-none',
                                    'pk': f'DCOMMENTS#p-none#{LISTED_ONLY}'}, workspace=None)
        answer: object = 'written'
    except NotFoundError as refused:
        answer = refused
    rows = [row['sk'][:2] for row in _rows(table) if row['pk'] == f'DCOMMENTS#p-none#{LISTED_ONLY}']
    assert (answer, rows) == ('written', ['C#'])
