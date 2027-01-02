/**
 * The email inbox (docs/email-intake.md), VocIngestionStack, created ONLY with `-c inboundEmailDomain`:
 *
 *   sender -> MX -> SES receiving (spam/virus scan) -> S3 `inbound/`, then its receipt notification
 *     -> SNS `voc-email-intake` -> SQS `voc-email-intake` (+DLQ) -> `voc-email-intake` Lambda -> the processing queue
 *
 * - The inbound bucket is private, versioned, KMS-encrypted (the platform key) and access-logged
 *   (`createPrivateVersionedBucket`); `inbound/` (as SES wrote it) and `inbound-raw/` (the original
 *   of every accepted email) expire after INBOUND_RETENTION_DAYS.
 * - SES may write ONLY `inbound/*`, and only for THIS receipt rule (`aws:SourceAccount` +
 *   `aws:SourceArn`). Its KMS use goes through S3 for this bucket only (`kms:ViaService` +
 *   the `aws:s3:arn` encryption context).
 * - E3: the rule's S3 action publishes SES's receipt notification (the object's key and the
 *   envelope recipients, so a Bcc'd workspace address routes; lambda/email_intake/handler.py
 *   notified_emails) to the intake topic, which only this rule may publish to; the topic delivers
 *   it raw to the intake queue, which only this topic may send to. The S3 event it replaces named
 *   no envelope (its queue and key statements stay one release, for the cut-over). A delivery the
 *   topic cannot make goes to the intake DLQ, which is alarmed. SES's key use for the topic is held
 *   to this rule, the topic's to the queue and the DLQ (the `aws:sqs:arn` encryption context) and
 *   this topic. The key statements name the bucket, topic and queues by their deterministic names,
 *   so the platform key's policy (VocCoreStack) takes no reference to this stack.
 * - The rule joins an EXISTING rule set (`-c inboundEmailRuleSet`) or a new one of ours, which is
 *   never activated here (see lib/utils/inbound-email.ts).
 * - With a hosted zone CDK writes the MX record and the identity's DKIM CNAMEs; without one the
 *   records to add are stack outputs.
 */
import * as cdk from 'aws-cdk-lib';
import * as dynamodb from 'aws-cdk-lib/aws-dynamodb';
import * as iam from 'aws-cdk-lib/aws-iam';
import * as kms from 'aws-cdk-lib/aws-kms';
import * as lambda from 'aws-cdk-lib/aws-lambda';
import * as lambdaEvents from 'aws-cdk-lib/aws-lambda-event-sources';
import * as logs from 'aws-cdk-lib/aws-logs';
import { LOG_RETENTION } from '../utils/log-retention';
import * as route53 from 'aws-cdk-lib/aws-route53';
import * as s3 from 'aws-cdk-lib/aws-s3';
import * as ses from 'aws-cdk-lib/aws-ses';
import * as sns from 'aws-cdk-lib/aws-sns';
import * as sqs from 'aws-cdk-lib/aws-sqs';
import { acknowledgeNag, resourceFinding } from '../utils/nag-ack';
import { kmsQueueWithDlq } from './kms-queue-with-dlq';
import type { Construct, IDependable } from 'constructs';

import { WORKSPACE_ID_PATTERN, WORKSPACE_RAW_LAYER_PREFIX, createPrivateVersionedBucket } from './core-buckets';
import { dataProtectionOf } from '../utils/data-protection';
import type { InboundEmailConfig } from '../utils/inbound-email';
import { PY_LAMBDA_ASSET_EXCLUDES, WORKER_TREE_ASSET_EXCLUDES } from '../utils/lambda-asset-excludes';
import { pythonLambdaAsset } from '../utils/python-lambda-asset';
import { EMAIL_INTAKE_LAYER_DIR, dependencyLayer } from '../utils/dependency-layers';
import { grantClaudeModels } from '../utils/claude-model-grant';
import { PII_REDACTION_ENV, piiDetectionStatement } from '../utils/pii-redaction';
import { appVersion } from '../utils/connector-version';
import {
  grantMigrationFreezeRead, grantMigrationMarkRead, grantWorkspaceStatusRead,
} from '../utils/workspace-resolution-grants';
import { grantKeyScopedWrites } from '../utils/table-write-grants';

