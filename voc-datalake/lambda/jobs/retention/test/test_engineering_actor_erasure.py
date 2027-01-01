"""voc-retention: an erasure by email de-identifies the engineering runs the person started or acted on (7.499.00;
TENETS.md D5, the owner's decision of 2026-12-08, option C: D5's exception over D4's history for the person's id only;
jobs/retention/engineering_actors.py, in board_ballots.py's walk of the deployment's scope).

End to end in moto, with voc-engineering as ``-c engineeringAgents=true`` configures it, the runs written by the
engineering runtime's own stores (runtime/runs.py ``RunStore``, board/store.py ``BoardStore``, flow/record.py):

- an ended run the person started, signalled, stopped, restarted and acted on in its board: its META's ``started_by``
  and ``stop_requested_by``, every ``RUNLOG#`` row's ``actor`` (its status changes and its signals), its board's history
  (``TASKLOG#``), a task's ``posted_by``, ``updated_by`` and a held lease, its ``GO#person``, a direction, a step's
  decision, its restart's ``CHILD#`` row and its reactions ask (``REACTIONS_ASK``) name the erased marker,
  ``erased:person`` (``human:erased:person`` where the board writes a person's id), every other attribute kept: the
  statuses, the times and the order (the keys) stay; the child run's ``parent.by``, on its META and its runs list row,
  too;
- another person's run is left as it is, a rerun finds nothing, a workspace's own erasure reaches no engineering run;
- a run still under way is left as it is (the runtime still reads its starter and its Stop's asker) and counted, and
  the job reads not complete (``engineering_runs_complete`` false since 7.526.00, ``board_ballots_complete`` before:
  the rerun rule's), so the erasure is run again once it ends;
- the marker is never a person's subject: the dial reads it as no person (Human-driven) without a read;
- every call the walk sends is one lib/stacks/retention-engineering-actors.ts grants (on retention-worker.ts' run
  partitions), asking for nothing back.
"""
from __future__ import annotations

from collections.abc import Mapping
from datetime import UTC, datetime
from typing import Any, Final
from unittest.mock import patch

from engineering.board import directions
from engineering.board.store import BoardStore
from engineering.connectors.dial import NOT_SET, WaysOfWorking
from engineering.connectors.identity import DEFAULT_WORKSPACE as ENGINEERING_WORKSPACE
from engineering.flow.record import decision_item
from engineering.learning.reactions import ReactionsStore
from engineering.run_history import history_pk
from engineering.runtime import runs as engineering_runs
from engineering.runtime.restart import child_rows
from engineering.test.run_history_rows import as_before_8_00
from jobs.retention import engineering_lineage, handler
from jobs.retention.test import test_engineering_erasure as erasure
from jobs.retention.test.people_records_support import matches, named, recorded
from jobs.retention.test.test_engineering_erasure import (
    ADDRESS,
    ENGINEERING_TABLE,
    OTHER_ADDRESS,
    RETENTION_WORKER,
    SECOND_JOB,
    _account,
    _erase,
    _ts_list,
    _ts_partitions,
)
from jobs.retention.test.test_named_workspace_erasure import _job as workspace_job
from jobs.retention.test.test_project_erasure import _list_workspace
from jobs.retention.test.test_radar_people_fields import _job
from jobs.retention.test.test_workspace_erasure import WS

engineering = erasure.engineering   # (voc-engineering, voc-agents and the user pool: the fixture)

ERASED: Final = 'erased:person'
ERASED_ON_THE_BOARD: Final = f'human:{ERASED}'
CLEARED: Final = 'engineering_actors_cleared'
UNDER_WAY: Final = 'engineering_runs_under_way'
ACTORS_POLICY: Final = RETENTION_WORKER.with_name('retention-engineering-actors.ts')
RUN_ENDED, RUN_THEIRS, RUN_LIVE, RUN_DECEMBER = ('01JE0000000000000000000001', '01JE0000000000000000000002',
                                                 '01JE0000000000000000000003', '01JE0000000000000000000004')
