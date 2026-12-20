"""The default PII policy of a scope's sources without a profile (7.117.00; docs/source-policies.md, "Sources without a
profile").

A scope's profiles row may store ``default_pii``. Absent, a source without a profile keeps the scope's legacy default:
the deployment's ``allow`` (every deployment made before 7.117.00, so none of their sources changes on the upgrade),
a workspace's ``redact`` (since 7.08.00). A new deployment's row is written with ``redact`` (the seed,
lambda/custom_resources/source_policy_default.py). A profile created from now on, sent without ``pii``, starts at the
stored default, else ``redact``; a stored profile sent without ``pii`` keeps its stored policy.
"""
from unittest.mock import MagicMock, patch

import pytest

from shared.source_profiles import (
    PII_ALLOW,
    PII_POLICIES,
    PII_REDACT,
    PII_SUMMARY_ONLY,
    SOURCES_SETTINGS_KEY,
    SourceProfilesUnavailable,
    cached_source_profile_strict,
    clear_source_profiles_cache,
    load_source_settings,
    profile_for,
    validate_source_profiles,
)
from shared.test.deployment_tables import empty_deployment_tables  # noqa: F401 - a fixture, by its name
from shared.ws_repo import WorkspaceScope

pytestmark = pytest.mark.usefixtures('empty_deployment_tables')

WS = WorkspaceScope('ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8')


@pytest.fixture(autouse=True)
def _fresh_cache():
    clear_source_profiles_cache()
    yield
    clear_source_profiles_cache()


def _table(item: dict | None) -> MagicMock:
    table = MagicMock()
    table.get_item.return_value = {} if item is None else {'Item': item}
    return table


class TestTheStoredDefault:
    def test_a_row_without_one_reads_as_never_saved(self):
        settings = load_source_settings(_table({**SOURCES_SETTINGS_KEY, 'sources': [{'id': 'web', 'pii': 'redact'}]}))
        assert (settings.default_pii, [p['id'] for p in settings.profiles]) == (None, ['web'])

    def test_no_row_reads_as_no_profiles_and_never_saved(self):
        assert load_source_settings(_table(None)) == ([], None)

    @pytest.mark.parametrize('stored', PII_POLICIES)
    def test_a_stored_default_is_read_with_its_profiles_in_one_read(self, stored):
        table = _table({**SOURCES_SETTINGS_KEY, 'sources': [], 'default_pii': stored})
        assert load_source_settings(table).default_pii == stored
        table.get_item.assert_called_once_with(Key=SOURCES_SETTINGS_KEY, ConsistentRead=True)

    @pytest.mark.parametrize('stored', ['Allow', 'none', '', 3])
    def test_a_stored_default_outside_the_three_is_a_corrupt_row_never_allow(self, stored):
        with pytest.raises(ValueError, match='default_pii'):
            load_source_settings(_table({**SOURCES_SETTINGS_KEY, 'sources': [], 'default_pii': stored}))

    def test_the_policies_are_listed_from_the_least_to_the_most_private(self):
        assert PII_POLICIES == (PII_ALLOW, PII_REDACT, PII_SUMMARY_ONLY)


class TestASourceWithoutAProfile:
    def test_the_deployment_keeps_allow_while_no_default_is_saved(self):
        assert profile_for([], 'github_issues', default_pii=None)['pii'] == PII_ALLOW

    def test_the_deployment_takes_the_saved_default(self):
        assert profile_for([], 'github_issues', default_pii=PII_REDACT)['pii'] == PII_REDACT

    def test_a_workspace_redacts_while_no_default_is_saved(self):
        assert profile_for([], 'github_issues', workspace=True, default_pii=None)['pii'] == PII_REDACT

    def test_a_workspace_takes_the_default_its_admins_saved(self):
        assert profile_for([], 'github_issues', workspace=True, default_pii=PII_ALLOW)['pii'] == PII_ALLOW

    def test_a_profile_always_wins_over_the_default(self):
        profiles = validate_source_profiles([{'id': 'web', 'pii': 'allow'}], [])
        assert profile_for(profiles, 'web', default_pii=PII_SUMMARY_ONLY)['pii'] == PII_ALLOW

    @pytest.mark.parametrize(('default', 'expected'), [
        (None, PII_REDACT), (PII_ALLOW, PII_REDACT), (PII_REDACT, PII_REDACT), (PII_SUMMARY_ONLY, PII_SUMMARY_ONLY)])
    def test_the_email_inbox_is_never_less_private_than_the_default(self, default, expected):
        assert profile_for([], 'email_intake', default_pii=default)['pii'] == expected


