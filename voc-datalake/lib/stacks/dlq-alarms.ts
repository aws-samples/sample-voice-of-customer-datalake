/**
 * The operational alarm topic and the failure queues alerting watches (#247).
 *
 * Every queue that records work the platform gave up on — the processing DLQ,
 * the ingestion schedule DLQ, the memory-extract DLQ, the aggregator stream
 * failures and the API async-invoke failures — can alarm the moment it holds a
 * message. Those alarms (plus processor / aggregator / ingestor errors) are NOT
 * deployed by CDK: an admin turns alerting on in Settings → Logs → Alerts, and
 * the logs API creates them at runtime (lambda/shared/ops_alerts.py). An alarm
 * costs money every hour it exists, so none exists until someone will hear it.
 *
 * ONE SNS topic carries every alarm. VocCoreStack owns it (a topic has no fixed
 * cost); the logs API addresses it, and every watched queue and function, by its
 * deterministic, prefix-aware name — the same pattern as lib/utils/function-names.ts —
 * so no cross-stack export is added. VocApiStack adds no queue of its own
 * (resource ceiling, see API_ASYNC_FAILURES_QUEUE_BASE_NAME).
 */
import * as cdk from 'aws-cdk-lib';
import * as iam from 'aws-cdk-lib/aws-iam';
import * as kms from 'aws-cdk-lib/aws-kms';
import * as sns from 'aws-cdk-lib/aws-sns';
import * as sqs from 'aws-cdk-lib/aws-sqs';
import { terminalFailureQueue } from '../utils/terminal-failure-queue';
import { Construct } from 'constructs';
import type { PluginManifest } from '../plugin-loader';
import { MEMORY_EXTRACT_DLQ_BASE_NAME } from './memory-workers';
import { BRIEFING_DLQ_BASE_NAME } from './briefing-worker';
import { RETENTION_FAILURES_QUEUE_BASE_NAME, RETENTION_FAILURES_SLUG } from './retention-invoke';
import { PII_SILVER_REWRITE_DLQ_BASE_NAME, PII_SILVER_REWRITE_DLQ_SLUG } from './retention-rewrite-queue';
import {
  AGGREGATES_CHECK_FUNCTION_BASE_NAME, GLOBAL_MCP_SERVICE_NAME, INGESTOR_SERVICE_NAME, REST_API_BASE_NAME,
  RETENTION_FUNCTION_BASE_NAME, WORKSPACE_DELETE_FUNCTION_BASE_NAME,
} from '../utils/function-names';
import { inboundEmailConfig } from '../utils/inbound-email';
import { workspaceHardDeleteEnabled } from '../utils/workspace-hard-delete';
import { engineeringAgentsEnabled } from './engineering-broker';

/** Base physical name of the operational alarm topic (run through `uniqueName()`). */
export const ALARM_TOPIC_BASE_NAME = 'voc-ops-alarms';

/**
 * Base physical name of the API async-invoke failure queue (#253). VocCoreStack
 * owns the queue; VocApiStack's async-invoked Lambdas address it
 * by this name. VocApiStack synthesizes 497 resources with every plugin enabled
 * (CloudFormation's ceiling is 500), so the queue and its TLS policy live in Core.
 */
export const API_ASYNC_FAILURES_QUEUE_BASE_NAME = 'voc-api-async-failures';

/** Base physical names of the other failure queues alerting watches (each owning stack's `uniqueName()`). */
export const PROCESSING_DLQ_BASE_NAME = 'voc-processing-dlq';
export const INGEST_SCHEDULE_DLQ_BASE_NAME = 'voc-ingest-schedule-dlq';
export const AGGREGATOR_STREAM_FAILURES_BASE_NAME = 'voc-aggregator-stream-failures';
/** The email inbox's dead-letter queue (VocIngestionStack, only with `-c inboundEmailDomain`). */
export const EMAIL_INTAKE_DLQ_BASE_NAME = 'voc-email-intake-dlq';
/** The email inbox's intake queue (VocIngestionStack's `uniqueName('voc-email-intake')`; 7.597.00): its oldest
 *  message's age alarms (shared/ops_alerts.py `_intake_age_alarm`). */
