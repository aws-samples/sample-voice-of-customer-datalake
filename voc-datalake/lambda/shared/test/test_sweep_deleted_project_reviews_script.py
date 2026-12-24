"""scripts/projects/sweep_deleted_project_reviews.py (7.200.00): the links and threads deleted projects left, found by
the registries, listed in a dry run and removed with ``--apply`` in the project delete's order, each recorded.

A moto voc-projects: project ``gone`` (a tombstone) with a link (its registry row, its row, its series' pointer) and a
series with two threads; project ``never`` (no ``META``) with a listed series; project ``live`` with the same; and the
persona library's reserved container, never a project.
"""
from __future__ import annotations

from collections.abc import Iterator
from typing import Any
from unittest.mock import MagicMock, patch

import pytest
from moto import mock_aws

from shared.test.moto_tables import create_projects_table_with_type_index
from shared.test.repo_paths import load_module_from_path, repo_root

_SCRIPT = repo_root() / 'scripts' / 'projects' / 'sweep_deleted_project_reviews.py'
sweep = load_module_from_path('sweep_deleted_project_reviews', _SCRIPT)

SHARE = 'shr_' + '1' * 32
#: Who runs ``--apply`` (an id, never an email), and the actor its rows name.
OPERATOR = 'operator-sub-1'
ACTOR = {'sub': OPERATOR, 'kind': 'operator'}
SERIES = 'ser_' + 'a' * 24


def _project_with_reviews(table: Any, project_id: str, *, meta: dict | None, link: bool = False) -> None:
    if meta is not None:
        table.put_item(Item={'pk': f'PROJECT#{project_id}', 'sk': 'META', 'project_id': project_id, **meta})
    table.put_item(Item={'pk': 'COMMENT_SERIES_IDS', 'sk': f'{project_id}#{SERIES}', 'project_id': project_id,
                         'series_id': SERIES})
    for comment in ('c1', 'c2'):
        table.put_item(Item={'pk': f'DCOMMENTS#{project_id}#{SERIES}', 'sk': f'C#{comment}', 'comment_id': comment,
                             'text': 'A reviewer note', 'author': {'email': 'rev@partner.example'}})
    if link:
        table.put_item(Item={'pk': 'DOCSHARE_IDS', 'sk': SHARE, 'project_id': project_id, 'series_id': SERIES})
        table.put_item(Item={'pk': f'DOCSHARE#{SHARE}', 'sk': 'META', 'project_id': project_id})
        table.put_item(Item={'pk': f'DCOMMENTS#{project_id}#{SERIES}', 'sk': 'SHARE', 'share_id': SHARE})


@pytest.fixture
def table() -> Iterator[Any]:
    with mock_aws():
        projects = create_projects_table_with_type_index('projects')
        _project_with_reviews(projects, 'gone', meta={'status': 'deleted', 'deletion_started_at': 'x'}, link=True)
        _project_with_reviews(projects, 'never', meta=None)
        _project_with_reviews(projects, 'live', meta={'name': 'Live'})
        _project_with_reviews(projects, 'company_personas', meta=None)
        yield projects


def _rows(table: Any) -> list[dict]:
    return table.scan(ConsistentRead=True)['Items']


def _names(row: dict) -> set[str | None]:
    return {row.get('project_id'), *row['pk'].split('#'), *row['sk'].split('#')}


def _of(table: Any, project_id: str) -> list[tuple[str, str]]:
    """Every row naming the project in its keys or its ``project_id``, but its own ``META`` and the audit rows."""
    return sorted((row['pk'], row['sk']) for row in _rows(table)
                  if project_id in _names(row) and row['pk'] not in ('AUDIT#delete', f'PROJECT#{project_id}'))


def test_the_dry_run_lists_the_deleted_projects_leftovers_and_writes_nothing(table):
    before = _rows(table)
    found = sweep.run(table, apply=False)
    assert [(p.project_id, len(p.links), p.live_link_rows, p.threads) for p in found] == [
        ('gone', 1, 1, {SERIES: 2}), ('never', 0, 0, {SERIES: 2})]
    assert _rows(table) == before
    assert 'would remove' in sweep.summary(found, apply=False)


def test_apply_removes_them_and_leaves_the_live_project_and_the_container_alone(table):
    live, container = _of(table, 'live'), _of(table, 'company_personas')
    sweep.run(table, apply=True, operator=OPERATOR, include_missing_meta=True)
    assert (_of(table, 'gone'), _of(table, 'never')) == ([], [])
    assert (_of(table, 'live'), _of(table, 'company_personas')) == (live, container)


