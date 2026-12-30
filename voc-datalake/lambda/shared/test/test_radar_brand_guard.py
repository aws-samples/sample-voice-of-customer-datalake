"""A workspace's Radar brand guard (8.00.00, G225; shared/radar_brand_guard.py, shared/plugin_configs.py): a brand-list
save and a source save meet on one row, so a source cannot be saved naming a brand an admin is dropping at that moment
(moto-backed). Since the PR #606 review (cdk-08) the row has its own partition (``WS#{ws}#RADAR_BRAND_GUARD``); a guard
written before, in the config partition, stays in force until the next brand-list save moves it (``TestTheMove``)."""
from __future__ import annotations

import json
from collections.abc import Iterator
from typing import Final
from unittest.mock import patch

import pytest
from moto import mock_aws

from shared import radar_brand_guard
from shared.exceptions import ConflictError
from shared.plugin_configs import (
    BRAND_GUARD_MOVED,
    BRAND_GUARD_SK,
    BRAND_REMOVED,
    CONFIG_CHANGED,
    LEGACY_BRAND_GUARD_SK,
    brand_guard_checks,
    brand_guard_key,
    legacy_brand_guard_key,
    read_all_configs,
    read_config_row,
    save_configs,
)
from shared.radar_brand_guard import BRANDS_CHANGED, guard_brand_list, read_guarded_configs
from shared.test.moto_tables import create_pk_sk_table
from shared.ws_repo import WorkspaceScope, WorkspaceTable, plugin_config_key, ws_table

WS: Final = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
SCOPE: Final = WorkspaceScope(WS)
SUB: Final = 'sub-admin-one'


def _list(*brands: str | None) -> str:
    return json.dumps([{'id': f's{n}', 'name': f'Source {n}', **({'radar_brand': b} if b else {})}
                       for n, b in enumerate(brands)])


@pytest.fixture
def table() -> Iterator[WorkspaceTable]:
    with mock_aws():
        yield ws_table(SCOPE, create_pk_sk_table('aggregates'))


def _guard(table: WorkspaceTable) -> dict:
    return table.get_item(brand_guard_key(SCOPE), ConsistentRead=True).get('Item') or {}


def _saving_rival_co_is_refused(table: WorkspaceTable) -> None:
    """A webscraper list naming the brand ``rival-co`` is refused as a brand removed (a 409)."""
    with pytest.raises(ConflictError) as raised:
        save_configs(table, 'webscraper', _list('rival-co'), replaced=None, updated_by=SUB)
    assert str(raised.value) == BRAND_REMOVED