class TestANewProfile:
    def test_sent_without_pii_it_starts_at_redact_while_no_default_is_saved(self):
        saved = validate_source_profiles([{'id': 'support_tickets'}], [])
        assert saved[0]['pii'] == PII_REDACT

    def test_sent_without_pii_it_starts_at_the_saved_default(self):
        saved = validate_source_profiles([{'id': 'support_tickets'}], [], new_pii=PII_ALLOW)
        assert saved[0]['pii'] == PII_ALLOW

    def test_a_stored_profile_sent_without_pii_keeps_its_stored_policy(self):
        saved = validate_source_profiles([{'id': 'tickets'}, {'id': 'new_csv'}], [], stored_ids={'tickets'},
                                         stored_pii={'tickets': PII_ALLOW})
        assert [(p['id'], p['pii']) for p in saved] == [('tickets', PII_ALLOW), ('new_csv', PII_REDACT)]

    def test_a_policy_sent_is_saved_as_sent(self):
        saved = validate_source_profiles([{'id': 'tickets', 'pii': 'summary_only'}], [], stored_ids={'tickets'},
                                         stored_pii={'tickets': PII_ALLOW})
        assert saved[0]['pii'] == PII_SUMMARY_ONLY


def _stored(monkeypatch: pytest.MonkeyPatch, rows: dict[str, dict]) -> MagicMock:
    """The aggregates table answering ``rows`` (``pk`` -> item) to the cached reader."""
    monkeypatch.setenv('AGGREGATES_TABLE', 'agg')
    table = MagicMock()
    table.get_item.side_effect = lambda Key, **_: {'Item': rows[Key['pk']]} if Key['pk'] in rows else {}
    resource = MagicMock()
    resource.Table.return_value = table
    monkeypatch.setattr('shared.source_profiles.get_dynamodb_resource', lambda: resource)
    return table


class TestTheIngestionReader:
    def test_a_new_deployment_redacts_a_source_nobody_profiled(self, monkeypatch):
        _stored(monkeypatch, {'SETTINGS#sources': {'sources': [], 'default_pii': PII_REDACT}})
        assert cached_source_profile_strict('trustpilot_reviews')['pii'] == PII_REDACT

    def test_an_older_deployment_keeps_allow_for_a_source_nobody_profiled(self, monkeypatch):
        _stored(monkeypatch, {'SETTINGS#sources': {'sources': [{'id': 'tickets', 'pii': 'redact'}]}})
        assert cached_source_profile_strict('trustpilot_reviews')['pii'] == PII_ALLOW

    def test_a_workspace_reads_its_own_default_never_the_deployments(self, monkeypatch):
        _stored(monkeypatch, {
            'SETTINGS#sources': {'sources': [], 'default_pii': PII_ALLOW},
            f'WS#{WS.ws}#SETTINGS#sources': {'sources': [], 'default_pii': PII_SUMMARY_ONLY},
        })
        assert cached_source_profile_strict('trustpilot_reviews', WS)['pii'] == PII_SUMMARY_ONLY

    def test_a_workspace_without_one_redacts_whatever_the_deployment_saved(self, monkeypatch):
        _stored(monkeypatch, {'SETTINGS#sources': {'sources': [], 'default_pii': PII_ALLOW}})
        assert cached_source_profile_strict('trustpilot_reviews', WS)['pii'] == PII_REDACT

    def test_a_corrupt_default_fails_closed(self, monkeypatch):
        _stored(monkeypatch, {'SETTINGS#sources': {'sources': [], 'default_pii': 'keep'}})
        with patch('shared.source_profiles.logger'), pytest.raises(SourceProfilesUnavailable):
            cached_source_profile_strict('trustpilot_reviews')
