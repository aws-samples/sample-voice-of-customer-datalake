import * as cdk from 'aws-cdk-lib';
import * as dynamodb from 'aws-cdk-lib/aws-dynamodb';
import * as iam from 'aws-cdk-lib/aws-iam';
import * as kms from 'aws-cdk-lib/aws-kms';
import * as s3 from 'aws-cdk-lib/aws-s3';
import * as cloudfront from 'aws-cdk-lib/aws-cloudfront';
import * as cognito from 'aws-cdk-lib/aws-cognito';
import * as lambda from 'aws-cdk-lib/aws-lambda';
import * as logs from 'aws-cdk-lib/aws-logs';
import { LOG_RETENTION } from '../utils/log-retention';
import { Construct } from 'constructs';
import { grantClaudeModelsToFunction } from '../utils/claude-model-grant';
import { ALLOWED_MODEL_IDS, MAX_IMAGE_BYTES, MAX_IMAGE_DIMENSION_PX } from '../utils/model-allowlist';
import { acknowledgeNag, acknowledgeNagOnResource, resourceFinding } from '../utils/nag-ack';
import { cdkCustomResourceSuppressions, suppressAwsCustomResourceProvider } from '../utils/nag-suppressions';
import { VocStack, VocStackProps } from '../utils/voc-stack';
import { isDevDeployment } from '../utils/context';
import { createCoreAuth } from './core-auth';
import { createBoardAuth } from './core-board-auth';
import { selfContainedTriggerCode } from '../utils/self-contained-trigger';
import { createCoreRealtime, type CoreRealtime } from './core-realtime';
import { emailSenderOf } from '../utils/email-sender';
import { createCoreCdn, type CoreBuildContext } from './core-cdn';
import {
  CDN_SIGNING_KEY_PARAMETER_PATH, DESIGN_INTEGRATIONS_PARAMETER_PATH, deploymentParameterName,
} from '../utils/deployment-parameters';
import {
  WORKSPACE_ID_PATTERN, createCoreBuckets, engineeringCacheWriterRoleArn, createEngineeringWorkspaceBucket,
} from './core-buckets';
import { retainOnReplace } from '../utils/retain-on-replace';
import { dataProtectionOf, type DataProtection } from '../utils/data-protection';
import { grantProductDocExtractor, notifyProductDocExtractor } from './core-product-doc-extractor';
import { ALARM_NAME_PREFIX, ALARM_TOPIC_BASE_NAME, API_ASYNC_FAILURES_QUEUE_BASE_NAME, ENGINEERING_DLQ_BASE_NAME, INGEST_SCHEDULE_DLQ_BASE_NAME, createAlarmTopic, createApiAsyncFailureQueue } from './dlq-alarms';
import { allowEventBridgeToScheduleDlq } from './ingestion-schedule-dlq';
import { engineeringAgentsEnabled } from './engineering-broker';
import { engineeringKeptStores, keptEngineeringTable, keptEngineeringWorkspaceBucket } from './core-engineering-stores';
import { ENGINEERING_DLQ_KEY_SID } from './engineering-bus';
import { resetReviewRegistriesMarker } from './review-registries-marker';
import { seedRetentionDefaults } from './retention-defaults-seed';
import { seedPlansBackfillMark } from './plans-backfill-seed';
import { seedReviewIndexMark } from './review-index-seed';
import { seedSourcePolicyDefault } from './source-policy-default-seed';
import { requireMfaEnabled } from '../utils/require-mfa';

/**
 * What the product-doc extractor's bundle ships, relative to `lambda/` — and nothing else: its handler and the
 * standard-library-only shared modules it imports. No `shared/__init__.py`: the bundle holds two modules, not the
 * shared package, so `shared` is a namespace package there and nothing else of it is importable (the code
 * audits read a shipped `shared/__init__.py` as "the whole package ships"). lambda/product_doc_extractor/test/
 * test_bundle.py imports the handler with ONLY these files on sys.path to keep it that way.
 */
const PRODUCT_DOC_EXTRACTOR_FILES = [
  'product_doc_extractor/handler.py',
  'shared/dynamodb_errors.py',
  'shared/invocation_cost_line.py',
] as const;

/**
 * Days KMS waits before deleting the data key once the stack is deleted (KMS
 * allows 7-30). The maximum keeps DynamoDB's post-deletion PITR system backups
 * restorable for most of their 35 days and leaves time to cancel the deletion.
 */
const KMS_KEY_PENDING_WINDOW_DAYS = 30;
/** The stored company-logo types (shared/design_logo.py LOGO_EXTENSIONS): one exact read grant each. */
const COMPANY_LOGO_EXTENSIONS = ['png', 'jpg', 'webp'] as const;

/** VocCoreStack takes the common stack props (env, deploymentPrefix, description) and the opt-in WAF. */
export interface VocCoreStackProps extends VocStackProps {
  /** The SPA distribution's CLOUDFRONT web ACL (VocWebSearchStack): only with `-c enableWaf=true` / performanceTier. */
  frontendWebAclArn?: string;
  /** The projects' switch as bin/ decided it (`-c workspacesNative`, lib/utils/workspaces-native.ts): with it on,
   *  the stack's creation writes the platform's empty retention row (retention-defaults-seed.ts). */
  workspacesNative?: boolean;
}

interface EncryptedTableOptions {
  /** Defaults to the single-table `pk`/`sk` pair. */
  keys?: { partitionKey: dynamodb.Attribute; sortKey?: dynamodb.Attribute };
  timeToLiveAttribute?: string;
  stream?: dynamodb.StreamViewType;
}

/**
 * VocCoreStack - Consolidated foundational resources
 * 
 * Merges: VocStorageStack + VocAuthStack + VocFrontendInfraStack
 * 
 * Contains:
 * - DynamoDB tables (feedback, aggregates, watermarks, projects, jobs, conversations, idempotency, memory, agents)
 * - The deployment's SSM SecureStrings (8.00.00): the CloudFront URL-signing key pair and the design system's
 *   Figma/GitHub tokens (core-cdn-signing.ts; no Secrets Manager secret)
 * - KMS encryption key
 * - S3 buckets (raw data, access logs)
 * - CloudFront distributions (avatars CDN, frontend hosting)
 * - Cognito User Pool + Client
 */
