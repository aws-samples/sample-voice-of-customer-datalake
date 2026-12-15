"""(7.603.00) M3's verify of the one-record steps (scripts/workspaces/migration_verify.py ``verify_settings``): after
the plugins, design-tools and radar-exa steps' delta pass, run for real on moto (KMS, SSM, Secrets Manager, DynamoDB)
through the store's own wiring, default holds what each step's record of the pass says it put; a plugin's settings, a
cleared plugin put back, the design tokens or the Exa key changed in default since refuses by name, never by value; a
step whose pass is not done, a run outside a delta pass and a lost hold refuse before anything is judged."""
from __future__ import annotations

import dataclasses
import json
from collections.abc import Iterator
from types import ModuleType, SimpleNamespace
from typing import Any, Final

import boto3
import pytest

from shared.test import test_migrate_copy_plugins as plugins
from shared.test.migrate_scripts import (
    LOADED_BY_MIGRATE_COPY,
    OPERATOR_ARN,
    answered,
    copy_deployment,
    loaded_script,
    written,
)
from shared.test.repo_paths import repo_root
from shared.workspace_credentials import MalformedCredentials

_SCRIPT = repo_root() / 'scripts' / 'workspaces' / 'migration_verify.py'
REGION: Final = 'us-east-1'
FREEZE: Final = '2026-12-08T09:00:00+00:00'
TOKENS: Final = {'figma_token': 'example-figma-token-0123', 'github_token': 'example-github-token'}
EXA_PARAMETER: Final = '/voc/radar/exa-api-key'
EXA_KEY: Final = 'example_exa_key_0123'
STEPS: Final = ('plugins', 'design-tools', 'radar-exa')


@pytest.fixture(scope='module')
def verify() -> Iterator[ModuleType]:
    yield from loaded_script('migration_verify', _SCRIPT, (*LOADED_BY_MIGRATE_COPY, 'migration_verify',
                                                           'migration_routes'))


def _wired(m2: ModuleType, found: Any, *, tokens: dict[str, str], exa_key: str | None) -> SimpleNamespace:
    """The script's store over ``copy_deployment``'s moto tables with the three steps' sources: the core stack's key,
    the API secret and the workspaces API's ceiling (the plugins), the design integrations secret and the Exa key."""
    kms, ssm = boto3.client('kms', region_name=REGION), boto3.client('ssm', region_name=REGION)
    secrets = boto3.client('secretsmanager', region_name=REGION)
    cmk = kms.create_key()['KeyMetadata']['KeyId']
    api = secrets.create_secret(Name='voc-api-secrets', SecretString=json.dumps(plugins.SECRET))['ARN']
    design = secrets.create_secret(Name='voc-design-integrations', SecretString=json.dumps(tokens))['ARN']
    if exa_key is not None:
        ssm.put_parameter(Name=EXA_PARAMETER, Value=exa_key, Type='SecureString')
    resources = [{'ResourceType': 'AWS::KMS::Key', 'LogicalResourceId': 'VocKmsKey1A2B3C4D', 'PhysicalResourceId': cmk},
                 {'ResourceType': 'AWS::SecretsManager::Secret', 'LogicalResourceId': 'VocApiSecrets5E6F7A8B',
                  'PhysicalResourceId': api},
                 {'ResourceType': 'AWS::SecretsManager::Secret', 'LogicalResourceId': 'DesignIntegrationsSecret4B5A6978',
                  'PhysicalResourceId': design},
                 {'ResourceType': 'AWS::Lambda::Function', 'LogicalResourceId': 'WorkspacesApi9C0D1E2F',
                  'PhysicalResourceId': plugins.FUNCTION}]
    deployment = m2.m1.Deployment(resources=resources, tables={'workspaces': 'voc-workspaces'},
                                  family_tables={'voc-aggregates': 'voc-aggregates', 'voc-feedback': 'voc-feedback'})
    clients: dict[str, Any] = {'kms': kms, 'ssm': ssm, 'secretsmanager': secrets,
                               'lambda': plugins._lambda_client(plugins.CEILING),
                               'sts': SimpleNamespace(get_caller_identity=lambda: {'Arn': OPERATOR_ARN})}
    dynamodb = boto3.resource('dynamodb', region_name=REGION)
    store = m2.store_for(SimpleNamespace(resource=lambda _name: dynamodb, client=clients.__getitem__), deployment)
    return SimpleNamespace(store=store, ws=found.ws, ssm=ssm, secrets=secrets)


