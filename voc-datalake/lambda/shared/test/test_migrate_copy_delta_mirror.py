"""M3's delta mirrors a credential the deployment cleared since M2 (the "mirror" decision, 2026-12-10 09:15; TENETS.md D5
and D8: the delta follows a revocation): default's copy is deleted, only while it is still the migration's own
(``is_ours`` against the step's records, or what is left of a clear a pass recorded), with the keyed digest of what
default held written into the pass's record before the delete. A plugin's whole settings (its config list, kept as a
history row, then its credentials), the design tools' tokens and the Radar Exa key. Another writer's value keeps its
named stop, nothing deleted; one plugin key cleared beside kept ones still stops by name
(test_migrate_copy_delta_settings.py). Against moto, through the store's real wiring."""
from __future__ import annotations

import dataclasses
import json
from typing import Any

import boto3
import pytest

from shared.plugin_configs import delete_configs, read_config_row, save_configs
from shared.test import test_migrate_copy_design_tools as tools
from shared.test import test_migrate_copy_plugins as plugins
from shared.test import test_migrate_copy_radar_exa as exa
from shared.test.migrate_scripts import migrate_copy_script, rows_by_key
from shared.test.test_migrate_copy_delta_settings import (  # noqa: F401  (fixtures)
    FREEZE,
    IOS_CHANGED,
    IOS_CONFIGS,
    IOS_KEY,
    _delta,
    _later,
    _rerun_failing_over_a_first_attempts_put,
    _set_secret,
    copied,
    ios_copied,
    tokens_copied,
    without_github,
)

WITHOUT_GITHUB = {key: value for key, value in plugins.SECRET.items() if not key.startswith('github_issues_')}


@pytest.fixture(scope='module')
def script():
    yield from migrate_copy_script()


def _record(world, step: str, delta: str = FREEZE) -> dict[str, Any]:
    return rows_by_key(world.workspaces)[f'WS#{world.ws}', f'MIGRATION#{step}#delta#{delta}']


def _digest(script, world, values: dict[str, Any]) -> str:
    return script.copier.keyed_digest(world.store.migration_key(world.ws, False), script.copier.canonical(values))


def _row(view, plugin: str):
    """The plugin's config row as stored (the test's own delete of it needs one)."""
    row = read_config_row(view, plugin)
    assert row is not None
    return row


def _history(world, plugin: str) -> list[dict[str, Any]]:
    return [row for row in world.aggregates.scan()['Items']
            if row['pk'] == f'WS#{world.ws}#PLUGIN_CONFIG#HISTORY' and str(row['sk']).startswith(f'{plugin}#')]


# ── a plugin's whole settings ────────────────────────────────────────────────

def test_a_plugins_settings_the_deployment_cleared_are_deleted_from_default(script, copied):  # noqa: F811
    _set_secret('voc-api-secrets', WITHOUT_GITHUB)

    report = plugins._run(script, _delta(copied.store))

    assert (report['status'], report['plugins'].get('cleared')) == ('ready', 1)
    assert plugins._parameter(copied, 'github_issues') is None
    record = _record(copied, 'plugins')
    assert (record['done'], sorted(record['cleared'])) == (True, ['github_issues'])
    held = {'token': plugins.TOKEN, 'webhook_secret': 'example-webhook-secret'}
    assert record['cleared']['github_issues'] == _digest(script, copied, held)
    assert plugins.TOKEN not in json.dumps(report, default=str) + json.dumps(record, default=str)


def test_the_plugins_dry_run_says_what_it_would_clear_and_writes_nothing(script, copied):  # noqa: F811
    _set_secret('voc-api-secrets', WITHOUT_GITHUB)
    rows, held = rows_by_key(copied.workspaces), plugins._parameter(copied, 'github_issues')

    report = plugins._run(script, _delta(copied.store), apply=False)

    assert (report['status'], report['plugins'].get('would_clear')) == ('ready', 1)
    assert (rows_by_key(copied.workspaces), plugins._parameter(copied, 'github_issues')) == (rows, held)


