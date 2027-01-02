import * as cdk from 'aws-cdk-lib';
import * as path from 'path';
import * as lambda from 'aws-cdk-lib/aws-lambda';
import * as cognito from 'aws-cdk-lib/aws-cognito';
import * as dynamodb from 'aws-cdk-lib/aws-dynamodb';
import * as kms from 'aws-cdk-lib/aws-kms';
import * as iam from 'aws-cdk-lib/aws-iam';
import * as s3 from 'aws-cdk-lib/aws-s3';
import * as sqs from 'aws-cdk-lib/aws-sqs';
import * as lambdaEventSources from 'aws-cdk-lib/aws-lambda-event-sources';
import * as logs from 'aws-cdk-lib/aws-logs';
import { LOG_RETENTION } from '../utils/log-retention';
import * as sfn from 'aws-cdk-lib/aws-stepfunctions';
import { Construct } from 'constructs';
import { grantClaudeModels } from '../utils/claude-model-grant';
import { PII_REDACTION_ENV } from '../utils/pii-redaction';
import { dependencyLayer } from '../utils/dependency-layers';
import { retriedStreamSource, streamFailureQueue } from '../utils/stream-source';
import { PY_LAMBDA_ASSET_EXCLUDES, WORKER_TREE_ASSET_EXCLUDES } from '../utils/lambda-asset-excludes';
import { pythonLambdaAsset } from '../utils/python-lambda-asset';
import { VocStack, VocStackProps } from '../utils/voc-stack';
import { MemoryWorkers } from './memory-workers';
import { AGGREGATOR_FUNCTION_BASE_NAME, AGGREGATOR_STREAM_FAILURES_BASE_NAME, FEEDBACK_PROCESSOR_FUNCTION_BASE_NAME } from './dlq-alarms';
import { AgentRuntime } from './agent-runtime';
import { createBriefingWorker } from './briefing-worker';
import { createCategoryReprocessWorker } from './category-reprocess-worker';
import { addDailyRollups } from './daily-rollups';
import { ENGINEERING_ROLE_NAME_TEMPLATE as ROLE_NAMES } from './engineering-broker';
import { addProcessingEngineering } from './processing-engineering';
import { createRadarScanWorker } from './radar-scan-worker';
import { retentionEngineeringOf } from './retention-engineering-objects';
import { INBOUND_EMAIL_BUCKET_BASE_NAME } from './retention-email-copies';
import { createRetentionWorker } from './retention-worker';
import { createSilverRewriteQueue } from './retention-rewrite-queue';
import { inboundEmailConfig } from '../utils/inbound-email';
import { WORKSPACE_HARD_DELETE_ENV, workspaceHardDeleteEnabled } from '../utils/workspace-hard-delete';
import { engineeringReachOf } from './workspace-delete-engineering';
import { createWorkspaceDeleteWorker, type WorkspaceDeleteWorkerProps } from './workspace-delete-worker';
import { createWorkspaceExportWorker } from './workspace-export-worker';
import { createResearchStateMachine } from './processing-research-workflow';
import { grantSharedMemoryRecall } from '../utils/memory-recall-grant';
import { PROCESSOR_BATCHING_WINDOW, PROCESSOR_MAX_CONCURRENCY, PROCESSOR_TIMEOUT } from './processor-timing';
import { appVersion } from '../utils/connector-version';
import { grantExactReads } from '../utils/table-write-grants';
import { grantRealtimePublish, type RealtimePublishing } from '../utils/realtime';
import { FEATURE_REQUESTS_TABLE_ENV, grantFeatureRequestEvidenceRead } from '../utils/feature-request-evidence-grant';
import { createAggregatorRole, createProcessorRole, grantProcessorDropCount, grantProcessorHold } from './processing-roles';
import { PROCESSING_QUEUE_MAX_RECEIVE_COUNT } from './ingestion-processing-queue';
import { loadPlugins, pluginIdsWithCapability } from '../plugin-loader';
import { WORKSPACE_PARAMETER_BASE_PATH } from '../utils/workspace-secrets';

/**
 * The processor env var naming the sources whose records are refreshed in place
 * (lambda/shared/source_updates.py): the plugins whose manifest declares
 * `capabilities.updatesItems`. Every loaded plugin counts, enabled or not, as the
 * hard-coded github_issues check did before 6.04.00: records already queued by a
 * plugin that was since disabled are still handled as updates.
 */
const UPDATE_CAPABLE_SOURCES_ENV = 'UPDATE_CAPABLE_SOURCES';

