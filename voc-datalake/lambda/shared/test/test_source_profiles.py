"""`shared/source_profiles.py`: per-source data-protection policy and its container cache."""
from collections.abc import Generator
from contextlib import contextmanager
from decimal import Decimal
from unittest.mock import MagicMock, patch

import pytest
from moto import mock_aws

from shared import retention_defaults, source_profiles
from shared.dimension_config import validate_dimensions
from shared.source_profiles import (
    PII_ALLOW,
    PII_REDACT,
    PII_SUMMARY_ONLY,
    SOURCES_SETTINGS_KEY,
    SourceProfilesUnavailable,
    cached_source_profile_strict,
    clear_source_profiles_cache,
    load_source_profiles,
    profile_for,
    validate_source_profiles,
)
from shared.test.deployment_tables import empty_deployment_tables  # noqa: F401 - a fixture, by its name
from shared.test.moto_tables import create_pk_sk_table

pytestmark = pytest.mark.usefixtures('empty_deployment_tables')

_DIMENSIONS = validate_dimensions([
    {'key': 'product', 'values': [{'name': 'app'}, {'name': 'web'}]},
    {'key': 'user_type', 'values': [{'name': 'customer'}, {'name': 'partner'}]},
])


def _defaults(source_id: str) -> dict:
    return {
        'id': source_id, 'label': source_id, 'pii': 'allow', 'retention_days': None,
        'retention_legal_basis': None, 'restricted': False, 'dimension_defaults': {}, 'tags': [],
    }


def _refusal(value: object) -> str:
    with pytest.raises(ValueError, match=r'.') as exc_info:
        validate_source_profiles(value, _DIMENSIONS)
    return str(exc_info.value)


@pytest.fixture(autouse=True)
def _fresh_cache():
    clear_source_profiles_cache()
    yield
    clear_source_profiles_cache()


class TestValidateSourceProfilesNormalises:
    def test_a_minimal_profile_gets_every_default(self):
        # A new profile sent without pii starts at redact (7.122.00); every other field at its default.
        assert validate_source_profiles([{'id': 'support_tickets'}], _DIMENSIONS) == [
            {**_defaults('support_tickets'), 'pii': 'redact'}]

    def test_a_full_profile_round_trips_trimmed_and_unknown_keys_dropped(self):
        result = validate_source_profiles([{
            'id': ' support_tickets ', 'label': ' Support tickets ', 'pii': 'summary_only',
            'retention_days': 365, 'retention_legal_basis': ' DPA with vendor X, 12 months ', 'restricted': True,
            'dimension_defaults': {'product': 'app'}, 'tags': [' support ', 'Support'], 'extra': 1,
        }], _DIMENSIONS)
        assert result == [{
            'id': 'support_tickets', 'label': 'Support tickets', 'pii': 'summary_only',
            'retention_days': 365, 'retention_legal_basis': 'DPA with vendor X, 12 months', 'restricted': True,
            'dimension_defaults': {'product': 'app'}, 'tags': ['support'],
        }]

    def test_none_means_no_profiles(self):
        assert validate_source_profiles(None, _DIMENSIONS) == []

    def test_the_settings_key_and_pii_constants_are_the_contract(self):
        assert SOURCES_SETTINGS_KEY == {'pk': 'SETTINGS#sources', 'sk': 'config'}
        assert (PII_ALLOW, PII_REDACT, PII_SUMMARY_ONLY) == ('allow', 'redact', 'summary_only')


