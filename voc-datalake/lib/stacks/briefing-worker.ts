/**
 * The per-user morning brief (VocProcessingStack) — docs/briefing.md.
 *
 *   EventBridge 15 min → voc-briefing (dispatch) → SQS voc-briefing (+DLQ) → voc-briefing (build)
 *   POST /settings/my-briefing/refresh (VocApiStack, settings API) ─────────┘
 *   build → SNS voc-briefing-<acct>-<region> (KMS) → the reader's own email subscription
 *
 * One function, two entry points: the schedule reads the migration's freeze row
 * (voc-workspaces, its keys), the `BRIEFSUB` subscriber partition and, through the platform's listing, each active
 * workspace's own subscriber rows (nobody subscribed = one empty Query per scope per tick), and the
 * queue builds one user's brief at a time, at most 2 concurrently, so briefs never
 * crowd the Bedrock quota. Pay per use only: no provisioned capacity, no always-on
 * compute; a deployment where nobody subscribes or presses Refresh makes no model call.
 *
 * The topic has no subscriptions in the template: the settings API subscribes a
 * user's own verified Cognito email at runtime, with the filter policy
 * `{"sub": [<sub>]}`, and every message carries that `sub` attribute.
 */
import * as cdk from 'aws-cdk-lib';
import * as cognito from 'aws-cdk-lib/aws-cognito';
import * as dynamodb from 'aws-cdk-lib/aws-dynamodb';
import * as events from 'aws-cdk-lib/aws-events';
import * as iam from 'aws-cdk-lib/aws-iam';
import * as kms from 'aws-cdk-lib/aws-kms';
import * as lambda from 'aws-cdk-lib/aws-lambda';
import * as lambdaEventSources from 'aws-cdk-lib/aws-lambda-event-sources';
import * as sns from 'aws-cdk-lib/aws-sns';
import * as sqs from 'aws-cdk-lib/aws-sqs';
import { Construct } from 'constructs';

import { WORKSPACE_ID_PATTERN } from './core-buckets';

import { grantClaudeModels } from '../utils/claude-model-grant';
import { grantEmbeddingModel } from '../utils/memory-recall-grant';
import { grantScheduledRunRecord } from '../utils/scheduled-run-grant';
import { grantKeyScopedWrites } from '../utils/table-write-grants';
import { createWorkerFunction, scheduleWorker, workerRole } from '../utils/worker-lambda';
import { workspaceListingQueryStatement } from '../utils/workspace-listing-grant';
import { grantMigrationFreezeRead, grantMigrationMarkRead, grantWorkspaceMembershipReads } from '../utils/workspace-resolution-grants';

/** Base physical name of the brief queue, function and topic (`uniqueName()` adds account + region). */
const BRIEFING_BASE_NAME = 'voc-briefing';
/**
 * (8.00.00, W7b) The morning brief's citation index in voc-aggregates (lambda/shared/briefing_citations.py): one
 * partition a scope, the deployment's `BRIEFCITE` and a workspace's `WS#{ws}#BRIEFCITE` (one workspace id a pattern:
 * `?` a character, since IAM's `*` would also match `#`). Its writers' deletes (the worker's stale rows,
 * voc-retention's of an erased review) are pinned to exactly them; nothing else lives there.
 */
export const BRIEFCITE_PARTITIONS = ['BRIEFCITE', `WS#${WORKSPACE_ID_PATTERN}#BRIEFCITE`] as const;
export const BRIEFING_DLQ_BASE_NAME = 'voc-briefing-dlq';
const BUILD_TIMEOUT = cdk.Duration.minutes(5);
/** At most this many briefs are built at once (the Bedrock quota is shared). */
export const BRIEFING_MAX_CONCURRENCY = 2;

export interface BriefingWorkerProps {
  /** The owning stack's prefix-aware `uniqueName()`. */
  uniqueName: (baseName: string) => string;
  layer: lambda.ILayerVersion;
  kmsKey: kms.IKey;
  feedbackTable: dynamodb.ITable;
  aggregatesTable: dynamodb.ITable;
  memoryTable: dynamodb.ITable;
  agentsTable: dynamodb.ITable;
  projectsTable: dynamodb.ITable;
  /** voc-radar, read-only: the Radar cards on Home (lambda/briefing/radar_cards.py). */
  radarTable: dynamodb.ITable;
  userPool: cognito.IUserPool;
  /** voc-workspaces: the dispatch reads the migration's freeze row only (its keys), lambda/briefing/handler.py. */
  workspacesTable: dynamodb.ITable;
}

/** The worker (build + dispatch); the caller wires its brief-ready notices (lib/utils/realtime.ts). */
export function createBriefingWorker(scope: Construct, id: string, props: BriefingWorkerProps): lambda.Function {
  // A plain construct with the same id keeps every logical id the class form had.
  const worker = new Construct(scope, id);
  const queue = createBriefingQueue(worker, props);
  const topic = new sns.Topic(worker, 'Topic', {
    topicName: props.uniqueName(BRIEFING_BASE_NAME),
    displayName: 'VoC morning brief',
    masterKey: props.kmsKey,
    enforceSSL: true,
  });
  return createBriefingFunction(worker, props, queue, topic);
}

