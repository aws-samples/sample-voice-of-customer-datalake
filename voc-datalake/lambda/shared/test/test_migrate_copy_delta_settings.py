"""3h-M3, the cut-over's delta for the one-record steps (docs/multi-workspace.md, the cut-over's step 2): in M3's delta
pass (``Store.delta``) the plugins' and the design tools' settings changed in the deployment since M2 are put again
over default's copy, only while that copy is still the migration's own (its keyed digest the one M2 recorded:
"whose item it is"); a copy anything else wrote, or settings the deployment no longer holds, stop the step by name,
default's kept. Each pass writes its own record, M2's left as it was. Against moto (KMS, SSM, Secrets Manager,
DynamoDB), through the store's real wiring."""
from __future__ import annotations

import dataclasses
import json
from typing import Any, Final

import pytest

from shared.test import test_migrate_copy_design_tools as tools
from shared.test import test_migrate_copy_plugins as plugins
from shared.test.migrate_scripts import migrate_copy_script, rows_by_key
from shared.test.test_migrate_copy_delta_radar_exa import done_record_fails

FREEZE: Final = '2026-12-08T09:00:00+00:00'
NEW_TOKEN: Final = 'example-token-4567'


@pytest.fixture(scope='module')
def script():
    yield from migrate_copy_script()


def _delta(store: Any) -> Any:
    return dataclasses.replace(store, delta=FREEZE)


def _set_secret(name: str, secret: dict[str, Any]) -> None:
    """The deployment's secret changed since M2 (moto's, the store's wiring reads it)."""
    import boto3

    boto3.client('secretsmanager', region_name='us-east-1').put_secret_value(SecretId=name,
                                                                          SecretString=json.dumps(secret))


# ── the plugins ──────────────────────────────────────────────────────────────

def _held(world, plugin: str) -> dict[str, Any]:
    """Default's credentials of ``plugin``, which the test expects to be there."""
    held = plugins._parameter(world, plugin)
    assert held is not None
    return held


@pytest.fixture
def copied(script):
    """M2's plugins step done; the deployment's secret then changed (a token rotated, a plugin's settings added)."""
    for world in plugins._deployment(script, plugins.SECRET):
        assert plugins._run(script, world.store)['outcome'] == 'plugins_migrated'
        yield world


def test_a_plugins_settings_changed_since_m2_are_put_again_over_the_migrations_copy(script, copied):
    _set_secret('voc-api-secrets', {**plugins.SECRET, 'github_issues_token': NEW_TOKEN})
    m2_record = rows_by_key(copied.workspaces)[f'WS#{copied.ws}', 'MIGRATION#plugins']

    report = plugins._run(script, _delta(copied.store))

    assert (report['status'], report['plugins']['recopied'], report['plugins']['already']) == ('ready', 1, 2)
    assert _held(copied, 'github_issues')['token'] == NEW_TOKEN
    rows = rows_by_key(copied.workspaces)
    assert rows[f'WS#{copied.ws}', 'MIGRATION#plugins'] == m2_record  # M2's record as it was
    assert rows[f'WS#{copied.ws}', f'MIGRATION#plugins#delta#{FREEZE}']['done'] is True


def test_settings_someone_else_wrote_in_default_stop_the_delta_and_are_kept(script, copied):
    """Default's copy no longer has M2's digest: not the migration's own, never overwritten."""
    copied.ssm.put_parameter(Name=f'/voc/ws/{copied.ws}/credentials/github_issues', Overwrite=True,
                             Value=json.dumps({'token': 'written-in-default', 'webhook_secret': 'x'}),
                             Type='SecureString')
    _set_secret('voc-api-secrets', {**plugins.SECRET, 'github_issues_token': NEW_TOKEN})

    report = plugins._run(script, _delta(copied.store))

    assert (report['status'], report.get('reason'), report.get('family')) == ('refused', 'plugin_differs',
                                                                             'github_issues')
    assert _held(copied, 'github_issues')['token'] == 'written-in-default'


def test_settings_the_deployment_no_longer_holds_stop_the_delta_and_are_kept(script, copied):
    secret = {key: value for key, value in plugins.SECRET.items() if not key.startswith('github_issues_')}
    _set_secret('voc-api-secrets', secret)

    report = plugins._run(script, _delta(copied.store))

    assert (report.get('reason'), report.get('family')) == ('plugin_settings_gone', 'github_issues')
    assert _held(copied, 'github_issues')['token'] == plugins.TOKEN


