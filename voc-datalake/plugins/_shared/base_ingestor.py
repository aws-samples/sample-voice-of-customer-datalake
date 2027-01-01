"""
Base Ingestor - Common functionality for all VoC data source ingestors.
Uses DynamoDB for watermarks and SQS for processing queue.

Two paths (docs/multi-workspace.md, phase 2 "ingestion"; ``run_in_workspace``):

* A run in a workspace: its event names it in ``workspace_id`` (the scheduled tick's
  per-workspace invoke, a continuation part of one, the API's Run now and scraper run sent
  with ``X-Workspace-Id``, which name the request's resolved workspace) and the verified
  scope comes from it (``shared/ws_repo.py scope_from_message``). Everything it keeps is the
  workspace's: watermarks (``WS#{ws}#{plugin}#{key}``), the ``WS#{ws}#SOURCE_RUN#`` rows and (since 8.00.00) a
  scheduled run's own ``WS#{ws}#SCHEDULED_RUN#`` row, the
  circuit breaker, the raw objects (``ws/{ws}/raw/...``), the credentials (the workspace's own
  parameters of this plugin), and every queued message carries ``workspace_id``. A ``workspace_id`` that is not
  a workspace id is refused.
* A deployment-wide run: its event names no workspace (the API's Run now and scraper run
  without ``X-Workspace-Id``, the S3 import API's reprocess without it, an S3 upload outside any
  ``ws/{ws}/`` folder, the scheduled tick's own run). It does exactly what it did before workspaces
  (``{plugin}#{key}`` watermarks, ``SOURCE_RUN#`` rows, the shared secret, ``raw/``), except that the scheduled
  tick's run is skipped while the migration's freeze is set, and fails when the freeze cannot be read
  (``run_in_workspace``, 7.373.00), and that once the deployment moved into default every such run is skipped (the
  tick's) or refused (any other, 7.585.00). This path stays, as decided (8.00.00, G32): it is kept for the
  deployments that have not moved into workspaces, and a deployment born on workspaces (``-c workspacesNative=true``,
  ``shared/workspaces_native.py``) refuses it (``run_in_workspace``: the tick's run skipped, any other refused).
"""

import json
import os
import secrets
import sys
from abc import ABC, abstractmethod
from collections.abc import Callable, Generator, Mapping
from datetime import UTC, datetime
from typing import TypeGuard
from urllib.parse import unquote_plus

from aws_lambda_powertools.metrics import MetricUnit, single_metric
from botocore.exceptions import BotoCoreError, ClientError

# Add shared module to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from shared import usage_meter
from shared.aws import (
    CONDITION_FAILED,
    clear_secret_cache,
    get_dynamodb_resource,
    get_s3_client,
    get_sqs_client,
    get_ssm_run_client,
    is_conditional_check_failure,
)
from shared.exceptions import ConfigurationError, SecretUnreadableError, WorkspaceCredentialsNotSet
from shared.idempotency import dedupe_claim_item
from shared.ingest_tables import ingest_table
from shared.logging import logger, metrics, tracer
from shared.migration_freeze import deployment_frozen
from shared.migration_mark import BranchClosed, branch_closed_because, branch_skip, deployment_branch_closed
from shared.ops_alerts import PLUGIN_SECRETS_REFUSED_METRIC
from shared.plugin_configs import read_plugin_values
from shared.plugin_identity import is_valid_plugin_identifier
from shared.quarantine import quarantine_message
from shared.run_rows import scheduled_run_partition, scraper_run_partition, source_run_partition
from shared.timestamps import now_iso
from shared.workspace_brand import workspace_brand_name
from shared.workspace_credentials import MalformedCredentials
from shared.workspace_ids import WORKSPACE_NOT_ACTIVE
from shared.workspace_plugin_settings import plugin_is_enabled
from shared.workspace_plugins import workspaces_with_plugin
from shared.workspaces_native import workspaces_native
from shared.ws_repo import (
    WATERMARK_PARTITION,
    WORKSPACE_FIELD,
    WorkspaceScope,
    WorkspaceStatusCheck,
    WorkspaceTable,
    message_scope,
    scope_from_message,
    watermark_directory_key,
    watermark_key,
)

from .audit import emit_audit_event
from .circuit_breaker import CircuitBreaker
from .normalized_item import inline_raw, is_refresh_only, normalized_item_fields
from .plugin_secrets import filter_plugin_secrets, load_plugin_secrets, plugin_secret_prefix
from .raw_archive import archive_raw_item, plugin_connector
from .raw_source import pop_raw_source
from .self_invoke import invoke_self
from .source_policy_gate import keeps_redacted_messages, policy_messages, raw_archive_permitted
from .sqs_utils import MessagesSetAside, send_messages_to_queue

# The ingestor handlers import the Powertools singletons from here.
__all__ = ["BaseIngestor", "logger", "metrics", "run_in_workspace", "tracer", "workspaces_table"]

# Configuration from environment
WATERMARKS_TABLE = os.environ.get("WATERMARKS_TABLE", "")
PROCESSING_QUEUE_URL = os.environ.get("PROCESSING_QUEUE_URL", "")
RAW_DATA_BUCKET = os.environ.get("RAW_DATA_BUCKET", "")
# The shared secret a deployment-wide run (an event that names no workspace) reads is `_shared/plugin_secrets.py`'s
# ``SECRETS_ARN``.
# The workspaces' credentials parameters, `{prefix}/{ws}/credentials/{plugin}` (decision 19; lib/stacks/ingestion-stack.ts).
WORKSPACE_PARAMETER_PREFIX = os.environ.get("WORKSPACE_PARAMETER_PREFIX", "")
# voc-workspaces: the scheduled tick reads the workspaces that enabled this plugin (shared/workspace_plugins.py), every
# deployment-wide run (the tick's too) the migration's freeze row and the cut-over's mark (``_deployment_frozen``,
# 7.585.00), and every run in a workspace (and the tick, for each workspace) reads its status first
# (``workspace_active``).
WORKSPACES_TABLE = os.environ.get("WORKSPACES_TABLE", "")
# The status check of this container (shared/ws_repo.py ``WorkspaceStatusCheck``: 300 s active, 30 s not), bound to
# voc-workspaces on its first use (``workspace_active``).
_status_check: WorkspaceStatusCheck | None = None
BRAND_NAME = os.environ.get("BRAND_NAME", "")
SOURCE_PLATFORM = os.environ.get("SOURCE_PLATFORM", "")
AGGREGATES_TABLE = os.environ.get("AGGREGATES_TABLE", "")

# A scheduled run's own row (3h-M1 item 5; a workspace's since 8.00.00): shared/run_rows.py ``scheduled_run_partition``
# / ``{started_at}#{run id}`` in voc-aggregates, ``running`` from before its fetch to its end. The deployment's are what
# the migration's dry run counts (scripts/workspaces/migration_quiet.py ``scheduled_runs_running``); a workspace's are
# what ``GET /sources/status`` answers there, its errors included (no system log is a workspace admin's). Not a
# ``SOURCE_RUN#`` row: that one is a manual run's, the one the Scrapers page and ``run_source`` read. Kept a day
# (``ttl``); a run lasts at most Lambda's cap.
SCHEDULED_RUN_TTL_SECONDS = 24 * 3600

# The reason a deployment born on workspaces answers a run that names no workspace (G32, shared/workspaces_native.py).
WORKSPACES_NATIVE_REASON = "workspaces_native"

# voc-idempotency: the scheduled tick's claim, so a retried delivery fans out no second time.
IDEMPOTENCY_TABLE = os.environ.get("IDEMPOTENCY_TABLE", "")

# An EventBridge scheduled event (the plugin's schedule rule): the tick.
SCHEDULED_EVENT_SOURCE = "aws.events"
SCHEDULED_EVENT_DETAIL_TYPE = "Scheduled Event"
# The tick's claim key: `ingestor#fanout#{plugin}#{EventBridge event id}`.
FAN_OUT_CLAIM_PREFIX = "ingestor#fanout#"


def is_scheduled_tick(event: object) -> TypeGuard[Mapping]:
    """Whether *event* is the plugin's schedule firing (an EventBridge ``Scheduled Event`` naming no workspace).

    Anyone allowed to invoke the function could send this shape too; all it does is the deployment-wide run and
    the fan-out below, which runs each workspace that enabled the plugin as its own tick would.
    """
    return (isinstance(event, Mapping) and WORKSPACE_FIELD not in event
            and event.get("source") == SCHEDULED_EVENT_SOURCE
            and event.get("detail-type") == SCHEDULED_EVENT_DETAIL_TYPE)


