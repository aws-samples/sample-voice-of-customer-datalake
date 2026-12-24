"""``scripts/workspaces/migrate_copy.py settings``: 3h-M2d's second family copy (docs/multi-workspace.md, the row
families' "Settings"): the workspace kinds of ``SETTINGS#{kind}`` copied into default, ``sources`` without its
profiles' window fields and with ``default_pii`` written explicitly; against moto (DynamoDB and KMS)."""
from __future__ import annotations

from typing import Any

import pytest

from shared.test.migrate_scripts import (
    LOADED_BY_MIGRATE_COPY,
    copies_of,
    copy_deployment,
    loaded_script,
    rows_by_key,
)
from shared.test.repo_paths import repo_root

_SCRIPT = repo_root() / 'scripts' / 'workspaces' / 'migrate_copy.py'
HOLDER = 'migration-m2-abc123'
READY = {'status': 'ready', 'checks': [{'name': 'families_placed', 'passed': True}]}
PROFILE = {'id': 'src_1', 'label': 'Shop', 'pii': 'redact', 'retention_days': 90,
           'retention_legal_basis': 'consent', 'restricted': False, 'dimension_defaults': {}, 'tags': ['a']}
SOURCES = {'pk': 'SETTINGS#sources', 'sk': 'config', 'sources': [PROFILE], 'updated_at': '2026-11-01T00:00:00+00:00',
           'updated_by': 'sub-admin'}
SETTINGS = [
    SOURCES,
    {'pk': 'SETTINGS#brand', 'sk': 'config', 'name': 'Acme Widgets', 'colors': ['#111111']},
    {'pk': 'SETTINGS#categories', 'sk': 'config', 'categories': [{'name': 'billing'}]},
]
LEFT_ALONE = [
    {'pk': 'SETTINGS#model', 'sk': 'config', 'model': 'm'},  # a deployment kind: kept where it is
    {'pk': 'SOURCE_RUN#src_1', 'sk': 'RUN#x'},  # another step's family
]


@pytest.fixture(scope='module')
def script():
    yield from loaded_script('migrate_copy', _SCRIPT, (*LOADED_BY_MIGRATE_COPY, 'migration_copy'))


def _deployment(script, rows):
    return copy_deployment(script, rows)


@pytest.fixture
def deployment(script):
    yield from copy_deployment(script, (*SETTINGS, *LEFT_ALONE))


def _run(script, store, *, apply: bool = True) -> dict[str, Any]:
    return script.STEP_RUNS['settings'](store, lambda: READY, apply=apply, holder=HOLDER, now=script.m1.utc_now)


def test_each_workspace_kind_is_copied_and_the_deployment_kinds_stay(script, deployment):
    report = _run(script, deployment.store)
    assert (report['status'], report.get('outcome'), report['families']['settings']['copied']) == ('ready', 'copied', 3)
    copies = copies_of(deployment)
    ws = deployment.ws
    assert set(copies) == {(f'WS#{ws}#SETTINGS#sources', 'config'), (f'WS#{ws}#SETTINGS#brand', 'config'),
                           (f'WS#{ws}#SETTINGS#categories', 'config')}
    brand = copies[f'WS#{ws}#SETTINGS#brand', 'config']
    assert (brand['name'], brand['colors']) == ('Acme Widgets', ['#111111'])  # every other kind as it is
    assert ('SETTINGS#model', 'config') in rows_by_key(deployment.aggregates)  # nothing deleted


def test_sources_is_copied_without_window_fields_and_with_default_pii_allow_when_absent(script, deployment):
    _run(script, deployment.store)
    sources = copies_of(deployment)[f'WS#{deployment.ws}#SETTINGS#sources', 'config']
    [profile] = sources['sources']
    assert ('retention_days' in profile, 'retention_legal_basis' in profile) == (False, False)
    assert {name: profile[name] for name in ('id', 'label', 'pii', 'tags')} == {
        'id': 'src_1', 'label': 'Shop', 'pii': 'redact', 'tags': ['a']}
    assert sources['default_pii'] == 'allow'  # the deployment's legacy default, written: absent means redact here
    setter = sources['default_pii_set']  # who set it (D4): the migration, as the seed names the deployment
    assert setter == {'by': {'kind': 'migration'}, 'why': 'deployment_legacy_default'}  # the same on every run
    assert rows_by_key(deployment.aggregates)['SETTINGS#sources', 'config']['sources'][0]['retention_days'] == 90


