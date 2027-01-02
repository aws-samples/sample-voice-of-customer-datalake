/**
 * The feedback processor's and the aggregator's roles: one each, with only what its own handler calls
 * (owner decision, wave C: the processor and the aggregator get separate roles).
 *
 * Through 6.00 both functions ran as ONE `ProcessingLambdaRole`, so the aggregator (a DynamoDB-stream consumer that
 * only bumps counters) could call Bedrock, Comprehend and Translate, write raw/, consume the processing queue and
 * delete feedback items; the processor could do everything the aggregator does. The processor keeps the logical id
 * `ProcessingLambdaRole` (its role is not replaced); the aggregator gets `AggregatorLambdaRole`.
 *
 * Neither holds a delete on a customer-data table (lib/customer-data-deletes.test.ts). The idempotency table is
 * operational, not customer data: Powertools' persistence layer deletes the processor's IN_PROGRESS record when a
 * record fails, so the processor keeps DeleteItem there.
 */
import type * as dynamodb from 'aws-cdk-lib/aws-dynamodb';
import * as iam from 'aws-cdk-lib/aws-iam';
import type * as kms from 'aws-cdk-lib/aws-kms';
import type * as s3 from 'aws-cdk-lib/aws-s3';
import type * as sqs from 'aws-cdk-lib/aws-sqs';
import type { Construct } from 'constructs';
import { grantClaudeModels } from '../utils/claude-model-grant';
import { piiDetectionStatement } from '../utils/pii-redaction';
import { WORKSPACE_ID_PATTERN, WORKSPACE_RAW_LAYER_PREFIX, WORKSPACE_SILVER_HISTORY_PREFIX } from './core-buckets';
import { grantSilverHistoryPut } from '../utils/silver-history-grants';
import { grantExactReads, grantKeyScopedWrites, grantWrites } from '../utils/table-write-grants';
import { silverRewriteSendStatement } from './retention-rewrite-queue';
import { grantWorkspaceStatusRead } from '../utils/workspace-resolution-grants';

/** Comprehend `comprehendActions` and Translate's TranslateText (neither takes a resource ARN, so `*`). Shared by
 *  the processor and the category reprocess worker, which enrich the same way. */
export function grantTextAnalysis(role: iam.Role, comprehendActions: readonly string[]): void {
  role.addToPolicy(new iam.PolicyStatement({ sid: 'ComprehendAnalysis', actions: [...comprehendActions], resources: ['*'] }));
  role.addToPolicy(new iam.PolicyStatement({ sid: 'TranslateText', actions: ['translate:TranslateText'], resources: ['*'] }));
}

/** What the processor's drop count may touch (lambda/shared/workspace_deletes.py `count_dropped`: `ADD dropped` on
 * `WS#{ws}` / `WSDELETE_DROPS`, conditioned on `attribute_exists(pk)`): the key and `dropped`, nothing else. */
export const PROCESSOR_DROP_COUNT_ATTRIBUTES = ['dropped', 'pk', 'sk'];
/** The partitions it may update: one workspace's own control partition, exactly `WS#{one id}`. */
const PROCESSOR_DROP_COUNT_PARTITIONS = [`WS#${WORKSPACE_ID_PATTERN}`];

/** (8.00.00, G177) The registry of feedback stored unenriched on an outage's last receive
 * (lambda/shared/enrichment_pending.py): `ENRICH_PENDING`, and one workspace id's `WS#{ws}#ENRICH_PENDING`. */
export const ENRICH_PENDING_PARTITIONS = ['ENRICH_PENDING', `WS#${WORKSPACE_ID_PATTERN}#ENRICH_PENDING`] as const;

/** An UpdateItem on voc-workspaces under `conditions`, asking for nothing back (`dynamodb:ReturnValues` NONE). */
function grantWorkspacesUpdate(role: iam.IGrantable, workspacesTable: dynamodb.ITable,
  conditions: Record<string, Record<string, unknown>>): void {
  role.grantPrincipal.addToPrincipalPolicy(new iam.PolicyStatement({
    actions: ['dynamodb:UpdateItem'],
    resources: [workspacesTable.tableArn],
    conditions: { ...conditions, StringEqualsIfExists: { 'dynamodb:ReturnValues': 'NONE' } },
  }));
}

