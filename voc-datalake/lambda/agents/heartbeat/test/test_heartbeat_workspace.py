"""agents/heartbeat/handler.py with the engineering scope set (3g3-r2b, moto): each tick also walks default's workspace,
whose agents' triggers read its own feedback and counters and whose runs start there, each acting as an owner who is
still a member; the deployment's pass wakes its engineering agents only, its general agents counted as moved to
default. Without the setting the tick is the deployment's alone, as before (test_heartbeat.py)."""
from __future__ import annotations

from collections.abc import Generator
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from typing import Any
from unittest.mock import MagicMock, patch

import pytest

from agents.heartbeat import handler as hb
from shared import agent_runs_scope
from shared import agents_store as store
from shared.scoped_query import SortRange, query_partition
from shared.test.agents_fixtures import CATEGORIES, agent_body, agents_env
from shared.workspace_settings import settings_key
from shared.ws_repo import WorkspaceScope, date_pk, metric_pk

NOW = datetime(2026, 10, 5, 9, 30, tzinfo=UTC)
CREATED = NOW - timedelta(days=3)
WS = 'ws_01JD8X6V3KQ0Z5R7T9W2M4N6PA'
SCOPE = WorkspaceScope(WS)


def _context() -> MagicMock:
    context = MagicMock()
    context.get_remaining_time_in_millis.return_value = 60_000
    return context


@contextmanager
def _tick_env(*, scope_set: bool = True, member: bool = True) -> Generator[tuple[Any, MagicMock], None, None]:
    with agents_env() as env, \
            patch.object(hb, 'FEEDBACK_TABLE', env.feedback.name), \
            patch.object(hb, 'AGGREGATES_TABLE', env.aggregates.name), \
            patch.object(hb, 'get_dynamodb_resource', return_value=env.resource), \
            patch.object(hb, 'is_current_member', return_value=member) as membership, \
            patch.object(agent_runs_scope, 'ENGINEERING_SCOPE', WS if scope_set else 'default'):
        env.aggregates.put_item(Item={**settings_key(WS, 'categories'), 'categories': CATEGORIES})
        yield env, membership


def _agent(env: Any, workspace: WorkspaceScope | None) -> dict:
    fields = store.normalize_agent(agent_body(enabled=True), CATEGORIES)
    fields['workflow_id'] = 'wf_default'
    return store.create_agent(env.agents, fields, created_by='sub-owner', now=CREATED, workspace=workspace)


def _review(env: Any, feedback_id: str, *, at: datetime, workspace: WorkspaceScope | None) -> None:
    day = at.strftime('%Y-%m-%d')
    pk = 'SOURCE#web' if workspace is None else f'WS#{workspace.ws}#SOURCE#web'
    env.feedback.put_item(Item={'pk': pk, 'sk': f'FEEDBACK#{feedback_id}',
                                'gsi1pk': f'DATE#{day}' if workspace is None else date_pk(workspace, day),
                                'gsi1sk': f'{at.isoformat()}#{feedback_id}', 'category': 'shipping'})


def _rows(env: Any) -> list[dict]:
    return env.agents.scan(ConsistentRead=True)['Items']


