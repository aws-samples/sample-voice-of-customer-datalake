"""The Kiro API key per scope (8.00.00, W5b; D8): a workspace's key, its state row, its listing's lock and its audit
are its own (shared/engineering_kiro_key.py through shared/engineering_settings_view.py, the parameter by
shared/engineering_parameters.py ``scoped_name``); the deployment's own scope keeps its names; no scope ever reads
another's key, and a workspace with none has none."""
from __future__ import annotations

from collections.abc import Iterator
from datetime import UTC, datetime
from typing import Any

import boto3
import pytest
from botocore.exceptions import ClientError
from moto import mock_aws

from engineering.runtime import harness_switch
from engineering.runtime.harness.kiro_pin import KEY_PARAMETER_RE
from shared import engineering_kiro_key as kiro_key
from shared import engineering_kiro_listing as listing
from shared.engineering_parameters import scoped_name
from shared.engineering_scope import use_scope
from shared.test.moto_tables import create_pk_sk_table

WS_A = 'ws_01JDA7K3M9Q2R5T8V0W4X6Y1A1'
WS_B = 'ws_01JDA7K3M9Q2R5T8V0W4X6Y1B2'
NAME = '/voc/engineering-kiro/api-key'
WHEN = datetime(2026, 12, 18, 9, 30, tzinfo=UTC)


@pytest.fixture
def aws() -> Iterator[tuple[Any, Any, str]]:
    with mock_aws():
        table = create_pk_sk_table('voc-agents-test', boto3.resource('dynamodb', region_name='us-east-1'))
        key_id = boto3.client('kms', region_name='us-east-1').create_key()['KeyMetadata']['Arn']
        yield table, boto3.client('ssm', region_name='us-east-1'), key_id


def _store(aws: tuple[Any, Any, str], scope: str, key: str) -> None:
    table, ssm, key_id = aws
    with use_scope(scope):
        kiro_key.store_key(ssm=ssm, table=table, name=scoped_name(NAME), kms_key=key_id, key=key, by=f'{scope} admin',
                           by_sub='sub-admin', at=WHEN, audit_id='a1b2c3d4')


def _state(table: Any, scope: str) -> kiro_key.KeyState:
    with use_scope(scope):
        return kiro_key.read_state(table)


def _value(ssm: Any, name: str) -> str:
    return ssm.get_parameter(Name=name, WithDecryption=True)['Parameter']['Value']


def test_each_scope_stores_its_own_parameter_and_the_deployment_keeps_its_name(aws: Any) -> None:
    table, ssm, _ = aws
    _store(aws, WS_A, 'ksk_' + 'a' * 40)
    _store(aws, 'default', 'ksk_' + 'd' * 40)
    assert _value(ssm, f'/voc/engineering-kiro/ws/{WS_A}/api-key') == 'ksk_' + 'a' * 40
    assert _value(ssm, NAME) == 'ksk_' + 'd' * 40   # (the deployment's name of before)
    assert (_state(table, WS_A).last4, _state(table, 'default').last4) == ('aaaa', 'dddd')


def test_a_workspaces_key_is_never_read_by_another_workspace_or_the_deployment(aws: Any) -> None:
    table, _, _ = aws
    _store(aws, WS_A, 'ksk_' + 'a' * 40)
    assert _state(table, WS_A).set is True
    assert _state(table, WS_B).set is False        # (B has none: never A's)
    assert _state(table, 'default').set is False   # (nor the deployment)


def test_a_workspace_with_no_key_of_its_own_never_reads_the_deployments(aws: Any) -> None:
    table, _, _ = aws
    _store(aws, 'default', 'ksk_' + 'd' * 40)
    assert _state(table, WS_A) == kiro_key.KeyState(set=False)


def test_a_workspaces_removal_leaves_the_others_key(aws: Any) -> None:
    table, ssm, _ = aws
    _store(aws, WS_A, 'ksk_' + 'a' * 40)
    _store(aws, WS_B, 'ksk_' + 'b' * 40)
    _store(aws, 'default', 'ksk_' + 'd' * 40)
    with use_scope(WS_A):
        kiro_key.remove_key(ssm=ssm, table=table, name=scoped_name(NAME), by='A admin', by_sub='sub-admin', at=WHEN)
    with pytest.raises(ClientError, match='ParameterNotFound'):
        ssm.get_parameter(Name=f'/voc/engineering-kiro/ws/{WS_A}/api-key')
    assert ssm.get_parameter(Name=f'/voc/engineering-kiro/ws/{WS_B}/api-key')['Parameter']['Name']
    assert ssm.get_parameter(Name=NAME)['Parameter']['Name']
    assert (_state(table, WS_A).set, _state(table, WS_B).set, _state(table, 'default').set) == (False, True, True)


