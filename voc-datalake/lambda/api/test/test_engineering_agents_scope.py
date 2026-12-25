"""The engineering agents in their scope (3g3-c Option A's rest, slice 3a; shared/agent_runs_scope.py ``runs_workspace``):
the deployment's while the engineering scope is ``default``, default's workspace once it is default's id. The Agents
API keeps, lists, validates and runs them there only, the sentence elsewhere pointing to default once it holds them;
the launcher writes their runs there; the heartbeat checks the owner a run acts as against default's admins there."""
from __future__ import annotations

from collections.abc import Iterator
from datetime import UTC, datetime
from types import SimpleNamespace
from typing import Any
from unittest.mock import MagicMock, PropertyMock, patch

import pytest
from botocore.exceptions import ClientError

import agents_handler
from agents.heartbeat import engineering as hb_engineering
from shared import agent_runs_scope, engineering_scope, workflow_schema
from shared import agents_store as store
from shared import engineering_agent_runs as eng_runs
from shared.project_access import Caller
from shared.test.agents_fixtures import CATEGORIES, agent_body, agents_env
from shared.workspace import WorkspaceContext
from shared.ws_repo import WorkspaceScope

DEFAULT = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
OTHER = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9'
ENGINEERING_AGENT = {'agent_id': 'ag_0123456789ab', 'engineering': {'feedback_type': 'bug'},
                     'owner_sub': 'sub-ada', 'owner_username': 'ada'}
ADA = Caller(subject='sub-ada', is_admin=True)
NOW = datetime(2026, 12, 12, 12, 0, tzinfo=UTC)


def _context(ws: str, role: str = 'admin') -> WorkspaceContext:
    return WorkspaceContext(ws=ws, role=role, name='Default', slug='default', platform_admin=False, member_role=role)


@pytest.fixture
def scope_is_default() -> Iterator[None]:
    with patch.object(agent_runs_scope, 'ENGINEERING_SCOPE', DEFAULT), \
            patch.object(engineering_scope, 'ENGINEERING_SCOPE', DEFAULT):
        yield


class TestWhereTheyAre:
    def test_before_the_step_7_deploy_the_deployment_holds_them(self):
        assert agents_handler._engineering_here(None)
        assert not agents_handler._engineering_here(_context(DEFAULT))
        assert agents_handler._engineering_elsewhere() == agents_handler.ENGINEERING_NOT_IN_WORKSPACE

    @pytest.mark.usefixtures('scope_is_default')
    def test_after_it_default_holds_them_and_nothing_else_does(self):
        assert agents_handler._engineering_here(_context(DEFAULT))
        assert not agents_handler._engineering_here(None)
        assert not agents_handler._engineering_here(_context(OTHER))
        assert agents_handler._engineering_elsewhere() == agents_handler.ENGINEERING_ONLY_IN_DEFAULT

    @pytest.mark.usefixtures('scope_is_default')
    def test_a_save_elsewhere_is_refused_naming_default(self):
        with pytest.raises(agents_handler.ValidationError, match="default workspace's"):
            agents_handler._refuse_engineering_in_workspace(ENGINEERING_AGENT, _context(OTHER))
        agents_handler._refuse_engineering_in_workspace(ENGINEERING_AGENT, _context(DEFAULT))  # (goes on)

    @pytest.mark.usefixtures('scope_is_default')
    def test_an_engineering_flow_is_kept_in_defaults_library_only(self):
        flow = {'schema': agents_handler.workflow_schema.SCHEMA_V2}
        agents_handler._refuse_engineering_flow_in_workspace(flow, _context(DEFAULT))
        with pytest.raises(agents_handler.ConflictError):
            agents_handler._refuse_engineering_flow_in_workspace(flow, _context(OTHER))
        with pytest.raises(agents_handler.ConflictError):
            agents_handler._refuse_engineering_flow_in_workspace(flow, None)

    @pytest.mark.usefixtures('scope_is_default')
    def test_one_is_listed_to_defaults_admin_there(self, monkeypatch):
        monkeypatch.setenv('ENGINEERING_AGENTS', 'on')
        assert agents_handler._lists_engineering(ENGINEERING_AGENT, Caller(subject='sub-bea'), _context(DEFAULT))
        assert not agents_handler._lists_engineering(ENGINEERING_AGENT, Caller(subject='sub-bea'),
                                                     _context(DEFAULT, 'editor'))
        assert not agents_handler._lists_engineering(ENGINEERING_AGENT, ADA, None)

    @pytest.mark.usefixtures('scope_is_default')
    def test_their_flow_is_read_in_default(self):
        with patch.object(agents_handler, '_agents_table', return_value='table'), \
                patch.object(store, 'get_workflow', return_value={'workflow_id': 'wf_0123456789ab'}) as read:
            assert agents_handler._engineering_workflow('wf_0123456789ab') == {'workflow_id': 'wf_0123456789ab'}
        assert read.call_args.kwargs['workspace'] == WorkspaceScope(DEFAULT)