class TestTheSourceSave:
    def test_a_list_naming_no_brand_adds_no_check(self):
        assert brand_guard_checks(SCOPE, _list(None, None)) == []

    def test_the_checks_name_each_key_as_a_value_never_in_the_expression(self):
        guard, legacy = (check['ConditionCheck'] for check in brand_guard_checks(SCOPE, _list('rival-co', 'other')))
        assert guard['Key'] == {'pk': f'WS#{WS}#RADAR_BRAND_GUARD', 'sk': BRAND_GUARD_SK}
        assert legacy['Key'] == {'pk': f'WS#{WS}#PLUGIN_CONFIG', 'sk': LEGACY_BRAND_GUARD_SK}
        for body in (guard, legacy):
            assert sorted(body['ExpressionAttributeValues'].values()) == ['other', 'rival-co']
            assert 'rival-co' not in body['ConditionExpression']
        assert guard['ConditionExpression'].startswith('attribute_not_exists(pk) OR (')
        assert legacy['ConditionExpression'].startswith('attribute_not_exists(pk) OR attribute_exists(#moved) OR (')

    def test_with_no_guard_yet_a_brand_is_saved(self, table):
        save_configs(table, 'webscraper', _list('rival-co'), replaced=None, updated_by=SUB)
        assert read_all_configs(table) == {'webscraper': _list('rival-co')}

    def test_a_brand_the_guard_holds_is_saved(self, table):
        table.put_item({**brand_guard_key(SCOPE), 'brands': ['rival-co'], 'rev': 'r1'})
        save_configs(table, 'webscraper', _list('rival-co'), replaced=None, updated_by=SUB)
        assert read_all_configs(table) == {'webscraper': _list('rival-co')}

    def test_a_brand_the_guard_dropped_is_a_409_and_nothing_is_written(self, table):
        """The race G225 closes: the route checked the list before an admin's drop landed; the guard refuses."""
        table.put_item({**brand_guard_key(SCOPE), 'brands': ['other'], 'rev': 'r1'})
        _saving_rival_co_is_refused(table)
        assert read_config_row(table, 'webscraper') is None

    def test_a_list_naming_no_brand_saves_whatever_the_guard_holds(self, table):
        table.put_item({**brand_guard_key(SCOPE), 'brands': [], 'rev': 'r1'})
        save_configs(table, 'webscraper', _list(None), replaced=None, updated_by=SUB)
        assert read_all_configs(table) == {'webscraper': _list(None)}

    def test_a_changed_row_is_still_the_config_409(self, table):
        save_configs(table, 'webscraper', _list(None), replaced=None, updated_by=SUB)
        with pytest.raises(ConflictError) as raised:
            save_configs(table, 'webscraper', _list('rival-co'), replaced=None, updated_by=SUB)
        assert str(raised.value) == CONFIG_CHANGED

    def test_the_guard_row_is_never_read_as_a_plugin_list(self, table):
        table.put_item({**brand_guard_key(SCOPE), 'brands': ['rival-co'], 'rev': 'r1'})
        table.put_item({**legacy_brand_guard_key(SCOPE), 'brands': ['rival-co'], 'rev': 'r0'})
        assert read_all_configs(table) == {}


class TestTheMove:
    """(the PR #606 review, cdk-08) A deployment upgrading from 8.00.00 keeps its guard: the legacy row is enforced until
    a brand-list save writes the guard in its own partition and marks the legacy one moved, in one transaction."""

    @pytest.fixture
    def legacy(self, table: WorkspaceTable) -> WorkspaceTable:
        table.put_item({**legacy_brand_guard_key(SCOPE), 'brands': ['other'], 'rev': 'r0'})
        return table

    def _legacy(self, table: WorkspaceTable) -> dict:
        return table.get_item(legacy_brand_guard_key(SCOPE), ConsistentRead=True).get('Item') or {}

    def test_before_the_move_the_legacy_guard_still_refuses_a_dropped_brand(self, legacy):
        _saving_rival_co_is_refused(legacy)
        assert read_config_row(legacy, 'webscraper') is None

    def test_the_brand_save_reads_the_legacy_guard_as_the_guard_in_force(self, legacy):
        read = read_guarded_configs(legacy)
        assert (read.rev, read.brands, read.legacy) == (None, frozenset({'other'}), True)

    def test_the_next_brand_save_moves_it_and_then_only_the_new_guard_counts(self, legacy):
        guard_brand_list(legacy, {'rival-co', 'other'}, {'other'})
        assert _guard(legacy)['brands'] == ['other', 'rival-co']
        moved = self._legacy(legacy)
        assert (moved['brands'], BRAND_GUARD_MOVED in moved) == (['other'], True)   # kept, marked, never deleted
        save_configs(legacy, 'webscraper', _list('rival-co'), replaced=None, updated_by=SUB)
        assert read_all_configs(legacy) == {'webscraper': _list('rival-co')}
        assert read_guarded_configs(legacy).legacy is False

    def test_a_drop_after_the_move_is_refused_by_the_new_guard(self, legacy):
        guard_brand_list(legacy, {'rival-co', 'other'}, {'other'})
        guard_brand_list(legacy, {'other'}, {'rival-co', 'other'})
        _saving_rival_co_is_refused(legacy)

    def test_two_brand_saves_racing_the_move_one_wins_one_409(self, legacy):
        read = read_guarded_configs(legacy)
        guard_brand_list(legacy, {'other'}, {'other'})
        with patch.object(radar_brand_guard, 'read_guarded_configs', side_effect=[read]), \
                pytest.raises(ConflictError) as raised:
            guard_brand_list(legacy, {'rival-co'}, {'other'})
        assert str(raised.value) == BRANDS_CHANGED
        assert _guard(legacy)['brands'] == ['other']