def test_settings_gone_stop_the_delta_before_another_plugins_change_is_put(script, copied):
    """The gone check comes before any write: a stop never leaves default half put again."""
    secret = {key: value for key, value in plugins.SECRET.items() if not key.startswith('github_issues_')}
    configs = '[{"id": "a2", "app_name": "Example two"}]'
    _set_secret('voc-api-secrets', {**secret, 'app_reviews_ios_configs': configs})

    report = plugins._run(script, _delta(copied.store))

    assert (report.get('reason'), report['plugins']['recopied']) == ('plugin_settings_gone', 0)
    assert plugins._config(copied, 'app_reviews_ios') == plugins.SECRET['app_reviews_ios_configs']


@pytest.mark.parametrize('token', [NEW_TOKEN, plugins.TOKEN], ids=['rotated', 'kept'])
def test_settings_holding_a_key_the_deployment_cleared_stop_as_gone_before_any_write(script, copied, token):
    """One key cleared (a webhook secret), the rest kept or rotated: the put would leave it, the delta deletes none, so
    the step stops by the plugin, before any write, default's kept."""
    secret = {key: value for key, value in plugins.SECRET.items() if key != 'github_issues_webhook_secret'}
    _set_secret('voc-api-secrets', {**secret, 'github_issues_token': token,
                                    'webscraper_configs': '[{"id": "s2", "url": "https://www.example.com/more"}]'})

    report = plugins._run(script, _delta(copied.store))

    assert (report.get('reason'), report.get('family'), report['plugins']['recopied']) == (
        'plugin_settings_gone', 'github_issues', 0)
    assert plugins._parameter(copied, 'github_issues') == {'token': plugins.TOKEN,
                                                           'webhook_secret': 'example-webhook-secret'}
    assert plugins._config(copied, 'webscraper') == plugins.SECRET['webscraper_configs']


LATER: Final = '2026-12-09T09:00:00+00:00'
GITHUB: Final = {'token': plugins.TOKEN, 'webhook_secret': 'example-webhook-secret'}


def _later(store: Any) -> Any:
    """A second freeze's delta (the first lifted before any mark)."""
    return dataclasses.replace(store, delta=LATER)


def _digest(script, world, values: dict[str, Any]) -> str:
    return script.copier.keyed_digest(world.store.migration_key(world.ws, False), script.copier.canonical(values))


def _rotated_again_later(script, world) -> None:
    """The token rotated once more, then a later freeze's delta: it puts the newest over the earlier pass's put."""
    _set_secret('voc-api-secrets', {**plugins.SECRET, 'github_issues_token': 'example-token-8901'})
    report = plugins._run(script, _later(world.store))
    assert (report['status'], report['plugins']['recopied']) == ('ready', 1)
    assert _held(world, 'github_issues')['token'] == 'example-token-8901'


def test_a_later_freezes_delta_puts_again_over_an_earlier_deltas_put(script, copied):
    _set_secret('voc-api-secrets', {**plugins.SECRET, 'github_issues_token': NEW_TOKEN})
    assert plugins._run(script, _delta(copied.store))['plugins']['recopied'] == 1
    _rotated_again_later(script, copied)


def test_a_put_of_a_pass_that_stopped_before_its_record_is_the_migrations_for_a_later_freeze(script, copied):
    """Each pass records what it will put before it puts it (``targets``), so a pass stopped after its puts (here, an
    enable failing) still owns them when the freeze is lifted and a later one runs."""
    _set_secret('voc-api-secrets', {**plugins.SECRET, 'github_issues_token': NEW_TOKEN})

    def fails(_ws: str, _plugin: str) -> str:
        raise RuntimeError('an enable failing after the puts')

    with pytest.raises(RuntimeError):
        plugins._run(script, dataclasses.replace(_delta(copied.store), enable_plugin=fails))
    assert _held(copied, 'github_issues')['token'] == NEW_TOKEN
    _rotated_again_later(script, copied)


def test_a_steps_records_are_its_own_and_its_passes_never_another_steps_sharing_the_prefix(script, copied):
    ws = copied.ws
    copied.workspaces.put_item(Item={'pk': f'WS#{ws}', 'sk': 'MIGRATION#plugins-other', 'digests': {'x': 'y'}})
    copied.workspaces.put_item(Item={'pk': f'WS#{ws}', 'sk': f'MIGRATION#plugins#delta#{FREEZE}', 'done': True})

    found = sorted(row['sk'] for row in script.step_records(copied.workspaces, ws, 'MIGRATION#plugins'))

    assert found == ['MIGRATION#plugins', f'MIGRATION#plugins#delta#{FREEZE}']


