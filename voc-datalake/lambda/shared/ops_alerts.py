"""Operational alerts: the CloudWatch alarms and email recipients behind Settings → Logs → Alerts.

No alarm exists, and none costs anything, until an admin turns alerting on. The
SNS topic they notify (``voc-ops-alarms-…``, VocCoreStack) is deployed by CDK
because a topic has no fixed cost; the alarms are created here at runtime with
``PutMetricAlarm`` and deleted with ``DeleteAlarms``.

Every alarm this module owns is named ``<OPS_ALERTS_ALARM_PREFIX>-<slug>``. The
prefix is the deployment's ``uniqueName('voc-alerts')`` and belongs to this
feature alone, so the Lambda's IAM grant is scoped to
``alarm:<prefix>-*`` and "turn off" deletes everything under it — including an
alarm whose target has since gone (a plugin disabled at the next deploy).

What is alarmed, and from where, comes from CDK as environment variables:

* ``OPS_ALERTS_QUEUES`` — ``slug=queueName`` pairs, comma-separated: every
  dead-letter / failure queue. Alarm: Max(ApproximateNumberOfMessagesVisible) > 0
  over one 5-minute period (the shape CDK used to deploy unconditionally).
* ``OPS_ALERTS_PROCESSOR_FUNCTION`` / ``OPS_ALERTS_AGGREGATOR_FUNCTION`` — Lambda
  ``Errors`` > 0 over 5 minutes; the aggregator also alarms on ``IteratorAge``
  (its DynamoDB stream falling more than 15 minutes behind for 15 minutes).
* ``OPS_ALERTS_INGESTOR_FUNCTIONS`` — every enabled plugin ingestor; ONE metric
  math alarm SUMs their ``Errors`` (CloudWatch allows 10 metrics per alarm, so
  more ingestors than that split into further alarms). A math alarm is billed
  per metric, exactly like one alarm per ingestor, but notifies once.
* ``OPS_ALERTS_MCP_SERVICE`` — the global MCP function's Powertools service name: four
  spike alarms on its custom metrics (namespace ``VoC-MCP-Global``, ``MCP_ALARMS``), each
  the Sum over one 5-minute period above its named threshold (docs/mcp.md → Alarms).
* ``OPS_ALERTS_ENGINEERING_SERVICES`` — only with the engineering agents module: the Powertools service names of the
  engineering workspace's readers that take a denied read as missing (the Agents API, the board, the report builder).
  ONE metric math alarm SUMs their ``EngineeringWorkspaceDeniedReads`` (namespace ``VoC``) over 5 minutes above
  ``ENGINEERING_DENIED_READS_THRESHOLD``: a plain missing object counts too, so a few a period are normal, and a
  broken bucket or key policy shows as the count rising well above that.
* ``OPS_ALERTS_RETENTION_SERVICE`` — the retention worker's Powertools service name (7.93.00): ONE metric math alarm
  SUMs its ``RetentionRunFailed`` and ``RetentionLineageOwed`` (namespace ``VoC``, EMF lines the worker prints,
  jobs/retention/registries.py ``emit``) over 5 minutes above 0: every failure the handler sees in an erasure or a
  retention window (a named failure, an unexpected error, which the worker counts before it raises it, and a run
  stopped after too many hand-overs; a timeout, an out-of-memory or a killed invocation prints nothing and shows in
  the worker's Lambda ``Errors`` metric and logs instead), and every run whose deployment lineage marks are owed (the
  review registries are not backfilled or miss a live project, the run failed before its lineage pass, its owed row
  could not be written, or it could not replay what an earlier run owes). Both are printed with an ``error_type``
  dimension too, for the console; the alarm reads the ``service`` set only.
* ``OPS_ALERTS_WORKSPACE_DELETE_SERVICE`` — only with the hard delete (on by default): the delete
  job's Powertools service name. ONE alarm on its ``WorkspaceDeleteNeedsOperator`` (namespace ``VoC``, an EMF line
  shared/workspace_deletes.py ``needs_operator`` prints by that service: the job when it ends ``failed`` with no resume
  left, the resume route when it refuses a stopped delete at the cap or its last resume's invoke fails) over 5 minutes
  above 0:
  a delete a platform admin can no longer resume, M4's discard of the migration's default among them (the owner's
  decision, 2026-12-09: an alarm and the runbook's manual step now, an automatic way out after the switch).
* ``OPS_ALERTS_FREEZE_SERVICES`` — the Powertools service names of the functions that refuse a write under M3's
  freeze (7.551.00, shared/deployment_freeze.py; lib/stacks/dlq-alarms.ts ``DEPLOYMENT_FREEZE_API_SERVICES`` and each
  enabled webhook's): metric math alarms (ten services each) SUM their ``DeploymentFreezeUnreadable`` (namespace
  ``VoC``) over 5 minutes above 0. Any failed read counts: the freeze row's (every deployment write answered 503),
  and, while the freeze stands, the cut-over's mark's or the ``default`` slug's guard's (every workspace's write
  answered 503); outside a migration any count is a fault (a missing grant or ``WORKSPACES_TABLE``). The chat stream
  (Node) counts its failed reads too, in an EMF line of the same metric and namespace under the service
  ``voc-chat-stream`` (lambda/stream/src/assistant/runtime/deployment-freeze.ts), which is among the services.
* ``OPS_ALERTS_API_NAME`` / ``OPS_ALERTS_API_STAGE`` (G235): the REST API and its stage. ONE metric math alarm on
  the stage's 4XX rate (``AWS/ApiGateway`` ``4XXError`` over ``Count``, each the 5-minute Sum by ``ApiName`` and
  ``Stage``, free stage metrics; REST APIs publish no ``ThrottledRequests``, and a throttled route answers 429)
  above ``GATEWAY_4XX_RATE_THRESHOLD`` in ``GATEWAY_4XX_PERIODS`` periods running, counted only past
  ``GATEWAY_4XX_MIN_REQUESTS`` requests a period: a public form's or board's ceiling reached, a broken client or a
  scan (the throttles: lib/stacks/api-gateway.ts).
* ``OPS_ALERTS_INTAKE_QUEUE`` (only with the email inbox, 7.597.00): the intake queue. ONE alarm on its
  ``ApproximateAgeOfOldestMessage`` over one 5-minute period above ``INTAKE_AGE_THRESHOLD_SECONDS``: mail waiting
  past a day, as a consumer that no longer receives (its event source mapping disabled or deleted) leaves it.
* ``OPS_ALERTS_AGGREGATES_CHECK_SERVICE`` (8.00.00, G134): the daily aggregates reconciliation's Powertools service
  name. ONE alarm on its ``AggregatesMismatch`` (namespace ``VoC``, an EMF line shared/aggregates_check.py
  ``emit_mismatches`` prints every invocation, 0 included) over 5 minutes above 0: a counter of yesterday that does
  not match the stored items, in the deployment or a workspace (the result rows name which, and the repair).
* ``OPS_ALERTS_ENGINEERING_BROKER_SERVICE`` (8.00.00, only with the engineering agents): the broker's service. ONE
  alarm on its ``EngineeringPullRequestUnrecorded`` (namespace ``VoC``) over 5 minutes above 0: a run's pull request
  the broker could not record on the run (the readers take it from the write's done claim meanwhile).
* ``OPS_ALERTS_INGESTION_SERVICE`` (8.00.00, with any enabled ingestor): the ingestors' one service. ONE alarm on
  ``PluginSecretsRefused`` (namespace ``VoC``, plugins/_shared/base_ingestor.py) over 5 minutes above 0: a run that
  could not read or use its plugin's credentials, which leaves no run row on a scheduled run.
* ``OPS_ALERTS_API_NAME`` (8.00.00): the REST API's name. ONE metric math alarm on the share of its requests the
  gateway or a route answered 4XX (``AWS/ApiGateway`` ``4XXError`` over ``Count``), over 5 minutes above
  ``API_4XX_RATE_THRESHOLD_PERCENT`` once ``API_4XX_MIN_REQUESTS`` were made: throttling (429, the stage's per-method
  limits) among them, a busy embed of a feedback form or a token scan; the access log's ``status`` tells which.

Every count an alarm reads that the functions print themselves (the MCP, engineering, retention, workspace delete,
freeze, pull request and plugin secret ones) carries a ``Deployment`` dimension beside its ``service`` since 8.00.00
(shared/model_pick.py ``deployment_of``; shared/logging.py makes it a default dimension of every Powertools metric):
the service names are the same in every deployment, so a deployment's alarms read its own counts only, even with a
``deploymentPrefix`` deployment beside it in the same account and region.

One alarm set needs only the aggregates table (``AGGREGATES_TABLE``, which names the deployment): every deployment's
model calls. Metric math alarms (ten surfaces each) SUM
the model check's ``ModelRefused`` (namespace ``VoC``, an EMF line by ``Deployment`` and ``Surface`` that
shared/model_config.py ``count_model_check`` prints for each call the check refuses) over every surface a call can
name (``SURFACE_DEFAULTS``) of its own deployment alone (shared/model_pick.py ``deployment_of``), over 5 minutes above
0: no model of a surface's walk passes the check, so its jobs' and runs' calls are refused until it reads right or
``-c modelCheckEnforce=false`` is deployed; the data path's (the processor's enrichment, the web reviews ingestor's
reads, email intake's attachment summaries, a person's manual import) are counted and asked of Bedrock anyway (the
data path is never refused by the check, ruling FP21-1). A deployment whose alerting was already on gets them
when an admin saves alerting again.
"""
from __future__ import annotations