class TestATickWithTheEngineeringScopeSet:
    def test_default_s_agent_runs_on_its_own_workspace_s_reviews_in_its_own_keys(self):
        with _tick_env() as (env, membership):
            agent = _agent(env, SCOPE)
            for name in ('a', 'b'):
                _review(env, name, at=NOW - timedelta(minutes=5), workspace=SCOPE)
            summary = hb.run_heartbeat(_context(), now=NOW)
            assert summary['started'] == 1, summary
            stored = store.get_agent(env.agents, agent['agent_id'], workspace=SCOPE)
            assert stored is not None
            run = store.get_run(env.agents, agent['agent_id'], stored['active_run_id'], workspace=SCOPE)
            assert run is not None
            assert (run['trigger'], run['workspace_id']) == ('new_reviews', WS)
            assert all(str(row['pk']).startswith(f'WS#{WS}#') for row in _rows(env))
            membership.assert_called_with(WS, 'sub-owner')

    def test_the_deployment_s_reviews_never_count_for_default_s_agent(self):
        with _tick_env() as (env, _membership):
            _agent(env, SCOPE)
            for name in ('a', 'b'):
                _review(env, name, at=NOW - timedelta(minutes=5), workspace=None)
            assert hb.run_heartbeat(_context(), now=NOW)['started'] == 0

    def test_the_deployment_s_general_agent_is_counted_moved_and_never_run(self):
        with _tick_env() as (env, _membership):
            _agent(env, None)
            _review(env, 'a', at=NOW - timedelta(minutes=5), workspace=None)
            summary = hb.run_heartbeat(_context(), now=NOW)
            assert summary['outcomes'] == {'moved_to_default': 1}
            assert summary['started'] == 0
            env.sfn.start_execution.assert_not_called()

    def test_an_owner_who_left_the_workspace_starts_nothing_and_the_skip_is_its_own(self):
        with _tick_env(member=False) as (env, _membership):
            agent = _agent(env, SCOPE)
            _review(env, 'a', at=NOW - timedelta(minutes=5), workspace=SCOPE)
            assert hb.run_heartbeat(_context(), now=NOW)['outcomes'] == {'owner_not_member': 1}
            stored = store.get_agent(env.agents, agent['agent_id'], workspace=SCOPE)
            assert stored is not None
            assert stored['last_skip_reason'] == 'owner_not_member'
            env.sfn.start_execution.assert_not_called()


    def test_an_engineering_agent_in_the_workspace_is_readied_there(self):
        """3g3-c slice 3a: once the engineering scope is default's id the engineering agents are default's (M2's
        copies): one in default's workspace is readied in its pass, its skip recorded on its own row there."""
        with _tick_env() as (env, _membership), patch.object(hb.engineering, 'ready', return_value=None) as readied:
            agent = _agent(env, SCOPE)
            store.set_agent_attributes(env.agents, agent['agent_id'], {'engineering': {'feedback_type': 'bug'}},
                                       workspace=SCOPE)
            _review(env, 'a', at=NOW - timedelta(minutes=5), workspace=SCOPE)
            assert hb.run_heartbeat(_context(), now=NOW)['outcomes'] == {'not_set_up': 1}
            stored = store.get_agent(env.agents, agent['agent_id'], workspace=SCOPE)
            assert stored is not None
            assert stored['last_skip_reason'] == 'not_set_up'
            readied.assert_called_once()
            env.sfn.start_execution.assert_not_called()

    def test_the_deployments_original_is_never_readied_or_written(self):
        """In the deployment's pass after the step 7 deploy, an engineering agent is M2's original (M4's cleanup
        removes it): never readied, and nothing of it is written (its row as it was)."""
        with _tick_env() as (env, _membership), patch.object(hb.engineering, 'ready') as readied:
            agent = _agent(env, None)
            store.set_agent_attributes(env.agents, agent['agent_id'], {'engineering': {'feedback_type': 'bug'}},
                                       workspace=None)
            before = store.get_agent(env.agents, agent['agent_id'], workspace=None)
            assert hb.run_heartbeat(_context(), now=NOW)['outcomes'] == {hb.ENGINEERING_IN_DEFAULT: 1}
            assert store.get_agent(env.agents, agent['agent_id'], workspace=None) == before
            readied.assert_not_called()
            env.sfn.start_execution.assert_not_called()


class TestTheEngineeringAgentsIssuesInDefault:
    """3g3-c slice 3: the engineering agents' issue triggers read their pass's own scope once it is default's."""

    def test_the_issue_read_names_the_passs_own_channel_partition(self):
        from agents.heartbeat import issues
        from shared.feedback_partitions import channel_partition

        table = MagicMock()
        table.query.return_value = {'Items': []}
        list(issues.issue_items(table, NOW - timedelta(days=1), workspace=SCOPE))
        list(issues.issue_items(table, NOW - timedelta(days=1)))
        keys = [str(call.kwargs['KeyConditionExpression'].get_expression()['values'][0].get_expression()['values'][1])
                for call in table.query.call_args_list]
        assert keys == [channel_partition(SCOPE, issues.ISSUE_CHANNEL), channel_partition(None, issues.ISSUE_CHANNEL)]

    def test_defaults_pass_builds_the_triage_gate_and_the_deployments_does_not(self):
        seen: dict[Any, frozenset[str]] = {}

        def process(_table, _agent, ctx):
            seen[None if ctx.workspace is None else ctx.workspace.ws] = ctx.triage_connections
            return 'not_due'

        with _tick_env() as (env, _membership), \
                patch.object(hb.issues, 'triage_connections', return_value=frozenset({'conn_1'})), \
                patch.object(hb, 'process_agent', side_effect=process):
            _agent(env, SCOPE)
            engineering = _agent(env, None)
            store.set_agent_attributes(env.agents, engineering['agent_id'], {'engineering': {'feedback_type': 'bug'}},
                                       workspace=None)
            hb.run_heartbeat(_context(), now=NOW)
        assert seen[SCOPE.ws] == frozenset({'conn_1'})
        assert seen.get(None, frozenset()) == frozenset()