class TestTheirRuns:
    @pytest.mark.usefixtures('scope_is_default')
    def test_an_ended_run_is_finished_on_defaults_keys(self):
        with patch.object(store, 'finish_run', return_value={'run_id': 'r'}) as finished, \
                patch.object(store, 'append_event') as event:
            assert eng_runs.end_agent_run('table', 'ag_0123456789ab', 'ar_1', 'done', now='now')
        assert finished.call_args.kwargs['workspace'] == WorkspaceScope(DEFAULT)
        assert event.call_args.kwargs['workspace'] == WorkspaceScope(DEFAULT)

    def test_before_the_step_7_deploy_on_the_deployments(self):
        """Over the table: the run started on the deployment's keys ends there, read back ended, and no row is
        written under a workspace's (a scope there would leave it running, red at its assertion)."""
        with agents_env() as env:
            fields = store.normalize_agent(agent_body(), CATEGORIES)
            fields['workflow_id'] = workflow_schema.DEFAULT_WORKFLOW_ID
            agent = store.create_agent(env.agents, fields, created_by='sub-ada', now=NOW, workspace=None)
            run = store.start_run(env.agents, agent, store.RunStart(trigger='manual', requested_by='sub-ada',
                                                                    workflow_revision=1, workspace=None), now=NOW)
            assert run is not None

            assert eng_runs.end_agent_run(env.agents, agent['agent_id'], run['run_id'], 'done', now=NOW) is True

            ended = store.get_run(env.agents, agent['agent_id'], run['run_id'], workspace=None) or {}
            assert ended.get('status') == eng_runs.AGENT_RUN_ENDS['done']
            rows = env.agents.scan(ConsistentRead=True)['Items']
            assert [row['pk'] for row in rows if str(row['pk']).startswith('WS#')] == []

    @pytest.mark.usefixtures('scope_is_default')
    def test_their_flows_revisions_are_read_in_default(self):
        with patch.object(store, 'get_revision', return_value=None) as read:
            eng_runs.revision_reader('table')('wf_0123456789ab', 1)
        assert read.call_args.kwargs['workspace'] == WorkspaceScope(DEFAULT)


class TestWhoARunActsAs:
    @pytest.mark.usefixtures('scope_is_default')
    @pytest.mark.parametrize(('role', 'admin'), [('admin', True), ('editor', False), (None, False)])
    def test_in_default_the_owner_is_one_of_its_admins_now(self, role: Any, admin: bool):
        """Default's admin role decides, never the directory's group; the account itself is still checked."""
        group = MagicMock()
        with patch.object(hb_engineering, 'current_role', return_value=role) as read, \
                patch.object(hb_engineering.plan_identity, 'is_current_account', return_value=True) as account, \
                patch.object(hb_engineering.plan_identity, 'is_current_admin', group):
            assert hb_engineering.owner_is_admin(ENGINEERING_AGENT) is admin
        read.assert_called_once_with(DEFAULT, 'sub-ada')
        account.assert_called_once_with('sub-ada', 'ada')
        group.assert_not_called()

    @pytest.mark.usefixtures('scope_is_default')
    def test_in_default_a_gone_or_disabled_account_runs_nothing(self):
        with patch.object(hb_engineering, 'current_role', return_value='admin'), \
                patch.object(hb_engineering.plan_identity, 'is_current_account', return_value=False):
            assert hb_engineering.owner_is_admin(ENGINEERING_AGENT) is False

    @pytest.mark.usefixtures('scope_is_default')
    def test_in_default_a_membership_read_that_fails_fails_the_tick_closed(self):
        failed = ClientError({'Error': {'Code': 'ProvisionedThroughputExceededException'}}, 'GetItem')
        with patch.object(hb_engineering, 'current_role', side_effect=failed), \
                patch.object(hb_engineering.plan_identity, 'is_current_account', return_value=True), \
                pytest.raises(hb_engineering.DirectoryUnavailable):
            hb_engineering.owner_is_admin(ENGINEERING_AGENT)

    def test_before_the_step_7_deploy_the_directory_says(self):
        with patch.object(hb_engineering.plan_identity, 'is_current_admin', return_value=True) as directory, \
                patch.object(hb_engineering, 'current_role') as read:
            assert hb_engineering.owner_is_admin(ENGINEERING_AGENT) is True
        directory.assert_called_once_with('sub-ada', 'ada')
        read.assert_not_called()