NOVEMBER: Final = int(datetime(2026, 11, 21, 9, 0, tzinfo=UTC).timestamp())
DECEMBER: Final = int(datetime(2026, 12, 1, 9, 0, tzinfo=UTC).timestamp())
STEP: Final = 'review'
#: The job row's field the rerun rule reads for this walk (runs.py ``board_ballots_fields``; its own since 7.526.00).
COMPLETE: Final = 'engineering_runs_complete'


def _child_of(run_id: str) -> str:
    """The run id of ``run_id``'s restart (a ULID of its own)."""
    return f'{run_id[:-2]}C{run_id[-1]}'


def dana_and_oscar(engineering: Mapping[str, Any]) -> tuple[str, str]:
    """Two people's accounts, the erased one's (``ADDRESS``, dana) and another's (oscar): their subs."""
    return (_account(engineering, ADDRESS, username='dana'),
            _account(engineering, OTHER_ADDRESS, username='oscar'))


def _board(eng: Mapping[str, Any]) -> BoardStore:
    return BoardStore(eng['client'], ENGINEERING_TABLE, new_id=lambda: '01JE00000000000000000000TK',
                      now=lambda: datetime(2026, 11, 21, 10, 0, tzinfo=UTC))


def _started(eng: Mapping[str, Any], run_id: str, sub: str, at: int = NOVEMBER) -> engineering_runs.RunStore:
    """A run ``sub`` started (the Agents API's start: META's ``started_by``, its first ``RUNLOG#`` row)."""
    store = engineering_runs.RunStore(eng['engineering'])
    store.start(run_id, caps=engineering_runs.RunCaps(max_tasks=5), now=at, goal='Fix the export', actor=sub)
    return store


def _ended_by(eng: Mapping[str, Any], run_id: str, sub: str, at: int = NOVEMBER) -> None:
    """A run ``sub`` started, gave a go, a direction and a signal to, decided a step of, held a task of, asked the
    reactions of, stopped and restarted (the child ended too): every place the runtime records them on the run."""
    store = _started(eng, run_id, sub, at)
    person = f'human:{sub}'
    board = _board(eng)
    board.person_go(ENGINEERING_WORKSPACE, run_id, actor=person)
    directions.write(eng['client'], ENGINEERING_TABLE, ENGINEERING_WORKSPACE, run_id, 'Keep the export small',
                     by=person, at='2026-11-21T09:01:00Z')
    ReactionsStore(eng['client'], ENGINEERING_TABLE, now=lambda: datetime(2026, 11, 21, 9, 3, tzinfo=UTC)).claim_ask(
        ENGINEERING_WORKSPACE, run_id, sub)
    store.record_signal(run_id, 'pause', actor=sub, now=at + 60, note='hold on')
    eng['engineering'].put_item(Item=decision_item(engineering_runs.run_pk(run_id), STEP, actor=sub,
                                                   at='2026-11-21T09:02:00Z', nonce='00aa11bb'))
    eng['engineering'].put_item(Item={'pk': engineering_runs.run_pk(run_id), 'sk': 'TASK#01JE00000000000000000000HD',
                                      'task_id': '01JE00000000000000000000HD', 'state': 'needs_human', 'role': 'fixer',
                                      'posted_by': person, 'updated_by': person, 'lease_agent': person,
                                      'attempt': 1})
    store.request_stop(run_id, mode=engineering_runs.STOP_NOW, now=at + 120, actor=sub)
    store.end(run_id, 'stopped', now=at + 180, actor=sub, reason='stopped now from the run monitor')
    board.close_for_stop(ENGINEERING_WORKSPACE, run_id, actor=person, reason='stopped now from the run monitor')
    _restarted(store, run_id, sub, at + 240)