class TestTheBrandListSave:
    def test_the_first_save_writes_the_guard_with_the_kept_keys(self, table):
        guard_brand_list(table, {'rival-co', 'other'}, set())
        guard = _guard(table)
        assert guard['brands'] == ['other', 'rival-co']
        assert isinstance(guard['rev'], str)
        assert guard['rev']

    def test_a_drop_a_saved_source_names_is_refused_and_the_guard_is_untouched(self, table):
        save_configs(table, 'webscraper', _list('rival-co'), replaced=None, updated_by=SUB)
        with pytest.raises(ConflictError) as raised:
            guard_brand_list(table, {'other'}, {'rival-co', 'other'})
        assert 'Source 0 (webscraper)' in str(raised.value)
        assert _guard(table) == {}

    def test_a_source_saved_after_the_read_cancels_the_guard_write(self, table):
        """A config row that moved between the read and the transaction fails its ConditionCheck: a 409."""
        save_configs(table, 'webscraper', _list(None), replaced=None, updated_by=SUB)
        read = read_guarded_configs(table)
        # Saved again since the read: a stamp the read never saw (set by hand, so no clock can make the two equal).
        table.put_item({**plugin_config_key(SCOPE, 'webscraper'), 'configs': _list(None, None),
                        'updated_at': 'a later save', 'updated_by': SUB})
        with patch.object(radar_brand_guard, 'read_guarded_configs', side_effect=[read]), \
                pytest.raises(ConflictError) as raised:
            guard_brand_list(table, {'other'}, set())
        assert str(raised.value) == BRANDS_CHANGED
        assert _guard(table) == {}

    def test_another_brand_save_since_the_read_cancels_it(self, table):
        read = read_guarded_configs(table)
        guard_brand_list(table, {'other'}, set())
        with patch.object(radar_brand_guard, 'read_guarded_configs', side_effect=[read]), \
                pytest.raises(ConflictError) as raised:
            guard_brand_list(table, {'rival-co'}, set())
        assert str(raised.value) == BRANDS_CHANGED
        assert _guard(table)['brands'] == ['other']

    def test_a_first_list_saved_before_the_guard_landed_restores_it_and_refuses(self, table):
        """A plugin's first list has no row the transaction can check: the re-read finds it, the guard goes back."""
        table.put_item({**brand_guard_key(SCOPE), 'brands': ['other', 'rival-co'], 'rev': 'r0'})
        read = read_guarded_configs(table)
        save_configs(table, 'app_reviews_ios', _list('rival-co'), replaced=None, updated_by=SUB)
        with patch.object(radar_brand_guard, 'read_guarded_configs',
                          side_effect=[read, read_guarded_configs(table)]), pytest.raises(ConflictError) as raised:
            guard_brand_list(table, {'other'}, {'other', 'rival-co'})
        assert 'Source 0 (app_reviews_ios)' in str(raised.value)
        assert _guard(table)['brands'] == ['other', 'rival-co']

    def test_after_a_drop_a_source_naming_the_brand_cannot_be_saved(self, table):
        guard_brand_list(table, {'rival-co', 'other'}, set())
        guard_brand_list(table, {'other'}, {'rival-co', 'other'})
        _saving_rival_co_is_refused(table)

    def test_a_guard_with_no_readable_rev_never_locks_the_list(self, table):
        table.put_item({**brand_guard_key(SCOPE), 'brands': ['other']})
        guard_brand_list(table, {'rival-co'}, {'other'})
        assert _guard(table)['brands'] == ['rival-co']