def test_a_project_with_no_meta_is_only_listed_without_the_flag(table):
    """It may be a project a bundle import is writing (its series listed before its META): never touched unasked."""
    never = _of(table, 'never')
    found = sweep.run(table, apply=True, operator=OPERATOR, report=lambda _line: None)
    assert ([p.meta_missing for p in found], _of(table, 'never'), _of(table, 'gone')) == ([False, True], never, [])
    assert table.get_item(Key={'pk': 'PROJECT#never', 'sk': 'META'}).get('Item') is None
    assert 'only with --include-missing-meta' in sweep.summary(found, apply=True)


def test_each_removal_is_recorded_once_by_the_sweep_without_the_links_id(table):
    sweep.run(table, apply=True, operator=OPERATOR, include_missing_meta=True)
    audits = [row for row in _rows(table) if row['pk'] == 'AUDIT#delete']
    assert sorted((row['kind'], row['target'].get('project_id'), row.get('threads_deleted')) for row in audits) == [
        ('comment_series', 'gone', 2), ('comment_series', 'never', 2), ('project', 'never', None),
        ('review_link', 'gone', None)]
    assert {(row['reason'], row['actor']['sub'], row['actor']['kind']) for row in audits} == {
        (sweep.SWEEP_REASON, OPERATOR, 'operator')}
    assert SHARE not in str(audits)


def test_a_project_with_no_meta_is_fenced_first_so_a_late_thread_is_refused(table):
    """Its tombstone ``META`` is put before anything goes; a thread put after it is refused (never left unlisted), and
    a tombstone already there is kept as it is."""
    from shared import document_comments as comments
    from shared.exceptions import NotFoundError

    gone_before = table.get_item(Key={'pk': 'PROJECT#gone', 'sk': 'META'})['Item']
    sweep.run(table, apply=True, operator=OPERATOR, include_missing_meta=True, report=lambda _line: None)
    never = table.get_item(Key={'pk': 'PROJECT#never', 'sk': 'META'})['Item']
    assert (never['status'], never['swept_reason']) == ('deleted', sweep.SWEEP_REASON)
    assert table.get_item(Key={'pk': 'PROJECT#gone', 'sk': 'META'})['Item'] == gone_before
    late = comments.thread_item(project_id='never', series_id=SERIES, document={'document_id': 'd1', 'version': 1},
                                author={'kind': 'reviewer'}, text='late', anchor=None, workspace=None)
    with pytest.raises(NotFoundError):
        comments.put_thread(table, late, workspace=None, series_listed=True)
    assert _of(table, 'never') == []


def test_a_meta_written_between_the_read_and_the_fence_is_never_replaced_and_its_project_kept(table):
    """A live ``META`` that appeared after ``find`` (an import writing it, say) is kept as it is (the fence is put only
    if absent), and its project's links and threads are not swept: it is reported skipped."""
    found = sweep.find(table)
    imported = {'pk': 'PROJECT#never', 'sk': 'META', 'project_id': 'never', 'name': 'Imported'}
    table.put_item(Item=imported)
    kept, lines = _of(table, 'never'), []
    sweep.sweep(table, [p for p in found if p.project_id == 'never'], ACTOR, report=lines.append)
    assert table.get_item(Key={'pk': 'PROJECT#never', 'sk': 'META'})['Item'] == imported
    assert (_of(table, 'never'), lines) == (kept, ['never: skipped (its META appeared since the read, a live project)'])


def test_a_fence_whose_audit_row_failed_gets_it_from_the_next_run(table):
    """The tombstone goes first, then its row: a run stopped between them leaves a tombstone the next run reads as
    one; that run writes the row (put if absent) for a tombstone the sweep put."""
    real = sweep._record_the_fence
    with patch.object(sweep, '_record_the_fence', side_effect=RuntimeError('audit down')), pytest.raises(RuntimeError):
        sweep.run(table, apply=True, operator=OPERATOR, include_missing_meta=True, report=lambda _line: None)
    assert 'Item' not in table.get_item(Key={'pk': 'AUDIT#delete', 'sk': 'project#never'})
    with patch.object(sweep, '_record_the_fence', side_effect=real) as recorded:
        sweep.run(table, apply=True, operator=OPERATOR, include_missing_meta=True, report=lambda _line: None)
    assert [call.args[1] for call in recorded.call_args_list] == ['never']
    assert 'Item' in table.get_item(Key={'pk': 'AUDIT#delete', 'sk': 'project#never'})


