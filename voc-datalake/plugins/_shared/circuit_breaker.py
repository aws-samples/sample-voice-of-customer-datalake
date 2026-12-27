"""
Circuit breaker pattern for plugins: one breaker per plugin, and per workspace for a run in one.

State lives in the AGGREGATES table (``pk``/``sk``, TTL attribute ``ttl``):

* ``FAILURES#<plugin>`` / ``<iso timestamp>`` — one row per counted failure, 24 h TTL;
* ``CIRCUIT#<plugin>`` / ``TRIPPED`` — present while the breaker is open.

Those are the deployment-wide rows, of a run whose event names no workspace (the API's
Run now without ``X-Workspace-Id`` and the S3 import reprocess, an S3 upload, the scheduled
tick's own run). A trip there stops only the deployment-wide runs (``is_open``): since 8.00.00
it disables no schedule. The plugin's one EventBridge rule is also what fans out to every
workspace (base_ingestor.py ``fan_out_once``, which runs before the deployment-wide run checks
its breaker), so disabling it would stop every workspace's scheduled runs for a failure of the
deployment's alone; only ``PUT /sources/{source}/disable`` turns the rule off. The integrations
API reads and clears the ``TRIPPED`` row (``lambda/shared/plugin_circuit.py`` — same key,
pinned in lockstep by its tests): enabling a source or ``POST /sources/{source}/reset``
closes the breaker again.

A run in a workspace keeps its own rows, ``WS#{ws}#FAILURES#<plugin>`` and
``WS#{ws}#CIRCUIT#<plugin>`` / ``TRIPPED`` (``plugin_circuit.workspace_tripped_key``). Its
trip stops that workspace's runs (``is_open``), and nothing else: one workspace's failing
credentials must not stop the others. The integrations API reads that row for ``GET /sources/status``
and clears it for ``POST /sources/{source}/reset`` when the request sends that workspace's
``X-Workspace-Id`` (its admins); enable and disable are deployment-wide only.

It once addressed the WATERMARKS table with the same ``pk``/``sk`` keys, but that table's
only key is ``source``: every query, get and delete was a ValidationException (caught and
logged), so a deployed breaker never counted a failure and never tripped.
"""

import os
import sys
from datetime import UTC, datetime, timedelta

from botocore.exceptions import BotoCoreError, ClientError

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from shared.aws import get_dynamodb_resource
from shared.ingest_tables import ingest_table
from shared.logging import logger, metrics
from shared.plugin_circuit import circuit_key
from shared.timestamps import now_iso
from shared.ws_repo import WORKSPACE_FIELD, WorkspaceScope

# Failures inside the window that trip the breaker. Constants, not env: no stack ever set one.
FAILURE_THRESHOLD = 5
WINDOW_MINUTES = 15
AGGREGATES_TABLE = os.environ.get("AGGREGATES_TABLE", "")
MAX_ERROR_CHARS = 500


def failures_pk(scope: WorkspaceScope | None, plugin_id: str) -> str:
    """Partition of a plugin's counted failures: ``FAILURES#<plugin>``, or ``WS#{ws}#FAILURES#<plugin>`` in a
    workspace."""
    return f"FAILURES#{plugin_id}" if scope is None else scope.key("FAILURES", plugin_id)