class TestTheHeartbeatsWiringInDefault:
    """Default's pass hands its own scope to the issue read and to a disabled engineering agent's lock heal."""

    def test_the_issue_trigger_reads_the_passs_scope(self):
        ctx = MagicMock(workspace=SCOPE, triage_connections=frozenset({'conn_1'}))
        with patch.object(hb.issues, 'find_issue', return_value=None) as found:
            assert hb._issue_due({}, {}, ctx, MagicMock(), MagicMock()) is None
        assert (found.call_args.kwargs['workspace'], found.call_args.kwargs['triage_watched']) == (
            SCOPE, frozenset({'conn_1'}))

    def test_a_disabled_engineering_agents_lock_is_healed_in_defaults_pass(self):
        with _tick_env() as (env, _membership), patch.object(hb, '_heal_lock', return_value=False) as healed:
            agent = _agent(env, SCOPE)
            store.set_agent_attributes(env.agents, agent['agent_id'], {
                'engineering': {'feedback_type': 'bug'}, 'enabled': False, 'active_run_id': 'ar_0123456789abcd'},
                workspace=SCOPE)
            hb.run_heartbeat(_context(), now=NOW)
        assert [call.args[3] for call in healed.call_args_list] == [SCOPE]


class TestATickWithoutTheSetting:
    def test_is_the_deployment_s_alone_and_never_reads_a_workspace(self):
        with _tick_env(scope_set=False) as (env, membership):
            _agent(env, SCOPE)
            _agent(env, None)
            for name in ('a', 'b'):
                _review(env, name, at=NOW - timedelta(minutes=5), workspace=None)
            summary = hb.run_heartbeat(_context(), now=NOW)
            assert summary['started'] == 1, summary
            membership.assert_not_called()


class TestTheReadsInAScope:
    def test_the_counters_partition_is_the_workspace_s(self):
        assert hb.bucket_pk('shipping', SCOPE) == metric_pk(SCOPE, 'daily_category', 'shipping')
        assert hb.bucket_pk('shipping#late', SCOPE) == metric_pk(SCOPE, 'daily_subcategory', 'shipping', 'late')
        assert hb.bucket_pk('shipping') == 'METRIC#daily_category#shipping'

    def test_daily_counts_read_the_workspace_s_counter_only(self):
        with _tick_env() as (env, _membership):
            pk = hb.bucket_pk('shipping', SCOPE)
            env.aggregates.put_item(Item={'pk': pk, 'sk': '2026-10-04', 'count': Decimal(3)})
            env.aggregates.put_item(Item={'pk': 'METRIC#daily_category#shipping', 'sk': '2026-10-04',
                                          'count': Decimal(9)})
            assert hb.daily_counts(env.aggregates, pk, '2026-10-01', '2026-10-05', SCOPE) == {'2026-10-04': 3}

    @pytest.mark.parametrize('scope_set', [True, False])
    def test_runs_workspace_is_the_one_workspace_once_set(self, scope_set):
        with patch.object(agent_runs_scope, 'ENGINEERING_SCOPE', WS if scope_set else 'default'):
            assert agent_runs_scope.runs_workspace() == (SCOPE if scope_set else None)


class TestAStrictSortBound:
    """shared/scoped_query.py ``SortRange('gt', …)``: the review walk's ``gsi1sk > cursor``, in both forms."""

    def test_its_two_forms_are_strict(self):
        assert SortRange('gsi1sk', 'gt', 'x').expression() == ('#sk > :sk0', {'#sk': 'gsi1sk'}, {':sk0': 'x'})
        rendered = SortRange('gsi1sk', 'gt', 'x').condition().get_expression()
        assert (rendered['operator'], rendered['values'][1]) == ('>', 'x')

    def test_in_a_workspace_the_item_at_the_cursor_is_left_out(self):
        with _tick_env() as (env, _membership):
            at = NOW - timedelta(minutes=5)
            _review(env, 'a', at=at, workspace=SCOPE)
            _review(env, 'b', at=at + timedelta(seconds=1), workspace=SCOPE)
            cursor = f'{at.isoformat()}#a'
            page = query_partition(SCOPE, env.feedback, 'gsi1pk', date_pk(SCOPE, at.strftime('%Y-%m-%d')),
                                   sort=SortRange('gsi1sk', 'gt', cursor), IndexName=hb.FEEDBACK_BY_DATE_INDEX)
            assert [item['sk'] for item in page['Items']] == ['FEEDBACK#b']
