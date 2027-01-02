"""The github_issues webhook's GitHub App path (7.45.00): a delivery whose headers name the source's App is checked
against that App's own webhook secret (read from SSM), and only that one; the headers choose the secret, never admit a
delivery: a forged one is the bad signature's 401, and a secret that cannot be read refuses it too."""
import json
from unittest.mock import MagicMock, patch

import pytest
from github_fixtures import REPO, issue
from test_github_issues_webhook import SECRET, call, enqueued, github_webhook, sign

from _shared.test.webhook_fixtures import webhook_event
from github_issues.webhook import handler

APP_ID = "4242"
APP_SECRET = "the-apps-own-webhook-secret"
PREFIX = "/voc/engineering/_github-app/"


class FakeSsm:
    """SSM's GetParameter over ``values`` (name -> value); any other name is a ParameterNotFound."""

    def __init__(self, values: dict[str, str]):
        self.values = values
        self.read: list[str] = []

    def get_parameter(self, Name, WithDecryption):
        assert WithDecryption is True
        self.read.append(Name)
        if Name not in self.values:
            from botocore.exceptions import ClientError
            raise ClientError({"Error": {"Code": "ParameterNotFound"}}, "GetParameter")
        return {"Parameter": {"Value": self.values[Name]}}


@pytest.fixture
def ssm(monkeypatch):
    monkeypatch.setenv(handler.APP_PARAMETER_PREFIX_ENV, PREFIX)
    fake = FakeSsm({f"{PREFIX}{APP_ID}/webhook": json.dumps({"webhook_secret": APP_SECRET})})
    with patch.object(handler, "get_ssm_client", return_value=fake), patch.dict(handler._APP_SECRETS, clear=True):
        yield fake


def app_delivery(*, secret: str = APP_SECRET, target_type: str = "integration", target_id: str = APP_ID) -> dict:
    raw = json.dumps({"action": "opened", "issue": issue(7), "repository": {"full_name": REPO}}).encode()
    headers = {"X-GitHub-Event": "issues", "x-hub-signature-256": sign(raw, secret),
               "X-GitHub-Hook-Installation-Target-Type": target_type, "X-GitHub-Hook-Installation-Target-ID": target_id}
    return webhook_event(body=raw.decode(), headers=headers)


def test_the_apps_delivery_signed_with_its_own_secret_is_accepted(ssm):
    with github_webhook(github_app_id=APP_ID) as (webhook, sqs, _, _audit):
        status, body = call(webhook, app_delivery())
    assert (status, body["items_processed"]) == (200, 1)
    assert enqueued(sqs)[0]["id"] == "acme/Kiro#7"
    assert ssm.read == [f"{PREFIX}{APP_ID}/webhook"]


def test_a_delivery_for_a_repository_its_connection_configured_is_ingested(ssm):
    """7.50.02 (lambda/engineering/connectors/issues_sync.py): connecting a repository writes it after the
    administrator's own entries, signs the source in with the App and records it as managed; the App's delivery for it
    is then ingested in real time with no repository webhook, no token and no Data sources step."""
    configured = {"repos": f"kirodotdev/Kiro\n{REPO}", "repos_managed": REPO, "github_app_id": APP_ID,
                  "webhook_secret": "", "token": ""}
    with github_webhook(**configured) as (webhook, sqs, _, _audit):
        status, body = call(webhook, app_delivery())
    assert (status, body["items_processed"]) == (200, 1)
    assert enqueued(sqs)[0]["id"] == f"{REPO}#7"
    assert ssm.read == [f"{PREFIX}{APP_ID}/webhook"]


@pytest.mark.usefixtures("ssm")
def test_a_forged_app_header_with_the_repository_secrets_signature_is_401():
    with github_webhook(github_app_id=APP_ID) as (webhook, sqs, _, audit):
        status, body = call(webhook, app_delivery(secret=SECRET))
    assert (status, body) == (401, {"error": "Invalid signature"})
    sqs.send_message_batch.assert_not_called()
    assert audit.call_args.args[3]["reason"] == "bad_signature"


@pytest.mark.parametrize("headers", [{"target_id": "9999"}, {"target_type": "repository"}])
def test_a_delivery_naming_no_app_or_another_is_checked_against_the_repository_secret(ssm, headers):
    with github_webhook(github_app_id=APP_ID) as (webhook, _sqs, _, _audit):
        signed_by_app = call(webhook, app_delivery(**headers))[0]
        signed_by_repository = call(webhook, app_delivery(secret=SECRET, **headers))[0]
    assert (signed_by_app, signed_by_repository) == (401, 200)
    assert ssm.read == []


