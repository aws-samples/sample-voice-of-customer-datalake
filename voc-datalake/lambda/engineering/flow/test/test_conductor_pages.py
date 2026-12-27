"""(8.00.00, G248) A map by pages in the conductor: ``history`` and ``pr_pages`` are shard sources now. Their shards
are pages (``history/<n>``, ``pr_pages/<n>``, ``outputs.page_shard``), each from 1 to the map's cap, once; the
coordinator is told to count them first; such a map runs only when every step after it is a page reader's (the
mapper), else it stops at a person, naming the step; a map by packages is as before."""
from __future__ import annotations

from typing import Any

import pytest

from engineering.flow.conductor import (
    DONE,
    FINISHED,
    NEXT,
    PASSED,
    READY,
    SHARD_SOURCES,
    STOPPED,
    BoardState,
    Flow,
    Plan,
    StepTask,
    conduct,
)
from engineering.flow.test.test_conductor import _definition
from engineering.runtime.harness import page_tools
from engineering.runtime.outputs import PAGE_READERS, PAGE_SOURCES, page_shard, shard_package
from shared.workflow_engineering import SHARD_BY

START, END = ('start', 'start', {}), ('end', 'end', {'status': 'completed'})


def _paged(shard_by: str, role: str = 'mapper', cap: int = 3) -> dict[str, Any]:
    return _definition([START, ('map', 'map', {'shard_by': shard_by, 'shard_cap': cap}), ('m', 'agent', {'role': role}),
                        ('r', 'reduce', {}), END],
                       [('start', 'map'), ('map', 'm'), ('m', 'r'), ('r', 'end')])


def _plan(definition: dict[str, Any], **board: Any) -> Plan:
    return conduct(Flow.from_definition(definition), BoardState(**board))


def test_every_shard_by_the_schema_takes_has_a_shard_source():
    assert SHARD_SOURCES == frozenset(SHARD_BY) == frozenset({'packages', *PAGE_SOURCES})


def test_the_page_tools_are_for_the_page_readers_and_the_coordinator():
    assert all(roles == PAGE_READERS | {'coordinator'} for roles in page_tools.TOOL_ROLES.values())


@pytest.mark.parametrize(('shard', 'expected'), [
    ('history/1', ('history', 1)), ('pr_pages/200', ('pr_pages', 200)), ('history/0', None), ('history/01', None),
    ('history/1000', None), ('history', None), ('history/1/x', None), ('packages/1', None), ('src/history/1', None),
])
def test_a_page_shard_is_its_source_and_a_page_number_from_1(shard: str, expected: Any) -> None:
    assert page_shard(shard) == expected


def test_a_page_shards_notes_are_the_repositorys_and_a_packages_its_own():
    assert (shard_package('history/2'), shard_package('pr_pages/1'), shard_package('src/web')) == ('.', '.', 'src/web')


@pytest.mark.parametrize('source', PAGE_SOURCES)
def test_a_map_by_pages_is_ready_and_tells_the_coordinator_to_count_its_pages(source: str) -> None:
    plan = _plan(_paged(source))
    assert (plan.steps['map'].status, plan.live()[0].step) == (READY, 'map')
    [item] = [step for step in plan.view()['steps'] if step['step'] == 'map']
    assert item['next'].startswith('count the pages') and f'{source}/1' in item['next']
    assert item['next'] != NEXT['map']


@pytest.mark.parametrize('source', PAGE_SOURCES)
def test_a_map_by_pages_takes_its_own_pages_from_1_to_its_cap_each_once(source: str) -> None:
    plan = _plan(_paged(source))
    assert plan.fan_out_refusal('map', [f'{source}/1', f'{source}/2', f'{source}/3']) is None
    other = 'pr_pages' if source == 'history' else 'history'
    for shards in ([f'{source}/4'], [f'{source}/0'], [f'{other}/1'], ['src/web'], [f'{source}/01']):
        refusal = str(plan.fan_out_refusal('map', shards))
        assert f'takes the pages {source}/1 to {source}/3' in refusal, shards
    assert 'each once' in str(plan.fan_out_refusal('map', [f'{source}/1', f'{source}/1']))


def test_a_map_by_packages_takes_any_package_as_before():
    plan = _plan(_paged('packages'))
    assert plan.fan_out_refusal('map', ['history/1', 'src/web']) is None
    [item] = [step for step in plan.view()['steps'] if step['step'] == 'map']
    assert item['next'] == NEXT['map']


def test_after_a_map_by_history_each_page_takes_its_mapper_task_and_the_flow_finishes():
    pages = ('history/1', 'history/2')
    plan = _plan(_paged('history'), fanned_out={'map': pages})
    assert (plan.steps['map'].status, plan.steps['m'].shards_left) == (DONE, pages)
    assert plan.post_refusal('m', 'mapper', poster='coordinator', shard='history/1') is None
    done = _plan(_paged('history'), fanned_out={'map': pages},
                 tasks=tuple(StepTask(f't{n}', 'm', 'mapper', 'done', page) for n, page in enumerate(pages)))
    assert (done.steps['m'].status, done.outcome) == (DONE, FINISHED)


@pytest.mark.parametrize('source', PAGE_SOURCES)
def test_a_map_by_pages_whose_next_step_reads_no_page_stops_at_a_person_until_one_decides(source: str) -> None:
    plan = _plan(_paged(source, role='pr-reviewer'))
    assert (plan.steps['map'].status, plan.at) == (STOPPED, 'map')
    assert f'a map by {source} gives each shard a page' in plan.reason and 'step m' in plan.reason
    decided = _plan(_paged(source, role='pr-reviewer'), decisions={'map': None})
    assert decided.steps['map'].status == PASSED


def test_a_board_after_a_map_by_pages_stops_it_too():
    definition = _definition([START, ('map', 'map', {'shard_by': 'history', 'shard_cap': 3}),
                              ('b', 'board', {'posters': ['coordinator'], 'claimers': ['mapper']}),
                              ('r', 'reduce', {}), END],
                             [('start', 'map'), ('map', 'b'), ('b', 'r'), ('r', 'end')])
    plan = _plan(definition)
    assert (plan.steps['map'].status, 'step b' in plan.reason) == (STOPPED, True)