def test_a_put_again_records_the_new_settings_digest_and_never_a_value(script, copied):
    _set_secret('voc-api-secrets', {**plugins.SECRET, 'github_issues_token': NEW_TOKEN})

    report = plugins._run(script, _delta(copied.store))

    row = rows_by_key(copied.workspaces)[f'WS#{copied.ws}', f'MIGRATION#plugins#delta#{FREEZE}']
    assert (row['done'], row['digests']['github_issues']) == (True, _digest(script, copied,
                                                                             {**GITHUB, 'token': NEW_TOKEN}))
    assert NEW_TOKEN not in json.dumps([report, list(rows_by_key(copied.workspaces).values())], default=repr)


@pytest.fixture
def without_github(script):
    """M2 ran before the deployment held any GitHub settings."""
    secret = {key: value for key, value in plugins.SECRET.items() if not key.startswith('github_issues_')}
    for world in plugins._deployment(script, secret):
        assert plugins._run(script, world.store)['outcome'] == 'plugins_migrated'
        yield world


def test_settings_a_delta_first_copied_and_the_deployment_then_cleared_stop_a_later_delta(script, without_github):
    _set_secret('voc-api-secrets', plugins.SECRET)
    assert plugins._run(script, _delta(without_github.store))['plugins']['copied'] == 1
    _set_secret('voc-api-secrets', {key: value for key, value in plugins.SECRET.items()
                                    if not key.startswith('github_issues_')})

    report = plugins._run(script, _later(without_github.store))

    assert (report.get('reason'), report.get('family')) == ('plugin_settings_gone', 'github_issues')
    assert plugins._parameter(without_github, 'github_issues') == GITHUB


def test_settings_gone_from_default_too_stop_nothing(script, copied):
    """The operator's way out of ``plugin_settings_gone``: default's copy removed, the delta has nothing to do."""
    _set_secret('voc-api-secrets', {key: value for key, value in plugins.SECRET.items()
                                    if not key.startswith('github_issues_')})
    copied.ssm.delete_parameter(Name=f'/voc/ws/{copied.ws}/credentials/github_issues')

    assert plugins._run(script, _delta(copied.store))['status'] == 'ready'


IOS_KEY: Final = 'example-key-id-1'


@pytest.fixture
def ios_copied(script):
    """M2 copied a plugin holding a list and a credential (both written by ``WorkspaceStore.write``, list first)."""
    for world in plugins._deployment(script, {**plugins.SECRET, 'app_reviews_ios_key_id': IOS_KEY}):
        assert plugins._run(script, world.store)['outcome'] == 'plugins_migrated'
        yield world


IOS_CONFIGS: Final = '[{"id": "a2", "app_name": "Example two"}]'
IOS_CHANGED: Final = {**plugins.SECRET, 'app_reviews_ios_key_id': 'example-key-id-2',
                      'app_reviews_ios_configs': IOS_CONFIGS}


def _cut_short_pass(script, world) -> None:
    """The deployment changed app_reviews_ios's list and credential; a pass's put again of it is cut short after the
    list (``WorkspaceStore.write``'s order), its record left ``done: false``."""
    _set_secret('voc-api-secrets', IOS_CHANGED)
    save = world.store.save_plugin_values

    def cut_short(ws: str, plugin: str, values: dict[str, Any]) -> None:
        save(ws, plugin, {**values, 'key_id': IOS_KEY})  # the list saved, the credentials not
        raise RuntimeError('an SSM fault after the list')

    with pytest.raises(RuntimeError):
        plugins._run(script, dataclasses.replace(_delta(world.store), save_plugin_values=cut_short))


def test_a_put_again_cut_short_between_the_list_and_the_credentials_is_finished_by_the_rerun(script, ios_copied):
    _cut_short_pass(script, ios_copied)
    report = plugins._run(script, _delta(ios_copied.store))

    assert (report['status'], report['plugins']['recopied']) == ('ready', 1)
    assert (_held(ios_copied, 'app_reviews_ios')['key_id'], plugins._config(
        ios_copied, 'app_reviews_ios')) == ('example-key-id-2', IOS_CONFIGS)


@pytest.mark.parametrize('changed_again', [False, True], ids=['unchanged', 'changed-again'])
def test_a_put_again_cut_short_in_one_freeze_is_finished_by_a_later_freezes_delta(script, ios_copied, changed_again):
    """The cut-over stopped and the freeze lifted before any mark: every pass's record knows the cut short's keys."""
    _cut_short_pass(script, ios_copied)
    secret = IOS_CHANGED
    if changed_again:  # the list too: the cut short's list is then known only by what the pass put (key_targets)
        secret = {**secret, 'app_reviews_ios_key_id': 'example-key-id-3',
                  'app_reviews_ios_configs': '[{"id": "a3", "app_name": "Example three"}]'}
        _set_secret('voc-api-secrets', secret)

    report = plugins._run(script, _later(ios_copied.store))

    assert (report['status'], report['plugins']['recopied']) == ('ready', 1)
    assert _held(ios_copied, 'app_reviews_ios')['key_id'] == secret['app_reviews_ios_key_id']
    assert plugins._config(ios_copied, 'app_reviews_ios') == secret['app_reviews_ios_configs']