/** `inbound/` and `inbound-raw/` keep an email this many days (plan Q6, option a). */
export const INBOUND_RETENTION_DAYS = 90;
/** A deleted or overwritten version is gone after a day: the copies are already short-lived. */
const NONCURRENT_VERSION_DAYS = 1;
const INTAKE_TIMEOUT = cdk.Duration.minutes(5);
/**
 * Receives before the DLQ: a deferral (model budget spent) costs up to two per day, and M3's freeze (7.595.00) up
 * to five more with one spare (LOCKSTEP: lambda/email_intake/test/test_freeze_deferral.py).
 */
export const INTAKE_MAX_RECEIVE_COUNT = 9;
/** At most this many intake workers at once: bounds Bedrock/Comprehend spend under a mail burst. */
export const INTAKE_MAX_CONCURRENCY = 2;
const INTAKE_BATCH_SIZE = 5;
/** The prefix SES writes; the receipt rule's action, the bucket policy and the Lambda all key on it. */
const INBOUND_PREFIX = 'inbound/';
const INBOUND_RAW_PREFIX = 'inbound-raw/';
/** The email source's folder in the raw lake (its source id, `email_intake`, so a whole-source erasure sweeps it). */
const RAW_EMAIL_PREFIX = 'raw/email_intake/';
/** A workspace's watermark directory rows in voc-aggregates (E2, lambda/shared/ws_repo.py watermark_directory_key): its
 *  hard delete's way to its email dedupe rows. One workspace id (8.00.00, G16: `WS#*#` before, whose `*` crosses `#`),
 *  as voc-retention's (retention-email-senders.ts). */
export const WATERMARK_DIRECTORY_PARTITION = `WS#${WORKSPACE_ID_PATTERN}#WATERMARK_KEYS`;
/** A workspace's senders' own listing in voc-aggregates (8.00.00, G164; lambda/shared/ws_repo.py
 *  sender_directory_row_key): where a per-sender counter row is listed, apart from every other watermark. One
 *  workspace id, as the watermark directory's. */
export const SENDER_DIRECTORY_PARTITION = `WS#${WORKSPACE_ID_PATTERN}#EMAIL_SENDER_KEYS`;
/** A workspace's raw copy of its email (E2, shared/raw_copy.py RawTarget with a scope): ws/{ws}/raw/email_intake/, one
 *  workspace id segment (`ws_` and 26 `?`, core-buckets.ts WORKSPACE_ID_PATTERN; 8.00.00, G16: `ws/*` before, whose `*`
 *  crosses `/` and so reached any prefix ending in `/raw/email_intake/`), as every other workspace grant. */
export const WORKSPACE_RAW_EMAIL_PREFIX = `${WORKSPACE_RAW_LAYER_PREFIX}email_intake/`;
const HANDLER = 'email_intake/handler.lambda_handler';
/**
 * This bundle's own excludes, after the shared lists: re-include its tree (the shared list drops
 * /email_intake/ for every other bundle) and drop every other handler tree.
 */
export const EMAIL_INTAKE_OWN_EXCLUDES = [
  '!/email_intake/',
  '/aggregator/', '/api/', '/jobs/', '/processor/', '/product_doc_extractor/', '/research/',
];
/** The addresses the inbox answers (ALIASES in lambda/shared/email_intake_settings.py). */
const INBOX_ALIASES = ['feedback', 'ideas', 'bugs', 'reviews'] as const;
const MX_PRIORITY = 10;

/** SES's receiving endpoint for the stack's region (the MX target). */
function inboundSmtpHost(): string {
  return `inbound-smtp.${cdk.Aws.REGION}.amazonaws.com`;
}

interface EmailIntakeNames {
  readonly bucket: string;
  readonly queue: string;
  readonly dlq: string;
  readonly functionName: string;
  readonly logGroup: string;
  readonly rule: string;
  /** Used only when no existing rule set is given. */
  readonly ownRuleSet: string;
}

export interface EmailIntakeProps {
  readonly config: InboundEmailConfig;
  readonly names: EmailIntakeNames;
  readonly kmsKey: kms.Key;
  readonly accessLogsBucket: s3.IBucket;
  /** The raw lake: an email of a raw-permitted source is kept under raw/email_intake/ (lambda/email_intake/raw_keep.py). */
  readonly rawDataBucket: s3.IBucket;
  readonly watermarksTable: dynamodb.ITable;
  readonly aggregatesTable: dynamodb.ITable;
  /** voc-workspaces: a claiming workspace's META status (E2; the claim is in voc-aggregates), and the migration's
   *  freeze row and mark (7.586.00: the deployment's aliases are default's once moved). */
  readonly workspacesTable: dynamodb.ITable;
  readonly processingQueue: sqs.IQueue;
  readonly layer: lambda.ILayerVersion;
  readonly denyInsecureTransport: (queue: sqs.Queue) => void;
}