def test_a_workspaces_rows_and_audit_are_in_its_own_partitions_and_its_settings_registered(aws: Any) -> None:
    # (8.00.00, the owner's decision #14) the audit in the workspace's own audit partition, which the audit-row guard
    # covers and no registry lists (the hard delete keeps it); its settings partition registered as before
    table, _, _ = aws
    _store(aws, WS_A, 'ksk_' + 'a' * 40)
    partitions = {row['pk'] for row in table.scan()['Items']}
    assert partitions == {f'WS#{WS_A}#SETTINGS#engineering', f'WS#{WS_A}#AGENT_REGISTRY', f'WS#{WS_A}#AUDIT#engineering'}
    audits = [row for row in table.scan()['Items'] if row['pk'] == f'WS#{WS_A}#AUDIT#engineering']
    assert not [row for row in table.scan()['Items'] if row['sk'].startswith('AUDIT#')]
    assert {row['status'] for row in audits} == {'requested'}
    assert all('ksk_' not in str(row) for row in audits)
    registry = table.get_item(Key={'pk': f'WS#{WS_A}#AGENT_REGISTRY', 'sk': 'ENGINEERING#engineering'})['Item']
    assert registry['created_at']


def test_a_listings_lock_is_each_scopes_own(aws: Any) -> None:
    table, _, _ = aws
    with use_scope(WS_A):
        listing.begin(table, listing_id='01KDK3Q8Z6W9R4T2Y7V5N3M1BC', by='A admin', now=1000, key_at='k')
    with use_scope(WS_B):   # (A's listing under way never holds B's lock)
        listing.begin(table, listing_id='01KDK3Q8Z6W9R4T2Y7V5N3M1BD', by='B admin', now=1000, key_at='k')
    with use_scope(WS_A), pytest.raises(listing.ListingUnderWay):
        listing.begin(table, listing_id='01KDK3Q8Z6W9R4T2Y7V5N3M1BE', by='A admin', now=1000, key_at='k')


def test_a_listings_result_is_read_from_its_own_scopes_partition_only(aws: Any) -> None:
    """(W7d) Each scope reads the result its own lock names in its own partition (``listing_partition``): A's result
    written under the deployment's or B's partition is never A's."""
    table, _, _ = aws
    listed = '01KDK3Q8Z6W9R4T2Y7V5N3M1BC'
    with use_scope(WS_A):
        listing.begin(table, listing_id=listed, by='A admin', now=1000, key_at='k')
    for pk in (listing.LISTING_PK, f'KIRO_LISTING#{WS_B}'):   # (another scope's partition: never A's)
        table.put_item(Item={'pk': pk, 'sk': listed, 'models': ['other'], 'listed_at': 'x', 'unread': ''})
    with use_scope(WS_A):
        before = listing.stored_listing(table, now=1001, key_at='k')
    table.put_item(Item={'pk': f'KIRO_LISTING#{WS_A}', 'sk': listed, 'models': ['own'], 'listed_at': 'y', 'unread': ''})
    with use_scope(WS_A):
        after = listing.stored_listing(table, now=1001, key_at='k')
    assert ((before['models'], before['under_way']), (after['models'], after['under_way'])) == (
        ([], True), (['own'], False))


def test_a_listing_partition_is_the_deployments_or_one_workspace_ids() -> None:
    assert (listing.listing_partition(None), listing.listing_partition(WS_A)) == (
        'KIRO_LISTING#engineering', f'KIRO_LISTING#{WS_A}')
    with pytest.raises(ValueError, match='workspace id'):
        listing.listing_partition('default')


def test_the_runtime_names_the_runs_scopes_key_and_the_pattern_takes_it() -> None:
    env = {harness_switch.KEY_PARAMETER_ENV: NAME}
    assert harness_switch.key_parameter(env) == NAME
    with use_scope(WS_A):
        named = harness_switch.key_parameter(env)
    assert named == f'/voc/engineering-kiro/ws/{WS_A}/api-key'
    assert KEY_PARAMETER_RE.fullmatch(named)
    assert KEY_PARAMETER_RE.fullmatch('/b-voc/engineering-kiro/api-key')
    for other in (f'/voc/engineering-kiro/ws/{WS_A}/x/api-key', '/voc/engineering-kiro/ws/ws_bad/api-key',
                  '/voc/engineering/_kiro/api-key'):
        assert KEY_PARAMETER_RE.fullmatch(other) is None