/** With VocStackProps, the delete job's `s3ImportBucket` (VocIngestionStack's S3 import staging bucket: a workspace's
 * hard delete removes its staged files under `ws/{ws}/`; referenced only with the flag, so no cross-stack export
 * without it). */
export interface VocProcessingStackProps extends VocStackProps, Pick<WorkspaceDeleteWorkerProps, 's3ImportBucket'> {
  /** VocCoreStack's Event API (core-realtime.ts): job workers publish on `jobs`, the conductor on `runs`. */
  realtime: RealtimePublishing;
  feedbackTable: dynamodb.Table;
  aggregatesTable: dynamodb.Table;
  projectsTable: dynamodb.Table;
  jobsTable: dynamodb.Table;
  idempotencyTable: dynamodb.Table;
  /** voc-memory — memory items, events, session cursors, imports. */
  memoryTable: dynamodb.Table;
  /** voc-agents — agents, workflows, runs, run events, crewmate transcripts. */
  agentsTable: dynamodb.Table;
  /** voc-engineering — the engineering bus's board and conversations; VocCoreStack makes it with the engineering
   *  agents. */
  engineeringTable?: dynamodb.ITable;
  /** voc-eng-workspace — the engineering runs' findings and reports; VocCoreStack makes it with the engineering
   *  agents. */
  engineeringWorkspaceBucket?: s3.IBucket;
  /** voc-radar — the processor routes Radar sources' reviews here; the release scan writes here (docs/radar.md). */
  radarTable: dynamodb.Table;
  /** voc-feature-requests: research reads board requests as a separate evidence source (Query only); the
   *  retention worker de-identifies board rows on an erasure by email. */
  featureRequestsTable: dynamodb.Table;
  /** The memory scanner reads assistant sessions; the extractor reads one; a workspace's hard delete removes its
   *  members' conversations there (only with the flag). */
  conversationsTable: dynamodb.Table;
  /** voc-workspaces: the retention worker removes the email and name from membership rows on an erasure by email. */
  workspacesTable: dynamodb.Table;
  /** (8.00.00, G246) The web app's domain (VocCoreStack's distribution): the engineering broker names a run's report
   *  page there (processing-engineering.ts). */
  frontendDomainName: string;
  /** voc-watermarks: a workspace's hard delete removes its ingestion watermarks (listed in voc-aggregates). */
  watermarksTable: dynamodb.Table;
  /** voc-participants: a workspace's hard delete's list links (with the flag); an erasure by email's people (7.72.00). */
  participantsTable: dynamodb.Table;
  /** The agent conductor re-checks a plan's approver in Cognito (docs/assistant-plan-mode.md). */
  userPool: cognito.IUserPool;
  processingQueue: sqs.Queue;
  kmsKey: kms.Key;
  /** Raw data lake — the category reprocess worker re-reads `raw/*` in raw mode; research keeps its per-job scratch under `scratch/research_jobs/`. */
  rawDataBucket: s3.IBucket;
  // Web search (AgentCore Gateway, deployed in us-east-1 by VocWebSearchStack)
  // — absent when the feature isn't enabled.
  webSearchGatewayUrl?: string;
  webSearchGatewayArn?: string;
  webSearchToolName?: string;
  /** The shared API-credentials secret (VocIngestionStack): the GitHub Issues settings function's (7.50.02). */
  apiSecretsArn?: string;
  config: {
    brandName: string;
    primaryLanguage: string;
    enabledSources: string[];
  };
}

// Feedback processor event source (the timeout and batching window live in processor-timing.ts). Pinned by
// processing-stack-consolidated.test.ts.
const PROCESSOR_ENRICHMENT_CONCURRENCY = 5;

/**
 * VocProcessingStack - Consolidated processing and research
 * 
 * Merges: VocProcessingStack + VocResearchStack
 * 
 * Contains:
 * - Feedback processor Lambda (SQS triggered)
 * - Aggregation Lambda (DynamoDB Streams triggered)
 * - Research Step Functions workflow
 * - Research step Lambda
 * - Category reprocess worker (async job started by POST /settings/categories/reprocess)
 * - Retention / erasure worker, voc-retention (daily + POST /settings/erasure; retention-worker.ts)
 * - Memory workers: scanner, memory-extract queue + extractor, retention (memory-workers.ts)
 * - Autonomous-agent runtime: heartbeat, conductor, persona panel, voc-agent-run (agent-runtime.ts)
 * - With the engineering agents (on by default): their broker, bus and runtime (processing-engineering.ts)
 * - With the voice personas (on by default where Nova Sonic runs): their relay, an AgentCore Runtime (voice-relay.ts
 *   `addVoiceRelay`, which bin/voc-datalake.ts calls on this stack)
 * - A trial workspace's end: voc-trial-expiry and its hourly rule (trial-expiry.ts `addTrialExpiry`, which
 *   bin/voc-datalake.ts calls on this stack, 7.71.00)
 */