def fan_out_tick(plugin_id: str) -> dict:
    """The scheduled tick's per-workspace runs: invoke this function asynchronously once per workspace that enabled
    *plugin_id*, with ``{"workspace_id": ws}`` and nothing else (each a scheduled run of that workspace).

    The list is ``workspaces_with_plugin`` (one paged Query of ``PLUGIN#{plugin_id}`` in voc-workspaces); a read
    that fails raises (``fan_out_once`` logs and meters it: no workspace runs on that tick). A workspace whose invoke fails is logged and counted (``IngestFanOutFailures``) and the rest
    still run; its next tick catches up from its watermarks. A tripped breaker is not checked here: the
    workspace's own run skips at once (``BaseIngestor.run``).

    A workspace that is not active (``deleting``, or no ``META``: ``workspace_active``) is skipped, counted
    (``IngestFanOutSkipped``) and not invoked; one whose status cannot be read is counted as failed and not invoked
    either (its next tick tries again).
    """
    if not WORKSPACES_TABLE:
        raise ConfigurationError("The scheduled tick needs WORKSPACES_TABLE")
    # (invoke_self refuses to run without AWS_LAMBDA_FUNCTION_NAME: each workspace's invoke then counts as failed.)
    workspaces = workspaces_with_plugin(workspaces_table(), plugin_id)
    failed = skipped = 0
    for ws in workspaces:
        message = {WORKSPACE_FIELD: ws}
        with usage_meter.attributed(ws):  # this workspace's start logs as that workspace's (TENETS.md D8)
            try:
                if not workspace_active(scope_from_message(message)):
                    skipped += 1
                    continue
                invoke_self(message)
            except (BotoCoreError, ClientError, RuntimeError) as error:
                failed += 1
                logger.exception(f"Scheduled run not started: {type(error).__name__}", extra={"workspace_id": ws})
    if failed:
        metrics.add_metric(name="IngestFanOutFailures", unit="Count", value=failed)
    if skipped:
        metrics.add_metric(name="IngestFanOutSkipped", unit="Count", value=skipped)
    logger.info("Scheduled tick fanned out",
                extra={"workspaces": len(workspaces), "failed": failed, "skipped": skipped})
    return {"status": "fanned_out", "workspaces": len(workspaces) - failed - skipped, "failed": failed,
            "skipped": skipped}


def workspaces_table() -> object:
    """voc-workspaces, the control plane (not a data-path table): read only for the tick's ``PLUGIN#`` partition and
    a workspace's ``META`` status (the run's cached check, and a late upload's fresh read: _shared/late_uploads.py).
    The ingestors' one opening of it."""
    return ingest_table(None, get_dynamodb_resource(), WORKSPACES_TABLE).table


def _deployment_frozen() -> BranchClosed | None:
    """Why the tick's deployment-wide run is skipped, else None: ``'frozen'`` while the migration's freeze is set,
    ``'moved'`` once the cut-over's mark stands with no freeze (shared/migration_mark.py ``deployment_branch_closed``:
    the freeze row, then the mark, each one strongly consistent GetItem; the name kept from before the mark,
    7.581.00); ``'moved'`` also refuses any other deployment-wide run (7.585.00). A run without ``WORKSPACES_TABLE``
    cannot tell, so it raises, as a failed read does: never read as open."""
    if not WORKSPACES_TABLE:
        raise ConfigurationError(
            "A deployment-wide run needs WORKSPACES_TABLE to read the migration's freeze or the mark")
    return deployment_branch_closed(workspaces_table(), read_freeze=deployment_frozen)


def workspace_active(scope: WorkspaceScope) -> bool:
    """Whether the run's workspace is active (shared/ws_repo.py ``workspace_is_active``: its ``META``'s status, one
    GetItem per workspace per 300 s in this container, 30 s when not active). A failed read raises; so does a run
    without ``WORKSPACES_TABLE``, which cannot tell a deleted workspace from a live one."""
    # Built on first use, not at import: a deployment-wide run reads no workspace's status (the tick's fan-out does).
    global _status_check
    if not WORKSPACES_TABLE:
        raise ConfigurationError("A run in a workspace needs WORKSPACES_TABLE to read the workspace's status")
    if _status_check is None:
        _status_check = WorkspaceStatusCheck(workspaces_table())
    return _status_check(scope)


def plugin_enabled_in(scope: WorkspaceScope, plugin_id: str) -> bool:
    """Whether the run's workspace has *plugin_id* on NOW (shared/workspace_plugin_settings.py ``plugin_is_enabled``,
    the S3 import API's check too, read through the control plane's table: a deployment-only plugin while the
    deployment enables it and the workspace is active and not a paused trial, another its ``PLUGIN#`` row): never cached,
    so a plugin turned off (a trial's pause included) a moment ago reads off. For a run that a work item started before
    the plugin was turned off (an S3 upload through a link issued earlier). A failed read raises; so does a run
    without ``WORKSPACES_TABLE``."""
    if not WORKSPACES_TABLE:
        raise ConfigurationError("A run in a workspace needs WORKSPACES_TABLE to read whether its plugin is enabled")
    return plugin_is_enabled(workspaces_table(), scope.ws, plugin_id)


def _claim_the_tick(plugin_id: str, event: Mapping) -> bool:
    """Whether this delivery of the tick is the first: a conditional put (a one-item transaction) of
    ``ingestor#fanout#{plugin}#{EventBridge event id}`` in the idempotency table (``shared/idempotency.py``
    ``dedupe_claim_item``, its normal TTL). Lambda's asynchronous retries of a tick whose deployment-wide run raised
    carry the same event id, so they find the claim and fan out no second time. Raises when the claim cannot be
    attempted (no table, no event id, any other DynamoDB error)."""
    event_id = event.get("id")
    if not IDEMPOTENCY_TABLE or not isinstance(event_id, str) or not event_id:
        raise ConfigurationError("The scheduled tick's fan-out needs IDEMPOTENCY_TABLE and the event's id")
    # The aggregator's claim, alone in its transaction: what it guards is the invokes after it, not writes beside it.
    claim = dedupe_claim_item(
        IDEMPOTENCY_TABLE, f"{FAN_OUT_CLAIM_PREFIX}{plugin_id}#{event_id}", int(datetime.now(UTC).timestamp()))
    try:
        get_dynamodb_resource().meta.client.transact_write_items(TransactItems=[claim])
    except ClientError as error:
        # The claim's own reason (the only item: index 0) is ConditionalCheckFailed when, and only when, an earlier
        # delivery holds the key; any other cancellation or error raises (logged and metered by fan_out_once).
        reasons = error.response.get("CancellationReasons") or []
        if [reason.get("Code") for reason in reasons] == [CONDITION_FAILED]:
            return False
        raise
    return True


def fan_out_once(plugin_id: str, event: Mapping) -> None:
    """The tick's fan-out, at most once per tick (``_claim_the_tick``) and never raising: it runs BEFORE the tick's
    deployment-wide run, whose own outcome (its result, or its exception and Lambda's asynchronous retries) must
    stay exactly as it was (the freeze read after it, ``_deployment_frozen``, decides whether that run runs), and
    which may time out. A failed claim or fan-out is logged and metered
    (``IngestFanOutFailures``): no workspace runs on this tick, and the next tick tries again."""
    try:
        if not _claim_the_tick(plugin_id, event):
            logger.info("Scheduled tick already fanned out (a retried delivery)", extra={"event_id": event.get("id")})
            return
        fan_out_tick(plugin_id)
    except Exception as error:  # the deployment-wide run must run whatever happens here: logged and metered
        logger.exception(f"Scheduled tick not fanned out: {type(error).__name__}")
        metrics.add_metric(name="IngestFanOutFailures", unit="Count", value=1)