function inboundBucket(scope: Construct, props: EmailIntakeProps): s3.Bucket {
  const expire = cdk.Duration.days(INBOUND_RETENTION_DAYS);
  return createPrivateVersionedBucket(scope, 'InboundEmailBucket', {
    bucketName: props.names.bucket,
    // The originals here are the ONLY copy of a received email (a redact profile keeps no raw
    // archive), so -c protectData keeps them on stack deletion like the raw lake; they still
    // expire after INBOUND_RETENTION_DAYS by lifecycle.
    protection: dataProtectionOf(scope),
    kmsKey: props.kmsKey,
    accessLogsBucket: props.accessLogsBucket,
    accessLogPrefix: 'inbound-email-bucket/',
    lifecycleRules: [
      { id: 'inbound-expiry', prefix: INBOUND_PREFIX, expiration: expire },
      { id: 'inbound-raw-expiry', prefix: INBOUND_RAW_PREFIX, expiration: expire },
      {
        id: 'version-hygiene',
        noncurrentVersionExpiration: cdk.Duration.days(NONCURRENT_VERSION_DAYS),
        abortIncompleteMultipartUploadAfter: cdk.Duration.days(1),
      },
      { id: 'remove-expired-delete-markers', expiredObjectDeleteMarker: true },
    ],
  });
}

function intakeCode(): lambda.Code {
  // Staged from lambda/, pruned to email_intake/ and shared/. PY_LAMBDA_ASSET_EXCLUDES drops
  // /email_intake/ for every OTHER bundle; the negation re-includes it for this one.
  return pythonLambdaAsset('lambda', {
    exclude: [
      ...PY_LAMBDA_ASSET_EXCLUDES,
      ...WORKER_TREE_ASSET_EXCLUDES,
      ...EMAIL_INTAKE_OWN_EXCLUDES,
    ],
    copy: ['mkdir -p /asset-output', 'cp -r /asset-input/email_intake /asset-output/', 'cp -r /asset-input/shared /asset-output/'],
  });
}

function intakeRole(scope: Construct, props: EmailIntakeProps, bucket: s3.Bucket): iam.Role {
  const role = new iam.Role(scope, 'EmailIntakeRole', {
    assumedBy: new iam.ServicePrincipal('lambda.amazonaws.com'),
  });
  const inboxObjects = bucket.arnForObjects(`${INBOUND_PREFIX}*`);
  const rawInboxObjects = bucket.arnForObjects(`${INBOUND_RAW_PREFIX}*`);
  role.addToPolicy(new iam.PolicyStatement({
    actions: ['s3:GetObject', 's3:DeleteObject'], resources: [inboxObjects],
  }));
  role.addToPolicy(new iam.PolicyStatement({
    actions: ['s3:PutObject'], resources: [rawInboxObjects],
  }));
  props.kmsKey.grantEncryptDecrypt(role);
  // The raw-lake copy (write-once, only when the email source permits one): put under its own prefix only.
  props.rawDataBucket.grantPut(role, `${RAW_EMAIL_PREFIX}*`);
  // (E2) a workspace's email: its raw copy under its own ws/{ws}/raw/email_intake/ (write-once, by its own profile)
  props.rawDataBucket.grantPut(role, `${WORKSPACE_RAW_EMAIL_PREFIX}*`);
  // (E2) the claiming workspace's META status (the stack's status read, held to the key and status attributes):
  // nothing else of voc-workspaces. The claim itself (EMAIL_INBOX#{local}, lib/utils/inbox-claims.ts) is read with
  // the GetItem on voc-aggregates below.
  grantWorkspaceStatusRead(role, props.workspacesTable);
  // (7.586.00, the route split's slice C3) once M3's cut-over moved the deployment, its aliases' mail is default's:
  // the mark (its keys and migrated_to) and the freeze row (its keys) tell it, then default's META status above
  // (lambda/shared/workspace_routing.py route_marked).
  grantMigrationMarkRead(role, props.workspacesTable);
  grantMigrationFreezeRead(role, props.workspacesTable);
  // (E2) a workspace's dedupe row is listed first in its watermark directory (a PutItem held to that partition), and
  // (8.00.00) a sender's counter row in the senders' own listing
  grantKeyScopedWrites(props.aggregatesTable, role, ['PutItem'], [WATERMARK_DIRECTORY_PARTITION, SENDER_DIRECTORY_PARTITION]);
  props.watermarksTable.grant(role, 'dynamodb:GetItem', 'dynamodb:PutItem', 'dynamodb:UpdateItem');
  // Caps row, the day's counters, the source profiles and the model picker's settings.
  props.aggregatesTable.grant(role, 'dynamodb:GetItem', 'dynamodb:UpdateItem');
  props.processingQueue.grantSendMessages(role);
  grantClaudeModels(role, 'invoke');
  role.addToPolicy(piiDetectionStatement());
  acknowledgeNag(role, [
    {
      id: 'AwsSolutions-IAM5',
      reason: 'Object-level S3 actions are scoped to the inbox prefixes (inbound/*, inbound-raw/*) of the '
        + 'inbox bucket only',
      findings: [inboxObjects, rawInboxObjects].map(resourceFinding),
    },
  ]);
  return role;
}