import os
import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import Any, Final

from shared.exceptions import ValidationError
from shared.model_pick import DEPLOYMENT_DIMENSION, UNKNOWN_DEPLOYMENT, deployment_of

ALERTS_SETTINGS_KEY: Final = {'pk': 'SETTINGS#alerts', 'sk': 'config'}
MAX_SUBSCRIBERS: Final = 10
MAX_EMAIL_LENGTH: Final = 254
# SNS lists an unconfirmed subscription with this in place of its ARN.
PENDING_CONFIRMATION: Final = 'PendingConfirmation'

PERIOD_SECONDS: Final = 300
ITERATOR_AGE_THRESHOLD_MS: Final = 15 * 60 * 1000
ITERATOR_AGE_PERIODS: Final = 3
MAX_METRICS_PER_ALARM: Final = 10
DELETE_BATCH: Final = 100

# The global MCP endpoint's custom metrics (api/mcp_global_handler.py emits them with the
# Powertools `service` dimension). Thresholds are per 5-minute period, so a single stale
# client config or one refused tool never pages anybody; a scan, a broken deploy or a loop does.
MCP_METRICS_NAMESPACE: Final = 'VoC-MCP-Global'
MCP_AUTH_DENIED_THRESHOLD: Final = 50   # refused credentials (authorizer Deny, 401, 403 Origin)
MCP_TOOL_DENIED_THRESHOLD: Final = 20   # scope / pin / admin / route 403 refusals of tool calls
MCP_TOOL_FAILED_THRESHOLD: Final = 5    # tool calls a server fault stopped (-32603)
MCP_RATE_LIMITED_THRESHOLD: Final = 30  # 429s from the per-token budget

# The engineering workspace's readers without ListBucket (engineering/workspace/store.py counts each denied read it
# takes as missing, in the shared `VoC` namespace, with the Powertools `service` dimension).
ENGINEERING_METRICS_NAMESPACE: Final = 'VoC'
ENGINEERING_DENIED_READS_METRIC: Final = 'EngineeringWorkspaceDeniedReads'
ENGINEERING_DENIED_READS_THRESHOLD: Final = 20   # per 5 minutes, across the readers

# The retention worker's failures and owed lineage passes (jobs/retention/registries.py FAILED_METRIC, OWED_METRIC).
RETENTION_METRICS_NAMESPACE: Final = 'VoC'
RETENTION_ALARM_METRICS: Final = ('RetentionRunFailed', 'RetentionLineageOwed')
# M3's hold past its end (7.534.00: jobs/retention/migration_hold.py HOLD_PAST_MAX_METRIC, printed by the retention
# worker in its hold alarm's check), alarmed on its own, by the same service.
MIGRATION_HOLD_PAST_MAX_METRIC: Final = 'MigrationHoldPastMax'

