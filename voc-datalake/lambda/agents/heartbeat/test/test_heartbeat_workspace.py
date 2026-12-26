"""agents/heartbeat/handler.py with the engineering scope set (3g3-r2b, moto): each tick also walks default's workspace,
whose agents' triggers read its own feedback and counters and whose runs start there, each acting as an owner who is
still a member; the deployment's pass wakes its engineering agents only, its general agents counted as moved to
default. Since W1 (7.617.00) it also walks every other workspace with an agent on (shared/agents_on.py's registry,
which turning an agent on fills), each one's agents woken in its own keys on its own reviews, with or without the
setting; a workspace with no agent on rests in the registry (TestTheRegistrysWalk)."""
from __future__ import annotations

import json
from collections.abc import Generator, Mapping
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from typing import Any, Final
from unittest.mock import MagicMock, patch

import pytest
from botocore.exceptions import ClientError

from agents.heartbeat import handler as hb
from shared import agent_runs_scope, agents_on, engineering_scope
from shared import agents_store as store
from shared.exceptions import ServiceError
from shared.feedback_types import FEEDBACK_TYPE_KEY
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
def _tick_env(*, scope_set: bool = True, member: bool = True,
              not_active: frozenset[str] = frozenset()) -> Generator[tuple[Any, MagicMock], None, None]:
    """``not_active``: the workspaces whose status the walk reads as not active (a delete under way)."""
    with agents_env() as env, \
            patch.object(hb, 'FEEDBACK_TABLE', env.feedback.name), \
            patch.object(hb, 'AGGREGATES_TABLE', env.aggregates.name), \
            patch.object(hb, 'get_dynamodb_resource', return_value=env.resource), \
            patch.object(hb, 'is_current_member', return_value=member) as membership, \
            patch.object(hb, 'is_live_workspace', side_effect=lambda ws, _error: ws not in not_active), \
            patch.object(agent_runs_scope, 'ENGINEERING_SCOPE', WS if scope_set else 'default'), \
            patch.object(engineering_scope, 'ENGINEERING_SCOPE', WS if scope_set else 'default'):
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


def _woken_on_two_reviews(env: Any, agent: dict) -> dict:
    """The run a tick starts for ``agent`` (in WS) on two new reviews of WS, read in WS's keys."""
    for name in ('a', 'b'):
        _review(env, name, at=NOW - timedelta(minutes=5), workspace=SCOPE)
    summary = hb.run_heartbeat(_context(), now=NOW)
    assert summary['started'] == 1, summary
    stored = store.get_agent(env.agents, agent['agent_id'], workspace=SCOPE)
    assert stored is not None
    run = store.get_run(env.agents, agent['agent_id'], stored['active_run_id'], workspace=SCOPE)
    assert run is not None
    assert (run['trigger'], run['workspace_id']) == ('new_reviews', WS)
    return run


def _off_with_its_row_marked(env: Any, marked: datetime) -> dict:
    """An agent of WS that is off, WS's registry row put at ``marked`` (as an enable puts it, before its agent write)."""
    agent = _agent(env, SCOPE)
    store.update_agent(env.agents, agent['agent_id'], {'enabled': False}, updated_by='s', now=NOW, workspace=SCOPE)
    agents_on.mark_on(env.agents, WS, marked.isoformat())
    return agent


class TestATickWithTheEngineeringScopeSet:
    def test_default_s_agent_runs_on_its_own_workspace_s_reviews_in_its_own_keys(self):
        with _tick_env() as (env, membership):
            _woken_on_two_reviews(env, _agent(env, SCOPE))
            assert all(str(row['pk']).startswith(f'WS#{WS}#') for row in _rows(env) if row['pk'] != agents_on.REGISTRY_PK)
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