function intakeFunction(scope: Construct, props: EmailIntakeProps, bucket: s3.Bucket, queue: sqs.Queue): lambda.Function {
  const fn = new lambda.Function(scope, 'EmailIntakeFunction', {
    functionName: props.names.functionName,
    runtime: lambda.Runtime.PYTHON_3_15,
    architecture: lambda.Architecture.ARM_64,
    handler: HANDLER,
    code: intakeCode(),
    role: intakeRole(scope, props, bucket),
    timeout: INTAKE_TIMEOUT,
    memorySize: 1024, // CPU: 87.0 % p95 at 512 MB, 2026-10-18 (OPTIONAL_FUNCTION_SIZES, lib/sizing/policy.ts)
    // lxml lives in its own layer: only this (opt-in) function parses with it.
    layers: [props.layer, dependencyLayer(scope, 'EmailIntakeDepsLayer', EMAIL_INTAKE_LAYER_DIR,
      'HTML parser for the inbound-email intake (ARM64/Graviton)')],
    environment: {
      WATERMARKS_TABLE: props.watermarksTable.tableName,
      AGGREGATES_TABLE: props.aggregatesTable.tableName,
      // (E2) a claiming workspace's status (lambda/email_intake/handler.py)
      WORKSPACES_TABLE: props.workspacesTable.tableName,
      INBOUND_BUCKET: bucket.bucketName,
      PROCESSING_QUEUE_URL: props.processingQueue.queueUrl,
      INTAKE_QUEUE_URL: queue.queueUrl,
      INBOUND_EMAIL_DOMAIN: props.config.domain,
      // The raw-lake copy and its connector-version (lambda/email_intake/raw_keep.py).
      RAW_DATA_BUCKET: props.rawDataBucket.bucketName,
      APP_VERSION: appVersion(),
      POWERTOOLS_SERVICE_NAME: 'voc-email-intake',
      LOG_LEVEL: 'INFO',
      ...PII_REDACTION_ENV,
    },
    logGroup: new logs.LogGroup(scope, 'EmailIntakeLogs', {
      logGroupName: props.names.logGroup,
      retention: LOG_RETENTION,
      removalPolicy: cdk.RemovalPolicy.DESTROY,
    }),
  });
  fn.addEventSource(new lambdaEvents.SqsEventSource(queue, {
    batchSize: INTAKE_BATCH_SIZE, reportBatchItemFailures: true, maxConcurrency: INTAKE_MAX_CONCURRENCY,
  }));
  return fn;
}

function ruleArn(config: InboundEmailConfig, names: EmailIntakeNames): string {
  const ruleSet = config.existingRuleSet ?? names.ownRuleSet;
  return `arn:${cdk.Aws.PARTITION}:ses:${cdk.Aws.REGION}:${cdk.Aws.ACCOUNT_ID}:receipt-rule-set/${ruleSet}:receipt-rule/${names.rule}`;
}

/** E3: the intake topic and its policy (the receipt rule waits for it). */
interface IntakeTopic {
  readonly topic: sns.Topic;
  readonly policy?: IDependable;
  readonly subscription: IDependable;
}