/** {@link grantWorkspacesUpdate} of `attributes` alone, on a workspace's control partition (`WS#{one id}`). */
function grantControlRowUpdate(role: iam.IGrantable, workspacesTable: dynamodb.ITable, attributes: string[]): void {
  grantWorkspacesUpdate(role, workspacesTable, {
    'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': PROCESSOR_DROP_COUNT_PARTITIONS },
    'ForAllValues:StringEquals': { 'dynamodb:Attributes': attributes },
  });
}

/** With the hard delete on (VocProcessingStack): the processor adds the messages it drops for a deleting workspace to
 * that workspace's drop counter, once per batch (lambda/processor/handler.py `DroppedPerWorkspace`): UpdateItem of
 * `dropped` alone, nothing returned (`dynamodb:ReturnValues` NONE), on `WS#{one id}` rows. IAM cannot pin the sort key,
 * so it reaches any row of a workspace's control partition (META, a member's row), only ever to add a `dropped`
 * number; the code writes `WSDELETE_DROPS` alone, and only while it exists. No access to the job rows (`WSDELETE`). */
export function grantProcessorDropCount(role: iam.IGrantable, workspacesTable: dynamodb.ITable): void {
  grantControlRowUpdate(role, workspacesTable, PROCESSOR_DROP_COUNT_ATTRIBUTES);
}

/** What a hold writes (lambda/shared/held_messages.py `HELD_ATTRIBUTES`, LOCKSTEP): the held row's key and its own
 * three attributes. */
export const PROCESSOR_HOLD_ATTRIBUTES = ['held_at', 'held_body', 'held_sent', 'pk', 'sk'];
/** The delete job rows' partition (shared/workspace_deletes.py `JOB_PARTITION`). */
const DELETE_JOB_PARTITION = 'WSDELETE';

/** (8.00.00, G107) With the hard delete on: the processor HOLDS a deleting workspace's message while its delete can
 * still be cancelled (lambda/shared/held_messages.py `hold_message`): one transaction of a ConditionCheckItem of the
 * delete's job row (`WSDELETE`: a check that reads and writes nothing, so no attribute is listed) and an UpdateItem of
 * the held row in the workspace's own control partition, `WS#{one id}`, of the held row's attributes alone (never a
 * Put: IAM cannot pin the sort key, so it reaches any row of a control partition, only ever to set those three; the
 * code writes `HELD#…` rows only, write-once). Pay per use: no fixed cost. */
export function grantProcessorHold(role: iam.IGrantable, workspacesTable: dynamodb.ITable): void {
  role.grantPrincipal.addToPrincipalPolicy(new iam.PolicyStatement({
    actions: ['dynamodb:ConditionCheckItem'],
    resources: [workspacesTable.tableArn],
    conditions: { 'ForAllValues:StringEquals': { 'dynamodb:LeadingKeys': [DELETE_JOB_PARTITION] } },
  }));
  grantControlRowUpdate(role, workspacesTable, PROCESSOR_HOLD_ATTRIBUTES);
}

export interface ProcessorRoleProps {
  readonly feedbackTable: dynamodb.ITable;
  readonly aggregatesTable: dynamodb.ITable;
  readonly idempotencyTable: dynamodb.ITable;
  readonly radarTable: dynamodb.ITable;
  /** voc-workspaces: a workspace message's `META` status only (`grantWorkspaceStatusRead`). */
  readonly workspacesTable: dynamodb.ITable;
  readonly processingQueue: sqs.IQueue;
  readonly kmsKey: kms.IKey;
  readonly rawDataBucket: s3.IBucket;
  /** (8.00.00) The Silver rewrite queue: a recheck that redacts more asks voc-retention, through it, to redact the
   *  pending window's Silver versions (retention-rewrite-queue.ts; the review's cdk-iam-06: never an invoke). */
  readonly silverRewriteQueue: sqs.IQueue;
}

