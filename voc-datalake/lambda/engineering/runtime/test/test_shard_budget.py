"""A mapper's time budget on one shard (large repositories, 8.00.00; runtime/harness/knowledge_tools.py ``shard_timed``,
knowledge/shards.py ``Budget.max_seconds``): past it its reads say the time is spent, its notes stay writable."""
from __future__ import annotations

from typing import Any

from engineering.knowledge.shards import Budget
from engineering.runtime.harness.knowledge_tools import SHARD_READS, SHARD_SECONDS, SHARD_SPENT, shard_timed
from engineering.runtime.harness.tools import ToolResult
from engineering.runtime.test.harness_fakes import world


class Clock:
    def __init__(self) -> None:
        self.now = 1_000.0

    def __call__(self) -> float:
        return self.now


def _handlers() -> dict[str, Any]:
    return {name: (lambda _arguments, name=name: ToolResult(f'{name} read')) for name in (*SHARD_READS, 'write_notes')}


def test_the_budget_is_the_shards_and_twenty_minutes():
    assert SHARD_SECONDS == Budget().max_seconds == 20 * 60


def test_a_mappers_reads_close_at_its_budget_and_its_notes_stay_open(tmp_path):
    context = world(tmp_path, role='mapper').session.context
    clock, handlers = Clock(), _handlers()
    shard_timed(handlers, context, ToolResult, clock=clock, seconds=60)
    clock.now += 59
    assert handlers['read_file']({}).text == 'read_file read'
    clock.now += 1
    for name in SHARD_READS:
        spent = handlers[name]({})
        assert (spent.text, spent.error) == (SHARD_SPENT, True), name
    assert handlers['write_notes']({}).text == 'write_notes read'


def test_no_other_role_is_timed(tmp_path):
    context = world(tmp_path, role='hunter').session.context
    clock, handlers = Clock(), _handlers()
    shard_timed(handlers, context, ToolResult, clock=clock, seconds=1)
    clock.now += 3_600
    assert handlers['read_file']({}).text == 'read_file read'


def test_the_mappers_toolbox_holds_it_to_the_budget(tmp_path):
    mapper = world(tmp_path / 'mapper', role='mapper').session.tools
    assert mapper.call('read_file', {'path': 'src/parse.py'}).error is False   # inside its budget
    assert 'shard_timed' in mapper._handlers['read_file'].__qualname__   # the ToolBox's read goes through the budget
    hunter = world(tmp_path / 'hunter', role='hunter').session.tools
    assert 'shard_timed' not in hunter._handlers['read_file'].__qualname__