export const EMAIL_INTAKE_QUEUE_BASE_NAME = 'voc-email-intake';
/**
 * The engineering bus's dead-letter queue (VocProcessingStack, with the engineering agents, on by default;
 * engineering-bus.ts): the inbox rule's undelivered events, the router's, the delivery function's and the report
 * builder's failed invocations, the supervisor's undelivered ticks.
 */
export const ENGINEERING_DLQ_BASE_NAME = 'voc-engineering-dlq';

/**
 * The Powertools service names of the engineering workspace's readers that take a denied read as missing (each counts
 * it as `EngineeringWorkspaceDeniedReads`): the agents API, the board API and the report builder (engineering-bus.ts),
 * and the runtime, whose run retrospective reads the gate records (engineering-runtime.ts). A test pins each to a
 * function's POWERTOOLS_SERVICE_NAME with the engineering agents. Like the MCP alarms' service, they are the
 * same in every deployment; the alarm reads the deployment's `Deployment` dimension beside them (8.00.00).
 */
export const ENGINEERING_WORKSPACE_READER_SERVICES = [
  'voc-agents-api', 'voc-engineering-board', 'voc-engineering-reports', 'voc-engineering-runtime',
] as const;

/** Base physical names of the processing Lambdas whose errors alerting watches. */
export const FEEDBACK_PROCESSOR_FUNCTION_BASE_NAME = 'voc-feedback-processor';
export const AGGREGATOR_FUNCTION_BASE_NAME = 'voc-aggregation-processor';

/** Base physical name of an enabled plugin's ingestor Lambda. */
export function ingestorFunctionBaseName(pluginId: string): string {
  return `voc-ingestor-${pluginId}`;
}

export interface AlarmTopicProps {
  /** Physical topic name: `uniqueName(ALARM_TOPIC_BASE_NAME)` of the owning stack. */
  topicName: string;
  /**
   * The leading part every alarm name that notifies this topic shares, e.g.
   * `voc-` (or `stg-voc-` on a prefixed deployment): the owning stack's
   * `prefixed(ALARM_NAME_PREFIX)`. Scopes the CloudWatch publish grant to this
   * deployment's alarms. Every runtime alarm is named `uniqueName(OPS_ALERT_ALARM_BASE_NAME)-<slug>`.
   */
  alarmNamePrefix: string;
  /**
   * The Core data key: the deployment's one customer-managed key encrypts the topic too. A concrete
   * `kms.Key`, because `addToResourcePolicy` on an imported key silently adds nothing.
   */
  key: kms.Key;
}

/** Base of every alarm name (`voc-…`); run through the owning stack's `prefixed()`. */
export const ALARM_NAME_PREFIX = 'voc-';

/** Sid of the topic-policy statement that lets CloudWatch alarms publish. */
export const ALARM_PUBLISH_SID = 'AllowCloudWatchAlarmsToPublish';

/**
 * The topic-policy Allow CloudWatch alarms need to publish (F2, 2026-10).
 *
 * `enforceSSL: true` makes CDK write an explicit AWS::SNS::TopicPolicy, which
 * REPLACES SNS's default access policy (the one that let same-account sources
 * publish). Without this statement the policy is only the TLS Deny and every
 * alarm action fails with "CloudWatch Alarms is not authorized to perform:
 * SNS:Publish". Least privilege: publish only, only from this account's
 * alarms whose names start with `alarmNamePrefix`.
 */
function alarmPublishStatement(topic: sns.ITopic, alarmNamePrefix: string): iam.PolicyStatement {
  const stack = cdk.Stack.of(topic);
  return new iam.PolicyStatement({
    sid: ALARM_PUBLISH_SID,
    effect: iam.Effect.ALLOW,
    principals: [new iam.ServicePrincipal('cloudwatch.amazonaws.com')],
    actions: ['sns:Publish'],
    resources: [topic.topicArn],
    conditions: {
      StringEquals: { 'aws:SourceAccount': stack.account },
      ArnLike: { 'aws:SourceArn': alarmSourceArnPattern(stack, alarmNamePrefix) },
    },
  });
}

/** ARN pattern of this deployment's alarms: `arn:…:cloudwatch:<region>:<account>:alarm:<alarmNamePrefix>*`. */
function alarmSourceArnPattern(stack: cdk.Stack, alarmNamePrefix: string): string {
  return `arn:${stack.partition}:cloudwatch:${stack.region}:${stack.account}:alarm:${alarmNamePrefix}*`;
}