# A workspace's hard delete that failed with no resume left (jobs/workspace_delete/handler.py NEEDS_OPERATOR_METRIC):
# M4's discard among them, which leaves default `deleting`, out of every erasure's reach, until an operator acts.
WORKSPACE_DELETE_METRICS_NAMESPACE: Final = 'VoC'
WORKSPACE_DELETE_NEEDS_OPERATOR_METRIC: Final = 'WorkspaceDeleteNeedsOperator'

# M3's freeze that cannot be read (shared/deployment_freeze.py, M3-2): any count is a fault outside a migration. It
# also counts a cut-over mark that was read but is malformed (names no workspace: error type MalformedMark), once per
# container, when the container first records it (the route split's slice B).
FREEZE_METRICS_NAMESPACE: Final = 'VoC'
FREEZE_UNREADABLE_METRIC: Final = 'DeploymentFreezeUnreadable'

# (8.00.00, G134) The daily aggregates reconciliation's counters that disagree with the stored items
# (shared/aggregates_check.py ``emit_mismatches``, by the check's service): any count is drift to repair.
AGGREGATES_CHECK_METRICS_NAMESPACE: Final = 'VoC'
AGGREGATES_MISMATCH_METRIC: Final = 'AggregatesMismatch'

# (7.597.00) Mail older than this in the email intake queue alarms. A message is counted in the age metric only
# until its third receive (SQS leaves out one received three times or more), and a deferral hides it 12 hours at
# most per receive (email_intake/handler.py MAX_VISIBILITY_SECONDS), so mail a spent model budget defers is counted
# for at most about a day: never lower this below that. 36 hours leaves about 12 of the queue's 14 days.
INTAKE_AGE_THRESHOLD_SECONDS: Final = 36 * 3600

# G235: the API stage's 4XX rate that alarms (the throttles' 429s among them): a quarter of the requests, in 3
# periods running, and only once a period holds 100 requests, so a quiet deployment's few refused tokens never page.
GATEWAY_4XX_RATE_THRESHOLD: Final = 0.25
GATEWAY_4XX_PERIODS: Final = 3
GATEWAY_4XX_MIN_REQUESTS: Final = 100

# (8.00.00) A run's pull request the engineering broker could not record (engineering/connectors/broker.py
# PULL_REQUEST_UNRECORDED_METRIC), and a run that could not read or use its plugin's credentials (plugins/_shared/
# base_ingestor.py, its construction failure): each counted by the function's service and the deployment.
ENGINEERING_PULL_REQUEST_UNRECORDED_METRIC: Final = 'EngineeringPullRequestUnrecorded'
PLUGIN_SECRETS_REFUSED_METRIC: Final = 'PluginSecretsRefused'
PLUGIN_SECRETS_METRICS_NAMESPACE: Final = 'VoC'   # shared/logging.py's, as the ingestors count it

# (8.00.00) The API's 4XX share that alarms: above this percent of its requests in one 5-minute period, once at least
# API_4XX_MIN_REQUESTS were made (a quiet period's few refused calls never page). Throttles (429) are 4XX.
API_4XX_RATE_THRESHOLD_PERCENT: Final = 25
API_4XX_MIN_REQUESTS: Final = 100

# Deliberately simple and linear (every repetition is bounded or separated by a
# literal): a local part, one `@`, then two or more dot-separated domain labels.
# SNS sends the recipient a confirmation mail, which is the real check.
_EMAIL: Final = re.compile(r'[a-z0-9._%+\-]{1,64}@[a-z0-9\-]{1,63}(?:\.[a-z0-9\-]{1,63})+')

# Breach on any non-zero datapoint in a single 5-minute period.
_ANY_IN_ONE_PERIOD: Final = {'Threshold': 0, 'EvaluationPeriods': 1, 'DatapointsToAlarm': 1}

_QUEUE_DESCRIPTION: Final = (
    'This failure queue holds failed or rejected messages. Inspect them in the SQS console '
    '(Send and receive messages > Poll), fix the cause, then re-drive or purge.'
)


@dataclass(frozen=True)
class AlertTargets:
    """What this deployment alarms on, read from the Lambda environment."""

    topic_arn: str
    alarm_prefix: str
    queues: tuple[tuple[str, str], ...]
    processor_function: str
    aggregator_function: str
    ingestor_functions: tuple[str, ...]
    mcp_service: str = ''
    engineering_services: tuple[str, ...] = ()
    retention_service: str = ''
    workspace_delete_service: str = ''
    freeze_services: tuple[str, ...] = ()
    intake_queue: str = ''
    #: The REST API and its stage its 4XX rate alarm reads (G235).
    api_name: str = ''
    api_stage: str = ''
    #: (8.00.00, G134) The daily aggregates reconciliation's Powertools service name.
    aggregates_check_service: str = ''
    engineering_broker_service: str = ''
    ingestion_service: str = ''
    #: The deployment its alarms read (shared/model_pick.py ``deployment_of``): the model check's refusals, and every
    #: count by a function's service (``Deployment`` beside ``service``).
    deployment: str = UNKNOWN_DEPLOYMENT


def _csv(raw: str | None) -> list[str]:
    return [part.strip() for part in (raw or '').split(',') if part.strip()]


def _queue_pairs(raw: str | None) -> tuple[tuple[str, str], ...]:
    pairs = []
    for entry in _csv(raw):
        slug, sep, queue = entry.partition('=')
        if sep and slug.strip() and queue.strip():
            pairs.append((slug.strip(), queue.strip()))
    return tuple(pairs)


