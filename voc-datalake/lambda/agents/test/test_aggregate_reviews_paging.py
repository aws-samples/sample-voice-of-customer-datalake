"""The aggregate step counts every review in scope: the run's 30-day window, every page.

5.34.00 live: scope technical_support, 108 reviews in 30 days (102 of them on one day two weeks
earlier), and the aggregate reported "1 reviews → 1 problems" — it read a 7-day window while the
persona, research and document steps read 30, and it read one page of 100 at most.
"""
from __future__ import annotations

import json
from unittest.mock import MagicMock, patch

import pytest

from agents import store
from agents.graph import Node
from agents.nodes import aggregate_reviews
from agents.nodes.base import NodeContext
from shared.prompt_labels import PromptLabels
from shared.ws_repo import WorkspaceScope

AGENT = {'agent_id': 'ag_1', 'scope': {'all': False, 'categories': ['technical_support']}}
ANSWER = {'title': 'Support is slow', 'problem_summary': 's', 'research_question': 'q',
          'top_problems': [{'title': 'Slow replies', 'category': 'technical_support', 'review_ids': ['fb_0']}]}


def _corpus(n: int) -> list[dict]:
    return [{'feedback_id': f'fb_{i}', 'category': 'technical_support', 'urgency': 'low', 'text': f'r{i}'}
            for i in range(n)]


class _FeedbackRoute:
    """``GET /feedback`` over ``corpus``: offset/limit pages with the window's ``total``."""

    def __init__(self, corpus: list[dict]):
        self.corpus = corpus
        self.queries: list[dict] = []

    def __call__(self, _method: str, _path: str, _claims: dict, *, query: dict) -> dict:
        self.queries.append(query)
        offset, limit = query.get('offset', 0), query['limit']
        page = self.corpus[offset:offset + limit]
        return {'count': len(page), 'total': len(self.corpus), 'offset': offset, 'items': page}


def _run(route: _FeedbackRoute, params: dict | None = None, labels: MagicMock | None = None,
         agent: dict = AGENT) -> dict:
    node = Node(id='aggregate', type='aggregate_reviews', title='Aggregate', instructions='', role='worker',
                params=params or {})
    ctx = NodeContext(agent=agent, run={'run_id': 'ar_1', 'context': {}}, node=node, envelope='', claims={})
    with (
        patch('agents.principal.metrics', side_effect=route),
        patch('agents.context_blocks.company_context', return_value=''),
        patch('agents.context_blocks.memories', return_value=''),
        patch('agents.llm.ask', return_value=json.dumps(ANSWER)),
        patch.object(aggregate_reviews, 'load_prompt_labels', labels or MagicMock(return_value=PromptLabels())),
        patch.object(aggregate_reviews, 'get_aggregates_table', return_value=None),
    ):
        return aggregate_reviews.start(ctx)


def test_two_pages_of_reviews_are_all_counted():
    route = _FeedbackRoute(_corpus(108))

    result = _run(route)

    assert result['summary'].startswith('108 reviews → 1 problems')
    assert result['updates']['aggregate']['review_count'] == 108
    assert [q['offset'] for q in route.queries] == [0, 100]


def test_the_window_is_the_runs_thirty_days_unless_the_step_sets_days():
    route = _FeedbackRoute(_corpus(3))
    _run(route)
    assert route.queries[0]['days'] == 30

    route = _FeedbackRoute(_corpus(3))
    _run(route, {'days': 7})
    assert route.queries[0]['days'] == 7


def test_an_exact_page_stops_at_the_total():
    route = _FeedbackRoute(_corpus(100))

    _run(route)

    assert len(route.queries) == 1


def test_paging_stops_at_the_page_cap():
    route = _FeedbackRoute(_corpus(aggregate_reviews.PAGE_SIZE * (aggregate_reviews.MAX_PAGES_PER_CATEGORY + 2)))

    _run(route)

    assert len(route.queries) == aggregate_reviews.MAX_PAGES_PER_CATEGORY


def _run_scoped(scope: dict) -> list[dict]:
    """The ``GET /feedback`` filter sets (no window or paging) an aggregate of an agent with ``scope`` asks for."""
    route = _FeedbackRoute(_corpus(3))
    _run(route, agent={'agent_id': 'ag_1', 'scope': scope})
    return [{k: v for k, v in q.items() if k not in ('days', 'limit', 'offset')} for q in route.queries]


def test_a_subcategory_scope_reads_its_subcategories_only_never_the_whole_category():
    """(8.00.00) It read the whole category the subcategories belong to."""
    scope = {'all': False, 'categories': [], 'subcategories': [
        {'category': 'delivery', 'name': 'late'}, {'category': 'delivery', 'name': 'lost'}]}
    assert _run_scoped(scope) == [{'category': 'delivery', 'subcategory': 'late,lost'}]


def test_whole_categories_stay_whole_beside_a_narrowed_one():
    scope = {'all': False, 'categories': ['billing'], 'subcategories': [
        {'category': 'delivery', 'name': 'late'}, {'category': 'billing', 'name': 'refunds'}]}
    # billing is in scope whole (its pair narrows nothing); delivery is read for `late` only.
    assert _run_scoped(scope) == [{'category': 'billing'}, {'category': 'delivery', 'subcategory': 'late'}]


@pytest.mark.parametrize(('scope', 'expected'), [
    ({'all': True, 'sources': ['webscraper', 'app_reviews']}, [{'source': 'webscraper,app_reviews'}]),
    ({'all': False, 'categories': ['billing', 'delivery'], 'sources': ['webscraper']},
     [{'source': 'webscraper', 'category': 'billing'}, {'source': 'webscraper', 'category': 'delivery'}]),
], ids=['every-category', 'some-categories'])
def test_every_query_carries_the_scopes_sources(scope, expected):
    """(8.00.00) ``scope.sources`` was ignored: the aggregate read every source's reviews."""
    assert _run_scoped(scope) == expected


@pytest.mark.parametrize('scope', [None, WorkspaceScope('ws_01JD8X6V3KQ0Z5R7T9W2M4N6PA')], ids=['deployment', 'workspace'])
def test_the_prompts_labels_are_the_runs_own_workspaces(scope):
    """(W1, 7.617.00) A workspace's run names its categories with its own labels, never the deployment's."""
    labels = MagicMock(return_value=PromptLabels())
    store.bind_scope(scope)
    try:
        _run(_FeedbackRoute(_corpus(3)), labels=labels)
    finally:
        store.bind_scope(None)
    assert labels.call_args.kwargs['workspace'] == scope