/** E3: the intake topic takes the intake queue's name (one deterministic name each kind, `voc-email-intake`). */
function topicArn(names: EmailIntakeNames): string {
  return `arn:${cdk.Aws.PARTITION}:sns:${cdk.Aws.REGION}:${cdk.Aws.ACCOUNT_ID}:${names.queue}`;
}

/**
 * The platform key may serve SES (through S3, for this bucket; and for its notification to this
 * topic) and SNS (through SQS, for this queue), each only when the call comes from this account and
 * from THIS receipt rule / THIS topic (`aws:SourceAccount` + `aws:SourceArn`, the confused-deputy guard).
 */
function keyStatements(props: EmailIntakeProps): void {
  const bucketArn = `arn:${cdk.Aws.PARTITION}:s3:::${props.names.bucket}`;
  const sourceAccount = { 'aws:SourceAccount': cdk.Aws.ACCOUNT_ID };
  props.kmsKey.addToResourcePolicy(new iam.PolicyStatement({
    sid: 'InboundEmailSesWritesThroughS3',
    principals: [new iam.ServicePrincipal('ses.amazonaws.com')],
    actions: ['kms:GenerateDataKey*', 'kms:Encrypt'],
    resources: ['*'],
    conditions: {
      StringEquals: { 'kms:ViaService': `s3.${cdk.Aws.REGION}.amazonaws.com`, ...sourceAccount },
      StringLike: { 'kms:EncryptionContext:aws:s3:arn': [bucketArn, `${bucketArn}/${INBOUND_PREFIX}*`] },
      ArnLike: { 'aws:SourceArn': ruleArn(props.config, props.names) },
    },
  }));
  // (E3) SES publishes the receipt notification to the KMS-encrypted intake topic
  props.kmsKey.addToResourcePolicy(new iam.PolicyStatement({
    sid: 'InboundEmailSesPublishesTheIntakeTopic',
    principals: [new iam.ServicePrincipal('ses.amazonaws.com')],
    actions: ['kms:GenerateDataKey*', 'kms:Decrypt'],
    resources: ['*'],
    conditions: { StringEquals: sourceAccount, ArnLike: { 'aws:SourceArn': ruleArn(props.config, props.names) } },
  }));
  // (E3, the cut-over: kept one release so the S3 event still queues until the rule names the topic; VocCoreStack
  // deploys first. Its queue statement is in cutOverStatement(). The release after 8.00.00 removes both:
  // 7.09.05, the published release, queues by S3 alone, so 8.00.00 is the one release that keeps both.)
  props.kmsKey.addToResourcePolicy(new iam.PolicyStatement({
    sid: 'InboundEmailS3NotifiesTheIntakeQueue',
    principals: [new iam.ServicePrincipal('s3.amazonaws.com')],
    actions: ['kms:GenerateDataKey*', 'kms:Decrypt'],
    resources: ['*'],
    conditions: {
      StringEquals: {
        'kms:EncryptionContext:aws:sqs:arn':
          `arn:${cdk.Aws.PARTITION}:sqs:${cdk.Aws.REGION}:${cdk.Aws.ACCOUNT_ID}:${props.names.queue}`,
        ...sourceAccount,
      },
      ArnLike: { 'aws:SourceArn': bucketArn },
    },
  }));
  props.kmsKey.addToResourcePolicy(new iam.PolicyStatement({
    sid: 'InboundEmailTopicDeliversToTheIntakeQueue',
    principals: [new iam.ServicePrincipal('sns.amazonaws.com')],
    actions: ['kms:GenerateDataKey*', 'kms:Decrypt'],
    resources: ['*'],
    conditions: {
      StringEquals: {
        'kms:EncryptionContext:aws:sqs:arn': [props.names.queue, props.names.dlq]
          .map((name) => `arn:${cdk.Aws.PARTITION}:sqs:${cdk.Aws.REGION}:${cdk.Aws.ACCOUNT_ID}:${name}`),
        ...sourceAccount,
      },
      ArnLike: { 'aws:SourceArn': topicArn(props.names) },
    },
  }));
}

/**
 * E3: the topic SES publishes each email's receipt notification to (only from THIS rule), delivered
 * raw to the intake queue (which only THIS topic may send to). A queue resource-policy statement and
 * a plain subscription, NOT SqsSubscription: on a KMS queue that would add the topic's ARN to the
 * platform key's policy in VocCoreStack, a cross-stack cycle; keyStatements() grants SNS the key.
 */