@pytest.mark.parametrize('stored', ['redact', 'summary_only', 'allow'])
def test_a_stored_default_pii_is_kept_as_it_is_with_its_own_setter(script, stored):
    setter = {'by': {'kind': 'deployment'}, 'at': '2026-01-01T00:00:00+00:00', 'release': '7.122.0'}
    for found in _deployment(script, [{**SOURCES, 'default_pii': stored, 'default_pii_set': setter}]):
        _run(script, found.store)
        copied = copies_of(found)[f'WS#{found.ws}#SETTINGS#sources', 'config']
        assert (copied['default_pii'], copied['default_pii_set']) == (stored, setter)


@pytest.mark.parametrize(('row', 'reason'), [
    ({**SOURCES, 'sources': [{**PROFILE, 'radar_brand': 'brand_1'}]}, 'radar_source_profile'),
    ({**SOURCES, 'sources': [{**PROFILE, 'radar_domains': ['example.com']}]}, 'radar_source_profile'),
    ({**SOURCES, 'default_pii': 'share_everything'}, 'default_pii_unknown'),
], ids=['a-radar-brand', 'radar-domains', 'an-unknown-default'])
def test_a_sources_row_a_workspace_refuses_stops_the_step_by_name(script, row, reason):
    for found in _deployment(script, [row]):
        dry = _run(script, found.store, apply=False)  # the dry run refuses what --apply would, before it writes
        assert (dry['status'], dry.get('reason'), dry.get('family')) == ('refused', reason, 'settings')
        report = _run(script, found.store)
        # Read with .get: a profile that got through answers with no reason, and fails this assertion.
        assert (report['status'], report.get('reason'), report.get('family')) == ('refused', reason, 'settings')
        assert copies_of(found) == {}


@pytest.mark.parametrize('empty', [None, '', '  ', []], ids=['none', 'empty', 'blank', 'empty-list'])
def test_a_radar_field_that_names_nothing_is_copied_as_a_workspace_would_accept_it(script, empty):
    """The workspace's own rule (source_profiles.py ``_set``): a blank Radar field names nothing, so it never refuses."""
    for found in _deployment(script, [{**SOURCES, 'sources': [{**PROFILE, 'radar_brand': empty,
                                                                 'radar_domains': empty}]}]):
        report = _run(script, found.store)
        assert (report['status'], report.get('outcome')) == ('ready', 'copied')  # a refusal has no outcome, so this fails the assert, not a KeyError


def test_a_sources_row_with_no_list_is_copied_with_none_added(script):
    row = {name: value for name, value in SOURCES.items() if name != 'sources'}
    for found in _deployment(script, [row]):
        _run(script, found.store)
        assert 'sources' not in copies_of(found)[f'WS#{found.ws}#SETTINGS#sources', 'config']


def test_a_stored_sources_list_that_is_null_is_copied_as_empty(script):
    for found in _deployment(script, [{**SOURCES, 'sources': None}]):
        assert _run(script, found.store).get('outcome') == 'copied'
        assert copies_of(found)[f'WS#{found.ws}#SETTINGS#sources', 'config']['sources'] == []


def test_a_rerun_finds_the_transformed_copy_already_there(script, deployment):
    _run(script, deployment.store)
    checkpoint_key = (f'WS#{deployment.ws}', 'MIGRATION#voc-aggregates#settings')
    deployment.workspaces.delete_item(Key={'pk': checkpoint_key[0], 'sk': checkpoint_key[1]})  # walk again
    again = _run(script, deployment.store)
    assert again['families']['settings'] == {'read': 3, 'copied': 0, 'already': 3, 'changed': 0}


def test_a_dry_run_counts_the_kinds_and_writes_nothing(script, deployment):
    before = rows_by_key(deployment.aggregates)
    report = _run(script, deployment.store, apply=False)
    assert (report.get('outcome'), report.get('families')) == ('would_copy', {'settings': 3})
    assert rows_by_key(deployment.aggregates) == before


def test_the_transform_leaves_every_other_kind_alone_and_refuses_a_profile_that_is_not_a_map(script):
    item = {'pk': 'WS#x#SETTINGS#brand', 'migrated_from': {'pk': 'SETTINGS#brand', 'sk': 'config'}, 'v': 1}
    assert script.settings_item(item) is item
    with pytest.raises(script.copier.ItemRefused, match='malformed_source_profile'):
        script.settings_item({'pk': 'p', 'migrated_from': {'pk': 'SETTINGS#sources', 'sk': 'config'},
                              'migrated_at': 'now', 'sources': ['odd'], 'default_pii': None})
