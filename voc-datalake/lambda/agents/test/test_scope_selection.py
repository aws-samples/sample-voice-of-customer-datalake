"""An agent's whole scope reaches every step (8.00.00): the persona, research and document jobs got only its
categories (a subcategory widened to its category, ``scope.sources`` dropped), so they read past the declared scope.
``agents/nodes/base.py`` ``scope_selection`` names its categories, and its sources and subcategories when it has some.
"""
from __future__ import annotations

from typing import Any
from unittest.mock import MagicMock

import pytest

from agents.graph import Node
from agents.nodes import deep_research, generate_personas, write_prd
from agents.nodes.base import NodeContext, scope_selection, scope_sources, scope_subcategories
from agents.test.document_node_fixtures import document_post_body, node_ctx, projects_fake, stubbed_context_blocks

LATE = {'category': 'delivery', 'name': 'late'}
SCOPE = {'all': False, 'categories': ['billing'], 'sources': ['webscraper', 'webscraper', ''],
         'subcategories': [LATE, {'category': 'billing', 'name': 'refunds'}, {'category': 'delivery'}, 'x']}


def _agent(scope: dict) -> dict[str, Any]:
    return {'agent_id': 'ag_1', 'scope': scope}


def test_the_selection_is_the_whole_scope():
    agent = _agent(SCOPE)
    # billing is whole (its pair narrows nothing); delivery is read for `late` only; the sources once each.
    assert scope_sources(agent) == ['webscraper']
    assert scope_subcategories(agent) == [LATE]
    assert scope_selection(agent) == {'categories': ['billing', 'delivery'], 'sources': ['webscraper'],
                                      'subcategories': [LATE]}
    assert scope_selection(agent, sources_key='feedback_sources', categories_key='feedback_categories',
                           subcategories_key='feedback_subcategories') == {
        'feedback_categories': ['billing', 'delivery'], 'feedback_sources': ['webscraper'],
        'feedback_subcategories': [LATE]}


def test_a_scope_that_names_neither_keeps_the_body_it_had():
    assert scope_selection(_agent({'all': False, 'categories': ['billing']})) == {'categories': ['billing']}
    # Every category: no category and no pair, but its sources still bound the read.
    assert scope_selection(_agent({'all': True, 'sources': ['webscraper'], 'subcategories': [LATE]})) == {
        'categories': [], 'sources': ['webscraper']}


def _ctx(node_type: str, scope: dict) -> tuple[NodeContext, MagicMock]:
    node = Node(id='n', type=node_type, title='t', instructions='', role='worker', params={})
    ctx = NodeContext(agent=_agent(scope), run={'run_id': 'ar_1', 'context': {'project_id': 'p1'}}, node=node,
                      envelope='', claims={'sub': 'owner-sub'})
    fake = MagicMock(return_value={'job_id': 'job_9'})
    ctx.projects = fake
    return ctx, fake


@pytest.mark.parametrize(('step', 'node_type'), [(generate_personas, 'generate_personas'),
                                                  (deep_research, 'deep_research')], ids=['personas', 'research'])
def test_the_persona_and_research_jobs_read_the_scope_s_sources_and_subcategories(step, node_type, monkeypatch):
    monkeypatch.setattr('agents.nodes.web.granted_queries', lambda *_args: 0)
    monkeypatch.setattr('agents.artifacts.personas_of', lambda *_args: ('p', []))  # (8.00.00) no panel to reuse yet
    ctx, fake = _ctx(node_type, SCOPE)
    step.start(ctx)
    sent = fake.call_args.kwargs['body']
    assert (sent['categories'], sent['sources'], sent['subcategories']) == (
        ['billing', 'delivery'], ['webscraper'], [LATE])


def test_a_document_job_reads_them_by_its_own_names():
    ctx = node_ctx('prd', documents={'research': 'd_r'})
    ctx.agent = _agent(SCOPE)
    with stubbed_context_blocks():
        write_prd.start(ctx)
    expected = {**document_post_body('prd'), 'feedback_categories': ['billing', 'delivery'],
                'feedback_sources': ['webscraper'], 'feedback_subcategories': [LATE]}
    projects_fake(ctx).assert_called_once_with(
        'POST', '/projects/p1/document', body=expected, path_parameters={'project_id': 'p1'})