export class VocProcessingStack extends VocStack {
  public readonly processingLambda: lambda.Function;
  public readonly aggregationLambda: lambda.Function;
  public readonly researchStateMachine: sfn.StateMachine;
  /** Memory extraction queue — the memory API (imports) sends to it from VocApiStack. */
  public readonly memoryExtractQueue: sqs.Queue;
  /** voc-agent-run — the agents API starts/stops executions from VocApiStack. */
  public readonly agentRunStateMachine: sfn.StateMachine;

  constructor(scope: Construct, id: string, props: VocProcessingStackProps) {
    super(scope, id, props);

    const { feedbackTable, aggregatesTable, projectsTable, jobsTable, idempotencyTable, processingQueue, kmsKey, rawDataBucket, config } = props;


    // Shared Lambda Layer
    const processingLayer = dependencyLayer(this, 'ProcessingDepsLayer', 'lambda/layers/processing-deps',
      'Dependencies for processing lambdas (ARM64/Graviton)');

    // ============================================
    // PROCESSOR + AGGREGATOR ROLES (one each, lib/stacks/processing-roles.ts)
    // ============================================
    const { workspacesTable } = props;
    // (8.00.00, the review's cdk-iam-06) The Silver rewrite queue: the processor sends to it alone, voc-retention
    // (createRetentionWorker, below) consumes it, running nothing but the rewrite mode from it.
    const silverRewriteQueue = createSilverRewriteQueue(this, 'SilverRewrite', (baseName) => this.uniqueName(baseName),
      kmsKey);
    const processingRole = createProcessorRole(this, {
      feedbackTable, aggregatesTable, idempotencyTable, radarTable: props.radarTable, workspacesTable, processingQueue,
      kmsKey, rawDataBucket, silverRewriteQueue,
    });
    const aggregatorRole = createAggregatorRole(this, { aggregatesTable, idempotencyTable, workspacesTable, kmsKey });

    // ============================================
    // FEEDBACK PROCESSOR LAMBDA
    // ============================================
    const processorCode = pythonLambdaAsset('lambda', {
      exclude: [...PY_LAMBDA_ASSET_EXCLUDES, ...WORKER_TREE_ASSET_EXCLUDES, '/aggregator/', '/api/', '/jobs/', '/research/'],
      copy: ['mkdir -p /asset-output', 'cp -r /asset-input/processor/* /asset-output/', 'cp -r /asset-input/shared /asset-output/'],
    });

    this.processingLambda = new lambda.Function(this, 'FeedbackProcessor', {
      functionName: this.uniqueName(FEEDBACK_PROCESSOR_FUNCTION_BASE_NAME),
      runtime: lambda.Runtime.PYTHON_3_15,
      architecture: lambda.Architecture.ARM_64,
      handler: 'handler.lambda_handler',
      code: processorCode,
      role: processingRole,
      timeout: PROCESSOR_TIMEOUT, // the processing queue's visibility timeout derives from it (processor-timing.ts)
      memorySize: 1769, // CPU: 90.9 % p95 at 1024 MB, projected 60.6 % at 1536 → one vCPU, 2026-10-18 (lib/sizing/policy.ts)
      environment: {
        FEEDBACK_TABLE: feedbackTable.tableName,
        AGGREGATES_TABLE: aggregatesTable.tableName,
        IDEMPOTENCY_TABLE: idempotencyTable.tableName,
        // A workspace message's META status (dropped when not active; lambda/shared/ws_repo.py workspace_is_active).
        WORKSPACES_TABLE: workspacesTable.tableName,
        PRIMARY_LANGUAGE: config.primaryLanguage,
        // (8.00.00, G121) An owed name and address check: read again with Comprehend, its recheck queued on this
        // queue (lambda/shared/pii_check.py).
        ...PII_REDACTION_ENV,
        PROCESSING_QUEUE_URL: processingQueue.queueUrl,
        // (8.00.00) A recheck that redacts more asks voc-retention, through this queue, to redact the pending
        // window's Silver versions (lambda/shared/pii_silver_rewrite.py; the send grant: processing-roles.ts).
        PII_SILVER_REWRITE_QUEUE_URL: silverRewriteQueue.queueUrl,
        ENRICHMENT_CONCURRENCY: String(PROCESSOR_ENRICHMENT_CONCURRENCY),
        // (8.00.00, G177) The queue's dead-letter maxReceiveCount: on a record's last receive an enrichment outage
        // stores the item pending, never the DLQ (lambda/shared/enrichment_pending.py). The queue's own value; a
        // queue built without a DLQ (a test fixture) reads the one the processing queue is built with.
        MAX_RECEIVE_COUNT: String(processingQueue.deadLetterQueue?.maxReceiveCount ?? PROCESSING_QUEUE_MAX_RECEIVE_COUNT),
        // No BEDROCK_MODEL_ID env: the enrichment model resolves through the
        // per-surface AI-model picker (lambda/shared/model_config.py — the
        // 'enrichment' surface defaults to Haiku, admins can override it).
        // Radar sources' reviews (another brand) go here, never to FEEDBACK_TABLE.
        RADAR_TABLE: props.radarTable.tableName,
        // The inline raw_data fallback's bucket and connector-version (lambda/shared/raw_fallback.py).
        RAW_DATA_BUCKET: rawDataBucket.bucketName,
        APP_VERSION: appVersion(),
        // Sources refreshed in place (`capabilities.updatesItems` in their manifest; tenet 5).
        [UPDATE_CAPABLE_SOURCES_ENV]: JSON.stringify(
          pluginIdsWithCapability(loadPlugins(path.join(__dirname, '../../plugins')), 'updatesItems')),
        POWERTOOLS_SERVICE_NAME: 'voc-processor',
        POWERTOOLS_IDEMPOTENCY_DISABLED: '0',
        LOG_LEVEL: 'INFO',
      },
      layers: [processingLayer],
      logGroup: new logs.LogGroup(this, 'ProcessorLogs', {
        logGroupName: this.uniqueName('/aws/lambda/voc-feedback-processor'),
        retention: LOG_RETENTION,
        removalPolicy: cdk.RemovalPolicy.DESTROY,
      }),
    });

    // Latency to "visible" is batching window + the batch's enrichment time. The
    // window used to be 30 s, which was most of a Manual Import's ~50 s wait (QA
    // 2.13.00); 5 s still gathers a burst into one invocation. Records of a batch
    // are enriched ENRICHMENT_CONCURRENCY at a time (lambda/processor/handler.py).
    this.processingLambda.addEventSource(new lambdaEventSources.SqsEventSource(processingQueue, {
      batchSize: 10,
      maxBatchingWindow: PROCESSOR_BATCHING_WINDOW,
      reportBatchItemFailures: true,
      maxConcurrency: PROCESSOR_MAX_CONCURRENCY,
    }));


    // ============================================
    // AGGREGATION LAMBDA
    // ============================================
    const aggregatorCode = pythonLambdaAsset('lambda', {
      exclude: [...PY_LAMBDA_ASSET_EXCLUDES, ...WORKER_TREE_ASSET_EXCLUDES, '/api/', '/jobs/', '/processor/', '/research/'],
      copy: ['mkdir -p /asset-output', 'cp -r /asset-input/aggregator/* /asset-output/', 'cp -r /asset-input/shared /asset-output/'],
    });

    this.aggregationLambda = new lambda.Function(this, 'AggregationProcessor', {
      functionName: this.uniqueName(AGGREGATOR_FUNCTION_BASE_NAME),
      runtime: lambda.Runtime.PYTHON_3_15,
      architecture: lambda.Architecture.ARM_64,
      handler: 'handler.lambda_handler',
      code: aggregatorCode,
      role: aggregatorRole,
      timeout: cdk.Duration.minutes(1),
      memorySize: 1536, // CPU: 88.7 % p95 at 512 MB → 1024 2026-10-18; 68.8 % at 1024 MB → 1536 2026-10-23 (lib/sizing/policy.ts)
      environment: {
        AGGREGATES_TABLE: aggregatesTable.tableName,
        // The dedupe marker for one stream record (issue #264). Streams deliver
        // at-least-once and this event source sets `retryAttempts: 3` with
        // `reportBatchItemFailures: true`, so a batch that partially fails
        // re-presents records whose counter updates (one per dimension, plus the
        // running average) already landed — permanently, since nothing recomputes a
        // counter from source. The aggregator claims each record's `eventID` in this
        // table INSIDE the same TransactWriteItems as the counters, so the claim and
        // the counters commit together or not at all.
        //
        // The aggregator's own role holds exactly the PutItem that claim needs
        // (lib/stacks/processing-roles.ts). Absent, the handler logs a
        // warning and applies counters non-transactionally, which is the
        // pre-#264 behaviour rather than an outage.
        IDEMPOTENCY_TABLE: idempotencyTable.tableName,
        // A workspace record's META status (skipped when not active; lambda/shared/ws_repo.py workspace_is_active).
        WORKSPACES_TABLE: workspacesTable.tableName,
        POWERTOOLS_SERVICE_NAME: 'voc-aggregator',
        LOG_LEVEL: 'INFO',
      },
      layers: [processingLayer],
      logGroup: new logs.LogGroup(this, 'AggregatorLogs', {
        logGroupName: this.uniqueName('/aws/lambda/voc-aggregation-processor'),
        retention: LOG_RETENTION,
        removalPolicy: cdk.RemovalPolicy.DESTROY,
      }),
    });

    // Records the stream source gives up on (#253) go to a failure queue, and a poison record retries alone: the
    // shared stream consumer's shape (lib/utils/stream-source.ts, also voc-projects' TTL audit's since 8.00.00).
    const aggregatorFailureQueue = streamFailureQueue(this, 'AggregatorStreamFailures',
      this.uniqueName(AGGREGATOR_STREAM_FAILURES_BASE_NAME), kmsKey);
    this.aggregationLambda.addEventSource(retriedStreamSource(feedbackTable, aggregatorFailureQueue));

    // ============================================
    // CATEGORY REPROCESS WORKER (category-reprocess-worker.ts)
    // ============================================
    const reprocessWorker = createCategoryReprocessWorker(this, {
      feedbackTable, aggregatesTable, kmsKey, rawDataBucket, processingLayer, primaryLanguage: config.primaryLanguage,
      workspacesTable: props.workspacesTable, uniqueName: (baseName) => this.uniqueName(baseName),
    });
    // A reprocess job's end reaches its starter (shared/reprocess_jobs.py finish_job, docs/realtime.md).
    grantRealtimePublish(props.realtime, 'jobs', [reprocessWorker]);

    // ============================================
    // RETENTION / ERASURE WORKER (docs/source-policies.md)
    // ============================================
    const retentionWorker = createRetentionWorker(this, 'RetentionWorker', {
      uniqueName: (baseName) => this.uniqueName(baseName),
      layer: processingLayer,
      kmsKey, feedbackTable, aggregatesTable,
      radarTable: props.radarTable,
      projectsTable,
      // voc-watermarks: an erasure by email deletes the email inbox's sender rows of the address (email_senders.py).
      featureRequestsTable: props.featureRequestsTable, watermarksTable: props.watermarksTable,
      // voc-agents in every build (7.451.00, VBF-2 part b1: the people fields); engineering: 3g3-b, 7.84.00.
      workspacesTable: props.workspacesTable, participantsTable: props.participantsTable, agentsTable: props.agentsTable,
      // The user pool in every build (7.170.00: an erasure by email resolves the prioritization ballots' person there).
      rawDataBucket, userPool: props.userPool, engineering: retentionEngineeringOf(this, props),
      // (8.00.00, W7b) an erasure by email deletes the person's own conversations and personal memories; (8.00.00,
      // G75) the lineage passes rewrite a persona job's result in voc-jobs.
      conversationsTable: props.conversationsTable, memoryTable: props.memoryTable, jobsTable,
      // (8.00.00, M3b) the Silver pass's enrichment texts' language; (the review's cdk-iam-06) its requests' queue
      primaryLanguage: config.primaryLanguage, silverRewriteQueue,
      // (8.00.00, G66) the email inbox's originals, by the bucket's deterministic name, only with the inbox
      inboundEmailBucketName: inboundEmailConfig(this.node) === undefined
        ? undefined : this.uniqueDnsName(INBOUND_EMAIL_BUCKET_BASE_NAME),
    });
    // An erasure job's end reaches the admin who started it (jobs/retention/runs.py, docs/realtime.md): a publish
    // grant (the `jobs` managed policy) and the host only; nothing else on the only customer-data delete role changes (D5).
    grantRealtimePublish(props.realtime, 'jobs', [retentionWorker]);

    // 3g3-c part 3, 8.00.00: every workspace's export and delete reach its engineering data, with the agents; the delete
    // is also told M4's discard id (-c discardWorkspace).
    const engineering = engineeringReachOf(this, props.engineeringTable, props.engineeringWorkspaceBucket, this.deploymentPrefix);

    // ============================================
    // WORKSPACE EXPORT (docs/multi-workspace.md "Export and delete")
    // ============================================
    const workspaceExportWorker = createWorkspaceExportWorker(this, 'WorkspaceExportWorker', {
      uniqueName: (baseName) => this.uniqueName(baseName),
      layer: processingLayer,
      kmsKey, feedbackTable, aggregatesTable,
      workspacesTable: props.workspacesTable,
      memoryTable: props.memoryTable,
      conversationsTable: props.conversationsTable, projectsTable, jobsTable, participantsTable: props.participantsTable,
      agentsTable: props.agentsTable, radarTable: props.radarTable, rawDataBucket, engineering: engineering.exported,
    });
    // An export's end reaches the admin who started it (lambda/jobs/workspace_export/handler.py, docs/realtime.md).
    grantRealtimePublish(props.realtime, 'jobs', [workspaceExportWorker]);

    // ============================================
    // WORKSPACE HARD DELETE (docs/multi-workspace.md "Export and delete", steps 3 and 4): built by default, not with
    // -c workspaceHardDelete=false (lib/utils/workspace-hard-delete.ts)
    // ============================================
    if (workspaceHardDeleteEnabled(this)) {
      // The processor counts the messages it drops for a deleting workspace on that workspace's own drop counter,
      // WS#{ws} / WSDELETE_DROPS, never its job row (processing-roles.ts grantProcessorDropCount).
      this.processingLambda.addEnvironment(WORKSPACE_HARD_DELETE_ENV, 'true');
      grantProcessorDropCount(processingRole, props.workspacesTable);
      // (8.00.00, G107) and holds a deleting workspace's messages while its delete can be cancelled (held_messages.py).
      grantProcessorHold(processingRole, props.workspacesTable);
      createWorkspaceDeleteWorker(this, 'WorkspaceDeleteWorker', {
        uniqueName: (baseName) => this.uniqueName(baseName),
        parameterBasePath: this.prefixed(WORKSPACE_PARAMETER_BASE_PATH),
        layer: processingLayer, featureRequestsTable: props.featureRequestsTable, processingQueue,
        kmsKey, feedbackTable, aggregatesTable, workspacesTable: props.workspacesTable,
        memoryTable: props.memoryTable, watermarksTable: props.watermarksTable, radarTable: props.radarTable,
        projectsTable, jobsTable, participantsTable: props.participantsTable, s3ImportBucket: props.s3ImportBucket,
        conversationsTable: props.conversationsTable, agentsTable: props.agentsTable, rawDataBucket, engineering: engineering.deleted,
        pluginIds: loadPlugins(path.join(__dirname, '../../plugins')).map((plugin) => plugin.id),
      });
    }

    // ============================================
    // MEMORY + AUTONOMOUS AGENTS
    // ============================================
    const uniqueName = (baseName: string) => this.uniqueName(baseName);
    const memoryWorkers = new MemoryWorkers(this, 'MemoryWorkers', {
      uniqueName,
      layer: processingLayer,
      kmsKey,
      memoryTable: props.memoryTable,
      conversationsTable: props.conversationsTable,
      aggregatesTable,
      rawDataBucket,
      workspacesTable: props.workspacesTable,
    });
    this.memoryExtractQueue = memoryWorkers.extractQueue;
    // (8.00.00, G101) An erasure that took an erased review's quotes out of a memory queues its re-embedding for the
    // extractor (lambda/shared/memory_reembed.py): the retention worker's one SQS action, SendMessage to this queue
    // alone (the queue's key is the tables' key, which the worker's role holds already).
    retentionWorker.addToRolePolicy(new iam.PolicyStatement({
      sid: 'QueueMemoryReembeds',
      actions: ['sqs:SendMessage'],
      resources: [memoryWorkers.extractQueue.queueArn],
    }));
    retentionWorker.addEnvironment('MEMORY_EXTRACT_QUEUE_URL', memoryWorkers.extractQueue.queueUrl);
    grantRealtimePublish(props.realtime, 'jobs', [memoryWorkers.extractor]);
    const agentRuntime = new AgentRuntime(this, 'AgentRuntime', {
      uniqueName, layer: processingLayer, kmsKey, agentsTable: props.agentsTable, feedbackTable, aggregatesTable,
      rawDataBucket, memoryExtractQueue: this.memoryExtractQueue, jobsTable, userPool: props.userPool, workspacesTable,
      realtime: props.realtime, webSearchGatewayUrl: props.webSearchGatewayUrl, engineeringTable: props.engineeringTable,
      webSearchGatewayArn: props.webSearchGatewayArn, webSearchToolName: props.webSearchToolName,
    });
    this.agentRunStateMachine = agentRuntime.stateMachine;
    // The per-user morning brief (docs/briefing.md): idle until someone subscribes or presses Refresh.
    const briefingWorker = createBriefingWorker(this, 'BriefingWorker', {
      uniqueName, layer: processingLayer, kmsKey, feedbackTable, aggregatesTable, memoryTable: props.memoryTable,
      agentsTable: props.agentsTable, projectsTable, radarTable: props.radarTable, userPool: props.userPool, workspacesTable,
    });
    // A built brief tells its reader, so Home shows it at once (docs/realtime.md).
    grantRealtimePublish(props.realtime, 'jobs', [briefingWorker]);
    createRadarScanWorker(this, 'RadarScanWorker', {
      uniqueName, layer: processingLayer, kmsKey, radarTable: props.radarTable, aggregatesTable,
      deploymentPrefix: this.deploymentPrefix, workspacesTable: props.workspacesTable, parameterBasePath: this.prefixed(WORKSPACE_PARAMETER_BASE_PATH),
      webSearch: props.webSearchGatewayUrl && props.webSearchGatewayArn && props.webSearchToolName
        ? { url: props.webSearchGatewayUrl, arn: props.webSearchGatewayArn, toolName: props.webSearchToolName }
        : undefined,
    });
    // The daily rollups (daily-rollups.ts): cost per workspace (docs/multi-workspace.md) and the leadership view (7.70.00).
    addDailyRollups(this, { ...props, uniqueName, layer: processingLayer,
      lambdaLogGroupPattern: this.uniqueNamePattern('/aws/lambda/voc-*') });
    // The engineering agents (docs/autonomous-engineering.md): on by default, not with -c engineeringAgents=false
    // (processing-engineering.ts).
    // (its tables, its bucket and the GitHub Issues settings function's secret are the stack's props: `...props`)
    addProcessingEngineering(this, { ...props, uniqueName, layer: processingLayer, kmsKey, aggregatesTable, rawDataBucket,
      deploymentPrefix: this.deploymentPrefix, roleNamePattern: this.uniqueNamePattern(ROLE_NAMES), enabledSources: props.config.enabledSources, parameterBasePath: this.prefixed(WORKSPACE_PARAMETER_BASE_PATH) });

    // ============================================
    // RESEARCH WORKFLOW (Step Functions)
    // ============================================
    const researchRole = new iam.Role(this, 'ResearchLambdaRole', {
      assumedBy: new iam.ServicePrincipal('lambda.amazonaws.com'),
    });

    // (8.00.00, G148) the research context's reads: the window's Query, the sample's BatchGetItem, a review's GetItem
    // (shared/feedback.py get_feedback_context); never a Scan.
    grantExactReads(feedbackTable, researchRole, ['GetItem', 'Query', 'BatchGetItem']);
    // The research document and its job row (Put + Update); the research workflow deletes nothing in DynamoDB.
    // (8.00.00, G148) Its reads there: the project's partition, its personas and documents (one Query a page,
    // research_step_handler.py _project_items), and its job row by key (shared/jobs.py, shared/job_notices.py). The
    // document's write is one transaction of a conditional Put and META's conditional count (shared/project_writes.py
    // create_counted_project_child), no ConditionCheck; no batch read, no Scan.
    grantExactReads(projectsTable, researchRole, ['Query'], ['PutItem', 'UpdateItem']);
    grantExactReads(jobsTable, researchRole, ['GetItem'], ['PutItem', 'UpdateItem']);
    grantExactReads(aggregatesTable, researchRole, ['GetItem', 'Query', 'BatchGetItem']);   // (G148: settings rows, a scope's rows, versions)
    kmsKey.grantEncryptDecrypt(researchRole);
    // Board requests as a separate evidence source (opt-in per research job, read-only).
    grantFeatureRequestEvidenceRead(props.featureRequestsTable, researchRole);
    // The per-job feedback block (claim-check: too large for Step Functions state).
    rawDataBucket.grantReadWrite(researchRole, 'scratch/research_jobs/*');

    // Research is a 'documents' surface (defaults to Sonnet 5) and is
    // repointable via the picker, so grant every allowlisted model (issue #96).
    grantClaudeModels(researchRole, 'invoke');

    // Same lambda/-rooted staging as processor/aggregator: root-based staging
    // hashed the entire CDK project (scripts/, schemas/, coverage output...)
    // into this asset, redeploying it on every unrelated edit.
    const researchCode = pythonLambdaAsset('lambda', {
      // research_step_handler reads api/prompts/research-analysis.json at RUNTIME,
      // so the prompts must be BOTH copied into the bundle (the cp below) and kept
      // in the asset FINGERPRINT (this per-entry exclude) — otherwise editing the
      // config would not change the hash and the Lambda would keep the old budgets.
      // Only prompts are re-included, so api/*.py edits can't churn this hash.
      exclude: [
        ...PY_LAMBDA_ASSET_EXCLUDES, ...WORKER_TREE_ASSET_EXCLUDES,
        '/aggregator/',
        '/api/*',
        '!/api/prompts',
        '/jobs/',
        '/processor/',
      ],
      copy: [
        'mkdir -p /asset-output',
        'cp -r /asset-input/research/* /asset-output/',
        'cp -r /asset-input/shared /asset-output/',
        // INVARIANT: prompts land at the bundle ROOT (/var/task/prompts) —
        // shared/prompts.py::get_prompts_dir resolves that path first. Same
        // staging contract as the api-stack bundles.
        'cp -r /asset-input/api/prompts /asset-output/prompts',
      ],
    });

    const researchStepLambda = new lambda.Function(this, 'ResearchStepLambda', {
      functionName: this.uniqueName('voc-research-step'),
      runtime: lambda.Runtime.PYTHON_3_15,
      architecture: lambda.Architecture.ARM_64,
      handler: 'research_step_handler.lambda_handler',
      code: researchCode,
      role: researchRole,
      timeout: cdk.Duration.minutes(15),
      // Raised for CPU (lib/sizing/policy.ts RAISED_FOR_CPU): 66.2 % p95 at 1536 MB, 2026-10-18 → one vCPU.
      memorySize: 1769,
      environment: {
        FEEDBACK_TABLE: feedbackTable.tableName,
        PROJECTS_TABLE: projectsTable.tableName,
        JOBS_TABLE: jobsTable.tableName,
        // Needed so the per-surface AI-model picker ('documents') can resolve
        // an admin override for research generation (issue #96).
        AGGREGATES_TABLE: aggregatesTable.tableName,
        // Scratch home of the per-job feedback block (research_step_handler).
        RAW_DATA_BUCKET: rawDataBucket.bucketName,
        [FEATURE_REQUESTS_TABLE_ENV]: props.featureRequestsTable.tableName,
        POWERTOOLS_SERVICE_NAME: 'voc-research-step',
        LOG_LEVEL: 'INFO',
      },
      layers: [processingLayer],
      logGroup: new logs.LogGroup(this, 'ResearchStepLogs', {
        logGroupName: this.uniqueName('/aws/lambda/voc-research-step'),
        retention: LOG_RETENTION,
        removalPolicy: cdk.RemovalPolicy.DESTROY,
      }),
    });

    // The research job's end reaches its starter (docs/realtime.md).
    grantRealtimePublish(props.realtime, 'jobs', [researchStepLambda]);

    grantSharedMemoryRecall(researchStepLambda, researchRole, { memoryTable: props.memoryTable, kmsKey, region: this.region });

    // Step Functions workflow
    this.researchStateMachine = createResearchStateMachine(this, (baseName) => this.uniqueName(baseName), researchStepLambda);

    // ============================================
    // WEB SEARCH (AgentCore Gateway — see VocWebSearchStack)
    // ============================================
    // Opt-in per research request; without the gateway the env vars stay
    // unset and step_initialize skips web grounding.
    const { webSearchGatewayUrl, webSearchGatewayArn, webSearchToolName } = props;
    if (webSearchGatewayUrl && webSearchGatewayArn && webSearchToolName) {
      researchStepLambda.addEnvironment('WEB_SEARCH_GATEWAY_URL', webSearchGatewayUrl);
      researchStepLambda.addEnvironment('WEB_SEARCH_TOOL_NAME', webSearchToolName);
      researchStepLambda.addToRolePolicy(new iam.PolicyStatement({
        actions: ['bedrock-agentcore:InvokeGateway'],
        resources: [webSearchGatewayArn],
      }));
    }

    // ============================================
    // OUTPUTS
    // ============================================
    new cdk.CfnOutput(this, 'ProcessorFunctionArn', { value: this.processingLambda.functionArn });
    new cdk.CfnOutput(this, 'AggregatorFunctionArn', { value: this.aggregationLambda.functionArn });
    new cdk.CfnOutput(this, 'ResearchStateMachineArn', { value: this.researchStateMachine.stateMachineArn });
    new cdk.CfnOutput(this, 'ResearchStepLambdaArn', { value: researchStepLambda.functionArn });
    new cdk.CfnOutput(this, 'AgentRunStateMachineArn', { value: this.agentRunStateMachine.stateMachineArn });
    new cdk.CfnOutput(this, 'MemoryExtractQueueUrl', { value: this.memoryExtractQueue.queueUrl });
  }
}
