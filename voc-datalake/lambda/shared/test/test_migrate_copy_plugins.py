"""``scripts/workspaces/migrate_copy.py plugins``: 3h-M2, plugins, credentials and watermarks part 2, the plugins step
(docs/multi-workspace.md, the row families' "Plugins, credentials and watermarks"), against moto (DynamoDB, KMS, SSM
and Secrets Manager), through the script's own boto3 wiring (``store_for``; the workspaces function's configuration
answered by a stand-in that checks the name the step asks for).

The shared secret's ``<plugin>_<key>`` values of each plugin of the deployment's ceiling (the workspaces API's
``ENABLED_SOURCES``, its deployment-only plugins left out) go to default's own places: the credentials to one SSM
SecureString per plugin (``/voc/ws/{d}/credentials/{plugin}``), the ``configs`` list to ``WS#{d}#PLUGIN_CONFIG`` /
``{plugin}``; an empty value (CDK seeds every plugin's keys as ``""``) is no setting. Every plugin of the ceiling is
enabled in default (``PLUGIN#{plugin}`` / ``WS#{d}``, its audit row first), as a new workspace starts. Nothing is
printed: the report counts, the record keeps keyed digests."""
from __future__ import annotations

import json
from dataclasses import replace
from types import SimpleNamespace
from typing import Any

import boto3
import pytest

from shared.exceptions import NotFoundError
from shared.test.migrate_scripts import OPERATOR_ARN, copy_deployment, migrate_copy_script
from shared.workspace_plugin_settings import MIGRATION_PLUGIN_ALREADY, enable_migration_plugin

HOLDER = 'migration-m2-plg123'
REGION = 'us-east-1'
TOKEN = 'example-token-0123'
FUNCTION = 'voc-workspaces-api-111122223333-us-east-1'
#: The deployment's ceiling: s3_import is deployment-only, never a workspace's; synthetic_reviews is not in it.
CEILING = ['webscraper', 'github_issues', 'app_reviews_ios', 's3_import', 'web_reviews']
SECRET = {
    'webscraper_configs': '[{"id": "s1", "url": "https://www.example.com/reviews"}]',
    'github_issues_token': TOKEN,
    'github_issues_webhook_secret': 'example-webhook-secret',
    'app_reviews_ios_configs': '[{"id": "a1", "app_name": "Example"}]',
    'app_reviews_ios_key_id': '',  # seeded by CDK, never set: no setting
    'web_reviews_api_key': '',  # seeded, never set: web_reviews has no setting at all
    'synthetic_reviews_seed': 'example-seed',  # outside the ceiling: never copied
    's3_import_bucket_hint': 'never-a-workspaces',  # a deployment-only plugin's: never copied
    'exa_api_key': 'example-exa',  # no plugin's: the deployment's own
}
ON = ['app_reviews_ios', 'github_issues', 'web_reviews', 'webscraper']


def _lambda_client(ceiling: list[str]) -> SimpleNamespace:
    def configuration(FunctionName: str) -> dict[str, Any]:
        assert FunctionName == FUNCTION
        return {'Environment': {'Variables': {'ENABLED_SOURCES': json.dumps(ceiling)}}}
    return SimpleNamespace(get_function_configuration=configuration)


def _wired(script, found, secret: dict[str, Any], ceiling: list[str]) -> SimpleNamespace:
    """The script's store over the moto tables ``copy_deployment`` made, with the stacks' secret, key and function."""
    kms, ssm = boto3.client('kms', region_name=REGION), boto3.client('ssm', region_name=REGION)
    secrets = boto3.client('secretsmanager', region_name=REGION)
    cmk = kms.create_key()['KeyMetadata']['KeyId']
    arn = secrets.create_secret(Name='voc-api-secrets', SecretString=json.dumps(secret))['ARN']
    resources = [{'ResourceType': 'AWS::KMS::Key', 'LogicalResourceId': 'VocKmsKey1A2B3C4D', 'PhysicalResourceId': cmk},
                 {'ResourceType': 'AWS::SecretsManager::Secret', 'LogicalResourceId': 'VocApiSecrets5E6F7A8B',
                  'PhysicalResourceId': arn},
                 {'ResourceType': 'AWS::Lambda::Function', 'LogicalResourceId': 'WorkspacesApi9C0D1E2F',
                  'PhysicalResourceId': FUNCTION}]
    deployment = script.m1.Deployment(resources=resources, tables={'workspaces': 'voc-workspaces'},
                                      family_tables={'voc-aggregates': 'voc-aggregates', 'voc-feedback': 'voc-feedback'})
    clients: dict[str, Any] = {'kms': kms, 'ssm': ssm, 'secretsmanager': secrets, 'lambda': _lambda_client(ceiling),
                               'sts': SimpleNamespace(get_caller_identity=lambda: {'Arn': OPERATOR_ARN})}
    dynamodb = boto3.resource('dynamodb', region_name=REGION)
    aws = SimpleNamespace(resource=lambda _name: dynamodb, client=clients.__getitem__)
    return SimpleNamespace(store=script.store_for(aws, deployment), ws=found.ws, workspaces=found.workspaces,
                           aggregates=found.aggregates, ssm=ssm)