def test_a_plugin_default_holds_nothing_of_is_copied_whatever_a_pass_recorded(script, ios_copied):
    """Nothing there is never a cut short: counted ``copied``, as in M2."""
    _cut_short_pass(script, ios_copied)
    ios_copied.ssm.delete_parameter(Name=f'/voc/ws/{ios_copied.ws}/credentials/app_reviews_ios')
    ios_copied.aggregates.delete_item(Key={'pk': f'WS#{ios_copied.ws}#PLUGIN_CONFIG', 'sk': 'app_reviews_ios'})

    report = plugins._run(script, _later(ios_copied.store))

    assert (report['plugins']['copied'], report['plugins']['recopied']) == (1, 0)


def _ios_and_github(configs: str, token: str) -> None:
    """The deployment's secret with app_reviews_ios's ``configs`` (and its key) and github_issues' ``token``."""
    _set_secret('voc-api-secrets', {**plugins.SECRET, 'app_reviews_ios_key_id': IOS_KEY,
                                    'app_reviews_ios_configs': configs, 'github_issues_token': token})


def _delta_stopping_at_the_enable(script, world) -> None:
    """A delta run whose puts go through and whose first enable fails: its record left ``done: false``."""
    def enable_fails(_ws: str, _plugin: str) -> str:
        raise RuntimeError('an enable failing after the puts')

    with pytest.raises(RuntimeError):
        plugins._run(script, dataclasses.replace(_delta(world.store), enable_plugin=enable_fails))


def _later_takes_the_newest_list(script, world, token: str) -> None:
    """The list changed once more, then a later freeze: app_reviews_ios put again over the earlier pass's put."""
    newest = '[{"id": "a3", "app_name": "Example three"}]'
    _ios_and_github(newest, token)
    report = plugins._run(script, _later(world.store))
    assert (report['status'], report['plugins']['recopied']) == ('ready', 1)
    assert plugins._config(world, 'app_reviews_ios') == newest


def test_a_finished_pass_rerun_keeps_what_it_put_for_a_later_freeze(script, ios_copied):
    """A pass done (two plugins put again), then the same freeze's rerun after one changed again stops before its
    record is done: its pending row still names the other's put, so a later freeze takes it for the migration's."""
    _ios_and_github(IOS_CONFIGS, NEW_TOKEN)
    assert plugins._run(script, _delta(ios_copied.store))['plugins']['recopied'] == 2
    _ios_and_github(IOS_CONFIGS, 'example-token-8901')
    _delta_stopping_at_the_enable(script, ios_copied)
    _later_takes_the_newest_list(script, ios_copied, 'example-token-8901')


def test_a_passs_second_attempt_keeps_what_its_first_recorded_putting(script, ios_copied):
    """The first attempt puts one plugin and fails on the next; the second puts that one and stops before its record
    is done; a later freeze still knows the first attempt's put as the migration's."""
    _ios_and_github(IOS_CONFIGS, NEW_TOKEN)
    save = ios_copied.store.save_plugin_values

    def github_fails(ws: str, plugin: str, values: dict[str, Any]) -> None:
        if plugin == 'github_issues':
            raise RuntimeError('an SSM fault on the second plugin')
        save(ws, plugin, values)

    with pytest.raises(RuntimeError):
        plugins._run(script, dataclasses.replace(_delta(ios_copied.store), save_plugin_values=github_fails))
    _delta_stopping_at_the_enable(script, ios_copied)
    _later_takes_the_newest_list(script, ios_copied, NEW_TOKEN)


def _rerun_failing_over_a_first_attempts_put(script, world) -> None:
    """7.487.00's carry review's sequence for a plugin: the first attempt puts app_reviews_ios's list and stops at the
    enable; the deployment's list changes again, and the same freeze's rerun writes its pending row naming the new list,
    then fails to put it. Default holds the first attempt's list."""
    _ios_and_github(IOS_CONFIGS, NEW_TOKEN)
    _delta_stopping_at_the_enable(script, world)
    first = plugins._config(world, 'app_reviews_ios')
    _ios_and_github('[{"id": "a9", "app_name": "Example nine"}]', NEW_TOKEN)
    save = world.store.save_plugin_values

    def ios_fails(ws: str, plugin: str, values: dict[str, Any]) -> None:
        if plugin == 'app_reviews_ios':
            raise RuntimeError('an SSM fault on the put again')
        save(ws, plugin, values)

    with pytest.raises(RuntimeError):
        plugins._run(script, dataclasses.replace(_delta(world.store), save_plugin_values=ios_fails))
    assert plugins._config(world, 'app_reviews_ios') == first