@pytest.mark.parametrize("stored", [{}, {f"{PREFIX}{APP_ID}/webhook": "not json"},
                                    {f"{PREFIX}{APP_ID}/webhook": json.dumps({"webhook_secret": ""})}])
def test_an_app_secret_that_cannot_be_read_refuses_the_delivery_never_falls_back(ssm, stored):
    ssm.values = stored
    with github_webhook(github_app_id=APP_ID) as (webhook, sqs, _, _audit):
        statuses = [call(webhook, app_delivery())[0], call(webhook, app_delivery(secret=SECRET))[0]]
    assert statuses == [401, 401]
    sqs.send_message_batch.assert_not_called()


def test_without_the_apps_parameters_named_the_app_path_refuses(ssm, monkeypatch):
    monkeypatch.delenv(handler.APP_PARAMETER_PREFIX_ENV)
    with github_webhook(github_app_id=APP_ID) as (webhook, _sqs, _, _audit):
        assert call(webhook, app_delivery())[0] == 401
    assert ssm.read == []


@pytest.mark.usefixtures("ssm")
def test_an_app_delivery_needs_no_repository_secret():
    with github_webhook(github_app_id=APP_ID, webhook_secret="") as (webhook, _sqs, _, _audit):
        assert call(webhook, app_delivery())[0] == 200


@pytest.mark.parametrize("app_id", ["", "none"])
def test_a_source_without_an_app_never_takes_the_app_path(ssm, app_id):
    with github_webhook(github_app_id=app_id) as (webhook, _sqs, _, _audit):
        assert call(webhook, app_delivery())[0] == 401
        assert call(webhook, app_delivery(secret=SECRET))[0] == 200
    assert ssm.read == []


def test_the_apps_secret_is_kept_for_a_while_and_never_logged(ssm, caplog):
    with github_webhook(github_app_id=APP_ID) as (webhook, _sqs, _, _audit):
        for _ in range(3):
            assert call(webhook, app_delivery())[0] == 200
    assert ssm.read == [f"{PREFIX}{APP_ID}/webhook"]
    assert APP_SECRET not in caplog.text


WS = "ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"


def _bare_webhook(*, routed_ws: str | None, owned: bool, asked: list) -> handler.GitHubIssuesWebhook:
    webhook = handler.GitHubIssuesWebhook.__new__(handler.GitHubIssuesWebhook)
    webhook.config = MagicMock(github_app_id=APP_ID)
    webhook.routed = None if routed_ws is None else MagicMock(ws=routed_ws)
    webhook._owns_app = lambda ws, app_id: asked.append((ws, app_id)) or owned
    return webhook


def _on_workspace(event: dict) -> dict:
    """``event`` as delivered on ``/webhooks/github_issues/{ws}``."""
    return {**event, "pathParameters": {"ws": WS}}


@pytest.mark.parametrize(("owned", "expected"), [(True, APP_ID), (False, None)])
def test_on_a_workspaces_route_the_app_path_is_taken_only_for_the_workspaces_own_app(owned, expected):
    """8.00.00: an App made in a workspace has its hook on ``/webhooks/github_issues/{ws}``, so its delivery there is
    the App's, once the App is that workspace's own (a workspace admin could type another workspace's App id)."""
    asked: list = []
    webhook = _bare_webhook(routed_ws=WS, owned=owned, asked=asked)
    assert webhook._app_delivery(_on_workspace(app_delivery())) == expected
    assert asked == [(WS, APP_ID)]


def test_on_a_workspaces_route_that_routes_nowhere_the_app_path_is_never_taken():
    asked: list = []
    webhook = _bare_webhook(routed_ws=None, owned=True, asked=asked)
    assert webhook._app_delivery(_on_workspace(app_delivery())) is None
    assert asked == []


@pytest.mark.parametrize("headers", [{"target_id": "9999"}, {"target_type": "repository"}])
def test_headers_naming_no_app_or_another_never_ask_the_owner(headers):
    asked: list = []
    webhook = _bare_webhook(routed_ws=WS, owned=True, asked=asked)
    assert webhook._app_delivery(_on_workspace(app_delivery(**headers))) is None
    assert asked == []


def test_on_the_deployments_address_the_owner_is_never_asked():
    """The path decides, not how the delivery was routed (7.465.00: the deployment's address routed into default by
    M3's mark keeps the App path, as before 8.00.00)."""
    asked: list = []
    webhook = _bare_webhook(routed_ws=WS, owned=False, asked=asked)
    assert webhook._app_delivery(app_delivery()) == APP_ID
    assert asked == []