def test_a_cleared_plugin_is_deleted_beside_another_plugins_put_again(script, copied):  # noqa: F811
    configs = '[{"id": "a2", "app_name": "Example two"}]'
    _set_secret('voc-api-secrets', {**WITHOUT_GITHUB, 'app_reviews_ios_configs': configs})

    report = plugins._run(script, _delta(copied.store))

    assert (report['status'], report['plugins']['recopied'], report['plugins'].get('cleared')) == ('ready', 1, 1)
    assert (plugins._parameter(copied, 'github_issues'), plugins._config(copied, 'app_reviews_ios')) == (None, configs)


def test_settings_a_delta_copied_and_the_deployment_then_cleared_are_deleted_by_a_later_delta(script, without_github):  # noqa: F811
    _set_secret('voc-api-secrets', plugins.SECRET)
    assert plugins._run(script, _delta(without_github.store))['plugins']['copied'] == 1
    _set_secret('voc-api-secrets', WITHOUT_GITHUB)

    report = plugins._run(script, _later(without_github.store))

    assert (report['status'], report['plugins'].get('cleared')) == ('ready', 1)
    assert plugins._parameter(without_github, 'github_issues') is None


def test_a_first_attempts_put_the_deployment_then_dropped_whole_is_deleted_never_another_writers(script, ios_copied):  # noqa: F811
    """The rerun's row still names the first attempt's settings whole (``put_before``): once the deployment drops the
    plugin, a later freeze deletes them (its list kept as a history row), never ``plugin_differs``."""
    _rerun_failing_over_a_first_attempts_put(script, ios_copied)
    listed = plugins._config(ios_copied, 'app_reviews_ios')
    _set_secret('voc-api-secrets', {key: value for key, value in plugins.SECRET.items()
                                    if not key.startswith('app_reviews_ios_')})

    report = plugins._run(script, _later(ios_copied.store))

    assert (report['status'], report['plugins'].get('cleared')) == ('ready', 1)
    assert (plugins._parameter(ios_copied, 'app_reviews_ios'), plugins._config(ios_copied, 'app_reviews_ios')) == (
        None, None)
    assert [row['configs'] for row in _history(ios_copied, 'app_reviews_ios')][-1] == listed


def test_a_clear_cut_short_between_its_deletes_is_finished_by_the_next_pass(script, ios_copied):  # noqa: F811
    """The list deleted, the credentials' delete failed: default holds a part the record names clearing, so the next
    pass finishes the delete rather than reading it as another writer's."""
    _cut_short_clear(script, ios_copied)

    report = plugins._run(script, _delta(ios_copied.store))

    assert (report['status'], plugins._parameter(ios_copied, 'app_reviews_ios')) == ('ready', None)


def test_outside_the_delta_m2_never_deletes_a_cleared_plugin(script, copied):  # noqa: F811
    _set_secret('voc-api-secrets', WITHOUT_GITHUB)

    report = plugins._run(script, copied.store)

    assert report['outcome'] == 'plugins_migrated'
    assert plugins._parameter(copied, 'github_issues') is not None


def test_the_list_a_clear_deletes_is_kept_as_its_history_row(script, ios_copied):  # noqa: F811
    listed = plugins._config(ios_copied, 'app_reviews_ios')
    _set_secret('voc-api-secrets', {key: value for key, value in plugins.SECRET.items()
                                    if not key.startswith('app_reviews_ios_')})

    plugins._run(script, _delta(ios_copied.store))

    history = _history(ios_copied, 'app_reviews_ios')
    assert ([row['configs'] for row in history], history[-1]['superseded_by_sub']) == ([listed], 'migration')


def test_after_a_clear_another_writers_settings_are_never_deleted(script, copied):  # noqa: F811
    """A finished clear names the plugin's keys it deleted; settings someone else then puts in default are not a part
    of them, so a later delta stops by name and deletes nothing (never the plugin's name alone)."""
    _set_secret('voc-api-secrets', WITHOUT_GITHUB)
    assert plugins._run(script, _delta(copied.store))['plugins'].get('cleared') == 1
    copied.ssm.put_parameter(Name=f'/voc/ws/{copied.ws}/credentials/github_issues', Overwrite=True,
                             Value=json.dumps({'token': 'written-in-default'}), Type='SecureString')

    report = plugins._run(script, _later(copied.store))

    assert (report.get('reason'), report.get('family')) == ('plugin_differs', 'github_issues')
    assert plugins._parameter(copied, 'github_issues') == {'token': 'written-in-default'}