def test_a_rerun_whose_plan_replaces_a_plugins_put_keeps_the_first_attempts_put(script, ios_copied):
    """The first attempt's list is the migration's for a later freeze, which puts over it."""
    _rerun_failing_over_a_first_attempts_put(script, ios_copied)
    _later_takes_the_newest_list(script, ios_copied, NEW_TOKEN)


@pytest.mark.parametrize('dropped', ['plugin', 'key'])
def test_a_first_attempts_put_the_deployment_then_dropped_stops_as_gone_never_as_another_writers(script, ios_copied,
                                                                                                 dropped):
    """The rerun's row still names the first attempt's settings whole (``put_before``), so once the deployment drops the
    plugin, or one key of its settings (its credential, the list as the first attempt put it), a later freeze stops
    ``plugin_settings_gone`` and keeps them, never ``plugin_differs`` (another writer's)."""
    _rerun_failing_over_a_first_attempts_put(script, ios_copied)
    held, listed = _held(ios_copied, 'app_reviews_ios'), plugins._config(ios_copied, 'app_reviews_ios')
    secret = {key: value for key, value in plugins.SECRET.items() if not key.startswith('app_reviews_ios_')}
    if dropped == 'key':  # the list as the first attempt put it, its credential dropped
        secret['app_reviews_ios_configs'] = IOS_CONFIGS
    _set_secret('voc-api-secrets', secret)

    report = plugins._run(script, _later(ios_copied.store))

    assert (report.get('reason'), report.get('family')) == ('plugin_settings_gone', 'app_reviews_ios')
    assert (_held(ios_copied, 'app_reviews_ios'), plugins._config(ios_copied, 'app_reviews_ios')) == (held, listed)


def test_a_recorded_name_that_is_no_plugin_id_stops_the_delta_by_name(script, copied):
    key = {'pk': f'WS#{copied.ws}', 'sk': 'MIGRATION#plugins'}
    m2 = copied.workspaces.get_item(Key=key)['Item']
    copied.workspaces.put_item(Item={**m2, 'digests': {**m2['digests'], '../other': 'x'}})

    report = plugins._run(script, _delta(copied.store))

    assert (report.get('reason'), report.get('family')) == ('plugin_differs', 'plugins')
    assert '../other' not in json.dumps(report, default=repr)  # the stray name never echoed


def test_m2_judges_every_plugin_before_its_first_write(script, without_github):
    """A plugin sorted before the one that differs is not written: the stop writes nothing."""
    without_github.ssm.put_parameter(Name=f'/voc/ws/{without_github.ws}/credentials/github_issues',
                                     Value=json.dumps({'token': 'written-in-default'}), Type='SecureString')
    configs = '[{"id": "a2", "app_name": "Example two"}]'
    without_github.aggregates.delete_item(Key={'pk': f'WS#{without_github.ws}#PLUGIN_CONFIG', 'sk': 'app_reviews_ios'})
    _set_secret('voc-api-secrets', {**plugins.SECRET, 'app_reviews_ios_configs': configs})

    report = plugins._run(script, without_github.store)

    assert (report.get('reason'), report.get('family')) == ('plugin_differs', 'github_issues')
    assert plugins._config(without_github, 'app_reviews_ios') is None


def test_a_cut_short_put_another_writer_changed_since_stops_and_is_kept(script, ios_copied):
    """Only a key holding the deployment's value or the one the pass recorded it held is the pass's own."""
    _cut_short_pass(script, ios_copied)
    ios_copied.store.save_plugin_values(ios_copied.ws, 'app_reviews_ios',
                                        {'configs': IOS_CONFIGS, 'key_id': 'written-in-default'})

    report = plugins._run(script, _delta(ios_copied.store))

    assert (report.get('reason'), report.get('family')) == ('plugin_differs', 'app_reviews_ios')
    assert _held(ios_copied, 'app_reviews_ios')['key_id'] == 'written-in-default'


def test_settings_gone_from_the_deployment_that_another_writer_holds_in_default_stop_as_differs(script, copied):
    copied.ssm.put_parameter(Name=f'/voc/ws/{copied.ws}/credentials/github_issues', Overwrite=True,
                             Value=json.dumps({'token': 'written-in-default'}), Type='SecureString')
    _set_secret('voc-api-secrets', {key: value for key, value in plugins.SECRET.items()
                                    if not key.startswith('github_issues_')})

    report = plugins._run(script, _delta(copied.store))

    assert (report.get('reason'), report.get('family')) == ('plugin_differs', 'github_issues')


