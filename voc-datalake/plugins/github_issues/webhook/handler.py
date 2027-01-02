"""
GitHub Issues Webhook — real-time ``issues`` and ``issue_comment`` deliveries.

The route is public (GitHub cannot present a Cognito token), so the request is
authenticated here, BEFORE anything is parsed or enqueued:

* the raw body must be at most ``MAX_BODY_BYTES`` (413 otherwise);
* ``X-Hub-Signature-256`` must be present and equal, under a constant-time
  compare, to ``sha256=`` + HMAC-SHA256(body, ``webhook_secret``) (401 otherwise);
* no configured ``webhook_secret`` means every delivery is refused (503) —
  fail closed, never "accept unsigned";
* a delivery of the source's GitHub App (7.45.00: its
  ``X-GitHub-Hook-Installation-Target-Type`` is ``integration`` and its
  ``X-GitHub-Hook-Installation-Target-ID`` is the source's ``github_app_id``) is
  checked against that App's own webhook secret instead, read from its SSM
  parameter (``{GITHUB_APP_PARAMETER_PREFIX}<app_id>/webhook``, kept five
  minutes; the variable is set only where the engineering agents are deployed
  too). The headers only choose the secret: the signature must still match it,
  and a secret that cannot be read refuses the delivery (401). A delivery whose
  headers name no App, or another one, is checked against ``webhook_secret``.

``POST /webhooks/github_issues/{ws}`` is a workspace's own endpoint
(``_shared/base_webhook.py``): the secret, the repos and the labels come from
that workspace's credentials parameter of this plugin (decision 19), and a workspace that routes nowhere or has no
``webhook_secret`` gets the bad signature's 401, after the body checks. Since 8.00.00 an App made in a workspace has
its hook there (engineering/connectors/github_apps.py ``hook_url``): a delivery whose headers name the workspace's own
configured ``github_app_id`` is checked against that App's secret, and only once the App is the workspace's own (its
App row in the workspace's connections partition of voc-agents, ``workspace_owns_app``, read once the body checks
pass; a workspace admin could type another workspace's App id), else against the workspace's ``webhook_secret``. No
answer says which: a forged, unowned or unreadable App is the bad signature's 401.

A verified delivery is mapped by the same ``_shared/github_mapping.py`` the
ingestor uses, so a pushed issue and a later poll of it produce one item id and
the processor keeps one item, refreshed in place by whichever copy is newer
(``labeled`` / ``closed`` / ``edited`` … deliveries are how a change arrives in
real time; see ``shared/source_updates.py``). Deliveries for a repo that is not configured, for
pull requests, bot comments, deletions or other event types are acknowledged
(200) and dropped.

While M3's freeze stands, a verified delivery to ``/webhooks/github_issues`` (the deployment's) answers the retryable
503 of ``_shared/base_webhook.py`` (``deployment_moving``, ``Retry-After``), after the checks above, so an
unauthenticated request still learns nothing. GitHub does not redeliver it by itself: the operator redelivers that
window's deliveries from the App's or the hook's recent deliveries once writes open (docs/multi-workspace.md, "The
public intake during the freeze"); the scheduled poll also picks the issues up, but only where its schedule is on
(it ships off).
"""

import base64
import hashlib
import hmac
import json
import os
import sys
import time
from collections.abc import Callable
from typing import Any

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from botocore.exceptions import BotoCoreError, ClientError

from _shared.audit import emit_audit_event
from _shared.base_webhook import BaseWebhook, delivery_workspace, logger, metrics, on_workspace_path, tracer
from _shared.github_config import GitHubSourceConfig
from _shared.github_mapping import (
    comment_item,
    is_bot,
    is_pull_request,
    issue_item,
    issue_labels,
    refresh_only,
)
from shared.aws import get_dynamodb_resource, get_ssm_client
from shared.engineering_parameters import app_parameter_under
from shared.invocation_cost import measure_invocation_cost
from shared.workspace_routing import RoutedWorkspace