def test_a_project_skipped_as_live_is_not_counted_as_removed(table):
    found = sweep.find(table)
    table.put_item(Item={'pk': 'PROJECT#never', 'sk': 'META', 'project_id': 'never', 'name': 'Imported'})
    sweep.sweep(table, found, ACTOR, report=lambda _line: None)
    assert sweep.summary(found, apply=True, include_missing_meta=True).splitlines()[-2:] == [
        '1 deleted project(s); removed 1 link(s) and 2 thread(s) in 1 series',
        '1 project(s) skipped: their META appeared since the read (live)']


def test_the_fence_is_a_finished_delete_with_its_time(table):
    """So a later admin retry of the project's delete reads a usable ``deleted_at`` (api/projects.py)."""
    assert sweep.fence(table, 'never', ACTOR) is True
    meta = table.get_item(Key={'pk': 'PROJECT#never', 'sk': 'META'})['Item']
    assert (meta['status'], meta['deleted_at'] == meta['deletion_started_at']) == ('deleted', True)
    row = table.get_item(Key={'pk': 'AUDIT#delete', 'sk': 'project#never'})['Item']
    assert (row['reason'], row['actor']) == (sweep.SWEEP_REASON, ACTOR)


def test_apply_reports_each_project_as_it_is_done_with_what_it_removed(table):
    lines: list[str] = []
    sweep.run(table, apply=True, operator=OPERATOR, include_missing_meta=True, report=lines.append)
    assert lines == ['gone: removed 1 link(s) and 2 thread(s)', 'never: removed 0 link(s) and 2 thread(s)']


def test_a_second_run_finds_nothing_and_writes_nothing(table):
    sweep.run(table, apply=True, operator=OPERATOR, include_missing_meta=True)
    after = _rows(table)
    assert sweep.run(table, apply=True, operator=OPERATOR, include_missing_meta=True) == []
    assert _rows(table) == after


@pytest.mark.parametrize(('argv', 'outputs', 'expected'), [
    pytest.param(['--projects-table', 'named'], [], 'named', id='the-flag'),
    pytest.param([], [{'OutputKey': 'Other', 'OutputValue': 'x'}, {'OutputKey': 'ProjectsTableName',
                                                                    'OutputValue': 'from-stack'}], 'from-stack',
                 id='the-stack-output'),
])
def test_the_table_is_the_flag_else_the_core_stacks_output(argv, outputs, expected, monkeypatch):
    monkeypatch.delenv('PROJECTS_TABLE', raising=False)
    stacks = MagicMock()
    stacks.describe_stacks.return_value = {'Stacks': [{'Outputs': outputs}]}
    assert sweep.one_off_cli.table_name(sweep.parse_args(argv), stacks) == expected


def test_a_stack_without_the_output_stops_the_run(monkeypatch):
    monkeypatch.delenv('PROJECTS_TABLE', raising=False)
    stacks = MagicMock()
    stacks.describe_stacks.return_value = {'Stacks': [{'Outputs': []}]}
    with pytest.raises(SystemExit, match='ProjectsTableName'):
        sweep.one_off_cli.table_name(sweep.parse_args([]), stacks)


@pytest.mark.parametrize(('include', 'last_lines'), [
    pytest.param(True, ['2 deleted project(s); removed 1 link(s) and 4 thread(s) in 2 series'], id='with-the-flag'),
    pytest.param(False, ['1 deleted project(s); removed 1 link(s) and 2 thread(s) in 1 series',
                         '1 project(s) with no META listed, not removed (--include-missing-meta)'], id='without-it'),
])
def test_the_summary_counts_what_was_swept_and_names_no_link_id(table, include, last_lines):
    found = sweep.find(table)
    text = sweep.summary(found, apply=True, include_missing_meta=include)
    assert text.splitlines()[-len(last_lines):] == last_lines
    assert SHARE not in text


def test_a_run_stopped_midway_and_run_again_records_each_removal_once(table):
    """Stopped after the first project's link, before any series: the second run finishes, no record twice."""
    with patch.object(sweep, 'delete_deployment_series', side_effect=RuntimeError('stopped')), \
            pytest.raises(RuntimeError):
        sweep.run(table, apply=True, operator=OPERATOR, include_missing_meta=True)
    sweep.run(table, apply=True, operator=OPERATOR, include_missing_meta=True)
    audits = [row['sk'] for row in _rows(table) if row['pk'] == 'AUDIT#delete']
    assert sorted(audits) == sorted({'comment_series#gone#' + SERIES, 'comment_series#never#' + SERIES,
                                     'project#never', 'review_link#' + sweep.ProjectLink(SHARE, SERIES).digest})