@pytest.fixture(scope='module')
def script():
    yield from migrate_copy_script()


def _deployment(script, secret: dict[str, Any]):
    for found in copy_deployment(script, ()):
        yield _wired(script, found, secret, CEILING)


@pytest.fixture
def deployment(script):
    yield from _deployment(script, SECRET)


def _run(script, store, *, apply: bool = True) -> dict[str, Any]:
    return script.STEP_RUNS['plugins'](store, lambda: {'status': 'ready', 'checks': []}, apply=apply, holder=HOLDER,
                                       now=script.m1.utc_now)


def _parameter(deployment, plugin: str) -> dict[str, Any] | None:
    try:
        raw = deployment.ssm.get_parameter(Name=f'/voc/ws/{deployment.ws}/credentials/{plugin}', WithDecryption=True)
    except deployment.ssm.exceptions.ParameterNotFound:
        return None
    return json.loads(raw['Parameter']['Value'])


def _config(deployment, plugin: str) -> str | None:
    row = deployment.aggregates.get_item(Key={'pk': f'WS#{deployment.ws}#PLUGIN_CONFIG', 'sk': plugin}).get('Item')
    return None if row is None else row['configs']


def _enabled(deployment, plugin: str) -> bool:
    key = {'pk': f'PLUGIN#{plugin}', 'sk': f'WS#{deployment.ws}'}
    return 'Item' in deployment.workspaces.get_item(Key=key)


def test_a_dry_run_counts_the_settings_and_the_ceiling_and_writes_nothing(script, deployment):
    report = _run(script, deployment.store, apply=False)

    assert (report['outcome'], report['plugins'], report['enabled']) == (
        'would_migrate_plugins', {'settings': 3}, ON)
    assert (_parameter(deployment, 'github_issues'), _config(deployment, 'webscraper')) == (None, None)


def test_a_plugins_credentials_go_to_its_parameter_in_default(script, deployment):
    _run(script, deployment.store)

    assert _parameter(deployment, 'github_issues') == {'token': TOKEN, 'webhook_secret': 'example-webhook-secret'}


def test_a_plugins_config_list_goes_to_defaults_config_row(script, deployment):
    _run(script, deployment.store)

    assert _config(deployment, 'webscraper') == SECRET['webscraper_configs']


def test_a_seeded_empty_value_is_no_setting(script, deployment):
    """CDK seeds every plugin's declared keys as ``""``: app_reviews_ios keeps its list and gets no parameter."""
    _run(script, deployment.store)

    assert (_config(deployment, 'app_reviews_ios'), _parameter(deployment, 'app_reviews_ios')) == (
        SECRET['app_reviews_ios_configs'], None)


def test_every_plugin_of_the_ceiling_is_enabled_in_default(script, deployment):
    _run(script, deployment.store)

    assert [plugin for plugin in ON if _enabled(deployment, plugin)] == ON


def test_a_plugin_outside_the_ceiling_is_never_copied_nor_enabled(script, deployment):
    _run(script, deployment.store)

    assert (_parameter(deployment, 'synthetic_reviews'), _enabled(deployment, 'synthetic_reviews')) == (None, False)


def test_a_deployment_only_plugin_is_never_copied_nor_enabled(script, deployment):
    _run(script, deployment.store)

    assert (_parameter(deployment, 's3_import'), _enabled(deployment, 's3_import')) == (None, False)


def test_only_settings_that_are_set_become_parameters(script, deployment):
    _run(script, deployment.store)
    names = [p['Name'] for p in deployment.ssm.get_parameters_by_path(Path=f'/voc/ws/{deployment.ws}',
                                                                      Recursive=True)['Parameters']]

    assert names == [f'/voc/ws/{deployment.ws}/credentials/github_issues']