#: GitHub caps deliveries at 25 MB, but an issue or comment event is a few KB;
#: anything near this is not a delivery this plugin needs to read.
MAX_BODY_BYTES = 1_000_000
SIGNATURE_PREFIX = "sha256="
#: The key the HMAC is computed with when a delivery has no secret to check (``signature_matches``): random per
#: container, never a secret of anyone's, and the answer is refused whatever it computes.
_NO_SECRET_KEY = os.urandom(32)
_IGNORED_ACTIONS = frozenset({"deleted", "transferred", "pinned", "unpinned", "locked", "unlocked"})
#: The deployment's GitHub Apps' parameters (``/[<prefix>-]voc/engineering/_github-app/``), set only with the engineering
#: agents on; this role may read each App's ``…/webhook`` parameter and nothing else of them.
APP_PARAMETER_PREFIX_ENV = "GITHUB_APP_PARAMETER_PREFIX"
#: How long a read App secret is kept in this container (a replaced App reaches it within this).
APP_SECRET_SECONDS = 300
_TARGET_TYPE = "x-github-hook-installation-target-type"
_TARGET_ID = "x-github-hook-installation-target-id"
#: (workspace id or None for the deployment's address, App id) -> (until when, its webhook secret).
_APP_SECRETS: dict[tuple[str | None, str], tuple[float, str]] = {}
#: voc-agents, where each scope's GitHub Apps are rows (engineering/connectors/app_tokens.py ``APP_OWNERS_TABLE_ENV``):
#: named only where the webhook role may read an App row's key and ``removed`` (a GetItem with that projection).
APP_OWNERS_TABLE_ENV = "ENGINEERING_CONNECTIONS_TABLE"
#: An App row's keys (LOCKSTEP with engineering/connectors/connections.py ``partition`` and github_apps.py
#: ``APP_ROW_PREFIX``; pinned by the tests).
CONNECTIONS_PARTITION_PREFIX = "CONNECTIONS#"
APP_ROW_PREFIX = "GITHUB_APP#"
#: How long an ownership answer is kept in this container (a removed App's parameters go first, so its secret stops
#: opening anything sooner), and the most (workspace, App) answers kept: a full cache starts again empty.
APP_OWNER_SECONDS = 60
MAX_APP_OWNERS = 256
#: (workspace id, App id) -> (until when, whether the App is the workspace's own).
_APP_OWNERS: dict[tuple[str, str], tuple[float, bool]] = {}


def workspace_owns_app(ws: str, app_id: str) -> bool:
    """Whether GitHub App ``app_id`` is workspace ``ws``'s own: its App row in ``CONNECTIONS#<ws>`` of voc-agents, not
    removed (the check engineering/connectors/app_tokens.py ``app_belongs_to`` makes for the ingestor's sign-in). False
    when no table is named or the read fails (fail closed: the delivery is then checked against the workspace's own
    ``webhook_secret``); a failed read is not kept."""
    table_name = os.environ.get(APP_OWNERS_TABLE_ENV, "")
    if not table_name:
        return False
    held = _APP_OWNERS.get((ws, app_id))
    if held is not None and time.monotonic() < held[0]:
        return held[1]
    try:
        item = get_dynamodb_resource().Table(table_name).get_item(
            Key={"pk": f"{CONNECTIONS_PARTITION_PREFIX}{ws}", "sk": f"{APP_ROW_PREFIX}{app_id}"},
            ConsistentRead=True, ProjectionExpression="pk, #removed", ExpressionAttributeNames={"#removed": "removed"},
        ).get("Item")
    except (ClientError, BotoCoreError) as error:
        logger.warning(f"github_issues webhook: the GitHub App's owner could not be read ({type(error).__name__})")
        return False
    owned = isinstance(item, dict) and item.get("removed") is not True
    if len(_APP_OWNERS) >= MAX_APP_OWNERS:
        _APP_OWNERS.clear()
    _APP_OWNERS[(ws, app_id)] = (time.monotonic() + APP_OWNER_SECONDS, owned)
    return owned