/** A CMK-encrypted, TLS-only queue, destroyed with the stack (it holds only build requests). */
function briefingQueueWith(worker: Construct, kmsKey: kms.IKey, id: string, props: sqs.QueueProps): sqs.Queue {
  return new sqs.Queue(worker, id, {
    ...props, encryption: sqs.QueueEncryption.KMS, encryptionMasterKey: kmsKey,
    enforceSSL: true, removalPolicy: cdk.RemovalPolicy.DESTROY,
  });
}

function createBriefingQueue(worker: Construct, props: BriefingWorkerProps): sqs.Queue {
  const { uniqueName, kmsKey } = props;
  const dlq = briefingQueueWith(worker, kmsKey, 'DLQ', {
    queueName: uniqueName(BRIEFING_DLQ_BASE_NAME), retentionPeriod: cdk.Duration.days(14),
  });
  return briefingQueueWith(worker, kmsKey, 'Queue', {
    queueName: uniqueName(BRIEFING_BASE_NAME),
    // >= 6x the function timeout (AWS guidance for an SQS event source).
    visibilityTimeout: cdk.Duration.seconds(BUILD_TIMEOUT.toSeconds() * 6),
    deadLetterQueue: { queue: dlq, maxReceiveCount: 3 },
  });
}

function grantBriefingReads(worker: Construct, props: BriefingWorkerProps, role: iam.Role): void {
  const { kmsKey, feedbackTable, aggregatesTable, memoryTable, agentsTable, projectsTable, radarTable, userPool } = props;
  // Reviews on the date / urgency indexes (signals, quotes).
  // Urgent reviews: keys from the urgency index (INCLUDE projection), then the fields by key.
  feedbackTable.grant(role, 'dynamodb:BatchGetItem', 'dynamodb:Query');
  // Counters, category config, access rows, preferences, BRIEF#/BRIEFORG#/BRIEFSUB rows and (8.00.00, W7b) the
  // brief citation index's rows put before each write of a brief (lambda/shared/briefing_citations.py), whose
  // erasure marks it reads back in one BatchGetItem after the write.
  aggregatesTable.grant(role, 'dynamodb:GetItem', 'dynamodb:PutItem', 'dynamodb:UpdateItem', 'dynamodb:Query',
    'dynamodb:BatchGetItem');
  // Its one delete: the index rows of the reviews a rewritten brief no longer cites, on the index's partitions only
  // (`BRIEFCITE_PARTITIONS`; a brief row is never deleted).
  grantKeyScopedWrites(aggregatesTable, role, ['DeleteItem'], BRIEFCITE_PARTITIONS);
  // Memory recall (pool Query, touch-used UpdateItem) and the review queue counts.
  memoryTable.grant(role, 'dynamodb:Query', 'dynamodb:UpdateItem');
  // Agents listing (needs_human runs).
  agentsTable.grant(role, 'dynamodb:Query');
  // The reader's projects (by-type index) and their own MCP tokens (pointer Query + BatchGet).
  projectsTable.grant(role, 'dynamodb:Query', 'dynamodb:BatchGetItem');
  // Radar cards: releases, counters and reviews (Query), the stored brand list (GetItem). Never a write.
  radarTable.grant(role, 'dynamodb:GetItem', 'dynamodb:Query');
  kmsKey.grantEncryptDecrypt(role);
  // The reader is re-checked on every build: enabled, same sub, current groups.
  userPool.grant(role, 'cognito-idp:AdminGetUser', 'cognito-idp:AdminListGroupsForUser');
  // The 'utility' picker surface (repointable) and the memory embedder (in-Region, exact ARN).
  grantClaudeModels(role, 'invoke');
  grantEmbeddingModel(role, cdk.Stack.of(worker).region);
}

/**
 * A workspace's brief (8.00.00, 3h-S10): the dispatch walks the platform's listing for the active workspaces (one
 * Query a page of `WORKSPACES`, no other partition; lambda/shared/workspace_listing.py), and a build in a workspace
 * first reads its reader's `MEMBER#` row and the workspace's `META`, the resolver's projections only (never a
 * member's email; lambda/briefing/build.py `_member_role`). The brief's own rows are in voc-aggregates under
 * `WS#{ws}#BRIEF`, which the aggregates grant above already covers.
 */
function grantWorkspaceBriefReads(role: iam.Role, workspacesTable: dynamodb.ITable): void {
  grantWorkspaceMembershipReads(workspacesTable, role);
  role.addToPolicy(workspaceListingQueryStatement(workspacesTable, 'QueryWorkspaceListing'));
}

