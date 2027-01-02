/**
 * VocApiStack's data and configuration API Lambdas: metrics, feedback edit,
 * integrations, scrapers, manual import (+ its async processor) and settings.
 * Resources are created on the stack itself — see api-context.ts.
 */
import * as cdk from 'aws-cdk-lib';
import * as iam from 'aws-cdk-lib/aws-iam';
import * as lambda from 'aws-cdk-lib/aws-lambda';
import * as path from 'path';
import { acknowledgeNag } from '../utils/nag-ack';
import { loadPlugins, aggregateSecretsByPlugin, getEnabledPlugins, getPluginsWithIngestor, secretConfigKeysByPlugin, type PluginManifest } from '../plugin-loader';
import { serviceQuotasReadSuppressions } from '../utils/nag-suppressions';
import { grantClaudeModels } from '../utils/claude-model-grant';
import { SOURCE_PLACEHOLDER } from '../utils/naming';
import {
  AGGREGATES_REBUILD_FUNCTION_BASE_NAME, FEEDBACK_FORM_API_FUNCTION_BASE_NAME,
  FEEDBACK_EDIT_API_FUNCTION_BASE_NAME, INTEGRATIONS_API_FUNCTION_BASE_NAME, METRICS_API_FUNCTION_BASE_NAME,
  DESIGN_CAPTURE_FUNCTION_BASE_NAME, RETENTION_FUNCTION_BASE_NAME, SCRAPERS_API_FUNCTION_BASE_NAME, SETTINGS_API_FUNCTION_BASE_NAME,
} from '../utils/function-names';
import { snapStartFunctionProps } from '../utils/snapstart';
import { PII_REDACTION_ENV, piiDetectionStatement } from '../utils/pii-redaction';
import { CATEGORY_REPROCESS_FUNCTION_BASE_NAME } from './category-reprocess-worker';
import {
  ASSIST_JOB_TABLE_ACTIONS, ASSIST_WORKER_ENV, SCRAPERS_ASSIST_FUNCTION_BASE_NAME, SETTINGS_ASSIST_FUNCTION_BASE_NAME,
  assistWorkerName, createAssistWorker, functionArnByName, grantAssistWorkerInvoke,
} from './api-assist-workers';
import type { ApiStackContext } from './api-context';
import {
  AGGREGATES_VERSION_PARTITION, grantCacheVersionBump, grantWorkspaceCacheVersionBump,
  grantWorkspaceRadarBrandListRead,
} from '../utils/cache-version-grants';
import {
  WORKSPACE_PARAMETER_BASE_PATH, grantWorkspaceDesignToolsReadWrite, grantWorkspaceParametersReadWrite,
} from '../utils/workspace-secrets';
import { CIRCUIT_ROW_PARTITIONS, WEB_REVIEW_METHOD_PARTITIONS } from './ingestion-roles';
import { grantExactReads, grantKeyScopedWrites } from '../utils/table-write-grants';
import { grantWriteAudit } from '../utils/write-audit-grants';
import { grantBrandGuardCheck } from '../utils/radar-brand-guard-grants';
import { INBOX_CLAIM_PARTITION } from '../utils/inbox-claims';
import { WORKSPACE_DESIGN_PREFIX, WORKSPACE_ID_PATTERN, WORKSPACE_RAW_LAYER_PREFIX } from './core-buckets';
import { grantWorkspaceVersionDeletes } from '../utils/workspace-object-deletes';
import { workspaceListingQueryStatement } from '../utils/workspace-listing-grant';
import {
  grantRequestWorkspace, grantWorkspaceAttributeRead, grantWorkspaceResolution, PLUGIN_ROW_KEY, PLUGIN_ROW_PARTITIONS,
} from '../utils/workspace-resolution-grants';
import { briefingApiWiring } from './briefing-worker';
import { grantImageModelProbe, grantWebSearchModelProbe } from './api-marketplace';
import { WEB_SEARCH_OFFERED_ENV, webSearchModelsInUse } from '../utils/web-search-models';
import { DESIGN_ICONS_NAME, DESIGN_ICONS_PREFIX, LOGO_PREVIEW_NAME, LOGO_PREVIEW_PREFIX } from './design-capture';
import { appVersion } from '../utils/connector-version';
import {
  DESIGN_INTEGRATIONS_PARAMETER_ENV, deploymentParameterEnvironment, deploymentParameterStatements,
} from '../utils/deployment-parameters';
import { corePolicyFor } from './api-core-policies';
import { grantSilverHistoryPut, grantWorkspaceSilverHistoryPut } from '../utils/silver-history-grants';
import { INBOUND_EMAIL_RULE_BASE_NAME, inboundEmailSettingsEnv } from '../utils/inbound-email';
import { decisionMailSettingsEnv } from './agent-decision-mail';
import { grantAgentMemoryLift } from './api-agent-memory-lift';

/**
 * The `_last_run` watermark keys the scrapers API reads (lambda/shared/connector_last_import.py `last_run_key`), the
 * deployment's and a workspace's (`WS#{ws}#…`): app reviews by app name, a review page by `target_{id}`, a web
 * scraper by `scraper_{id}`. Nothing else of voc-watermarks.
 */
/** The settings API role's customer-managed policy in VocCoreStack (api-core-policies.ts). */
const SETTINGS_API_CORE_POLICY_ID = 'SettingsApiCorePolicy';

export const LAST_RUN_WATERMARK_KEYS = [
  'app_reviews_ios#*_last_run', 'app_reviews_android#*_last_run', 'web_reviews#target_*_last_run', 'webscraper#scraper_*_last_run',
  // (8.00.00) one workspace id's, never `WS#*#…`, whose `*` also matches `#` (lib/stacks/core-buckets.ts)
  `WS#${WORKSPACE_ID_PATTERN}#app_reviews_ios#*_last_run`, `WS#${WORKSPACE_ID_PATTERN}#app_reviews_android#*_last_run`,
  `WS#${WORKSPACE_ID_PATTERN}#web_reviews#target_*_last_run`, `WS#${WORKSPACE_ID_PATTERN}#webscraper#scraper_*_last_run`,
] as const;