def _restarted(store: engineering_runs.RunStore, parent: str, sub: str, at: int, child: str | None = None) -> None:
    """``parent`` restarted by ``sub`` as ``child`` (``_child_of(parent)`` by default; runtime/handler.py
    ``restart_run``: the child's META and list row keep ``parent``, the parent's partition the ``CHILD#`` row), and the
    child ended."""
    child, when = child or _child_of(parent), '2026-11-21T09:04:00Z'
    store.start(child, caps=engineering_runs.RunCaps(max_tasks=5), now=at, goal='Fix the export', actor=sub,
                parent={'run_id': parent, 'mode': 'resume', 'by': sub, 'at': when},
                extra=child_rows(parent, child, mode='resume', actor=sub, at=when, inherited=(), fanned={}))
    store.end(child, 'done', now=at + 60, actor=sub)


def _rows(eng: Mapping[str, Any], run_id: str) -> dict[str, dict[str, Any]]:
    """Every row of the run's partition, by its sort key."""
    found = eng['engineering'].query(KeyConditionExpression='pk = :pk',
                                     ExpressionAttributeValues={':pk': engineering_runs.run_pk(run_id)})['Items']
    return {str(row['sk']): row for row in found}


def assert_left_under_way(aws: Mapping[str, Any], eng: Mapping[str, Any], context: Any, run_id: str) -> None:
    """The deployment's erasure of the address completes and leaves the run under way as it was, counted: the job
    says the engineering runs are not complete."""
    before = _rows(eng, run_id)

    assert _erase(aws, context)['status'] == 'completed'

    assert _rows(eng, run_id) == before
    assert (_job(aws).get(UNDER_WAY), _job(aws).get(COMPLETE)) == (1, False)


#: Where the runtime records a person on a run, and the attributes that name them there.
_PERSON_PLACES: Final = (('META', ('started_by', 'stop_requested_by')), ('RUNLOG#', ('actor',)),
                         ('TASKLOG#', ('actor',)), ('TASK#', ('updated_by', 'lease_agent')), ('GO#', ('by',)),
                         ('STEP#', ('by',)), ('DIRECTION#', ('by',)), ('CHILD#', ('by',)),
                         ('REACTIONS_ASK', ('by',)))


def _naming(rows: Mapping[str, Mapping[str, Any]], sub: str) -> list[tuple[str, str]]:
    """Each (row, attribute) of ``rows`` whose value is ``sub`` or the board's ``human:{sub}``."""
    return sorted((sk, name) for sk, row in rows.items() for name, value in row.items()
                  if name not in ('pk', 'sk') and value in (sub, f'human:{sub}'))


def _granted(constant: str) -> set[str]:
    """The strings a list of retention-engineering-actors.ts names."""
    return set(_ts_list(ACTORS_POLICY.read_text(encoding='utf-8'), constant))


def _partition(request: Mapping[str, Any]) -> str:
    """The partition a request names: its key's, or the ``WS#…`` value its key condition is given."""
    key = request.get('Key')
    if key:
        return str(key['pk']['S'])
    values = [str(value.get('S', '')) for value in (request.get('ExpressionAttributeValues') or {}).values()]
    return next((value for value in values if value.startswith('WS#')), '')