export class VocCoreStack extends VocStack {
  // Storage exports
  public readonly feedbackTable: dynamodb.Table;
  public readonly aggregatesTable: dynamodb.Table;
  public readonly watermarksTable: dynamodb.Table;
  public readonly projectsTable: dynamodb.Table;
  public readonly jobsTable: dynamodb.Table;
  public readonly conversationsTable: dynamodb.Table;
  public readonly idempotencyTable: dynamodb.Table;
  /** voc-memory — company/personal memories, their audit events, session cursors, imports. */
  public readonly memoryTable: dynamodb.Table;
  /** voc-agents — autonomous agents, workflow definitions, runs, run events, crewmate transcripts. */
  public readonly agentsTable: dynamodb.Table;
  /** voc-engineering — the engineering agents' task boards and run conversations; with the engineering agents. */
  public readonly engineeringTable?: dynamodb.ITable;
  /**
   * voc-eng-workspace — the engineering runs' findings, gate records and reports (lambda/engineering/workspace/);
   * with the engineering agents (on by default).
   */
  public readonly engineeringWorkspaceBucket?: s3.IBucket;
  /** voc-radar — other brands' reviews, counters and releases, kept out of our numbers (docs/radar.md). */
  public readonly radarTable: dynamodb.Table;
  /** voc-participants — people, lists, project links, asks and their tokens (docs/participants.md). */
  public readonly participantsTable: dynamodb.Table;
  /** voc-feature-requests — the internal feature-request board: requests and their supporters. */
  public readonly featureRequestsTable: dynamodb.Table;
  /** voc-workspaces — the multi-workspace control plane: workspaces, members, invites, audit (docs/multi-workspace.md). */
  public readonly workspacesTable: dynamodb.Table;
  /**
   * Name of the SSM SecureString `/[<prefix>-]voc/design/integrations` — `{figma_token?, github_token?}`, written
   * and read only by the settings API (8.00.00: was the secret `voc/design-integrations`). A deterministic name, so
   * no export: the API stack grants the parameter's ARN itself (lib/utils/deployment-parameters.ts).
   */
  public readonly designIntegrationsParameterName: string;
  public readonly kmsKey: kms.Key;
  public readonly rawDataBucket: s3.Bucket;
  public readonly accessLogsBucket: s3.Bucket;
  public readonly avatarsCdnUrl: string;
  public readonly prototypesCdnUrl: string;

  // CloudFront URL-signing material for the private /avatars/* and
  // /prototypes/* paths. Consumed by the API stack, whose Lambdas mint signed
  // URLs for the browser (issue #229).
  //
  // The key pair is the SSM SecureString `/[<prefix>-]voc/cdn/signing-key` (8.00.00, G151), handed over by NAME:
  // a grant through a construct would add a KMS KEY-POLICY statement naming the grantee, and since the key lives
  // here while the roles live in the API stack, CloudFormation would reject the cycle. Consumers add exact
  // statements instead (lib/utils/deployment-parameters.ts grantDeploymentParameter: GetParameter on the one name,
  // the key's Decrypt through SSM for it alone).
  public readonly cdnSigningParameterName: string;
  public readonly cdnSigningKeyPairId: string;

  // Frontend infrastructure exports
  public readonly frontendDistribution: cloudfront.Distribution;
  public readonly websiteBucket: s3.Bucket;
  public readonly frontendDomainName: string;

  // Auth exports
  public readonly userPool: cognito.UserPool;
  public readonly userPoolClient: cognito.UserPoolClient;
  /** The board pool (feedback boards and review links) and its client, on every deployment (core-board-auth.ts). */
  public readonly boardUserPool: cognito.UserPool;
  public readonly boardUserPoolClient: cognito.UserPoolClient;
  /** Whether the board pool takes self sign-ups (`-c boardSelfSignUp`, core-board-auth.ts). */
  public readonly boardSelfSignUp: boolean;
  /** The app pool's hosted-UI domain prefix (`<prefix>.auth.<region>.amazoncognito.com`); MCP OAuth forwards to it. */
  public readonly userPoolDomainPrefix: string;
  /** The AppSync Events API's hosts and per-namespace publish policies (core-realtime.ts, docs/realtime.md). */
  public readonly realtime: CoreRealtime;
  /** How customer data is removed with the stacks (`-c protectData`). */
  public readonly dataProtection: DataProtection;
  /**
   * Read the uploaded company logo objects (`company-context/design/logo_<12 hex>.<ext>`): the document generator inlines the
   * logo into a prototype (lambda/shared/company_logo.py). A managed policy here, attached in VocApiStack, because
   * that role's inline policy is at its size gate (lib/stacks/api-stack-mcp.test.ts).
   */
  public readonly companyLogoReadPolicy: iam.ManagedPolicy;

