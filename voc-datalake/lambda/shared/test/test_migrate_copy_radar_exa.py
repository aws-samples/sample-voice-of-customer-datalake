"""``scripts/workspaces/migrate_copy.py radar-exa``: 3h-M2, the deployment's Radar Exa key into default's own (the
owner's 2026-12-08 decision, option B: docs/multi-workspace.md, the row families' "Radar Exa key"; docs/radar.md
"Exa"), against moto (DynamoDB, KMS and SSM), through the script's own boto3 wiring (``store_for``).

The deployment's key is the SSM SecureString ``/voc/radar/exa-api-key`` (``RADAR_EXA_PARAMETER``); default's is
``/voc/ws/{d}/credentials/_radar_exa`` (``{"api_key": …}``, shared/workspace_credentials.py ``save_radar_exa_key``),
under the core stack's customer-managed key. A key default already holds that is not the deployment's stops the step,
nothing overwritten. Nothing is printed: the report says whether a key was set and copied, the record keeps a keyed
digest."""
from __future__ import annotations

import json
from types import SimpleNamespace
from typing import Any

import boto3
import pytest
from boto3.dynamodb.conditions import Key

from shared.test.migrate_scripts import OPERATOR_ARN, copy_deployment, migrate_copy_script

HOLDER = 'migration-m2-exa123'
DEPLOYMENT = '/voc/radar/exa-api-key'
EXA_KEY = 'example_exa_key_0123'


@pytest.fixture(scope='module')
def script():
    yield from migrate_copy_script()


def _store(script, found, deployment_key: str | None, *, prefix: str = '') -> SimpleNamespace:
    """The script's store with the core stack's key and the deployment's Exa key (when given), over the moto tables
    ``copy_deployment`` made."""
    region = 'us-east-1'
    kms, ssm = boto3.client('kms', region_name=region), boto3.client('ssm', region_name=region)
    key_id = kms.create_key()['KeyMetadata']['KeyId']
    name = f'/{prefix}-voc/radar/exa-api-key' if prefix else DEPLOYMENT
    if deployment_key is not None:
        ssm.put_parameter(Name=name, Value=deployment_key, Type='SecureString')
    resources = [{'ResourceType': 'AWS::KMS::Key', 'LogicalResourceId': 'VocKmsKey0F1E2D3C',
                  'PhysicalResourceId': key_id}]
    tables = {'voc-aggregates': 'voc-aggregates', 'voc-feedback': 'voc-feedback'}
    deployment = script.m1.Deployment(resources=resources, tables={'workspaces': 'voc-workspaces'},
                                      family_tables=tables)
    clients: dict[str, Any] = {'kms': kms, 'ssm': ssm,
                               'sts': SimpleNamespace(get_caller_identity=lambda: {'Arn': OPERATOR_ARN})}
    dynamodb = boto3.resource('dynamodb', region_name=region)
    store = script.store_for(SimpleNamespace(resource=lambda _name: dynamodb, client=clients.__getitem__), deployment,
                             prefix=prefix)
    parameters = f'/{prefix}-voc/ws' if prefix else '/voc/ws'
    return SimpleNamespace(store=store, ws=found.ws, workspaces=found.workspaces, aggregates=found.aggregates, ssm=ssm,
                           key_id=key_id, name=f'{parameters}/{found.ws}/credentials/_radar_exa')


def _world(script, deployment_key: str | None, **options: Any):
    for found in copy_deployment(script, ()):
        yield _store(script, found, deployment_key, **options)


@pytest.fixture
def deployment(script):
    yield from _world(script, EXA_KEY)


def _run(script, store, *, apply: bool = True) -> dict[str, Any]:
    return script.STEP_RUNS['radar-exa'](store, lambda: {'status': 'ready', 'checks': []}, apply=apply,
                                         holder=HOLDER, now=script.m1.utc_now)


def _default_key(world) -> dict[str, Any] | None:
    try:
        raw = world.ssm.get_parameter(Name=world.name, WithDecryption=True)
    except world.ssm.exceptions.ParameterNotFound:
        return None
    return json.loads(raw['Parameter']['Value'])


def _put_default(world, value: dict[str, Any]) -> None:
    world.ssm.put_parameter(Name=world.name, Value=json.dumps(value), Type='SecureString')


def test_a_dry_run_says_a_key_would_be_copied_and_writes_nothing(script, deployment):
    report = _run(script, deployment.store, apply=False)

    assert (report['outcome'], report['key_set'], report['would_write'], _default_key(deployment)) == (
        'would_copy_radar_exa', True, True, None)


