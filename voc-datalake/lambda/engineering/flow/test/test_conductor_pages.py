"""(8.00.00, G248) A map by pages in the conductor: ``history``, ``pr_pages`` and (8.00.00) ``pr_files`` are shard
sources now. Their shards are pages (``history/<n>``, ``pr_pages/<n>``, ``pr_files/<n>``, ``outputs.page_shard``),
each from 1 to the map's cap, once; the coordinator is told to count them first; such a map runs only when every step
after it is a reader of its source's pages (the mapper of the history and the pull requests, the PR reviewer of a
reviewed pull request's files), else it stops at a person, naming the step; a map by packages is as before."""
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


def _reader(source: str) -> str:
    """The one reader of ``source``'s pages."""
    [role] = PAGE_READERS[source]
    return role


def _paged(shard_by: str, role: str | None = None, cap: int = 3) -> dict[str, Any]:
    role = role or (_reader(shard_by) if shard_by in PAGE_READERS else 'mapper')
    return _definition([START, ('map', 'map', {'shard_by': shard_by, 'shard_cap': cap}), ('m', 'agent', {'role': role}),
                        ('r', 'reduce', {}), END],
                       [('start', 'map'), ('map', 'm'), ('m', 'r'), ('r', 'end')])


def _plan(definition: dict[str, Any], **board: Any) -> Plan:
    return conduct(Flow.from_definition(definition), BoardState(**board))


def test_every_shard_by_the_schema_takes_has_a_shard_source():
    assert SHARD_SOURCES == frozenset(SHARD_BY) == frozenset({'packages', *PAGE_SOURCES})


def test_the_page_tools_are_for_their_sources_readers_and_the_coordinator():
    assert {tool: page_tools.SOURCES[tool][0] for tool in page_tools.TOOL_ROLES} == {
        page_tools.HISTORY: 'history', page_tools.PULL_REQUESTS: 'pr_pages', page_tools.PULL_REQUEST_FILES: 'pr_files'}
    assert all(roles == PAGE_READERS[page_tools.SOURCES[tool][0]] | {'coordinator'}
               for tool, roles in page_tools.TOOL_ROLES.items())
    assert set(PAGE_READERS) == set(PAGE_SOURCES)


@pytest.mark.parametrize(('shard', 'expected'), [
    ('history/1', ('history', 1)), ('pr_pages/200', ('pr_pages', 200)), ('pr_files/3', ('pr_files', 3)),
    ('history/0', None), ('history/01', None), ('pr_files', None),
    ('history/1000', None), ('history', None), ('history/1/x', None), ('packages/1', None), ('src/history/1', None),
])
def test_a_page_shard_is_its_source_and_a_page_number_from_1(shard: str, expected: Any) -> None:
    assert page_shard(shard) == expected


def test_a_page_shards_notes_are_the_repositorys_and_a_packages_its_own():
    assert (shard_package('history/2'), shard_package('pr_pages/1'), shard_package('pr_files/1'),
            shard_package('src/web')) == ('.', '.', '.', 'src/web')


@pytest.mark.parametrize('source', PAGE_SOURCES)
def test_a_map_by_pages_is_ready_and_tells_the_coordinator_to_count_its_pages(source: str) -> None:
    plan = _plan(_paged(source))
    assert (plan.steps['map'].status, plan.live()[0].step) == (READY, 'map')
    [item] = [step for step in plan.view()['steps'] if step['step'] == 'map']
    assert item['next'].startswith('count the pages')
    assert f'{source}/1' in item['next']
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
    # (the other page reader's role: a PR reviewer reads no history page, a mapper no pull request's files)
    other = 'mapper' if _reader(source) == 'pr-reviewer' else 'pr-reviewer'
    plan = _plan(_paged(source, role=other))
    assert (plan.steps['map'].status, plan.at) == (STOPPED, 'map')
    assert f'a map by {source} gives each shard a page' in plan.reason
    assert 'step m' in plan.reason
    assert f'only a {_reader(source)} task reads' in plan.reason
    decided = _plan(_paged(source, role=other), decisions={'map': None})
    assert decided.steps['map'].status == PASSED


def test_after_a_map_by_a_pull_requests_files_each_group_takes_its_pr_reviewer_task_and_the_flow_finishes():
    # (8.00.00) The PR review flow's map: its reader is the PR reviewer, one task per group of changed files.
    pages = ('pr_files/1', 'pr_files/2', 'pr_files/3')
    plan = _plan(_paged('pr_files'), fanned_out={'map': pages})
    assert (plan.steps['map'].status, plan.steps['m'].shards_left, plan.steps['m'].roles) == (
        DONE, pages, ('pr-reviewer',))
    assert plan.post_refusal('m', 'pr-reviewer', poster='coordinator', shard='pr_files/2') is None
    done = _plan(_paged('pr_files'), fanned_out={'map': pages},
                 tasks=tuple(StepTask(f't{n}', 'm', 'pr-reviewer', 'done', page) for n, page in enumerate(pages)))
    assert (done.steps['m'].status, done.outcome) == (DONE, FINISHED)


def test_a_board_after_a_map_by_pages_stops_it_too():
    definition = _definition([START, ('map', 'map', {'shard_by': 'history', 'shard_cap': 3}),
                              ('b', 'board', {'posters': ['coordinator'], 'claimers': ['mapper']}),
                              ('r', 'reduce', {}), END],
                             [('start', 'map'), ('map', 'b'), ('b', 'r'), ('r', 'end')])
    plan = _plan(definition)
    assert (plan.steps['map'].status, 'step b' in plan.reason) == (STOPPED, True)