  constructor(scope: Construct, id: string, props: VocCoreStackProps) {
    super(scope, id, props);
    this.dataProtection = dataProtectionOf(this);
    const data = this.dataProtection;

    // localhost origins only under `-c environment=dev`, like the API's CORS (DATA-10): a production bucket
    // answers no browser page on the operator's own machine.
    const corsAllowedOriginsBase = isDevDeployment(this.node)
      ? ['http://localhost:5173', 'http://localhost:3000'] : [];

    // ============================================
    // KMS KEY
    // ============================================
    this.kmsKey = new kms.Key(this, 'VocKmsKey', {
      alias: this.uniqueName('voc-datalake-key'),
      description: 'KMS key for VoC Data Lake encryption',
      enableKeyRotation: true,
      // Deleted with the stack, like the data it encrypts: deleting the stack
      // schedules the key's deletion. The pending window is the longest KMS
      // allows, so the system backup DynamoDB keeps of a PITR-enabled table
      // after it is deleted (35 days) stays restorable for most of its life,
      // and the deletion can still be cancelled (docs/deployment.md, teardown).
      // With -c protectData=true the key is kept instead (lib/utils/data-protection.ts).
      removalPolicy: data.removalPolicy,
      pendingWindow: cdk.Duration.days(KMS_KEY_PENDING_WINDOW_DAYS),
    });
    retainOnReplace(this.kmsKey);

    // ============================================
    // OPERATIONAL ALARM TOPIC (#247)
    // ============================================
    // The one topic every operational alarm notifies. No alarm and no
    // subscription is deployed: an admin turns alerting on and adds recipients
    // in Settings → Logs → Alerts, and the logs API addresses this topic by name
    // (lib/stacks/dlq-alarms.ts, lambda/shared/ops_alerts.py), so no stack holds it.
    createAlarmTopic(this, 'OpsAlarms', {
      topicName: this.uniqueName(ALARM_TOPIC_BASE_NAME),
      alarmNamePrefix: this.prefixed(ALARM_NAME_PREFIX),
      key: this.kmsKey,
    });
    // VocIngestionStack's schedule DLQ is encrypted with this key too; its EventBridge grant is added
    // HERE, built from the queue's fixed name, so the Ingestion stack never edits this key's policy.
    allowEventBridgeToScheduleDlq(this.kmsKey, this.uniqueName(INGEST_SCHEDULE_DLQ_BASE_NAME));
    // The engineering bus's dead-letter queue (VocProcessingStack) takes the inbox rule's undelivered events the same way.
    if (engineeringAgentsEnabled(this)) {
      allowEventBridgeToScheduleDlq(this.kmsKey, this.uniqueName(ENGINEERING_DLQ_BASE_NAME), ENGINEERING_DLQ_KEY_SID);
    }
    // VocApiStack's async-invoke failure queue (#253) lives HERE:
    // that stack is 3 resources under CloudFormation's 500 ceiling with every
    // plugin on. Its Lambdas address the queue by this name (api-stack.ts).
    const apiAsyncFailuresQueueName = this.uniqueName(API_ASYNC_FAILURES_QUEUE_BASE_NAME);
    createApiAsyncFailureQueue(this, 'ApiAsyncInvokeFailures', apiAsyncFailuresQueueName, this.kmsKey);

    // ============================================
    // S3 BUCKETS
    // ============================================
    const buckets = createCoreBuckets(this, {
      accessLogs: this.uniqueDnsName('voc-access-logs'),
      rawData: this.uniqueDnsName('voc-raw-data'),
      website: this.uniqueDnsName('voc-frontend'),
    }, this.kmsKey, corsAllowedOriginsBase, data, engineeringAgentsEnabled(this)
      // The checkout cache's writer (VocProcessingStack), by its fixed role name: no cross-stack reference.
      ? engineeringCacheWriterRoleArn(this, (baseName) => this.uniqueName(baseName))
      : undefined);
    this.accessLogsBucket = buckets.accessLogsBucket;
    this.rawDataBucket = buckets.rawDataBucket;
    this.websiteBucket = buckets.websiteBucket;
    if (engineeringAgentsEnabled(this)) {
      // (8.00.00) -c engineeringKeptStores: the bucket an earlier deployment kept, by its name (core-engineering-stores.ts)
      const name = this.uniqueDnsName('voc-eng-workspace');
      this.engineeringWorkspaceBucket = engineeringKeptStores(this)
        ? keptEngineeringWorkspaceBucket(this, name, this.kmsKey)
        : createEngineeringWorkspaceBucket(this, name, this.kmsKey, this.accessLogsBucket, data);
    }

    // ============================================
    // CLOUDFRONT DISTRIBUTIONS (core-cdn.ts)
    // ============================================
    const buildContext: CoreBuildContext = {
      stack: this,
      uniqueName: (baseName) => this.uniqueName(baseName),
      uniqueDnsName: (baseName) => this.uniqueDnsName(baseName),
      dataProtection: data,
    };
    const cdn = createCoreCdn(buildContext, {
      kmsKey: this.kmsKey, rawDataBucket: this.rawDataBucket, websiteBucket: this.websiteBucket,
      accessLogsBucket: this.accessLogsBucket, webAclArn: props.frontendWebAclArn,
      parameterNames: {
        cdnSigningKey: deploymentParameterName(this.prefixed(CDN_SIGNING_KEY_PARAMETER_PATH)),
        designIntegrations: deploymentParameterName(this.prefixed(DESIGN_INTEGRATIONS_PARAMETER_PATH)),
      },
    });
    this.frontendDistribution = cdn.frontendDistribution;
    this.frontendDomainName = cdn.frontendDomainName;
    this.cdnSigningParameterName = cdn.cdnSigningParameterName;
    this.cdnSigningKeyPairId = cdn.cdnSigningKeyPairId;
    this.designIntegrationsParameterName = cdn.designIntegrationsParameterName;
    this.avatarsCdnUrl = cdn.avatarsCdnUrl;
    this.prototypesCdnUrl = cdn.prototypesCdnUrl;


    // ============================================
    // DYNAMODB TABLES
    // ============================================

    // Feedback Table
    // Customer data: no TTL, so nothing is deleted while the platform runs;
    // deleted with the stack (back up first — docs/deployment.md, teardown).
    this.feedbackTable = this.createEncryptedTable('FeedbackTable', 'voc-feedback', {
      stream: dynamodb.StreamViewType.NEW_AND_OLD_IMAGES,
    });

    this.addKeyPairIndex(this.feedbackTable, { indexName: 'gsi1-by-date', keyPrefix: 'gsi1' });
    this.addKeyPairIndex(this.feedbackTable, { indexName: 'gsi2-by-category', keyPrefix: 'gsi2' });

    this.feedbackTable.addGlobalSecondaryIndex({
      indexName: 'gsi3-by-urgency',
      partitionKey: { name: 'gsi3pk', type: dynamodb.AttributeType.STRING },
      sortKey: { name: 'gsi3sk', type: dynamodb.AttributeType.STRING },
      projectionType: dynamodb.ProjectionType.INCLUDE,
      nonKeyAttributes: ['feedback_id', 'source_platform', 'problem_summary', 'direct_customer_quote', 'source_url'],
    });

    // By feedback id. Keyed on `gsi4pk` (`FEEDBACK#{id}`, a workspace's `WS#{ws}#FEEDBACK#{id}`:
    // lambda/shared/feedback_partitions.py), not on the raw `feedback_id`, which is the same in every
    // workspace (docs/multi-workspace.md). Changing a GSI's key is a delete and a create: an existing
    // deployment cannot take this in one update (docs/multi-workspace.md, "Upgrading").
    this.feedbackTable.addGlobalSecondaryIndex({
      indexName: 'gsi4-by-feedback-id',
      partitionKey: { name: 'gsi4pk', type: dynamodb.AttributeType.STRING },
      projectionType: dynamodb.ProjectionType.ALL,
    });

    // Channel-filtered reads (lambda/shared/channel_index.py): one key range per channel,
    // newest first, so a small channel in a big import is read without reading the day.
    // Keyed on `gsi5pk` (`CHANNEL#{channel}`, a workspace's `WS#{ws}#CHANNEL#{channel}`), not on
    // the raw `source_channel`, so `source_channel` is projected now that it is no index key.
    // Slim projection: CHANNEL_INDEX_FIELDS (pinned by lambda/shared/test/test_channel_index.py).
    this.feedbackTable.addGlobalSecondaryIndex({
      indexName: 'gsi5-by-channel',
      partitionKey: { name: 'gsi5pk', type: dynamodb.AttributeType.STRING },
      sortKey: { name: 'gsi1sk', type: dynamodb.AttributeType.STRING },
      projectionType: dynamodb.ProjectionType.INCLUDE,
      nonKeyAttributes: [
        'feedback_id', 'source_platform', 'category', 'subcategory', 'sentiment_label', 'sentiment_score',
        'date', 'source_created_at', 'urgency', 'persona_type', 'problem_summary', 'dimensions', 'tags',
        'rating', 'issue_attributes', 'source_channel',
      ],
    });

    // By review date (8.00.00): one partition per day the customer WROTE the review, `gsi6pk` (`RDATE#{day}`, a
    // workspace's `WS#{ws}#RDATE#{day}`) and `gsi6sk` (`{source_created_at}#{id}`), written by the processor and moved
    // by a CSV correction (lambda/shared/review_date_index.py). Keys only: a review-date reader takes the window's keys
    // here and reads the rows it needs from the table, so the index stores no copy of the reviews. Items stored before
    // it get the keys from scripts/retention/backfill_review_dates.py, and the readers use it only once a scope's mark
    // says the backfill is done. An existing table takes this index in its own deploy (one index change per table
    // update: docs/multi-workspace.md, "Upgrading").
    this.addKeyPairIndex(this.feedbackTable, { indexName: 'gsi6-by-review-date', keyPrefix: 'gsi6', keysOnly: true });

    // Aggregates Table
    // TTL stays enabled for operational rows (processor logs, voting sessions);
    // METRIC# rows are no longer stamped. Deleted with the stack.
    this.aggregatesTable = this.createEncryptedTable('AggregatesTable', 'voc-aggregates', {
      timeToLiveAttribute: 'ttl',
    });

    this.aggregatesTable.addGlobalSecondaryIndex({
      indexName: 'gsi1-by-metric-type',
      partitionKey: { name: 'metric_type', type: dynamodb.AttributeType.STRING },
      sortKey: { name: 'pk', type: dynamodb.AttributeType.STRING },
      projectionType: dynamodb.ProjectionType.ALL,
    });
    // (7.616.00, P3-3) A workspace's every counter row, sparse and keys only: the aggregator sets `ws_counter`
    // (`WS#{ws}#COUNTERS`) on each workspace counter it writes, so the index is written once per new row, never on
    // an increment, and the workspace's delete lists its counters whatever their items (lambda/shared/metric_keys.py).
    this.aggregatesTable.addGlobalSecondaryIndex({
      indexName: 'gsi2-by-workspace-counter',
      partitionKey: { name: 'ws_counter', type: dynamodb.AttributeType.STRING },
      sortKey: { name: 'pk', type: dynamodb.AttributeType.STRING },
      projectionType: dynamodb.ProjectionType.KEYS_ONLY,
    });

    // Watermarks Table
    this.watermarksTable = this.createEncryptedTable('WatermarksTable', 'voc-watermarks', {
      keys: { partitionKey: { name: 'source', type: dynamodb.AttributeType.STRING } },
      // The email inbox's thread / dedupe rows expire (lambda/email_intake/state.py).
      timeToLiveAttribute: 'ttl',
    });

    // Projects Table
    // With `-c enableProjectsTtl=true` (the owner's go, after scripts/projects/scan_projects_ttl.py on the live table:
    // CHANGELOG 7.552.00's Upgrade notes) expired rows go on their `ttl`: a review link 30 days past its expiry and
    // its routing row, a reviewer's daily rate row, a verification fixture's rows (lambda/shared/document_share.py,
    // ws_repo.py, api/verification_fixture_provider.py). Rows kept on purpose (registries, pointers, projects, audit)
    // carry none. Read once, only `true`/'true' (CLI context arrives as a string): anything else is off, today's table.
    const projectsTtlContext: unknown = this.node.tryGetContext('enableProjectsTtl');
    const projectsTtl = projectsTtlContext === true || projectsTtlContext === 'true';
    this.projectsTable = this.createEncryptedTable('ProjectsTable', 'voc-projects',
      projectsTtl ? { timeToLiveAttribute: 'ttl' } : {});
    this.addKeyPairIndex(this.projectsTable, { indexName: 'gsi1-by-type', keyPrefix: 'gsi1' });

    // Jobs Table
    this.jobsTable = this.createEncryptedTable('JobsTable', 'voc-jobs', {
      timeToLiveAttribute: 'ttl',
    });
    this.addKeyPairIndex(this.jobsTable, { indexName: 'gsi1-by-status', keyPrefix: 'gsi1' });

    // Conversations Table
    this.conversationsTable = this.createEncryptedTable('ConversationsTable', 'voc-conversations', {
      timeToLiveAttribute: 'ttl',
    });
    // The memory scanner's 15-minute read (lambda/memory/scanner/handler.py): assistant sessions
    // by last update, a key range instead of a Scan of the whole table (TENETS.md tenet 7). Keyed
    // on `kind` + `updated_at`, which both writers (chat_handler.py and the stream's session
    // recorder) already store, so DynamoDB backfills it from the existing items when it is added:
    // no migration, no new attribute. Items without `kind` (legacy chat saves, RUNCANCEL# markers)
    // stay off it. On-demand like the table: no fixed cost.
    this.conversationsTable.addGlobalSecondaryIndex({
      indexName: 'gsi1-by-kind-updated-at',
      partitionKey: { name: 'kind', type: dynamodb.AttributeType.STRING },
      sortKey: { name: 'updated_at', type: dynamodb.AttributeType.STRING },
      projectionType: dynamodb.ProjectionType.INCLUDE,
      nonKeyAttributes: ['message_count'],
    });

    // Memory Table — docs/memory.md. Memories are curated company knowledge
    // (forget = tombstone + archive, never a delete while the platform runs);
    // the table is deleted with the stack.
    //   MEM#company | MEM#user#{sub} / MEM#{id}        memory item
    //   MEMEVT#{id} / {iso}#{n}                         audit event
    //   MEMCURSOR / SESSION#{session_id}                extraction cursor
    //   MEMIMPORT / {import_id}                         page import record
    // gsi1: gsi1pk = MEMSTATUS#{scope}#{status}, gsi1sk = rank key.
    this.memoryTable = this.createEncryptedTable('MemoryTable', 'voc-memory');
    this.addKeyPairIndex(this.memoryTable, { indexName: 'gsi1-by-memory-status', keyPrefix: 'gsi1' });

    // Agents Table — docs/autonomous-agents.md. Agents, versioned workflow
    // definitions and the run journal are the audit trail of what an agent did
    // to which project: never deleted while the platform runs, deleted with
    // the stack.
    //   AGENT#{id} / META                 agent        (gsi1pk AGENTS, gsi1sk name)
    //   WORKFLOW#{id} / REV#{n:06d}|CURRENT  definition (gsi1pk WORKFLOWS)
    //   AGENT#{id} / RUN#{run_id}         run          (gsi1pk RUNS_ACTIVE while running)
    //   RUN#{run_id} / EVT#{seq:08d}      run event
    //   RUN#{run_id} / MATE#{role}#{seq:06d}  crewmate transcript
    // TTL (`ttl`, 7.45.00): only the GitHub App flow's single-use setup states set it
    // (CONNECTIONS#<scope>#SETUP / STATE#…, the scope `default` or a workspace's id, lambda/engineering/connectors/github_apps.py: a day after they are
    // minted); no other row of the table carries the attribute, so nothing else ever expires.
    this.agentsTable = this.createEncryptedTable('AgentsTable', 'voc-agents', { timeToLiveAttribute: 'ttl' });
    this.addKeyPairIndex(this.agentsTable, { indexName: 'gsi1-by-agents-listing', keyPrefix: 'gsi1' });

    // Engineering Table — docs/autonomous-engineering.md, with the engineering agents. A run's board and its
    // conversation (append-only, D1): the record of what each agent was given and said, kept like voc-agents.
    // Layout: lambda/engineering/board/store.py, lambda/engineering/conversation/store.py.
    //   WS#{ws}#RUN#{run} / META             the run's caps and counters (task count, message sequence)
    //   WS#{ws}#RUN#{run} / TASK#{id}        a task on the board         SPEC#{hash}  its dedupe marker
    //   WS#{ws}#RUN#{run} / MSG#{seq:08d}    a conversation message      EVT#{id}     its event's marker
    //   WS#{ws}#RUN#{run} / TASKLOG#{task}#{at}#{state}  a task's move (its history)
    //   WS#{ws}#RUN#{run} / AGENT#{agent}    an agent's metering         REPORT#{level}#{subject}  a report's versions
    //   WS#{ws}#REPO#{connection} / KPACK#{package}[#{version:06d}]  a knowledge pack's counter and versions
    //   WS#{ws}#REPO#{connection} / KPACKLOG#{package}#{version:06d}#approved  who approved a version, and when
    //                                        (lambda/engineering/knowledge/store.py)
    if (engineeringAgentsEnabled(this)) {
      // (8.00.00) -c engineeringKeptStores: the table an earlier deployment kept, by its name
      this.engineeringTable = engineeringKeptStores(this)
        ? keptEngineeringTable(this, this.uniqueName('voc-engineering'), this.kmsKey)
        : this.createEncryptedTable('EngineeringTable', 'voc-engineering');
    }

    // Radar Table — docs/radar.md. Reviews of OTHER brands (Radar sources), their
    // counters, release records and the scan state; no index. Never read by our
    // dashboards, metrics, agents or MCP. Layout: lambda/shared/radar_store.py.
    this.radarTable = this.createEncryptedTable('RadarTable', 'voc-radar');

    // Participants Table — people the team emails for feedback, their lists, project links,
    // asks (one email campaign) with their recipients, and the hashed response/unsubscribe
    // tokens. Layout: lambda/shared/participants_store.py. TTL only on the daily send counter.
    //   PERSON#{id} / META | LIST#{list_id}      person (gsi1pk PEOPLE) + membership mirror
    //   LIST#{id} / META | MEMBER#{person_id}     list (gsi1pk LISTS) + members
    //   ASK#{id} / META | RCPT#{person_id}        ask (gsi1pk ASKS) + recipients
    this.participantsTable = this.createEncryptedTable('ParticipantsTable', 'voc-participants', {
      timeToLiveAttribute: 'ttl',
    });
    this.addKeyPairIndex(this.participantsTable, { indexName: 'gsi1', keyPrefix: 'gsi1' });

    // Feature Requests Table — feedback boards (BOARD#{id} / META, SLUG#{slug} / BOARD), their
    // requests FR#{id} / META (gsi1pk FRS) + SUP#{id} supporters, and the `anyone` boards' daily
    // rate-limit counters RATE#… — the only items with `ttl` (lambda/shared/feature_boards_limits.py).
    // Adding TTL (5.36.00) is an in-place update of the same table: same id, name and keys.
    this.featureRequestsTable = this.createEncryptedTable('FeatureRequestsTable', 'voc-feature-requests', {
      timeToLiveAttribute: 'ttl',
    });
    this.addKeyPairIndex(this.featureRequestsTable, { indexName: 'gsi1', keyPrefix: 'gsi1' });

    // Workspaces Table — the multi-workspace control plane (docs/multi-workspace.md), here and not in a
    // stack of its own because the sample keeps to five stacks (docs/deployment.md#cdk-stacks). No index:
    //   WS#{ws} / META | MEMBER#{sub} | INVITE#{id}   workspace, members, invites
    //   USER#{sub} / WS#{ws}                         "my workspaces", same transaction
    //   SLUG#{slug} / META                           slug -> workspace, conditional put
    //   AUDIT#WS#{ws} / {iso}#{random}               audit, under the audit-row guard (lib/utils/audit-row-guard.ts)
    //   WS#{ws} / NOTICE#{sub}                       the member notice's 24 h guard (lambda/shared/member_notice.py)
    // TTL is meant for invites and, the one exception (7.92.00; for the owner to agree), the notice guard, which
    // holds only sent_at and ttl (lambda/shared/test/test_platform_workspaces.py pins both). Read by the workspaces API
    // (VocApiStack, lib/stacks/api-workspaces-lambda.ts).
    this.workspacesTable = this.createEncryptedTable('WorkspacesTable', 'voc-workspaces', {
      timeToLiveAttribute: 'ttl',
    });
    // (8.00.00, W7b) The platform's listing of workspaces by id (`WORKSPACES` rows carry `workspace_id`; the listing's
    // own sort key is the name, which a rename moves): voc-retention's walk of every workspace pages it by id, so a
    // rename never moves a workspace across its cursor (lambda/jobs/retention/workspaces.py). Sparse (only rows with
    // a `workspace_id`), keys and `created_at` only, on demand: no fixed cost.
    this.workspacesTable.addGlobalSecondaryIndex({
      indexName: 'gsi1-listing-by-id',
      partitionKey: { name: 'pk', type: dynamodb.AttributeType.STRING },
      sortKey: { name: 'workspace_id', type: dynamodb.AttributeType.STRING },
      projectionType: dynamodb.ProjectionType.INCLUDE,
      nonKeyAttributes: ['created_at'],
    });

    // Idempotency Table
    this.idempotencyTable = new dynamodb.Table(this, 'IdempotencyTable', {
      tableName: this.uniqueName('voc-idempotency'),
      partitionKey: { name: 'id', type: dynamodb.AttributeType.STRING },
      billingMode: dynamodb.BillingMode.PAY_PER_REQUEST,
      encryption: dynamodb.TableEncryption.CUSTOMER_MANAGED,
      encryptionKey: this.kmsKey,
      removalPolicy: cdk.RemovalPolicy.DESTROY,
      timeToLiveAttribute: 'expiration',
      // (7.604.00, the owner's (d) (3), 12-15 18:21) No point-in-time recovery: a one-hour Powertools cache that is
      // never restored, whose 35-day backups would keep what an erasure removed (TENETS.md D5). Turning it off ends its
      // restore window at once; nothing in the table is deleted.
      pointInTimeRecoverySpecification: { pointInTimeRecoveryEnabled: false },
    });
    acknowledgeNagOnResource(this.idempotencyTable, [{
      id: 'AwsSolutions-DDB3',
      reason: 'A one-hour Powertools idempotency cache, never restored; its backups would keep erased data (D5)',
    }]);



    // ============================================
    // PRODUCT DOC EXTRACTOR (S3-triggered)
    // ============================================
    // Turns an uploaded product document (image or .md/.txt) into the plain text
    // that build_product_context_block injects into PRD/PR-FAQ/prototype prompts,
    // and moves the DynamoDB record out of `pending` into `ready` or `failed`.
    //
    // WHY IT LIVES IN CORE-STACK RATHER THAN PROCESSING: CDK parents the
    // notification resource under the BUCKET's construct scope, so calling
    // rawDataBucket.addEventNotification() from the processing stack would put a
    // Custom::S3BucketNotifications in VocCoreStack that references a
    // VocProcessingStack Lambda — while processing already depends on core.
    // CloudFormation rejects that cycle. Keeping the function beside the bucket
    // it is triggered by is the only placement that has no cycle.
    //
    // The `documents` surface default from SURFACE_DEFAULTS in
    // lambda/shared/model_config.py. Declared here rather than imported because
    // the model-allowlist module carries the allowlist, not the per-surface
    // defaults; lambda/product_doc_extractor/test/test_default_model_lockstep.py
    // reads this line as source text and fails if the two ever disagree.
    const documentsSurfaceDefaultModelId = 'global.anthropic.claude-sonnet-5-5';

    const productDocExtractor = new lambda.Function(this, 'ProductDocExtractorLambda', {
      functionName: this.uniqueName('voc-product-doc-extractor'),
      runtime: lambda.Runtime.PYTHON_3_15,
      architecture: lambda.Architecture.ARM_64,
      // Path-style (the runtime turns `/` into `.`): `product_doc_extractor.handler` beside `shared/`.
      handler: 'product_doc_extractor/handler.lambda_handler',
      // Self-contained, like the Cognito triggers: the handler and the stdlib-only shared modules it
      // imports, and no layer (stdlib + the runtime's boto3; see the handler's module docstring).
      code: selfContainedTriggerCode(PRODUCT_DOC_EXTRACTOR_FILES),
      // Must stay well under product_context.py's EXTRACTION_STALL_SECONDS (300),
      // which fails a record that never got extracted: a healthy extraction has
      // to finish inside that window or the API marks it failed on read.
      timeout: cdk.Duration.seconds(120),
      // A Bedrock image description holds one image (<= 3.75MB) plus the reply in
      // memory; 512MB also buys proportionally more CPU for the wait-heavy call.
      memorySize: 512,
      description: 'Extracts text from uploaded project product documents (images via Bedrock)',
      environment: {
        RAW_DATA_BUCKET: this.rawDataBucket.bucketName,
        PROJECTS_TABLE: this.projectsTable.tableName,
        // Read-only: the model picker's per-surface overrides live here.
        AGGREGATES_TABLE: this.aggregatesTable.tableName,
        // A workspace's `META` status, read before a workspace upload is written (3f), and the migration's freeze row
        // and the cut-over's mark, read before a deployment upload is (7.585.00: refused once the deployment moved).
        WORKSPACES_TABLE: this.workspacesTable.tableName,
        // Rendered from the one allowlist in lib/utils/model-allowlist.ts, so the
        // handler validates configured models against the same list the IAM
        // grants below are built from — no second copy to rot.
        MODEL_ALLOWLIST: JSON.stringify(ALLOWED_MODEL_IDS),
        DEFAULT_MODEL_ID: documentsSurfaceDefaultModelId,
        MAX_IMAGE_BYTES: String(MAX_IMAGE_BYTES),
        MAX_IMAGE_DIMENSION_PX: String(MAX_IMAGE_DIMENSION_PX),
        // The handler emits structured JSON from a stdlib Formatter (it cannot
        // import powertools — see its module docstring), so these are NOT the
        // POWERTOOLS_* names used by every other function here: a
        // POWERTOOLS_SERVICE_NAME on a function with no powertools would promise
        // a library that is absent. The emitted FIELD is still `service`, so an
        // operator's CloudWatch query is unchanged across functions.
        //
        // A LITERAL, not `uniqueName()`: this is a log label, not a physical
        // resource name, so it must not carry the account/region suffix — every
        // POWERTOOLS_SERVICE_NAME in this app is a bare literal for the same
        // reason. Namespacing it also made the value a CloudFormation token,
        // which is not a string a runtime field can be compared against.
        SERVICE_NAME: 'voc-product-doc-extractor',
        // Hardcoded, matching every other function in this app: LOG_LEVEL is a
        // literal 'INFO' at all 24 definitions across the four stacks, so there is
        // no context key or stack parameter to follow here. Raising verbosity
        // during a diagnosis is an environment-variable change on the deployed
        // function — the handler reads LOG_LEVEL at import (see _log_level), so it
        // needs no stack edit and no code change.
        LOG_LEVEL: 'INFO',
      },
      logGroup: new logs.LogGroup(this, 'ProductDocExtractorLambdaLogs', {
        retention: LOG_RETENTION,
        removalPolicy: cdk.RemovalPolicy.DESTROY,
      }),
    });

    // Its grants by key and its notification rules (the deployment's `projects/`, a workspace's `ws/` by upload
    // extension): lib/stacks/core-product-doc-extractor.ts.
    const productDocKeys = grantProductDocExtractor(productDocExtractor, {
      rawDataBucket: this.rawDataBucket, projectsTable: this.projectsTable,
      workspacesTable: this.workspacesTable, aggregatesTable: this.aggregatesTable,
    });
    this.kmsKey.grantEncryptDecrypt(productDocExtractor);
    // Claude only: a stdlib Lambda whose own resolver reads the Claude allowlist alone (MODEL_ALLOWLIST), never the
    // -c customModels registry.
    grantClaudeModelsToFunction(productDocExtractor, 'invoke', { customModels: false });
    notifyProductDocExtractor(this.rawDataBucket, productDocExtractor);

    // bin/voc-datalake.ts gives this stack no stack-wide acknowledgement, so
    // everything the grants above generate is acknowledged HERE: prefix-scoped
    // S3 object ARNs (the grant wildcards are rewritten to exact actions by lib/utils/exact-grants.ts;
    // the Claude grant names every model ARN exactly: lib/utils/claude-model-grant.ts).
    acknowledgeNag(productDocExtractor, [
      {
        id: 'AwsSolutions-IAM5',
        reason: 'Object-level S3 access is already narrowed to the two product-doc prefixes, the deployment\'s and one workspace\'s (each `?` one character of the workspace id); the trailing wildcard is the object name, and the middle wildcard is the runtime project id.',
        findings: productDocKeys
          .map((keys) => resourceFinding(this.rawDataBucket.arnForObjects(keys))),
      },
    ]);
    // addEventNotification synthesizes a CDK-managed custom-resource Lambda that
    // configures the bucket notification. Same treatment as the cr.Provider
    // frameworks above: CDK owns its runtime and its basic-execution role.
    // (Its PutBucketNotification grant no longer carries a wildcard, so it needs
    // no IAM5 entry; lib/nag-suppressions.test.ts fails on one that matches nothing.)
    acknowledgeNag(
      this.node.findChild('BucketNotificationsHandler050a0587b7544547bf325f094a3db834'),
      cdkCustomResourceSuppressions,
    );

    // The company logo, read-only (GetObject, no List): the keys come from the design-system row. One resource per
    // stored extension (shared/design_logo.py LOGO_EXTENSIONS), no `*` (which in IAM also crosses `/`): each `?` is
    // exactly one character, so only `logo_<12 chars>.png|jpg|webp` (company_context.new_id → 12 hex) matches, never a
    // reference's `logo_preview_ref_<12 hex>.*` (its 13th character after `logo_` is not the `.`).
    // A workspace's own logo (7.313.00's ws/{ws}/company-context/design/, 3h-S7's data item): the same shape under
    // one workspace id's prefix (`?` x 26, never `*`), so a workspace's prototype carries its own logo. Which
    // workspace's a job reads only the code holds (shared/company_logo.py `logo_keys`: its own prefix, decision 1).
    // Each scope written out, so core-buckets.test.ts's prefix scan reads it (a loop variable it cannot resolve).
    const companyLogoKeys = [
      ...COMPANY_LOGO_EXTENSIONS.map((extension) => this.rawDataBucket.arnForObjects(
        `company-context/design/logo_????????????.${extension}`)),
      ...COMPANY_LOGO_EXTENSIONS.map((extension) => this.rawDataBucket.arnForObjects(
        `ws/${WORKSPACE_ID_PATTERN}/company-context/design/logo_????????????.${extension}`)),
    ];
    this.companyLogoReadPolicy = new iam.ManagedPolicy(this, 'CompanyLogoReadPolicy', {
      description: 'Read the uploaded company logo objects of the raw data bucket (docs/company-context.md)',
      statements: [new iam.PolicyStatement({ actions: ['s3:GetObject'], resources: companyLogoKeys })],
    });


    // ============================================
    // COGNITO AUTH (core-auth.ts)
    // ============================================
    const auth = createCoreAuth(buildContext, this.aggregatesTable, this.frontendDomainName);
    this.userPool = auth.userPool;
    this.userPoolClient = auth.userPoolClient;
    this.userPoolDomainPrefix = auth.domainPrefix;
    // Push notifications (AppSync Events): here because every publisher's stack deploys after this one.
    this.realtime = createCoreRealtime(buildContext, auth.userPool, auth.userPoolClient);
    // The board pool: feedback boards and document review links (core-board-auth.ts), on every
    // deployment; `-c emailFrom` only chooses how it emails its sign-in codes.
    const board = createBoardAuth(buildContext, {
      participantsTable: this.participantsTable, projectsTable: this.projectsTable,
      workspacesTable: this.workspacesTable, kmsKey: this.kmsKey,
      frontendDomainName: this.frontendDomainName, sender: emailSenderOf(this.node),
    });
    this.boardUserPool = board.userPool;
    this.boardUserPoolClient = board.userPoolClient;
    this.boardSelfSignUp = board.selfSignUp;
    new cdk.CfnOutput(this, 'BoardUserPoolId', { value: board.userPool.userPoolId, description: 'Board and review-link user pool ID' });
    new cdk.CfnOutput(this, 'BoardUserPoolClientId', { value: board.userPoolClient.userPoolClientId, description: 'Board and review-link client ID' });
    new cdk.CfnOutput(this, 'BoardSignInMode', { value: board.signIn, description: 'Board sign-in: email_otp (SES, -c emailFrom) or code (Cognito default email)' });
    new cdk.CfnOutput(this, 'BoardSelfSignUp', { value: String(board.selfSignUp), description: 'Board self sign-up: true with -c boardSelfSignUp=true, else false (admin-created accounts only)' });

    // The review registries' backfill marker goes when a release that keeps the registries arrives or leaves (7.48.00:
    // review-registries-marker.ts), through this stack's one AwsCustomResource provider.
    // Since 7.93.00 a new deployment (no project yet) also gets a complete marker from its seed.
    resetReviewRegistriesMarker(this, this.projectsTable, this.kmsKey, (baseName) => this.uniqueName(baseName));
    // A new deployment redacts personal data by default (7.122.00, source-policy-default-seed.ts): its creation seeds
    // the deployment's default PII policy; an upgrade writes nothing (the stack is not being created).
    seedSourcePolicyDefault(this, this.aggregatesTable, (baseName) => this.uniqueName(baseName));
    // Nor does a new deployment hold a review from before the review-date index (8.00.00, review-index-seed.ts): its
    // creation writes the index's backfill mark with all_scopes; an existing one runs backfill_review_dates.py.
    seedReviewIndexMark(this, this.aggregatesTable, this.feedbackTable, (baseName) => this.uniqueName(baseName));
    // A deployment born on workspaces starts with the platform's retention defaults present and empty (3h-S12a,
    // retention-defaults-seed.ts): written at its creation, never inferred; nothing is built without the switch,
    // and an existing deployment moves its windows with move_windows.py.
    if (props.workspacesNative === true) {
      seedRetentionDefaults(this, this.aggregatesTable, (baseName) => this.uniqueName(baseName));
      // Nor does it hold a plan from before the agents registry (8.00.00, plans-backfill-seed.ts): its creation
      // writes the plans backfill mark, so its workspaces' exports and hard deletes say nothing is pending.
      seedPlansBackfillMark(this, this.agentsTable, (baseName) => this.uniqueName(baseName));
    }

    // Suppress CDK custom resource Lambda runtime warnings
    // The AwsCustomResource construct creates a singleton Lambda with a deterministic UUID
    suppressAwsCustomResourceProvider(this);

    // ============================================
    // OUTPUTS
    // ============================================
    
    // Storage outputs
    new cdk.CfnOutput(this, 'FeedbackTableName', { value: this.feedbackTable.tableName });
    new cdk.CfnOutput(this, 'FeedbackTableArn', { value: this.feedbackTable.tableArn });
    new cdk.CfnOutput(this, 'AggregatesTableName', { value: this.aggregatesTable.tableName });
    new cdk.CfnOutput(this, 'WatermarksTableName', { value: this.watermarksTable.tableName });
    new cdk.CfnOutput(this, 'ProjectsTableName', { value: this.projectsTable.tableName });
    new cdk.CfnOutput(this, 'JobsTableName', { value: this.jobsTable.tableName });
    new cdk.CfnOutput(this, 'ConversationsTableName', { value: this.conversationsTable.tableName });
    new cdk.CfnOutput(this, 'IdempotencyTableName', { value: this.idempotencyTable.tableName });
    new cdk.CfnOutput(this, 'MemoryTableName', { value: this.memoryTable.tableName });
    new cdk.CfnOutput(this, 'AgentsTableName', { value: this.agentsTable.tableName });
    new cdk.CfnOutput(this, 'RadarTableName', { value: this.radarTable.tableName });
    new cdk.CfnOutput(this, 'ParticipantsTableName', { value: this.participantsTable.tableName });
    new cdk.CfnOutput(this, 'FeatureRequestsTableName', { value: this.featureRequestsTable.tableName });
    new cdk.CfnOutput(this, 'DesignIntegrationsParameterName', { value: this.designIntegrationsParameterName });
    new cdk.CfnOutput(this, 'KmsKeyArn', { value: this.kmsKey.keyArn });
    new cdk.CfnOutput(this, 'RawDataBucketName', { value: this.rawDataBucket.bucketName });
    new cdk.CfnOutput(this, 'RawDataBucketArn', { value: this.rawDataBucket.bucketArn });
    new cdk.CfnOutput(this, 'AccessLogsBucketName', { value: this.accessLogsBucket.bucketName });
    new cdk.CfnOutput(this, 'AvatarsCdnUrl', { value: this.avatarsCdnUrl, description: 'CloudFront URL for persona avatar images (signature required)' });
    new cdk.CfnOutput(this, 'PrototypesCdnUrl', { value: this.prototypesCdnUrl, description: 'CloudFront URL for generated HTML prototypes (signature required)' });
    new cdk.CfnOutput(this, 'CdnSigningKeyPairId', { value: this.cdnSigningKeyPairId, description: 'CloudFront public key id used to sign /avatars/* and /prototypes/* URLs' });

    // Frontend outputs
    new cdk.CfnOutput(this, 'WebsiteURL', { value: `https://${this.frontendDomainName}`, description: 'CloudFront Distribution URL' });
    new cdk.CfnOutput(this, 'WebsiteBucketName', { value: this.websiteBucket.bucketName, description: 'S3 Bucket Name' });
    new cdk.CfnOutput(this, 'DistributionId', { value: this.frontendDistribution.distributionId, description: 'CloudFront Distribution ID' });
    // The app's ONLY hand-written export name, and therefore the only one the
    // deployment prefix has to namespace by hand: CloudFormation export names
    // are unique per account and region, so an unprefixed literal collides
    // between two copies before any resource name does. (CDK's automatic
    // cross-stack exports are already namespaced, because it derives them from
    // the stack name, which the prefix covers.)
    new cdk.CfnOutput(this, 'DistributionDomainName', { value: this.frontendDomainName, description: 'CloudFront Distribution Domain Name', exportName: this.prefixed('VocFrontendDomainName') });

    // Auth outputs
    new cdk.CfnOutput(this, 'UserPoolId', { value: this.userPool.userPoolId, description: 'Cognito User Pool ID' });
    new cdk.CfnOutput(this, 'UserPoolClientId', { value: this.userPoolClient.userPoolClientId, description: 'Cognito User Pool Client ID for frontend' });
    new cdk.CfnOutput(this, 'UserPoolDomain', { value: `${auth.domainPrefix}.auth.${this.region}.amazoncognito.com`, description: 'Cognito User Pool Domain' });
    new cdk.CfnOutput(this, 'CognitoRegion', { value: this.region, description: 'AWS Region for Cognito' });
    // The app pool takes passkeys (core-auth.ts) unless it requires MFA (-c requireMfa=true, lib/utils/require-mfa.ts);
    // frontend/scripts/deploy.sh reads a missing output as `features.passkey: false`, so a frontend-only deploy over
    // an older stack offers none.
    new cdk.CfnOutput(this, 'PasskeyAvailable', { value: String(!requireMfaEnabled(this)), description: 'The app user pool allows passkey sign-in (drives the frontend features.passkey flag)' });
    // TRANSITIONAL (8.00.00): the deployed 7.x VocApiStack imports the identity pool's id (its config.json carried
    // it); 8.00.00's VocApiStack no longer does, but VocCoreStack deploys first and CloudFormation refuses to delete
    // an export still imported ("export in use"), so the export is kept explicitly, and with it the pool (which has no
    // role since 8.00.00, core-auth.ts). Both go in the release after 8.00.00. No plain output names the pool any more.
    this.exportValue(auth.identityPool.attrId);
    new cdk.CfnOutput(this, 'InitialAdminPassword', { 
      value: auth.initialAdminPassword, 
      // ASCII only: CloudFormation mangles non-ASCII in output descriptions
      // ('?'), which makes every subsequent cdk diff dirty.
      description: 'Initial admin password (username: admin) - real only on the deployment that created the admin; forced to change at first login'
    });

    // Acknowledged wildcard-key-policy warning (issue #189): the synthesized
    // KMS condition is already scoped to THIS ACCOUNT's distributions
    // (arn:...:cloudfront::ACCOUNT:distribution/*); scoping to the concrete
    // distribution id would create exactly the circular dependency the
    // warning describes, and the CDK README documents the wildcard as the
    // supported shape. Kept as the LAST statement of the constructor:
    // every withOriginAccessControl() call re-emits the warning, and
    // acknowledgeWarning only strips messages added before it runs — an
    // origin added below the ack would silently re-break warning-free synth.
    cdk.Annotations.of(this).acknowledgeWarning('@aws-cdk/aws-cloudfront-origins:wildcardKeyPolicyForOac');
  }