def _bug_report(env: Any, feedback_id: str, *, workspace: WorkspaceScope | None) -> None:
    """A bug report processed five minutes before NOW, in ``workspace``'s keys (None: the deployment's)."""
    _review(env, feedback_id, at=NOW - timedelta(minutes=5), workspace=workspace)
    pk = 'SOURCE#web' if workspace is None else f'WS#{workspace.ws}#SOURCE#web'
    env.feedback.update_item(Key={'pk': pk, 'sk': f'FEEDBACK#{feedback_id}'},
                             UpdateExpression='SET feedback_id = :id, dimensions = :dims',
                             ExpressionAttributeValues={':id': feedback_id, ':dims': {FEEDBACK_TYPE_KEY: 'bug'}})


#: An engineering agent of bug reports, every review in its scope, its cursor an hour before NOW.
BUG_AGENT: Final[Mapping[str, Any]] = {'engineering': {'feedback_type': 'bug'}, 'scope': {'all': True},
                                       'last_run_cursor': (NOW - timedelta(hours=1)).isoformat()}


class TestTheEngineeringAgentsReviewsInTheirPass:
    """(7.618.00, the 7.617.00 review's nit) An engineering agent's review reads (its new-reviews trigger, the reviews a
    threshold's run carries) are in its pass's own keys, as its threshold's counters are: with the engineering scope
    default's workspace, its bug reports there, never the deployment's."""

    @staticmethod
    def _ctx(env: Any) -> hb.Context:
        return hb.Context(feedback_table=env.feedback, aggregates_table=env.aggregates, categories_config=CATEGORIES,
                          now=NOW, workspace=SCOPE)

    def test_the_new_reviews_trigger_reads_the_workspaces_bug_reports(self):
        with _tick_env() as (env, _membership):
            _bug_report(env, 'fb_ws', workspace=SCOPE)
            _bug_report(env, 'fb_deployment', workspace=None)
            decision = hb.Decision()
            fired = hb._new_reviews_due({'kind': 'new_reviews', 'min_new': 1}, BUG_AGENT, self._ctx(env), decision)
            assert fired == {'new_reviews': 1}
            assert decision.feedback is not None
            assert (decision.feedback.count, decision.feedback.ids) == (1, ('fb_ws',))

    def test_a_thresholds_run_carries_the_workspaces_bug_reports(self):
        with _tick_env() as (env, _membership):
            _bug_report(env, 'fb_ws', workspace=SCOPE)
            _bug_report(env, 'fb_deployment', workspace=None)
            feedback = hb._engineering_feedback({'kind': store.TRIGGER_THRESHOLD, 'window_days': 7}, BUG_AGENT,
                                                self._ctx(env), 'bug')
            assert (feedback.count, feedback.ids) == (1, ('fb_ws',))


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
        assert [call.kwargs['workspace'] for call in healed.call_args_list] == [SCOPE]


class TestATickWithoutTheSetting:
    def test_wakes_the_deployments_agent_on_its_reviews_and_a_workspaces_on_its_own(self):
        """W1: the deployment's agent on the deployment's reviews; the workspace's agent (registered by its turning on)
        on its own, none of which are here, so it is checked and not due, its owner never read for a run."""
        with _tick_env(scope_set=False) as (env, membership):
            _agent(env, SCOPE)
            _agent(env, None)
            for name in ('a', 'b'):
                _review(env, name, at=NOW - timedelta(minutes=5), workspace=None)
            summary = hb.run_heartbeat(_context(), now=NOW)
            assert (summary['started'], summary['outcomes']) == (1, {'started': 1, 'not_due': 1}), summary
            assert all(call.args[0] == WS for call in membership.call_args_list)


OTHER = 'ws_01JD8X6V3KQ0Z5R7T9W2M4N6PB'
OTHER_SCOPE = WorkspaceScope(OTHER)


