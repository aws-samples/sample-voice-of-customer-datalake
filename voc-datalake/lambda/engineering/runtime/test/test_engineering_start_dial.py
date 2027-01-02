"""(8.00.00, G173) A run's start records the starter's way of working (handler.py ``_start_dial``, through
connectors/dial.py, failing closed) on its META as ``dial``, which its conductor follows (flow/dial_steps.py): a
first start and a restart's child run each the person's who asked; a read that fails refuses the start before anything
is written; the runtime's own ``start_run`` writes none (the run as one started before 8.00.00)."""
from __future__ import annotations

from typing import Any

import boto3
import pytest
from botocore.exceptions import ClientError

from engineering.runtime import handler
from engineering.runtime.interface import RuntimeRefused
from engineering.runtime.runs import RunCaps, RunStore
from engineering.runtime.test.conftest import TABLE
from engineering.runtime.test.test_engineering_child_run import CHILD, PARENT, _parent, _resumed
from engineering.runtime.test.test_engineering_runtime_handler import (
    COORDINATED,
    OTHER_RUN,
    _handing_on_launches,
    _runs,
)
from engineering.test.fake_clients import RecordingGets
from shared import tables
from shared.ai_mode import MODE_AI_ASSISTED, MODE_AI_DRIVEN, MODE_HUMAN_DRIVEN, ai_mode_key

#: The real reader (the runtime tests' conftest stands one in that reads nothing: ``start_dial_unread``).
REAL_START_DIAL = handler._start_dial
#: Each person's stored way of working, as the start's stand-in reads it.
MODES = {'admin-1': MODE_AI_DRIVEN, 'admin-2': MODE_AI_ASSISTED}


class Aggregates(RecordingGets):
    """voc-aggregates as the dial reads it: one way-of-working row per person, or a read that fails."""

    def __init__(self, rows: dict[str, str] | None = None, *, fails: bool = False) -> None:
        throttled = ClientError({'Error': {'Code': 'ProvisionedThroughputExceededException', 'Message': 'x'}}, 'GetItem')
        super().__init__(throttled if fails else None)
        self.rows = rows or {}

    def item(self, request: dict[str, Any]) -> dict[str, Any] | None:
        found = next((mode for sub, mode in self.rows.items() if ai_mode_key(sub) == request['Key']), None)
        return {'mode': found} if found is not None else None


def _meta(run_id: str) -> dict[str, Any]:
    table: Any = boto3.resource('dynamodb', region_name='us-east-1').Table(TABLE)
    return table.get_item(Key={'pk': f'WS#default#RUN#{run_id}', 'sk': 'META'}).get('Item') or {}