@pytest.mark.parametrize(('secret', 'expected'), [
    ({**plugins.SECRET, 'github_issues_token': NEW_TOKEN},
     ('ready', None, {'settings': 3, 'already': 2, 'would_copy': 0, 'would_recopy': 1})),
    ({key: value for key, value in plugins.SECRET.items() if not key.startswith('github_issues_')},
     ('refused', 'plugin_settings_gone', None)),
    (plugins.SECRET, ('ready', None, {'settings': 3, 'already': 3, 'would_copy': 0, 'would_recopy': 0})),
], ids=['changed', 'gone', 'unchanged'])
def test_the_plugins_delta_dry_run_judges_as_its_apply_and_writes_nothing(script, copied, secret, expected):
    _set_secret('voc-api-secrets', secret)
    rows = rows_by_key(copied.workspaces)

    report = plugins._run(script, _delta(copied.store), apply=False)

    assert (report['status'], report.get('reason'), report.get('plugins') if report['status'] == 'ready' else None
            ) == expected
    assert (plugins._parameter(copied, 'github_issues'), rows_by_key(copied.workspaces)) == (GITHUB, rows)


def test_the_plugins_delta_dry_run_names_settings_another_writer_put(script, copied):
    copied.ssm.put_parameter(Name=f'/voc/ws/{copied.ws}/credentials/github_issues', Overwrite=True,
                             Value=json.dumps({'token': 'written-in-default'}), Type='SecureString')
    report = plugins._run(script, _delta(copied.store), apply=False)
    assert (report['status'], report.get('reason'), report.get('family')) == ('refused', 'plugin_differs',
                                                                             'github_issues')


def test_unchanged_settings_are_already_in_the_delta(script, copied):
    report = plugins._run(script, _delta(copied.store))
    assert (report['status'], report['plugins']['recopied'], report['plugins']['already']) == ('ready', 0, 3)


def test_m2s_rerun_never_puts_a_changed_setting_again(script, copied):
    """Outside the delta the step is M2's: default's copy unlike the deployment's is never overwritten."""
    _set_secret('voc-api-secrets', {**plugins.SECRET, 'github_issues_token': NEW_TOKEN})
    report = plugins._run(script, copied.store)
    assert (report.get('reason'), report.get('family')) == ('plugin_differs', 'github_issues')
    assert _held(copied, 'github_issues')['token'] == plugins.TOKEN


# ── the design tools ─────────────────────────────────────────────────────────

@pytest.fixture
def tokens_copied(script):
    for world in tools._world(script, dict(tools.TOKENS)):
        assert tools._run(script, world.store)['outcome'] == 'design_tools_copied'
        yield world


def test_design_tokens_changed_since_m2_are_put_again(script, tokens_copied):
    new = {**tools.TOKENS, 'figma_token': 'example-figma-token-4567'}
    _set_secret('voc-design-integrations', new)

    report = tools._run(script, _delta(tokens_copied.store))

    assert (report['status'], report['copied']) == ('ready', True)
    assert tools._tokens(tokens_copied) == new
    rows = rows_by_key(tokens_copied.workspaces)
    assert (f'WS#{tokens_copied.ws}', f'MIGRATION#design-tools#delta#{FREEZE}') in rows


def test_design_tokens_someone_else_wrote_stop_the_delta_and_are_kept(script, tokens_copied):
    _set_secret('voc-design-integrations', {**tools.TOKENS, 'figma_token': 'x-4567'})
    tokens_copied.ssm.put_parameter(Name=f'/voc/ws/{tokens_copied.ws}/credentials/_design_tools', Overwrite=True,
                                    Value=json.dumps({'figma_token': 'written-in-default'}), Type='SecureString')

    report = tools._run(script, _delta(tokens_copied.store))

    assert (report['status'], report.get('reason')) == ('refused', 'design_tools_differs')
    assert tools._tokens(tokens_copied) == {'figma_token': 'written-in-default'}


def test_design_tokens_the_deployment_no_longer_holds_stop_the_delta_and_are_kept(script, tokens_copied):
    _set_secret('voc-design-integrations', {'unrelated_key': 'x'})

    report = tools._run(script, _delta(tokens_copied.store))

    assert (report['status'], report.get('reason')) == ('refused', 'design_tools_gone')
    assert tools._tokens(tokens_copied) == tools.TOKENS