def test_each_enable_records_its_audit_row_as_the_migration(script, deployment):
    _run(script, deployment.store)
    rows = deployment.workspaces.query(KeyConditionExpression='pk = :pk',
                                       ExpressionAttributeValues={':pk': f'AUDIT#WS#{deployment.ws}'})['Items']
    enabled = [row for row in rows if row.get('kind') == 'plugin_enabled']

    assert (sorted(row['plugin'] for row in enabled), {row.get('via') for row in enabled}) == (ON, {'migration'})


def test_the_report_counts_and_prints_no_value(script, deployment):
    report = _run(script, deployment.store)

    assert (report['outcome'], report['plugins']) == (
        'plugins_migrated', {'copied': 3, 'already': 0, 'enabled': 4, 'enabled_already': 0})
    assert TOKEN not in json.dumps(report, default=str)


def test_the_runs_record_keeps_the_counts_and_the_plugins_enabled(script, deployment):
    _run(script, deployment.store)
    (record,) = deployment.aggregates.query(KeyConditionExpression='pk = :pk',
                                            ExpressionAttributeValues={':pk': 'MIGRATION#runs'})['Items']

    assert (record['step'], record['enabled'], int(record['plugins']['enabled'])) == ('plugins', ON, 4)


def test_each_plugins_settings_are_recorded_by_keyed_digest_only(script, deployment):
    _run(script, deployment.store)
    record = deployment.workspaces.get_item(Key={'pk': f'WS#{deployment.ws}', 'sk': 'MIGRATION#plugins'})['Item']

    assert sorted(record['digests']) == ['app_reviews_ios', 'github_issues', 'webscraper']
    assert TOKEN not in json.dumps(record, default=str)


def test_a_rerun_writes_nothing_and_counts_everything_already(script, deployment):
    _run(script, deployment.store)
    again = _run(script, deployment.store)

    assert (again['outcome'], again['plugins']) == (
        'plugins_migrated', {'copied': 0, 'already': 3, 'enabled': 0, 'enabled_already': 4})


def test_a_plugin_written_in_part_is_finished_by_the_rerun(script, deployment):
    """``WorkspaceStore.write`` saves the list, then the credentials: a run cut between the two is this step's own."""
    item = {'pk': f'WS#{deployment.ws}#PLUGIN_CONFIG', 'sk': 'github_issues', 'configs': '[]',
            'updated_at': '2026-12-05T00:00:00Z', 'updated_by': 'migration'}
    deployment.aggregates.put_item(Item=item)
    # The deployment's github_issues holds that same list beside its credentials: the first run saved only the list.
    store = replace(deployment.store, shared_secret=lambda: {**SECRET, 'github_issues_configs': '[]'})
    report = _run(script, store)

    assert (report['outcome'], _parameter(deployment, 'github_issues')) == (
        'plugins_migrated', {'token': TOKEN, 'webhook_secret': 'example-webhook-secret'})


def test_the_deployments_list_beside_another_credential_is_not_resumed(script, deployment):
    """Default holds the deployment's list for github_issues but a credential that is not the deployment's: not this
    step's own partial write, so the step stops and nothing is overwritten."""
    deployment.aggregates.put_item(Item={'pk': f'WS#{deployment.ws}#PLUGIN_CONFIG', 'sk': 'github_issues',
                                         'configs': '[]', 'updated_at': '2026-12-05T00:00:00Z',
                                         'updated_by': 'migration'})
    deployment.ssm.put_parameter(Name=f'/voc/ws/{deployment.ws}/credentials/github_issues',
                                 Value=json.dumps({'token': 'theirs'}), Type='SecureString')
    store = replace(deployment.store, shared_secret=lambda: {**SECRET, 'github_issues_configs': '[]'})
    report = _run(script, store)

    assert (report.get('reason'), _parameter(deployment, 'github_issues')) == ('plugin_differs', {'token': 'theirs'})


def test_a_ceiling_naming_no_plugin_id_refuses_before_any_write(script, deployment):
    store = replace(deployment.store, ceiling=lambda: ['webscraper', '../other'])
    report = _run(script, store)

    assert (report.get('status'), report.get('reason'), _config(deployment, 'webscraper')) == (
        'refused', 'ceiling_malformed', None)


def test_a_deployment_only_plugins_keys_never_land_under_a_plugin_whose_id_starts_it(script, deployment):
    """A custom plugin ``s3`` beside ``s3_import``: ``s3_import_bucket_hint`` stays ``s3_import``'s (left out),
    never read as ``s3``'s ``import_bucket_hint``."""
    store = replace(deployment.store, ceiling=lambda: [*CEILING, 's3'])
    report = _run(script, store, apply=False)

    assert (report['plugins'], 's3' in report['enabled']) == ({'settings': 3}, True)


