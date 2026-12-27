"""An erasure reads again what a late write or an index's lag could have kept from its first walk (8.00.00, G96;
TENETS.md D5).

- A workspace's item walk (item_walk.py): once it reaches its end it reads once more, after a short settle, the id
  partition (by source id) or yesterday's and today's day partitions (the day walk), so a review written, or reaching
  the index, after its partition was read is erased too.
- The projects walk (project_people.py): once a scope's projects, libraries and pin forms are done, its comment series
  are read once more, so a thread written to a series after its walk is de-identified too.
"""
from __future__ import annotations

from datetime import UTC, date, datetime
from typing import Any
from unittest.mock import patch

import pytest

from jobs.retention import handler, item_walk, project_people
from jobs.retention.test.conftest import BUCKET, PROJECTS_TABLE, days_ago
from jobs.retention.test.test_named_workspace_erasure import _job
from jobs.retention.test.test_project_erasure import (
    DEP_LIVE,
    LIVE,
    REVIEWER,
    SERIES,
    A,
    _run,
    _seed,
    _seed_deployment,
    _tables,
    _threads,
)
from jobs.retention.test.test_workspace_erasure import WS, _items, put_workspace_feedback
from jobs.retention.test.test_workspace_index_walk import _IndexQueries, _meta, _no_scan, _put
from shared import document_comments as comments
from shared.feedback_keys import feedback_item_id
from shared.indexes import FEEDBACK_BY_DATE_INDEX, FEEDBACK_BY_ID_INDEX
from shared.test.off_the_role import as_the_test
from shared.ws_repo import WorkspaceScope

JANE = 'Jane Doe'


@pytest.fixture
def projects_env(monkeypatch):
    monkeypatch.setenv('PROJECTS_TABLE', PROJECTS_TABLE)


def _today() -> date:
    return datetime.now(UTC).date()


def _after_query(number: int, write: Any) -> Any:
    """An ``_IndexQueries`` hook (each test reads one index) that runs ``write``, as another writer than the retention
    role, right after the ``number``-th Query."""
    seen: list[int] = []

    def after(_answer: dict) -> None:
        seen.append(1)
        if len(seen) == number:
            as_the_test(write)

    return after


class TestTheItemWalkReadsAgainAtItsEnd:
    def test_a_review_written_to_today_after_the_walk_read_it_is_erased_by_the_re_read(self, aws, worker_context):
        _meta(aws, created_days_ago=0)
        first = _put(aws, WS, 'web', 'early', day=days_ago(0), author=JANE)
        late: list[tuple[str, str]] = []

        def write_late() -> None:
            late.append(_put(aws, WS, 'web', 'late', day=days_ago(0), author=JANE))

        # The first pass reads yesterday, then today (the 2nd day Query); the late review lands right after.
        with _no_scan(), _IndexQueries(after=_after_query(2, write_late)) as queries:
            result = handler.handle_event(_job(aws, 'author', JANE), worker_context)

        assert result['status'] == 'completed'
        assert late
        assert not {first, *late} & _items(aws)
        assert result['deleted_workspace_items'] == 2
        days = [partition for index, partition, _ in queries.sent if index == FEEDBACK_BY_DATE_INDEX]
        assert days == [f'WS#{WS}#DATE#{days_ago(n)}' for n in (1, 0, 1, 0)]

    def test_by_source_id_a_copy_reaching_the_id_partition_late_is_erased_by_the_re_read(self, aws, worker_context):
        _meta(aws)
        own = _put(aws, WS, 'tickets', '12345')
        partition = f'WS#{WS}#FEEDBACK#{feedback_item_id("tickets", "12345")}'

        def write_late() -> None:
            put_workspace_feedback(aws, WS, 'late-copy', 'tickets', source_id='12345', gsi4pk=partition)

        with _no_scan(), _IndexQueries(after=_after_query(1, write_late)) as queries:
            result = handler.handle_event(_job(aws, 'source_id', '12345', source='tickets'), worker_context)

        assert result['status'] == 'completed'
        assert not {own, (f'WS#{WS}#SOURCE#tickets', 'FEEDBACK#late-copy')} & _items(aws)
        assert [index for index, _partition, _ in queries.sent] == [FEEDBACK_BY_ID_INDEX] * 2

    def test_the_re_read_settles_once_a_job(self, aws, worker_context):
        _meta(aws)
        _put(aws, WS, 'web', 's1', author=JANE)

        with _no_scan(), patch.object(item_walk.time, 'sleep') as sleep:
            result = handler.handle_event(_job(aws, 'author', JANE), worker_context)

        assert result['status'] == 'completed'
        sleep.assert_called_once_with(item_walk.RECHECK_SETTLE_SECONDS)

    @pytest.mark.parametrize('cursor', [{'recheck': 'yes'}, {'recheck': True, 'pk': 'x', 'sk': 'y'}])
    def test_a_malformed_re_read_cursor_fails_the_job(self, cursor):
        with pytest.raises(ValueError, match='not the one its job reads'):
            item_walk.index_walk({'field': 'author'}, JANE, object(), object(), WorkspaceScope(WS), cursor, _today(), 3)


def _late_thread(aws, project_id: str, scope: WorkspaceScope | None) -> None:
    """A reviewer's thread written to the project's series after the walk read it."""
    thread = comments.thread_item(project_id=project_id, series_id=SERIES['series_id'],
                                  document={'document_id': 'doc_1', 'version': 1},
                                  author=comments.reviewer_author(REVIEWER, 'Rae'), text='Late note', anchor=None,
                                  workspace=scope)
    comments.put_thread(aws['projects'], thread, workspace=scope)


@pytest.mark.usefixtures('projects_env')
class TestTheProjectsWalkReadsItsSeriesAgain:
    def test_a_thread_written_after_its_series_was_walked_is_deidentified(self, aws):
        _seed(aws)
        _seed_deployment(aws)
        real = project_people.ProjectPeopleEraser._library_step
        written: list[str] = []

        def library_step(eraser: Any, scope: WorkspaceScope | None, at: dict[str, Any]) -> dict[str, Any]:
            # The scope's series were walked before its persona library: a thread lands in one of them now.
            name = 'deployment' if scope is None else scope.ws
            if name not in written and (scope is None or scope.ws == A.ws):
                written.append(name)
                as_the_test(lambda: _late_thread(aws, DEP_LIVE if scope is None else LIVE, scope))
            return real(eraser, scope, at)

        run, cursor = _run(), None
        eraser = project_people.ProjectPeopleEraser(run, _tables(aws), REVIEWER, aws['s3'], BUCKET)
        with patch.object(project_people.ProjectPeopleEraser, '_library_step', library_step):
            for _step in range(5000):
                cursor = eraser.step(cursor)
                if cursor is None:
                    break

        assert cursor is None
        assert sorted(written) == sorted(['deployment', A.ws])
        for project_id, scope in ((DEP_LIVE, None), (LIVE, A)):
            [late] = [row for row in _threads(aws, project_id, scope) if row['text'] == 'Late note']
            assert 'email' not in late['author']
            assert 'email_digest' not in late['author']

    def test_a_carried_re_read_of_the_wrong_shape_fails_the_step(self, aws):
        eraser = project_people.ProjectPeopleEraser(_run(), _tables(aws), REVIEWER, aws['s3'], BUCKET)
        done = {'links_done': True, 'registry_done': True, 'library': True, 'documents_library_done': True,
                'pin_forms_done': True}
        with pytest.raises(ValueError, match='series re-read'):
            eraser._series_recheck_step(A, {**done, project_people.SERIES_RECHECK: {'refs': []}})