class TestValidateSourceProfilesLimits:
    def test_fifty_profiles_are_accepted_and_fifty_one_refused(self):
        assert len(validate_source_profiles([{'id': f's{i}'} for i in range(50)], _DIMENSIONS)) == 50
        assert _refusal([{'id': f's{i}'} for i in range(51)]) == 'At most 50 source profiles are allowed'

    def test_a_48_character_id_is_accepted_and_49_refused(self):
        assert validate_source_profiles([{'id': 'a' * 48}], _DIMENSIONS)[0]['id'] == 'a' * 48
        assert 'Source ids must be 1-48 characters' in _refusal([{'id': 'a' * 49}])

    def test_label_is_bounded_at_64_characters(self):
        assert validate_source_profiles([{'id': 's', 'label': 'L' * 64}], _DIMENSIONS)[0]['label'] == 'L' * 64
        assert _refusal([{'id': 's', 'label': 'L' * 65}]) == 'Source "s" label must be at most 64 characters'

    @pytest.mark.parametrize('days', [30, 3650, Decimal(90)])
    def test_retention_bounds_are_accepted(self, days):
        profile = {'id': 's', 'retention_days': days, 'retention_legal_basis': 'GDPR art. 5(1)(e)'}
        assert validate_source_profiles([profile], _DIMENSIONS)[0]['retention_days'] == days

    @pytest.mark.parametrize('basis', [None, '', '   '])
    def test_a_retention_period_without_a_legal_basis_is_refused_on_save(self, basis):
        profile = {'id': 's', 'retention_days': 90, **({} if basis is None else {'retention_legal_basis': basis})}
        assert _refusal([profile]) == 'Source "s" retention_legal_basis is required when retention_days is set'

    def test_the_legal_basis_is_bounded_at_300_characters(self):
        profile = {'id': 's', 'retention_days': 90, 'retention_legal_basis': 'b' * 300}
        assert validate_source_profiles([profile], _DIMENSIONS)[0]['retention_legal_basis'] == 'b' * 300
        assert _refusal([{**profile, 'retention_legal_basis': 'b' * 301}]) == (
            'Source "s" retention_legal_basis must be at most 300 characters')
        assert 'retention_legal_basis is required' in _refusal([{**profile, 'retention_legal_basis': 7}])

    def test_a_legal_basis_without_a_retention_period_is_dropped(self):
        profile = {'id': 's', 'retention_legal_basis': 'GDPR'}
        assert validate_source_profiles([profile], _DIMENSIONS)[0]['retention_legal_basis'] is None

    @pytest.mark.parametrize('days', [29, 3651, 0, -1, 90.5, Decimal('90.5'), '90', True])
    def test_retention_outside_the_range_or_not_whole_is_refused(self, days):
        assert 'retention_days must be empty (keep forever) or a whole number from 30 to 3650' in _refusal(
            [{'id': 's', 'retention_days': days}])

    def test_tags_over_the_limit_are_refused_naming_the_source(self):
        assert _refusal([{'id': 's', 'tags': [f't{i}' for i in range(21)]}]) == 'Source "s": At most 20 tags are allowed'


class TestValidateSourceProfilesRefuses:
    @pytest.mark.parametrize('source_id', ['', 'Support', '_x', '-x', 'a b', 'a#b', 'ünï'])
    def test_malformed_ids(self, source_id):
        assert 'Source ids must be 1-48 characters' in _refusal([{'id': source_id}])

    def test_duplicate_ids(self):
        assert _refusal([{'id': 's'}, {'id': 's'}]) == 'Source ids must be unique'

    def test_an_unknown_pii_policy(self):
        assert _refusal([{'id': 's', 'pii': 'hide'}]) == 'Source "s" pii must be one of allow, redact, summary_only'

    @pytest.mark.parametrize('restricted', ['true', 1, 0])
    def test_a_non_boolean_restricted(self, restricted):
        assert _refusal([{'id': 's', 'restricted': restricted}]) == 'Source "s" restricted must be true or false'

    def test_a_default_for_an_unknown_dimension(self):
        assert _refusal([{'id': 's', 'dimension_defaults': {'region': 'eu'}}]) == (
            'Source "s" dimension_defaults names an unknown dimension "region"')

    def test_a_default_value_the_dimension_does_not_allow(self):
        assert _refusal([{'id': 's', 'dimension_defaults': {'product': 'tv'}}]) == (
            'Source "s" dimension_defaults: "tv" is not a value of dimension "product"')

    def test_a_non_list_and_a_non_object_entry(self):
        assert _refusal({'id': 's'}) == 'source profiles must be a list'
        assert _refusal(['s']) == 'Each source profile must be an object'


