"""A ``threshold`` trigger over ``scope.sources`` (8.00.00, the owner's decisions of 2026-12-26 and 2026-12-27).

With sources the heartbeat sums each category's per-source counters
(``METRIC#daily_source_category_sentiment#<source>#<category>#<label>``) over the scope's sources and the four
sentiment labels, and each subcategory's (``METRIC#daily_source_subcategory#<source>#<category>#<subcategory>``, no
label) over the scope's sources, in the pass's own keys; without sources it reads the category or subcategory counter
as before. A count that reads a day before the scope's ``source_counters_from`` row still fires, and says
``counts_start`` (tenet 2). moto tables, ``evaluate`` on a frozen clock, and one whole tick for the run's recorded
``trigger_detail``.
"""
from __future__ import annotations

from collections.abc import Generator
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from typing import Any
from unittest.mock import MagicMock, patch

from agents.heartbeat import handler as hb
from agents.heartbeat import sourced_threshold as sourced
from shared import agents_store as store
from shared.test.agents_fixtures import CATEGORIES, AgentsEnv, agent_body, agents_env
from shared.ws_repo import WorkspaceScope

NOW = datetime(2026, 10, 5, 9, 30, tzinfo=UTC)
TODAY, YESTERDAY, TOMORROW = '2026-10-05', '2026-10-04', '2026-10-06'
CREATED = NOW - timedelta(days=3)   # its count starts on 2026-10-02 (the agent's creation day)
WS = 'ws_01JD8X6V3KQ0Z5R7T9W2M4N6PA'
SCOPE = WorkspaceScope(WS)
SOURCES = ['web', 'app_store']


def _threshold(count: int, per: str = 'category') -> dict[str, Any]:
    return {'kind': 'threshold', 'count': count, 'per': per, 'window_days': 7}


def _agent(*, count: int = 5, sources: list[str] | None = None, per: str = 'category', **scope: Any) -> dict[str, Any]:
    """An agent as stored (the store's own validation), watching ``shipping`` unless ``scope`` says otherwise."""
    body_scope = {'all': False, 'categories': ['shipping'], **scope, **({'sources': sources} if sources else {})}
    fields = store.normalize_agent(agent_body(scope=body_scope, triggers=[_threshold(count, per)]), CATEGORIES)
    return {**fields, 'agent_id': 'ag_0123456789ab', 'created_at': store.iso(CREATED)}


def _ctx(env: AgentsEnv, workspace: WorkspaceScope | None = None) -> hb.Context:
    return hb.Context(feedback_table=env.feedback, aggregates_table=env.aggregates, categories_config=CATEGORIES,
                      now=NOW, workspace=workspace)


def _pk(name: str, workspace: WorkspaceScope | None) -> str:
    return name if workspace is None else f'WS#{workspace.ws}#{name}'


def _per_source(env: AgentsEnv, source: str, label: str, day: str, count: int, *, category: str = 'shipping',
                workspace: WorkspaceScope | None = None) -> None:
    pk = _pk(f'METRIC#daily_source_category_sentiment#{source}#{category}#{label}', workspace)
    env.aggregates.put_item(Item={'pk': pk, 'sk': day, 'count': Decimal(count)})


def _per_source_sub(env: AgentsEnv, source: str, subcategory: str, day: str, count: int, *,
                    workspace: WorkspaceScope | None = None) -> None:
    pk = _pk(f'METRIC#daily_source_subcategory#{source}#shipping#{subcategory}', workspace)
    env.aggregates.put_item(Item={'pk': pk, 'sk': day, 'count': Decimal(count)})


def _category(env: AgentsEnv, day: str, count: int, workspace: WorkspaceScope | None = None) -> None:
    env.aggregates.put_item(Item={'pk': _pk('METRIC#daily_category#shipping', workspace), 'sk': day,
                                  'count': Decimal(count)})


def _counts_from(env: AgentsEnv, day: str, workspace: WorkspaceScope | None = None) -> None:
    env.aggregates.put_item(Item={'pk': _pk('METRIC#meta', workspace), 'sk': 'source_counters_from', 'date': day})


def _world(env: AgentsEnv, workspace: WorkspaceScope | None = None) -> None:
    """Five shipping reviews from the scope's sources (three labels, two days), ten from another source, fifty on the
    category counter of every source; counts whole since September."""
    _per_source(env, 'web', 'negative', TODAY, 2, workspace=workspace)
    _per_source(env, 'web', 'positive', TODAY, 1, workspace=workspace)
    _per_source(env, 'app_store', 'mixed', YESTERDAY, 2, workspace=workspace)
    _per_source(env, 'email', 'negative', TODAY, 10, workspace=workspace)
    _per_source(env, 'web', 'negative', TODAY, 7, category='billing', workspace=workspace)
    _category(env, TODAY, 50, workspace)
    _counts_from(env, '2026-09-01', workspace)