  /**
   * A platform DynamoDB table: on-demand, encrypted with the stack KMS key,
   * point-in-time recovery on, destroyed with the stack (customer-data tables
   * too: teardown is a full cleanup; back up first). No deletion protection,
   * which would block that teardown. Keys default to the single-table
   * `pk`/`sk` pair.
   */
  private createEncryptedTable(id: string, baseName: string, options: EncryptedTableOptions = {}): dynamodb.Table {
    const keys = options.keys ?? {
      partitionKey: { name: 'pk', type: dynamodb.AttributeType.STRING },
      sortKey: { name: 'sk', type: dynamodb.AttributeType.STRING },
    };
    return retainOnReplace(new dynamodb.Table(this, id, {
      tableName: this.uniqueName(baseName),
      partitionKey: keys.partitionKey,
      sortKey: keys.sortKey,
      billingMode: dynamodb.BillingMode.PAY_PER_REQUEST,
      encryption: dynamodb.TableEncryption.CUSTOMER_MANAGED,
      encryptionKey: this.kmsKey,
      pointInTimeRecoverySpecification: { pointInTimeRecoveryEnabled: true },
      removalPolicy: this.dataProtection.removalPolicy,
      deletionProtection: this.dataProtection.deletionProtection,
      timeToLiveAttribute: options.timeToLiveAttribute,
      stream: options.stream,
    }));
  }

  /**
   * A GSI keyed by the `<prefix>pk` / `<prefix>sk` string pair the handlers write, fully projected unless
   * `keysOnly` (gsi6-by-review-date: its readers read the rows from the table). Call sites keep the `indexName:`
   * literal because the Python and stream mirrors (lambda/shared/test/test_indexes.py,
   * lambda/stream/src/indexes.test.ts) parse this file for it.
   */
  private addKeyPairIndex(table: dynamodb.Table, index: { indexName: string; keyPrefix: string; keysOnly?: true }): void {
    table.addGlobalSecondaryIndex({
      indexName: index.indexName,
      partitionKey: { name: `${index.keyPrefix}pk`, type: dynamodb.AttributeType.STRING },
      sortKey: { name: `${index.keyPrefix}sk`, type: dynamodb.AttributeType.STRING },
      projectionType: index.keysOnly === true ? dynamodb.ProjectionType.KEYS_ONLY : dynamodb.ProjectionType.ALL,
    });
  }

}