def run_in_workspace(event: object, run: Callable[[WorkspaceScope | None], dict]) -> dict:
    """The one entry of every ingestor's ``lambda_handler`` (docs/multi-workspace.md).

    * An event that names a workspace in ``workspace_id`` (the fan-out's runs, a continuation part of one, the API's
      Run now and scraper run in a workspace) runs ``run(scope)`` in it. One that names something that is not a
      workspace id is refused (logged and metered, ``{"status": "refused"}``; never raised, so Lambda does not retry
      it), and never runs deployment-wide instead. One whose workspace is not active (``deleting``, or no ``META``:
      ``workspace_active``) is refused the same way (``IngestorWorkspaceNotActive``, ``reason``
      ``workspace_not_active``): nothing is built or read, and the only write is ending the run row the API wrote
      for a Run now or a scraper run (``_end_refused_run``). A status that cannot be read raises and leaves that row
      alone (Lambda's asynchronous retries, or the next tick, try again).
    * An event that names none (the API's Run now and scraper run without ``X-Workspace-Id``, the S3 import API's
      reprocess, an S3 upload outside any ``ws/{ws}/`` folder) runs ``run(None)``: the deployment-wide path, exactly
      as before workspaces, until the deployment moved (below). An upload under ``ws/{ws}/`` names its workspace
      through its key: s3_import's ``lambda_handler`` calls this with its records plus ``workspace_id``. The
      deployment-wide path is kept only for a deployment not on workspaces yet (not migrated): a deployment born on
      workspaces (``-c workspacesNative=true``, shared/workspaces_native.py, 8.00.00, G32) refuses every run that
      names no workspace before anything is built, read or written (``IngestorDeploymentNative``, ``{"status":
      "refused", "reason": "workspaces_native"}``), and its tick, once fanned out, skips the deployment-wide run
      (``{"status": "skipped", "reason": "workspaces_native"}``).
    * The scheduled tick first fans out to the workspaces that enabled the plugin (``fan_out_tick``, each its own
      invoke), at most once per tick (``fan_out_once``), then runs the deployment-wide run as before, unless the
      migration's freeze is set (shared/migration_freeze.py ``deployment_frozen``, M3's cut-over): then that run is
      skipped (``IngestorDeploymentFrozen``, ``{"status": "skipped", "reason": "deployment_frozen"}``) and only the
      workspaces run; so it is once the deployment moved (a mark and no freeze, shared/migration_mark.py
      ``deployment_branch_closed``, 7.581.00: counted the same, ``"reason": "deployment_moved"``), default being one
      of the fan-out's workspaces. A freeze or a mark that cannot be read raises.
    * Any other event that names no workspace (a Run now, a reprocess, an upload outside any ``ws/{ws}/`` folder) is
      not a schedule. It reads the same freeze and mark (7.585.00, the route split's slice C2, Q10): once moved it is
      refused (``IngestorDeploymentMoved``, ``{"status": "refused", "reason": "deployment_moved"}``) before anything
      else is built, read or written (no history row, raw copy or message; an uploaded object stays where it is, as
      this role cannot delete in the import bucket; the log line names it, ``_refused_run_names``), and a read that
      fails raises. While frozen it runs as before (the
      mark is not read then): the API that starts one refuses it in the deployment's scope (shared/
      deployment_freeze.py, M3-2), one already queued is drained by M3's wait, and an upload URL issued before the
      freeze can still be used during it, since S3 does not ask the API: its object lands and its processing writes
      as queued work does, so one that lands after M3's wait and drain is a late write, the kind step 7's last check
      is there to find (docs/multi-workspace.md, "The cut-over mark").
    """
    # The scope the event names (shared/ws_repo.py message_scope, as the feedback processor reads its messages):
    # None when it names none, refused when its workspace_id is not a workspace id (never run deployment-wide).
    refused, scope = message_scope(event)
    if refused:
        logger.error("Ingestor event refused: its workspace_id is not a workspace id", extra={"plugin_id": SOURCE_PLATFORM})
        metrics.add_metric(name="IngestorEventRefused", unit="Count", value=1)
        return {"status": "refused", "reason": "invalid_workspace"}
    # A status that cannot be read raises here, the run row untouched: Lambda's retry reads it again.
    if scope is not None and not workspace_active(scope):
        logger.warning("Ingestor event refused: its workspace is not active",
                       extra={"plugin_id": SOURCE_PLATFORM, "workspace_id": scope.ws})
        metrics.add_metric(name="IngestorWorkspaceNotActive", unit="Count", value=1)
        _end_refused_run(event, scope, WORKSPACE_NOT_ACTIVE)
        return {"status": "refused", "reason": WORKSPACE_NOT_ACTIVE}
    if is_scheduled_tick(event):
        fan_out_once(SOURCE_PLATFORM, event)
        # After the fan-out, so the workspaces still run.
        if (skipped := _tick_skip()) is not None:
            return skipped
    elif scope is None and (refused := _deployment_wide_refusal(event)) is not None:
        return refused
    try:
        return run(scope)
    except WorkspaceCredentialsNotSet:
        if scope is None or not is_scheduled_workspace_run(event):
            raise
        # Every plugin is on in a new workspace (7.40.00): a scheduled run where nothing is saved for it yet is not a
        # failure (no Lambda error, so no async retry and no ingestor-errors alarm), only counted.
        logger.info("Scheduled run skipped: nothing is saved for this plugin in the workspace",
                    extra={"plugin_id": SOURCE_PLATFORM, "workspace_id": scope.ws})
        metrics.add_metric(name="IngestorNotConfigured", unit="Count", value=1)
        return {"status": "skipped", "reason": "not_configured"}


#: At most this many object keys on a refusal's log line (an S3 notification holds one record in practice); the rest
#: are counted on it (``objects_not_named``).
_REFUSED_OBJECTS_CAP = 50


def _tick_skip() -> dict | None:
    """Why the scheduled tick's deployment-wide run is skipped, after its fan-out, else None: a deployment born on
    workspaces has no deployment-wide data path (G32: nothing read), else the migration's freeze or mark (a read that
    fails raises: Lambda's retry finds the claim and reads the freeze again, never read as not frozen)."""
    if workspaces_native():
        logger.info("Scheduled tick's deployment-wide run skipped: the deployment is on workspaces",
                    extra={"plugin_id": SOURCE_PLATFORM})
        metrics.add_metric(name="IngestorDeploymentNative", unit="Count", value=1)
        return {"status": "skipped", "reason": WORKSPACES_NATIVE_REASON}
    if closed := _deployment_frozen():
        logger.info(f"Scheduled tick's deployment-wide run skipped: {branch_closed_because(closed)}",
                    extra={"plugin_id": SOURCE_PLATFORM})
        metrics.add_metric(name="IngestorDeploymentFrozen", unit="Count", value=1)
        return {"status": "skipped", "reason": branch_skip(closed)}
    return None


def _deployment_wide_refusal(event: object) -> dict | None:
    """The refusal of a run naming no workspace that is not the tick, before anything else is built, read or written,
    else None: a deployment born on workspaces (G32), or one that moved into default (7.585.00, Q10; a read that fails
    raises, and Lambda's retry reads again)."""
    if workspaces_native():
        logger.warning(
            "Deployment-wide run refused: the deployment is on workspaces; nothing else was read or written",
            extra={"plugin_id": SOURCE_PLATFORM, **_refused_run_names(event)})
        metrics.add_metric(name="IngestorDeploymentNative", unit="Count", value=1)
        return {"status": "refused", "reason": WORKSPACES_NATIVE_REASON}
    if _deployment_frozen() == "moved":
        logger.warning(
            "Deployment-wide run refused: the deployment moved into default; nothing else was read or written",
            extra={"plugin_id": SOURCE_PLATFORM, **_refused_run_names(event)})
        metrics.add_metric(name="IngestorDeploymentMoved", unit="Count", value=1)
        return {"status": "refused", "reason": "deployment_moved"}
    return None


def _refused_run_names(event: object) -> dict:
    """What names a refused deployment-wide run on its log line (metadata, never content): a Run now's
    ``execution_id``, and an upload's object keys, decoded as S3 names them (``+`` for a space), so the operator
    finds each kept object (docs/multi-workspace.md, C2)."""
    if not isinstance(event, Mapping):
        return {}
    names: dict = {}
    if isinstance(event.get("execution_id"), str):
        names["execution_id"] = event["execution_id"]
    records = event.get("Records")
    keys: list[str] = []
    for record in records if isinstance(records, list) else []:
        s3 = record.get("s3") if isinstance(record, Mapping) else None
        found = s3.get("object") if isinstance(s3, Mapping) else None
        key = found.get("key") if isinstance(found, Mapping) else None
        if isinstance(key, str):
            keys.append(unquote_plus(key))
    if keys:
        names["objects"] = keys[:_REFUSED_OBJECTS_CAP]
    if len(keys) > _REFUSED_OBJECTS_CAP:
        # (7.586.00) past the cap the line says how many keys it left out, never silently
        names["objects_not_named"] = len(keys) - _REFUSED_OBJECTS_CAP
    return names


def is_scheduled_workspace_run(event: object) -> bool:
    """Whether *event* is a workspace's scheduled run (the fan-out's ``{"workspace_id": ws}``): no ``execution_id``,
    which the API's Run now and scraper run always carry."""
    if not isinstance(event, Mapping):
        return False
    execution_id = event.get("execution_id")
    return not (isinstance(execution_id, str) and execution_id)