class TestTheCount:
    def test_sums_the_scopes_sources_and_every_label_of_its_category_only(self):
        with agents_env() as env:
            _world(env)
            decision = hb.evaluate(_agent(sources=SOURCES), _ctx(env))
            assert (decision.trigger, decision.detail) == ('threshold', {'bucket': 'shipping', 'count': 5,
                                                                         'sources': SOURCES})
            assert decision.agent_sets == {'threshold_since': TODAY, 'threshold_baseline': {'shipping': 3}}
            assert hb.evaluate(_agent(count=6, sources=SOURCES), _ctx(env)).trigger is None

    def test_a_trigger_without_sources_reads_the_category_counter_as_before(self):
        with agents_env() as env:
            _world(env)
            decision = hb.evaluate(_agent(), _ctx(env))
            assert decision.detail == {'bucket': 'shipping', 'count': 50}

    def test_in_a_workspace_only_its_own_counters_and_start_are_read(self):
        with agents_env() as env:
            _world(env, SCOPE)
            _per_source(env, 'web', 'negative', TODAY, 40)   # the deployment's: never this workspace's
            _counts_from(env, TOMORROW)
            decision = hb.evaluate(_agent(sources=SOURCES), _ctx(env, SCOPE))
            assert decision.detail == {'bucket': 'shipping', 'count': 5, 'sources': SOURCES}

    def test_a_scope_subcategory_beside_sources_reads_its_per_source_count(self):
        """(8.00.00, the owner's decision of 2026-12-27) A scope subcategory beside sources is read from the
        per-source subcategory counters, one partition per source and no sentiment split, after the categories."""
        agent = _agent(sources=SOURCES, subcategories=[{'category': 'billing', 'name': 'refund'}])
        read = MagicMock(return_value={})
        with agents_env() as env, patch.object(hb, 'daily_counts', read):
            assert hb.evaluate(agent, _ctx(env)).trigger is None
        assert [call.args[1] for call in read.call_args_list] == [
            *(f'METRIC#daily_source_category_sentiment#{source}#shipping#{label}'
              for source in SOURCES for label in ('positive', 'negative', 'neutral', 'mixed')),
            'METRIC#daily_source_subcategory#web#billing#refund',
            'METRIC#daily_source_subcategory#app_store#billing#refund']


class TestPerSubcategory:
    """(8.00.00, the owner's decision of 2026-12-27) ``per: subcategory`` beside sources: each configured subcategory
    of the scope's categories counts its per-source rows over the scope's sources only."""

    def test_sums_the_scopes_sources_of_one_subcategory(self):
        with agents_env() as env:
            _world(env)
            _per_source_sub(env, 'web', 'late', TODAY, 2)
            _per_source_sub(env, 'app_store', 'late', YESTERDAY, 1)
            _per_source_sub(env, 'email', 'late', TODAY, 30)      # not a scope source
            _per_source_sub(env, 'web', 'damaged', TODAY, 1)
            env.aggregates.put_item(Item={'pk': 'METRIC#daily_subcategory#shipping#late', 'sk': TODAY,
                                          'count': Decimal(40)})   # every source's: not read with sources
            decision = hb.evaluate(_agent(count=3, sources=SOURCES, per='subcategory'), _ctx(env))
            assert (decision.trigger, decision.detail) == ('threshold', {'bucket': 'shipping#late', 'count': 3,
                                                                         'sources': SOURCES})
            assert decision.agent_sets['threshold_baseline'] == {'shipping#late': 2, 'shipping#damaged': 1}
            assert hb.evaluate(_agent(count=4, sources=SOURCES, per='subcategory'), _ctx(env)).trigger is None

    def test_in_a_workspace_only_its_own_rows_are_read(self):
        with agents_env() as env:
            _world(env, SCOPE)
            _per_source_sub(env, 'web', 'late', TODAY, 3, workspace=SCOPE)
            _per_source_sub(env, 'web', 'late', TODAY, 50)   # the deployment's: never this workspace's
            decision = hb.evaluate(_agent(count=3, sources=SOURCES, per='subcategory'), _ctx(env, SCOPE))
            assert decision.detail == {'bucket': 'shipping#late', 'count': 3, 'sources': SOURCES}
            assert hb.evaluate(_agent(count=4, sources=SOURCES, per='subcategory'), _ctx(env, SCOPE)).trigger is None

    def test_a_partial_count_says_so(self):
        with agents_env() as env:
            _world(env)
            _counts_from(env, YESTERDAY)
            _per_source_sub(env, 'web', 'late', TODAY, 3)
            assert hb.evaluate(_agent(count=3, sources=SOURCES, per='subcategory'), _ctx(env)).detail == {
                'bucket': 'shipping#late', 'count': 3, 'sources': SOURCES, 'counts_start': YESTERDAY}