/**
 * The KMS-encrypted, TLS-only alarm topic (VocCoreStack only), under the Core data key.
 *
 * One customer-managed key for the whole deployment (owner decision, the tenet 7
 * baseline: a key costs about $1 a month, so the deployment has exactly one).
 * CloudWatch publishes as the cloudwatch.amazonaws.com service principal, which
 * cannot use the AWS-managed `alias/aws/sns` key, so the Core key's policy admits
 * it: `kms:Decrypt` / `kms:GenerateDataKey*`, only for calls from this account
 * (`aws:SourceAccount`), the condition the separate alarm key carried in
 * production before. The topic policy (above) additionally limits publishing to
 * this deployment's alarms (`aws:SourceArn`). Narrowing the KEY statement by
 * `aws:SourceArn` too is a follow-up once a deployed alarm proves CloudWatch sends
 * that key on its KMS calls: if it did not, every notification would stop with no
 * synth or test failure. SNS documents no encryption-context key
 * (https://docs.aws.amazon.com/sns/latest/dg/sns-key-management.html), so none is
 * relied on. This reverses the earlier choice of a separate key on purpose: the
 * statement is `Resource: '*'` on the key that protects every table and bucket,
 * and that widening is accepted, bounded by the service principal and the account.
 */
export function createAlarmTopic(scope: Construct, id: string, props: AlarmTopicProps): void {
  // A plain construct with the same id keeps every logical id the class form had.
  const construct = new Construct(scope, id);
  const stack = cdk.Stack.of(construct);

  props.key.addToResourcePolicy(new iam.PolicyStatement({
    sid: ALARM_PUBLISH_SID,
    principals: [new iam.ServicePrincipal('cloudwatch.amazonaws.com')],
    actions: ['kms:Decrypt', 'kms:GenerateDataKey*'],
    resources: ['*'],
    conditions: {
      StringEquals: { 'aws:SourceAccount': stack.account },
    },
  }));

  const topic = new sns.Topic(construct, 'Topic', {
    topicName: props.topicName,
    displayName: 'VoC operational alarms',
    masterKey: props.key,
    enforceSSL: true,
  });
  // The key grant above is not enough: the topic policy must Allow too.
  topic.addToResourcePolicy(alarmPublishStatement(topic, props.alarmNamePrefix));
}

/**
 * Durable record of API async invocations that failed or expired (#253): the
 * on-failure destination of every VocApiStack Lambda invoked with
 * InvocationType='Event' (see `importApiAsyncFailureQueue`). CMK-encrypted like
 * every other queue in the app, TLS-only, 14 days (SQS's ceiling) to inspect and
 * re-drive by hand. VocCoreStack only.
 */
export function createApiAsyncFailureQueue(scope: Construct, id: string, queueName: string, key: kms.IKey): sqs.Queue {
  return terminalFailureQueue(scope, id, queueName, key, 'a Lambda async');
}

/**
 * The Core-owned API async-failure queue, addressed by name from VocApiStack.
 * `keyArn` makes a destination grant include the CMK the queue is encrypted with.
 */
export function importApiAsyncFailureQueue(scope: Construct, id: string, queueName: string, key: kms.IKey): sqs.IQueue {
  return sqs.Queue.fromQueueAttributes(scope, id, {
    queueArn: cdk.Stack.of(scope).formatArn({ service: 'sqs', resource: queueName }),
    keyArn: key.keyArn,
  });
}

/**
 * Base of every runtime alert alarm name: `uniqueName(OPS_ALERT_ALARM_BASE_NAME)-<slug>`.
 * It starts with ALARM_NAME_PREFIX, so the topic's publish grant covers it, and it
 * is reserved for alerting, so the logs API's CloudWatch grant is scoped to it and
 * "turn off" may delete everything under it.
 */
export const OPS_ALERT_ALARM_BASE_NAME = `${ALARM_NAME_PREFIX}alerts`;

