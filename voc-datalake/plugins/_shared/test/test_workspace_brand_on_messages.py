"""A run or a delivery in a workspace carries the workspace's own brand, never the deployment's (8.00.00, G22;
shared/workspace_brand.py): its ``brand_name`` and so each plugin's ``brand_handles_matched`` are read from
``WS#{ws}#SETTINGS#brand`` / ``config``, or none when the workspace set none; a deployment-wide run keeps the
deployment's ``BRAND_NAME``. plugins/conftest.py stubs the read for every other plugin test; here it is the real one,
over a table double."""
from unittest.mock import MagicMock, patch

import pytest
from botocore.exceptions import ClientError

from _shared import base_ingestor, base_webhook
from _shared.test.ingestor_fixtures import ingestor_yielding
from _shared.test.workspace_fixtures import SCOPE, WS
from shared import workspace_brand
from shared.workspace_routing import RoutedWorkspace


@pytest.fixture
def brand_table(monkeypatch):
    """The real brand read in both base classes, over a voc-aggregates double holding the workspace's brand."""
    workspace_brand._cache.clear()
    monkeypatch.setattr(base_ingestor, 'workspace_brand_name', workspace_brand.workspace_brand_name)
    monkeypatch.setattr(base_webhook, 'workspace_brand_name', workspace_brand.workspace_brand_name)
    table = MagicMock()
    table.get_item.return_value = {'Item': {'pk': f'WS#{WS}#SETTINGS#brand', 'sk': 'config', 'brand_name': 'Initech'}}
    with patch('shared.engagement_config.get_aggregates_table', return_value=table):
        yield table
    workspace_brand._cache.clear()


@pytest.mark.usefixtures('ingestor_aws')
class TestAnIngestorRun:
    def test_in_a_workspace_takes_the_workspaces_own_brand(self, brand_table):
        ingestor = ingestor_yielding(scope=SCOPE)
        assert ingestor.brand_name == 'Initech'
        brand_table.get_item.assert_called_once()
        assert brand_table.get_item.call_args.kwargs['Key'] == {'pk': f'WS#{WS}#SETTINGS#brand', 'sk': 'config'}

    def test_deployment_wide_keeps_the_deployments_brand_and_reads_nothing(self, brand_table):
        assert ingestor_yielding(scope=None).brand_name == 'TestBrand'
        brand_table.get_item.assert_not_called()

    def test_a_workspace_with_no_brand_carries_none(self, brand_table):
        brand_table.get_item.return_value = {}
        assert ingestor_yielding(scope=SCOPE).brand_name == ''

    def test_a_failed_read_carries_none_and_the_run_goes_on(self, brand_table):
        brand_table.get_item.side_effect = ClientError({'Error': {'Code': 'ProvisionedThroughputExceededException'}},
                                                       'GetItem')
        assert ingestor_yielding(scope=SCOPE).brand_name == ''


@pytest.mark.usefixtures('webhook_aws')
class TestAWebhookDelivery:
    @staticmethod
    def _webhook(routed: RoutedWorkspace | None):
        from _shared.base_webhook import BaseWebhook

        class Webhook(BaseWebhook):
            def parse_webhook_payload(self, body, headers):
                del body, headers
                return []

        with patch('_shared.base_webhook._read_credentials', return_value={}):
            return Webhook(routed)

    def test_routed_to_a_workspace_takes_its_own_brand(self, brand_table):
        assert self._webhook(RoutedWorkspace(SCOPE)).brand_name == 'Initech'
        assert brand_table.get_item.call_args.kwargs['Key'] == {'pk': f'WS#{WS}#SETTINGS#brand', 'sk': 'config'}

    def test_on_the_deployments_address_keeps_the_deployments_brand(self, brand_table):
        assert self._webhook(None).brand_name == 'TestBrand'
        brand_table.get_item.assert_not_called()
