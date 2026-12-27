"""shared/leases.py and shared/shared_secret_writes.py (8.00.00, G157): a check and its write no longer race.

The lease's rows in a moto voc-aggregates; the shared secret in moto's Secrets Manager. Before 8.00.00 two saves of the
shared secret that read the same version each put back what they read (the second dropped the first's change), and
nothing held two administrator changes apart."""
from __future__ import annotations

import json
import re
from collections.abc import Callable, Iterator
from typing import Any

import boto3
import pytest
from moto import mock_aws

from shared import leases
from shared.aws import put_secret_json
from shared.exceptions import ConflictError
from shared.shared_secret_writes import BUSY, merged
from shared.test.moto_tables import create_pk_sk_table
from shared.workspace_plugin_store import SharedSecretStore, StoreClients

SECRET = 'voc/api-credentials-test'


@pytest.fixture
def world() -> Iterator[tuple[Any, Any]]:
    """(voc-aggregates, the Secrets Manager client with the shared secret made)."""
    with mock_aws():
        table = create_pk_sk_table('test-aggregates', boto3.resource('dynamodb', region_name='us-east-1'))
        client = boto3.client('secretsmanager', region_name='us-east-1')
        client.create_secret(Name=SECRET, SecretString=json.dumps({'webscraper_configs': '[]', 'a_token': 't0'}))
        yield table, client


def _store(world: tuple[Any, Any], put: Callable[[Any, str, dict], str | None] = put_secret_json) -> SharedSecretStore:
    table, client = world
    return SharedSecretStore(StoreClients(SECRET, client, None, put, lambda: table))


def _stored(client: Any) -> dict:
    return json.loads(client.get_secret_value(SecretId=SECRET)['SecretString'])


class TestTheLease:
    def test_one_holder_at_a_time_then_the_next(self, world):
        table, _ = world
        first = leases.take(table, 'admin_membership', busy='busy')
        with pytest.raises(ConflictError, match='busy'):
            leases.take(table, 'admin_membership', busy='busy')
        # (another name is another lease)
        leases.take(table, 'shared_secret', busy='busy')
        leases.release(table, 'admin_membership', first)
        assert leases.take(table, 'admin_membership', busy='busy') != first

    def test_a_dead_holders_lease_is_taken_over_once_it_expires_and_its_release_never_frees_the_next(self, world):
        table, _ = world
        dead = leases.take(table, 'admin_membership', busy='busy', clock=lambda: 1_000)
        late = 1_000 + leases.LEASE_SECONDS + 1
        successor = leases.take(table, 'admin_membership', busy='busy', clock=lambda: late)
        leases.release(table, 'admin_membership', dead, clock=lambda: late)   # (the dead holder wakes up)
        with pytest.raises(ConflictError):
            leases.take(table, 'admin_membership', busy='busy', clock=lambda: late)
        leases.release(table, 'admin_membership', successor, clock=lambda: late)
        leases.take(table, 'admin_membership', busy='busy', clock=lambda: late)

    def test_the_row_is_kept_released_never_deleted(self, world):
        table, _ = world
        leases.release(table, 'admin_membership', leases.take(table, 'admin_membership', busy='busy'))
        row = table.get_item(Key=leases.lease_key('admin_membership'))['Item']
        assert (row['pk'], row['holder'], row['expires_epoch']) == ('LEASE#admin_membership', '', 0)

    @pytest.mark.parametrize('name', ['', 'a#b'])
    def test_a_name_is_a_plain_word(self, name):
        with pytest.raises(ValueError, match=r'^a lease name is a plain word$'):
            leases.lease_key(name)