def test_a_clear_beside_another_plugins_differs_deletes_nothing(script, copied):  # noqa: F811
    """Every plugin is judged before any write: another plugin's stop leaves the cleared one in place."""
    copied.ssm.put_parameter(Name=f'/voc/ws/{copied.ws}/credentials/app_reviews_ios', Overwrite=True,
                             Value=json.dumps({'key_id': 'written-in-default'}), Type='SecureString')
    _set_secret('voc-api-secrets', {**WITHOUT_GITHUB, 'app_reviews_ios_configs': '[{"id": "a3"}]'})

    report = plugins._run(script, _delta(copied.store))

    assert (report.get('reason'), report.get('family')) == ('plugin_differs', 'app_reviews_ios')
    assert plugins._parameter(copied, 'github_issues') is not None


def test_a_list_changed_since_the_judge_stops_the_clear_and_keeps_the_credentials(script, ios_copied):  # noqa: F811
    """The delete takes the list the step judged: another list there by then is never deleted."""
    _set_secret('voc-api-secrets', {key: value for key, value in plugins.SECRET.items()
                                    if not key.startswith('app_reviews_ios_')})
    real = ios_copied.store.clear_plugin_values

    def list_changed(ws: str, plugin: str, held: Any) -> None:
        view = script.ws_table(script.WorkspaceScope(ws), ios_copied.aggregates)
        save_configs(view, plugin, '[{"id": "a8"}]', replaced=read_config_row(view, plugin),
                     updated_by='someone')
        real(ws, plugin, held)

    report = plugins._run(script, dataclasses.replace(_delta(ios_copied.store), clear_plugin_values=list_changed))

    assert (report.get('reason'), report.get('family')) == ('plugin_differs', 'app_reviews_ios')
    assert plugins._parameter(ios_copied, 'app_reviews_ios') is not None


def _without_github() -> list[str]:
    return [p for p in plugins.CEILING if p != 'github_issues']


def _stops_by_name_and_keeps_github(script, world, **store_changes: Any) -> None:
    """The delta, on a store changed so, stops by name on github_issues (dry run and apply), its credentials kept."""
    store = dataclasses.replace(_delta(world.store), **store_changes)
    before = plugins._parameter(world, 'github_issues')
    assert before is not None
    for apply in (False, True):
        report = plugins._run(script, store, apply=apply)
        assert (report['status'], report.get('reason'), report.get('family')) == (
            'refused', 'plugin_settings_gone', 'github_issues')
    assert plugins._parameter(world, 'github_issues') == before


def test_a_plugin_out_of_the_ceiling_whose_settings_the_deployment_holds_stops_and_is_kept(script, copied):  # noqa: F811
    """A source turned off is not its credentials cleared: the shared secret still holds github_issues' settings, the
    ceiling no longer lists it, so the delta stops by name (dry run and apply) and deletes nothing."""
    _stops_by_name_and_keeps_github(script, copied, ceiling=_without_github)


def test_a_plugin_out_of_the_checkout_whose_keys_the_secret_holds_stops_and_is_kept(script, copied):  # noqa: F811
    """A release removed github_issues from the checkout and the ceiling, its keys still in the shared secret: never
    read as cleared, so the delta stops by name (dry run and apply) and deletes nothing."""
    _stops_by_name_and_keeps_github(script, copied, ceiling=_without_github, known_plugins=_without_github)


def _cut_short_clear(script, world) -> None:
    """A clear of app_reviews_ios cut short: its list deleted, its credentials' delete failed."""
    _set_secret('voc-api-secrets', {key: value for key, value in plugins.SECRET.items()
                                    if not key.startswith('app_reviews_ios_')})

    def credentials_fail(ws: str, plugin: str, _held: Any) -> None:
        view = script.ws_table(script.WorkspaceScope(ws), world.aggregates)
        delete_configs(view, plugin, replaced=_row(view, plugin), deleted_by='migration')
        raise RuntimeError('an SSM fault on the credentials delete')

    with pytest.raises(RuntimeError):
        plugins._run(script, dataclasses.replace(_delta(world.store), clear_plugin_values=credentials_fail))
    assert (plugins._config(world, 'app_reviews_ios'), plugins._parameter(world, 'app_reviews_ios')) == (
        None, {'key_id': IOS_KEY})