class TestTheRegistrysWalk:
    """W1 (7.617.00): without the engineering scope set, each workspace in the registry has its pass."""

    def test_a_registered_workspaces_agent_runs_on_its_own_reviews_in_its_own_keys(self):
        with _tick_env(scope_set=False) as (env, membership):
            _woken_on_two_reviews(env, _agent(env, SCOPE))
            membership.assert_called_with(WS, 'sub-owner')

    def test_another_workspaces_reviews_never_count(self):
        with _tick_env(scope_set=False) as (env, _membership):
            env.aggregates.put_item(Item={**settings_key(OTHER, 'categories'), 'categories': CATEGORIES})
            _agent(env, SCOPE)
            for name in ('a', 'b'):
                _review(env, name, at=NOW - timedelta(minutes=5), workspace=OTHER_SCOPE)
            assert hb.run_heartbeat(_context(), now=NOW)['started'] == 0

    def test_a_workspaces_engineering_agent_is_readied_in_that_workspaces_own_scope(self):
        """(8.00.00, W4) An engineering agent of a workspace that is not the deployment's engineering scope is readied
        in its own workspace's engineering scope (its run's keys are that workspace's), never skipped or the
        deployment's."""
        seen: list[str] = []

        def ready(_table, _agent):
            seen.append(engineering_scope.current_scope())

        with _tick_env(scope_set=False) as (env, _membership), patch.object(hb.engineering, 'ready',
                                                                            side_effect=ready):
            agent = _agent(env, SCOPE)
            store.set_agent_attributes(env.agents, agent['agent_id'], {'engineering': {'feedback_type': 'bug'}},
                                       workspace=SCOPE)
            outcomes = hb.run_heartbeat(_context(), now=NOW)['outcomes']
            stored = store.get_agent(env.agents, agent['agent_id'], workspace=SCOPE)
        assert (outcomes, seen, stored is not None and stored['last_skip_reason'],
                engineering_scope.current_scope()) == ({'not_set_up': 1}, [WS], 'not_set_up', 'default')

    def test_a_workspace_not_in_the_registry_is_never_read(self):
        """The walk is the registry's, never a scan: an agent written on without its row is not reached."""
        with _tick_env(scope_set=False) as (env, membership):
            _agent(env, SCOPE)
            env.agents.delete_item(Key=agents_on.registry_key(WS))
            _review(env, 'a', at=NOW - timedelta(minutes=5), workspace=SCOPE)
            _review(env, 'b', at=NOW - timedelta(minutes=5), workspace=SCOPE)
            assert hb.run_heartbeat(_context(), now=NOW) == {'evaluated': 0, 'started': 0, 'outcomes': {}}
            membership.assert_not_called()

    def test_a_workspace_with_no_agent_on_rests_in_the_registry_and_one_with_an_agent_on_stays(self):
        with _tick_env(scope_set=False) as (env, _membership):
            agent = _agent(env, SCOPE)
            _agent(env, OTHER_SCOPE)
            store.update_agent(env.agents, agent['agent_id'], {'enabled': False}, updated_by='s', now=NOW,
                               workspace=SCOPE)
            hb.run_heartbeat(_context(), now=NOW)
            assert [ws for ws, _since in agents_on.listed(env.agents)[0]] == [OTHER]

    def test_a_row_marked_while_its_agent_write_is_still_landing_is_not_rested_and_the_next_tick_wakes_it(self):
        """(7.617.00, the follow-up review's race) The registry row is put before the agent's write: a tick that reads the
        new row and lists the workspace's agents before that write lands sees none on. It does not rest a row marked
        within ``REST_AFTER`` of its start, so the next tick, the agent on by then, walks it and wakes it."""
        with _tick_env(scope_set=False) as (env, membership):
            # The enable as the Agents API makes it: the row first, just now; the agent's write not landed yet.
            agent = _off_with_its_row_marked(env, NOW - timedelta(seconds=5))
            hb.run_heartbeat(_context(), now=NOW)
            assert [ws for ws, _since in agents_on.listed(env.agents)[0]] == [WS]
            store.update_agent(env.agents, agent['agent_id'], {'enabled': True}, updated_by='s', now=NOW,
                               workspace=SCOPE)
            _woken_on_two_reviews(env, agent)
            membership.assert_called_with(WS, 'sub-owner')

    def test_an_old_row_with_no_agent_on_is_still_rested(self):
        with _tick_env(scope_set=False) as (env, _membership):
            _off_with_its_row_marked(env, NOW - hb.REST_AFTER - timedelta(seconds=1))
            hb.run_heartbeat(_context(), now=NOW)
            assert agents_on.listed(env.agents)[0] == []

    def test_a_deleting_workspaces_pass_reads_and_writes_none_of_its_agents_even_with_a_lock_to_heal(self):
        """(7.617.00, the final review) A workspace being deleted is skipped before its pass: no listing, no lock healed
        (an UpdateItem there would write a row back after the delete's agents sweep), its row neither rested nor
        released (the delete releases it); counted. Another workspace's pass is as before."""
        with _tick_env(scope_set=False, not_active=frozenset({WS})) as (env, _membership):
            agent = _agent(env, SCOPE)
            env.agents.update_item(Key=store.agent_key(agent['agent_id'], workspace=SCOPE),
                                   UpdateExpression='SET active_run_id = :run',
                                   ExpressionAttributeValues={':run': 'ar_019a2b3c4d5e0123'})   # (no such run: stale)
            _agent(env, OTHER_SCOPE)
            before = sorted(json.dumps(row, sort_keys=True, default=str) for row in env.agents.scan()['Items'])
            real, listed = store.list_agents, []

            def listing(table, *, workspace):
                listed.append(None if workspace is None else workspace.ws)
                return real(table, workspace=workspace)

            with patch.object(hb.store, 'list_agents', listing):
                outcomes = hb.run_heartbeat(_context(), now=NOW)['outcomes']
            after = sorted(json.dumps(row, sort_keys=True, default=str) for row in env.agents.scan()['Items'])
            assert (WS in listed, OTHER in listed, outcomes.get('workspaces_not_active')) == (False, True, 1)
            assert [row for row in after if f'WS#{WS}#' in row] == [row for row in before if f'WS#{WS}#' in row]
            assert [ws for ws, _since in agents_on.listed(env.agents)[0]] == [WS, OTHER]

    def test_a_status_read_that_fails_fails_that_workspaces_pass_alone_and_keeps_its_row(self):
        """(7.617.00, voc-eval2's 01:36) The status read raising for WS: WS's pass fails (``error`` 1, logged), its row
        is neither rested nor released, and OTHER is still walked."""
        with _tick_env(scope_set=False) as (env, _membership):
            _agent(env, SCOPE)
            _agent(env, OTHER_SCOPE)
            real, listed = store.list_agents, []

            def status(ws, error):
                if ws == WS:
                    raise ServiceError(error)
                return True

            def listing(table, *, workspace):
                listed.append(None if workspace is None else workspace.ws)
                return real(table, workspace=workspace)

            with patch.object(hb, 'is_live_workspace', side_effect=status), \
                    patch.object(hb.store, 'list_agents', listing):
                outcomes = hb.run_heartbeat(_context(), now=NOW)['outcomes']
            assert (outcomes.get('error'), WS in listed, OTHER in listed) == (1, False, True)
            assert [ws for ws, _since in agents_on.listed(env.agents)[0]] == [WS, OTHER]

    def test_a_paused_workspaces_row_rests_and_its_resume_wakes_the_agent_at_the_next_tick(self):
        """(7.617.00, the final review's must-fix) A workspace whose only agent on is paused has no agent the tick wakes,
        so a tick past ``REST_AFTER`` rests its row; the resume puts the row again (``set_paused``), so the next tick
        walks it and wakes the agent."""
        with _tick_env(scope_set=False) as (env, membership):
            agent = _agent(env, SCOPE)
            store.set_paused(env.agents, agent['agent_id'], True, by='s', username='s', now=NOW, workspace=SCOPE)
            hb.run_heartbeat(_context(), now=CREATED + hb.REST_AFTER)
            assert agents_on.listed(env.agents)[0] == []
            store.set_paused(env.agents, agent['agent_id'], False, by='s', username='s', now=NOW, workspace=SCOPE)
            assert [ws for ws, _since in agents_on.listed(env.agents)[0]] == [WS]
            _woken_on_two_reviews(env, agent)
            membership.assert_called_with(WS, 'sub-owner')

    def test_a_row_whose_since_cannot_be_read_with_no_agent_on_is_rested(self):
        """(7.618.00, voc-lead's 00:25) A ``since`` no time can be read from is rested as before the margin: it costs one
        walk a tick if kept, and a row the Agents API writes always holds an ISO time."""
        with _tick_env(scope_set=False) as (env, _membership):
            _off_with_its_row_marked(env, NOW)
            env.agents.put_item(Item={**agents_on.registry_key(WS), 'workspace_id': WS, 'since': 'not a time'})
            hb.run_heartbeat(_context(), now=NOW)
            assert agents_on.listed(env.agents)[0] == []

    def test_a_workspace_cut_short_mid_pass_is_where_the_next_tick_starts(self):
        """(7.618.00, the 7.617.00 review's should-fix) Out of time inside a workspace's pass, before its agent's tick:
        the cursor is saved at that workspace, not the next one, so it is first in the next tick's order rather than
        last (under steady load it would keep missing its turn); its row is not rested."""
        with _tick_env(scope_set=False) as (env, membership):
            _agent(env, SCOPE)
            _agent(env, OTHER_SCOPE)
            context = _context()
            real = store.list_agents

            def listing(table, *, workspace):
                if workspace is not None and workspace.ws == WS:   # (the time runs out once WS's pass has begun)
                    context.get_remaining_time_in_millis.return_value = hb.TIME_RESERVE_MS - 1
                return real(table, workspace=workspace)

            with patch.object(hb.store, 'list_agents', listing):
                outcomes = hb.run_heartbeat(context, now=NOW)['outcomes']
            assert outcomes == {'out_of_time': 1, 'workspaces_left': 1}
            assert agents_on.listed(env.agents)[1] == WS
            assert [ws for ws, _since in agents_on.listed(env.agents)[0]] == [WS, OTHER]
            membership.assert_not_called()

    def test_out_of_time_the_tick_stops_at_a_workspace_and_the_next_starts_there(self):
        with _tick_env(scope_set=False) as (env, membership):
            _agent(env, SCOPE)
            _agent(env, OTHER_SCOPE)
            short = _context()
            short.get_remaining_time_in_millis.return_value = hb.TIME_RESERVE_MS - 1
            assert hb.run_heartbeat(short, now=NOW)['outcomes'] == {'workspaces_left': 1}
            assert agents_on.listed(env.agents)[1] == WS
            membership.assert_not_called()
            hb.run_heartbeat(_context(), now=NOW)
            assert agents_on.listed(env.agents)[1] is None

    def test_one_workspaces_failure_never_stops_anothers_pass(self):
        with _tick_env(scope_set=False) as (env, _membership):
            _agent(env, SCOPE)
            _agent(env, OTHER_SCOPE)
            real = hb._tick_scope
            failing = ClientError({'Error': {'Code': 'ProvisionedThroughputExceededException'}}, 'Query')

            def tick(table, context, now, workspace, outcomes, *, moved):
                if workspace is not None and workspace.ws == WS:
                    raise failing
                return real(table, context, now, workspace, outcomes, moved=moved)

            with patch.object(hb, '_tick_scope', side_effect=tick):
                outcomes = hb.run_heartbeat(_context(), now=NOW)['outcomes']
            assert outcomes == {'error': 1, 'not_due': 1}
            assert [ws for ws, _since in agents_on.listed(env.agents)[0]] == [WS, OTHER]

    def test_a_row_whose_agent_write_failed_is_harmless_and_rests_at_the_next_tick(self):
        """voc-lead's 11:01 point 1: the row is put before the agent's write that turns it on, so a write that fails
        after it leaves the row only, never an agent on that no tick sees; the ticks find none on there, and (7.617.00)
        the first one ``REST_AFTER`` after its mark rests it (one sooner might have listed before the write landed)."""
        with _tick_env(scope_set=False) as (env, membership):
            with pytest.raises(store.NotFoundError):
                store.update_agent(env.agents, 'ag_0123456789ab', {'enabled': True}, updated_by='s', now=NOW,
                                   workspace=SCOPE)
            assert [ws for ws, _since in agents_on.listed(env.agents)[0]] == [WS]
            assert hb.run_heartbeat(_context(), now=NOW)['started'] == 0
            assert [ws for ws, _since in agents_on.listed(env.agents)[0]] == [WS]
            assert hb.run_heartbeat(_context(), now=NOW + hb.REST_AFTER)['started'] == 0
            assert agents_on.listed(env.agents)[0] == []
            membership.assert_not_called()

    def test_an_enable_between_the_ticks_read_and_its_rest_keeps_the_row(self):
        """voc-lead's 11:01 point 2: every enable's put sets ``since`` anew, so the tick's conditional rest on the
        ``since`` it read fails against an enable that landed after its Query; the row stays active."""
        with _tick_env(scope_set=False) as (env, _membership):
            agent = _agent(env, SCOPE)
            store.update_agent(env.agents, agent['agent_id'], {'enabled': False}, updated_by='s', now=NOW,
                               workspace=SCOPE)
            real = hb._tick_scope

            def tick(table, context, now, workspace, outcomes, *, moved):
                found = real(table, context, now, workspace, outcomes, moved=moved)
                if workspace is not None:   # (the enable lands after the pass read its agents, before the rest)
                    store.update_agent(env.agents, agent['agent_id'], {'enabled': True}, updated_by='s',
                                       now=NOW + timedelta(seconds=1), workspace=SCOPE)
                return found

            with patch.object(hb, '_tick_scope', side_effect=tick):
                hb.run_heartbeat(_context(), now=NOW)
            assert [ws for ws, _since in agents_on.listed(env.agents)[0]] == [WS]

    def test_the_engineering_scopes_workspace_is_walked_once(self):
        """With the setting, default's workspace is the tick's own pass; its registry row is skipped, its agent
        evaluated once (voc-eval2's 12:55: a second pass would count it again, as ``active_run``)."""
        with _tick_env() as (env, _membership):
            _agent(env, SCOPE)
            for name in ('a', 'b'):
                _review(env, name, at=NOW - timedelta(minutes=5), workspace=SCOPE)
            summary = hb.run_heartbeat(_context(), now=NOW)
            assert (summary['started'], summary['evaluated'], summary['outcomes']) == (1, 1, {'started': 1})

    def test_past_the_cap_the_tick_walks_the_first_rows_and_warns_once(self):
        """voc-lead's 12:56 item 1: more rows than ``MAX_LISTED``: the first ones walked, the rest left for later
        ticks, warned and counted once (``AgentHeartbeatRegistryOverCap``)."""
        third = WorkspaceScope('ws_01JD8X6V3KQ0Z5R7T9W2M4N6PC')
        with _tick_env(scope_set=False) as (env, _membership), patch.object(agents_on, 'MAX_LISTED', 2), \
                patch.object(hb.metrics, 'add_metric') as metric, patch.object(hb.logger, 'warning') as warning:
            for scope in (SCOPE, OTHER_SCOPE, third):
                _agent(env, scope)
            outcomes = hb.run_heartbeat(_context(), now=NOW)['outcomes']
        assert outcomes == {'not_due': 2}
        assert [call.kwargs['name'] for call in metric.call_args_list].count('AgentHeartbeatRegistryOverCap') == 1
        assert [call.args[0] for call in warning.call_args_list].count(
            'Agent heartbeat: more workspaces with an agent on than one tick reads') == 1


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
        with patch.object(agent_runs_scope, 'ENGINEERING_SCOPE', WS if scope_set else 'default'), \
            patch.object(engineering_scope, 'ENGINEERING_SCOPE', WS if scope_set else 'default'):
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