export interface DataLambdas {
  /** Every plugin manifest on disk (enabled or not) — the webhooks read the enabled subset. */
  allPlugins: PluginManifest[];
  /**
   * The ENABLED_SOURCES env value: a JSON array of the ids of the plugins that
   * are enabled in `pluginStatus` AND present under `plugins/`. The integrations
   * and logs handlers fan out over it (plus `manual_import`) when a request
   * names no source — `lambda/shared/enabled_sources.py`, issue #256.
   */
  enabledSourcesEnv: string;
  metricsLambda: lambda.Function;
  feedbackEditLambda: lambda.Function;
  integrationsLambda: lambda.Function;
  scrapersLambda: lambda.Function;
  /** The scrapers API's 15-minute assist twin (api-assist-workers.ts): same role, code and environment. */
  scrapersAssistWorker: lambda.Function;
  manualImportLambda: lambda.Function;
  /** The async parse worker: tells the parse job's starter when it ends (docs/realtime.md). */
  manualImportProcessorLambda: lambda.Function;
  settingsLambda: lambda.Function;
  /** The settings API's 15-minute assist twin. */
  settingsAssistWorker: lambda.Function;
}

/**
 * The deployment's shared plugin-credentials secret, read and written whole by a request naming no workspace, and the
 * environment naming it: on a deployment NOT on workspaces only (an existing one before its migration). On workspaces
 * there is none (8.00.00, G149/G151): no grant, no `SECRETS_ARN`, and such a request is refused, 409
 * `workspace_required` (lambda/shared/workspace_request.py).
 */
function grantSharedSecret(role: iam.Role, secretsArn: string | undefined): Record<string, string> {
  if (secretsArn === undefined) return {};
  // Read and written whole; DescribeSecret (8.00.00, G157): its versions' ids, no value, which a save checks before and
  // after its write so it never goes over another save (lambda/shared/shared_secret_writes.py). The save's lease
  // (LEASE#shared_secret, shared/leases.py) is a voc-aggregates PutItem each caller's role holds.
  role.addToPolicy(new iam.PolicyStatement({
    actions: ['secretsmanager:GetSecretValue', 'secretsmanager:PutSecretValue', 'secretsmanager:DescribeSecret'],
    resources: [secretsArn],
  }));
  return { SECRETS_ARN: secretsArn };
}