/**
 * lambda/processor/handler.py: enrich one queued record and store it.
 *
 * - feedback: GetItem (the stored item, read before the enrichment and again before the put: handler.py `_processed`)
 *   and PutItem (conditional create) / UpdateItem (a newer copy, a CSV row update, a file's link): no delete, and
 *   (8.00.00, G148) no other read: no Query, no batch read, no Scan;
 * - aggregates: GetItem (settings, categories, dimensions, source profiles, the model check's row, an erasure's
 *   tombstone: shared/workspace_config.py get_config_item, shared/erased_items.py) and PutItem (validation /
 *   processing log rows); (G148) no other read;
 * - radar (another brand's reviews): the dedupe-marker read and one transaction of Put + counter Updates;
 * - idempotency: Powertools' record (Get / Put / Update / Delete);
 * - raw/: write-once Put of the inline raw_data fallback (lambda/shared/raw_fallback.py), no read, no delete;
 *   a workspace message's under ws/{ws}/raw/ (docs/multi-workspace.md);
 * - silver/: write-once Put of an item's kept version before an in-place refresh (shared/silver_provenance.py);
 *   a workspace item's under ws/{ws}/silver/;
 * - the processing queue (consume; since 8.00.00 also send: an item's owed name and address check, its own
 *   `pii_recheck` message), Bedrock (the 'enrichment' surface, any allowlisted model), Comprehend (since 8.00.00 also
 *   DetectPiiEntities: that check), Translate, KMS;
 * - voc-workspaces: GetItem of `WS#*` held to `pk`, `sk` and `status`, a workspace message's status check (a message
 *   of a workspace that is not active is dropped; lambda/shared/ws_repo.py `workspace_is_active`);
 * - (8.00.00) sqs:SendMessage on the Silver rewrite queue alone (`RequestPiiSilverRewrite`): a passing `pii_check`
 *   recheck that redacts more asks voc-retention, through it, to redact the Silver versions kept while the item was
 *   marked (lambda/shared/pii_silver_rewrite.py); the processor itself never changes a kept version, and (the review's
 *   cdk-iam-06) may not invoke voc-retention, which takes nothing but that mode from the queue.
 */
/** voc-feedback's index by feedback id (lib/stacks/core-stack.ts), the re-key lookup's one Query. */
const FEEDBACK_ID_INDEX = 'gsi4-by-feedback-id';

export function createProcessorRole(scope: Construct, props: ProcessorRoleProps): iam.Role {
  const role = new iam.Role(scope, 'ProcessingLambdaRole', {
    assumedBy: new iam.ServicePrincipal('lambda.amazonaws.com'),
  });
  // Enrichment defaults to Haiku but admins can repoint the 'enrichment' surface via the picker, so grant every
  // allowlisted model (issue #96).
  grantClaudeModels(role, 'stream');
  grantTextAnalysis(role, ['comprehend:DetectSentiment', 'comprehend:DetectKeyPhrases', 'comprehend:DetectDominantLanguage']);
  grantExactReads(props.feedbackTable, role, ['GetItem'], ['PutItem', 'UpdateItem']);
  // (8.00.00, G22/G23) Until a scope's feedback re-key is done, a record whose item is not at its new key looks the review
  // up by its id (lambda/shared/feedback_rekey.py `live_key`): a Query of gsi4-by-feedback-id alone, never the table.
  role.addToPrincipalPolicy(new iam.PolicyStatement({
    sid: 'FeedbackRekeyLookup',
    actions: ['dynamodb:Query'],
    resources: [`${props.feedbackTable.tableArn}/index/${FEEDBACK_ID_INDEX}`],
  }));
  grantExactReads(props.aggregatesTable, role, ['GetItem'], ['PutItem']);
  // The pending-enrichment registry's row, a PutItem on its partitions alone (8.00.00, G177). The table-wide PutItem
  // above (the processing log rows) covers it today; this one names it, so narrowing that grant keeps the registry.
  grantKeyScopedWrites(props.aggregatesTable, role, ['PutItem'], ENRICH_PENDING_PARTITIONS);
  props.idempotencyTable.grant(role, 'dynamodb:GetItem', 'dynamodb:PutItem', 'dynamodb:UpdateItem', 'dynamodb:DeleteItem');
  props.processingQueue.grantConsumeMessages(role);
  // (8.00.00, G121) A record whose name and address check Comprehend owed it: the processor reads it again
  // (DetectPiiEntities) and queues its recheck on its own queue, 15 minutes on (lambda/shared/pii_check.py).
  role.addToPolicy(piiDetectionStatement());
  props.processingQueue.grantSendMessages(role);
  props.kmsKey.grantEncryptDecrypt(role);
  props.radarTable.grant(role, 'dynamodb:GetItem', 'dynamodb:PutItem', 'dynamodb:UpdateItem');
  grantWorkspaceStatusRead(role, props.workspacesTable);
  // Write-once under raw/ (the bucket policy refuses a put without If-None-Match). Put only: no read, no delete.
  // And under one workspace's ws/{ws}/raw/: a workspace message's inline raw_data fallback (docs/multi-workspace.md).
  props.rawDataBucket.grantPut(role, 'raw/*');
  props.rawDataBucket.grantPut(role, `${WORKSPACE_RAW_LAYER_PREFIX}*`);
  // Write-once under silver/ too: the item as it was before a source refresh or a CSV correction
  // (lambda/shared/silver_provenance.py; the same If-None-Match bucket rule). Put only.
  grantSilverHistoryPut(props.rawDataBucket, role);
  // And a workspace item's under one workspace's ws/{ws}/silver/: s3:PutObject only, as grantSilverHistoryPut.
  role.addToPolicy(new iam.PolicyStatement({
    sid: 'KeepWorkspaceSilverVersions',
    actions: ['s3:PutObject'],
    resources: [props.rawDataBucket.arnForObjects(`${WORKSPACE_SILVER_HISTORY_PREFIX}*`)],
  }));
  role.addToPolicy(silverRewriteSendStatement(props.silverRewriteQueue));
  return role;
}

