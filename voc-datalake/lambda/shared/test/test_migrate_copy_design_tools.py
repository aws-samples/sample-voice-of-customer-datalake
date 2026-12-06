"""``scripts/workspaces/migrate_copy.py design-tools``: 3h-M2, the design-tool tokens (docs/multi-workspace.md, the
row families' "Design-tool tokens"), against moto (DynamoDB, KMS, SSM and Secrets Manager), through the script's own
boto3 wiring (``store_for``).

The core stack's design integrations secret (``{figma_token?, github_token?}``) is the deployment's; default's are
one SSM SecureString, ``/voc/ws/{d}/credentials/_design_tools`` (shared/workspace_credentials.py
``save_design_tools``). The tokens that are set are copied; a value default already holds that is not the
deployment's stops the step, nothing overwritten. Nothing is printed: the report counts, the record keeps a keyed
digest."""
from __future__ import annotations

import json
from types import SimpleNamespace
from typing import Any

import boto3
import pytest
from boto3.dynamodb.conditions import Key

from shared.test.migrate_scripts import OPERATOR_ARN, copy_deployment, migrate_copy_script

HOLDER = 'migration-m2-dsg123'
FIGMA = 'example-figma-token-0123'
TOKENS = {'figma_token': FIGMA, 'github_token': 'example-github-token'}


@pytest.fixture(scope='module')
def script():
    yield from migrate_copy_script()


def _store(script, found, design_secret: dict[str, Any]) -> SimpleNamespace:
    """The script's store with the core stack's key and its design integrations secret (``DesignIntegrationsSecret``,
    lib/stacks/core-cdn.ts), over the moto tables ``copy_deployment`` made."""
    region = 'us-east-1'
    kms, ssm = boto3.client('kms', region_name=region), boto3.client('ssm', region_name=region)
    secretsmanager = boto3.client('secretsmanager', region_name=region)
    key_id = kms.create_key()['KeyMetadata']['KeyId']
    secret_arn = secretsmanager.create_secret(Name='voc-design-integrations',
                                              SecretString=json.dumps(design_secret))['ARN']
    made: dict[str, Any] = {'kms': kms, 'ssm': ssm, 'secretsmanager': secretsmanager}
    resources = [
        {'ResourceType': 'AWS::KMS::Key', 'LogicalResourceId': 'VocKmsKey0F1E2D3C', 'PhysicalResourceId': key_id},
        {'ResourceType': 'AWS::SecretsManager::Secret', 'LogicalResourceId': 'DesignIntegrationsSecret4B5A6978',
         'PhysicalResourceId': secret_arn},
    ]
    tables = {'voc-aggregates': 'voc-aggregates', 'voc-feedback': 'voc-feedback'}
    deployment = script.m1.Deployment(resources=resources, tables={'workspaces': 'voc-workspaces'},
                                      family_tables=tables)
    clients: dict[str, Any] = {**made, 'sts': SimpleNamespace(get_caller_identity=lambda: {'Arn': OPERATOR_ARN})}
    dynamodb = boto3.resource('dynamodb', region_name=region)
    store = script.store_for(SimpleNamespace(resource=lambda _name: dynamodb, client=clients.__getitem__), deployment)
    return SimpleNamespace(store=store, ws=found.ws, workspaces=found.workspaces, aggregates=found.aggregates, ssm=ssm)


def _world(script, design_secret: dict[str, Any]):
    for found in copy_deployment(script, ()):
        yield _store(script, found, design_secret)


@pytest.fixture
def deployment(script):
    yield from _world(script, {**TOKENS, 'unrelated_key': 'never-copied'})


def _run(script, store, *, apply: bool = True) -> dict[str, Any]:
    return script.STEP_RUNS['design-tools'](store, lambda: {'status': 'ready', 'checks': []}, apply=apply,
                                            holder=HOLDER, now=script.m1.utc_now)


def _tokens(world) -> dict[str, Any] | None:
    try:
        raw = world.ssm.get_parameter(Name=f'/voc/ws/{world.ws}/credentials/_design_tools', WithDecryption=True)
    except world.ssm.exceptions.ParameterNotFound:
        return None
    return json.loads(raw['Parameter']['Value'])


def _put_tokens(world, tokens: dict[str, Any]) -> None:
    world.ssm.put_parameter(Name=f'/voc/ws/{world.ws}/credentials/_design_tools', Value=json.dumps(tokens),
                            Type='SecureString')