def _run(m2: ModuleType, store: Any, step: str) -> dict[str, Any]:
    return m2.STEP_RUNS[step](store, lambda: {'status': 'ready', 'checks': []}, apply=True,
                              holder='migration-m2-set123', now=m2.m1.utc_now)


def _world(verify: ModuleType, *, tokens: dict[str, str], exa_key: str | None,
           steps: tuple[str, ...] = STEPS) -> Iterator[SimpleNamespace]:
    """M2's three steps done, then a delta pass of ``steps`` (the freeze's store)."""
    for found in copy_deployment(verify.m2, ()):
        world = _wired(verify.m2, found, tokens=tokens, exa_key=exa_key)
        for step in STEPS:
            assert _run(verify.m2, world.store, step).get('status') == 'ready', step
        world.store = dataclasses.replace(world.store, delta=FREEZE)
        for step in steps:
            assert _run(verify.m2, world.store, step).get('status') == 'ready', step
        yield world


@pytest.fixture
def passed(verify):
    yield from _world(verify, tokens=TOKENS, exa_key=EXA_KEY)


def _verify(verify: ModuleType, world: Any, renew: Any = lambda: True) -> dict[str, Any]:
    return verify.verify_settings(world.store, world.ws, renew)


def _answered(verify: ModuleType, world: Any) -> dict[str, Any]:
    """The verify of a value default's reader refuses: its MalformedCredentials is answered as a difference, never
    raised (``answered``)."""
    return answered(lambda: _verify(verify, world), MalformedCredentials, "a value default's reader refuses")


def _put(world: Any, name: str, value: dict[str, Any]) -> None:
    world.ssm.put_parameter(Name=f'/voc/ws/{world.ws}/credentials/{name}', Value=json.dumps(value),
                            Type='SecureString', Overwrite=True)


def test_default_holds_what_each_one_record_steps_pass_put(verify, passed):
    assert _verify(verify, passed) == {'status': 'ready', 'summary': {'plugins_verified': 3,
                                                                       'credentials_verified': 2}}


def test_no_design_tokens_and_no_exa_key_on_either_side_verify_alike(verify):
    for world in _world(verify, tokens={}, exa_key=None):
        assert _verify(verify, world).get('status') == 'ready'


def test_a_plugins_settings_changed_in_default_refuse_by_plugin_never_by_value(verify, passed):
    _put(passed, 'github_issues', {'token': 'written-in-default', 'webhook_secret': 'example-webhook-secret'})

    answer = _verify(verify, passed)

    assert answer == {'status': 'refused', 'reason': 'settings_differ', 'differences': {'plugins': ['github_issues']}}
    assert 'written-in-default' not in str(answer)


def test_a_plugin_the_pass_cleared_and_default_holds_again_refuses_by_plugin(verify):
    for found in copy_deployment(verify.m2, ()):
        world = _wired(verify.m2, found, tokens=TOKENS, exa_key=EXA_KEY)
        for step in STEPS:
            _run(verify.m2, world.store, step)
        cleared = {key: value for key, value in plugins.SECRET.items() if not key.startswith('github_issues_')}
        world.secrets.put_secret_value(SecretId='voc-api-secrets', SecretString=json.dumps(cleared))
        world.store = dataclasses.replace(world.store, delta=FREEZE)
        for step in STEPS:
            assert _run(verify.m2, world.store, step).get('status') == 'ready', step
        assert (_verify(verify, world).get('summary') or {}).get('plugins_verified') == 2   # the cleared one holds none

        _put(world, 'github_issues', {'token': 'written-in-default'})

        assert _verify(verify, world).get('differences') == {'plugins': ['github_issues']}