function intakeTopic(scope: Construct, props: EmailIntakeProps, queue: sqs.Queue, dlq: sqs.Queue): IntakeTopic {
  const topic = new sns.Topic(scope, 'EmailIntakeTopic', {
    topicName: props.names.queue, masterKey: props.kmsKey, enforceSSL: true,
  });
  // (the notification decides where an email goes: no one else in the account may publish one)
  topic.addToResourcePolicy(new iam.PolicyStatement({
    sid: 'OnlyThisRulePublishes',
    effect: iam.Effect.DENY,
    principals: [new iam.AnyPrincipal()],
    actions: ['sns:Publish'],
    resources: [topic.topicArn],
    conditions: { ArnNotLike: { 'aws:SourceArn': ruleArn(props.config, props.names) } },
  }));
  const { policyDependable } = topic.addToResourcePolicy(new iam.PolicyStatement({
    sid: 'SesPublishesReceiptNotifications',
    principals: [new iam.ServicePrincipal('ses.amazonaws.com')],
    actions: ['sns:Publish'],
    resources: [topic.topicArn],
    conditions: {
      StringEquals: { 'aws:SourceAccount': cdk.Aws.ACCOUNT_ID },
      ArnLike: { 'aws:SourceArn': ruleArn(props.config, props.names) },
    },
  }));
  queue.addToResourcePolicy(new iam.PolicyStatement({
    principals: [new iam.ServicePrincipal('sns.amazonaws.com')],
    actions: ['sqs:SendMessage'],
    resources: [queue.queueArn],
    conditions: { ArnEquals: { 'aws:SourceArn': topic.topicArn } },
  }));
  // (a delivery SNS cannot make, e.g. the queue's key refusing it, lands in the alarmed intake DLQ: never silent)
  const subscription = new sns.Subscription(scope, 'EmailIntakeSubscription', {
    topic, protocol: sns.SubscriptionProtocol.SQS, endpoint: queue.queueArn, rawMessageDelivery: true, deadLetterQueue: dlq,
  });
  return { topic, policy: policyDependable, subscription };
}

/**
 * E3, the cut-over (removed the release after 8.00.00; a 7.09.05 inbox upgrades to 8.00.00 directly): S3 may
 * still send its event to the queue, from this bucket only, while a deploy replaces the S3 notification with the
 * topic. CloudFormation deletes the notification only in its cleanup, after the rule names the topic, so no email
 * goes unqueued; one queued both ways is decided once (the second finds its object gone,
 * lambda/email_intake/handler.py).
 */
function cutOverStatement(queue: sqs.Queue, bucket: s3.Bucket): void {
  queue.addToResourcePolicy(new iam.PolicyStatement({
    principals: [new iam.ServicePrincipal('s3.amazonaws.com')],
    actions: ['sqs:SendMessage', 'sqs:GetQueueAttributes', 'sqs:GetQueueUrl'],
    resources: [queue.queueArn],
    conditions: { ArnLike: { 'aws:SourceArn': bucket.bucketArn }, StringEquals: { 'aws:SourceAccount': cdk.Aws.ACCOUNT_ID } },
  }));
}