def app_webhook_secret(app_id: str, workspace_id: str | None = None) -> str:
    """The webhook secret of GitHub App ``app_id``, or "" when none can be read (no prefix, no parameter, a value off
    its shape): the delivery is then refused. Never logged. ``workspace_id``: the workspace whose own address the
    delivery came in on (8.00.00: an App made there has its parameters under the workspace's own segment,
    shared/engineering_parameters.py ``app_parameter_under``; None, the deployment's address: the deployment's App's,
    as before). No fallback: another scope's App has no secret here."""
    prefix = os.environ.get(APP_PARAMETER_PREFIX_ENV, "")
    held = _APP_SECRETS.get((workspace_id, app_id))
    if held is not None and time.monotonic() < held[0]:
        return held[1]
    if not prefix:
        return ""
    try:
        name = app_parameter_under(prefix, app_id, "webhook", workspace_id)
        value = get_ssm_client().get_parameter(Name=name, WithDecryption=True)
        secret = json.loads(value["Parameter"]["Value"]).get("webhook_secret")
    except (ClientError, BotoCoreError, KeyError, ValueError, TypeError, AttributeError) as error:
        logger.warning(f"github_issues webhook: the GitHub App's webhook secret could not be read ({type(error).__name__})")
        return ""
    if not isinstance(secret, str) or not secret:
        return ""
    _APP_SECRETS[(workspace_id, app_id)] = (time.monotonic() + APP_SECRET_SECONDS, secret)
    return secret


def _response(status: int, body: dict) -> dict:
    return {"statusCode": status, "body": json.dumps(body)}


def _raw_body(event: dict) -> bytes:
    body = event.get("body") or ""
    if event.get("isBase64Encoded"):
        return base64.b64decode(body)
    return body.encode("utf-8") if isinstance(body, str) else b""


def _header(headers: object, name: str) -> str | None:
    """A request header by lower-case *name* (API Gateway preserves the sender's case)."""
    items = headers.items() if isinstance(headers, dict) else ()
    return next((v for k, v in items if isinstance(k, str) and k.lower() == name), None)


def _names_app(headers: object, app_id: str) -> bool:
    """Whether a delivery's headers say it is GitHub App ``app_id``'s (they choose a secret, never admit a delivery)."""
    if (_header(headers, _TARGET_TYPE) or "").strip().lower() != "integration":
        return False
    return (_header(headers, _TARGET_ID) or "").strip() == app_id


def signature_matches(secret: str, body: bytes, signature: str | None) -> bool:
    """Constant-time check of GitHub's ``X-Hub-Signature-256`` over the exact body bytes.

    With no secret (a workspace that routes nowhere, one whose parameter holds no ``webhook_secret``, an App secret
    that cannot be read) the HMAC is still computed over the body, with ``_NO_SECRET_KEY``, and compared, then
    refused (8.00.00): the work a signed delivery costs depends on its body alone, so the answer's time does not say
    whether the workspace routes anywhere (a 1 MB body costs milliseconds of HMAC, which a missing secret used to
    skip). A delivery with no ``sha256=`` signature at all is refused at once whatever the workspace: that depends on
    the request alone."""
    if not signature or not signature.startswith(SIGNATURE_PREFIX):
        return False
    key = secret.encode("utf-8") if secret else _NO_SECRET_KEY
    expected = SIGNATURE_PREFIX + hmac.new(key, body, hashlib.sha256).hexdigest()
    matches = hmac.compare_digest(expected.encode("utf-8"), signature.strip().encode("utf-8"))
    return bool(secret) and matches