def test_a_plugin_a_first_attempt_cleared_and_the_rerun_put_again_is_judged_by_its_digest(verify, passed):
    """The pass's record keeps what an earlier attempt cleared (``cleared``) beside what the rerun put (``digests``):
    the put is the one default should hold."""
    key = verify.m2.record_key(passed.ws, 'MIGRATION#plugins', FREEZE)
    record = written(passed.store.checkpoint(key), key)
    passed.store.put_checkpoint({**record, 'cleared': {
        'github_issues': written((record.get('digests') or {}).get('github_issues'), 'github_issues')}}, ())

    assert _verify(verify, passed).get('status') == 'ready'


def test_the_design_tokens_or_the_exa_key_changed_in_default_refuse_by_family(verify, passed):
    _put(passed, '_design_tools', {**TOKENS, 'figma_token': 'written-in-default'})
    assert _verify(verify, passed).get('differences') == {'design-tools': True}

    _put(passed, '_radar_exa', {'api_key': 'example_exa_key_9999'})
    answer = _verify(verify, passed)

    assert answer.get('differences') == {'design-tools': True, 'radar-exa': True}
    assert 'written-in-default' not in str(answer)
    assert 'example_exa_key' not in str(answer)


def test_an_exa_value_defaults_reader_refuses_differs(verify, passed):
    _put(passed, '_radar_exa', {'not_a_key': 'x'})

    assert _answered(verify, passed).get('differences') == {'radar-exa': True}


@pytest.mark.parametrize(('name', 'expected'), [('github_issues', {'plugins': ['github_issues']}),
                                                ('web_reviews', {'plugins': ['web_reviews']}),
                                                ('_design_tools', {'design-tools': True})],
                         ids=['put', 'not-put', 'design-tools'])
def test_a_plugin_or_design_tools_value_defaults_reader_refuses_differs_by_name(verify, passed, name, expected):
    passed.ssm.put_parameter(Name=f'/voc/ws/{passed.ws}/credentials/{name}', Value='not json', Type='SecureString',
                             Overwrite=True)

    assert _answered(verify, passed).get('differences') == expected


def test_a_plugin_no_record_put_that_default_holds_refuses_by_plugin(verify, passed):
    """web_reviews is in the ceiling with no settings (the pass put none); synthetic_reviews is outside it."""
    _put(passed, 'web_reviews', {'api_key': 'written-in-default'})
    _put(passed, 'synthetic_reviews', {'seed': 'written-in-default'})

    answer = _verify(verify, passed)

    assert answer.get('differences') == {'plugins': ['synthetic_reviews', 'web_reviews']}
    assert 'written-in-default' not in str(answer)


def test_a_cleared_plugin_the_checkout_no_longer_knows_is_still_judged(verify):
    for found in copy_deployment(verify.m2, ()):
        world = _wired(verify.m2, found, tokens=TOKENS, exa_key=EXA_KEY)
        for step in STEPS:
            _run(verify.m2, world.store, step)
        cleared = {key: value for key, value in plugins.SECRET.items() if not key.startswith('github_issues_')}
        world.secrets.put_secret_value(SecretId='voc-api-secrets', SecretString=json.dumps(cleared))
        world.store = dataclasses.replace(world.store, delta=FREEZE)
        for step in STEPS:
            _run(verify.m2, world.store, step)
        _put(world, 'github_issues', {'token': 'written-in-default'})
        unknown = dataclasses.replace(world.store, known_plugins=lambda: ())

        assert verify.verify_settings(unknown, world.ws, lambda: True).get('differences') == {'plugins': ['github_issues']}


def test_a_plugin_only_an_earlier_record_names_is_judged_though_the_checkout_forgot_it(verify, passed):
    """github_issues in M2's record alone (this pass's record no longer naming it, the checkout neither)."""
    key = verify.m2.record_key(passed.ws, 'MIGRATION#plugins', FREEZE)
    record = written(passed.store.checkpoint(key), key)
    passed.store.put_checkpoint({**record, 'digests': {name: digest for name, digest in written(record.get('digests'), 'digests').items()
                                                       if name != 'github_issues'}}, ())
    unknown = dataclasses.replace(passed.store, known_plugins=lambda: ())

    assert verify.verify_settings(unknown, passed.ws, lambda: True).get('differences') == {'plugins': ['github_issues']}