class TestLoadSourceProfiles:
    def test_reads_the_row_from_dynamodb_with_decimal_retention_as_int(self):
        with mock_aws():
            table = create_pk_sk_table('agg')
            table.put_item(Item={**SOURCES_SETTINGS_KEY, 'sources': [
                {'id': 'support_tickets', 'retention_days': 365, 'restricted': True,
                 'dimension_defaults': {'retired_dimension': 'x'}},
            ]})
            profiles = load_source_profiles(table)
        assert profiles == [{
            **_defaults('support_tickets'), 'retention_days': 365, 'restricted': True,
            'dimension_defaults': {'retired_dimension': 'x'},
        }]
        assert type(profiles[0]['retention_days']) is int

    def test_a_stored_retention_period_from_before_6_00_keeps_running_without_a_legal_basis(self):
        with mock_aws():
            table = create_pk_sk_table('agg')
            table.put_item(Item={**SOURCES_SETTINGS_KEY, 'sources': [
                {'id': 'old', 'retention_days': 90},
                {'id': 'new', 'retention_days': 90, 'retention_legal_basis': 'Contract clause 4'},
            ]})
            profiles = load_source_profiles(table)
        assert [(p['retention_days'], p['retention_legal_basis']) for p in profiles] == [
            (90, None), (90, 'Contract clause 4')]

    def test_no_row_means_no_profiles(self):
        with mock_aws():
            assert load_source_profiles(create_pk_sk_table('agg')) == []

    def test_a_corrupt_row_raises_rather_than_dropping_a_restriction(self):
        table = MagicMock()
        table.get_item.return_value = {'Item': {'sources': [{'id': 'Bad Id', 'restricted': True}]}}
        with pytest.raises(ValueError, match='Source ids must be'):
            load_source_profiles(table)
        table.get_item.assert_called_once_with(Key=SOURCES_SETTINGS_KEY, ConsistentRead=True)


class TestProfileFor:
    def test_returns_the_matching_profile(self):
        profiles = validate_source_profiles([{'id': 'a', 'pii': 'redact'}, {'id': 'b'}], _DIMENSIONS)
        assert profile_for(profiles, 'a', default_pii=None)['pii'] == 'redact'

    def test_an_unknown_source_gets_the_full_default_profile(self):
        assert profile_for([], 'webscraper', default_pii=None) == _defaults('webscraper')

    def test_the_result_is_a_copy_the_caller_may_mutate(self):
        profiles = validate_source_profiles([{'id': 'a', 'tags': ['x'], 'dimension_defaults': {'product': 'app'}}],
                                            _DIMENSIONS)
        copy = profile_for(profiles, 'a', default_pii=None)
        copy['tags'].append('y')
        copy['dimension_defaults']['product'] = 'web'
        assert profiles[0]['tags'] == ['x']
        assert profiles[0]['dimension_defaults'] == {'product': 'app'}


@contextmanager
def _stored_profiles(
    monkeypatch: pytest.MonkeyPatch, sources: object = None, error: Exception | None = None,
) -> Generator[MagicMock, None, None]:
    """An aggregates table holding *sources* (or failing every read with *error*), wired in as the module's resource."""
    monkeypatch.setenv('AGGREGATES_TABLE', 'agg')
    table = MagicMock()
    if error is not None:
        table.get_item.side_effect = error
    else:
        table.get_item.return_value = {'Item': {'sources': sources}} if sources is not None else {}
    resource = MagicMock()
    resource.Table.return_value = table
    # The platform's retention defaults (7.133.00) present with no window, from their own cache: these tests count the
    # profiles' reads alone (shared/test/test_retention_defaults.py tests the row's).
    with patch('shared.source_profiles.get_dynamodb_resource', return_value=resource), \
            patch.dict(retention_defaults._cache, {'windows': {}, 'expires': float('inf'), 'state': 'ok'}):
        yield table


@contextmanager
def _clock(readings: list[float]) -> Generator[MagicMock, None, None]:
    """The module's own clock reads *readings* in turn (the logger keeps the real one)."""
    with patch.object(source_profiles, 'time') as fake_time:
        fake_time.time.side_effect = readings
        yield fake_time


