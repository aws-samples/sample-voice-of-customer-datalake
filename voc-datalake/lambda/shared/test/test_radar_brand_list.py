"""The Radar brand list, the effective brands, ``radar_brand`` on configs, and the processor's lookup (docs/radar.md)."""
import json
from typing import Final
from unittest.mock import MagicMock

import pytest
from botocore.exceptions import ClientError

from shared.ingest_schemas import safe_validate_message
from shared.radar_brands import (
    RadarBrand,
    effective_brands,
    is_brand_key,
    load_brand_list,
    named_brand_keys,
    radar_brand_setting,
    radar_stamp,
    sources_naming,
    validate_brand_list,
    workspace_lists_brand,
)
from shared.radar_keys import radar_settings_key
from shared.radar_routing import BrandLabels, RadarBrandListUnavailableError, UnknownRadarBrandError
from shared.web_review_targets import TargetError, validated_target
from shared.ws_repo import WorkspaceScope


def _table(brands):
    table = MagicMock()
    table.get_item.return_value = {'Item': {**radar_settings_key('brands', workspace=None), 'brands': brands}} if brands is not None else {}
    return table


class TestBrandList:
    def test_labels_and_domains_are_normalised(self):
        assert validate_brand_list({'brands': [{'label': ' Acme  Corp ', 'domains': ['https://www.Acme.com/x']}]}) == [
            {'label': 'Acme Corp', 'domains': ['acme.com']}]

    @pytest.mark.parametrize(('body', 'message'), [
        ([], 'JSON object'),
        ({'brands': 'Acme'}, 'must be a list'),
        ({'brands': [{'label': 'Acme'}, {'label': 'acme'}]}, 'already in the list'),
        ({'brands': ['Acme']}, 'must be an object'),
        ({'brands': [{'label': 'Ünïcode only é'}]}, 'Latin letters'),
        ({'brands': [{'label': 'Acme', 'domains': 'acme.com'}]}, 'domains must be a list'),
        ({'brands': [{'label': f'B{n}'} for n in range(26)]}, 'at most 25'),
    ])
    def test_an_invalid_list_names_the_problem(self, body, message):
        with pytest.raises(ValueError, match=message):
            validate_brand_list(body)

    def test_no_saved_list_is_empty_and_a_corrupt_one_raises(self):
        assert load_brand_list(_table(None), workspace=None) == []
        with pytest.raises(ValueError, match='must be a list'):
            load_brand_list(_table('corrupt'), workspace=None)


LEGACY_PROFILES = ({'id': 'rival', 'radar_brand': 'ACME', 'radar_domains': ['acme.com']},
                   {'id': 'radar_example_air', 'radar_brand': 'Example Air'})
MESSAGE = {'id': 'x', 'source_platform': 'Initech reviews', 'text': 'Hi', 'created_at': '2026-10-01T00:00:00Z'}
TARGET = {'app_name': 'Initech', 'url': 'https://www.trustpilot.com/review/initech.com'}


class TestEffectiveBrands:
    def test_the_list_then_legacy_brands_merged_by_key(self):
        brands = effective_brands([{'label': 'Acme', 'domains': ['acme.io']}], LEGACY_PROFILES)
        assert brands == [
            RadarBrand('acme', 'Acme', ('acme.io', 'acme.com'), ('rival',), 'list'),
            RadarBrand('example-air', 'Example Air', (), ('radar_example_air',), 'profile'),
        ]

    def test_without_a_list_the_legacy_brands_are_all_there_is(self):
        assert [b.key for b in effective_brands([], LEGACY_PROFILES)] == ['acme', 'example-air']


class TestConfigField:
    @pytest.mark.parametrize(('raw', 'expected'), [(None, ''), ('', ''), ('  ', ''), (' acme ', 'acme'),
                                                   ('example-air', 'example-air'), ('acme_co-2', 'acme_co-2')])
    def test_a_saved_radar_brand_is_a_key_or_nothing(self, raw, expected):
        assert radar_brand_setting(raw) == expected

    @pytest.mark.parametrize('raw', ['Acme', 'acme corp', '-acme', 'x' * 65, 7, ['acme']])
    def test_a_malformed_radar_brand_is_refused(self, raw):
        with pytest.raises(ValueError, match='Radar brand key'):
            radar_brand_setting(raw)

    def test_the_ingest_stamp_never_drops_a_value(self):
        assert (radar_stamp(None), radar_stamp(''), radar_stamp(' acme ')) == ({}, {}, {'radar_brand_key': 'acme'})
        assert radar_stamp('Bad Key') == {'radar_brand_key': 'Bad Key'}

    def test_is_brand_key(self):
        assert (is_brand_key('acme'), is_brand_key('Acme'), is_brand_key(None)) == (True, False, False)


class TestQueueSchema:
    def test_the_message_may_carry_a_brand_key(self):
        message, errors = safe_validate_message({**MESSAGE, 'radar_brand_key': 'initech'})
        assert (errors, message.radar_brand_key if message else None) == ([], 'initech')

    def test_a_malformed_brand_key_is_rejected(self):
        message, errors = safe_validate_message({**MESSAGE, 'radar_brand_key': 'Not A Key'})
        assert message is None
        assert any('radar_brand_key' in error for error in errors)

    def test_a_manual_paste_is_never_stamped(self):
        message, errors = safe_validate_message({**MESSAGE, 'radar_brand_key': 'initech', 'ingestion_method': 'manual'})
        assert message is None
        assert any('manual paste' in error for error in errors)