def load_targets(env: Mapping[str, str] | None = None) -> AlertTargets | None:
    """The deployment's alert targets, or None when CDK did not configure alerting."""
    source = os.environ if env is None else env
    topic_arn = source.get('OPS_ALERTS_TOPIC_ARN', '').strip()
    alarm_prefix = source.get('OPS_ALERTS_ALARM_PREFIX', '').strip()
    if not topic_arn or not alarm_prefix:
        return None
    return AlertTargets(
        topic_arn=topic_arn,
        alarm_prefix=alarm_prefix,
        queues=_queue_pairs(source.get('OPS_ALERTS_QUEUES')),
        processor_function=source.get('OPS_ALERTS_PROCESSOR_FUNCTION', '').strip(),
        aggregator_function=source.get('OPS_ALERTS_AGGREGATOR_FUNCTION', '').strip(),
        ingestor_functions=tuple(_csv(source.get('OPS_ALERTS_INGESTOR_FUNCTIONS'))),
        mcp_service=source.get('OPS_ALERTS_MCP_SERVICE', '').strip(),
        engineering_services=tuple(_csv(source.get('OPS_ALERTS_ENGINEERING_SERVICES'))),
        retention_service=source.get('OPS_ALERTS_RETENTION_SERVICE', '').strip(),
        workspace_delete_service=source.get('OPS_ALERTS_WORKSPACE_DELETE_SERVICE', '').strip(),
        freeze_services=tuple(_csv(source.get('OPS_ALERTS_FREEZE_SERVICES'))),
        intake_queue=source.get('OPS_ALERTS_INTAKE_QUEUE', '').strip(),
        api_name=source.get('OPS_ALERTS_API_NAME', '').strip(),
        api_stage=source.get('OPS_ALERTS_API_STAGE', '').strip(),
        aggregates_check_service=source.get('OPS_ALERTS_AGGREGATES_CHECK_SERVICE', '').strip(),
        engineering_broker_service=source.get('OPS_ALERTS_ENGINEERING_BROKER_SERVICE', '').strip(),
        ingestion_service=source.get('OPS_ALERTS_INGESTION_SERVICE', '').strip(),
        deployment=deployment_of(source),
    )


# ============================================
# Alarm definitions
# ============================================

def _base(targets: AlertTargets, slug: str, description: str) -> dict[str, Any]:
    return {
        'AlarmName': f'{targets.alarm_prefix}-{slug}',
        'AlarmDescription': description,
        'AlarmActions': [targets.topic_arn],
        'ComparisonOperator': 'GreaterThanThreshold',
        'TreatMissingData': 'notBreaching',
    }


def _single_metric(namespace: str, metric: str, dimension: tuple[str, str], statistic: str) -> dict[str, Any]:
    return {
        'Namespace': namespace,
        'MetricName': metric,
        'Dimensions': [{'Name': dimension[0], 'Value': dimension[1]}],
        'Period': PERIOD_SECONDS,
        'Statistic': statistic,
    }


def _service_metric(targets: AlertTargets, namespace: str, metric: str, service: str) -> dict[str, Any]:
    """The 5-minute Sum of a count a function prints by ``service``, of this deployment alone (its ``Deployment``
    dimension, 8.00.00): another deployment's counts under the same service name are no data point here."""
    return {
        'Namespace': namespace,
        'MetricName': metric,
        'Dimensions': [{'Name': DEPLOYMENT_DIMENSION, 'Value': targets.deployment},
                       {'Name': 'service', 'Value': service}],
        'Period': PERIOD_SECONDS,
        'Statistic': 'Sum',
    }


def _deployment(targets: AlertTargets) -> tuple[str, str]:
    """The dimension every summed count by ``service`` carries beside it (``_summed``'s ``fixed``)."""
    return (DEPLOYMENT_DIMENSION, targets.deployment)


def _queue_alarm(targets: AlertTargets, slug: str, queue: str) -> dict[str, Any]:
    return {
        **_base(targets, slug, _QUEUE_DESCRIPTION),
        **_single_metric('AWS/SQS', 'ApproximateNumberOfMessagesVisible', ('QueueName', queue), 'Maximum'),
        **_ANY_IN_ONE_PERIOD,
    }


def _errors_alarm(targets: AlertTargets, slug: str, function_name: str, label: str) -> dict[str, Any]:
    description = f'The {label} Lambda reported errors. Check its CloudWatch logs.'
    return {
        **_base(targets, slug, description),
        **_single_metric('AWS/Lambda', 'Errors', ('FunctionName', function_name), 'Sum'),
        **_ANY_IN_ONE_PERIOD,
    }


def _iterator_age_alarm(targets: AlertTargets, function_name: str) -> dict[str, Any]:
    description = ('The aggregator is more than 15 minutes behind the feedback stream; '
                   'dashboard metrics are stale until it catches up.')
    return {
        **_base(targets, 'aggregator-iterator-age', description),
        **_single_metric('AWS/Lambda', 'IteratorAge', ('FunctionName', function_name), 'Maximum'),
        'Threshold': ITERATOR_AGE_THRESHOLD_MS,
        'EvaluationPeriods': ITERATOR_AGE_PERIODS, 'DatapointsToAlarm': ITERATOR_AGE_PERIODS,
    }


def _summed(namespace: str, metric: str, dimension: str, values: Iterable[str], label: str,
            fixed: tuple[str, str] | None = None) -> list[dict[str, Any]]:
    """A metric math alarm's ``Metrics``: the 5-minute Sum of ``metric`` for each dimension value, and their SUM;
    ``fixed``, one more dimension every metric carries (the model check's ``Deployment``)."""
    given = [{'Name': fixed[0], 'Value': fixed[1]}] if fixed is not None else []
    metrics: list[dict[str, Any]] = [{
        'Id': f'm{index}',
        'MetricStat': {
            'Metric': {'Namespace': namespace, 'MetricName': metric,
                       'Dimensions': [*given, {'Name': dimension, 'Value': value}]},
            'Period': PERIOD_SECONDS,
            'Stat': 'Sum',
        },
        'ReturnData': False,
    } for index, value in enumerate(values)]
    ids = ','.join(metric['Id'] for metric in metrics)
    metrics.append({'Id': 'total', 'Expression': f'SUM([{ids}])', 'Label': label, 'ReturnData': True})
    return metrics


def _ingestor_alarm(targets: AlertTargets, slug: str, functions: list[str]) -> dict[str, Any]:
    description = 'A data-source ingestor reported errors. Check Administration → System → Logs and the ingestor logs.'
    return {
        **_base(targets, slug, description),
        'Metrics': _summed('AWS/Lambda', 'Errors', 'FunctionName', functions, 'Ingestor errors'),
        **_ANY_IN_ONE_PERIOD,
    }