class TestAnEndedRunThePersonActedOn:
    def test_every_place_naming_them_names_the_marker_and_nothing_else_moves(self, aws, engineering,
                                                                             worker_context):
        dana = _account(engineering, ADDRESS, username='dana')
        _ended_by(engineering, RUN_ENDED, dana)
        # (a run of before 8.00.00: its history rows in its own partition, where the erasure rewrites them)
        for run_id in (RUN_ENDED, _child_of(RUN_ENDED)):
            as_before_8_00(engineering['engineering'], run_id)
        before = _rows(engineering, RUN_ENDED)
        places = _naming(before, dana)
        assert {next(prefix for prefix, _ in _PERSON_PLACES if sk.startswith(prefix)) for sk, _ in places} == {
            prefix for prefix, _ in _PERSON_PLACES}

        assert _erase(aws, worker_context)['status'] == 'completed'

        expected = {sk: dict(row) for sk, row in before.items()}
        for sk, name in places:
            expected[sk][name] = ERASED_ON_THE_BOARD if str(before[sk][name]).startswith('human:') else ERASED
        # Every row stays, with its keys (the order), statuses and times; only the person's id is the marker.
        assert _rows(engineering, RUN_ENDED) == expected
        assert [row['status'] for _, row in sorted(expected.items()) if row.get('kind') == 'run_status'] == [
            'active', 'stopped']
        # (and the child's: its own starter and status rows, and its restarter on its META and its list row)
        child = _naming(_rows(engineering, _child_of(RUN_ENDED)), ERASED)
        assert _job(aws).get(CLEARED) == len(places) + len(child) + 2
        assert UNDER_WAY not in _job(aws)

    def test_a_run_of_since_8_00_00_keeps_its_history_rows_as_written_and_its_actor_rows_name_the_marker(
            self, aws, engineering, worker_context):
        """(8.00.00, streams A5 and R3A) Its ``RUNLOG#`` and ``TASKLOG#`` rows are audit rows in its audit partition
        that name nobody (the owner's option C: the history says a person did each thing and when, never who): who
        made each change is its ``ACTOR#`` row in the run's partition, which the walk rewrites to the marker; the
        audit rows are never written, and no row anywhere still names the person."""
        dana = _account(engineering, ADDRESS, username='dana')
        _ended_by(engineering, RUN_ENDED, dana)
        history = {'pk': history_pk(ENGINEERING_WORKSPACE, RUN_ENDED)}
        kept = engineering['engineering'].query(KeyConditionExpression='pk = :pk',
                                                ExpressionAttributeValues={':pk': history['pk']})['Items']
        assert {str(row['sk']).split('#', 1)[0] for row in kept} == {'RUNLOG', 'TASKLOG'}
        assert all('actor' not in row and 'actor_sk' in row for row in kept)
        named = [sk for sk, name in _naming(_rows(engineering, RUN_ENDED), dana) if sk.startswith('ACTOR#')]
        assert {sk.split('#', 2)[1] for sk in named} == {'RUNLOG', 'TASKLOG'}

        assert _erase(aws, worker_context)['status'] == 'completed'

        assert engineering['engineering'].query(KeyConditionExpression='pk = :pk',
                                                ExpressionAttributeValues={':pk': history['pk']})['Items'] == kept
        after = _rows(engineering, RUN_ENDED)
        assert _naming(after, dana) == []
        assert {after[sk]['actor'] for sk in named} <= {ERASED, ERASED_ON_THE_BOARD}

    def test_a_restart_s_child_names_the_marker_as_its_restarter_on_its_meta_and_its_list_row(
            self, aws, engineering, worker_context):
        dana = _account(engineering, ADDRESS, username='dana')
        _ended_by(engineering, RUN_ENDED, dana)
        child = _child_of(RUN_ENDED)
        listed = engineering_runs.runlist_key(child, NOVEMBER + 240)
        before = engineering['engineering'].get_item(Key=listed)['Item']
        assert (_rows(engineering, child)['META']['parent']['by'], before['parent']['by']) == (dana, dana)

        _erase(aws, worker_context)

        meta, row = _rows(engineering, child)['META'], engineering['engineering'].get_item(Key=listed)['Item']
        assert (meta['parent'], row) == ({**before['parent'], 'by': ERASED}, {**before, 'parent': {
            **before['parent'], 'by': ERASED}})
        assert _rows(engineering, RUN_ENDED)[f'CHILD#{child}']['by'] == ERASED

    def test_another_person_s_run_is_left_and_a_rerun_finds_nothing(self, aws, engineering, worker_context):
        dana, oscar = dana_and_oscar(engineering)
        _ended_by(engineering, RUN_ENDED, dana)
        _ended_by(engineering, RUN_THEIRS, oscar)
        theirs = _rows(engineering, RUN_THEIRS)
        _erase(aws, worker_context)

        assert _erase(aws, worker_context, job_id=SECOND_JOB)['status'] == 'completed'

        assert _rows(engineering, RUN_THEIRS) == theirs
        assert CLEARED not in _job(aws, SECOND_JOB)

    def test_a_run_of_a_later_month_is_reached_too(self, aws, engineering, worker_context):
        dana = _account(engineering, ADDRESS, username='dana')
        _ended_by(engineering, RUN_ENDED, dana)
        _ended_by(engineering, RUN_DECEMBER, dana, at=DECEMBER)

        _erase(aws, worker_context)

        assert [_rows(engineering, run_id)['META']['started_by'] for run_id in (RUN_ENDED, RUN_DECEMBER)] == [
            ERASED, ERASED]