function receiptRule(scope: Construct, props: EmailIntakeProps, bucket: s3.Bucket,
  notify: IntakeTopic): void {
  const { config, names } = props;
  const policy = bucket.addToResourcePolicy(new iam.PolicyStatement({
    sid: 'SesWritesInboundEmail',
    principals: [new iam.ServicePrincipal('ses.amazonaws.com')],
    actions: ['s3:PutObject'],
    resources: [bucket.arnForObjects(`${INBOUND_PREFIX}*`)],
    conditions: {
      StringEquals: { 'aws:SourceAccount': cdk.Aws.ACCOUNT_ID },
      ArnLike: { 'aws:SourceArn': ruleArn(config, names) },
    },
  }));
  const ruleSetName = config.existingRuleSet ?? names.ownRuleSet;
  const rule = new ses.CfnReceiptRule(scope, 'InboundEmailRule', {
    ruleSetName,
    rule: {
      name: names.rule,
      enabled: true,
      recipients: [config.domain],
      scanEnabled: true,
      // Public senders: TLS is accepted, never required.
      tlsPolicy: 'Optional',
      // (E3) the receipt notification, with the envelope recipients, goes to the intake topic
      actions: [{ s3Action: { bucketName: bucket.bucketName, objectKeyPrefix: INBOUND_PREFIX, topicArn: notify.topic.topicArn } }],
    },
  });
  // SES writes a setup object while the rule is created: the bucket policy must exist first.
  if (policy.policyDependable) rule.node.addDependency(policy.policyDependable);
  // (E3) and SES checks it may publish to the topic: the topic policy too; and it publishes only once the topic
  // delivers to the queue.
  if (notify.policy) rule.node.addDependency(notify.policy);
  rule.node.addDependency(notify.subscription);
  if (config.existingRuleSet === undefined) {
    const ruleSet = new ses.CfnReceiptRuleSet(scope, 'InboundEmailRuleSet', { ruleSetName });
    rule.addResourceDependency(ruleSet);
    new cdk.CfnOutput(scope, 'InboundEmailActivateRuleSet', {
      description: 'This rule set is NOT active. Only one rule set is active per region: activate it only if no other '
        + 'receiving rule set is needed, or rerun with -c inboundEmailRuleSet=<the active set>.',
      value: `aws ses set-active-receipt-rule-set --rule-set-name ${ruleSetName} --region ${cdk.Aws.REGION}`,
    });
  }
}

function dnsRecords(scope: Construct, config: InboundEmailConfig): void {
  const mx = `${MX_PRIORITY} ${inboundSmtpHost()}`;
  const zone = config.hostedZoneId === undefined || config.hostedZoneName === undefined
    ? undefined
    : route53.PublicHostedZone.fromPublicHostedZoneAttributes(scope, 'InboundEmailZone', {
      hostedZoneId: config.hostedZoneId, zoneName: config.hostedZoneName,
    });
  if (zone) {
    new route53.MxRecord(scope, 'InboundEmailMx', {
      zone, recordName: `${config.domain}.`,
      values: [{ priority: MX_PRIORITY, hostName: inboundSmtpHost() }],
    });
  } else {
    new cdk.CfnOutput(scope, 'InboundEmailMxRecord', { description: `Add this MX record for ${config.domain}`, value: mx });
  }
  if (!config.createIdentity) return;
  const identity = new ses.EmailIdentity(scope, 'InboundEmailIdentity', { identity: ses.Identity.domain(config.domain) });
  identity.dkimRecords.forEach((record, index) => {
    if (zone) {
      new route53.CnameRecord(scope, `InboundEmailDkim${index + 1}`, {
        zone, recordName: `${record.name}.`, domainName: record.value,
      });
      return;
    }
    new cdk.CfnOutput(scope, `InboundEmailDkimRecord${index + 1}`, {
      description: `Add this DKIM CNAME for ${config.domain}`, value: `${record.name} CNAME ${record.value}`,
    });
  });
}

/** Everything the inbox needs. Call it only when `inboundEmailConfig()` returned a config. */
export function createEmailIntake(scope: Construct, props: EmailIntakeProps): void {
  const bucket = inboundBucket(scope, props);
  const { queue, dlq } = kmsQueueWithDlq(scope, {
    ids: { queue: 'EmailIntakeQueue', dlq: 'EmailIntakeDLQ' },
    names: props.names,
    key: props.kmsKey,
    visibilityTimeout: cdk.Duration.seconds(INTAKE_TIMEOUT.toSeconds() * 6),
    retentionPeriod: cdk.Duration.days(14),
    maxReceiveCount: INTAKE_MAX_RECEIVE_COUNT,
    denyInsecureTransport: props.denyInsecureTransport,
  });
  keyStatements(props);
  const notify = intakeTopic(scope, props, queue, dlq);
  cutOverStatement(queue, bucket);
  intakeFunction(scope, props, bucket, queue);
  receiptRule(scope, props, bucket, notify);
  dnsRecords(scope, props.config);
  new cdk.CfnOutput(scope, 'InboundEmailAddresses', {
    value: INBOX_ALIASES.map((alias) => `${alias}@${props.config.domain}`).join(','),
  });
  new cdk.CfnOutput(scope, 'InboundEmailBucketName', { value: bucket.bucketName });
  new cdk.CfnOutput(scope, 'InboundEmailDlqUrl', { value: dlq.queueUrl });
}