interface OpsAlertsInputs {
  /** The stack the logs API Lambda lives in (for ARNs). */
  stack: cdk.Stack;
  /** That stack's prefix-aware `uniqueName()`. */
  uniqueName: (baseName: string) => string;
  /** The enabled plugins (pluginStatus); only those with an ingestor are watched. */
  enabledPlugins: PluginManifest[];
}

interface OpsAlertsWiring {
  environment: Record<string, string>;
  statements: iam.PolicyStatement[];
  /** The two alarm ARNs the statements grant on; both end in a wildcard (see OPS_ALERTS_NAG_REASON). */
  alarmArns: string[];
}

/**
 * (8.00.00, G119) The watched queues whose bodies are never shown on the logs page and never received by the logs API:
 * counted only (LOCKSTEP with lambda/shared/ops_alerts.py `COUNTED_ONLY_QUEUES`). voc-retention's failure record holds
 * an erasure's event, which carries the erased value (retention-invoke.ts).
 */
export const COUNTED_ONLY_QUEUE_SLUGS: readonly string[] = [RETENTION_FAILURES_SLUG];

/** `slug=queueName` for every failure queue this deployment has. */
function watchedQueues(inputs: OpsAlertsInputs): string {
  const scheduled = inputs.enabledPlugins.some((p) => p.infrastructure.ingestor?.enabled && p.infrastructure.ingestor.schedule);
  const queues: [string, string][] = [
    ['processing-dlq', PROCESSING_DLQ_BASE_NAME],
    // Created by VocIngestionStack only when an enabled plugin has a schedule.
    ...(scheduled ? [['ingest-schedule-dlq', INGEST_SCHEDULE_DLQ_BASE_NAME] satisfies [string, string]] : []),
    ['aggregator-stream-failures', AGGREGATOR_STREAM_FAILURES_BASE_NAME],
    ['memory-extract-dlq', MEMORY_EXTRACT_DLQ_BASE_NAME],
    ['briefing-dlq', BRIEFING_DLQ_BASE_NAME],
    // Created by VocIngestionStack only when the email inbox is on.
    ...(inboundEmailConfig(inputs.stack.node) ? [['email-intake-dlq', EMAIL_INTAKE_DLQ_BASE_NAME] satisfies [string, string]] : []),
    ['api-async-failures', API_ASYNC_FAILURES_QUEUE_BASE_NAME],
    // (8.00.00, G119) voc-retention's failure record (VocProcessingStack, every build; retention-invoke.ts).
    [RETENTION_FAILURES_SLUG, RETENTION_FAILURES_QUEUE_BASE_NAME],
    // (8.00.00, the review's cdk-iam-06) the Silver rewrite requests voc-retention could not run (VocProcessingStack,
    // every build; retention-rewrite-queue.ts): a message names an item and its window, never a text.
    [PII_SILVER_REWRITE_DLQ_SLUG, PII_SILVER_REWRITE_DLQ_BASE_NAME],
    // Created by VocProcessingStack only with the engineering agents.
    ...(engineeringAgentsEnabled(inputs.stack) ? [['engineering-dlq', ENGINEERING_DLQ_BASE_NAME] satisfies [string, string]] : []),
  ];
  return queues.map(([slug, base]) => `${slug}=${inputs.uniqueName(base)}`).join(',');
}

/** The Powertools service of every Python API function that refuses a deployment write under M3's freeze
 *  (lambda/shared/deployment_freeze.py), the assist twins sharing their API's, the workspaces API's (its middleware
 *  and handler refuse in the marked workspace and before a new account; its role reads the whole table, so it has no
 *  freeze grant of its own, but it counts a failed read all the same), and the chat stream's (Node: its EMF line
 *  names `voc-chat-stream`, `FREEZE_METRIC_SERVICE` in lambda/stream/src/assistant/runtime/deployment-freeze.ts). */
const DEPLOYMENT_FREEZE_API_SERVICES = [
  'voc-agents-api', 'voc-ballots-api', 'voc-chat-api', 'voc-chat-stream', 'voc-data-explorer-api', 'voc-engagement-api',
  'voc-feedback-edit-api', 'voc-feedback-form-api', 'voc-integrations-api', 'voc-logs-api', 'voc-manual-import-api',
  'voc-mcp-tokens-api', 'voc-memory-api', 'voc-projects-api', 'voc-radar-api', 'voc-s3-import-api',
  'voc-scrapers-api', 'voc-settings-api', 'voc-users-api', 'voc-workspaces-api',
] as const;