def test_the_store_marks_a_run_running_on_its_scopes_keys():
    scope = WorkspaceScope(DEFAULT)
    with patch.object(store, '_run_update', return_value={'run_id': 'r'}) as update, \
            patch.object(store, 'record_last_run_running') as recorded:
        store.mark_engineering_running('table', 'ag_0123456789ab', 'ar_1', workspace=scope)
    assert update.call_args.kwargs['workspace'] is scope
    assert recorded.call_args.kwargs['workspace'] is scope


@pytest.mark.parametrize(('scope', 'expected'), [(None, None), (OTHER, WorkspaceScope(OTHER))])
def test_a_prd_runs_project_is_read_in_the_runs_own_scope(scope: str | None, expected: WorkspaceScope | None):
    """(8.00.00, W4) A PRD's project is checked in the run's own scope: the deployment's without a workspace, the
    workspace's own inside one, never another's."""
    from shared import engineering_prd
    with patch.object(agents_handler, 'get_projects_table', return_value='projects'), \
            patch.object(engineering_prd, 'prd_project_live', return_value=True) as live:
        if scope is None:
            agents_handler._require_prd_project({'project_id': 'proj_1', 'document_id': 'doc_1'})
        else:
            with engineering_scope.use_scope(scope):
                agents_handler._require_prd_project({'project_id': 'proj_1', 'document_id': 'doc_1'})
    live.assert_called_once_with('projects', 'proj_1', workspace=expected)


def test_a_prd_of_a_project_not_in_the_runs_workspace_is_the_one_404():
    from shared import engineering_prd
    with patch.object(agents_handler, 'get_projects_table', return_value='projects'), \
            patch.object(engineering_prd, 'prd_project_live', return_value=False), \
            engineering_scope.use_scope(OTHER), pytest.raises(agents_handler.NotFoundError):
        agents_handler._require_prd_project({'project_id': 'proj_1', 'document_id': 'doc_1'})


@pytest.mark.usefixtures('scope_is_default')
@pytest.mark.parametrize('outcome', ['started', 'refused'])
def test_a_start_in_default_writes_every_row_on_defaults_keys(outcome: str):
    """The launcher's run row (the RunStart's scope), its running mark and its events, or its failed end, are
    default's once the engineering agents are (shared/engineering_agent_runs.py start_agent_run)."""
    flow = SimpleNamespace(budget_usd=10, revision=1, expansion=None)
    answer = eng_runs.StartAnswer('started') if outcome == 'started' else eng_runs.StartAnswer('refused', message='no')
    agent = {**ENGINEERING_AGENT, 'workflow_id': 'wf_0123456789ab',
             'engineering': {'connection': 'conn_0123456789ab', 'language': 'python', 'feedback_type': 'bug'}}
    with patch.object(eng_runs, 'stored_flow', return_value=flow), \
            patch.object(eng_runs, 'start_request', return_value={}), \
            patch.object(eng_runs, 'invoke_start', return_value=answer), \
            patch.object(store, 'start_run', return_value={'run_id': 'ar_1'}) as start, \
            patch.object(store, 'mark_engineering_running') as mark, \
            patch.object(store, 'finish_run') as finished, \
            patch.object(store, 'append_event') as event:
        eng_runs.start_agent_run('table', agent, {'workflow_id': 'wf_0123456789ab'}, {'connection_id': 'c'},
                                 eng_runs.AgentStart(trigger='manual', requested_by='sub-ada', actor='sub-ada',
                                                     sentence='Fix it', claim=False),
                                 client=None, function='voc-engineering-start', now=datetime(2026, 12, 12, tzinfo=UTC))
    assert start.call_args.args[2].workspace == WorkspaceScope(DEFAULT)
    assert event.call_args.kwargs['workspace'] == WorkspaceScope(DEFAULT)
    written = mark if outcome == 'started' else finished
    assert written.call_args.kwargs['workspace'] == WorkspaceScope(DEFAULT)