export function createDataLambdas(ctx: ApiStackContext): DataLambdas {
  const { stack, allowedOrigin, apiLayer, apiCode: createApiLambdaCode } = ctx;
  const {
    feedbackTable, aggregatesTable, jobsTable, kmsKey, rawDataBucket, processingQueueUrl, processingQueueArn,
    secretsArn, designIntegrationsParameterName,
  } = ctx.props;

  const { workspacesTable, userPool, radarTable } = ctx.props;

  // Metrics API
  const metricsRole = ctx.role('MetricsLambdaRole');
  // Read-only: the metrics routes never write (lib/customer-data-deletes.test.ts). (8.00.00, G148) Exactly the reads
  // they make, on both tables: GetItem, Query (the date windows and the indexes) and BatchGetItem (the urgent and
  // sampled items' hydration, metrics_handler.py; the cache versions, shared/data_version.py); never a Scan.
  grantExactReads(feedbackTable, metricsRole, ['GetItem', 'Query', 'BatchGetItem']);
  grantExactReads(aggregatesTable, metricsRole, ['GetItem', 'Query', 'BatchGetItem']);
  kmsKey.grantEncryptDecrypt(metricsRole);
  // A request's X-Workspace-Id (docs/multi-workspace.md): its membership read in voc-workspaces, a platform admin's
  // entry audited (AUDIT#WS#* puts only) and live-checked in Cognito, through the stack's one workspace-resolution
  // policy (lib/utils/workspace-resolution-grants.ts). The workspace's own partitions of voc-feedback and
  // voc-aggregates are in the read grants above.
  const metricsWorkspaceEnv = grantRequestWorkspace(workspacesTable, metricsRole, userPool);

  const metricsLambda = new lambda.Function(stack, 'MetricsApi', {
    functionName: ctx.uniqueName(METRICS_API_FUNCTION_BASE_NAME),
    runtime: lambda.Runtime.PYTHON_3_15,
    architecture: lambda.Architecture.ARM_64,
    handler: 'metrics_handler.lambda_handler',
    code: createApiLambdaCode('metrics_handler.py'),
    role: metricsRole,
    timeout: cdk.Duration.seconds(30),
    // Power Tuning 2026-10-06 pinned 1024; superseded 2026-10-18 (83.1 % p95 at 1024 MB → 1536); doubled
    // 2026-10-20 (74.9 % p95 at 1536 MB, lib/sizing/policy.ts)
    memorySize: 1769, // one vCPU 2026-10-23: single-threaded Python gains nothing above it (lib/sizing/policy.ts)
    environment: {
      FEEDBACK_TABLE: feedbackTable.tableName,
      AGGREGATES_TABLE: aggregatesTable.tableName,
      ALLOWED_ORIGIN: allowedOrigin,
      // GET /feedback/catalogue imports the writers' modules, which read the pipeline version at import.
      APP_VERSION: appVersion(),
      ...metricsWorkspaceEnv,
      POWERTOOLS_SERVICE_NAME: 'voc-metrics-api',
      LOG_LEVEL: 'INFO',
    },
    layers: [apiLayer],
    logGroup: ctx.logGroup('MetricsApiLogs', ctx.uniqueName(METRICS_API_FUNCTION_BASE_NAME)),
  });

  // Feedback Edit API — PUT /feedback/{id}/category (manual category
  // correction, from the UI or the assistant's approval-gated tool). Its own
  // Lambda so the feedback-table WRITE stays off every read path: the metrics
  // role above holds read-only access to feedback. Exactly the item actions
  // the handler calls — resolve by id (Query on gsi4-by-feedback-id), re-read
  // (GetItem), conditional in-place update (UpdateItem); never Put/Delete.
  // Aggregates read: the categories config and the caller's CATEGORY_ACCESS row.
  const feedbackEditRole = ctx.role('FeedbackEditLambdaRole');
  feedbackTable.grant(feedbackEditRole, 'dynamodb:GetItem', 'dynamodb:Query', 'dynamodb:UpdateItem');
  aggregatesTable.grant(feedbackEditRole, 'dynamodb:GetItem', 'dynamodb:Query');
  // The data_version bump after an edit (read-your-write for the read cache, docs/caching.md); an edit in a
  // workspace bumps the workspace's own (`WS#{one id}#METRIC#meta`).
  grantCacheVersionBump(aggregatesTable, feedbackEditRole, AGGREGATES_VERSION_PARTITION);
  grantWorkspaceCacheVersionBump(aggregatesTable, feedbackEditRole);
  // (8.00.00, G139) An edit's write audit row, the deployment's (a workspace's goes through the resolution policy).
  grantWriteAudit(aggregatesTable, feedbackEditRole);
  kmsKey.grantEncryptDecrypt(feedbackEditRole);
  // The review as it was before each edit (lambda/shared/silver_provenance.py): write-once Put under silver/ only,
  // and a workspace's review under one workspace's ws/{ws}/silver/.
  grantSilverHistoryPut(rawDataBucket, feedbackEditRole);
  grantWorkspaceSilverHistoryPut(rawDataBucket, feedbackEditRole);
  // A request's X-Workspace-Id, as the metrics API resolves it (lib/utils/workspace-resolution-grants.ts).
  const feedbackEditWorkspaceEnv = grantRequestWorkspace(workspacesTable, feedbackEditRole, userPool);

  const feedbackEditLambda = new lambda.Function(stack, 'FeedbackEditApi', {
    functionName: ctx.uniqueName(FEEDBACK_EDIT_API_FUNCTION_BASE_NAME),
    runtime: lambda.Runtime.PYTHON_3_15,
    architecture: lambda.Architecture.ARM_64,
    handler: 'feedback_edit_handler.lambda_handler',
    code: createApiLambdaCode('feedback_edit_handler.py'),
    role: feedbackEditRole,
    timeout: cdk.Duration.seconds(30),
    memorySize: 256,
    environment: {
      FEEDBACK_TABLE: feedbackTable.tableName,
      AGGREGATES_TABLE: aggregatesTable.tableName,
      // Where an edited review's previous version is kept (shared/silver_provenance.py). An edit stamps no
      // pipeline_version (the enrichment provenance stays), so the app release is not needed here.
      RAW_DATA_BUCKET: rawDataBucket.bucketName,
      ALLOWED_ORIGIN: allowedOrigin,
      ...feedbackEditWorkspaceEnv,
      POWERTOOLS_SERVICE_NAME: 'voc-feedback-edit-api',
      LOG_LEVEL: 'INFO',
    },
    layers: [apiLayer],
    logGroup: ctx.logGroup('FeedbackEditApiLogs', ctx.uniqueName('voc-feedback-edit-api')),
  });

  // Integrations API
  //
  // The plugin manifests are read here, at synth time, and the SECRET DEFAULTS
  // they declare are handed to the integrations handler as one env var. That
  // handler needs them for two things it cannot otherwise know: which sources
  // exist, and which stored values a human actually entered rather than
  // inherited from the deploy. `allPlugins`, not the enabled subset — this must
  // mirror what ingestion-stack's createApiSecrets() actually seeded, and that
  // seeds every plugin regardless of pluginStatus.
  const pluginsDir = path.join(__dirname, '../../plugins');
  const allPlugins = loadPlugins(pluginsDir);
  const pluginSecretDefaults = aggregateSecretsByPlugin(allPlugins);
  const enabledPlugins = getEnabledPlugins(allPlugins, ctx.props.enabledSources);
  const enabledSourcesEnv = JSON.stringify(enabledPlugins.map((p) => p.id));

  const integrationsRole = ctx.role('IntegrationsLambdaRole');
  const integrationsSharedSecretEnv = grantSharedSecret(integrationsRole, secretsArn);
  // A request's X-Workspace-Id (docs/multi-workspace.md; lambda/shared/workspace_request.py): its membership read,
  // a platform admin's entry audited and live-checked (lib/utils/workspace-resolution-grants.ts), and the
  // workspace's own parameters read and written (credentials, app connectors; decision 19). The deployment key,
  // unconditioned, for the shared secret it reads and writes (encrypted with it).
  const integrationsWorkspaceEnv = grantRequestWorkspace(workspacesTable, integrationsRole, userPool);
  // Radar's brand claims, R3a: an app connector or review page in a workspace may name only its own listed brand.
  grantWorkspaceRadarBrandListRead(radarTable, integrationsRole);
  // Run now in a workspace runs only a plugin the workspace enabled: its PLUGIN# row's key, read (7.14.00).
  grantWorkspaceAttributeRead(integrationsRole, workspacesTable, PLUGIN_ROW_KEY, PLUGIN_ROW_PARTITIONS);
  kmsKey.grantEncryptDecrypt(integrationsRole);
  const workspaceSecretsEnv = grantWorkspaceParametersReadWrite(
    stack, integrationsRole, ctx.prefixed(WORKSPACE_PARAMETER_BASE_PATH), kmsKey);
  // The enable/disable routes and GET /sources/status toggle and describe a
  // per-plugin schedule rule: grant exactly the rules VocIngestionStack creates
  // (every enabled plugin whose ingestor declares a schedule), by their resolved
  // names — no wildcard, so a disabled plugin's or another deployment's rule is
  // unreachable. DescribeRule on a source without a rule is AccessDenied, which
  // the handler reads as "not scheduled".
  const scheduleRuleArns = getPluginsWithIngestor(enabledPlugins)
    .filter((plugin) => Boolean(plugin.infrastructure.ingestor?.schedule))
    .map((plugin) => stack.formatArn({
      service: 'events',
      resource: 'rule',
      resourceName: ctx.uniqueName(`voc-ingest-${plugin.id}-schedule`),
    }));
  if (scheduleRuleArns.length > 0) {
    integrationsRole.addToPolicy(new iam.PolicyStatement({
      actions: ['events:EnableRule', 'events:DisableRule', 'events:DescribeRule'],
      resources: scheduleRuleArns,
    }));
  }
  // POST /sources/{source}/run invokes a per-plugin ingestor: grant exactly the
  // ingestors VocIngestionStack creates (every enabled plugin with an ingestor),
  // by their resolved names — no wildcard, so a disabled plugin's or another
  // deployment's function is unreachable (#234).
  const ingestorArns = getPluginsWithIngestor(enabledPlugins)
    .map((plugin) => functionArnByName(ctx, ctx.uniqueName(`voc-ingestor-${plugin.id}`)));
  if (ingestorArns.length > 0) {
    integrationsRole.addToPolicy(new iam.PolicyStatement({ actions: ['lambda:InvokeFunction'], resources: ingestorArns }));
  }

  const integrationsLambda = new lambda.Function(stack, 'IntegrationsApi', {
    ...snapStartFunctionProps(stack), // GET /sources/status cold start (lib/utils/snapstart.ts)
    functionName: ctx.uniqueName(INTEGRATIONS_API_FUNCTION_BASE_NAME),
    runtime: lambda.Runtime.PYTHON_3_15,
    architecture: lambda.Architecture.ARM_64,
    handler: 'integrations_handler.lambda_handler',
    code: createApiLambdaCode('integrations_handler.py'),
    role: integrationsRole,
    timeout: cdk.Duration.seconds(30),
    memorySize: 1769, // one vCPU 2026-10-23: single-threaded Python gains nothing above it (lib/sizing/policy.ts)
    // POST /sources/{source}/run and the enable/disable routes address a
    // PER-PLUGIN ingestor and schedule rule, so one fixed name will not do.
    // With no prefix the handler derives `{base}-{DEPLOY_ACCOUNT_ID}-{DEPLOY_REGION}`,
    // which is exactly uniqueName(); under a prefix that derivation would name a
    // function that does not exist (a ResourceNotFound the user experiences as
    // "the scraper runs but pulls no reviews"), so CDK hands down the resolved
    // PATTERNS instead, as it hands WEBSCRAPER_FUNCTION_NAME to the scrapers API.
    // Only on a prefixed deployment, so the default template stays as it was
    // (VocStack.prefixOnlyEnv).
    environment: { ...integrationsSharedSecretEnv, ALLOWED_ORIGIN: allowedOrigin, POWERTOOLS_SERVICE_NAME: 'voc-integrations-api', LOG_LEVEL: 'INFO', DEPLOY_ACCOUNT_ID: cdk.Aws.ACCOUNT_ID, DEPLOY_REGION: cdk.Aws.REGION, PLUGIN_SECRET_DEFAULTS: JSON.stringify(pluginSecretDefaults), PLUGIN_SECRET_KEYS: JSON.stringify(secretConfigKeysByPlugin(allPlugins)), ENABLED_SOURCES: enabledSourcesEnv, ...ctx.prefixOnlyEnv({
      INGESTOR_FUNCTION_NAME_PATTERN: ctx.uniqueNamePattern(`voc-ingestor-${SOURCE_PLACEHOLDER}`),
      INGEST_SCHEDULE_RULE_NAME_PATTERN: ctx.uniqueNamePattern(`voc-ingest-${SOURCE_PLACEHOLDER}-schedule`),
    }), AGGREGATES_TABLE: aggregatesTable.tableName, RADAR_TABLE: radarTable.tableName, ...integrationsWorkspaceEnv,
    ...workspaceSecretsEnv },
    layers: [apiLayer],
    logGroup: ctx.logGroup('IntegrationsApiLogs', ctx.uniqueName('voc-integrations-api')),
  });
  // SOURCE_RUN#<source> run rows, deployment-wide and a workspace's WS#{ws}#SOURCE_RUN#<source> (PutItem); a tripped
  // circuit is cleared by deleting its CIRCUIT#<plugin> row, or in a workspace its WS#{ws}#CIRCUIT#<plugin> row
  // (shared/plugin_circuit.py clear_circuit, the workspace segment one id), the only delete this role makes: the
  // ingestors' breaker rows, one list (lib/stacks/ingestion-roles.ts CIRCUIT_ROW_PARTITIONS). (8.00.00, G148) Exactly
  // the reads it makes: GetItem (a config, a run, a settings row), Query (run rows, shared/run_rows.py; the learned
  // methods, shared/web_review_methods.py) and BatchGetItem (every source's breaker in one read, shared/plugin_circuit.py
  // read_circuits); no Scan, and no ConditionCheckItem but the brand guard's below (its config transactions put only,
  // shared/plugin_configs.py).
  grantExactReads(aggregatesTable, integrationsRole, ['GetItem', 'Query', 'BatchGetItem'], ['PutItem']);
  // A workspace's app connector save checks its Radar brand guard (lib/utils/radar-brand-guard-grants.ts).
  grantBrandGuardCheck(aggregatesTable, integrationsRole);
  grantKeyScopedWrites(aggregatesTable, integrationsRole, ['DeleteItem'], CIRCUIT_ROW_PARTITIONS);
  // "Re-check methods" (DELETE /integrations/web_reviews/methods/{domain}): one site's learned-methods row, in the
  // deployment's WEB_REVIEWS#METHODS or the request's workspace's WS#{ws}#WEB_REVIEWS#METHODS only; while the plugin is
  // enabled. Its listing reads with the table's read grant above.
  // (the review-page plugin, `capabilities.connectors.kind`, never its id: TENETS.md tenet 5)
  if (enabledPlugins.some((plugin) => plugin.capabilities?.connectors?.kind === 'review_page')) {
    grantKeyScopedWrites(aggregatesTable, integrationsRole, ['DeleteItem'], WEB_REVIEW_METHOD_PARTITIONS);
  }

  // Scrapers API
  const scrapersRole = ctx.role('ScrapersLambdaRole');
  // SCRAPER_RUN#<id> run rows, deployment-wide and a workspace's WS#{ws}#SCRAPER_RUN#<id> (PutItem); no update, no delete.
  // The deployment key's encrypt and decrypt, unconditioned: the shared secret (off workspaces) and the tables it reaches.
  // (8.00.00, G148) Its reads: GetItem (a config or run row) and Query (run rows, shared/run_rows.py; the learned
  // methods); no BatchGetItem here (its one batch read is voc-watermarks', below), no Scan.
  grantExactReads(aggregatesTable, scrapersRole, ['GetItem', 'Query'], ['PutItem']);
  // A workspace's scraper save checks its Radar brand guard (lib/utils/radar-brand-guard-grants.ts).
  grantBrandGuardCheck(aggregatesTable, scrapersRole);
  // The shared secret off workspaces, with DescribeSecret for a save's version checks, as the integrations API's above
  // (its lease: the PutItem above).
  const scrapersSharedSecretEnv = grantSharedSecret(scrapersRole, secretsArn);
  kmsKey.grantEncryptDecrypt(scrapersRole);
  // X-Workspace-Id as the integrations API resolves it; a workspace's scraper configs are its WS#{ws}#PLUGIN_CONFIG
  // row in voc-aggregates (the PutItem above), its credentials its own parameters.
  const scrapersWorkspaceEnv = grantRequestWorkspace(workspacesTable, scrapersRole, userPool);
  // A scraper's run in a workspace needs the webscraper plugin enabled there: its PLUGIN# row's key, read (7.14.00).
  grantWorkspaceAttributeRead(scrapersRole, workspacesTable, PLUGIN_ROW_KEY, PLUGIN_ROW_PARTITIONS);
  const scrapersWorkspaceSecretsEnv = grantWorkspaceParametersReadWrite(
    stack, scrapersRole, ctx.prefixed(WORKSPACE_PARAMETER_BASE_PATH), kmsKey);
  // POST /scrapers/{id}/run invokes the webscraper ingestor by its exact name
  // (the same string handed down as WEBSCRAPER_FUNCTION_NAME).
  const webscraperFunctionName = ctx.uniqueName('voc-ingestor-webscraper');
  scrapersRole.addToPolicy(new iam.PolicyStatement({
    actions: ['lambda:InvokeFunction'],
    resources: [functionArnByName(ctx, webscraperFunctionName)],
  }));
  grantClaudeModels(scrapersRole, 'invoke');
  // When each connector and scraper last imported, scheduled or manual (GET /scrapers/connectors `last_import_at`,
  // GET /scrapers `last_run`; lambda/shared/connector_last_import.py): their `_last_run` watermarks only, by name
  // (voc-watermarks is VocCoreStack's), the deployment's and each workspace's keys (`WS#*`: which workspace is the
  // route's, read through the workspace layer in the request's scope). Read-only; the table's key is the stack's own,
  // which the role already uses.
  const watermarksTableName = ctx.uniqueName('voc-watermarks');
  scrapersRole.addToPolicy(new iam.PolicyStatement({
    sid: 'ScrapersLastImports', actions: ['dynamodb:BatchGetItem'],
    resources: [stack.formatArn({ service: 'dynamodb', resource: 'table', resourceName: watermarksTableName })],
    conditions: {
      'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': [...LAST_RUN_WATERMARK_KEYS] },
      Null: { 'dynamodb:LeadingKeys': 'false' },
    },
  }));
  // No Marketplace grant: the scrapers API invokes only allowlisted TEXT models,
  // never the Marketplace-listed image model (lib/stacks/api-marketplace.ts).

  // Assist jobs (POST /scrapers/analyze-url): the job row in the jobs table
  // (shared/assist_jobs.py — put, consistent get, conditional update only) and
  // the 15-minute twin that runs the model call.
  jobsTable.grant(scrapersRole, ...ASSIST_JOB_TABLE_ACTIONS);
  // Radar's brand claims, R3a: a scraper in a workspace may name only its own listed brand.
  grantWorkspaceRadarBrandListRead(radarTable, scrapersRole);
  const scrapersWorkerName = assistWorkerName(ctx, SCRAPERS_ASSIST_FUNCTION_BASE_NAME);
  grantAssistWorkerInvoke(ctx, scrapersRole, scrapersWorkerName);

  const scrapersProps: lambda.FunctionProps = {
    functionName: ctx.uniqueName(SCRAPERS_API_FUNCTION_BASE_NAME),
    runtime: lambda.Runtime.PYTHON_3_15,
    architecture: lambda.Architecture.ARM_64,
    handler: 'scrapers_handler.lambda_handler',
    code: createApiLambdaCode('scrapers_handler.py'),
    role: scrapersRole,
    // 120s headroom for large CSV uploads (batched SQS sends). The API
    // Gateway 29s integration limit is the real ceiling on sync uploads;
    // this just keeps the Lambda from dying before that.
    timeout: cdk.Duration.seconds(120),
    memorySize: 1536, // CPU-bound: memory buys vCPU; keep CPU <= 60% of the share
    environment: { ...scrapersSharedSecretEnv, AGGREGATES_TABLE: aggregatesTable.tableName, RADAR_TABLE: radarTable.tableName, WEBSCRAPER_FUNCTION_NAME: webscraperFunctionName, ALLOWED_ORIGIN: allowedOrigin, POWERTOOLS_SERVICE_NAME: 'voc-scrapers-api', LOG_LEVEL: 'INFO', JOBS_TABLE: jobsTable.tableName, [ASSIST_WORKER_ENV]: scrapersWorkerName,
      WATERMARKS_TABLE: watermarksTableName, ...scrapersWorkspaceEnv, ...scrapersWorkspaceSecretsEnv,
      // A run's plugin check (shared/workspace_plugin_settings.py plugin_is_enabled) reads the deployment's plugins.
      ENABLED_SOURCES: enabledSourcesEnv },
    layers: [apiLayer],
    logGroup: ctx.logGroup('ScrapersApiLogs', ctx.uniqueName('voc-scrapers-api')),
  };
  const scrapersLambda = new lambda.Function(stack, 'ScrapersApi', scrapersProps);
  // The twin keeps its own size: the 2026-10-18 raise was measured on the REST path (lib/sizing/policy.ts).
  const scrapersAssistWorker = createAssistWorker(ctx, 'ScrapersAssistWorker', { baseName: SCRAPERS_ASSIST_FUNCTION_BASE_NAME, apiProps: scrapersProps, memorySize: 1024 });


  // Manual Import API
  const manualImportRole = ctx.role('ManualImportLambdaRole');
  // MANUAL_IMPORT#<job> rows and import runs (shared/import_runs.py): Put + Update, no delete. In a workspace (7.67.00)
  // its runs are its WS#{ws}#IMPORT_RUN rows and its source profiles its own settings row, and (8.00.00) its paste
  // jobs its WS#{ws}#MANUAL_IMPORT rows (shared/manual_import_jobs.py), in the same grants.
  // (8.00.00, G148) Its reads: GetItem (a job, a run, a settings row) and Query (the import history,
  // shared/import_runs.py); its one batch read is voc-feedback's (a CSV dataset's rows, below), no Scan.
  grantExactReads(aggregatesTable, manualImportRole, ['GetItem', 'Query'], ['PutItem', 'UpdateItem']);
  kmsKey.grantEncryptDecrypt(manualImportRole);
  // A CSV dataset upload (issue #411, docs/csv-import.md) reads the rows it names to tell new,
  // changed and unchanged apart. Keyed reads only: no Scan/Query, no feedback write.
  feedbackTable.grant(manualImportRole, 'dynamodb:BatchGetItem');
  manualImportRole.addToPolicy(new iam.PolicyStatement({ actions: ['sqs:SendMessage'], resources: [processingQueueArn] }));
  // The async processor is invoked by its exact name (MANUAL_IMPORT_PROCESSOR_FUNCTION).
  const manualImportProcessorName = ctx.uniqueName('voc-manual-import-processor');
  manualImportRole.addToPolicy(new iam.PolicyStatement({ actions: ['lambda:InvokeFunction'], resources: [functionArnByName(ctx, manualImportProcessorName)] }));
  // Write-only under raw/ (IAM-1): archives go to raw/<source>/, raw/manual_import/, raw/csv_upload/ and
  // raw/json_upload/ (shared/ingest_archive.py, this handler). No read and no delete: only voc-retention deletes.
  rawDataBucket.grantPut(manualImportRole, 'raw/*');
  // An import in a workspace (7.67.00, docs/import-wizard.md) keeps the same archives under that workspace's own bronze
  // layer, ws/{one workspace id}/raw/ (shared/raw_versions.py raw_root), write-once by the bucket's policy.
  rawDataBucket.grantPut(manualImportRole, `${WORKSPACE_RAW_LAYER_PREFIX}*`);
  // X-Workspace-Id (7.67.00) as the scrapers API resolves it: the stack's one workspace-resolution policy (membership
  // reads, a platform admin's entry audited) and the live platform-admin check in Cognito.
  const manualImportWorkspaceEnv = grantRequestWorkspace(workspacesTable, manualImportRole, userPool);
  // Radar's brand claims, R3a: an upload in a workspace may name only its own listed brand.
  grantWorkspaceRadarBrandListRead(radarTable, manualImportRole);
  // CSV/JSON/confirm apply the source's PII policy before archive + queue.
  manualImportRole.addToPolicy(piiDetectionStatement());

  const manualImportLambda = new lambda.Function(stack, 'ManualImportApi', {
    functionName: ctx.uniqueName('voc-manual-import-api'),
    runtime: lambda.Runtime.PYTHON_3_15,
    architecture: lambda.Architecture.ARM_64,
    handler: 'manual_import_handler.lambda_handler',
    code: createApiLambdaCode('manual_import_handler.py'),
    role: manualImportRole,
    timeout: cdk.Duration.seconds(30),
    memorySize: 1024, // CPU-bound: memory buys vCPU; keep CPU <= 60% of the share
    environment: {
      AGGREGATES_TABLE: aggregatesTable.tableName,
      RADAR_TABLE: radarTable.tableName,
      FEEDBACK_TABLE: feedbackTable.tableName,
      PROCESSING_QUEUE_URL: processingQueueUrl,
      RAW_DATA_BUCKET: rawDataBucket.bucketName,
      MANUAL_IMPORT_PROCESSOR_FUNCTION: manualImportProcessorName,
      // The connector-version on every raw object this Lambda writes (shared/raw_versions.py).
      APP_VERSION: appVersion(),
      ...PII_REDACTION_ENV,
      ...manualImportWorkspaceEnv,
      ALLOWED_ORIGIN: allowedOrigin,
      POWERTOOLS_SERVICE_NAME: 'voc-manual-import-api',
      LOG_LEVEL: 'INFO',
    },
    layers: [apiLayer],
    logGroup: ctx.logGroup('ManualImportApiLogs', ctx.uniqueName('voc-manual-import-api')),
  });

  // Manual Import Processor (async)
  const manualImportProcessorRole = ctx.role('ManualImportProcessorRole');
  // Updates its MANUAL_IMPORT#<job> row only (a workspace's WS#{ws}#MANUAL_IMPORT / JOB#<job>, shared/manual_import_jobs.py).
  // (8.00.00, G148) Its one read: GetItem (the job row; the model settings and the model check's row,
  // shared/model_config.py, shared/model_check.py); no Query, no batch read, no Scan.
  grantExactReads(aggregatesTable, manualImportProcessorRole, ['GetItem'], ['UpdateItem']);
  kmsKey.grantEncryptDecrypt(manualImportProcessorRole);
  grantClaudeModels(manualImportProcessorRole, 'invoke');

  const manualImportProcessorLambda = new lambda.Function(stack, 'ManualImportProcessor', {
    functionName: manualImportProcessorName,
    runtime: lambda.Runtime.PYTHON_3_15,
    architecture: lambda.Architecture.ARM_64,
    handler: 'manual_import_processor.lambda_handler',
    code: createApiLambdaCode('manual_import_processor.py'),
    role: manualImportProcessorRole,
    timeout: cdk.Duration.minutes(5),
    memorySize: 1024,
    // Default async retries kept (bounded, idempotent work); only the
    // exhausted invocation is recorded (#253, ctx.asyncFailureDestination).
    onFailure: ctx.asyncFailureDestination,
    environment: { AGGREGATES_TABLE: aggregatesTable.tableName, POWERTOOLS_SERVICE_NAME: 'voc-manual-import-processor', LOG_LEVEL: 'INFO' },
    layers: [apiLayer],
    logGroup: ctx.logGroup('ManualImportProcessorLogs', ctx.uniqueName('voc-manual-import-processor')),
  });

  // Settings API
  const settingsRole = ctx.role('SettingsLambdaRole');
  // Settings rows, jobs, the erasure lock (conditional PutItem): Put + Update. Its deletes: the morning-brief
  // subscriber row (BRIEFSUB / USER#<sub>, shared/briefing_subscription.py) when a user turns the brief off, and a
  // workspace inbox's claim of its address (E1, EMAIL_INBOX#{local} / META, shared/workspace_routing.py release_inbox,
  // conditional on the row naming the workspace) when its admins turn it off. Its put is the PutItem above.
  // (8.00.00, G148) Its reads: GetItem (settings rows, jobs, locks) and Query (erasure and reprocess jobs, briefs,
  // import runs); no BatchGetItem (the cache versions' batch read is the read routes' of shared/response_cache.py,
  // which the settings routes do not use), no Scan.
  grantExactReads(aggregatesTable, settingsRole, ['GetItem', 'Query'], ['PutItem', 'UpdateItem']);
  grantKeyScopedWrites(aggregatesTable, settingsRole, ['DeleteItem'], ['BRIEFSUB', INBOX_CLAIM_PARTITION]);
  kmsKey.grantEncryptDecrypt(settingsRole);
  // POST /settings/categories/reprocess starts the worker asynchronously.
  const categoryReprocessFunctionName = ctx.uniqueName(CATEGORY_REPROCESS_FUNCTION_BASE_NAME);
  // POST /settings/erasure starts an erasure job on the retention worker
  // (VocProcessingStack) the same way: async invoke by deterministic name.
  const retentionFunctionName = ctx.uniqueName(RETENTION_FUNCTION_BASE_NAME);
  // (8.00.00, G135) POST /settings/aggregates/rebuild starts the counters' rebuild (VocProcessingStack) the same way.
  const aggregatesRebuildFunctionName = ctx.uniqueName(AGGREGATES_REBUILD_FUNCTION_BASE_NAME);
  // ... and assist jobs plus the design-reference refresh run on the settings
  // assist twin (settings_handler: ASSIST_WORKER_FUNCTION). The API function no
  // longer invokes itself. Every ARN is built by name: grantInvoke() on a
  // function sharing this role would make the role depend on the function that
  // depends on the role.
  const settingsFunctionName = ctx.uniqueName(SETTINGS_API_FUNCTION_BASE_NAME);
  // Live-website design references are read by voc-design-capture (VocIngestionStack, deployed first).
  const designCaptureFunctionName = ctx.uniqueName(DESIGN_CAPTURE_FUNCTION_BASE_NAME);
  // (8.00.00) A form report's AI summary reads the stored answers through the forms API, as its starter
  // (lambda/shared/forms_report_answers.py): synchronously, by name (the same stack).
  const feedbackFormFunctionName = ctx.uniqueName(FEEDBACK_FORM_API_FUNCTION_BASE_NAME);
  const settingsWorkerName = assistWorkerName(ctx, SETTINGS_ASSIST_FUNCTION_BASE_NAME);
  // (8.00.00) The invokes and the deployment's design-tool tokens are in the role's
  // customer-managed policy in VocCoreStack (api-core-policies.ts: every ARN a deterministic name or a VocCoreStack
  // resource), off its inline policy, which was past the 70% size check (api-stack-mcp.test.ts).
  const settingsCore = corePolicyFor(ctx, settingsRole, SETTINGS_API_CORE_POLICY_ID,
    'The settings API\'s invokes of its workers and its design-tool tokens\' parameter');
  settingsCore.addStatements(new iam.PolicyStatement({
    actions: ['lambda:InvokeFunction'],
    resources: [categoryReprocessFunctionName, retentionFunctionName, settingsWorkerName, designCaptureFunctionName,
      aggregatesRebuildFunctionName, feedbackFormFunctionName].map((resourceName) => functionArnByName(ctx, resourceName)),
  }));
  // Assist jobs (category generation):
  // the job row in the jobs table (shared/assist_jobs.py).
  jobsTable.grant(settingsRole, ...ASSIST_JOB_TABLE_ACTIONS);
  // (stream: Check tools on the chat surface calls ConverseStream, as the assistant does: shared/model_capacity.py
  // _streamed_tool_call, 7.66.00)
  grantClaudeModels(settingsRole, 'stream');
  // POST /settings/model/test and GET /settings/model/capacity read the account's
  // Bedrock tokens-per-minute quotas (shared/model_capacity.py). Read-only, and
  // ListServiceQuotas supports no resource-level permission, hence `*`.
  settingsRole.addToPolicy(new iam.PolicyStatement({
    actions: ['servicequotas:ListServiceQuotas'],
    resources: ['*'],
  }));
  // A stored reading is refreshed quota by quota (shared/model_quota_store.py): read-only, Bedrock quotas only.
  settingsRole.addToPolicy(new iam.PolicyStatement({
    actions: ['servicequotas:GetServiceQuota'],
    resources: [`arn:${cdk.Aws.PARTITION}:servicequotas:${cdk.Aws.REGION}:${cdk.Aws.ACCOUNT_ID}:bedrock/*`],
  }));
  acknowledgeNag(settingsRole, serviceQuotasReadSuppressions);
  // Administration → AI models → Image generation: test call, access status, Marketplace (api-marketplace.ts).
  grantImageModelProbe(settingsRole);
  // Administration → AI models → Review pages: Bedrock web search (the GPT models' surface): its Test, only while
  // an enabled plugin reads with those models; the same fact offers the surface (WEB_SEARCH_MODELS_OFFERED below).
  const webSearchModels = webSearchModelsInUse(ctx.stack, enabledPlugins);
  if (webSearchModels) grantWebSearchModelProbe(settingsRole);
  // Design system (docs/company-context.md): the deployment's Figma/GitHub tokens are written by
  // PUT /settings/design-system/integrations and read only by the reference refresh — never returned to a caller.
  // Their SSM SecureString since 8.00.00 (G151): GetParameter and PutParameter on that one name, the key's Decrypt and
  // Encrypt through SSM for it alone (exact statements, not a construct grant: the same KMS key-policy cycle as the
  // CDN signing key's).
  settingsCore.addStatements(...deploymentParameterStatements(stack, kmsKey, designIntegrationsParameterName, 'readWrite'));
  const deploymentTokensEnv = deploymentParameterEnvironment(kmsKey, 'readWrite');
  // A workspace's own Figma/GitHub tokens (company context per workspace, part 2b): its credentials parameter
  // `/voc/ws/{ws}/credentials/_design_tools`, never the deployment's secret (lambda/api/settings_handler.py
  // `_workspace_tokens`, `_save_workspace_tokens`).
  const designToolsEnv = grantWorkspaceDesignToolsReadWrite(
    stack, settingsRole, ctx.prefixed(WORKSPACE_PARAMETER_BASE_PATH), kmsKey);
  // Design-system uploads (screenshots/HTML via presigned PUT, the logo) under
  // company-context/ only. Read + put; removing a reference archives it and keeps
  // the uploaded object (keep-all) — only its read copies are deleted (below).
  rawDataBucket.grantRead(settingsRole, 'company-context/*');
  rawDataBucket.grantPut(settingsRole, 'company-context/*');
  // The ONE delete: archiving a reference removes the copies made when it was read (its logo PREVIEW and
  // sanitised SVG, and its copied icons; shared/design_logo.py delete_previews), every version of them
  // (lib/utils/workspace-object-deletes.ts), the deployment's and, since part 2b, a tenant workspace's under its own
  // `ws/{ws}/company-context/design/` (one id in the pattern). Nothing else under either is deleted (keep-all).
  grantWorkspaceVersionDeletes(rawDataBucket, settingsRole, [
    `${LOGO_PREVIEW_PREFIX}*`, `${DESIGN_ICONS_PREFIX}*`,
    `${WORKSPACE_DESIGN_PREFIX}${LOGO_PREVIEW_NAME}*`, `${WORKSPACE_DESIGN_PREFIX}${DESIGN_ICONS_NAME}*`,
  ]);
  // A tenant workspace's design objects (company context per workspace, part 2a): read and put under its own
  // `ws/{ws}/company-context/design/`, the keys the code builds from the resolved workspace (lambda/shared/
  // design_assets.py `design_prefix`). One statement, the object actions only: the bucket listing and the bucket key's
  // encrypt / decrypt come with the `company-context/*` grants above.
  settingsRole.addToPolicy(new iam.PolicyStatement({
    actions: ['s3:GetObject', 's3:PutObject'],
    resources: [rawDataBucket.arnForObjects(`${WORKSPACE_DESIGN_PREFIX}*`)],
  }));
  // The morning brief (docs/briefing.md): Refresh queues, the caller's own email subscription.
  const briefing = briefingApiWiring(stack, ctx.uniqueName, kmsKey, ctx.props.userPool);
  briefing.grant(settingsRole);
  // PUT /settings/appearance is a platform admin's (the deployment's one colour scheme, docs/multi-workspace.md):
  // the live check reads the caller's groups and account (lambda/shared/platform_admin_gate.py), in the pool
  // `USER_POOL_ID` names (set with the briefing environment below).
  // The same live check lets a platform admin enter a workspace (the resolved-problems routes act in the caller's
  // workspace, lambda/shared/request_workspace.py): the membership reads and the entry's audit row. The erasure
  // routes (POST and GET /settings/erasure, lambda/shared/erasure_scope.py) resolve X-Workspace-Id through the same
  // policy for a member admin only (no platform-admin entry); the job's deletes stay voc-retention's.
  ctx.props.userPool.grant(settingsRole, 'cognito-idp:AdminListGroupsForUser', 'cognito-idp:AdminGetUser');
  const workspaceResolutionEnv = grantWorkspaceResolution(ctx.props.workspacesTable, settingsRole);
  // (8.00.00, review retention-06 #1) PUT /settings/retention-windows asks whether any workspace exists (a live
  // platform admin from then on): the workspaces' listing, that one partition (lambda/shared/retention_windows_routes.py).
  // voc-workspaces is VocCoreStack's, so the Query sits in the role's VocCoreStack policy, off the inline policy's 70%
  // size check (memory-agents-stack.test.ts); that policy's description stays as it is (a new one replaces the policy).
  settingsCore.addStatements(workspaceListingQueryStatement(ctx.props.workspacesTable, 'QueryWorkspaceListing'));
  // (8.00.00) POST /settings/erasure/agent-memory-lift: key reads and the lift's put in voc-engineering only.
  const agentMemoryLiftEnv = grantAgentMemoryLift(settingsRole, ctx.props.engineeringTable);

  const settingsProps: lambda.FunctionProps = {
    functionName: settingsFunctionName,
    runtime: lambda.Runtime.PYTHON_3_15,
    architecture: lambda.Architecture.ARM_64,
    handler: 'settings_handler.lambda_handler',
    code: createApiLambdaCode('settings_handler.py'),
    role: settingsRole,
    timeout: cdk.Duration.seconds(30),
    // Power Tuning 2026-10-06 pinned 512; superseded 2026-10-18 (96.4 % p95 at 512 MB); 2026-11-10: 86.2 % at
    // 1024 MB → one vCPU (lib/sizing/policy.ts POWER_TUNED raisedAgain)
    memorySize: 1769, // CPU-bound: memory buys vCPU; keep CPU <= 60% of the share
    environment: {
      AGGREGATES_TABLE: aggregatesTable.tableName,
      ...workspaceResolutionEnv,
      ...agentMemoryLiftEnv,
      // The category reprocess worker lives in VocProcessingStack. Named, not
      // imported: the deterministic physical name needs no cross-stack export,
      // and this stack already deploys after Processing.
      CATEGORY_REPROCESS_FUNCTION: categoryReprocessFunctionName,
      RETENTION_FUNCTION: retentionFunctionName,
      AGGREGATES_REBUILD_FUNCTION: aggregatesRebuildFunctionName,
      DESIGN_CAPTURE_FUNCTION: designCaptureFunctionName,
      FEEDBACK_FORM_FUNCTION: feedbackFormFunctionName,
      [DESIGN_INTEGRATIONS_PARAMETER_ENV]: designIntegrationsParameterName,
      ...deploymentTokensEnv,
      ...designToolsEnv,
      RAW_DATA_BUCKET: rawDataBucket.bucketName,
      ALLOWED_ORIGIN: allowedOrigin,
      POWERTOOLS_SERVICE_NAME: 'voc-settings-api',
      LOG_LEVEL: 'INFO',
      JOBS_TABLE: jobsTable.tableName,
      [ASSIST_WORKER_ENV]: settingsWorkerName,
      [WEB_SEARCH_OFFERED_ENV]: webSearchModels ? 'true' : 'false',
      ...briefing.environment,
      // (G258) `PUT /settings/my-decision-email` saves only with -c emailFrom (agent-decision-mail.ts).
      ...decisionMailSettingsEnv(stack.node),
      // Settings → Email inbox (docs/email-intake.md); nothing when the inbox is off.
      ...inboundEmailSettingsEnv(stack.node, () => ctx.uniqueName(INBOUND_EMAIL_RULE_BASE_NAME)),
    },
    layers: [apiLayer],
    logGroup: ctx.logGroup('SettingsApiLogs', ctx.uniqueName('voc-settings-api')),
  };
  const settingsLambda = new lambda.Function(stack, 'SettingsApi', settingsProps);
  // The twin keeps its own size: the 2026-10-18 raise was measured on the REST path (lib/sizing/policy.ts).
  const settingsAssistWorker = createAssistWorker(ctx, 'SettingsAssistWorker', { baseName: SETTINGS_ASSIST_FUNCTION_BASE_NAME, apiProps: settingsProps, memorySize: 512 });

  return {
    allPlugins, enabledSourcesEnv, metricsLambda, feedbackEditLambda, integrationsLambda, scrapersLambda, manualImportLambda, settingsLambda,
    scrapersAssistWorker, settingsAssistWorker, manualImportProcessorLambda,
  };
}