@pytest.mark.parametrize('stray', [{'digests': {'../etc': 'x'}}, {'cleared': ['github_issues']}],
                         ids=['no-plugin-id', 'no-mapping'])
def test_a_plugins_record_naming_no_plugin_id_refuses_by_name_reading_nothing(verify, passed, stray):
    """M2's record edited by hand: a stray name, or a name field that is no mapping."""
    key = verify.m2.record_key(passed.ws, 'MIGRATION#plugins', '')
    passed.store.put_checkpoint({**written(passed.store.checkpoint(key), key), **stray}, ())
    reads: list[str] = []
    watched = dataclasses.replace(passed.store, default_plugin_values=lambda _ws, plugin: reads.append(plugin) or {})

    assert verify.verify_settings(watched, passed.ws, lambda: True) == {'status': 'refused',
                                                                        'reason': 'plugin_record_stray'}
    assert reads == []


@pytest.mark.parametrize(('sort_key', 'field'), [('MIGRATION#plugins', 'digests'), ('MIGRATION#design-tools', 'digest'),
                                                 ('MIGRATION#radar-exa', 'digest')])
def test_a_done_record_without_its_digests_is_not_done(verify, passed, sort_key, field):
    key = verify.m2.record_key(passed.ws, sort_key, FREEZE)
    record = {name: value for name, value in written(passed.store.checkpoint(key), key).items() if name != field}
    passed.store.put_checkpoint(record, ())

    assert answered(lambda: _verify(verify, passed), KeyError, 'a done record without its digests') == {'status': 'refused', 'reason': 'delta_not_done',
                                       'step': sort_key.removeprefix('MIGRATION#')}


@pytest.mark.parametrize('left', STEPS)
def test_a_step_whose_pass_is_not_done_refuses_by_name(verify, left):
    for world in _world(verify, tokens=TOKENS, exa_key=EXA_KEY, steps=tuple(s for s in STEPS if s != left)):
        assert _verify(verify, world) == {'status': 'refused', 'reason': 'delta_not_done', 'step': left}


@pytest.mark.parametrize('sort_key', ['MIGRATION#plugins', 'MIGRATION#design-tools', 'MIGRATION#radar-exa'])
def test_a_pass_record_left_pending_is_not_done(verify, passed, sort_key):
    """A pass cut short after its first write: its record there, ``done`` false."""
    key = verify.m2.record_key(passed.ws, sort_key, FREEZE)
    passed.store.put_checkpoint({**written(passed.store.checkpoint(key), key), 'done': False}, ())

    assert _verify(verify, passed) == {'status': 'refused', 'reason': 'delta_not_done',
                                       'step': sort_key.removeprefix('MIGRATION#')}


def test_a_default_with_no_migration_key_refuses(verify):
    for found in copy_deployment(verify.m2, ()):
        world = _wired(verify.m2, found, tokens=TOKENS, exa_key=EXA_KEY)
        world.store = dataclasses.replace(world.store, delta=FREEZE)
        assert _verify(verify, world) == {'status': 'refused', 'reason': 'no_migration_key'}


def test_outside_a_delta_pass_and_with_the_hold_lost_nothing_is_judged(verify, passed):
    m2_only = SimpleNamespace(store=dataclasses.replace(passed.store, delta=''), ws=passed.ws)
    assert _verify(verify, m2_only) == {'status': 'refused', 'reason': 'delta_only'}
    calls: list[int] = []
    assert _verify(verify, passed, lambda: (calls.append(1), True)[1]).get('status') == 'ready'
    assert len(calls) == 1
    reads: list[str] = []
    watched = dataclasses.replace(passed.store, checkpoint=lambda key: reads.append(key['sk']))
    assert verify.verify_settings(watched, passed.ws, lambda: False) == {'status': 'refused', 'reason': 'lock_lost'}
    assert reads == []