def test_a_token_the_deployment_cleared_while_another_rotated_stops_and_is_kept(script, tokens_copied):
    """One put writes the tokens whole: the cleared one would go, and the delta deletes none."""
    assert set(tools.TOKENS) == {'figma_token', 'github_token'}
    _set_secret('voc-design-integrations', {'figma_token': 'example-figma-token-4567'})

    for apply in (False, True):
        report = tools._run(script, _delta(tokens_copied.store), apply=apply)
        assert (report['status'], report.get('reason')) == ('refused', 'design_tools_gone')
    assert tools._tokens(tokens_copied) == tools.TOKENS


NEWEST_TOKENS: Final = {**tools.TOKENS, 'figma_token': 'example-figma-token-8901'}


def _tokens_rotated_again_later(script, world) -> None:
    """A token rotated once more, then a later freeze's delta: it puts the newest over the earlier pass's put."""
    _set_secret('voc-design-integrations', NEWEST_TOKENS)
    report = tools._run(script, _later(world.store))
    assert (report['status'], report['copied'], tools._tokens(world)) == ('ready', True, NEWEST_TOKENS)


def test_a_later_freezes_delta_puts_tokens_again_over_an_earlier_deltas_put(script, tokens_copied):
    _set_secret('voc-design-integrations', {**tools.TOKENS, 'figma_token': 'example-figma-token-4567'})
    assert tools._run(script, _delta(tokens_copied.store))['copied'] is True
    _tokens_rotated_again_later(script, tokens_copied)
    newest = NEWEST_TOKENS
    row = rows_by_key(tokens_copied.workspaces)[f'WS#{tokens_copied.ws}', f'MIGRATION#design-tools#delta#{LATER}']
    assert (row['done'], row['digest']) == (True, _digest(script, tokens_copied, newest))


def test_a_finished_pass_rerun_whose_put_fails_keeps_its_earlier_tokens_known(script, tokens_copied):
    """A pass done putting tokens A; the same freeze's rerun for tokens B writes its pending row, then its put fails:
    default still holds A, which the row still names, so a later freeze puts its tokens over A."""
    first = {**tools.TOKENS, 'figma_token': 'example-figma-token-4567'}
    _set_secret('voc-design-integrations', first)
    assert tools._run(script, _delta(tokens_copied.store))['copied'] is True
    _rerun_whose_put_fails(script, tokens_copied, 'example-figma-token-6789')
    assert tools._tokens(tokens_copied) == first

    _tokens_rotated_again_later(script, tokens_copied)


def test_tokens_a_pass_put_before_it_stopped_are_the_migrations_for_a_later_freeze(script, tokens_copied):
    _set_secret('voc-design-integrations', {**tools.TOKENS, 'figma_token': 'example-figma-token-4567'})
    with pytest.raises(RuntimeError):
        tools._run(script, _stops_at_the_record(tokens_copied))
    _tokens_rotated_again_later(script, tokens_copied)


def test_a_rerun_of_an_unfinished_pass_keeps_the_tokens_its_first_attempt_put(script, tokens_copied):
    """7.487.00's carry review: the first attempt puts tokens A and stops before its done record; the same freeze's
    rerun for tokens B writes its pending row, then its put fails. Default holds A, which the row still names
    (``put_before``), so a later freeze puts its tokens over A, never taking A for another writer's."""
    first = {**tools.TOKENS, 'figma_token': 'example-figma-token-4567'}
    _set_secret('voc-design-integrations', first)
    with pytest.raises(RuntimeError):
        tools._run(script, _stops_at_the_record(tokens_copied))
    _rerun_whose_put_fails(script, tokens_copied, 'example-figma-token-6789')
    assert tools._tokens(tokens_copied) == first
    row = rows_by_key(tokens_copied.workspaces)[f'WS#{tokens_copied.ws}', f'MIGRATION#design-tools#delta#{FREEZE}']
    assert _digest(script, tokens_copied, first) in row['put_before']['design-tools']

    _tokens_rotated_again_later(script, tokens_copied)


def _stops_at_the_record(world) -> Any:
    """The delta pass's store with its done record's write failing (each pending write goes through)."""
    return done_record_fails(_delta(world.store))


def _rerun_whose_put_fails(script, world, figma_token: str) -> None:
    """The deployment's figma token changed to ``figma_token``; the same freeze's rerun writes its pending row, then its
    put of the tokens fails."""
    _set_secret('voc-design-integrations', {**tools.TOKENS, 'figma_token': figma_token})

    def put_fails(_ws: str, _tokens: Any) -> None:
        raise RuntimeError('an SSM fault on the put')

    with pytest.raises(RuntimeError):
        tools._run(script, dataclasses.replace(_delta(world.store), save_design_tools=put_fails))


