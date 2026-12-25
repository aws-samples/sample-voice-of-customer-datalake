"""The shared pieces of the operator routes' two paths (docs/multi-workspace.md): shared/workspace_request.py
(``ResolvedRoutes``: its middleware, admin gate, context, stored credentials and Radar refusal;
``workspace_payload``), shared/run_rows.py (the run partitions) and shared/plugin_circuit.py
(the breaker's TRIPPED row per path). The stores themselves: shared/test/test_workspace_plugin_store.py.
"""
from __future__ import annotations

import re
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest
from boto3.dynamodb.conditions import Key
from botocore.exceptions import ClientError

from shared import plugin_circuit, workspace_plugin_settings
from shared.exceptions import AuthorizationError, ConfigurationError, ConflictError, ServiceError, ValidationError
from shared.run_rows import latest_run, scraper_run_partition, source_run_partition
from shared.workspace import WorkspaceContext
from shared.workspace_plugin_store import SharedSecretStore, StoreClients, WorkspaceStore
from shared.workspace_request import (
    RADAR_BRAND_NOT_IN_WORKSPACE,
    WORKSPACE_CONTEXT_KEY,
    RequestWorkspace,
    ResolvedRoutes,
    WorkspaceNotResolved,
)
from shared.workspace_routing import workspace_payload
from shared.ws_repo import OutOfScopeError, scope_from_key

WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
OTHER = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9'
SCOPE = scope_from_key(f'WS#{WS}#SOURCE#web')


def _context(role: str = 'admin', ws: str = WS) -> WorkspaceContext:
    """A resolved membership."""
    return WorkspaceContext(ws=ws, role=role, name='Team', slug='team', platform_admin=False)


def _event(groups: str = 'users', header: str | None = None) -> dict:
    headers = {} if header is None else {'X-Workspace-Id': header}
    return {'headers': headers, 'requestContext': {'authorizer': {'claims': {'sub': 's', 'cognito:groups': groups}}}}


def _app(raw_event: dict, method: str, path: str) -> SimpleNamespace:
    """A resolver as a middleware sees it: the request's raw event, method and path."""
    return SimpleNamespace(current_event=SimpleNamespace(raw_event=raw_event, http_method=method, path=path))


class _Resolver:
    def __init__(self, method: str, groups: str = 'users') -> None:
        self.current_event = SimpleNamespace(raw_event=_event(groups, header=WS), http_method=method)
        self.context: dict = {}

    def append_context(self, **values) -> None:
        self.context.update(values)


SHARED_ARN = 'arn:shared'


def _clients(arn: str = SHARED_ARN) -> StoreClients:
    return StoreClients(arn, MagicMock(), MagicMock(), MagicMock())


def _routes(context: WorkspaceContext | None, groups: str = 'users', clients: StoreClients | None = None,
            ) -> ResolvedRoutes:
    """The routes' view of a request the middleware already resolved to ``context``."""
    resolver = _Resolver('GET', groups)
    resolver.context[WORKSPACE_CONTEXT_KEY] = context
    return ResolvedRoutes(resolver, MagicMock(), clients=None if clients is None else lambda: clients)


class TestTheTwoPathAdminGate:
    def test_deployment_wide_the_admins_group_decides(self):
        _routes(None, 'admins').require_request_admin()
        with pytest.raises(AuthorizationError):
            _routes(None, 'users').require_request_admin()

    @pytest.mark.parametrize('role', ['editor', 'viewer'])
    def test_in_a_workspace_only_its_admin_role_does_and_admins_grants_nothing(self, role):
        _routes(_context('admin'), 'users').require_request_admin()
        with pytest.raises(AuthorizationError):
            _routes(_context(role), 'admins').require_request_admin()