def _end_refused_run(event: object, scope: WorkspaceScope, reason: str) -> None:
    """End the run row of a refused run the API started, so its Run now does not spin at ``running``: the
    ``SOURCE_RUN#`` row (``WS#{ws}#SOURCE_RUN#{plugin}`` / ``{execution_id}``, lambda/api/integrations_handler.py), or a
    scraper run's ``SCRAPER_RUN#`` row (``scraper_id`` in the event, lambda/api/scrapers_handler.py), set ``error``
    with ``errors`` [``reason``], the shape a failed run ends with (``BaseIngestor._report_construction_failure``).

    Only a row that is there (``attribute_exists(pk)``): an event with no execution id (a scheduled run) has none, and
    a workspace being deleted never gets one back once its delete removed it. Never raises: the refusal stands."""
    execution_id = event.get("execution_id") if isinstance(event, Mapping) else None
    if not isinstance(execution_id, str) or not execution_id or not AGGREGATES_TABLE:
        return
    scraper_id = event.get("scraper_id") if isinstance(event, Mapping) else None
    partition = (scraper_run_partition(scope, scraper_id) if isinstance(scraper_id, str) and scraper_id
                 else source_run_partition(scope, SOURCE_PLATFORM))
    try:
        ingest_table(scope, get_dynamodb_resource(), AGGREGATES_TABLE).update_item(
            {"pk": partition, "sk": execution_id},
            UpdateExpression="SET #status = :status, #errors = :errors, #completed_at = :completed_at",
            ConditionExpression="attribute_exists(pk)",
            ExpressionAttributeNames={"#status": "status", "#errors": "errors", "#completed_at": "completed_at"},
            ExpressionAttributeValues={":status": "error", ":errors": [reason], ":completed_at": now_iso()},
        )
    except ClientError as error:
        if not is_conditional_check_failure(error):
            logger.warning(f"Refused run's row not ended: {type(error).__name__}", extra={"workspace_id": scope.ws})
    except BotoCoreError as error:
        logger.warning(f"Refused run's row not ended: {type(error).__name__}", extra={"workspace_id": scope.ws})


def read_workspace_values(scope: WorkspaceScope, plugin: str, configs_table: object) -> dict:
    """``plugin``'s values in the run's workspace, read fresh (shared/plugin_configs.py ``read_plugin_values``): its
    credentials parameter (one GetParameter) and, through ``configs_table`` (the run's voc-aggregates view of
    ``scope``), its ``configs`` list's row; ``{}`` when neither is saved. A run without that view (no
    ``AGGREGATES_TABLE``) is a ``ConfigurationError``, never a run that silently drops its list. The plugin tests
    stand a double in for it (plugins/conftest.py)."""
    if not isinstance(configs_table, WorkspaceTable) or configs_table.scope != scope:
        raise ConfigurationError("AGGREGATES_TABLE not configured: a run in a workspace cannot read its plugin's list")
    values, _row = read_plugin_values(get_ssm_run_client(), WORKSPACE_PARAMETER_PREFIX, configs_table, plugin)
    return values


#: Lines of items set aside a run's row shows at most (the rest are counted, and logged).
SET_ASIDE_LINES_SHOWN = 20

#: Runs in a row SQS may refuse an item whose source keeps no raw copy before it is dropped (``_send_or_set_aside``),
#: as the web reviews read gives a failing page up after its ``MAX_FAILED_RUNS``.
MAX_REFUSED_RUNS = 3

#: The watermark key holding each such item's refused runs in a row (``{item id: runs}``, JSON, the newest last),
#: beside the source's other watermarks; it keeps at most ``MAX_REFUSED_IDS`` items, the newest.
REFUSED_RUNS_KEY = "refused_runs"
MAX_REFUSED_IDS = 200

#: The count an item keeps once a completed run dropped and named it: one read again (web reviews reads its last day
#: again) is dropped at once and only logged, never held two more runs, nor named and counted a second time. Below it
#: a count stops at ``MAX_REFUSED_RUNS``.
DROPPED_RUNS = MAX_REFUSED_RUNS + 1

#: The watermark key holding the source's runs in a row held back by refused items that keep no raw copy (an int, as
#: text): an item whose id changes every run never reaches its own bound, so this one decides then. ``DROPPED_RUNS``
#: marks a source a completed run dropped such items of: the next run drops them at once.
HELD_RUNS_KEY = "refused_held_runs"


def raw_object_key(uri: str) -> str:
    """The raw object's key as Data explorer shows it: the bucket's name left out, and a workspace's own root too
    (``ws/{ws}/raw/…`` reads ``raw/…`` there, as every key on the explorer's wire does)."""
    key = uri.split("/", 3)[3] if uri.startswith("s3://") and uri.count("/") >= 3 else uri
    return key.split("/", 2)[2] if key.startswith("ws/") and key.count("/") >= 2 else key