class TestCachedSourceProfileStrict:
    def test_returns_the_stored_profile(self, monkeypatch):
        with _stored_profiles(monkeypatch, [{'id': 'support', 'pii': 'redact'}]):
            assert cached_source_profile_strict('support')['pii'] == 'redact'

    def test_reads_the_table_once_within_the_ttl_for_every_source(self, monkeypatch):
        with _stored_profiles(monkeypatch, [{'id': 'support'}]) as table, \
                _clock([1000.0, 1100.0, 1299.0]):
            cached_source_profile_strict('support')
            cached_source_profile_strict('webscraper')
            cached_source_profile_strict('support')
        assert table.get_item.call_count == 1

    def test_rereads_after_300_seconds(self, monkeypatch):
        with _stored_profiles(monkeypatch, [{'id': 'support'}]) as table, \
                _clock([1000.0, 1300.0]):
            cached_source_profile_strict('support')
            cached_source_profile_strict('support')
        assert table.get_item.call_count == 2

    def test_the_strict_reader_raises_on_a_failed_read_and_keeps_raising_within_the_error_ttl(self, monkeypatch):
        with _stored_profiles(monkeypatch, error=RuntimeError('throttled')) as table, \
                _clock([1000.0, 1029.0, 1030.0]):
            with pytest.raises(SourceProfilesUnavailable) as exc:
                cached_source_profile_strict('support')
            assert exc.value.status_code == 503
            for _ in range(2):  # 1029 s: the cached failure; 1030 s: a reread that fails again
                with pytest.raises(SourceProfilesUnavailable):
                    cached_source_profile_strict('support')
        assert table.get_item.call_count == 2

    def test_the_strict_reader_serves_a_good_read(self, monkeypatch):
        with _stored_profiles(monkeypatch, [{'id': 'support', 'pii': 'redact'}]):
            assert cached_source_profile_strict('support')['pii'] == 'redact'

    def test_the_strict_reader_raises_on_a_corrupt_row(self, monkeypatch):
        with _stored_profiles(monkeypatch, [{'id': 'Bad Id'}]), pytest.raises(SourceProfilesUnavailable):
            cached_source_profile_strict('support')

    def test_a_corrupt_row_is_logged(self, monkeypatch):
        with _stored_profiles(monkeypatch, [{'id': 'Bad Id'}]), \
                patch.object(source_profiles.logger, 'exception') as log, \
                pytest.raises(SourceProfilesUnavailable):
            cached_source_profile_strict('support')
        log.assert_called_once_with('Source profiles lookup failed; using defaults')

    def test_no_table_env_yields_defaults_without_a_read(self, monkeypatch):
        monkeypatch.delenv('AGGREGATES_TABLE', raising=False)
        with patch('shared.source_profiles.get_dynamodb_resource') as resource:
            assert cached_source_profile_strict('support') == _defaults('support')
        resource.assert_not_called()

    def test_clearing_the_cache_forces_a_reread(self, monkeypatch):
        with _stored_profiles(monkeypatch, [{'id': 'support'}]) as table:
            cached_source_profile_strict('support')
            clear_source_profiles_cache()
            cached_source_profile_strict('support')
        assert table.get_item.call_count == 2

    def test_a_caller_mutating_its_profile_does_not_change_the_cache(self, monkeypatch):
        with _stored_profiles(monkeypatch, [{'id': 'support', 'tags': ['x']}]):
            cached_source_profile_strict('support')['tags'].append('y')
            assert cached_source_profile_strict('support')['tags'] == ['x']



def test_each_workspace_has_its_own_cached_profiles(monkeypatch):
    """The workspace's profile, not the deployment's; read once per TTL; a failed read is that workspace's alone."""
    from unittest.mock import MagicMock

    from shared import source_profiles
    from shared.source_profiles import (
        SourceProfilesUnavailable,
        cached_source_profile_strict,
        clear_source_profiles_cache,
        source_profile_configured,
    )
    from shared.ws_repo import WorkspaceScope

    ws, broken = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8', 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9'
    monkeypatch.setenv('AGGREGATES_TABLE', 'aggregates')
    rows = {'SETTINGS#sources': [{'id': 'app', 'label': 'App', 'pii': 'allow'}],
            f'WS#{ws}#SETTINGS#sources': [{'id': 'app', 'label': 'App', 'pii': 'redact'}]}

    def get_item(Key, **_):
        if Key['pk'].startswith(f'WS#{broken}'):
            raise RuntimeError('Throttled')
        return {'Item': {'sources': rows[Key['pk']]}} if Key['pk'] in rows else {}

    table = MagicMock()
    table.get_item.side_effect = get_item
    resource = MagicMock()
    resource.Table.return_value = table
    monkeypatch.setattr(source_profiles, 'get_dynamodb_resource', lambda: resource)
    # The platform's windows (7.133.00) present and empty, from their own cache.
    monkeypatch.setattr(retention_defaults, '_cache', {'windows': {}, 'expires': float('inf'), 'state': 'ok'})
    clear_source_profiles_cache()
    try:
        assert cached_source_profile_strict('app')['pii'] == 'allow'
        assert cached_source_profile_strict('app', WorkspaceScope(ws))['pii'] == 'redact'
        assert source_profile_configured('app', WorkspaceScope(ws)) is True
        assert table.get_item.call_count == 2   # one read per scope inside the TTL
        try:
            cached_source_profile_strict('app', WorkspaceScope(broken))
        except SourceProfilesUnavailable:
            pass
        else:
            raise AssertionError('a failed read of the workspace must raise')
        assert cached_source_profile_strict('app')['pii'] == 'allow'
    finally:
        clear_source_profiles_cache()