# slug, metric, threshold, what to check. docs/mcp.md → Alarms lists the same four.
MCP_ALARMS: Final[tuple[tuple[str, str, int, str], ...]] = (
    ('mcp-auth-denied', 'AuthDenied', MCP_AUTH_DENIED_THRESHOLD,
     ('Many refused MCP credentials: a token scan, or clients still using revoked or expired tokens. '
     'Check the global MCP function logs for the token ids.')),
    ('mcp-tool-denied', 'ToolCall_denied', MCP_TOOL_DENIED_THRESHOLD,
     'Many MCP tool calls were refused by scope, project pin or access. Check the token audit logs on Connect.'),
    ('mcp-tool-failed', 'ToolCall_failed', MCP_TOOL_FAILED_THRESHOLD,
     'MCP tool calls are failing with server errors. Check the global MCP function and the domain API logs.'),
    ('mcp-rate-limited', 'RateLimited', MCP_RATE_LIMITED_THRESHOLD,
     'MCP tokens are hitting the per-token rate limit: a client may be looping. Check the token audit logs.'),
)


def _mcp_alarm(targets: AlertTargets, slug: str, metric: str, threshold: int, description: str) -> dict[str, Any]:
    return {
        **_base(targets, slug, description),
        **_service_metric(targets, MCP_METRICS_NAMESPACE, metric, targets.mcp_service),
        'Threshold': threshold, 'EvaluationPeriods': 1, 'DatapointsToAlarm': 1,
    }


def _engineering_denied_reads_alarm(targets: AlertTargets) -> dict[str, Any]:
    metrics = _summed(ENGINEERING_METRICS_NAMESPACE, ENGINEERING_DENIED_READS_METRIC, 'service',
                      targets.engineering_services, 'Denied workspace reads', fixed=_deployment(targets))
    description = ('Many reads of the engineering workspace bucket were denied and taken as missing: a bucket or KMS '
                   'key policy may be broken. Check the board, report builder and agents API logs for '
                   '"workspace: a denied read taken as missing".')
    return {
        **_base(targets, 'engineering-denied-reads', description),
        'Metrics': metrics,
        'Threshold': ENGINEERING_DENIED_READS_THRESHOLD, 'EvaluationPeriods': 1, 'DatapointsToAlarm': 1,
    }


def _retention_alarm(targets: AlertTargets) -> dict[str, Any]:
    metrics: list[dict[str, Any]] = [{
        'Id': f'm{index}',
        'MetricStat': {
            'Metric': {'Namespace': RETENTION_METRICS_NAMESPACE, 'MetricName': metric,
                       'Dimensions': [{'Name': DEPLOYMENT_DIMENSION, 'Value': targets.deployment},
                                      {'Name': 'service', 'Value': targets.retention_service}]},
            'Period': PERIOD_SECONDS,
            'Stat': 'Sum',
        },
        'ReturnData': False,
    } for index, metric in enumerate(RETENTION_ALARM_METRICS)]
    ids = ','.join(str(metric['Id']) for metric in metrics)
    metrics.append({'Id': 'total', 'Expression': f'SUM([{ids}])', 'Label': 'Retention failures and owed lineage',
                    'ReturnData': True})
    description = ('A retention window or an erasure failed, as the worker saw it (a named failure, an unexpected '
                   'error, or too many hand-overs; a timeout or a killed run shows in its Lambda Errors instead), or '
                   'owes its lineage marks (the review registries are not backfilled or miss a live project, the run '
                   'failed before its lineage pass, or its owed row could not be written). Read the erasure job or '
                   'AUDIT#retention row: its error or incomplete_reason says what to run.')
    return {**_base(targets, 'retention-runs', description), 'Metrics': metrics, **_ANY_IN_ONE_PERIOD}


def _workspace_delete_alarm(targets: AlertTargets) -> dict[str, Any]:
    description = ("A workspace's hard delete failed with no resume left (an M4 discard of the migration's default "
                   "among them, which stays deleting, out of every erasure's reach, until an operator acts). Read its "
                   "job row (voc-workspaces WSDELETE / <workspace id>: error, phase, checkpoint) and the job's logs, "
                   'then follow the runbook: "A delete that needs an operator".')
    return {
        **_base(targets, 'workspace-delete-needs-operator', description),
        **_service_metric(targets, WORKSPACE_DELETE_METRICS_NAMESPACE, WORKSPACE_DELETE_NEEDS_OPERATOR_METRIC,
                          targets.workspace_delete_service),
        **_ANY_IN_ONE_PERIOD,
    }


def _migration_hold_alarm(targets: AlertTargets) -> dict[str, Any]:
    description = ("M3's hold is past its end (the migration into default: the cut-over stopped at step 6, its freeze "
                   'and mark standing), or its end could not be read. Erasures wait no longer, default stays '
                   'read-only and its writes refused: resume the cut-over or roll it back now, as the runbook says '
                   '("A hold past its end"). Or (7.603.00) a freeze left standing with no hold and no run holding '
                   'it (a cut-over that died): every write in the deployment and in default is refused until an '
                   'operator acts: unfreeze it before a mark, roll it back after one, as the runbook says ("A freeze '
                   "left standing\"). The metric's error_type says which: hold_past_max, hold_unread, "
                   'freeze_left_standing or freeze_unread.')
    return {
        **_base(targets, 'migration-hold-past-max', description),
        **_service_metric(targets, RETENTION_METRICS_NAMESPACE, MIGRATION_HOLD_PAST_MAX_METRIC,
                          targets.retention_service),
        **_ANY_IN_ONE_PERIOD,
    }


_FREEZE_DESCRIPTION: Final = (
    "M3's freeze row, the cut-over's mark or the default slug's guard could not be read, so writes answered 503 "
    "deployment_moving (the deployment's, and every workspace's while the freeze, the mark or the guard could not be "
    'read). Outside a migration this is a fault: check the function has WORKSPACES_TABLE and its GetItems of '
    'MIGRATION#freeze, MIGRATION#mark and SLUG#default in voc-workspaces (logs: "could not be read"; the chat stream '
    'counts under its service voc-chat-stream). It also counts a cut-over mark that was read but names no workspace, '
    'once per container, so the alarm can return to OK while default\'s shared stores\' writes stay refused. The '
    'metric does not tell the two apart; the logs do (error_type MalformedMark, "names no workspace"). Fix: set the '
    'mark\'s migrated_to to default\'s workspace id, then recycle every function, since a container keeps what it saw.')