def test_a_dry_run_counts_the_tokens_and_writes_nothing(script, deployment):
    report = _run(script, deployment.store, apply=False)

    assert (report['outcome'], report['tokens'], _tokens(deployment)) == ('would_copy_design_tools', 2, None)


def test_the_tokens_go_to_defaults_design_tools_parameter(script, deployment):
    _run(script, deployment.store)

    assert _tokens(deployment) == TOKENS


def test_a_key_that_is_no_design_tools_token_is_never_copied(script, deployment):
    _run(script, deployment.store)

    assert 'unrelated_key' not in (_tokens(deployment) or {})


def test_the_report_counts_and_prints_no_value(script, deployment):
    report = _run(script, deployment.store)

    assert (report['outcome'], report['tokens'], report['copied']) == ('design_tools_copied', 2, True)
    assert FIGMA not in json.dumps(report, default=str)


def test_the_tokens_are_recorded_by_keyed_digest_only(script, deployment):
    _run(script, deployment.store)
    record = deployment.workspaces.get_item(Key={'pk': f'WS#{deployment.ws}', 'sk': 'MIGRATION#design-tools'})['Item']

    assert (len(record['digest']), FIGMA in json.dumps(record, default=str)) == (64, False)


def _version(world) -> int:
    name = f'/voc/ws/{world.ws}/credentials/_design_tools'
    return int(world.ssm.get_parameter(Name=name)['Parameter']['Version'])


def test_a_rerun_puts_nothing_and_says_nothing_copied(script, deployment):
    _run(script, deployment.store)
    before = _version(deployment)
    again = _run(script, deployment.store)

    assert (again['outcome'], again['copied'], _version(deployment)) == ('design_tools_copied', False, before)


def test_the_runs_record_keeps_the_count_and_no_value(script, deployment):
    _run(script, deployment.store)
    runs = deployment.aggregates.query(KeyConditionExpression=Key('pk').eq('MIGRATION#runs'))['Items']
    record = runs[0]

    assert (len(runs), record['step'], int(record['tokens']), record['copied']) == (1, 'design-tools', 2, True)
    assert FIGMA not in json.dumps(record, default=str)


def test_other_tokens_already_in_default_stop_the_step(script, deployment):
    _put_tokens(deployment, {'figma_token': 'theirs'})
    report = _run(script, deployment.store)

    assert (report.get('status'), report.get('reason')) == ('refused', 'design_tools_differs')


def test_other_tokens_already_in_default_are_never_overwritten(script, deployment):
    _put_tokens(deployment, {'figma_token': 'theirs'})
    _run(script, deployment.store)

    assert _tokens(deployment) == {'figma_token': 'theirs'}


def test_a_part_of_the_deployments_tokens_in_default_is_left_and_stops_the_step(script, deployment):
    """One put writes the tokens whole: a part already there is someone else's, never this step's own."""
    _put_tokens(deployment, {'figma_token': FIGMA})
    report = _run(script, deployment.store)

    assert (report.get('reason'), _tokens(deployment)) == ('design_tools_differs', {'figma_token': FIGMA})


def test_more_tokens_in_default_than_the_deployment_has_stop_the_step(script, deployment):
    _put_tokens(deployment, {**TOKENS, 'other_token': 'theirs'})
    report = _run(script, deployment.store)

    assert (report.get('reason'), _tokens(deployment)) == ('design_tools_differs', {**TOKENS, 'other_token': 'theirs'})


@pytest.fixture
def unset(script):
    """The secret as the stack makes it before anyone set a token: empty strings, no setting."""
    yield from _world(script, {'figma_token': '', 'github_token': ''})


def test_tokens_never_set_write_no_parameter(script, unset):
    report = _run(script, unset.store)

    assert (report['outcome'], report['tokens'], _tokens(unset)) == ('design_tools_copied', 0, None)


@pytest.fixture
def too_large(script):
    yield from _world(script, {'figma_token': 'x' * 5000})


def test_tokens_a_workspace_cannot_hold_refuse_the_step_and_write_nothing(script, too_large):
    report = _run(script, too_large.store)

    assert (report.get('reason'), _tokens(too_large)) == ('design_tools_refused', None)


def test_tokens_a_workspace_cannot_hold_refuse_the_dry_run_too(script, too_large):
    report = _run(script, too_large.store, apply=False)

    assert (report.get('status'), report.get('reason')) == ('refused', 'design_tools_refused')