class TestARunUnderWay:
    def test_is_left_as_it_is_and_counted(self, aws, engineering, worker_context):
        dana = _account(engineering, ADDRESS, username='dana')
        store = _started(engineering, RUN_LIVE, dana)
        store.record_signal(RUN_LIVE, 'pause', actor=dana, now=NOVEMBER + 60)
        assert_left_under_way(aws, engineering, worker_context, RUN_LIVE)
        assert CLEARED not in _job(aws)

    def test_once_it_ends_a_rerun_reaches_it(self, aws, engineering, worker_context):
        dana = _account(engineering, ADDRESS, username='dana')
        store = _started(engineering, RUN_LIVE, dana)
        _erase(aws, worker_context)
        store.end(RUN_LIVE, 'done', now=NOVEMBER + 300, actor=dana)

        _erase(aws, worker_context, job_id=SECOND_JOB)

        assert _naming(_rows(engineering, RUN_LIVE), dana) == []
        assert (UNDER_WAY in _job(aws, SECOND_JOB), _job(aws, SECOND_JOB).get(COMPLETE)) == (False, True)


class TestWhereTheWalkGoes:
    def test_a_workspace_s_own_erasure_reaches_no_engineering_run(self, aws, engineering, worker_context):
        dana = _account(engineering, ADDRESS, username='dana')
        _ended_by(engineering, RUN_ENDED, dana)
        before = _rows(engineering, RUN_ENDED)
        _list_workspace(aws, WS, 'Acme')

        assert handler.handle_event(workspace_job(aws, 'email', ADDRESS), worker_context)['status'] == 'completed'

        assert _rows(engineering, RUN_ENDED) == before

    def test_the_marker_is_no_person_s_subject(self):
        """The broker's dial reads a run's ``started_by`` at every push: the marker is no person, so Human-driven,
        and the dial reads nothing for it (a table that answers nothing stands for voc-aggregates)."""
        assert WaysOfWorking(table=object()).stored(ERASED) == NOT_SET

    def test_every_call_is_one_iam_grants(self, aws, engineering, worker_context):
        """Every Query and update the job sends to a run's or a runs list's partition is one of the lineage's
        statement or the actors walk's, the runs list's Query and a child's list row update among them."""
        dana = _account(engineering, ADDRESS, username='dana')
        _ended_by(engineering, RUN_ENDED, dana)
        partitions = _ts_partitions('runReads')
        allowed = {'Query': _granted('ENGINEERING_ACTOR_READ_ATTRIBUTES'),
                   'UpdateItem': _granted('ENGINEERING_ACTOR_ATTRIBUTES')}
        lineage = set(engineering_lineage.RUN_ATTRIBUTES)

        with recorded(engineering['client'], ENGINEERING_TABLE) as raw, \
                recorded(aws['aggregates'].meta.client, ENGINEERING_TABLE) as resource:
            _erase(aws, worker_context)

        # (the notes walk's skill partitions are its own test's: test_engineering_notes_erasure.py)
        runs = [(op, request) for op, request in [*raw, *resource]
                if op != 'DeleteItem' and '#AMEM#' not in _partition(request) and '#SKILL#' not in _partition(request)]
        for op, request in runs:
            assert matches(_partition(request), partitions), request
            assert named(request) <= allowed[op] or named(request) <= lineage, named(request)
            assert request.get('ReturnValues', 'NONE') == 'NONE'
            assert op == 'UpdateItem' or request['Select'] == 'SPECIFIC_ATTRIBUTES'
        kinds = {(op, _partition(request).split('#')[2]) for op, request in runs}
        assert kinds == {('Query', 'RUNLIST'), ('Query', 'RUN'), ('UpdateItem', 'RUNLIST'), ('UpdateItem', 'RUN')}