def _freeze_unreadable_alarm(targets: AlertTargets, slug: str, services: list[str]) -> dict[str, Any]:
    return {
        **_base(targets, slug, _FREEZE_DESCRIPTION),
        'Metrics': _summed(FREEZE_METRICS_NAMESPACE, FREEZE_UNREADABLE_METRIC, 'service', services,
                           'Unreadable freeze', fixed=_deployment(targets)),
        **_ANY_IN_ONE_PERIOD,
    }


_INTAKE_AGE_DESCRIPTION: Final = (
    'Mail has waited in the email intake queue for over 36 hours: the intake no longer receives it (its SQS event '
    'source mapping disabled or deleted, as by the manual hold of a migration, and not resumed). Check that the '
    'intake function\'s event source mapping is Enabled and read its logs; mail it receives and fails ends in the '
    'intake DLQ, which alarms on its own. The queue keeps a message 14 days from its arrival, and the email\'s '
    'object stays in inbound/ 90.'
)


def _intake_age_alarm(targets: AlertTargets) -> dict[str, Any]:
    """(7.597.00) The email intake queue's oldest message past ``INTAKE_AGE_THRESHOLD_SECONDS``. SQS leaves out of this
    metric a message received three times or more, so mail deferred (a spent model budget, M3's freeze) or received
    and failed drops out of it; the intake DLQ's alarm covers those paths."""
    return {
        **_base(targets, 'email-intake-age', _INTAKE_AGE_DESCRIPTION),
        **_single_metric('AWS/SQS', 'ApproximateAgeOfOldestMessage', ('QueueName', targets.intake_queue), 'Maximum'),
        'Threshold': INTAKE_AGE_THRESHOLD_SECONDS, 'EvaluationPeriods': 1, 'DatapointsToAlarm': 1,
    }


_GATEWAY_4XX_DESCRIPTION: Final = (
    'A quarter or more of the API\'s requests were refused (4XX) for 15 minutes: a public route\'s throttle reached '
    '(a 429: a feedback form\'s widget shows "Couldn\'t load this form" once its retries are spent, a submission asks '
    'the respondent to try again), a client sending bad requests, or a scan. Read Administration -> System -> Logs '
    '(warnings), then the API access log for the status and route; raise a route\'s throttle in '
    'lib/stacks/api-gateway.ts if real traffic outgrew it.'
)


def _gateway_4xx_alarm(targets: AlertTargets) -> dict[str, Any]:
    """G235: the API stage's 4XX rate above ``GATEWAY_4XX_RATE_THRESHOLD`` in ``GATEWAY_4XX_PERIODS`` periods
    running, read as 0 in a period of fewer than ``GATEWAY_4XX_MIN_REQUESTS`` requests (and with no traffic: missing
    data is not breaching)."""
    dimensions = [{'Name': 'ApiName', 'Value': targets.api_name}, {'Name': 'Stage', 'Value': targets.api_stage}]
    metrics: list[dict[str, Any]] = [{
        'Id': metric_id,
        'MetricStat': {'Metric': {'Namespace': 'AWS/ApiGateway', 'MetricName': metric, 'Dimensions': dimensions},
                       'Period': PERIOD_SECONDS, 'Stat': 'Sum'},
        'ReturnData': False,
    } for metric_id, metric in (('refused', '4XXError'), ('requests', 'Count'))]
    metrics.append({'Id': 'rate', 'Label': 'Refused share of requests', 'ReturnData': True,
                    'Expression': f'IF(requests >= {GATEWAY_4XX_MIN_REQUESTS}, refused / requests, 0)'})
    return {
        **_base(targets, 'api-4xx-rate', _GATEWAY_4XX_DESCRIPTION),
        'Metrics': metrics,
        'Threshold': GATEWAY_4XX_RATE_THRESHOLD,
        'EvaluationPeriods': GATEWAY_4XX_PERIODS, 'DatapointsToAlarm': GATEWAY_4XX_PERIODS,
    }


def _aggregates_mismatch_alarm(targets: AlertTargets) -> dict[str, Any]:
    """(8.00.00, G134) The daily aggregates reconciliation found counters that disagree with the stored items."""
    description = ("The daily aggregates reconciliation found counters that do not match yesterday's stored items "
                   '(voc-aggregates AGGREGATES_CHECK / <day>, or WS#<workspace id>#AGGREGATES_CHECK / <day>: '
                   'mismatches and repair say which and what to run). Rebuild that day from Administration '
                   '(Taxonomy, Rebuild the counters) or with scripts/retention/rebuild_aggregates.py; replay '
                   'voc-aggregator-stream-failures first with scripts/retention/replay_stream_failures.py.')
    return {
        **_base(targets, 'aggregates-mismatch', description),
        **_single_metric(AGGREGATES_CHECK_METRICS_NAMESPACE, AGGREGATES_MISMATCH_METRIC,
                         ('service', targets.aggregates_check_service), 'Sum'),
        **_ANY_IN_ONE_PERIOD,
    }


_PULL_REQUEST_UNRECORDED_DESCRIPTION: Final = (
    "The engineering broker opened or updated a run's pull request but could not record it on the run (the run's "
    "board and report read it from the write's done claim meanwhile, so nothing is lost yet). Check the broker's "
    "logs for \"broker pull request not recorded\" (the run id and the number) and the voc-engineering table's "
    'health; a later write of the same run records it again.')


def _pull_request_unrecorded_alarm(targets: AlertTargets) -> dict[str, Any]:
    return {
        **_base(targets, 'engineering-pull-request-unrecorded', _PULL_REQUEST_UNRECORDED_DESCRIPTION),
        **_service_metric(targets, ENGINEERING_METRICS_NAMESPACE, ENGINEERING_PULL_REQUEST_UNRECORDED_METRIC,
                          targets.engineering_broker_service),
        **_ANY_IN_ONE_PERIOD,
    }


