"""voc-retention: an erasure by email takes the erased address out of what a person typed on an engineering run's
history (8.00.00, stream A5; TENETS.md D1, D5; jobs/retention/engineering_actors.py ``ROW_TEXT``).

In moto, a run another person (Oscar) started and ended, on which he sent a signal with a note and blocked a task with a
reason, each naming the erased address:

- since 8.00.00 the texts are note rows of the run's partition (``NOTE#…``, engineering/run_history.py): the erasure
  reaches the run by them and rewrites each without the address, the words around it kept; the history rows, audit
  rows in the run's audit partition, are left exactly as written;
- on a run of before 8.00.00 the same texts are inline on its ``RUNLOG#`` and ``TASKLOG#`` rows: rewritten there;
- a rerun finds nothing left.
"""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Final

from engineering.connectors.identity import DEFAULT_WORKSPACE as ENGINEERING_WORKSPACE
from engineering.run_history import history_pk
from engineering.test.run_history_rows import as_before_8_00
from jobs.retention.test import test_engineering_erasure as erasure
from jobs.retention.test.test_engineering_actor_erasure import (
    NOVEMBER,
    RUN_ENDED,
    _board,
    _rows,
    _started,
    dana_and_oscar,
)
from jobs.retention.test.test_engineering_erasure import ADDRESS, SECOND_JOB, _erase
from jobs.retention.test.test_radar_people_fields import _job

engineering = erasure.engineering   # (voc-engineering, voc-agents and the user pool: the fixture)

SIGNAL_NOTE: Final = f'Holding: {ADDRESS} asked for a smaller change'
BLOCK_REASON: Final = f'Wrong repository, see {ADDRESS.upper()}'
CLEANED: Final = ('Holding: [removed] asked for a smaller change', 'Wrong repository, see [removed]')
FREE_TEXT: Final = 'free_text_redacted'


def _oscar_s_run(eng: Mapping[str, Any], oscar: str) -> str:
    """The run Oscar started, signalled with a note, blocked a task of with a reason, then stopped; the task's id."""
    store = _started(eng, RUN_ENDED, oscar)
    store.record_signal(RUN_ENDED, 'pause', actor=oscar, now=NOVEMBER + 60, note=SIGNAL_NOTE)
    board = _board(eng)
    task = board.post(ENGINEERING_WORKSPACE, RUN_ENDED, role='fixer', title='Fix the export', spec={'issue': 1},
                      parent_task='', priority=0, actor='coordinator-1').task
    board.block(ENGINEERING_WORKSPACE, RUN_ENDED, task.task_id, reason=BLOCK_REASON, actor=f'human:{oscar}')
    store.end(RUN_ENDED, 'stopped', now=NOVEMBER + 180, actor=oscar, reason='stopped now from the run monitor')
    return task.task_id


def _history(eng: Mapping[str, Any]) -> list[dict[str, Any]]:
    return eng['engineering'].query(KeyConditionExpression='pk = :pk', ExpressionAttributeValues={
        ':pk': history_pk(ENGINEERING_WORKSPACE, RUN_ENDED)})['Items']


def _texts(rows: Mapping[str, Mapping[str, Any]], task_id: str) -> tuple[str, str]:
    """The signal's note and the block's reason: on their note rows, or (a run of before 8.00.00) inline."""
    notes = {sk.split('#', 2)[1]: row['note'] for sk, row in rows.items() if sk.startswith('NOTE#')}
    if notes:
        return str(notes['RUNLOG']), str(notes['TASKLOG'])
    signal = next(row['note'] for sk, row in rows.items() if sk.startswith('RUNLOG#') and row.get('kind') == 'signal')
    block = next(row['reason'] for sk, row in rows.items() if sk.startswith(f'TASKLOG#{task_id}#')
                 and row.get('op') == 'block')
    return str(signal), str(block)


class TestTheTypedNotesOfARun:
    def test_a_run_of_since_8_00_00_loses_the_address_from_its_note_rows_its_history_left(
            self, aws, engineering, worker_context):
        _dana, oscar = dana_and_oscar(engineering)
        task_id = _oscar_s_run(engineering, oscar)
        history = _history(engineering)
        assert _texts(_rows(engineering, RUN_ENDED), task_id) == (SIGNAL_NOTE, BLOCK_REASON)

        assert _erase(aws, worker_context)['status'] == 'completed'

        assert _texts(_rows(engineering, RUN_ENDED), task_id) == CLEANED
        assert _history(engineering) == history   # (audit rows: never written)
        assert _job(aws)[FREE_TEXT] == 2

    def test_a_run_of_before_8_00_00_loses_it_from_its_inline_note_and_reason(self, aws, engineering, worker_context):
        _dana, oscar = dana_and_oscar(engineering)
        task_id = _oscar_s_run(engineering, oscar)
        as_before_8_00(engineering['engineering'], RUN_ENDED)
        rows = _rows(engineering, RUN_ENDED)
        assert (_texts(rows, task_id), [sk for sk in rows if sk.startswith('NOTE#')]) == (
            (SIGNAL_NOTE, BLOCK_REASON), [])

        assert _erase(aws, worker_context)['status'] == 'completed'

        after = _rows(engineering, RUN_ENDED)
        assert _texts(after, task_id) == CLEANED
        # Only the texts moved: every other attribute of every row is as it was (Oscar named as before).
        assert {sk: {k: v for k, v in row.items() if k not in ('note', 'reason')} for sk, row in after.items()} == {
            sk: {k: v for k, v in row.items() if k not in ('note', 'reason')} for sk, row in rows.items()}
        assert _job(aws)[FREE_TEXT] == 2

    def test_a_rerun_finds_nothing_left(self, aws, engineering, worker_context):
        _dana, oscar = dana_and_oscar(engineering)
        _oscar_s_run(engineering, oscar)
        _erase(aws, worker_context)
        once = _rows(engineering, RUN_ENDED)

        _erase(aws, worker_context, job_id=SECOND_JOB)

        assert (_rows(engineering, RUN_ENDED), _job(aws, SECOND_JOB).get(FREE_TEXT, 0)) == (once, 0)

