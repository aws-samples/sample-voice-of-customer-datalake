"""scripts/workspaces/review_link_registry_ttl_backfill.py (8.01.00, G78): a review link registry row written before
8.01.00 gets a ``ttl`` a month past its link's (a month from now once its link row is gone), in the deployment's and
each workspace's registry; dry by default, idempotent, a marker row and the link rows untouched (moto)."""
from __future__ import annotations

from collections.abc import Iterator
from typing import Any, Final

import boto3
import pytest
from moto import mock_aws

from shared import document_share as ds
from shared.project_keys import deployment_link_registry_key, review_link_key, review_link_registry_key
from shared.test.migrate_scripts import loaded_script
from shared.test.moto_tables import create_pk_sk_table
from shared.test.repo_paths import repo_root
from shared.ws_repo import WorkspaceScope

NOW: Final = 1_800_000_000
LINK_TTL: Final = 1_790_000_000
A: Final = WorkspaceScope('ws_01JZ0000000000000000000000')
LIVE, GONE, BARE = 'shr_' + 'a' * 32, 'shr_' + 'b' * 32, 'shr_' + 'c' * 32


@pytest.fixture(scope='module')
def command():
    yield from loaded_script('review_link_registry_ttl_backfill',
                             repo_root() / 'scripts' / 'workspaces' / 'review_link_registry_ttl_backfill.py',
                             ('script_paths',))


@pytest.fixture
def table() -> Iterator[Any]:
    with mock_aws():
        yield create_pk_sk_table('test-projects', boto3.resource('dynamodb', region_name='us-east-1'))


def _seed(table: Any) -> dict[str, dict[str, str]]:
    """The deployment's live link (its row with a ttl) and a link whose row is gone; A's live link and a link whose
    row has no ttl; the registry's marker row."""
    keys = {'dep_live': deployment_link_registry_key(LIVE), 'dep_gone': deployment_link_registry_key(GONE),
            'ws_live': review_link_registry_key(LIVE, workspace=A), 'ws_bare': review_link_registry_key(BARE, workspace=A)}
    for key in keys.values():
        table.put_item(Item={**key, 'project_id': 'proj_1', 'series_id': 's1', 'created_at': '2026-01-01'})
    table.put_item(Item={**review_link_key(LIVE, workspace=None), 'share_id': LIVE, 'ttl': LINK_TTL})
    table.put_item(Item={**review_link_key(LIVE, workspace=A), 'share_id': LIVE, 'ttl': LINK_TTL})
    table.put_item(Item={**review_link_key(BARE, workspace=A), 'share_id': BARE})
    table.put_item(Item={'pk': 'DOCSHARE_IDS', 'sk': 'MIGRATION#review_registries', 'at': '2026-01-01'})
    return keys


def _ttl(table: Any, key: dict[str, str]) -> Any:
    return table.get_item(Key=key)['Item'].get('ttl')


def test_a_dry_run_counts_and_writes_nothing(command, table):
    keys = _seed(table)
    report = command.run(table, apply=False, now=NOW)
    assert (report.rows, report.from_link, report.link_gone, report.left) == (4, 2, 1, 1)
    assert [_ttl(table, key) for key in keys.values()] == [None] * 4


def test_an_apply_sets_each_ttl_and_a_rerun_reads_nothing(command, table):
    keys = _seed(table)

    report = command.run(table, apply=True, now=NOW)

    assert (report.from_link, report.link_gone, report.left) == (2, 1, 1)
    assert {name: _ttl(table, key) for name, key in keys.items()} == {
        'dep_live': LINK_TTL + ds.REGISTRY_KEPT_AFTER_LINK_SECONDS,
        'dep_gone': NOW + ds.REGISTRY_KEPT_AFTER_LINK_SECONDS,
        'ws_live': LINK_TTL + ds.REGISTRY_KEPT_AFTER_LINK_SECONDS,
        'ws_bare': None}
    assert _ttl(table, review_link_key(LIVE, workspace=None)) == LINK_TTL
    assert 'ttl' not in table.get_item(Key={'pk': 'DOCSHARE_IDS', 'sk': 'MIGRATION#review_registries'})['Item']
    again = command.run(table, apply=True, now=NOW)
    assert (again.rows, again.left) == (1, 1)