_PLUGIN_SECRETS_DESCRIPTION: Final = (
    "A data source's run could not read or use its plugin's credentials (the shared secret, or a workspace's "
    "credentials parameter: unreadable, empty, not a JSON object, or no key with the plugin's prefix). A scheduled "
    'run leaves no run row, so this alarm and the plugin.failed audit event are what say so. Search the ingestor '
    'logs for "Refusing to load plugin secrets" (the plugin id, the error type), then save the credentials again in '
    "Data sources, or fix the secret's keys.")


def _plugin_secrets_alarm(targets: AlertTargets) -> dict[str, Any]:
    return {
        **_base(targets, 'plugin-secrets-refused', _PLUGIN_SECRETS_DESCRIPTION),
        **_service_metric(targets, PLUGIN_SECRETS_METRICS_NAMESPACE, PLUGIN_SECRETS_REFUSED_METRIC,
                          targets.ingestion_service),
        **_ANY_IN_ONE_PERIOD,
    }


_API_4XX_DESCRIPTION: Final = (
    f"Over {API_4XX_RATE_THRESHOLD_PERCENT}% of the API's requests in 5 minutes were answered 4XX: throttling (429, "
    'a busy feedback-form embed or ballot over its stage limit, or a looping client), a token scan (401/403), or a '
    'broken client. Read the API access log (Logs Insights: status, resourcePath, userAgent) to tell which; a '
    "route's throttle is set in lib/stacks/api-gateway.ts.")


def _api_4xx_stat(targets: AlertTargets, metric_id: str, metric: str) -> dict[str, Any]:
    return {'Id': metric_id, 'ReturnData': False, 'MetricStat': {
        'Metric': {'Namespace': 'AWS/ApiGateway', 'MetricName': metric,
                   'Dimensions': [{'Name': 'ApiName', 'Value': targets.api_name}]},
        'Period': PERIOD_SECONDS, 'Stat': 'Sum'}}


def _api_4xx_alarm(targets: AlertTargets) -> dict[str, Any]:
    """(8.00.00) The REST API's 4XX share (``AWS/ApiGateway`` by its name, which is the deployment's own): two billed
    metrics; a period under ``API_4XX_MIN_REQUESTS`` requests counts as 0."""
    rate = {'Id': 'rate', 'Label': '4XX share of requests (%)', 'ReturnData': True,
            'Expression': f'IF(requests >= {API_4XX_MIN_REQUESTS}, 100 * refused / requests, 0)'}
    return {
        **_base(targets, 'api-4xx-rate', _API_4XX_DESCRIPTION),
        'Metrics': [_api_4xx_stat(targets, 'refused', '4XXError'), _api_4xx_stat(targets, 'requests', 'Count'), rate],
        'Threshold': API_4XX_RATE_THRESHOLD_PERCENT, 'EvaluationPeriods': 1, 'DatapointsToAlarm': 1,
    }


_MODEL_REFUSED_DESCRIPTION: Final = (
    'The model check refused model calls: no model of a surface\'s walk passes it (shared/model_pick.py). Jobs and '
    'runs that call a model then fail, until the check reads right; new feedback is counted here but asked of Bedrock '
    'anyway (the data path is never refused by the check), so a right verdict leaves it as a failed call leaves it and '
    'costs Bedrock request quota, and a ModelCheckOverruled count means Bedrock served what the check fails: the '
    'verdict is wrong. Open Administration -> AI models and Check again; if the verdict is '
    'right (no access or quota for any model of the surface\'s walk), grant the account that access or quota and '
    'Check again; if it is wrong (an access read gone wrong, say), deploy with -c modelCheckEnforce=false.'
)


def model_refused_surfaces() -> list[str]:
    """Every surface a model call can name (shared/model_config.py ``SURFACE_DEFAULTS``), sorted: the alarms' list."""
    from shared.model_config import SURFACE_DEFAULTS  # (at first use: alarm definitions only)
    return sorted(SURFACE_DEFAULTS)


def _model_refused_alarm(targets: AlertTargets, slug: str, surfaces: list[str]) -> dict[str, Any]:
    """The model check's refusals (shared/model_config.py ``count_model_check``, its metric's one home): an
    EMF count by Deployment and Surface, summed over ``surfaces`` of this deployment alone (another deployment's
    refusals are no data point here). A deployment that refuses no call writes no data point: missing data is not
    breaching."""
    from shared.model_config import MODEL_CHECK_METRICS_NAMESPACE, MODEL_REFUSED_METRIC  # (at first use)
    return {
        **_base(targets, slug, _MODEL_REFUSED_DESCRIPTION),
        'Metrics': _summed(MODEL_CHECK_METRICS_NAMESPACE, MODEL_REFUSED_METRIC, 'Surface', surfaces, 'Refused calls',
                           fixed=('Deployment', targets.deployment)),
        **_ANY_IN_ONE_PERIOD,
    }


def _chunks(values: Iterable[str]) -> list[list[str]]:
    """``values`` in alarms of at most ``MAX_METRICS_PER_ALARM`` metrics."""
    items = list(values)
    return [items[start:start + MAX_METRICS_PER_ALARM] for start in range(0, len(items), MAX_METRICS_PER_ALARM)]


