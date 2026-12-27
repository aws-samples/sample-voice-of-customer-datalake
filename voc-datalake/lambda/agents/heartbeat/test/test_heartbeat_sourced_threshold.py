"""A ``threshold`` trigger over ``scope.sources`` (8.00.00, the owner's decision of 2026-12-26).

With sources the heartbeat sums each category's per-source counters
(``METRIC#daily_source_category_sentiment#<source>#<category>#<label>``) over the scope's sources and the four
sentiment labels, in the pass's own keys; without sources it reads the category counter as before. A count that reads
a day before the scope's ``source_counters_from`` row still fires, and says ``counts_start`` (tenet 2). moto tables,
``evaluate`` on a frozen clock, and one whole tick for the run's recorded ``trigger_detail``.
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


def _threshold(count: int) -> dict[str, Any]:
    return {'kind': 'threshold', 'count': count, 'per': 'category', 'window_days': 7}


def _agent(*, count: int = 5, sources: list[str] | None = None, **scope: Any) -> dict[str, Any]:
    """An agent as stored (the store's own validation), watching ``shipping`` unless ``scope`` says otherwise."""
    body_scope = {'all': False, 'categories': ['shipping'], **scope, **({'sources': sources} if sources else {})}
    fields = store.normalize_agent(agent_body(scope=body_scope, triggers=[_threshold(count)]), CATEGORIES)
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

    def test_a_subcategory_bucket_is_never_read_per_source(self):
        """A stored scope naming a subcategory beside sources (the store refuses it since 8.00.00) reads its
        categories only: the per-source counters have no subcategory."""
        agent = {**_agent(sources=SOURCES), 'scope': {'all': False, 'categories': ['shipping'], 'sources': ['web'],
                                                      'subcategories': [{'category': 'billing', 'name': 'refund'}]}}
        read = MagicMock(return_value={})
        with agents_env() as env, patch.object(hb, 'daily_counts', read):
            assert hb.evaluate(agent, _ctx(env)).trigger is None
        assert [call.args[1] for call in read.call_args_list] == [
            f'METRIC#daily_source_category_sentiment#web#shipping#{label}'
            for label in ('positive', 'negative', 'neutral', 'mixed')]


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
    def test_the_buckets_that_fit_the_reads(self):
        assert sourced.bucket_cap(['web']) == 200
        assert sourced.bucket_cap([f's{n}' for n in range(20)]) == 10
        assert sourced.bucket_cap([f's{n}' for n in range(21)]) == 9
        assert sourced.bucket_cap([]) == 200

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
