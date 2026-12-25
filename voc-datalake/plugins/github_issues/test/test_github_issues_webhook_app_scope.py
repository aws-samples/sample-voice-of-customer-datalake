"""The github_issues webhook's GitHub App secret per scope (8.00.00, W5b): an App made in a workspace keeps its
webhook secret under that workspace's own parameters (``/voc/engineering/ws/<ws>/_github-app/<id>/webhook``,
shared/engineering_parameters.py), read for a delivery on that workspace's own address only; the deployment's address
reads the deployment's App's, as before; no scope's secret is ever another's."""
import json
from unittest.mock import patch

import pytest
from test_github_issues_webhook_app import APP_ID, PREFIX, FakeSsm

from github_issues.webhook import handler

WS_A = "ws_01JDA7K3M9Q2R5T8V0W4X6Y1A1"
WS_B = "ws_01JDA7K3M9Q2R5T8V0W4X6Y1B2"
A_SECRET = "workspace-a-apps-secret"
DEPLOYMENT_SECRET = "the-deployments-apps-secret"


@pytest.fixture
def ssm(monkeypatch):
    monkeypatch.setenv(handler.APP_PARAMETER_PREFIX_ENV, PREFIX)
    fake = FakeSsm({
        f"/voc/engineering/ws/{WS_A}/_github-app/{APP_ID}/webhook": json.dumps({"webhook_secret": A_SECRET}),
        f"{PREFIX}{APP_ID}/webhook": json.dumps({"webhook_secret": DEPLOYMENT_SECRET}),
    })
    with patch.object(handler, "get_ssm_client", return_value=fake), patch.dict(handler._APP_SECRETS, clear=True):
        yield fake


def test_a_workspaces_app_secret_is_read_from_its_own_parameters(ssm):
    assert handler.app_webhook_secret(APP_ID, WS_A) == A_SECRET
    assert ssm.read == [f"/voc/engineering/ws/{WS_A}/_github-app/{APP_ID}/webhook"]


def test_the_deployments_address_reads_the_deployments_app_as_before(ssm):
    assert handler.app_webhook_secret(APP_ID) == DEPLOYMENT_SECRET
    assert ssm.read == [f"{PREFIX}{APP_ID}/webhook"]


@pytest.mark.usefixtures("ssm")
def test_another_workspace_has_no_secret_of_the_app_and_never_a_cached_one():
    assert handler.app_webhook_secret(APP_ID, WS_A) == A_SECRET
    assert handler.app_webhook_secret(APP_ID, WS_B) == ""   # (no fallback, and A's cached answer is never B's)
    assert handler.app_webhook_secret(APP_ID) == DEPLOYMENT_SECRET


def test_an_app_id_that_names_no_parameter_has_no_secret(ssm):
    assert handler.app_webhook_secret("../x", WS_A) == ""
    assert ssm.read == []