def alarm_definitions(targets: AlertTargets) -> list[dict[str, Any]]:
    """Every alarm alerting creates, as ``PutMetricAlarm`` arguments."""
    alarms = [_queue_alarm(targets, slug, queue) for slug, queue in targets.queues]
    if targets.processor_function:
        alarms.append(_errors_alarm(targets, 'processor-errors', targets.processor_function, 'feedback processor'))
    if targets.aggregator_function:
        alarms.append(_errors_alarm(targets, 'aggregator-errors', targets.aggregator_function, 'aggregator'))
        alarms.append(_iterator_age_alarm(targets, targets.aggregator_function))
    ingestors = list(targets.ingestor_functions)
    for start in range(0, len(ingestors), MAX_METRICS_PER_ALARM):
        chunk = ingestors[start:start + MAX_METRICS_PER_ALARM]
        number = start // MAX_METRICS_PER_ALARM + 1
        alarms.append(_ingestor_alarm(targets, 'ingestor-errors' if number == 1 else f'ingestor-errors-{number}', chunk))
    if targets.mcp_service:
        alarms.extend(_mcp_alarm(targets, *alarm) for alarm in MCP_ALARMS)
    if targets.engineering_services:
        alarms.append(_engineering_denied_reads_alarm(targets))
    if targets.retention_service:
        alarms.append(_retention_alarm(targets))
        alarms.append(_migration_hold_alarm(targets))   # 7.534.00
    if targets.workspace_delete_service:
        alarms.append(_workspace_delete_alarm(targets))
    for number, chunk in enumerate(_chunks(targets.freeze_services), start=1):
        slug = 'deployment-freeze-unreadable' if number == 1 else f'deployment-freeze-unreadable-{number}'
        alarms.append(_freeze_unreadable_alarm(targets, slug, chunk))
    if targets.intake_queue:
        alarms.append(_intake_age_alarm(targets))
    if targets.api_name and targets.api_stage:
        alarms.append(_gateway_4xx_alarm(targets))
    if targets.aggregates_check_service:
        alarms.append(_aggregates_mismatch_alarm(targets))
    if targets.engineering_broker_service:
        alarms.append(_pull_request_unrecorded_alarm(targets))
    if targets.ingestion_service:
        alarms.append(_plugin_secrets_alarm(targets))
    if targets.api_name:
        alarms.append(_api_4xx_alarm(targets))
    refusals = _chunks(model_refused_surfaces()) if targets.deployment != UNKNOWN_DEPLOYMENT else []
    for number, chunk in enumerate(refusals, start=1):
        alarms.append(_model_refused_alarm(targets, 'model-refused' if number == 1 else f'model-refused-{number}', chunk))
    return alarms


def billed_metric_count(definitions: Iterable[Mapping[str, Any]]) -> int:
    """Alarm metrics CloudWatch bills for: one per single-metric alarm, one per metric in a math alarm."""
    return sum(
        sum(1 for metric in definition['Metrics'] if 'MetricStat' in metric) if 'Metrics' in definition else 1
        for definition in definitions
    )


# ============================================
# Alarm lifecycle
# ============================================

def owned_alarms(cloudwatch: Any, targets: AlertTargets) -> list[dict[str, str]]:
    """Every metric alarm under this deployment's alert prefix: ``{name, state}``."""
    found: list[dict[str, str]] = []
    paginator = cloudwatch.get_paginator('describe_alarms')
    for page in paginator.paginate(AlarmNamePrefix=f'{targets.alarm_prefix}-', AlarmTypes=['MetricAlarm']):
        found.extend(
            {'name': alarm['AlarmName'], 'state': alarm.get('StateValue', 'INSUFFICIENT_DATA')}
            for alarm in page.get('MetricAlarms', [])
        )
    return found


def _delete(cloudwatch: Any, names: list[str]) -> None:
    for start in range(0, len(names), DELETE_BATCH):
        cloudwatch.delete_alarms(AlarmNames=names[start:start + DELETE_BATCH])


def enable_alarms(cloudwatch: Any, targets: AlertTargets) -> int:
    """Create (or overwrite) every alarm, then drop any owned alarm no longer defined; returns the count."""
    definitions = alarm_definitions(targets)
    for definition in definitions:
        cloudwatch.put_metric_alarm(**definition)
    wanted = {definition['AlarmName'] for definition in definitions}
    _delete(cloudwatch, [alarm['name'] for alarm in owned_alarms(cloudwatch, targets) if alarm['name'] not in wanted])
    return len(definitions)


def disable_alarms(cloudwatch: Any, targets: AlertTargets) -> int:
    """Delete every alarm under the alert prefix (and nothing else); returns how many."""
    names = [alarm['name'] for alarm in owned_alarms(cloudwatch, targets)]
    _delete(cloudwatch, names)
    return len(names)


# ============================================
# Email recipients
# ============================================

def normalize_email(raw: object) -> str:
    """A lower-cased, trimmed address, or ValidationError. Never echoes the value back."""
    if not isinstance(raw, str):
        raise ValidationError('email must be a string')
    email = raw.strip().lower()
    if not email or len(email) > MAX_EMAIL_LENGTH or not _EMAIL.fullmatch(email):
        raise ValidationError('email is not a valid address')
    return email


def email_subscriptions(sns: Any, topic_arn: str) -> list[dict[str, str]]:
    """The topic's email subscriptions: ``{email, arn}`` (arn is PendingConfirmation until confirmed)."""
    found: list[dict[str, str]] = []
    paginator = sns.get_paginator('list_subscriptions_by_topic')
    for page in paginator.paginate(TopicArn=topic_arn):
        found.extend(
            {'email': str(sub.get('Endpoint', '')).lower(), 'arn': str(sub.get('SubscriptionArn', ''))}
            for sub in page.get('Subscriptions', [])
            if sub.get('Protocol') == 'email'
        )
    return found


def subscriber_view(subscriptions: list[dict[str, str]]) -> list[dict[str, str]]:
    """What the admin page shows: address and status, sorted by address, one row per address."""
    by_email: dict[str, str] = {}
    for sub in subscriptions:
        status = 'pending' if sub['arn'] == PENDING_CONFIRMATION else 'confirmed'
        if by_email.get(sub['email']) != 'confirmed':
            by_email[sub['email']] = status
    return [{'email': email, 'status': status} for email, status in sorted(by_email.items())]


def subscribe(sns: Any, topic_arn: str, email: str) -> str:
    """Start an email subscription; SNS mails the recipient a confirmation link. Returns its ARN."""
    response = sns.subscribe(TopicArn=topic_arn, Protocol='email', Endpoint=email, ReturnSubscriptionArn=True)
    return str(response.get('SubscriptionArn', ''))


def unsubscribe(sns: Any, subscription_arn: str) -> None:
    """Remove one subscription (confirmed, or pending when its ARN was recorded at subscribe time)."""
    sns.unsubscribe(SubscriptionArn=subscription_arn)