def test_what_is_left_of_a_clear_with_a_key_more_is_never_deleted(script, ios_copied):  # noqa: F811
    """Each key left must hold a value a pass recorded clearing: one key more, someone else's, stops by name."""
    _cut_short_clear(script, ios_copied)
    held = {'key_id': IOS_KEY, 'issuer_id': 'written-in-default'}
    ios_copied.ssm.put_parameter(Name=f'/voc/ws/{ios_copied.ws}/credentials/app_reviews_ios', Overwrite=True,
                                 Value=json.dumps(held), Type='SecureString')

    stopped = plugins._run(script, _delta(ios_copied.store))
    assert (stopped.get('reason'), stopped.get('family'), plugins._parameter(ios_copied, 'app_reviews_ios')) == (
        'plugin_differs', 'app_reviews_ios', held)


def test_what_is_left_of_a_clear_is_put_again_once_the_deployment_re_adds_the_plugin(script, ios_copied):  # noqa: F811
    """The deployment re-adds the plugin before the next pass: what is left of the migration's own clear is put
    again with the deployment's settings, never read as another writer's."""
    _cut_short_clear(script, ios_copied)
    _set_secret('voc-api-secrets', IOS_CHANGED)

    report = plugins._run(script, _delta(ios_copied.store))

    assert (report['status'], report['plugins'].get('recopied')) == ('ready', 1)
    assert (plugins._parameter(ios_copied, 'app_reviews_ios'), plugins._config(ios_copied, 'app_reviews_ios')) == (
        {'key_id': 'example-key-id-2'}, IOS_CONFIGS)


def test_credentials_changed_since_the_judge_stop_the_clear_and_are_kept(script, ios_copied):  # noqa: F811
    """The delete reads default again: credentials another writer put since the judge are never deleted, nor the
    list beside them."""
    _set_secret('voc-api-secrets', {key: value for key, value in plugins.SECRET.items()
                                    if not key.startswith('app_reviews_ios_')})
    real = ios_copied.store.clear_plugin_values
    listed = plugins._config(ios_copied, 'app_reviews_ios')

    def credentials_changed(ws: str, plugin: str, held: Any) -> None:
        ios_copied.ssm.put_parameter(Name=f'/voc/ws/{ws}/credentials/{plugin}', Overwrite=True,
                                     Value=json.dumps({'key_id': 'written-in-default'}), Type='SecureString')
        real(ws, plugin, held)

    report = plugins._run(script, dataclasses.replace(_delta(ios_copied.store), clear_plugin_values=credentials_changed))

    assert (report.get('reason'), report.get('family')) == ('plugin_differs', 'app_reviews_ios')
    assert (plugins._parameter(ios_copied, 'app_reviews_ios'), plugins._config(ios_copied, 'app_reviews_ios')) == (
        {'key_id': 'written-in-default'}, listed)


# ── the design tools' tokens ─────────────────────────────────────────────────

def test_design_tokens_the_deployment_cleared_are_deleted_from_default(script, tokens_copied):  # noqa: F811
    _set_secret('voc-design-integrations', {'unrelated_key': 'x'})

    dry = tools._run(script, _delta(tokens_copied.store), apply=False)
    assert (dry['status'], dry.get('would_write'), dry.get('would_clear')) == ('ready', False, True)
    assert tools._tokens(tokens_copied) == tools.TOKENS
    report = tools._run(script, _delta(tokens_copied.store))

    assert (report['status'], report.get('cleared'), tools._tokens(tokens_copied)) == ('ready', True, None)
    record = _record(tokens_copied, 'design-tools')
    assert record['done'] is True
    assert record['cleared'] == {'design-tools': _digest(script, tokens_copied, tools.TOKENS)}
    assert tools.FIGMA not in json.dumps(report, default=str) + json.dumps(record, default=str)