class CircuitBreaker:
    """Circuit breaker for plugin failure handling, deployment-wide (``scope`` None) or in one workspace."""

    def __init__(self, plugin_id: str, scope: WorkspaceScope | None = None):
        self.plugin_id = plugin_id
        self.scope = scope
        self._table = None

    @property
    def table(self):
        """Lazy load the aggregates table (through the workspace layer for a run in a workspace)."""
        if self._table is None and AGGREGATES_TABLE:
            self._table = ingest_table(self.scope, get_dynamodb_resource(), AGGREGATES_TABLE)
        return self._table

    @property
    def _tripped_key(self) -> dict:
        """The TRIPPED row on this breaker's path: the one key the integrations API reads and clears too."""
        return circuit_key(self.scope, self.plugin_id)

    def record_failure(self, error: str) -> None:
        """Record a failure. May trigger circuit breaker."""
        if not self.table:
            logger.warning("AGGREGATES_TABLE not configured, circuit breaker disabled")
            return

        now = datetime.now(UTC)
        window_start = now - timedelta(minutes=WINDOW_MINUTES)

        partition = failures_pk(self.scope, self.plugin_id)
        try:
            # Get recent failures
            response = self.table.query(
                "pk", partition,
                sort_condition="sk BETWEEN :start AND :end",
                ExpressionAttributeValues={
                    ":start": window_start.isoformat(),
                    ":end": now.isoformat(),
                },
            )

            recent_failures = len(response.get("Items", []))

            # Record this failure
            self.table.put_item({
                "pk": partition,
                "sk": now.isoformat(),
                "error": error[:MAX_ERROR_CHARS],
                "ttl": int((now + timedelta(hours=24)).timestamp()),  # Auto-cleanup
            })

            # Check if threshold exceeded
            if recent_failures + 1 >= FAILURE_THRESHOLD:
                self._trip_breaker(recent_failures + 1, error)

        except (BotoCoreError, ClientError) as e:
            logger.warning(f"Failed to record failure in circuit breaker: {e}", exc_info=True)

    def _trip_breaker(self, failure_count: int, last_error: str) -> None:
        """Record the trip and emit the audit event.

        INDEPENDENT steps, the row first: the row is what stops every later run
        (``is_open``) and what Settings shows and resets. A failure of the row's
        write is logged and metered and never skips the audit event.

        No step touches the plugin's schedule rule (8.00.00): the rule serves every
        workspace (the tick fans out before the deployment-wide run checks its
        breaker), so a trip, the deployment's or a workspace's, stops only its own
        runs. Turning the rule off is ``PUT /sources/{source}/disable``'s alone.
        """
        self._record_trip(failure_count, last_error)
        self._emit_trip_audit(failure_count, last_error)
        if self.scope is None:
            logger.warning(f"CIRCUIT BREAKER: {self.plugin_id} stopped deployment-wide after {failure_count} failures")
        else:
            logger.warning(
                f"CIRCUIT BREAKER: {self.plugin_id} stopped in workspace {self.scope.ws} after {failure_count} failures"
            )

    def _record_trip(self, failure_count: int, last_error: str) -> None:
        # Blind catch: this runs inside record_failure's own `try`, and an
        # unexpected error here must not cost the steps that follow.
        try:
            if self.table:
                self.table.put_item({
                    **self._tripped_key,
                    "tripped_at": now_iso(),
                    "failure_count": failure_count,
                    "last_error": last_error[:MAX_ERROR_CHARS],
                })
        except Exception as e:
            logger.exception(f"Failed to record circuit breaker trip: {e}")
            metrics.add_metric(name="CircuitBreakerTripRecordFailed", unit="Count", value=1)

    def _emit_trip_audit(self, failure_count: int, last_error: str) -> None:
        try:
            from .audit import emit_audit_event
            details = {"reason": "circuit_breaker", "failure_count": failure_count, "last_error": last_error}
            if self.scope is not None:
                details[WORKSPACE_FIELD] = self.scope.ws
            emit_audit_event("plugin.disabled", self.plugin_id, True, details)
        except Exception as e:
            logger.exception(f"Failed to emit circuit breaker audit event: {e}")

    def record_success(self) -> None:
        """Record a success. Closes the breaker (deletes the TRIPPED row)."""
        if not self.table:
            return

        try:
            self.table.delete_item(self._tripped_key)
        except (BotoCoreError, ClientError) as e:
            logger.debug(f"Failed to clear circuit breaker state: {e}", exc_info=True)

    def is_open(self) -> bool:
        """Check if circuit breaker is open (plugin disabled; in a workspace: stopped there)."""
        if not self.table:
            return False

        try:
            response = self.table.get_item(self._tripped_key)
        except (BotoCoreError, ClientError) as e:
            logger.debug(f"Failed to check circuit breaker state: {e}", exc_info=True)
            return False
        else:
            return "Item" in response