class TestMerged:
    def test_each_side_keeps_its_own_keys(self):
        base = {'a': '1', 'b': '1', 'gone': 'x'}
        assert merged(base, {'a': '2', 'b': '1'}, {'a': '1', 'b': '3', 'gone': 'x', 'new': 'n'}) == {
            'a': '2', 'b': '3', 'new': 'n'}

    def test_a_key_both_changed_to_the_same_value_is_no_conflict(self):
        assert merged({'a': '1'}, {'a': '2'}, {'a': '2'}) == {'a': '2'}

    @pytest.mark.parametrize(('ours', 'theirs'), [({'a': '2'}, {'a': '3'}), ({}, {'a': '3'}), ({'a': '2'}, {})])
    def test_a_key_both_changed_otherwise_is_a_conflict(self, ours, theirs):
        with pytest.raises(ConflictError, match='changed by another save'):
            merged({'a': '1'}, ours, theirs)


class TestTwoSavesOfTheSharedSecret:
    def test_two_saves_that_read_the_same_version_both_stand(self, world):
        """The lost update: before 8.00.00 the second save put back the token the first had just replaced."""
        first, second = _store(world), _store(world)
        mine, theirs = first.read(), second.read()
        mine['a_token'] = 't1'
        first.write(mine)
        theirs['webscraper_configs'] = '[{"id": "s1"}]'
        second.write(theirs)
        assert _stored(world[1]) == {'webscraper_configs': '[{"id": "s1"}]', 'a_token': 't1'}

    def test_a_save_over_a_key_another_save_changed_since_is_refused_and_writes_nothing(self, world):
        first, second = _store(world), _store(world)
        mine, theirs = first.read(), second.read()
        mine['webscraper_configs'] = '[{"id": "s1"}]'
        first.write(mine)
        theirs['webscraper_configs'] = '[{"id": "s2"}]'
        with pytest.raises(ConflictError, match='changed by another save'):
            second.write(theirs)
        assert _stored(world[1])['webscraper_configs'] == '[{"id": "s1"}]'

    def test_a_store_saves_twice_on_what_it_wrote(self, world):
        store = _store(world)
        secrets = store.read()
        secrets['a_token'] = 't1'
        store.write(secrets)
        secrets['a_token'] = 't2'
        store.write(secrets)
        assert _stored(world[1])['a_token'] == 't2'

    def test_a_save_while_another_holds_the_lease_is_refused_and_writes_nothing(self, world):
        table, client = world
        store = _store(world)
        secrets = store.read()
        leases.take(table, 'shared_secret', busy='busy')
        secrets['a_token'] = 't1'
        with pytest.raises(ConflictError, match=re.escape(BUSY)):
            store.write(secrets)
        assert _stored(client)['a_token'] == 't0'

    def test_a_save_outside_the_lease_landing_between_the_check_and_the_write_stands_beside_it(self, world):
        """The engineering issues config writes the secret without the lease: when it lands between this save's check
        and its write, both changes are written."""
        client = world[1]
        landed: list[str] = []

        def racing_put(secrets_client: Any, secret_id: str, secrets: dict) -> str | None:
            if not landed:
                stored = _stored(client)
                landed.append(client.put_secret_value(SecretId=secret_id, SecretString=json.dumps(
                    {**stored, 'github_issues_repos': '["example/app"]'}))['VersionId'])
            return put_secret_json(secrets_client, secret_id, secrets)

        store = _store(world, racing_put)
        secrets = store.read()
        secrets['a_token'] = 't1'
        store.write(secrets)
        assert _stored(client) == {'webscraper_configs': '[]', 'a_token': 't1', 'github_issues_repos': '["example/app"]'}

    def test_a_save_outside_the_lease_of_the_same_key_is_put_back_and_this_one_refused(self, world):
        client = world[1]
        landed: list[str] = []

        def racing_put(secrets_client: Any, secret_id: str, secrets: dict) -> str | None:
            if not landed:
                landed.append(client.put_secret_value(SecretId=secret_id, SecretString=json.dumps(
                    {**_stored(client), 'a_token': 'theirs'}))['VersionId'])
            return put_secret_json(secrets_client, secret_id, secrets)

        store = _store(world, racing_put)
        secrets = store.read()
        secrets['a_token'] = 'mine'
        with pytest.raises(ConflictError, match='changed by another save'):
            store.write(secrets)
        assert _stored(client)['a_token'] == 'theirs'