def test_three_attempts_of_a_pass_keep_the_first_attempts_tokens_known(script, tokens_copied):
    """A puts and stops; B's put fails; C's put fails: default still holds A, which the third pending row still names
    (the second's ``put_before`` carried), so a later freeze puts over A."""
    first = {**tools.TOKENS, 'figma_token': 'example-figma-token-4567'}
    _set_secret('voc-design-integrations', first)
    with pytest.raises(RuntimeError):
        tools._run(script, _stops_at_the_record(tokens_copied))
    for token in ('example-figma-token-6789', 'example-figma-token-7890'):
        _rerun_whose_put_fails(script, tokens_copied, token)
    assert tools._tokens(tokens_copied) == first

    _tokens_rotated_again_later(script, tokens_copied)


def test_a_finished_pass_rerun_that_puts_and_then_fails_its_record_keeps_both_puts_known(script, tokens_copied):
    """A done (its record's ``digest``); the same freeze's rerun puts B and fails its done record; then a third attempt
    for C fails its put: default holds B, named by the second's targets carried into the third's ``put_before``, beside
    A from the done record's ``digest``."""
    _set_secret('voc-design-integrations', {**tools.TOKENS, 'figma_token': 'example-figma-token-4567'})
    assert tools._run(script, _delta(tokens_copied.store))['copied'] is True
    second = {**tools.TOKENS, 'figma_token': 'example-figma-token-6789'}
    _set_secret('voc-design-integrations', second)
    with pytest.raises(RuntimeError):
        tools._run(script, _stops_at_the_record(tokens_copied))
    _rerun_whose_put_fails(script, tokens_copied, 'example-figma-token-7890')
    assert tools._tokens(tokens_copied) == second
    row = rows_by_key(tokens_copied.workspaces)[f'WS#{tokens_copied.ws}', f'MIGRATION#design-tools#delta#{FREEZE}']
    assert {_digest(script, tokens_copied, {**tools.TOKENS, 'figma_token': 'example-figma-token-4567'}),
            _digest(script, tokens_copied, second)} <= set(row['put_before']['design-tools'])

    _tokens_rotated_again_later(script, tokens_copied)


def test_without_the_migrations_key_default_tokens_are_nobodys_and_stop_by_name(script, tokens_copied):
    """The key row gone (restored wrongly): no digest can be the migration's, so the dry run names the stop."""
    tokens_copied.workspaces.delete_item(Key={'pk': f'WS#{tokens_copied.ws}', 'sk': script.MIGRATION_KEY_SK})
    _set_secret('voc-design-integrations', {**tools.TOKENS, 'figma_token': 'example-figma-token-4567'})

    report = tools._run(script, _delta(tokens_copied.store), apply=False)

    assert (report['status'], report.get('reason')) == ('refused', 'design_tools_differs')


def test_no_tokens_in_the_deployment_nor_in_default_is_nothing_to_do_in_the_delta(script):
    for world in tools._world(script, {}):
        assert tools._run(script, world.store)['outcome'] == 'design_tools_copied'
        for apply in (False, True):
            report = tools._run(script, _delta(world.store), apply=apply)
            assert (report['status'], report.get('would_write', False), report.get('copied', False)) == (
                'ready', False, False)
        assert tools._tokens(world) is None


@pytest.mark.parametrize('apply', [True, False])
def test_m2s_rerun_never_puts_changed_tokens_again(script, tokens_copied, apply):
    """Outside the delta the step is M2's, M2's record notwithstanding: default's tokens unlike the deployment's stop."""
    _set_secret('voc-design-integrations', {**tools.TOKENS, 'figma_token': 'example-figma-token-4567'})
    report = tools._run(script, tokens_copied.store, apply=apply)
    assert (report['status'], report.get('reason'), tools._tokens(tokens_copied)) == (
        'refused', 'design_tools_differs', tools.TOKENS)


@pytest.mark.parametrize(('secret', 'expected'), [
    ({**tools.TOKENS, 'figma_token': 'example-figma-token-4567'}, ('ready', None, True)),
    ({'unrelated_key': 'x'}, ('refused', 'design_tools_gone', None)),
    (dict(tools.TOKENS), ('ready', None, False)),
])
def test_the_deltas_dry_run_judges_the_tokens_as_its_apply_and_writes_nothing(script, tokens_copied, secret, expected):
    _set_secret('voc-design-integrations', secret)
    rows = rows_by_key(tokens_copied.workspaces)

    report = tools._run(script, _delta(tokens_copied.store), apply=False)

    assert (report['status'], report.get('reason'), report.get('would_write')) == expected
    assert (tools._tokens(tokens_copied), rows_by_key(tokens_copied.workspaces)) == (tools.TOKENS, rows)
