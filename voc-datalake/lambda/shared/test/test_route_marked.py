"""``shared/workspace_routing.py`` ``route_marked`` (7.586.00, the route split's slice C3): where a delivery to the
deployment's own address goes once M3's cut-over marked the move, lifted from the webhooks' ``_marked_delivery``
(plugins/_shared/base_webhook.py) for the email intake too. None while the deployment has not moved (no mark row, or
the freeze row still standing); default's ``RoutedWorkspace`` once moved (a mark row naming an active workspace, no
freeze row); ``Unroutable`` once writes open for a mark naming no workspace id or a default missing or not active. The
mark first, the freeze row only when a mark exists, default's ``META`` only when writes are open; a failed read
raises, never read as not moved."""
from __future__ import annotations

from collections.abc import Iterator
from typing import Any

import pytest
from botocore.exceptions import ClientError
from moto import mock_aws

from shared.migration_freeze import FREEZE_KEY
from shared.migration_mark import MARK_KEY, MIGRATED_TO
from shared.test.moto_tables import create_pk_sk_table
from shared.workspace_routing import RoutedWorkspace, Unroutable, route_marked
from shared.ws_repo import WorkspaceScope

DEFAULT = 'ws_01M9ARCS2EFQAKPB5HH2WG2Q6T'
META = {'pk': f'WS#{DEFAULT}', 'sk': 'META'}


class _Reads:
    """voc-workspaces behind a recorder of the keys read (each GetItem's ``Key``), one key's read failing."""

    def __init__(self, table: Any, failing: dict[str, str] | None = None) -> None:
        self._table = table
        self._failing = failing
        self.keys: list[dict[str, str]] = []

    def get_item(self, *, Key: dict[str, str], **kwargs: Any) -> dict:
        self.keys.append(Key)
        if Key == self._failing:
            raise ClientError({'Error': {'Code': 'ProvisionedThroughputExceededException'}}, 'GetItem')
        return self._table.get_item(Key=Key, **kwargs)


@pytest.fixture(name='workspaces')
def workspaces_table() -> Iterator[Any]:
    with mock_aws():
        table = create_pk_sk_table('voc-workspaces')
        table.put_item(Item={**META, 'slug': 'default', 'status': 'active'})
        yield table


def test_with_no_mark_the_deployment_has_not_moved_and_only_the_mark_is_read(workspaces):
    reads = _Reads(workspaces)
    assert route_marked(reads) is None
    assert reads.keys == [MARK_KEY]


def test_once_moved_the_address_is_defaults_read_from_its_own_meta(workspaces):
    workspaces.put_item(Item={**MARK_KEY, MIGRATED_TO: DEFAULT})
    reads = _Reads(workspaces)
    assert route_marked(reads) == RoutedWorkspace(WorkspaceScope(DEFAULT))
    assert reads.keys == [MARK_KEY, FREEZE_KEY, META]


@pytest.mark.parametrize('marked', [DEFAULT, 'not-a-workspace', None], ids=['default', 'malformed', 'no-workspace'])
def test_while_the_freeze_stands_the_deployment_has_not_moved_and_default_is_not_read(workspaces, marked):
    workspaces.put_item(Item={**MARK_KEY, **({} if marked is None else {MIGRATED_TO: marked})})
    workspaces.put_item(Item={**FREEZE_KEY, 'holder': 'migration-m3-run1'})
    reads = _Reads(workspaces)
    assert route_marked(reads) is None
    assert reads.keys == [MARK_KEY, FREEZE_KEY]


@pytest.mark.parametrize('marked', ['not-a-workspace', None, 7], ids=['malformed', 'no-workspace', 'not-a-string'])
def test_once_writes_open_a_mark_naming_no_workspace_routes_nowhere(workspaces, marked):
    workspaces.put_item(Item={**MARK_KEY, **({} if marked is None else {MIGRATED_TO: marked})})
    with pytest.raises(Unroutable):
        route_marked(workspaces)


@pytest.mark.parametrize('meta', [None, 'deleting'], ids=['missing', 'not-active'])
def test_once_moved_a_default_missing_or_not_active_routes_nowhere(workspaces, meta):
    workspaces.put_item(Item={**MARK_KEY, MIGRATED_TO: DEFAULT})
    if meta is None:
        workspaces.delete_item(Key=META)
    else:
        workspaces.put_item(Item={**META, 'slug': 'default', 'status': meta})
    with pytest.raises(Unroutable):
        route_marked(workspaces)


@pytest.mark.parametrize('failing', [MARK_KEY, FREEZE_KEY, META], ids=['mark', 'freeze', 'meta'])
def test_a_read_that_fails_raises_never_read_as_not_moved(workspaces, failing):
    workspaces.put_item(Item={**MARK_KEY, MIGRATED_TO: DEFAULT})
    with pytest.raises(ClientError):
        route_marked(_Reads(workspaces, failing))