def _reading(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """The start's dial read as ``MODES`` says (Human-driven for anyone else); the people it was read for."""
    read: list[str] = []

    def dial(actor: str) -> str:
        read.append(actor)
        return MODES.get(actor, MODE_HUMAN_DRIVEN)

    monkeypatch.setattr(handler, '_start_dial', dial)
    return read


# -- the read ------------------------------------------------------------------------------------------------------


@pytest.mark.parametrize(('actor', 'mode'), [
    ('admin-2', MODE_AI_ASSISTED),
    ('admin-1', MODE_AI_DRIVEN),
    ('admin-3', MODE_HUMAN_DRIVEN),        # (no way of working saved: Human-driven, fail closed)
    ('agent:ag_1', MODE_HUMAN_DRIVEN),     # (not a person's subject)
    ('', MODE_HUMAN_DRIVEN),
])
def test_the_start_reads_the_starters_mode_alone_failing_closed(monkeypatch: pytest.MonkeyPatch, actor: str,
                                                                 mode: str):
    aggregates = Aggregates(MODES)
    monkeypatch.setattr(tables, 'get_aggregates_table', lambda: aggregates)
    assert REAL_START_DIAL(actor) == mode
    for request in aggregates.asked:   # (one projected, consistent read: the IAM grant's shape)
        assert (request['ConsistentRead'], request['ProjectionExpression'], request['ExpressionAttributeNames']) == (
            True, '#mode', {'#mode': 'mode'})


def test_a_read_that_fails_refuses_the_start(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(tables, 'get_aggregates_table', lambda: Aggregates(fails=True))
    with pytest.raises(RuntimeRefused, match='could not be read: start it again'):
        REAL_START_DIAL('admin-1')


def test_a_function_that_names_no_aggregates_table_refuses_the_start(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(tables, 'get_aggregates_table', lambda: None)
    with pytest.raises(RuntimeRefused, match='names no aggregates table'):
        REAL_START_DIAL('admin-1')


# -- the start ------------------------------------------------------------------------------------------------------


def test_the_start_function_writes_the_starters_mode_on_meta(wired: Any, monkeypatch: pytest.MonkeyPatch):
    assert wired is not None
    read = _reading(monkeypatch)
    _handing_on_launches(monkeypatch)
    handler.start_handler({**COORDINATED, 'actor': 'admin-2'}, None)
    assert (_meta(OTHER_RUN)['dial'], _meta(OTHER_RUN)['started_by'], read) == (
        MODE_AI_ASSISTED, 'admin-2', ['admin-2'])


def _unread(_actor: str) -> str:
    """``_start_dial`` when the way of working cannot be read (a throttle)."""
    raise RuntimeRefused('the way of working of the person starting the run could not be read: start it again')


def test_an_unread_way_of_working_refuses_the_start_before_anything_is_written(wired: Any,
                                                                                monkeypatch: pytest.MonkeyPatch):
    assert wired is not None
    handed = _handing_on_launches(monkeypatch)

    monkeypatch.setattr(handler, '_start_dial', _unread)
    with pytest.raises(RuntimeRefused, match='could not be read'):
        handler.start_handler({**COORDINATED, 'actor': 'admin-2'}, None)
    assert (_runs().get(OTHER_RUN), handed) == (None, [])


def test_a_retried_start_whose_way_of_working_cannot_be_read_leaves_the_live_run_alone(
        wired: Any, monkeypatch: pytest.MonkeyPatch):
    """(8.00.00 review, engineering-13) A retry of a start that wrote its run, whose read of the way of working fails
    (a throttle), is refused: it never sends the live run, its coordinator working, to a person."""
    assert wired is not None
    _reading(monkeypatch)
    _handing_on_launches(monkeypatch)
    handler.start_handler({**COORDINATED, 'actor': 'admin-2'}, None)

    monkeypatch.setattr(handler, '_start_dial', _unread)
    with pytest.raises(RuntimeRefused, match='could not be read'):
        handler.start_handler({**COORDINATED, 'actor': 'admin-2'}, None)
    run = _runs().get(OTHER_RUN)
    assert run is not None
    assert run.status == 'active'

def test_the_runtimes_own_start_writes_no_dial(wired: Any, monkeypatch: pytest.MonkeyPatch):
    assert wired is not None
    read = _reading(monkeypatch)
    handler.lambda_handler({**COORDINATED, 'actor': 'admin-2'}, None)
    assert ('dial' in _meta(OTHER_RUN), read) == (False, [])


def test_a_child_run_takes_its_restarters_mode(wired: Any, monkeypatch: pytest.MonkeyPatch):
    assert wired is not None
    _reading(monkeypatch)
    _parent(monkeypatch)    # (started by admin-1, AI-driven)
    _resumed(monkeypatch)   # (resumed by admin-2, AI-assisted)
    assert (_meta(PARENT)['dial'], _meta(CHILD)['dial']) == (MODE_AI_DRIVEN, MODE_AI_ASSISTED)


def test_a_way_of_working_the_store_does_not_know_is_refused(aws: Any):
    assert aws is not None
    with pytest.raises(RuntimeRefused, match="a run's way of working is one of"):
        RunStore(boto3.resource('dynamodb', region_name='us-east-1').Table(TABLE)).start(
            OTHER_RUN, caps=RunCaps(max_tasks=5), now=1_000, dial='turbo')
    assert _meta(OTHER_RUN) == {}