/** The engineering broker's Powertools service (engineering-broker.ts): its pull request records it could not write
 *  are counted under it (alerting's engineering-pull-request-unrecorded alarm, 8.00.00). */
export const ENGINEERING_BROKER_SERVICE = 'voc-engineering-broker';

/** The engineering agents' function URLs that refuse their writes under M3's freeze (3g3-c Option A's rest, slice
 *  2a: lambda/engineering/freeze.py), each counting a failed read as `DeploymentFreezeUnreadable` under its Powertools
 *  service (engineering-bus.ts's board, engineering-broker.ts's broker), only with the engineering agents. */
const ENGINEERING_FREEZE_SERVICES = ['voc-engineering-board', ENGINEERING_BROKER_SERVICE] as const;

/** The refusing APIs' services, each enabled webhook's (`voc-webhook-<plugin>`, api-stack.ts) and, with the
 *  engineering agents, their two function URLs'. */
function deploymentFreezeServices(enabledPlugins: PluginManifest[], engineering: boolean): string[] {
  const webhooks = enabledPlugins.filter((p) => p.infrastructure.webhook?.enabled).map((p) => `voc-webhook-${p.id}`);
  return [...DEPLOYMENT_FREEZE_API_SERVICES, ...webhooks, ...(engineering ? ENGINEERING_FREEZE_SERVICES : [])];
}

/**
 * The environment and least-privilege grants the logs API needs to run alerting
 * (lambda/shared/ops_alerts.py reads the same variable names). Every resource is
 * exact: the one topic, and alarms under this deployment's alert prefix only.
 */
