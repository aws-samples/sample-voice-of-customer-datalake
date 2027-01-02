"""A workspace's grounding (3h-S8, part 4: the PRD, the PR/FAQ and the product report run in their workspace).

The coordinator's decision (2026-12-02): a workspace's documents are grounded in that workspace's OWN company context,
never the deployment's; a workspace with none gets none; and no COMPANY memory is read in a workspace (the memory
store is not under the workspace guard yet, so ``_recall`` is skipped there). The category names a restricted starter
may not see are read from the workspace's own categories config.

Against moto with real stored rows: the deployment's, A's and B's company contexts, a company memory (the
deployment's), and a categories config in A only.
"""
from __future__ import annotations

import inspect
from datetime import UTC, datetime, timedelta
from typing import Final
from unittest.mock import patch

import pytest

from shared import grounding, job_knowledge
from shared import memory_store as store
from shared.categories_key import CATEGORIES_SETTINGS_KEY
from shared.category_access import CategoryScope
from shared.company_context import COMPANY_CONTEXT_PK, company_context_block, put_company_context
from shared.grounding import POLICY_SHARED, Grounding, build_grounding
from shared.test.memory_fixtures import candidate, memory_world
from shared.workspace_config import put_config_item
from shared.ws_repo import WorkspaceScope

NOW: Final = datetime(2026, 12, 2, 9, 0, tzinfo=UTC)
WS_A: Final = WorkspaceScope('ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8')
WS_B: Final = WorkspaceScope('ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9')
#: A workspace with no company context of its own.
WS_EMPTY: Final = WorkspaceScope('ws_01JC3Q8ZK6V7W9X2Y4A5B6C7DA')
MEMORY: Final = 'Customers want faster refunds'
TS_ONLY: Final = CategoryScope(all=False, categories=frozenset({'technical_support'}))


@pytest.fixture
def world(monkeypatch):
    with memory_world(monkeypatch) as w:
        w.aggregates.put_item(Item={'pk': COMPANY_CONTEXT_PK, 'sk': 'config', 'vision': 'Deployment refunds in a day.',
                                    'objectives': []})
        for scope, word in ((WS_A, 'Alderbrook'), (WS_B, 'Bramblewood')):
            put_company_context(w.aggregates, {'vision': f'{word} refunds in a day.\n\nHalve hardware_quality returns.',
                                               'objectives': []},
                                updated_at=NOW.isoformat(), updated_by_username=None, workspace=scope)
        put_config_item(w.aggregates, 'categories', CATEGORIES_SETTINGS_KEY, WS_A, {'categories': [
            {'name': 'technical_support', 'description': 'Technical Support'},
            {'name': 'hardware_quality', 'description': 'Hardware Quality'}]})
        store.write_automated(w.memory, [candidate(MEMORY)], now=NOW - timedelta(days=1))
        store.clear_pool_cache()
        yield w


def _ground(world, **kwargs) -> Grounding:
    return build_grounding(query='how fast are refunds', policy=POLICY_SHARED, aggregates_table=world.aggregates,
                           memory_table=world.memory, **kwargs)


def _visions(text: str) -> list[str]:
    return [word for word in ('Deployment', 'Alderbrook', 'Bramblewood') if f'{word} refunds in a day.' in text]


def test_a_workspaces_grounding_holds_its_own_company_context_only(world):
    result = _ground(world, workspace=WS_A)
    assert _visions(result.text) == ['Alderbrook']
    assert result.company_context_included is True


def test_no_memory_is_recalled_in_a_workspace(world):
    with patch.object(grounding.memory_store, 'retrieve', side_effect=AssertionError('memory read')) as retrieve:
        result = _ground(world, workspace=WS_A)
    retrieve.assert_not_called()
    assert (MEMORY in result.text, '<memory>' in result.text, result.memory_ids) == (False, False, [])


def test_a_workspace_without_company_context_gets_an_empty_grounding(world):
    assert _ground(world, workspace=WS_EMPTY) == Grounding()


def test_a_restricted_starter_in_a_workspace_is_scoped_by_that_workspaces_categories(world):
    """Only A's config names ``hardware_quality``: hiding A's line proves the names were read in A."""
    text = _ground(world, workspace=WS_A, scope=TS_ONLY).text
    assert _visions(text) == ['Alderbrook']
    assert 'hardware' not in text.lower()


def test_without_a_workspace_the_grounding_is_the_deployments_as_before(world):
    result = _ground(world, workspace=None)
    assert _visions(result.text) == ['Deployment']
    assert MEMORY in result.text
    assert len(result.memory_ids) == 1


@pytest.mark.parametrize(('scope', 'expected'), [(None, ['Deployment']), (WS_A, ['Alderbrook']),
                                                  (WS_B, ['Bramblewood']), (WS_EMPTY, [])])
def test_the_company_context_block_reads_its_workspaces_row(world, scope, expected):
    block = company_context_block(world.aggregates, workspace=scope)
    assert _visions(block) == expected
    assert (block == '') is (not expected)


@pytest.mark.parametrize('function', [build_grounding, job_knowledge.shared_grounding, company_context_block],
                         ids=lambda function: function.__name__)
def test_the_workspace_is_a_required_keyword(function):
    """As the feedback window's (7.195.00): a caller that names no scope fails at the call, never reads the
    deployment's company knowledge into a workspace's prompt by default."""
    parameter = inspect.signature(function).parameters['workspace']
    assert (parameter.kind, parameter.default) == (inspect.Parameter.KEYWORD_ONLY, inspect.Parameter.empty)


def test_the_shared_grounding_passes_the_workspace_on(world):
    with patch.object(job_knowledge, 'get_aggregates_table', return_value=world.aggregates):
        result = job_knowledge.shared_grounding('how fast are refunds', None, workspace=WS_B)
        deployment = job_knowledge.shared_grounding('how fast are refunds', None, workspace=None)
    assert (_visions(result.text), result.memory_ids) == (['Bramblewood'], [])
    assert _visions(deployment.text) == ['Deployment']
    assert MEMORY in deployment.text