def test_the_key_goes_to_defaults_own_parameter_under_the_core_key(script, deployment):
    _run(script, deployment.store)

    assert _default_key(deployment) == {'api_key': EXA_KEY}
    stored = deployment.ssm.get_parameter(Name=deployment.name)['Parameter']
    assert stored['Type'] == 'SecureString'
    described = deployment.ssm.describe_parameters(
        ParameterFilters=[{'Key': 'Name', 'Values': [deployment.name]}])['Parameters'][0]
    assert (described['KeyId'], described['Tier']) == (deployment.key_id, 'Standard')


def test_the_deployments_key_is_left_where_it_is(script, deployment):
    _run(script, deployment.store)

    assert deployment.ssm.get_parameter(Name=DEPLOYMENT, WithDecryption=True)['Parameter']['Value'] == EXA_KEY


def test_the_report_and_the_runs_record_never_carry_the_key(script, deployment):
    report = _run(script, deployment.store)
    runs = deployment.aggregates.query(KeyConditionExpression=Key('pk').eq('MIGRATION#runs'))['Items']

    assert (report['outcome'], report['key_set'], report['copied']) == ('radar_exa_copied', True, True)
    assert (len(runs), runs[0]['step'], runs[0]['copied']) == (1, 'radar-exa', True)
    assert EXA_KEY not in json.dumps(report, default=str) + json.dumps(runs, default=str)


def test_the_key_is_recorded_by_keyed_digest_only(script, deployment):
    _run(script, deployment.store)
    record = deployment.workspaces.get_item(Key={'pk': f'WS#{deployment.ws}', 'sk': 'MIGRATION#radar-exa'})['Item']

    assert (len(record['digest']), record['done'], EXA_KEY in json.dumps(record, default=str)) == (64, True, False)


def test_a_rerun_puts_nothing_and_says_nothing_copied(script, deployment):
    _run(script, deployment.store)
    before = deployment.ssm.get_parameter(Name=deployment.name)['Parameter']['Version']
    again = _run(script, deployment.store)

    assert (again['outcome'], again['copied']) == ('radar_exa_copied', False)
    assert deployment.ssm.get_parameter(Name=deployment.name)['Parameter']['Version'] == before


def test_another_key_already_in_default_stops_the_step_and_is_never_overwritten(script, deployment):
    _put_default(deployment, {'api_key': 'their_own_key_000'})
    report = _run(script, deployment.store)
    dry = _run(script, deployment.store, apply=False)

    assert (report.get('status'), report.get('reason')) == ('refused', 'radar_exa_differs')
    assert (dry.get('status'), dry.get('reason')) == ('refused', 'radar_exa_differs')
    assert _default_key(deployment) == {'api_key': 'their_own_key_000'}


def test_a_malformed_value_in_default_stops_the_step_and_is_left(script, deployment):
    _put_default(deployment, {'token': 'x'})
    report = _run(script, deployment.store)

    assert (report.get('status'), report.get('reason'), _default_key(deployment)) == (
        'refused', 'radar_exa_differs', {'token': 'x'})


@pytest.fixture
def unset(script):
    """A deployment whose admins never stored an Exa key: no parameter at all."""
    yield from _world(script, None)


def test_no_deployment_key_writes_nothing(script, unset):
    report = _run(script, unset.store)
    dry = _run(script, unset.store, apply=False)

    assert (report['outcome'], report['key_set'], report['copied'], _default_key(unset)) == (
        'radar_exa_copied', False, False, None)
    assert (dry['outcome'], dry['key_set'], dry['would_write']) == ('would_copy_radar_exa', False, False)


def test_no_deployment_key_and_one_in_default_stops_the_step(script, unset):
    _put_default(unset, {'api_key': 'their_own_key_000'})

    assert _run(script, unset.store).get('reason') == 'radar_exa_differs'


@pytest.fixture
def malformed(script):
    """The deployment's parameter hand-edited to a value the route would refuse."""
    yield from _world(script, 'has spaces in it')


def test_a_deployment_key_the_route_would_refuse_stops_the_step_and_dry_run(script, malformed):
    for apply in (False, True):
        report = _run(script, malformed.store, apply=apply)
        assert (report.get('status'), report.get('reason')) == ('refused', 'radar_exa_refused')
    assert _default_key(malformed) is None
    assert 'has spaces' not in json.dumps(report, default=str)


@pytest.fixture
def prefixed(script):
    yield from _world(script, EXA_KEY, prefix='b')


def test_a_prefixed_deployment_reads_and_writes_its_own_names(script, prefixed):
    _run(script, prefixed.store)

    assert prefixed.name.startswith('/b-voc/ws/')
    assert _default_key(prefixed) == {'api_key': EXA_KEY}


def test_the_step_runs_after_the_design_tools_and_before_the_objects(script):
    steps = list(script.STEP_RUNS)

    assert steps.index('design-tools') < steps.index('radar-exa') < steps.index('objects')