class TestARunNeedsItsPluginEnabled:
    """``ResolvedRoutes.require_plugin_enabled`` (shared/workspace_plugin_settings.py ``PLUGIN_NOT_ENABLED``)."""

    @staticmethod
    def _table(enabled: bool) -> MagicMock:
        table = MagicMock()
        table.get_item.return_value = {'Item': {'pk': 'PLUGIN#webscraper'}} if enabled else {}
        return table

    def _routes_over(self, context: WorkspaceContext | None, table: MagicMock) -> ResolvedRoutes:
        resolver = _Resolver('POST')
        resolver.context[WORKSPACE_CONTEXT_KEY] = context
        return ResolvedRoutes(resolver, RequestWorkspace(table=lambda: table))

    def test_an_enabled_plugin_runs_after_one_consistent_read_of_its_key(self):
        table = self._table(enabled=True)

        self._routes_over(_context(), table).require_plugin_enabled('webscraper')

        table.get_item.assert_called_once_with(Key={'pk': 'PLUGIN#webscraper', 'sk': f'WS#{WS}'},
                                               ConsistentRead=True, ProjectionExpression='pk')

    def test_a_plugin_the_workspace_has_not_enabled_is_the_409(self):
        with pytest.raises(ConflictError, match=re.escape(workspace_plugin_settings.PLUGIN_NOT_ENABLED)):
            self._routes_over(_context(), self._table(enabled=False)).require_plugin_enabled('webscraper')

    def test_deployment_wide_nothing_is_read(self):
        table = self._table(enabled=False)

        self._routes_over(None, table).require_plugin_enabled('webscraper')

        table.get_item.assert_not_called()

    def test_a_read_fault_is_the_fixed_500(self):
        table = MagicMock()
        table.get_item.side_effect = ClientError({'Error': {'Code': 'InternalServerError', 'Message': 'x'}}, 'GetItem')

        with pytest.raises(ServiceError):
            self._routes_over(_context(), table).require_plugin_enabled('webscraper')


class TestTheInvokePayload:
    def test_in_a_workspace_the_resolved_one_is_set_after_every_field(self):
        payload = workspace_payload({'execution_id': 'e', 'workspace_id': OTHER}, _context())

        assert payload == {'execution_id': 'e', 'workspace_id': WS}
        assert list(payload)[-1] == 'workspace_id'

    def test_deployment_wide_it_names_no_workspace(self):
        assert workspace_payload({'execution_id': 'e', 'workspace_id': OTHER}, None) == {'execution_id': 'e'}

    def test_a_stand_in_for_a_resolved_membership_is_refused(self):
        with pytest.raises(TypeError):
            workspace_payload({}, SimpleNamespace(ws=OTHER))  # type: ignore[arg-type]


class TestTheMiddleware:
    @pytest.mark.parametrize(('method', 'fresh'), [('GET', False), ('POST', True), ('PUT', True), ('DELETE', True)])
    def test_a_write_resolves_from_the_table_a_read_may_use_the_cache(self, method, fresh):
        resolver, workspace = _Resolver(method), MagicMock()
        workspace.context.return_value = _context()
        routes = ResolvedRoutes(resolver, workspace)

        assert routes.middleware(resolver, lambda _r: routes.context()) == _context()

        workspace.context.assert_called_once_with(resolver.current_event.raw_event, fresh=fresh)
        assert resolver.context[WORKSPACE_CONTEXT_KEY] == _context()

    def test_reading_it_outside_the_middleware_fails_closed(self):
        with pytest.raises(WorkspaceNotResolved):
            ResolvedRoutes(_Resolver('GET'), MagicMock()).context()