class BaseIngestor(ABC):
    """Base class for all data source ingestors: one run of one plugin, deployment-wide or in one workspace."""

    def __init__(self, scope: WorkspaceScope | None, execution_id: str | None = None):
        """
        Args:
            scope: The workspace of this run, from its event (``run_in_workspace``): every key, object and the
                secret read below are this workspace's. None for a deployment-wide run (an event that names no
                workspace), which keeps the deployment-wide keys, objects and shared secret it always had.
            execution_id: Present on manual ("Run now") invocations. Passing it
                here — rather than assigning the attribute post-construction —
                matters: manual runs clear the shared secret cache BEFORE the
                secret is read below, so a warm container picks up credentials
                saved moments ago (Save-then-Run-now, issues #141/#215).
                Scheduled runs keep the warm cache.
        """
        self.scope = scope
        self.execution_id = execution_id
        self._scheduled_run_key: dict[str, str] | None = None
        #: The watermarks written while ``run`` fetches, by key, written only once every item it handed on was sent
        #: (``_write_staged_watermarks``); None outside a run, where ``set_watermark`` writes at once.
        self._staged_watermarks: dict[str, str] | None = None
        #: This run's items SQS refused as malformed and set aside, one line each (``report_set_aside``): on the
        #: completed run's row, for an ingestor that keeps no run errors of its own.
        self.set_aside_errors: list[str] = []
        #: The ids of the items this run handed on (``_send_or_set_aside``): a run that completes ends their refused
        #: runs in a row, and only theirs (``_clear_refused_runs``), so a run in parts keeps the other parts' counts.
        self._run_item_ids: set[str] = set()
        #: The ids this run dropped, and of those the ones a completed run had dropped and named already
        #: (``_count_refused_runs``): a completed run marks the first ``DROPPED_RUNS`` (``_clear_refused_runs``).
        self._dropped_ids: set[str] = set()
        self._dropped_before: set[str] = set()
        #: The source's held-back runs in a row as this run counted them (``_source_held_runs``, once a run; None
        #: until then), and whether this run dropped items by that bound (a completed run then marks the source).
        self._source_held: int | None = None
        self._source_dropped = False
        if execution_id:
            clear_secret_cache()
        self.source_platform = SOURCE_PLATFORM
        # The deployment's brand deployment-wide; a workspace's own in one, or none (8.00.00, G22: shared/workspace_brand.py)
        self.brand_name = BRAND_NAME if scope is None else workspace_brand_name(scope)
        # Everything the failure path needs is wired BEFORE the secret is read.
        # Since issue #251 a namespace miss raises here rather than silently
        # widening to the whole shared secret, so construction failing is a
        # routine outcome — and a raise out of __init__ never reaches run()'s
        # except block, which is what tells the operator anything (see
        # _report_construction_failure). Ordering this after the read is what left
        # a manual run's status record stranded at 'running' with a permanent
        # spinner in the UI.
        # In a workspace both tables are seen through it (shared/ws_repo.py: a key outside it is refused before any
        # call); deployment-wide, the tables themselves (shared/ingest_tables.py), as before.
        self.watermarks_table = ingest_table(scope, get_dynamodb_resource(), WATERMARKS_TABLE, key=WATERMARK_PARTITION)
        self.aggregates_table = (
            ingest_table(scope, get_dynamodb_resource(), AGGREGATES_TABLE) if AGGREGATES_TABLE else None
        )
        self.circuit_breaker = CircuitBreaker(self.source_platform, scope)
        self._s3 = get_s3_client()
        self._sqs = get_sqs_client()
        try:
            self.secrets = self._load_secrets()
        except ConfigurationError as error:
            # A workspace's scheduled run with nothing saved is skipped by run_in_workspace, not reported as failed.
            if not (isinstance(error, WorkspaceCredentialsNotSet) and scope is not None and not execution_id):
                self._report_construction_failure(error)
            raise

    def _report_construction_failure(self, error: Exception) -> None:
        """Give a construction-time failure the same reporting run() gives its own.

        ``_load_secrets`` runs in ``__init__``, and every ``lambda_handler``
        constructs the ingestor before calling ``run()`` — so a raise from here
        bypasses run()'s ``except`` entirely. Three things that block go on to do
        are what the operator actually sees, and all three were missing:

          * the ``SOURCE_RUN#`` record stays at 'running', which
            ``integrations_handler.run_source`` wrote before invoking us and which
            the Scrapers UI polls with no timeout — so a manual "Run now" spins
            forever and the diagnosis exists only in CloudWatch;
          * the circuit breaker never counts the failure, so a plugin broken this
            way does not stop its deployment-wide runs (a deployment-wide run) or
            its runs in its workspace (a run in one);
          * no ``plugin.failed`` audit event is emitted.

        The breaker is the exception, and deliberately so: a
        ``SecretUnreadableError`` is NOT counted. ``get_secret`` swallows every
        client error into ``{}``, so an unreadable secret may be an AWS-side
        throttle the plugin did nothing to cause — and at the default threshold
        (5 failures in 15 minutes) counting it lets a handful of blips call
        ``_trip_breaker``, which stops the plugin's deployment-wide runs on a
        deployment-wide run and its runs in its workspace on a run in one (since
        8.00.00 a trip disables no schedule, circuit_breaker.py); either way that
        ingestion would stop until an operator noticed. Only the trip is withheld; the audit
        event still fires, and the run record does too on a MANUAL run — on a
        scheduled one there is no ``SOURCE_RUN#`` record to move, which is why the
        audit event is the only remaining signal and why losing it mattered. See
        ``docs/plugin-architecture.md`` on the alarm this exemption relies on. A
        misconfiguration — a malformed identity or a namespace that
        matches nothing — is a plain ``ConfigurationError`` and still counts, since
        retrying it forever is exactly what the breaker exists to stop.

        Reported HERE rather than in each plugin's ``lambda_handler`` for the same
        reason the manual-run cache clear is centralized (#141/#215): a per-handler
        wrapper is one a new plugin can forget, and forgetting it is silent.

        Each step is INDEPENDENTLY guarded, and one step is not merely tidier than
        one shared ``try`` — it is the difference between reporting and not.
        ``CircuitBreaker.record_failure`` looks exception-safe but is not on its
        first line: ``self.table`` is a property that calls
        ``get_dynamodb_resource()`` OUTSIDE record_failure's own ``try``, so a
        failure constructing that resource escapes it. Under one shared ``try``
        that landed in the catch below and the audit event two lines later never
        ran — losing the ONLY signal a scheduled run leaves behind, since
        ``_update_source_run_status`` is a no-op without an ``execution_id`` (at
        construction a scheduled run has recorded no row of its own yet). That
        is also the correlated case: the same DynamoDB trouble affects both.

        Ordered audit-event first as well, but the per-step guards are what carry
        the guarantee — the order alone is defence in depth and should not be
        mistaken for the fix (with the guards in place, reordering these three
        changes nothing, which is the point). ``emit_audit_event`` swallows its own
        EventBridge errors and always logs, so it is the cheapest and most reliable
        of the three; running it first means it survives even a future edit that
        reintroduces a shared ``try``.

        Never raises. It runs while a ConfigurationError is propagating, and
        replacing that error with a DynamoDB one would hide the thing worth
        reporting.
        """
        unreadable = isinstance(error, SecretUnreadableError)

        # Deliberately blind catches: narrowing them means enumerating what three
        # AWS clients can raise, and anything missed REPLACES the
        # ConfigurationError being propagated with an unrelated one — hiding the
        # only message that names the prefix the plugin expected. Pinned by
        # test_the_report_does_not_replace_the_error_the_operator_needs.
        try:
            emit_audit_event("plugin.failed", self.source_platform, False, {
                "error": str(error),
                "error_type": type(error).__name__,
                "phase": "construction",
                # Names WHY the breaker did not count this one, so an operator
                # reading the audit trail after a burst of these does not conclude
                # the breaker is broken.
                "counted_against_circuit_breaker": not unreadable,
                **self._workspace_fields(),
            })
        except Exception as reporting_error:  # noqa: BLE001 — reporting must never mask the original failure; logged
            logger.warning(f"Failed to emit construction failure audit event: {reporting_error}")

        # The exception TYPE only, the same rule as run()'s path (#263): the
        # run-status row is returned to every signed-in user, and a construction
        # error's text names the secret prefix and keys the plugin expected. The
        # full text is in the audit event above.
        try:
            self._update_source_run_status({
                'status': 'error',
                'items_found': 0,
                'completed_at': now_iso(),
                'errors': [type(error).__name__],
            })
        except Exception as reporting_error:  # noqa: BLE001 — reporting must never mask the original failure; logged
            logger.warning(f"Failed to record construction failure run status: {reporting_error}")

        if not unreadable:
            try:
                self.circuit_breaker.record_failure(str(error))
            except Exception as reporting_error:  # noqa: BLE001 — reporting must never mask the original failure; logged
                logger.warning(f"Failed to record construction failure with the circuit breaker: {reporting_error}")

        # Counted for alerting's plugin-secrets-refused alarm (8.00.00, shared/ops_alerts.py): a scheduled run leaves
        # no run row, so the count is what pages. Not a workspace's nothing-saved, which is a person's to fix in the
        # page they ran it from (and a scheduled one never gets here).
        if not isinstance(error, WorkspaceCredentialsNotSet):
            try:
                metrics.add_metric(name=PLUGIN_SECRETS_REFUSED_METRIC, unit="Count", value=1)
            except Exception as reporting_error:  # noqa: BLE001 — never masks the original failure; logged
                logger.warning(f"Failed to count the construction failure: {reporting_error}")

    def _workspace_fields(self) -> dict:
        """``{"workspace_id": ws}`` for a run in a workspace; nothing for a deployment-wide run."""
        return {} if self.scope is None else {WORKSPACE_FIELD: self.scope.ws}

    def _audit(self, action, success: bool, details: dict | None = None) -> None:
        """One audit event of this run; a run in a workspace names it (``workspace_id``) beside *details*."""
        emit_audit_event(action, self.source_platform, success, {**(details or {}), **self._workspace_fields()})

    def _watermark_source(self, key: str) -> str:
        """The watermark's key: ``{plugin}#{key}`` deployment-wide, ``WS#{ws}#{plugin}#{key}`` in a workspace."""
        if self.scope is None:
            return f"{self.source_platform}#{key}"
        return watermark_key(self.scope, self.source_platform, key)

    def _source_run_pk(self) -> str:
        """The run row's partition: ``SOURCE_RUN#{plugin}`` deployment-wide, else ``WS#{ws}#SOURCE_RUN#{plugin}``:
        the one spelling the integrations API writes and polls (shared/run_rows.py ``source_run_partition``)."""
        return source_run_partition(self.scope, self.source_platform)

    def _load_secrets(self) -> dict:
        """
        Load this plugin's API credentials: for a run in a workspace from the
        WORKSPACE's own parameters of this plugin (decision 19, ``_load_workspace_secrets``),
        the names built from the run's verified scope only, never from anything else in the
        event; for a deployment-wide run from the shared secret (``SECRETS_ARN``), as
        before (lib/stacks/ingestion-roles.ts grants both and no other secret).

        In the shared secret keys are stored namespaced as ``<plugin_id>_<key>``.
        ``load_plugin_secrets`` (``_shared/plugin_secrets.py``, shared with ``BaseWebhook``)
        reads the secret, evicts a cached failed read, and returns only this plugin's
        namespace with the prefix stripped, RAISING rather than widening when the
        namespace matches nothing (issue #251 — the old ``filtered if filtered else
        all_secrets`` turned a typo'd plugin id into cross-plugin credential access). See
        ``_shared/plugin_secrets.py`` for why the "keys with no known prefix are
        shared/legacy" branch, and the plugin-id list it needed, are gone.

        An absent SECRETS_ARN / WORKSPACE_PARAMETER_PREFIX stays a warning rather than
        a raise: that is the env-var-not-wired case, not a namespace mismatch, and no
        secret is read at all — so there is nothing to over-share. It is also what a
        plugin invoked outside the CDK-built environment (a local smoke run) hits. A
        plugin that needs no configuration overrides this method to return ``{}``.

        In a workspace, a plugin with nothing saved (no parameter, no config row) raises
        ``WorkspaceCredentialsNotSet``: like ``SecretUnreadableError`` (its base) it is not
        counted by the workspace's breaker, and a manual run's row ends ``error`` naming it.
        Deployment-wide a namespace miss stays a counted ``ConfigurationError``, as before.
        """
        if self.scope is not None:
            return self._load_workspace_secrets(self.scope)
        return load_plugin_secrets(self.source_platform)

    def _load_workspace_secrets(self, scope: WorkspaceScope) -> dict:
        """This plugin's keys in the run's workspace (decision 19, ``read_workspace_values``): its OWN credentials
        parameter, ``{prefix}/{ws}/credentials/{plugin}`` (one GetParameter), and its config list's row, the name and
        the key built from the verified scope and this plugin's identity. Read fresh on every run, so a save takes
        effect on the next one.

        A malformed identity is the counted ``ConfigurationError`` of ``filter_plugin_secrets``; a parameter that is
        not a JSON object, or a prefix that cannot name one, a counted ``ConfigurationError``; a failed read a
        ``SecretUnreadableError`` (not counted: it may be a throttle); nothing saved ``WorkspaceCredentialsNotSet``."""
        plugin = self.source_platform
        if not WORKSPACE_PARAMETER_PREFIX:
            logger.warning("WORKSPACE_PARAMETER_PREFIX not configured")
            return {}
        if not is_valid_plugin_identifier(plugin):
            return filter_plugin_secrets(plugin, {})  # raises, naming the identity
        try:
            values = read_workspace_values(scope, plugin, self.aggregates_table)
        except (ClientError, BotoCoreError) as error:
            # The error TYPE only: the AWS text names the parameter, the account and the role.
            logger.warning("Refusing to load plugin secrets: the workspace's credentials could not be read",
                           extra={"plugin_id": plugin, "error_type": type(error).__name__})
            raise SecretUnreadableError(
                f"Cannot load plugin secrets for '{plugin}': this workspace's credentials could not be read.",
            ) from error
        except MalformedCredentials as error:
            raise ConfigurationError(
                f"Cannot load plugin secrets for '{plugin}': this workspace's credentials parameter is not a JSON "
                "object.") from error
        except ValueError as error:
            raise ConfigurationError(
                f"Cannot load plugin secrets for '{plugin}': WORKSPACE_PARAMETER_PREFIX "
                f"{WORKSPACE_PARAMETER_PREFIX!r} cannot name a parameter.") from error
        if not values:
            raise WorkspaceCredentialsNotSet(
                f"No credentials of '{plugin}' are saved in this workspace (no '{plugin_secret_prefix(plugin)}*' "
                "keys): save them with PUT /integrations/{source}/credentials in the workspace.")
        return values

    def get_watermark(self, key: str, default: str | None = None) -> str | None:
        """Get watermark for a specific source/key from DynamoDB.

        Watermarks are only ever written as strings (``set_watermark``), so a
        stored value that is not a string is treated like a missing one. While
        ``run`` fetches, a watermark it staged is read back as written.
        """
        staged = self._staged_watermarks
        if staged is not None and key in staged:
            return staged[key]
        try:
            response = self.watermarks_table.get_item({"source": self._watermark_source(key)})
        except (BotoCoreError, ClientError) as e:
            logger.warning(f"Failed to get watermark: {e}", exc_info=True)
            return default
        value = response.get("Item", {}).get("value", default)
        return value if isinstance(value, str) else default

    def set_watermark(self, key: str, value: str):
        """Set watermark for a specific source/key in DynamoDB (``_watermark_source``).

        In a workspace the watermark is listed first (``_list_watermark``): when its directory row cannot be
        written, the watermark is not written either (logged and counted, ``WatermarkNotListed``), so no watermark
        of a workspace is ever unlisted; the next run starts from the one before. A run in a workspace without its
        aggregates table is a deploy fault: ``ConfigurationError`` is raised, never swallowed.

        While ``run`` fetches, the write is staged instead: ``run`` writes it once every item it handed on was sent,
        and drops it when the run fails, so no watermark moves past an item that never reached the queue."""
        if self._staged_watermarks is not None:
            self._staged_watermarks[key] = value
            return
        self._put_watermark(key, value)

    def _put_watermark(self, key: str, value: str) -> None:
        """``set_watermark``'s write, at once even while ``run`` stages (the refused runs' count, which a failed run
        must keep)."""
        if self.scope is not None:
            try:
                self._list_watermark(self.scope, key)
            except (BotoCoreError, ClientError) as e:
                logger.exception(f"Watermark not listed, so not saved: {type(e).__name__}")
                metrics.add_metric(name="WatermarkNotListed", unit="Count", value=1)
                return
        try:
            self.watermarks_table.put_item(
                {
                    "source": self._watermark_source(key),
                    "value": value,
                    "updated_at": now_iso(),
                }
            )
        except (BotoCoreError, ClientError) as e:
            logger.exception(f"Failed to save watermark: {e}")

    def _send_or_set_aside(self, items: list[dict]) -> int:
        """``send_to_queue`` of *items*. A send whose only failures are messages SQS refused as malformed
        (``MessagesSetAside``) sets each aside when the message names its raw object (``s3_raw_uri``: written by
        ``normalize_item`` before the send, and kept on the message by a source policy that keeps the raw copy):
        counted (``IngestSetAside``, by source), named in the run's errors with its raw key, so an admin can replay it
        from the raw layer (docs/plugin-architecture.md), and the run goes on, its watermarks moving.

        A refused message with no raw object because its source's policy keeps none (redact, summary-only:
        ``_keeps_no_raw_copy``) can never be replayed, so it is tried again: its refused runs in a row are counted
        (``_count_refused_runs``) and, until each such item reaches ``MAX_REFUSED_RUNS``, a plain ``RuntimeError``
        fails the run and its watermarks stay back. On its ``MAX_REFUSED_RUNS``-th it is dropped: counted
        (``IngestSetAside`` with ``outcome=dropped``), named in the run's errors with its source and code, and the run
        goes on. A ``redact`` source's message (8.00.00, G210) is first kept in quarantine as the policy left it
        (``_quarantine``, shared/quarantine.py), its key on the line; a ``summary_only`` source's never is. Any other
        refused message with no raw object (no raw bucket, a raw write that failed, an item with
        no id, a profile or a count that cannot be read) and any other failure raise as before: the run fails and
        counts it no refused run.

        An item whose id changes every run (a source that mints one per read) never reaches its own bound, so its
        source's runs in a row held back by such items are counted too (``_source_held_runs``): on the source's
        ``MAX_REFUSED_RUNS``-th the run drops every such item it holds back, named and counted the same way, and a
        completed run that did so marks the source, so the next one drops at once (``_clear_refused_runs``)."""
        self._run_item_ids.update(str(item.get("id")) for item in items)
        try:
            return self.send_to_queue(items)
        except MessagesSetAside as refused:
            kept, unkept, held = self._sorted_refusals(refused.refused)
            runs = self._count_refused_runs([message for message, _code in unkept])
            below = runs is not None and any(runs[str(message.get("id"))] < MAX_REFUSED_RUNS
                                             for message, _code in unkept)
            source_runs = self._source_held_runs() if below and not held else None
            by_source = source_runs is not None and source_runs >= MAX_REFUSED_RUNS
            if held or runs is None or (below and not by_source):
                ids = [str(message.get("id")) for message, _code in refused.refused]
                logger.exception(f"{len(ids)} item(s) refused by SQS as malformed, not all set aside: the run fails "
                                 f"and its watermarks stay back (one whose source keeps no raw copy is dropped on "
                                 f"refused run {MAX_REFUSED_RUNS} in a row, of the item or of its source); ids={ids}")
                raise RuntimeError(str(refused)) from refused
            # Kept before any is dropped: a quarantine write that fails raises, so the run fails and nothing goes.
            kept_at = self._quarantine(unkept)
            self._source_dropped = self._source_dropped or by_source
            self._report_kept(kept)
            first_drops = self._report_drops(unkept, runs, kept_at)
            if kept:
                self._count_set_aside(len(kept))
            if first_drops:
                self._count_set_aside(first_drops, dropped=True)
            return refused.sent

    def _sorted_refusals(self, refused: list[tuple[dict, str]]
                         ) -> tuple[list[tuple[dict, str, str]], list[tuple[dict, str]], bool]:
        """The refused messages as ``(kept, unkept, held)``: those that name their raw object (with it), those whose
        source keeps no raw copy, and whether any other has no raw object (the run is then held back)."""
        kept: list[tuple[dict, str, str]] = []
        unkept: list[tuple[dict, str]] = []
        held = False
        for message, code in refused:
            uri = message.get("s3_raw_uri")
            if isinstance(uri, str) and uri:
                kept.append((message, code, uri))
            elif self._keeps_no_raw_copy(message):
                unkept.append((message, code))
            else:
                held = True
        return kept, unkept, held

    def _report_kept(self, kept: list[tuple[dict, str, str]]) -> None:
        """Each item set aside with its raw object, logged and named on the run's row."""
        for message, code, uri in kept:
            key = raw_object_key(uri)
            item_id = str(message.get("id"))
            logger.warning(f"Set aside: SQS refused {item_id} ({code}); its raw object is {key}")
            self.report_set_aside(f"{item_id}: set aside, SQS refused it ({code}); its raw object: {key}")

    def _quarantine(self, unkept: list[tuple[dict, str]]) -> dict[str, str]:
        """Each refused message about to be dropped whose source's policy in the run's scope is ``redact``, kept in
        that scope's quarantine first (shared/quarantine.py: write-once, so one dropped again writes nothing), by item
        id: its key. A ``summary_only`` source's is never kept. No raw bucket, or a write that fails, raises: the run
        fails and its watermarks stay back, so no such message is dropped unkept (the next run tries again)."""
        kept_at: dict[str, str] = {}
        for message, code in unkept:
            if not keeps_redacted_messages(self._source_of(message), self.scope):
                continue
            if not RAW_DATA_BUCKET:
                raise RuntimeError("A redacted message cannot be kept in quarantine: RAW_DATA_BUCKET not configured")
            kept_at[str(message.get("id"))] = quarantine_message(
                self._s3, RAW_DATA_BUCKET, message, code, plugin_connector(), self.scope)
        return kept_at

    def _report_drops(self, unkept: list[tuple[dict, str]], runs: dict[str, int], kept_at: dict[str, str]) -> int:
        """Each item dropped with no raw copy, logged and named on the run's row (one a completed run dropped
        before only logged): how many were dropped for the first time. An item below its own bound was dropped by its
        source's (its id changes each run), and its line says so; one kept in quarantine (``kept_at``) names its key."""
        first_drops = 0
        for message, code in unkept:
            item_id = str(message.get("id"))
            self._dropped_ids.add(item_id)
            if item_id in self._dropped_before:  # (named and counted on the run that dropped it)
                logger.warning(f"Dropped again: SQS refused {item_id} ({code}); a completed run dropped it before")
                continue
            first_drops += 1
            why = (f"on {runs[item_id]} runs in a row" if runs[item_id] >= MAX_REFUSED_RUNS else
                   f"while its source was held back {MAX_REFUSED_RUNS - 1} runs in a row by refused items")
            kept = f"; its redacted message is kept at {kept_at[item_id]}" if item_id in kept_at else ""
            logger.error(f"Dropped: SQS refused {item_id} ({code}) {why}; its source keeps no raw copy{kept}")
            self.report_set_aside(f"{item_id}: dropped, SQS refused it ({code}) {why}; "
                                  f"no raw copy was kept by the source's policy ({self._source_of(message)}){kept}")
        return first_drops

    def _source_of(self, message: dict) -> str:
        """The source a message is under (its own ``source_platform``, an override's included), else the run's."""
        return str(message.get("source_platform") or self.source_platform)

    def _keeps_no_raw_copy(self, message: dict) -> bool:
        """True when *message* has an id and its source's policy in the run's scope keeps no raw copy
        (``raw_archive_permitted``); a profile that cannot be read is False (the message is held back)."""
        if not message.get("id"):
            return False
        try:
            return not raw_archive_permitted(self._source_of(message), self.scope)
        except Exception:  # (an unreadable profile fails closed: held back, as any failure)
            logger.exception("A refused message's source profile could not be read: it is held back")
            return False

    def _refused_runs(self) -> dict[str, int] | None:
        """Each refused item's runs in a row (``REFUSED_RUNS_KEY``), read from the table (never the run's staged
        writes); a value that does not read as one is none, a read that fails is ``None``."""
        try:
            response = self.watermarks_table.get_item({"source": self._watermark_source(REFUSED_RUNS_KEY)})
        except (BotoCoreError, ClientError):
            logger.exception("The refused runs in a row could not be read")
            return None
        value = response.get("Item", {}).get("value")
        try:
            stored = json.loads(value) if isinstance(value, str) else {}
        except ValueError:
            return {}
        if not isinstance(stored, dict):
            return {}
        return {str(item_id): runs for item_id, runs in stored.items() if type(runs) is int}

    def _count_refused_runs(self, messages: list[dict]) -> dict[str, int] | None:
        """One more refused run in a row for each of *messages* (by item id, each counted once a run), written at once
        (``_put_watermark``): the run fails until each is dropped, and a failed run's staged watermarks are dropped.
        The newest ``MAX_REFUSED_IDS`` are kept. ``None`` when the count cannot be read (nothing written)."""
        if not messages:
            return {}
        runs = self._refused_runs()
        if runs is None:
            return None
        for item_id in dict.fromkeys(str(message.get("id")) for message in messages):
            before = max(runs.pop(item_id, 0), 0)  # (a count below one starts again)
            if before >= DROPPED_RUNS:
                self._dropped_before.add(item_id)
            # (the newest last; a mark stays, a count stops at the bound)
            runs[item_id] = DROPPED_RUNS if before >= DROPPED_RUNS else min(before + 1, MAX_REFUSED_RUNS)
        runs = dict(list(runs.items())[-MAX_REFUSED_IDS:])
        self._put_watermark(REFUSED_RUNS_KEY, json.dumps(runs))
        return runs

    def _stored_held_runs(self) -> int | None:
        """The source's held-back runs in a row as stored (``HELD_RUNS_KEY``; 0 when absent or not a count), None when
        the read fails."""
        try:
            response = self.watermarks_table.get_item({"source": self._watermark_source(HELD_RUNS_KEY)})
        except (BotoCoreError, ClientError):
            logger.exception("The source's held-back runs in a row could not be read")
            return None
        value = response.get("Item", {}).get("value")
        return int(value) if isinstance(value, str) and value.isdigit() else 0

    def _source_held_runs(self) -> int | None:
        """This run counted among its source's runs in a row held back by refused items that keep no raw copy, once a
        run, written at once (a failed run keeps it): the stored count plus one, up to ``MAX_REFUSED_RUNS``, or the
        mark ``DROPPED_RUNS`` as it stands. None when the count cannot be read (nothing written; the run is held)."""
        if self._source_held is None:
            stored = self._stored_held_runs()
            if stored is None:
                return None
            self._source_held = DROPPED_RUNS if stored >= DROPPED_RUNS else min(stored + 1, MAX_REFUSED_RUNS)
            if self._source_held != stored:
                self._put_watermark(HELD_RUNS_KEY, str(self._source_held))
        return self._source_held

    def _clear_refused_runs(self) -> None:
        """A run that completed ends the refused runs in a row of the items it handed on, and only theirs (staged with
        the run's other watermarks), but for the items it dropped: each is marked ``DROPPED_RUNS``, so one read again
        is dropped at once. A mark ends on a run that sends the item, or when ``MAX_REFUSED_IDS`` newer ids push it
        out. The source's held-back runs in a row are settled beside them (``_settle_source_held``)."""
        runs = self._refused_runs()
        if not runs:
            return
        self._settle_source_held()
        left = {item_id: DROPPED_RUNS if item_id in self._dropped_ids else count for item_id, count in runs.items()
                if item_id not in self._run_item_ids or item_id in self._dropped_ids}
        if left != runs:
            self.set_watermark(REFUSED_RUNS_KEY, json.dumps(left))

    def _settle_source_held(self) -> None:
        """A completed run that dropped items by its source's bound marks the source ``DROPPED_RUNS`` (the next run
        drops such items at once); any other ends the source's count (staged with the run's watermarks). Read only
        for a source with refused items on record (``_clear_refused_runs``): no other can hold a count."""
        if self._source_dropped:
            if self._source_held != DROPPED_RUNS:
                self.set_watermark(HELD_RUNS_KEY, str(DROPPED_RUNS))
            return
        if self._stored_held_runs():
            self.set_watermark(HELD_RUNS_KEY, "0")

    def report_set_aside(self, line: str) -> None:
        """Say on the run's row that an item was set aside (``_send_or_set_aside``): with the base's own lines on the
        completed row; an ingestor that keeps its own run errors puts it among them."""
        self.set_aside_errors.append(line)

    def _count_set_aside(self, count: int, *, dropped: bool = False) -> None:
        """``IngestSetAside``: *count* items set aside, with the run's source as its dimension, and ``outcome=dropped``
        for items dropped with no raw copy, a series of its own (a metric that cannot be emitted is logged, never
        undoes the set-aside)."""
        try:
            with single_metric(name="IngestSetAside", unit=MetricUnit.Count, value=count,
                               namespace=metrics.namespace) as metric:
                metric.add_dimension(name="source", value=self.source_platform)
                if dropped:
                    metric.add_dimension(name="outcome", value="dropped")
        except Exception:  # (the items are set aside and named; only their count is missing)
            logger.exception(f"IngestSetAside not emitted ({count} item(s) set aside)")

    def _set_aside_lines(self) -> list[str]:
        """The run row's lines of the items set aside: the first ``SET_ASIDE_LINES_SHOWN``, then a count of the
        rest (each one is in the log)."""
        shown = self.set_aside_errors[:SET_ASIDE_LINES_SHOWN]
        rest = len(self.set_aside_errors) - len(shown)
        return [*shown, f"and {rest} more set aside (in the run's log)"] if rest else shown

    def _write_staged_watermarks(self) -> None:
        """The watermarks the run staged, written now that every item it handed on was sent (each in the order it
        was first written); a watermark written after this writes at once."""
        staged, self._staged_watermarks = self._staged_watermarks or {}, None
        for key, value in staged.items():
            self.set_watermark(key, value)

    def _list_watermark(self, scope: WorkspaceScope, key: str) -> None:
        """The watermark's directory row in voc-aggregates (shared/ws_repo.py ``watermark_directory_key``,
        ``WS#{ws}#WATERMARK_KEYS`` / ``{plugin}#{key}``), put through the run's view of the workspace: the hard delete
        (4d-2) finds the workspace's voc-watermarks rows through it, without a Scan. The row is its key alone, so the
        put is unconditional and idempotent: a few such writes a run, nothing kept in the container. A run without
        its aggregates view cannot list it: ``ConfigurationError``."""
        if self.aggregates_table is None:
            raise ConfigurationError("AGGREGATES_TABLE not configured: a run in a workspace cannot list its watermark")
        self.aggregates_table.put_item(watermark_directory_key(scope, self.source_platform, key))

    @abstractmethod
    def fetch_new_items(self) -> Generator[dict, None, None]:
        """Fetch new items from the data source. Must be implemented by subclasses."""

    def store_raw_to_s3(self, item: dict, raw_content: str | None = None) -> str | None:
        """Store raw data to S3: ``raw/``, or the workspace's ``ws/{ws}/raw/`` (see ``_shared/raw_archive.py``)."""
        source_platform = item.get("source_platform_override") or self.source_platform
        return archive_raw_item(self._s3, RAW_DATA_BUCKET, source_platform, item, raw_content, scope=self.scope)

    def normalize_item(self, item: dict, raw_content: str | None = None) -> dict:
        """Normalize item to common raw schema and store raw data to S3.

        The provider payload a plugin left on the item (``_shared/raw_source.py``) is popped here,
        so it never travels, and archived as ``raw_content`` unless one was passed.
        """
        source_payload = pop_raw_source(item)
        if raw_content is None:
            raw_content = source_payload
        source_platform = (
            item.get("source_platform_override") or self.source_platform
        )

        if is_refresh_only(item):
            # (ingestion-plugins-04) archived by the processor only once a stored copy takes it (normalized_item.py)
            s3_raw_uri, raw_data = None, inline_raw(item, raw_content)
        else:
            s3_raw_uri = self.store_raw_to_s3(item, raw_content)
            raw_data = item if not s3_raw_uri else None

        return {
            **normalized_item_fields(
                item,
                source_platform=source_platform,
                default_channel="unknown",
                brand_name=self.brand_name,
            ),
            "s3_raw_uri": s3_raw_uri,
            "raw_data": raw_data,
        }

    def send_to_queue(self, items: list[dict]) -> int:
        """Send items to SQS processing queue.

        Delegates to ``send_messages_to_queue`` (see its docstring for the
        ``Failed``-list checking, retries and the ``RuntimeError`` on loss), so
        callers cannot silently lose feedback.  The ``ItemsIngested`` metric
        reflects the actual enqueued count, not the attempted count.

        A run in a workspace puts its ``workspace_id`` on every message, set from the
        scope LAST, after every field the item and the source policy put there, so
        no source payload can choose the workspace its feedback lands in. A
        deployment-wide run's messages are exactly what they always were. Each
        message passes the source policy of the run's scope: the workspace's
        profile for a run in one, the deployment's otherwise.

        Returns:
            The number of items that SQS confirmed as enqueued.
        """
        messages = policy_messages(items, self.scope)
        if self.scope is not None:
            messages = [{**message, WORKSPACE_FIELD: self.scope.ws} for message in messages]
        return send_messages_to_queue(
            self._sqs,
            PROCESSING_QUEUE_URL,
            messages,
            metric_name="ItemsIngested",
            log_label="ingestor",
        )

    def _record_scheduled_run(self) -> bool:
        """A scheduled run's own row, put before it fetches (``SCHEDULED_RUN_TTL_SECONDS``): the deployment's
        ``SCHEDULED_RUN#{plugin}`` or, since 8.00.00, a workspace's ``WS#{ws}#SCHEDULED_RUN#{plugin}`` through the
        run's view of voc-aggregates; ``_update_source_run_status`` then moves it, with the run's errors, to its end.

        True when it is written or the run needs none (a manual run, which moves the API's ``SOURCE_RUN#`` row; no
        table), and for a workspace's run whatever happens: its row is what its admins read, not a gate, so one that
        cannot be written is logged and counted (``ScheduledRunNotRecorded``) and the run goes on. False only when
        the deployment's could not be written: the migration's dry run must see every deployment-wide run, so that
        one is skipped (the next tick runs it)."""
        if self.execution_id or not self.aggregates_table:
            return True
        started = now_iso()
        key = {'pk': scheduled_run_partition(self.scope, self.source_platform),
               'sk': f'{started}#{secrets.token_hex(4)}'}
        try:
            self.aggregates_table.put_item(
                {**key, 'status': 'running', 'started_at': started,
                 'ttl': int(datetime.now(UTC).timestamp()) + SCHEDULED_RUN_TTL_SECONDS},
                ConditionExpression='attribute_not_exists(pk)')
        except (BotoCoreError, ClientError, TypeError) as e:
            logger.warning(f"Scheduled run not recorded: {e}", exc_info=True)
            if self.scope is None:
                return False
            metrics.add_metric(name="ScheduledRunNotRecorded", unit="Count", value=1)
            return True
        self._scheduled_run_key = key
        return True

    def _run_row_key(self) -> dict[str, str] | None:
        """The row this run moves: a manual run's ``SOURCE_RUN#`` row, a scheduled run's own, or none."""
        if self.execution_id:
            return {'pk': self._source_run_pk(), 'sk': self.execution_id}
        return self._scheduled_run_key

    @tracer.capture_method
    def _update_source_run_status(self, updates: dict):
        """Update run status in DynamoDB for progress tracking: the manual run's row, or the scheduled run's own."""
        row_key = self._run_row_key()
        if not self.aggregates_table or row_key is None:
            return
        try:
            expr_parts = []
            expr_names = {}
            expr_values = {}
            for key, value in updates.items():
                safe_key = f"#{key}"
                expr_parts.append(f"{safe_key} = :{key}")
                expr_names[safe_key] = key
                expr_values[f":{key}"] = value
            self.aggregates_table.update_item(
                row_key,
                UpdateExpression='SET ' + ', '.join(expr_parts),
                ExpressionAttributeNames=expr_names,
                ExpressionAttributeValues=expr_values,
            )
        except (BotoCoreError, ClientError, TypeError) as e:
            # TypeError: boto3's DynamoDB serializer rejecting a value type.
            logger.warning(f"Failed to update run status: {e}", exc_info=True)

    def run(self) -> dict:
        """Main execution method with circuit breaker support."""
        # Check circuit breaker before running
        if self.circuit_breaker.is_open():
            logger.warning(f"Circuit breaker open for {self.source_platform}, skipping")
            return {"status": "skipped", "reason": "circuit_breaker_open"}

        # A scheduled run records itself first, so the migration sees a deployment-wide one under way and a workspace's
        # admins see theirs; a deployment-wide one that cannot is skipped (fail-closed: the next tick runs it).
        if not self._record_scheduled_run():
            metrics.add_metric(name="IngestorRunNotRecorded", unit="Count", value=1)
            self._audit("plugin.skipped", False, {"reason": "run_not_recorded"})
            return {"status": "skipped", "reason": "run_not_recorded"}

        self._audit("plugin.invoked", True)

        # Initialize run status tracking (a no-op without a table and a manual or scheduled run's row)
        self._update_source_run_status({
            'status': 'running',
            'items_found': 0,
            'started_at': now_iso(),
        })

        items = []
        last_id = None  # pragma: no mutate  read only by the falsy `if last_id` below; '' is as falsy as None
        total_processed = 0
        # (every watermark the fetch writes waits for the sends: _write_staged_watermarks)
        self._staged_watermarks = {}
        self._run_item_ids = set()
        self._dropped_ids = set()
        self._dropped_before = set()
        self._source_held = None
        self._source_dropped = False

        try:
            for item in self.fetch_new_items():
                normalized = self.normalize_item(item)
                items.append(normalized)
                last_id = item.get("id")

                self._audit("message.ingested", True, {
                    "message_id": item.get("id"),
                })

                # Batch send every 100 items
                if len(items) >= 100:
                    total_processed += self._send_or_set_aside(items)
                    items = []
                    self._update_source_run_status({'items_found': total_processed})

            # Send remaining items
            if items:
                total_processed += self._send_or_set_aside(items)

            # Update watermark
            if last_id:
                self.set_watermark("last_id", str(last_id))
            # Every item was sent: only now do the run's watermarks move (its items' refused runs in a row end with
            # them).
            self._clear_refused_runs()
            self._write_staged_watermarks()

            # Record success
            self.circuit_breaker.record_success()

            self._update_source_run_status({
                'status': 'completed',
                'items_found': total_processed,
                'completed_at': now_iso(),
                **({'errors': self._set_aside_lines()} if self.set_aside_errors else {}),
            })

            self._audit("plugin.completed", True, {
                "items_processed": total_processed,
            })

        except Exception as e:
            logger.exception(f"Ingestion failed: {e}")
            metrics.add_metric(name="IngestionErrors", unit="Count", value=1)

            # The exception TYPE only: this SOURCE_RUN# row is returned to every
            # signed-in user (integrations_handler's source status), and the
            # exception text can carry an upstream URL, response body or
            # credential-bearing detail. The full text is in the log line above
            # and the audit event below (#263).
            self._update_source_run_status({
                'status': 'error',
                'items_found': total_processed,
                'completed_at': now_iso(),
                'errors': [type(e).__name__],
            })

            # Record failure for circuit breaker
            self.circuit_breaker.record_failure(str(e))

            self._audit("plugin.failed", False, {
                "error": str(e),
                "error_type": type(e).__name__,
            })
            raise
        else:
            return {"status": "success", "items_processed": total_processed}
        finally:
            # (a run's staged watermarks never outlive it: written above once its items were sent, else dropped, so
            # the next run reads what this one did not send)
            self._staged_watermarks = None