class GitHubIssuesWebhook(BaseWebhook):
    """Verifies, maps and enqueues one GitHub delivery."""

    def __init__(self, routed: RoutedWorkspace | None = None, *, refused: bool = False,
                 owns_app: Callable[[str, str], bool] | None = None):
        super().__init__(routed, refused=refused)
        # Never logged, never echoed in a response.
        self._webhook_secret = str(self.secrets.get("webhook_secret", "")).strip()
        self.config = GitHubSourceConfig.from_secrets(self.secrets)
        #: Whether an App is a workspace's own (``workspace_owns_app``; tests inject one).
        self._owns_app = owns_app or workspace_owns_app

    def _app_delivery(self, event: dict) -> str | None:
        """The source's GitHub App id when the delivery's headers say it is that App's, else None. On the deployment's
        address whatever routed it (once M3's mark routes that address into default, the App's deliveries there still
        are); on ``/webhooks/github_issues/{ws}`` (8.00.00) only when the App is that workspace's own
        (``workspace_owns_app``: a GetItem, so this is asked once the body checks pass). Only which secret checks it:
        the signature must still match that App's secret."""
        app_id = self.config.github_app_id
        if not app_id or not _names_app(event.get("headers"), app_id):
            return None
        if not on_workspace_path(event):
            return app_id
        routed = self.routed
        return app_id if routed is not None and self._owns_app(routed.ws, app_id) else None

    def _delivery_secret(self, event: dict) -> str:
        """The secret the delivery's signature is checked against: its App's (``_app_delivery``; "" when it cannot be
        read; a workspace's own App's from that workspace's parameters), else the source's ``webhook_secret``."""
        app_id = self._app_delivery(event)
        if app_id is None:
            return self._webhook_secret
        workspace_id = self.routed.ws if on_workspace_path(event) and self.routed is not None else None
        return app_webhook_secret(app_id, workspace_id)

    def rejection(self, event: dict) -> dict | None:
        """The refusal for an unauthenticated or oversized request, else None.

        Deployment-wide (``/webhooks/github_issues``) as before: no secret 503 first. On a workspace's route
        (``/webhooks/github_issues/{ws}``) the body is checked first, so its 400 and 413 depend on the body alone,
        then a workspace that routes nowhere, one with no webhook secret and a bad signature all get the same 401:
        no answer says whether the workspace exists or has the plugin. A delivery of the source's GitHub App
        (``_app_delivery``: on a workspace's route only the workspace's own App, asked after the body checks) is
        checked against the App's own secret: one that cannot be read is the bad signature's 401.
        """
        client_ip = self._extract_client_ip(event)
        if not self.on_workspace_route and not self._webhook_secret and self._app_delivery(event) is None:
            reason, response = "not_configured", _response(503, {"error": "Webhook not configured"})
        else:
            try:
                body = _raw_body(event)
            except (ValueError, TypeError):
                body = None
            if body is None:
                reason, response = "bad_encoding", _response(400, {"error": "Invalid body"})
            elif len(body) > MAX_BODY_BYTES:
                reason, response = "too_large", _response(413, {"error": "Payload too large"})
            elif not signature_matches(self._delivery_secret(event), body,
                                       _header(event.get("headers"), "x-hub-signature-256")):
                # A refused delivery holds no secret, so it fails here too.
                reason, response = "bad_signature", _response(401, {"error": "Invalid signature"})
            else:
                return None
        emit_audit_event("webhook.rejected", self.source_platform, False, {"reason": reason, "ip_address": client_ip})
        metrics.add_metric(name="WebhookRejected", unit="Count", value=1)
        return response

    def parse_webhook_payload(self, body: dict, headers: dict) -> list[dict]:
        event_name = _header(headers, "x-github-event") or ""
        repo = self.config.canonical_repo((body.get("repository") or {}).get("full_name"))
        issue = body.get("issue")
        if event_name not in ("issues", "issue_comment") or not repo or not isinstance(issue, dict):
            logger.info(f"github_issues webhook: ignoring event={event_name!r} (ping, other event or unconfigured repo)")
            return []
        if body.get("action") in _IGNORED_ACTIONS or is_pull_request(issue):
            return []
        if not self.config.admits_labels(issue_labels(issue)):
            # (8.00.00: an issue event of one that left the filter refreshes its stored copy, never stores a new one;
            # its comments' copies on the next poll)
            return [refresh_only(issue_item(issue, repo, self.config.product_names))] if event_name == "issues" else []
        if event_name == "issues":
            return [issue_item(issue, repo, self.config.product_names)] if self.config.admits(issue) else []
        comment = body.get("comment")
        if not isinstance(comment, dict) or "id" not in comment or is_bot(comment) or not self.config.admits(comment):
            return []
        return [comment_item(comment, repo, issue, self.config.product_names)]


@logger.inject_lambda_context
@tracer.capture_lambda_handler
@metrics.log_metrics(capture_cold_start_metric=True)
@measure_invocation_cost
def lambda_handler(event: dict, context: Any) -> dict:
    """API Gateway proxy entry point for ``POST /webhooks/github_issues`` and ``/webhooks/github_issues/{ws}``."""
    try:
        refused, routed = delivery_workspace(event)
    except (ClientError, BotoCoreError):
        # The workspace's row could not be read: nothing was read or queued. GitHub does not redeliver a failed
        # delivery by itself; the scheduled poll picks the item up, and the 500 (and WebhookErrors) tells the operator.
        logger.exception("github_issues webhook: the workspace could not be read")
        metrics.add_metric(name="WebhookErrors", unit="Count", value=1)
        return _response(500, {"error": "Internal server error"})
    webhook = GitHubIssuesWebhook(routed, refused=refused)
    refusal = webhook.rejection(event)
    if refusal:
        return refusal
    return webhook.handle(event, context)