class TestWebReviewTarget:
    def test_a_target_keeps_its_radar_brand(self, monkeypatch):
        monkeypatch.setattr('shared.web_review_targets.validate_url', lambda _url: (True, None))
        assert validated_target({**TARGET, 'radar_brand': 'initech'})['radar_brand'] == 'initech'
        assert 'radar_brand' not in validated_target({**TARGET, 'radar_brand': ''})

    def test_a_malformed_radar_brand_is_a_target_error(self, monkeypatch):
        monkeypatch.setattr('shared.web_review_targets.validate_url', lambda _url: (True, None))
        with pytest.raises(TargetError, match='Radar brand key'):
            validated_target({**TARGET, 'radar_brand': 'Initech Corp'})


class TestBrandLabels:
    def test_the_list_is_read_once_per_ttl(self):
        table = _table([{'label': 'Initech', 'domains': []}])
        labels = BrandLabels(ttl=60, clock=lambda: 0.0)
        assert [labels.label(table, [], 'initech', workspace=None) for _ in range(3)] == ['Initech'] * 3
        assert table.get_item.call_count == 1

    def test_a_miss_reads_once_more_then_refuses(self):
        table = _table([{'label': 'Initech', 'domains': []}])
        labels = BrandLabels(clock=lambda: 0.0)
        with pytest.raises(UnknownRadarBrandError):
            labels.label(table, [], 'nope', workspace=None)
        assert table.get_item.call_count == 2

    def test_a_legacy_profile_brand_resolves(self):
        labels = BrandLabels()
        assert labels.label(_table(None), [{'id': 'radar_example_air', 'radar_brand': 'Example Air'}], 'example-air', workspace=None) == 'Example Air'

    def test_an_unreadable_list_raises_and_is_not_cached(self):
        table = MagicMock()
        table.get_item.side_effect = ClientError({'Error': {'Code': 'Throttling'}}, 'GetItem')
        labels = BrandLabels()
        with pytest.raises(RadarBrandListUnavailableError):
            labels.label(table, [], 'initech', workspace=None)
        table.get_item.side_effect = None
        table.get_item.return_value = {'Item': {'brands': [{'label': 'Initech'}]}}
        assert labels.label(table, [], 'initech', workspace=None) == 'Initech'


class TestAWorkspacesListAtASave:
    """7.339.00's follow-up: a source's save reads the workspace's brand list strongly consistent, so a brand an admin
    added a moment ago is never refused."""

    def test_the_save_reads_the_list_consistently_and_matches_by_key(self):
        table = MagicMock()
        table.get_item.return_value = {'Item': {'brands': [{'label': 'Rival Co.', 'domains': []}]}}
        scope = WorkspaceScope('ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8')

        assert workspace_lists_brand(table, scope, 'rival-co') is True
        assert table.get_item.call_args.kwargs['ConsistentRead'] is True
        assert table.get_item.call_args.kwargs['Key'] == radar_settings_key('brands', workspace=scope)


class TestTheSourcesNamingABrand:
    """``sources_naming``: which of a workspace's saved scrapers, app connectors and review pages (its config rows'
    lists, by plugin) name one of the brand keys, so the list's save can refuse to drop a brand still in use."""

    CONFIGS: Final = {
        'webscraper': json.dumps([{'id': 's1', 'name': 'Rival reviews', 'radar_brand': 'rival-co'},
                                  {'id': 's2', 'name': 'Our site'}]),
        'app_reviews_ios': json.dumps([{'id': 'a1', 'app_name': 'Rival app', 'radar_brand': ' rival-co '}]),
        'web_reviews': json.dumps([{'id': 'p1', 'app_name': 'Other page', 'radar_brand': 'other'}]),
        'zendesk': 'not json',
    }

    def test_each_source_naming_a_key_is_named_once_by_its_name_in_plugin_order(self):
        assert sources_naming(self.CONFIGS, {'rival-co'}) == ['Rival reviews (webscraper)', 'Rival app (app_reviews_ios)']

    def test_the_keys_the_sources_name_each_once_stripped(self):
        assert named_brand_keys(self.CONFIGS) == {'rival-co', 'other'}

    def test_no_key_or_no_source_names_nothing(self):
        assert (sources_naming(self.CONFIGS, set()), sources_naming(self.CONFIGS, {'nowhere'})) == ([], [])

    def test_a_source_with_no_name_and_no_id_is_an_unnamed_source_never_none(self):
        assert sources_naming({'webscraper': json.dumps([{'radar_brand': 'rival-co'}])}, {'rival-co'}) == [
            'an unnamed source (webscraper)']

    def test_a_list_that_is_no_list_names_nothing_and_never_raises(self):
        assert sources_naming({'webscraper': json.dumps({'id': 's1'}), 'web_reviews': '[1, null]'}, {'rival-co'}) == []