export interface AggregatorRoleProps {
  readonly aggregatesTable: dynamodb.ITable;
  readonly idempotencyTable: dynamodb.ITable;
  /** voc-workspaces: a workspace record's `META` status only (`grantWorkspaceStatusRead`). */
  readonly workspacesTable: dynamodb.ITable;
  readonly kmsKey: kms.IKey;
}

/**
 * lambda/aggregator/handler.py: the feedback table's stream → counters.
 *
 * - aggregates: GetItem (the earliest-date watermark, a counter: handler.py `_aggregates_view().get_item`) and
 *   UpdateItem (counters, plain or in a transaction; the data-version bump): no put, no delete, and (8.00.00, G148) no
 *   other read: no Query, no batch read, no ConditionCheckItem (its transactions hold Updates and the idempotency
 *   claim's Put), no Scan;
 * - idempotency: PutItem only, the per-record dedupe claim inside the counters' transaction (shared/idempotency.py);
 * - the stream read (DescribeStream / GetRecords / GetShardIterator / ListStreams, with kms:Decrypt) and the
 *   on-failure queue's SendMessage are granted by the event source and its destination, not here;
 * - voc-workspaces: GetItem of `WS#*` held to `pk`, `sk` and `status`, a workspace record's status check (a record of
 *   a workspace that is not active is skipped).
 *
 * No Bedrock, Comprehend, Translate, raw/ or processing-queue access, and no access to the feedback table's items.
 */
export function createAggregatorRole(scope: Construct, props: AggregatorRoleProps): iam.Role {
  const role = new iam.Role(scope, 'AggregatorLambdaRole', {
    assumedBy: new iam.ServicePrincipal('lambda.amazonaws.com'),
  });
  grantExactReads(props.aggregatesTable, role, ['GetItem'], ['UpdateItem']);
  grantWrites(props.idempotencyTable, role, ['PutItem']);
  grantWorkspaceStatusRead(role, props.workspacesTable);
  grantStaleDayRecord(role, props.workspacesTable);
  props.kmsKey.grantEncryptDecrypt(role);
  return role;
}

/** What the stale counter days' writers touch (lambda/shared/stale_counter_days.py, LOCKSTEP): the key and the days. */
export const STALE_DAY_ATTRIBUTES = ['pk', 'sk', 'stale_days'];

/** (8.00.00, G114) The aggregator records the day of each stream record it skips for a workspace that is not active
 * (lambda/shared/stale_counter_days.py `record_stale_days`): an UpdateItem ADD of `stale_days` alone, nothing returned,
 * in the delete rows' partition `WSDELETE` (IAM cannot pin the sort key: the code writes `{ws}#STALE` rows only, and a
 * job row it reached would only gain day strings). On every deployment (a cancel works whatever the hard delete flag);
 * pay per use, one write per new day per container. */
function grantStaleDayRecord(role: iam.IGrantable, workspacesTable: dynamodb.ITable): void {
  grantWorkspacesUpdate(role, workspacesTable, {
    'ForAllValues:StringEquals': { 'dynamodb:LeadingKeys': [DELETE_JOB_PARTITION], 'dynamodb:Attributes': STALE_DAY_ATTRIBUTES },
  });
}