export function opsAlertsWiring(inputs: OpsAlertsInputs): OpsAlertsWiring {
  const { stack, uniqueName } = inputs;
  const topicArn = stack.formatArn({ service: 'sns', resource: uniqueName(ALARM_TOPIC_BASE_NAME) });
  const alarmPrefix = uniqueName(OPS_ALERT_ALARM_BASE_NAME);
  const ingestors = inputs.enabledPlugins
    .filter((p) => p.infrastructure.ingestor?.enabled)
    .map((p) => uniqueName(ingestorFunctionBaseName(p.id)));
  const alarmArn = (resourceName: string) => stack.formatArn({
    service: 'cloudwatch', resource: 'alarm', resourceName, arnFormat: cdk.ArnFormat.COLON_RESOURCE_NAME,
  });
  const prefixedAlarms = alarmArn(`${alarmPrefix}-*`);
  const allAlarms = alarmArn('*');
  return {
    environment: {
      OPS_ALERTS_TOPIC_ARN: topicArn,
      OPS_ALERTS_ALARM_PREFIX: alarmPrefix,
      OPS_ALERTS_QUEUES: watchedQueues(inputs),
      OPS_ALERTS_PROCESSOR_FUNCTION: uniqueName(FEEDBACK_PROCESSOR_FUNCTION_BASE_NAME),
      OPS_ALERTS_AGGREGATOR_FUNCTION: uniqueName(AGGREGATOR_FUNCTION_BASE_NAME),
      OPS_ALERTS_INGESTOR_FUNCTIONS: ingestors.join(','),
      // Powertools `service` of /mcp/global (the same in every deployment; its alarms read `Deployment` beside it).
      OPS_ALERTS_MCP_SERVICE: GLOBAL_MCP_SERVICE_NAME,
      // The retention worker's service (7.93.00): one alarm on its failed runs and owed lineage passes (EMF lines,
      // lambda/jobs/retention/registries.py `emit`; shared/ops_alerts.py `_retention_alarm`).
      OPS_ALERTS_RETENTION_SERVICE: RETENTION_FUNCTION_BASE_NAME,
      // (8.00.00, G119) and the worker itself: its Lambda Errors and AsyncEventsDropped join that alarm (a timeout, an
      // out-of-memory, a kill or a dropped event prints no line of its own).
      OPS_ALERTS_RETENTION_FUNCTION: uniqueName(RETENTION_FUNCTION_BASE_NAME),
      // (8.00.00, G134) the daily aggregates reconciliation's service: one alarm on its AggregatesMismatch (EMF lines,
      // lambda/shared/aggregates_check.py `emit_mismatches`; shared/ops_alerts.py `_aggregates_mismatch_alarm`).
      OPS_ALERTS_AGGREGATES_CHECK_SERVICE: AGGREGATES_CHECK_FUNCTION_BASE_NAME,
      // Only with the hard delete: one alarm on a delete that failed with no resume left (M4's discard among them;
      // lambda/jobs/workspace_delete/handler.py `NEEDS_OPERATOR_METRIC`, shared/ops_alerts.py `_workspace_delete_alarm`).
      ...(workspaceHardDeleteEnabled(stack)
        ? { OPS_ALERTS_WORKSPACE_DELETE_SERVICE: WORKSPACE_DELETE_FUNCTION_BASE_NAME } : {}),
      // M3-2 (7.551.00): the functions that refuse a deployment write under M3's freeze, and so print
      // DeploymentFreezeUnreadable when the row cannot be read, and once per container for a cut-over mark read but
      // malformed (names no workspace; shared/ops_alerts.py `_freeze_unreadable_alarm`, whose description says both;
      // held to the template's functions by api-stack-freeze-read.test.ts).
      OPS_ALERTS_FREEZE_SERVICES: deploymentFreezeServices(inputs.enabledPlugins, engineeringAgentsEnabled(stack))
        .join(','),
      // Only with the engineering agents: one alarm on their workspace readers' denied reads (shared/ops_alerts.py).
      ...(engineeringAgentsEnabled(stack)
        ? { OPS_ALERTS_ENGINEERING_SERVICES: ENGINEERING_WORKSPACE_READER_SERVICES.join(',') } : {}),
      // Only with the email inbox (7.597.00): one alarm on the intake queue's oldest message's age.
      ...(inboundEmailConfig(stack.node)
        ? { OPS_ALERTS_INTAKE_QUEUE: uniqueName(EMAIL_INTAKE_QUEUE_BASE_NAME) } : {}),
      // 8.00.00: the broker's unrecorded pull requests (with the engineering agents), the ingestors' refused plugin
      // secrets (with any ingestor) and the REST API's 4XX share, each one alarm (shared/ops_alerts.py).
      ...(engineeringAgentsEnabled(stack) ? { OPS_ALERTS_ENGINEERING_BROKER_SERVICE: ENGINEERING_BROKER_SERVICE } : {}),
      ...(ingestors.length > 0 ? { OPS_ALERTS_INGESTION_SERVICE: INGESTOR_SERVICE_NAME } : {}),
      OPS_ALERTS_API_NAME: uniqueName(REST_API_BASE_NAME),
    },
    statements: [
      new iam.PolicyStatement({
        actions: ['cloudwatch:PutMetricAlarm', 'cloudwatch:DeleteAlarms'],
        resources: [prefixedAlarms],
      }),
      // DescribeAlarms is a LIST call: CloudWatch authorizes it against `alarm:*` even with an
      // AlarmNamePrefix (a prefix-scoped grant answers AccessDenied, seen live in 5.01.00). It
      // only reads alarm metadata; the writes above stay pinned to the deployment's prefix.
      new iam.PolicyStatement({
        actions: ['cloudwatch:DescribeAlarms'],
        resources: [allAlarms],
      }),
      new iam.PolicyStatement({
        actions: ['sns:Subscribe', 'sns:Unsubscribe', 'sns:ListSubscriptionsByTopic'],
        resources: [topicArn],
      }),
    ],
    alarmArns: [prefixedAlarms, allAlarms],
  };
}

/** Why the alarm-ARN wildcards are the narrowest grants possible (cdk-nag AwsSolutions-IAM5). */
export const OPS_ALERTS_NAG_REASON = 'Alerting creates and deletes its CloudWatch alarms at runtime, so they are addressed '
  + 'by name prefix: the ARN pins this account, region and the deployment\'s reserved voc-alerts-<account>-<region>- prefix; '
  + 'no other alarm matches. cloudwatch:DescribeAlarms alone is granted on alarm:* because CloudWatch authorizes that '
  + 'read-only list call against alarm:* even when it is filtered by AlarmNamePrefix';
