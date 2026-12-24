"""(7.608.00) A plan check's rounds as read for the conductor (flow/record.py ``plan_rounds``): its plan reviewers' done
tasks in the order they ended, each the verdict its own ``voc-review/1`` record says; one with no record of its own
(another agent's key is not its own) is ``no_record``, one missing or off its shape too, never a pass; with no reader, the
round the board recorded, else unread; and the board records each round once."""
from __future__ import annotations

from typing import Any

from engineering.board.model import Task
from engineering.board.test.table import RUN, TABLE, engineering_table
from engineering.flow.conductor import APPROVE, DONE, GO, NO_RECORD, REQUEST_CHANGES, UNREAD, Flow
from engineering.flow.record import FlowRecord, own_review_key, plan_rounds, recorded_plan_rounds
from engineering.flow.test.fixtures import put_flow
from engineering.flow.test.test_conductor_plan_check import _definition
from shared.workflow_schema import encode_definition

COMMIT = 'a' * 40


def _review_key(agent: str, attempt: int = 1) -> str:
    return f'ws/default/runs/{RUN}/{agent}/commits/{COMMIT}/_review/attempt-{attempt}/review.json'


def _reviewer(task_id: str, agent: str, at: int, *, keys: tuple[str, ...] | None = None, state: str = 'done') -> Task:
    return Task(task_id=task_id, role='plan-reviewer', state=state, title='', spec='{}', spec_hash='', depth=0,
                priority=0, attempt=1, lease_agent=agent, result_keys=(_review_key(agent),) if keys is None else keys,
                updated_at=f'2026-12-14T10:00:{at:02d}+00:00', flow_step='check')


FLOW = Flow.from_definition(_definition('hunter'))


def _reader(records: dict[str, Any]) -> Any:
    return records.get


def test_each_round_is_its_reviewers_own_verdict_in_the_order_the_rounds_ended():
    tasks = [_reviewer('r2', 'plan-reviewer-2', 5), _reviewer('r1', 'plan-reviewer-1', 2)]
    records = {_review_key('plan-reviewer-1'): {'schema': 'voc-review/1', 'verdict': REQUEST_CHANGES},
               _review_key('plan-reviewer-2'): {'schema': 'voc-review/1', 'verdict': APPROVE}}
    assert plan_rounds(FLOW, tasks, 'default', RUN, _reader(records)) == {'check': (REQUEST_CHANGES, APPROVE)}


def test_a_round_with_no_review_of_its_own_or_one_that_does_not_read_is_no_record_and_none_read_is_unread():
    tasks = [_reviewer('r1', 'plan-reviewer-1', 1, keys=()),
             _reviewer('r2', 'plan-reviewer-2', 2, keys=(_review_key('plan-reviewer-9'),)),
             _reviewer('r3', 'plan-reviewer-3', 3)]
    records = {_review_key('plan-reviewer-9'): {'schema': 'voc-review/1', 'verdict': APPROVE},
               _review_key('plan-reviewer-3'): {'verdict': APPROVE}}   # (no schema: off its shape)
    assert plan_rounds(FLOW, tasks, 'default', RUN, _reader(records)) == {'check': (NO_RECORD, NO_RECORD, NO_RECORD)}
    missing = [_reviewer('r5', 'plan-reviewer-5', 5)]   # (its own key, nothing there)
    assert plan_rounds(FLOW, missing, 'default', RUN, _reader({})) == {'check': (NO_RECORD,)}
    assert plan_rounds(FLOW, [_reviewer('r4', 'plan-reviewer-4', 4)], 'default', RUN, None) == {'check': (UNREAD,)}


def test_without_a_reader_a_round_is_the_one_the_board_recorded_else_unread():
    tasks = [_reviewer('r1', 'plan-reviewer-1', 1), _reviewer('r2', 'plan-reviewer-2', 2)]
    recorded = {('check', 'r1'): REQUEST_CHANGES}
    assert plan_rounds(FLOW, tasks, 'default', RUN, None, recorded) == {'check': (REQUEST_CHANGES, UNREAD)}


def test_the_board_records_each_round_once_for_the_readers_without_the_reviews():
    hunt = Task(task_id='h1', role='hunter', state='done', title='', spec='{}', spec_hash='', depth=0, priority=0,
                attempt=1, lease_agent='hunter-1', result_keys=(), updated_at='2026-12-14T10:00:00+00:00', flow_step='plan')
    tasks = [hunt, _reviewer('r1', 'plan-reviewer-1', 1)]
    with engineering_table() as client:
        put_flow(client, TABLE, RUN, definition=encode_definition(_definition('hunter')))
        record = FlowRecord(client, TABLE)
        flow = record.flow('default', RUN)
        assert flow is not None
        approved = {_review_key('plan-reviewer-1'): {'schema': 'voc-review/1', 'verdict': APPROVE}}
        plan = record.plan_of(flow, 'default', RUN, tasks, None, reviews=_reader(approved))
        record.record_plan_rounds('default', RUN, plan, tasks, actor='coordinator-1', at='now')
        record.record_plan_rounds('default', RUN, plan, tasks, actor='coordinator-1', at='later')   # (once)
        rows = [row for row in record.rows('default', RUN) if row['record']['S'] == 'plan_round']
        assert [(row['sk']['S'], row['verdict']['S'], row['at']['S']) for row in rows] == [
            ('STEP#check#plan_round#r1', APPROVE, 'now')]
        assert recorded_plan_rounds(rows) == {('check', 'r1'): APPROVE}
        # (a round with no review key of its own is kept too, as no_record: the readers with no review reader see
        # the check stopped; one whose own key read empty, as a denied read does, is never kept for good)
        unusable = [_reviewer('r2', 'plan-reviewer-2', 2, keys=()), _reviewer('r3', 'plan-reviewer-3', 3)]
        stopped = record.plan_of(flow, 'default', RUN, unusable, None, reviews=_reader({}))
        record.record_plan_rounds('default', RUN, stopped, unusable, actor='coordinator-1', at='now')
        kept = recorded_plan_rounds(record.rows('default', RUN))
        assert (kept[('check', 'r2')], ('check', 'r3') in kept) == (NO_RECORD, False)
        # (a reader with no review reader, the run monitor's, reads the check passed)
        unread = record.plan_of(flow, 'default', RUN, tasks, None)
        assert (unread.steps['check'].status, unread.steps['check'].verdict) == (DONE, GO)


def test_a_round_not_done_is_no_round_and_the_newest_attempts_record_is_read():
    live = _reviewer('r1', 'plan-reviewer-1', 1, state='running')
    assert plan_rounds(FLOW, [live], 'default', RUN, _reader({})) == {'check': ()}
    both = _reviewer('r2', 'plan-reviewer-2', 2, keys=(_review_key('plan-reviewer-2', 1), _review_key('plan-reviewer-2', 2)))
    assert own_review_key(both, 'default', RUN) == _review_key('plan-reviewer-2', 2)