def test_design_tokens_another_writer_holds_are_never_deleted(script, tokens_copied):  # noqa: F811
    tokens_copied.ssm.put_parameter(Name=f'/voc/ws/{tokens_copied.ws}/credentials/_design_tools', Overwrite=True,
                                    Value=json.dumps({'figma_token': 'written-in-default'}), Type='SecureString')
    _set_secret('voc-design-integrations', {'unrelated_key': 'x'})

    for apply in (False, True):
        report = tools._run(script, _delta(tokens_copied.store), apply=apply)
        assert (report['status'], report.get('reason')) == ('refused', 'design_tools_differs')
    assert tools._tokens(tokens_copied) == {'figma_token': 'written-in-default'}


# ── the Radar Exa key ────────────────────────────────────────────────────────

@pytest.fixture
def key_copied(script):
    for world in exa._world(script, exa.EXA_KEY):
        assert exa._run(script, world.store)['outcome'] == 'radar_exa_copied'
        yield world


def _remove_deployment_key() -> None:
    boto3.client('ssm', region_name='us-east-1').delete_parameter(Name=exa.DEPLOYMENT)


def test_a_key_the_deployment_removed_is_deleted_from_default(script, key_copied):
    _remove_deployment_key()

    dry = exa._run(script, _delta(key_copied.store), apply=False)
    assert (dry['status'], dry.get('would_write'), dry.get('would_clear'), dry['key_set']) == (
        'ready', False, True, False)
    report = exa._run(script, _delta(key_copied.store))

    assert (report['status'], report.get('cleared'), exa._default_key(key_copied)) == ('ready', True, None)
    record = _record(key_copied, 'radar-exa')
    assert record['done'] is True
    assert record['cleared'] == {'radar-exa': _digest(script, key_copied, {'api_key': exa.EXA_KEY})}
    assert exa.EXA_KEY not in json.dumps(report, default=str) + json.dumps(record, default=str)


def test_after_the_clear_a_later_delta_has_nothing_to_do(script, key_copied):
    _remove_deployment_key()
    assert exa._run(script, _delta(key_copied.store)).get('cleared') is True

    report = exa._run(script, _later(key_copied.store))

    assert (report['status'], report['copied'], report.get('cleared')) == ('ready', False, None)


def test_a_key_another_writer_holds_is_never_deleted(script, key_copied):
    key_copied.ssm.put_parameter(Name=key_copied.name, Value=json.dumps({'api_key': 'written_in_default_0'}),
                                 Type='SecureString', Overwrite=True)
    _remove_deployment_key()

    for apply in (False, True):
        report = exa._run(script, _delta(key_copied.store), apply=apply)
        assert (report['status'], report.get('reason')) == ('refused', 'radar_exa_differs')
    assert exa._default_key(key_copied) == {'api_key': 'written_in_default_0'}


def test_outside_the_delta_m2_never_deletes_a_removed_key(script, key_copied):
    _remove_deployment_key()

    report = exa._run(script, key_copied.store)

    assert (report['status'], report.get('reason'), exa._default_key(key_copied)) == (
        'refused', 'radar_exa_differs', {'api_key': exa.EXA_KEY})


@pytest.mark.parametrize('step', ['design-tools', 'radar-exa'])
def test_a_credentials_clear_is_recorded_before_its_delete(script, request, step):
    """The delete fails: the pass's record already names the clear (pending), so the step's own trail says what it was
    about to delete."""
    world = request.getfixturevalue('tokens_copied' if step == 'design-tools' else 'key_copied')
    if step == 'design-tools':
        _set_secret('voc-design-integrations', {'unrelated_key': 'x'})
        field, run, held = 'clear_design_tools', tools._run, tools.TOKENS
    else:
        _remove_deployment_key()
        field, run, held = 'clear_default_exa_key', exa._run, {'api_key': exa.EXA_KEY}

    def fails(_ws: str) -> None:
        raise RuntimeError('an SSM fault on the delete')

    with pytest.raises(RuntimeError):
        run(script, dataclasses.replace(_delta(world.store), **{field: fails}))
    record = _record(world, step)
    assert (record['done'], record['cleared']) == (False, {step: _digest(script, world, held)})