def test_the_walk_s_lists_are_the_grants_and_the_runtime_s():
    """The retention bundle holds no runtime module: the board's person prefix and the ended statuses are the shared
    ones the runtime reads too, and the attribute lists the walk names (its META paths' and its rows' fields, the keys
    and the status read beside them) are the policy's."""
    from engineering.board.model import PERSON_PREFIX
    from engineering.board.store import PERSON_GO_SK
    from engineering.learning.reactions import ASK_SK, READ_PREFIX
    from jobs.retention import (
        engineering_actors,  # (imported here: the walk's module, once it exists)
        engineering_messages,
    )

    writes = {'pk', 'sk', *(path[0] for path in engineering_actors.META_PATHS), *engineering_actors.ROW_FIELDS,
              engineering_messages.MESSAGE,   # (8.00.00, G70: the conversation's messages)
              *engineering_actors.ROW_TEXT}   # (stream A5: a person's typed notes)
    assert _granted('ENGINEERING_ACTOR_READ_ATTRIBUTES') == {*writes, 'status', 'feedback'}   # (7.589.00: cites)
    assert _granted('ENGINEERING_ACTOR_ATTRIBUTES') == writes
    assert (engineering_actors.PERSON_PREFIX, engineering_actors.ENDED) == (PERSON_PREFIX, engineering_runs.ENDED)
    assert engineering_actors.ERASED_ACTOR == ERASED
    prefixes = engineering_actors.ROW_PREFIXES
    assert directions.PREFIX in prefixes
    found = [next(p for p in prefixes if sk.startswith(p))
             for sk in (PERSON_GO_SK, 'CHILD#x', 'TASKLOG#x', ASK_SK, f'{READ_PREFIX}x', 'MSG#00000001')]
    assert found == ['GO#', 'CHILD#', 'TASK', 'REACTIONS_ASK', READ_PREFIX, 'MSG#']   # (8.00.00, G70: reads, messages)
    assert 'asked_by' in engineering_actors.ROW_FIELDS
    assert prefixes[-1] == engineering_messages.PREFIX   # (last: a part carried from before keeps its stage)
    # (stream A5) the run's note rows, where engineering/run_history.py writes them
    from engineering import run_history
    assert engineering_actors.NOTE_PREFIX == run_history.NOTE_PREFIX
    assert run_history.NOTE in engineering_actors.ROW_TEXT
    # (stream R3A) and its actor rows, whose value is one of the fields the walk clears
    assert (engineering_actors.ACTOR_PREFIX, run_history.ACTOR) == (run_history.ACTOR_PREFIX, 'actor')
    assert run_history.ACTOR in engineering_actors.ROW_FIELDS


def test_both_engineering_scopes_are_walked(aws, engineering, worker_context):
    """With ``ENGINEERING_WORKSPACE`` set, the walk reads ``default`` then the id (engineering_lineage.py
    ``ERASURE_SCOPES``): a run under the id is reached too."""
    dana = _account(engineering, ADDRESS, username='dana')
    second = 'ws_01JE0000000000000000000099'
    scopes = ('default', second)
    pk = f'WS#{second}#RUN#{RUN_ENDED}'
    table = engineering['engineering']
    table.put_item(Item={'pk': pk, 'sk': 'META', 'run_id': RUN_ENDED, 'status': 'done', 'started_by': dana})
    table.put_item(Item={'pk': pk, 'sk': 'RUNLOG#2026-11-21T09:00:00Z#active#00000000', 'actor': dana})
    table.put_item(Item={'pk': f'WS#{second}#RUNLIST#2026-11', 'sk': f'RUN#2026-11-21T09:00:00Z#{RUN_ENDED}',
                         'run_id': RUN_ENDED})

    with patch.object(engineering_lineage, 'ERASURE_SCOPES', scopes):
        assert _erase(aws, worker_context)['status'] == 'completed'

    found = table.query(KeyConditionExpression='pk = :pk', ExpressionAttributeValues={':pk': pk})['Items']
    assert sorted(str(row.get('started_by') or row.get('actor')) for row in found) == [ERASED, ERASED]
