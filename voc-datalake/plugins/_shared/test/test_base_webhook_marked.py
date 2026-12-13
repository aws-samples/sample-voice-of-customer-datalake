"""plugins/_shared/base_webhook.py ``_marked_delivery``: a delivery on the deployment's address reads M3's mark
(7.465.00). Its two edges the github_issues tests do not reach: no voc-workspaces configured, and a failed read of
the freeze row; and (7.586.00) that the rule it reads by is shared's ``route_marked``."""
from __future__ import annotations

from typing import Any
from unittest.mock import patch

import pytest
from botocore.exceptions import ClientError

from _shared import base_webhook
from shared.workspace_routing import Unroutable

WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'


class _Workspaces:
    """voc-workspaces' mark (naming ``WS``) and a freeze read that fails."""

    def get_item(self, Key: dict, **_read: Any) -> dict:
        if Key == {'pk': 'MIGRATION#mark', 'sk': 'mark'}:
            return {'Item': {**Key, 'migrated_to': WS}}
        if Key == {'pk': 'MIGRATION#freeze', 'sk': 'freeze'}:
            raise ClientError({'Error': {'Code': 'ProvisionedThroughputExceededException'}}, 'GetItem')
        return {}


def test_with_no_workspaces_table_the_address_is_the_deployments():
    with patch.object(base_webhook, 'get_workspaces_table', return_value=None):
        assert base_webhook._marked_delivery() == (False, None)


def test_a_failed_read_of_the_freeze_row_raises_never_read_as_open():
    """A mark with a freeze read that fails is never routed (into a default that may still be read-only) nor served
    deployment-wide: it raises, for the plugin's 500."""
    with patch.object(base_webhook, 'get_workspaces_table', return_value=_Workspaces()), pytest.raises(ClientError):
        base_webhook._marked_delivery()


class _MalformedMark:
    """voc-workspaces' mark naming no workspace id, and no freeze row (writes open)."""

    def get_item(self, Key: dict, **_read: Any) -> dict:
        if Key == {'pk': 'MIGRATION#mark', 'sk': 'mark'}:
            return {'Item': {**Key, 'migrated_to': 'not-a-workspace'}}
        return {}


@pytest.mark.parametrize(('raised', 'delivery'), [(None, (False, None)), (Unroutable, (True, None))],
                         ids=['not-moved', 'routes-nowhere'])
def test_the_old_address_is_told_by_shareds_route_marked(raised, delivery):
    """7.586.00 (the route split's slice C3): the mark's rule is shared/workspace_routing.py ``route_marked``, the
    email intake's too; the webhook keeps its plugin check after it. ``route_marked`` answers None (not moved) or
    raises ``Unroutable``."""
    table = _MalformedMark()
    with patch.object(base_webhook, 'get_workspaces_table', return_value=table), \
            patch.object(base_webhook, 'route_marked', side_effect=raised, return_value=None) as route:
        assert base_webhook._marked_delivery() == delivery
    route.assert_called_once_with(table)


def test_a_mark_naming_no_workspace_refuses_once_writes_open_never_the_deployments():
    """deployment_moved reads any mark row as moved (never fail open): a delivery then is refused, not served
    deployment-wide (7.465.00's carry)."""
    with patch.object(base_webhook, 'get_workspaces_table', return_value=_MalformedMark()):
        assert base_webhook._marked_delivery() == (True, None)