@pytest.mark.usefixtures('scope_is_default')
def test_readiness_reads_its_engineering_agent_in_default():
    """GET /agents/engineering/readiness?automation=<id> reads the agent in the engineering agents' scope (the commit
    review's finding: it read the deployment's, M2's stale original), 404 for none."""
    with patch.object(agents_handler, '_agents_table', return_value='table'), \
            patch.object(store, 'get_agent', return_value=ENGINEERING_AGENT) as read:
        assert agents_handler._engineering_agent('ag_0123456789ab') == ENGINEERING_AGENT
    assert read.call_args.kwargs['workspace'] == WorkspaceScope(DEFAULT)
    with patch.object(agents_handler, '_agents_table', return_value='table'), \
            patch.object(store, 'get_agent', return_value=None), pytest.raises(agents_handler.NotFoundError):
        agents_handler._engineering_agent('ag_0123456789ab')


@pytest.mark.usefixtures('scope_is_default')
def test_readiness_through_its_route_reads_the_agent_in_default():
    """The route's own subject reader (``_readiness_subject``), not only its helper, reads the agent in default."""
    queries = {'automation': 'ag_0123456789ab', 'flow': None, 'connection': None, 'language': None}
    with patch.object(agents_handler, '_query', side_effect=queries.get), \
            patch.object(agents_handler, '_agents_table', return_value='table'), \
            patch.object(store, 'get_agent', return_value=ENGINEERING_AGENT) as read, \
            patch.object(agents_handler, '_engineering_workflow', return_value=None), \
            patch('engineering.readiness_aws.agent_subject', return_value='subject'), \
            patch('engineering.readiness.preview', return_value='previewed'):
        agents_handler._readiness_subject(ADA, None)
    assert read.call_args.kwargs['workspace'] == WorkspaceScope(DEFAULT)


@pytest.mark.usefixtures('scope_is_default')
def test_run_nows_answer_reads_the_run_in_default(monkeypatch):
    """Run now's 202 reads the run back where the launcher wrote it (default's keys), never the deployment's."""
    monkeypatch.setenv(eng_runs.START_FUNCTION_ENV, 'voc-engineering-start')
    started = eng_runs.AgentRunStarted({'run_id': 'ar_1', 'engineering_run_id': 'E1'}, eng_runs.StartAnswer('started'))
    agent = {**ENGINEERING_AGENT, 'workflow_id': 'wf_0123456789ab',
             'engineering': {'connection': 'conn_0123456789ab', 'language': 'python', 'feedback_type': 'bug'}}
    with patch.object(agents_handler.app, 'current_event', SimpleNamespace(raw_event={}), create=True), \
            patch.object(agents_handler, 'require_engineering_admin'), \
            patch.object(agents_handler, '_engineering_on'), \
            patch.object(agents_handler, 'json_object_body', return_value={}), \
            patch.object(eng_runs, 'connection_row', return_value={'repository': 'o/r'}), \
            patch.object(agents_handler, '_engineering_workflow', return_value={}), \
            patch.object(agents_handler, '_start_client'), \
            patch.object(eng_runs, 'start_agent_run', return_value=started), \
            patch.object(store, 'get_run', return_value={'run_id': 'ar_1', 'status': 'running'}) as read:
        agents_handler._run_engineering_agent('table', agent, ADA)
    assert read.call_args.kwargs['workspace'] == WorkspaceScope(DEFAULT)


def test_the_roles_models_route_is_gated_as_every_engineering_write(monkeypatch):
    """PUT /agents/engineering/registry/<role>/model goes through the engineering gate (default's admins once the
    agents are its; round 2's security finding), never the directory's group alone."""
    from shared import agents_engineering_registry_routes as registry

    monkeypatch.setattr(registry, '_engineering_on', lambda: None)
    raw = {'requestContext': {'authorizer': {'claims': {'sub': 'sub-ada', 'cognito:groups': 'admins'}}}}
    event = PropertyMock(return_value=SimpleNamespace(raw_event=raw))
    with patch.object(type(registry.app), 'current_event', event), \
            patch.object(registry, 'require_engineering_admin', side_effect=agents_handler.AuthorizationError('no')) as gate, \
            pytest.raises(agents_handler.AuthorizationError):
        registry.put_engineering_role_model('coder')
    gate.assert_called_once_with(raw)