class TestAPartialWindow:
    def test_a_count_reaching_before_the_counters_start_fires_and_says_so(self):
        with agents_env() as env:
            _world(env)
            _counts_from(env, YESTERDAY)
            assert hb.evaluate(_agent(sources=SOURCES), _ctx(env)).detail == {
                'bucket': 'shipping', 'count': 5, 'sources': SOURCES, 'counts_start': YESTERDAY}

    def test_no_start_row_means_no_day_is_whole_yet(self):
        with agents_env() as env:
            _world(env)
            env.aggregates.delete_item(Key={'pk': 'METRIC#meta', 'sk': 'source_counters_from'})
            assert hb.evaluate(_agent(sources=SOURCES), _ctx(env)).detail['counts_start'] == TOMORROW

    def test_a_baseline_after_the_start_counts_whole_days_only(self):
        with agents_env() as env:
            _world(env)
            _counts_from(env, YESTERDAY)
            agent = {**_agent(count=3, sources=SOURCES), 'threshold_since': YESTERDAY,
                     'threshold_baseline': {'shipping': 0}}
            assert 'counts_start' not in hb.evaluate(agent, _ctx(env)).detail

    def test_no_fire_reads_no_start_row(self):
        with agents_env() as env, patch.object(sourced, 'counts_start') as start:
            _world(env)
            assert hb.evaluate(_agent(count=6, sources=SOURCES), _ctx(env)).trigger is None
        start.assert_not_called()

    def test_the_rule_on_its_own(self):
        assert sourced.first_counted_day('2026-09-29', None) == '2026-09-29'
        assert sourced.first_counted_day('2026-09-29', '2026-10-02') == '2026-10-02'
        assert sourced.first_counted_day('2026-09-29', '2026-09-01') == '2026-09-29'
        assert sourced.partial_detail('2026-10-02', '2026-10-02') == {}
        assert sourced.partial_detail('2026-10-01', '2026-10-02') == {'counts_start': '2026-10-02'}


class TestTheReadCap:
    def test_a_category_costs_four_reads_per_source_and_a_subcategory_one(self):
        assert sourced.bucket_reads('shipping', ['web', 'app_store']) == 8
        assert sourced.bucket_reads('shipping#late', ['web', 'app_store']) == 2
        twenty = [f's{n}' for n in range(20)]
        categories = [f'c{n}' for n in range(11)]
        assert sourced.capped(categories, twenty) == (categories[:10], 1)
        subcategories = [f'c#{n}' for n in range(41)]
        assert sourced.capped(subcategories, twenty) == (subcategories[:40], 1)
        assert sourced.capped(['a', 'a#b', 'b'], ['web']) == (['a', 'a#b', 'b'], 0)

    def test_the_first_bucket_is_read_even_past_the_cap(self):
        with patch.object(sourced, 'MAX_SOURCED_READS', 1):
            assert sourced.capped(['shipping', 'billing'], ['web']) == (['shipping'], 1)

    def test_reading_stops_at_the_first_bucket_that_does_not_fit(self):
        """Buckets are read in their order: a cheaper subcategory after an unread category stays unread too."""
        with patch.object(sourced, 'MAX_SOURCED_READS', 5):
            assert sourced.capped(['shipping', 'billing', 'shipping#late'], ['web']) == (['shipping'], 2)

    def test_the_buckets_past_the_cap_are_named_on_the_fire(self):
        with agents_env() as env, patch.object(sourced, 'MAX_SOURCED_READS', 4), \
                patch.object(hb.logger, 'warning') as warning:
            _world(env)
            agent = _agent(sources=['web'], count=3, all=True)
            decision = hb.evaluate(agent, _ctx(env))
            assert decision.detail == {'bucket': 'shipping', 'count': 3, 'sources': ['web'], 'unread_buckets': 1}
            assert decision.agent_sets['threshold_baseline'] == {'shipping': 3}   # billing, past the cap: unread
        assert warning.call_args.args[0] == 'Threshold over sources reads its first buckets only'


@contextmanager
def _tick_env() -> Generator[AgentsEnv, None, None]:
    with agents_env() as env, patch.object(hb, 'FEEDBACK_TABLE', env.feedback.name), \
            patch.object(hb, 'AGGREGATES_TABLE', env.aggregates.name), \
            patch.object(hb, 'get_dynamodb_resource', return_value=env.resource):
        yield env


def test_a_tick_records_the_partial_count_on_the_run_it_starts():
    with _tick_env() as env:
        _world(env)
        _counts_from(env, YESTERDAY)
        fields = store.normalize_agent(agent_body(
            enabled=True, scope={'all': False, 'categories': ['shipping'], 'sources': SOURCES},
            triggers=[_threshold(5)]), CATEGORIES)
        agent = store.create_agent(env.agents, {**fields, 'workflow_id': 'wf_default'}, created_by='admin-sub',
                                   now=CREATED, workspace=None)
        context = MagicMock()
        context.get_remaining_time_in_millis.return_value = 60_000
        assert hb.run_heartbeat(context, now=NOW)['started'] == 1
        stored = store.get_agent(env.agents, agent['agent_id'], workspace=None)
        assert stored is not None
        run = store.get_run(env.agents, agent['agent_id'], stored['active_run_id'], workspace=None)
        assert run is not None
        assert (run['trigger'], run['trigger_detail']) == ('threshold', {
            'bucket': 'shipping', 'count': 5, 'sources': SOURCES, 'counts_start': YESTERDAY})