@pytest.mark.parametrize('raw', ['{}', '["webscraper", 1]', 'not json', ''])
def test_an_enabled_sources_that_is_no_list_of_ids_is_a_setup_error(script, raw):
    with pytest.raises(script.m1.SetupError):
        script.enabled_sources({'Environment': {'Variables': {'ENABLED_SOURCES': raw}}})


def test_the_enable_refuses_a_deployment_only_plugin(script, deployment):
    with pytest.raises(ValueError, match='not a plugin a workspace can enable'):
        enable_migration_plugin(deployment.workspaces, deployment.ws, 's3_import', script.MIGRATION_ACTOR)


def test_other_settings_already_in_default_stop_the_step_by_plugin(script, deployment):
    deployment.ssm.put_parameter(Name=f'/voc/ws/{deployment.ws}/credentials/github_issues',
                                 Value=json.dumps({'token': 'theirs'}), Type='SecureString')
    report = _run(script, deployment.store)

    assert (report.get('status'), report.get('reason'), report.get('family')) == (
        'refused', 'plugin_differs', 'github_issues')


def test_other_settings_already_in_default_are_never_overwritten(script, deployment):
    deployment.ssm.put_parameter(Name=f'/voc/ws/{deployment.ws}/credentials/github_issues',
                                 Value=json.dumps({'token': 'theirs'}), Type='SecureString')
    _run(script, deployment.store)

    assert _parameter(deployment, 'github_issues') == {'token': 'theirs'}


@pytest.fixture
def too_large(script):
    """A plugin's credentials over one parameter's 4096 bytes: a workspace cannot hold them."""
    yield from _deployment(script, {**SECRET, 'github_issues_token': 'x' * 5000})


def test_settings_a_workspace_cannot_hold_refuse_the_step_by_plugin(script, too_large):
    report = _run(script, too_large.store)

    assert (report.get('status'), report.get('reason'), report.get('family')) == (
        'refused', 'plugin_settings_refused', 'github_issues')


def test_settings_a_workspace_cannot_hold_refuse_the_dry_run_too(script, too_large):
    report = _run(script, too_large.store, apply=False)

    assert (report.get('status'), report.get('reason')) == ('refused', 'plugin_settings_refused')


def test_settings_a_workspace_cannot_hold_leave_nothing_written(script, too_large):
    _run(script, too_large.store)

    assert (_config(too_large, 'webscraper'), _enabled(too_large, 'webscraper')) == (None, False)


def test_the_enable_is_refused_once_default_is_no_longer_migrating(script, deployment):
    """shared/workspace_plugin_settings.py ``enable_migration_plugin``: checked against ``META`` reading
    ``migrating`` and created by the migration, never ``active``."""
    deployment.workspaces.update_item(Key={'pk': f'WS#{deployment.ws}', 'sk': 'META'},
                                      UpdateExpression='SET #s = :a', ExpressionAttributeNames={'#s': 'status'},
                                      ExpressionAttributeValues={':a': 'active'})

    with pytest.raises(NotFoundError):
        enable_migration_plugin(deployment.workspaces, deployment.ws, 'webscraper', script.MIGRATION_ACTOR)


def test_the_enable_of_a_plugin_already_on_records_nothing(script, deployment):
    enable_migration_plugin(deployment.workspaces, deployment.ws, 'webscraper', script.MIGRATION_ACTOR)
    again = enable_migration_plugin(deployment.workspaces, deployment.ws, 'webscraper', script.MIGRATION_ACTOR)

    assert again == MIGRATION_PLUGIN_ALREADY


class _MissedFirstRead:
    """voc-workspaces whose first read of the plugin's row misses it: another run wrote it in between."""

    def __init__(self, table: Any) -> None:
        self._table, self._reads = table, 0

    def __getattr__(self, name: str) -> Any:
        return getattr(self._table, name)

    def get_item(self, **kwargs: Any) -> dict[str, Any]:
        self._reads += 1
        return {} if self._reads == 1 else self._table.get_item(**kwargs)


def test_an_enable_that_meets_a_second_runs_row_answers_already(script, deployment):
    """The transaction is the row's put then the ``META`` check: its put cancelled (index 0) by a row written
    meanwhile is read again as a rerun, never a NotFoundError."""
    enable_migration_plugin(deployment.workspaces, deployment.ws, 'webscraper', script.MIGRATION_ACTOR)
    raced = enable_migration_plugin(_MissedFirstRead(deployment.workspaces), deployment.ws, 'webscraper',
                                    script.MIGRATION_ACTOR)

    assert raced == MIGRATION_PLUGIN_ALREADY
