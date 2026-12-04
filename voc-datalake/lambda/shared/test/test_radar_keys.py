"""Radar's configuration rows per workspace (shared/radar_keys.py; docs/multi-workspace.md, decision 13)."""
from __future__ import annotations

from unittest.mock import patch

import pytest
from moto import mock_aws

from briefing import radar_cards
from shared.data_version import RADAR_VERSION_KEY
from shared.radar_brands import load_brand_list
from shared.radar_keys import radar_settings_key
from shared.radar_routing import BrandLabels, RadarBrandListUnavailableError, UnknownRadarBrandError
from shared.radar_settings import DEFAULT_SETTINGS, load_settings
from shared.test.radar_fixtures import radar_pk_sk_table
from shared.workspace_config import get_scoped_item
from shared.ws_repo import OutOfScopeError, WorkspaceScope

A = WorkspaceScope('ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8')
B = WorkspaceScope('ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9')


@pytest.fixture
def table():
    with mock_aws():
        yield radar_pk_sk_table('radar')


def test_the_deployments_keys_are_unchanged():
    assert radar_settings_key('config', workspace=None) == {'pk': 'SETTINGS#radar', 'sk': 'config'}
    assert radar_settings_key('brands', workspace=None) == {'pk': 'SETTINGS#radar', 'sk': 'brands'}
    assert RADAR_VERSION_KEY == {'pk': 'SETTINGS#radar', 'sk': 'version'}


def test_a_workspaces_keys_are_in_its_own_partitions():
    assert radar_settings_key('config', workspace=A) == {'pk': f'WS#{A.ws}#SETTINGS#radar', 'sk': 'config'}
    assert radar_settings_key('brands', workspace=A) == {'pk': f'WS#{A.ws}#SETTINGS#radar', 'sk': 'brands'}
    assert A.owns(radar_settings_key('config', workspace=A)['pk'])
    assert not B.owns(radar_settings_key('config', workspace=A)['pk'])


def test_a_workspace_has_its_own_version_row_and_no_other_kind():
    assert radar_settings_key('version', workspace=A) == {'pk': f'WS#{A.ws}#SETTINGS#radar', 'sk': 'version'}
    with pytest.raises(ValueError, match='lock'):
        radar_settings_key('lock', workspace=A)


def test_a_key_outside_the_workspace_never_reaches_dynamodb(table):
    with patch.object(table, 'get_item') as get_item, pytest.raises(OutOfScopeError):
        get_scoped_item(table, radar_settings_key('config', workspace=B), A)
    with pytest.raises(OutOfScopeError):
        get_scoped_item(table, radar_settings_key('config', workspace=None), A)
    get_item.assert_not_called()


def test_the_settings_are_each_workspaces_own(table):
    table.put_item(Item={**radar_settings_key('config', workspace=None), 'cadence': 'daily', 'max_brands': 3, 'query_cap': 9})
    table.put_item(Item={**radar_settings_key('config', workspace=A), 'cadence': 'monthly', 'max_brands': 5, 'query_cap': 7})
    assert load_settings(table, workspace=None) == {'cadence': 'daily', 'max_brands': 3, 'query_cap': 9}
    assert load_settings(table, workspace=A) == {'cadence': 'monthly', 'max_brands': 5, 'query_cap': 7}
    # A workspace with no row of its own has the defaults, never the deployment's settings.
    assert load_settings(table, workspace=B) == DEFAULT_SETTINGS


def test_the_brand_list_is_each_workspaces_own(table):
    table.put_item(Item={**radar_settings_key('brands', workspace=None), 'brands': [{'label': 'Northwind', 'domains': ['northwind.example']}]})
    table.put_item(Item={**radar_settings_key('brands', workspace=A),
                         'brands': [{'label': 'Contoso', 'domains': ['contoso.example']}]})
    assert [brand['label'] for brand in load_brand_list(table, workspace=None)] == ['Northwind']
    assert [brand['label'] for brand in load_brand_list(table, workspace=A)] == ['Contoso']
    assert load_brand_list(table, workspace=B) == []


class TestBrandLabels:
    def _lists(self, table):
        table.put_item(Item={**radar_settings_key('brands', workspace=None), 'brands': [{'label': 'Northwind', 'domains': ['northwind.example']}]})
        table.put_item(Item={**radar_settings_key('brands', workspace=A),
                             'brands': [{'label': 'Contoso', 'domains': ['contoso.example']}]})

    def test_each_workspace_resolves_only_its_own_brands(self, table):
        self._lists(table)
        labels = BrandLabels()
        assert labels.label(table, [], 'contoso', workspace=A) == 'Contoso'
        assert labels.label(table, [], 'northwind', workspace=None) == 'Northwind'
        with pytest.raises(UnknownRadarBrandError):
            labels.label(table, [], 'northwind', workspace=A)
        with pytest.raises(UnknownRadarBrandError):
            labels.label(table, [], 'contoso', workspace=None)
        with pytest.raises(UnknownRadarBrandError):
            labels.label(table, [], 'contoso', workspace=B)

    def test_the_cache_is_kept_per_workspace(self, table):
        self._lists(table)
        now = [0.0]
        labels = BrandLabels(ttl=60.0, clock=lambda: now[0])
        labels.label(table, [], 'contoso', workspace=A)
        labels.label(table, [], 'northwind', workspace=None)
        with patch('shared.radar_routing.load_brand_list', wraps=load_brand_list) as reads:
            now[0] = 30.0
            assert labels.label(table, [], 'contoso', workspace=A) == 'Contoso'
            assert labels.label(table, [], 'northwind', workspace=None) == 'Northwind'
            assert reads.call_count == 0
            now[0] = 61.0
            labels.label(table, [], 'contoso', workspace=A)
            assert [call.kwargs['workspace'] for call in reads.call_args_list] == [A]

    def test_a_list_that_cannot_be_read_forgets_only_that_workspaces_copy(self, table):
        self._lists(table)
        labels = BrandLabels()
        labels.label(table, [], 'contoso', workspace=A)
        labels.label(table, [], 'northwind', workspace=None)
        table.put_item(Item={**radar_settings_key('brands', workspace=A), 'brands': 'not a list'})
        with pytest.raises(RadarBrandListUnavailableError):
            labels.label(table, [], 'missing', workspace=A)
        with patch('shared.radar_routing.load_brand_list') as reads:
            assert labels.label(table, [], 'northwind', workspace=None) == 'Northwind'
            reads.assert_not_called()


def test_the_brief_reads_the_workspaces_brand_list_and_profiles(table):
    table.put_item(Item={**radar_settings_key('brands', workspace=A),
                         'brands': [{'label': 'Contoso', 'domains': ['contoso.example']}]})
    with patch.object(radar_cards, 'load_source_profiles', return_value=[]) as profiles:
        brands = radar_cards.effective_brands('aggregates', table, A)
    assert [brand.label for brand in brands] == ['Contoso']
    profiles.assert_called_once_with('aggregates', A)