class TestResolvedRoutes:
    def test_the_middleware_resolves_with_the_modules_workspace_then_hands_on(self):
        resolver, workspace = _Resolver('POST'), MagicMock()
        workspace.context.return_value = _context('viewer')
        routes = ResolvedRoutes(resolver, workspace)

        assert routes.middleware(resolver, lambda _r: 'route ran') == 'route ran'
        scope = routes.scope()
        assert routes.context() == _context('viewer')
        assert scope is not None
        assert scope.ws == WS
        with pytest.raises(AuthorizationError):  # a viewer: the workspace's admin role decides
            routes.require_request_admin()

    def test_nothing_configured_is_none_for_a_read(self, monkeypatch):
        monkeypatch.delenv('WORKSPACE_PARAMETER_PREFIX', raising=False)

        assert _routes(_context(), clients=_clients()).credentials_or_none('webscraper') is None
        assert _routes(None, clients=_clients('')).credentials_or_none('webscraper') is None
        assert _routes(None).credentials_or_none('webscraper') is None  # a module that names no clients
        shared = _routes(None, clients=_clients()).credentials_or_none('webscraper')
        assert isinstance(shared, SharedSecretStore)
        assert shared.secret_id == 'arn:shared'

    def test_a_workspace_opens_its_own_settings_of_the_routes_plugins(self, monkeypatch):
        monkeypatch.setenv('WORKSPACE_PARAMETER_PREFIX', '/voc/ws')
        monkeypatch.setenv('AGGREGATES_TABLE', 'aggregates')

        with patch('shared.workspace_plugin_store.get_dynamodb_resource'):
            store = _routes(_context(), clients=_clients()).credentials('webscraper')

        assert isinstance(store, WorkspaceStore)
        assert (store.ws, store.plugins) == (WS, ('webscraper',))

    def test_the_modules_clients_are_read_at_each_call(self):
        """A module's own names (and its tests' stand-ins) are the ones used: the factory runs per request."""
        made: list[StoreClients] = []

        def clients() -> StoreClients:
            made.append(_clients())
            return made[-1]

        resolver = _Resolver('GET')
        resolver.context[WORKSPACE_CONTEXT_KEY] = None
        routes = ResolvedRoutes(resolver, MagicMock(), clients=clients)
        routes.credentials('webscraper')
        routes.credentials('webscraper')

        assert len(made) == 2
        with pytest.raises(ConfigurationError):
            ResolvedRoutes(resolver, MagicMock()).credentials('webscraper')


class TestAWorkspacesOwnRadarBrandsOnly:
    """``check_radar_brand`` (Radar's brand claims, R3a): in a workspace only a key of its own brand list."""

    @pytest.fixture
    def radar(self):
        """voc-radar as the routes read it (shared/tables.py ``get_radar_table``)."""
        table = MagicMock()
        with patch('shared.workspace_request.get_radar_table', return_value=table):
            yield table

    def test_a_brand_its_workspace_lists_is_fine(self, radar):
        with patch('shared.workspace_request.workspace_lists_brand', return_value=True) as lists:
            assert _routes(_context()).check_radar_brand('rival') is None  # returns: no 400 raised
        assert lists.call_args.args == (radar, scope_from_key(f'WS#{WS}#x'), 'rival')

    def test_the_key_is_compared_as_the_stamp_sends_it_stripped(self, radar):
        """The setting and the stamp strip the key (shared/radar_brands.py), so the check does too."""
        with patch('shared.workspace_request.workspace_lists_brand', return_value=True) as lists:
            _routes(_context()).check_radar_brand('  rival \t')
        assert lists.call_args.args == (radar, scope_from_key(f'WS#{WS}#x'), 'rival')

    @pytest.mark.parametrize('brand', ['rival', 'x'])
    @pytest.mark.usefixtures('radar')
    def test_a_brand_its_workspace_does_not_list_is_refused(self, brand):
        with patch('shared.workspace_request.workspace_lists_brand', return_value=False), \
                pytest.raises(ValidationError, match=re.escape(RADAR_BRAND_NOT_IN_WORKSPACE)):
            _routes(_context()).check_radar_brand(brand)

    @pytest.mark.parametrize('fault', [ClientError({'Error': {'Code': 'ThrottlingException'}}, 'GetItem'),
                                       ValueError('Brand 1 must be an object with a label and domains')])
    @pytest.mark.usefixtures('radar')
    def test_an_unreadable_brand_list_is_the_fixed_500(self, fault):
        with patch('shared.workspace_request.workspace_lists_brand', side_effect=fault), \
                pytest.raises(ServiceError) as raised:
            _routes(_context()).check_radar_brand('rival')
        assert not isinstance(raised.value, ValidationError)

    def test_without_voc_radar_a_workspaces_brand_fails_closed(self):
        with patch('shared.workspace_request.get_radar_table', return_value=None), \
                pytest.raises(ConfigurationError):
            _routes(_context()).check_radar_brand('rival')

    @pytest.mark.parametrize(('context', 'brand'), [(None, 'rival'), (_context(), ''), (_context(), None)])
    def test_none_or_deployment_wide_reads_nothing(self, context, brand):
        with patch('shared.workspace_request.workspace_lists_brand') as lists:
            assert _routes(context).check_radar_brand(brand) is None  # returns: no 400 raised
        lists.assert_not_called()