function createBriefingFunction(worker: Construct, props: BriefingWorkerProps, queue: sqs.Queue, topic: sns.Topic): lambda.Function {
  const { uniqueName, feedbackTable, aggregatesTable, memoryTable, agentsTable, projectsTable, radarTable, userPool } = props;
  const role = workerRole(worker, 'BriefingRole');
  grantBriefingReads(worker, props, role);
  // The dispatcher queues due subscribers; a build mails through the topic.
  queue.grantSendMessages(role);
  topic.grantPublish(role);
  // The dispatch queues nobody while the migration's freeze is set, or once the deployment moved (handler.py
  // `run_dispatch`, 7.581.00): the freeze row, its keys only, and the mark, its keys and `migrated_to`. Its run is
  // recorded first and ended after (handler.py `lambda_handler`, shared/scheduled_runs.py).
  grantMigrationFreezeRead(role, props.workspacesTable);
  grantMigrationMarkRead(role, props.workspacesTable);
  grantScheduledRunRecord(role, props.aggregatesTable, 'briefing_dispatch');
  grantWorkspaceBriefReads(role, props.workspacesTable);

  const fn = createWorkerFunction(worker, 'Briefing', {
    tree: 'briefing',
    functionName: uniqueName(BRIEFING_BASE_NAME),
    handler: 'briefing/handler.lambda_handler',
    role,
    layer: props.layer,
    timeout: BUILD_TIMEOUT,
    memorySize: 1769, // one vCPU 2026-10-23: single-threaded Python gains nothing above it (lib/sizing/policy.ts)
    serviceName: BRIEFING_BASE_NAME,
    environment: {
      FEEDBACK_TABLE: feedbackTable.tableName,
      AGGREGATES_TABLE: aggregatesTable.tableName,
      MEMORY_TABLE: memoryTable.tableName,
      AGENTS_TABLE: agentsTable.tableName,
      PROJECTS_TABLE: projectsTable.tableName,
      RADAR_TABLE: radarTable.tableName,
      USER_POOL_ID: userPool.userPoolId,
      BRIEFING_QUEUE_URL: queue.queueUrl,
      BRIEFING_TOPIC_ARN: topic.topicArn,
      WORKSPACES_TABLE: props.workspacesTable.tableName,
    },
  });
  fn.addEventSource(new lambdaEventSources.SqsEventSource(queue, {
    batchSize: 1,
    maxConcurrency: BRIEFING_MAX_CONCURRENCY,
    reportBatchItemFailures: true,
  }));
  scheduleWorker(worker, 'DispatchSchedule', fn, uniqueName('voc-briefing-dispatch'),
    events.Schedule.rate(cdk.Duration.minutes(15)));
  return fn;
}

/**
 * What the settings API (VocApiStack) needs to serve /settings/my-briefing: the
 * queue (Refresh), the topic (subscribe the caller's own email) and Cognito
 * AdminGetUser (read that email). Addressed by deterministic name — VocApiStack
 * deploys after VocProcessingStack — so no cross-stack export is added.
 */
export interface BriefingApiWiring {
  /** BRIEFING_QUEUE_URL, BRIEFING_TOPIC_ARN, USER_POOL_ID (shared/briefing_requests.py, briefing_subscription.py). */
  environment: Record<string, string>;
  /** Least privilege on exactly the queue, the topic and the user pool. */
  grant: (role: iam.IRole) => void;
}

export function briefingApiWiring(scope: Construct, uniqueName: (baseName: string) => string,
  kmsKey: kms.IKey, userPool: cognito.IUserPool): BriefingApiWiring {
  const stack = cdk.Stack.of(scope);
  const queue = sqs.Queue.fromQueueAttributes(scope, 'BriefingQueueRef', {
    queueArn: stack.formatArn({ service: 'sqs', resource: uniqueName(BRIEFING_BASE_NAME) }),
    keyArn: kmsKey.keyArn,
  });
  const topicArn = stack.formatArn({ service: 'sns', resource: uniqueName(BRIEFING_BASE_NAME) });
  return {
    environment: {
      BRIEFING_QUEUE_URL: queue.queueUrl,
      BRIEFING_TOPIC_ARN: topicArn,
      USER_POOL_ID: userPool.userPoolId,
    },
    grant: (role) => {
      queue.grantSendMessages(role);
      // Subscribe / Unsubscribe / GetSubscriptionAttributes: the caller's own email subscription; and
      // SetSubscriptionAttributes: its filter policy, the scopes that mail the person (lambda/shared/briefing_mail.py).
      role.addToPrincipalPolicy(new iam.PolicyStatement({
        actions: ['sns:Subscribe', 'sns:Unsubscribe', 'sns:GetSubscriptionAttributes', 'sns:SetSubscriptionAttributes'],
        resources: [topicArn],
      }));
      userPool.grant(role, 'cognito-idp:AdminGetUser');
    },
  };
}