class TestRunRows:
    def test_the_partitions_on_each_path(self):
        assert source_run_partition(None, 'webscraper') == 'SOURCE_RUN#webscraper'
        assert source_run_partition(SCOPE, 'webscraper') == f'WS#{WS}#SOURCE_RUN#webscraper'
        assert scraper_run_partition(None, 'site') == 'SCRAPER_RUN#site'
        assert scraper_run_partition(SCOPE, 'site') == f'WS#{WS}#SCRAPER_RUN#site'

    def test_deployment_wide_the_query_it_always_sent(self):
        table = MagicMock()
        table.query.return_value = {'Items': [{'sk': 'r1'}]}

        assert latest_run(table, 'SOURCE_RUN#webscraper') == {'sk': 'r1'}
        table.query.assert_called_once_with(KeyConditionExpression=Key('pk').eq('SOURCE_RUN#webscraper'),
                                            ScanIndexForward=False, Limit=1)

    def test_in_a_workspace_another_partition_is_refused_before_dynamodb(self):
        table = MagicMock()

        with pytest.raises(OutOfScopeError):
            latest_run(table, 'SOURCE_RUN#webscraper', SCOPE)
        assert table.mock_calls == []


class TestTheBreakerPerPath:
    def test_the_key_on_each_path(self):
        assert plugin_circuit.circuit_key(None, 'webscraper') == {'pk': 'CIRCUIT#webscraper', 'sk': 'TRIPPED'}
        assert plugin_circuit.circuit_key(SCOPE, 'webscraper') == {'pk': f'WS#{WS}#CIRCUIT#webscraper',
                                                                   'sk': 'TRIPPED'}

    def test_a_workspace_clear_deletes_its_own_row(self):
        table = MagicMock()
        with patch.object(plugin_circuit, 'get_aggregates_table', return_value=table):
            plugin_circuit.clear_circuit('webscraper', SCOPE)

        table.delete_item.assert_called_once_with(Key={'pk': f'WS#{WS}#CIRCUIT#webscraper', 'sk': 'TRIPPED'})

    def test_a_workspace_read_asks_for_its_own_rows_only(self):
        table = MagicMock()
        with patch.object(plugin_circuit, 'get_aggregates_table', return_value=table), \
                patch.object(plugin_circuit, 'batch_get_all', return_value=[
                    {'pk': f'WS#{WS}#CIRCUIT#webscraper', 'sk': 'TRIPPED', 'last_error': 'e'}]) as batch:
            states = plugin_circuit.read_circuits(['webscraper', 'github_issues'], include_error=True, scope=SCOPE)

        assert batch.call_args.args[1] == [{'pk': f'WS#{WS}#CIRCUIT#{s}', 'sk': 'TRIPPED'}
                                           for s in ('webscraper', 'github_issues')]
        assert (states['webscraper']['tripped'], states['webscraper']['last_error']) == (True, 'e')
        assert states['github_issues']['tripped'] is False
