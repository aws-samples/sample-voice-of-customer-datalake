import * as cdk from 'aws-cdk-lib';
import * as lambda from 'aws-cdk-lib/aws-lambda';
import * as dynamodb from 'aws-cdk-lib/aws-dynamodb';
import * as kms from 'aws-cdk-lib/aws-kms';
import * as iam from 'aws-cdk-lib/aws-iam';
import * as events from 'aws-cdk-lib/aws-events';
import * as targets from 'aws-cdk-lib/aws-events-targets';
import * as secretsmanager from 'aws-cdk-lib/aws-secretsmanager';
import * as sqs from 'aws-cdk-lib/aws-sqs';
import * as s3 from 'aws-cdk-lib/aws-s3';
import * as s3n from 'aws-cdk-lib/aws-s3-notifications';
import { createPrivateVersionedBucket } from './core-buckets';
import * as logs from 'aws-cdk-lib/aws-logs';
import { LOG_RETENTION } from '../utils/log-retention';
import * as path from 'path';
import { Construct } from 'constructs';
import {
  loadPlugins,
  getEnabledPlugins,
  aggregateSecrets,
  getPluginsWithIngestor,
  getPluginsWithS3Trigger,
  capitalize,
  pluginDirectoryIds,
  type PluginManifest,
} from '../plugin-loader';
import { acknowledgeNagOnResource } from '../utils/nag-ack';
import { pluginVersion } from '../utils/connector-version';
import { apiSecretsSuppressions, retiredSecretSuppressions } from '../utils/nag-suppressions';
import { dataProtectionOf } from '../utils/data-protection';
import { isFreshWorkshop } from '../utils/fresh-workshop';
import { workspacesNativeOf } from '../utils/workspaces-native';
import { dependencyLayer } from '../utils/dependency-layers';
import { rootPluginAssetExcludes } from '../utils/lambda-asset-excludes';
import { pythonLambdaAsset } from '../utils/python-lambda-asset';
import { PII_REDACTION_ENV } from '../utils/pii-redaction';
import { grantRealtimePublish, type RealtimePublishing } from '../utils/realtime';
import { VocStack, VocStackProps } from '../utils/voc-stack';
import {
  EMAIL_INTAKE_DLQ_BASE_NAME, INGEST_SCHEDULE_DLQ_BASE_NAME, PROCESSING_DLQ_BASE_NAME, ingestorFunctionBaseName,
} from './dlq-alarms';
import { createScheduleDeadLetterQueue } from './ingestion-schedule-dlq';
import { createProcessingQueues } from './ingestion-processing-queue';
import { IngestorRoles } from './ingestion-roles';
import { grantRefusedUploadHandling } from './ingestion-import-plugin-check';
import { LazyIngestorBrowser, WEB_REVIEWS_BROWSER_BASE_NAME } from './ingestion-browser';
import { createEmailIntake } from './email-intake';
import { INBOUND_EMAIL_BUCKET_BASE_NAME } from './retention-email-copies';
import { createDesignCapture } from './design-capture';
import { DESIGN_CAPTURE_FUNCTION_BASE_NAME, INGESTOR_SERVICE_NAME } from '../utils/function-names';
import { INBOUND_EMAIL_RULE_BASE_NAME, inboundEmailConfig } from '../utils/inbound-email';
import { WORKSPACE_PARAMETER_BASE_PATH, workspaceParameterEnv } from '../utils/workspace-secrets';
import { agentCoreName } from '../utils/naming';

/**
 * S3-import staging bucket retention. Noncurrent versions are recoverable for a
 * week (a mistaken overwrite/delete noticed after a weekend can still be
 * undone), then purged so versioning never grows storage unboundedly; abandoned
 * multipart parts are dropped after a day (S3 cost best practice).
 */
export const IMPORT_NONCURRENT_VERSION_DAYS = 7;
/** A staged import file (and its `processed/` copy) is deleted this many days after upload. */
export const IMPORT_STAGED_EXPIRATION_DAYS = 90;
export const IMPORT_ABORT_MULTIPART_DAYS = 1;
/**
 * The object tag (value `true`) of an archived import file outside the root `processed/`: a workspace's
 * `ws/{ws}/processed/` copy. A lifecycle prefix takes no wildcard, so its Glacier move keys on this tag, which the
 * migration's copy step sets (scripts/workspaces/migration_objects.py `ARCHIVED_TAG`).
 */
export const IMPORT_ARCHIVED_TAG = 'voc-import-archived';
/** Days after upload an archived import file moves to Glacier (the root `processed/` and the tagged copies). */
export const IMPORT_ARCHIVE_GLACIER_DAYS = 30;

/**
 * Scheduled-ingestion delivery (#253). EventBridge invokes the ingestor
 * asynchronously, so these govern only DELIVERY (throttled or unreachable
 * Lambda), not the ingestor's own errors. An event older than an hour is
 * superseded by later ticks of the same 1–30 minute schedule, and ingestion is
 * watermark-driven, so retrying it longer buys nothing.
 */
export const SCHEDULE_TARGET_RETRY_ATTEMPTS = 2;
export const SCHEDULE_TARGET_MAX_EVENT_AGE = cdk.Duration.hours(1);

/**
 * The env var naming the import bucket on an S3-triggered ingestor
 * (plugins/s3_import/ingestor/handler.py IMPORT_BUCKET): records for any other bucket are skipped.
 */
export const S3_IMPORT_BUCKET_ENV = 'S3_IMPORT_BUCKET';

/** Enforce SSL/TLS for queue access: deny every SQS action over plain HTTP. */
function denyInsecureTransport(queue: sqs.Queue): void {
  queue.addToResourcePolicy(new iam.PolicyStatement({
    sid: 'DenyInsecureTransport',
    effect: iam.Effect.DENY,
    principals: [new iam.AnyPrincipal()],
    actions: ['sqs:*'],
    resources: [queue.queueArn],
    conditions: {
      Bool: { 'aws:SecureTransport': 'false' },
    },
  }));
}

export interface VocIngestionStackProps extends VocStackProps {
  watermarksTable: dynamodb.Table;
  aggregatesTable: dynamodb.Table;
  /** voc-workspaces (VocCoreStack): the scheduled tick reads the workspaces that enabled a plugin (`PLUGIN#` rows), and
   *  every run in a workspace its `META` status. */
  workspacesTable: dynamodb.ITable;
  /** voc-idempotency (VocCoreStack): the scheduled tick's claim, so a retried delivery fans out no second time. */
  idempotencyTable: dynamodb.ITable;
  rawDataBucket: s3.Bucket;
  accessLogsBucket: s3.Bucket;
  kmsKey: kms.Key;
  config: {
    brandName: string;
    enabledSources: string[];
  };
  /** The app's CloudFront domain (VocCoreStack); the S3 import bucket's CORS allows it. */
  frontendDomain: string;
  /** VocCoreStack's Event API (core-realtime.ts): ingestors with `jobNotices` publish on `jobs`. */
  realtime: RealtimePublishing;
}

export class VocIngestionStack extends VocStack {
  public readonly ingestionLambdas: Map<string, lambda.Function> = new Map();
  public readonly processingQueue: sqs.Queue;
  /** The deployment's shared plugin-credentials secret, on a deployment NOT on workspaces only (an existing one before
   *  its migration); undefined on workspaces (8.00.00, G149/G151), where every plugin reads its workspace's own
   *  parameters and no role holds a grant on the secret. */
  public readonly secretsArn?: string;
  public readonly s3ImportBucket: s3.Bucket;

  // Built in the constructor once the grant targets exist (see ingestion-roles.ts).
  private ingestorRoles!: IngestorRoles;
  /** What a scheduled ingestor's tick claims itself with: voc-idempotency (IDEMPOTENCY_TABLE). Every ingestor has
   *  voc-workspaces (WORKSPACES_TABLE) in its common environment. */
  private scheduledTickEnv!: Record<string, string>;

  // Created on first use, so a deployment with no scheduled plugin gets no
  // queue it never writes to. Encrypted with the Core key (`scheduleDlqKey`).
  private scheduleDlq?: sqs.Queue;
  private readonly scheduleDlqKey: kms.IKey;
  /** VocCoreStack's Event API: where an ingestor with `jobNotices` publishes (docs/realtime.md). */
  private readonly realtime: RealtimePublishing;
  /** The browser plugins' browser (ingestion-browser.ts), made on first use: none without such a plugin. */
  private readonly browser: LazyIngestorBrowser;

  constructor(scope: Construct, id: string, props: VocIngestionStackProps) {
    super(scope, id, props);

    const {
      watermarksTable, aggregatesTable, workspacesTable, idempotencyTable, rawDataBucket, accessLogsBucket, kmsKey, config,
    } = props;
    this.scheduleDlqKey = kmsKey;
    this.realtime = props.realtime;
    this.browser = new LazyIngestorBrowser(this, () => agentCoreName(this.uniqueName(WEB_REVIEWS_BROWSER_BASE_NAME)));



    // Load plugins from manifests
    const pluginsDir = path.join(__dirname, '../../plugins');
    const allPlugins = loadPlugins(pluginsDir);
    const enabledPlugins = getEnabledPlugins(allPlugins, config.enabledSources);

    // CORS allowed origins
    // The CloudFront domain from VocCoreStack (bin/voc-datalake.ts); there is no context override.
    const corsAllowedOrigins = this.buildCorsOrigins(props.frontendDomain);

    // S3 Import Bucket
    this.s3ImportBucket = this.createS3ImportBucket(kmsKey, accessLogsBucket, corsAllowedOrigins);

    // The deployment's shared API-credentials secret, aggregated from all plugins: on a deployment NOT on workspaces
    // (`-c workspacesNative` off: an existing deployment before its migration) the integrations API writes it, the
    // webhooks and an ingestor's deployment-wide run read it; a run in a workspace reads that workspace's own
    // parameters of its plugin instead (docs/multi-workspace.md, decision 19). On workspaces (8.00.00, G149/G151) it
    // is retired: no role reads or writes it, no Lambda is told its ARN, and it stays one release only for the
    // deployed stacks that import its ARN (`retired`); a fresh Workshop Studio deployment on workspaces, which no
    // deployed stack imports from, builds none (lib/utils/fresh-workshop.ts).
    const workspacesNative = workspacesNativeOf(this);
    const sharedSecret = workspacesNative && isFreshWorkshop(this) ? undefined
      : this.createApiSecrets(allPlugins, kmsKey, workspacesNative);
    const apiSecrets = workspacesNative ? undefined : sharedSecret;
    // The workspaces' parameters' base path (`voc/ws`, `<prefix>-voc/ws`): their first save in a workspace makes them.
    const workspaceParameterBasePath = this.prefixed(WORKSPACE_PARAMETER_BASE_PATH);

    // DLQ and Processing Queue (ingestion-processing-queue.ts)
    const { queue: processingQueue, dlq } = createProcessingQueues(this, {
      queueName: this.uniqueName('voc-processing-queue'), dlqName: this.uniqueName(PROCESSING_DLQ_BASE_NAME),
      key: kmsKey, denyInsecureTransport,
    });
    this.processingQueue = processingQueue;

    // Ingestor execution roles: shared, or dedicated where a plugin needs Bedrock or a schedule
    this.ingestorRoles = new IngestorRoles(this, {
      watermarksTable, aggregatesTable, workspacesTable, idempotencyTable, processingQueue: this.processingQueue,
      rawDataBucket, kmsKey,
      apiSecrets, workspaceParameterBasePath, uniqueName: (baseName) => this.uniqueName(baseName),
    });

    // Common environment variables
    // Every ingestor reads voc-workspaces (WORKSPACES_TABLE): a run in a workspace checks its META status first, and
    // a scheduled one's tick also lists the workspaces that enabled the plugin.
    const commonEnv = {
      ...this.buildCommonEnv(watermarksTable, rawDataBucket, apiSecrets, workspaceParameterBasePath, config),
      WORKSPACES_TABLE: workspacesTable.tableName,
    };
    this.scheduledTickEnv = { IDEMPOTENCY_TABLE: idempotencyTable.tableName };

    // Lambda Layer for common dependencies
    const dependenciesLayer = this.createDependenciesLayer();

    // Create Lambda functions for each enabled plugin with ingestor.
    // Sibling excludes derive from DISK, not the loader (see pluginDirectoryIds).
    const allPluginIds = pluginDirectoryIds(pluginsDir);
    const ingestorPlugins = getPluginsWithIngestor(enabledPlugins);
    for (const plugin of ingestorPlugins) {
      this.createIngestorLambda(
        plugin,
        commonEnv,
        dependenciesLayer,
        aggregatesTable,
        allPluginIds
      );
    }

    // Setup S3 triggers for plugins that need them
    const s3TriggerPlugins = getPluginsWithS3Trigger(enabledPlugins);
    for (const plugin of s3TriggerPlugins) {
      this.setupS3Trigger(plugin, workspacesTable, enabledPlugins.map((enabled) => enabled.id));
    }

    // Live-website design references (docs/company-context.md): one page in the managed browser.
    const designCapture = createDesignCapture(this, {
      aggregatesTable, workspacesTable, rawDataBucket, kmsKey, layer: dependenciesLayer, allPluginIds,
      functionName: this.uniqueName(DESIGN_CAPTURE_FUNCTION_BASE_NAME),
      logGroupName: this.uniqueName(`/aws/lambda/${DESIGN_CAPTURE_FUNCTION_BASE_NAME}`),
    });
    // 8.00.00: a capture tells whoever started it that it ended, on `jobs` (shared/design_references.py
    // `notify_reference_read`, docs/realtime.md): the page re-reads at once instead of polling every 5 s.
    grantRealtimePublish(this.realtime, 'jobs', [designCapture]);

    // The email inbox: only with -c inboundEmailDomain (docs/email-intake.md)
    this.createEmailInbox({ watermarksTable, aggregatesTable, workspacesTable, accessLogsBucket, rawDataBucket, kmsKey, layer: dependenciesLayer });

    // Expose secrets ARN for other stacks (none on workspaces)
    this.secretsArn = apiSecrets?.secretArn;

    // Outputs
    if (sharedSecret) new cdk.CfnOutput(this, 'ApiSecretsArn', { value: sharedSecret.secretArn });
    new cdk.CfnOutput(this, 'ProcessingQueueUrl', { value: this.processingQueue.queueUrl });
    new cdk.CfnOutput(this, 'DLQUrl', { value: dlq.queueUrl });
    new cdk.CfnOutput(this, 'S3ImportBucketName', { value: this.s3ImportBucket.bucketName });
    new cdk.CfnOutput(this, 'S3ImportBucketArn', { value: this.s3ImportBucket.bucketArn });
    new cdk.CfnOutput(this, 'LoadedPlugins', { value: allPlugins.map(p => p.id).join(',') });
    new cdk.CfnOutput(this, 'EnabledPlugins', { value: enabledPlugins.map(p => p.id).join(',') });
  }

  // ============================================
  // Helper Methods
  // ============================================

  private buildCorsOrigins(frontendDomain: string): string[] {
    // An empty or padded domain would allow `https://` or a broken origin; the stack is always given the
    // CloudFront domain (a CDK token while synthesizing, which holds no whitespace either).
    if (!/^\S+$/.test(frontendDomain)) throw new Error('VocIngestionStack needs the frontend (CloudFront) domain');
    return [`https://${frontendDomain}`, 'http://localhost:5173', 'http://localhost:3000'];
  }

  private createEmailInbox(deps: {
    watermarksTable: dynamodb.Table; aggregatesTable: dynamodb.Table; workspacesTable: dynamodb.ITable; accessLogsBucket: s3.Bucket;
    rawDataBucket: s3.Bucket; kmsKey: kms.Key; layer: lambda.LayerVersion;
  }): void {
    const config = inboundEmailConfig(this.node);
    if (config === undefined) return;
    createEmailIntake(this, {
      ...deps, config, processingQueue: this.processingQueue, denyInsecureTransport,
      names: {
        bucket: this.uniqueDnsName(INBOUND_EMAIL_BUCKET_BASE_NAME),
        queue: this.uniqueName('voc-email-intake'),
        dlq: this.uniqueName(EMAIL_INTAKE_DLQ_BASE_NAME),
        functionName: this.uniqueName('voc-email-intake'),
        logGroup: this.uniqueName('/aws/lambda/voc-email-intake'),
        rule: this.uniqueName(INBOUND_EMAIL_RULE_BASE_NAME),
        ownRuleSet: this.uniqueName(INBOUND_EMAIL_RULE_BASE_NAME),
      },
    });
  }

  private createS3ImportBucket(
    kmsKey: kms.Key,
    accessLogsBucket: s3.Bucket,
    corsAllowedOrigins: string[]
  ): s3.Bucket {
    // Versioned (AWS S3 security best practice: recover from accidental
    // overwrite/delete). Deletes through the API become delete markers, which
    // list_objects_v2 hides, so the UI and ingestor see no difference. The
    // `staging-version-hygiene` rule below keeps the cost of versioning
    // bounded on what is only a staging bucket.
    return createPrivateVersionedBucket(this, 'S3ImportBucket', {
      bucketName: this.uniqueDnsName('voc-import'),
      kmsKey,
      accessLogsBucket,
      accessLogPrefix: 's3-import-bucket/',
      cors: [
        {
          allowedMethods: [s3.HttpMethods.PUT, s3.HttpMethods.POST, s3.HttpMethods.GET],
          allowedOrigins: corsAllowedOrigins,
          allowedHeaders: ['*'],
          maxAge: 3000,
        },
      ],
      lifecycleRules: [
        {
          id: 'move-processed-to-glacier',
          prefix: 'processed/',
          transitions: [
            { storageClass: s3.StorageClass.GLACIER, transitionAfter: cdk.Duration.days(IMPORT_ARCHIVE_GLACIER_DAYS) },
          ],
        },
        {
          // A workspace's archive (`ws/{ws}/processed/`): no prefix rule can name every workspace, so its copies
          // carry the tag and move on the same day.
          id: 'move-tagged-archive-to-glacier',
          tagFilters: Object.fromEntries([[IMPORT_ARCHIVED_TAG, 'true']]),
          transitions: [
            { storageClass: s3.StorageClass.GLACIER, transitionAfter: cdk.Duration.days(IMPORT_ARCHIVE_GLACIER_DAYS) },
          ],
        },
        {
          // Retention rationale on IMPORT_NONCURRENT_VERSION_DAYS above; short
          // because once ingested, the durable copy is the raw data lake.
          id: 'staging-version-hygiene',
          // Staged files are unredacted uploads outside retention and erasure (DATA-1): they expire once
          // ingested long enough ago that the raw lake and the feedback table are the durable copy.
          expiration: cdk.Duration.days(IMPORT_STAGED_EXPIRATION_DAYS),
          noncurrentVersionExpiration: cdk.Duration.days(IMPORT_NONCURRENT_VERSION_DAYS),
          abortIncompleteMultipartUploadAfter: cdk.Duration.days(IMPORT_ABORT_MULTIPART_DAYS),
        },
        {
          // Separate rule: S3 rejects ExpiredObjectDeleteMarker alongside other
          // expiration settings. Clears markers left once their versions expire.
          id: 'remove-expired-delete-markers',
          expiredObjectDeleteMarker: true,
        },
      ],
    });
  }

  /** The shared secret; `retired` (a deployment on workspaces): the same resource, read by nothing, its ARN exported
   *  for the deployed VocApiStack and VocProcessingStack that import it, until the release after 8.00.00 removes it. */
  private createApiSecrets(plugins: PluginManifest[], kmsKey: kms.IKey, retired: boolean): secretsmanager.Secret {
    // Aggregate secrets from all plugins
    const pluginSecrets = aggregateSecrets(plugins);

    // Legacy secrets for backward compatibility with non-migrated sources
    const legacySecrets: Record<string, string> = {
      webscraper_configs: '[]',
    };

    const secret = new secretsmanager.Secret(this, 'VocApiSecrets', {
      secretName: this.uniqueName('voc-datalake/api-credentials'),
      description: 'API credentials for VoC data sources',
      // The deployment's customer-managed key (8.00.00, TENETS.md tenet 6), as every other store of the platform:
      // before, the AWS-managed aws/secretsmanager key. Changing it re-encrypts the stored versions (AWSCURRENT,
      // AWSPREVIOUS) under the new key. Its readers and writers hold the key's decrypt (and the writers its encrypt)
      // themselves; none is granted it through the secret, whose grants would name each role in VocCoreStack's key
      // policy, a cross-stack cycle (core-stack.ts `cdnSigningParameterName`).
      encryptionKey: kmsKey,
      generateSecretString: {
        secretStringTemplate: JSON.stringify({
          ...legacySecrets,
          ...pluginSecrets,
        }),
        generateStringKey: 'placeholder',
      },
      // (8.00.00) The data's removal policy (`-c protectData`), Delete before: the stack that removes it (the cut-over's
      // deploy on workspaces, a release later) leaves it in the account under protectData, for an operator to delete
      // once its values are in the workspaces' parameters (docs/deployment.md, "Upgrading to 8.00.00: secrets to SSM").
      removalPolicy: dataProtectionOf(this).removalPolicy,
    });

    acknowledgeNagOnResource(secret, retired ? retiredSecretSuppressions : apiSecretsSuppressions);
    if (retired) this.exportValue(secret.secretArn);
    return secret;
  }

  /** The schedule targets' dead-letter queue (#253), created on first use. */
  private scheduleDeadLetterQueue(): sqs.Queue {
    this.scheduleDlq ??= createScheduleDeadLetterQueue(this, {
      queueName: this.uniqueName(INGEST_SCHEDULE_DLQ_BASE_NAME),
      key: this.scheduleDlqKey,
      denyInsecureTransport,
    });
    return this.scheduleDlq;
  }

  private buildCommonEnv(
    watermarksTable: dynamodb.Table,
    rawDataBucket: s3.Bucket,
    apiSecrets: secretsmanager.Secret | undefined,
    workspaceParameterBasePath: string,
    config: VocIngestionStackProps['config']
  ): Record<string, string> {
    return {
      WATERMARKS_TABLE: watermarksTable.tableName,
      PROCESSING_QUEUE_URL: this.processingQueue.queueUrl,
      RAW_DATA_BUCKET: rawDataBucket.bucketName,
      // A deployment-wide run (an event that names no workspace) reads the shared secret, as before; on workspaces
      // there is none (and no deployment-wide run: base_ingestor.py refuses a run naming no workspace there).
      ...(apiSecrets ? { SECRETS_ARN: apiSecrets.secretArn } : {}),
      // A run in a workspace reads `{prefix}/{ws}/credentials/{plugin}` for the workspace its event names
      // (plugins/_shared/base_ingestor.py); the same environment its role's read grant names.
      ...workspaceParameterEnv(workspaceParameterBasePath),
      BRAND_NAME: config.brandName,
      POWERTOOLS_SERVICE_NAME: INGESTOR_SERVICE_NAME,
      LOG_LEVEL: 'INFO',
      ...PII_REDACTION_ENV,
    };
  }

  private createDependenciesLayer(): lambda.LayerVersion {
    return dependencyLayer(this, 'IngestionDepsLayer', 'lambda/layers/ingestion-deps',
      'Common dependencies for ingestion lambdas (ARM64/Graviton)');
  }

  private createIngestorLambda(
    plugin: PluginManifest,
    commonEnv: Record<string, string>,
    dependenciesLayer: lambda.LayerVersion,
    aggregatesTable: dynamodb.Table,
    allPluginIds: string[],
  ): void {
    const infra = plugin.infrastructure.ingestor;
    if (!infra?.enabled) return;

    // Parse schedule from manifest
    const schedule = this.parseSchedule(infra.schedule);

    // ONE string names the schedule: on the Rule below, and in this ingestor's role (a scheduled plugin's own role,
    // for the tick's fan-out). The rule's tick also fans out to every workspace (plugins/_shared/base_ingestor.py
    // `fan_out_once`), so nothing in the ingestor turns it off (8.00.00: the circuit breaker stops only its own runs);
    // only PUT /sources/{s}/disable does. Built only when a rule actually exists, so an unscheduled plugin cannot
    // spend name-length budget on a rule the app never creates.
    const scheduleRuleName = schedule
      ? this.uniqueName(`voc-ingest-${plugin.id}-schedule`)
      : undefined;

    // Build environment - some plugins need extra tables
    const lambdaEnv: Record<string, string> = {
      ...commonEnv,
      SOURCE_PLATFORM: plugin.id,
      // The connector-version on every raw object the plugin archives (plugins/_shared/raw_archive.py).
      PLUGIN_VERSION: pluginVersion(plugin),
      // The tick's fan-out: its claim (voc-idempotency); voc-workspaces is in the common environment.
      ...(scheduleRuleName ? this.scheduledTickEnv : {}),
      // A browser plugin's browser and profile (ingestion-browser.ts); unset: aws.browser.v1, no profile.
      ...(infra.browser ? this.browser.get().environment : {}),
      // The GitHub App sign-in's token function (7.45.00, github_issues with the engineering agents; ingestion-roles.ts).
      ...this.ingestorRoles.environmentFor(plugin.id),
    };

    // All plugins need aggregates table for run status tracking
    lambdaEnv.AGGREGATES_TABLE = aggregatesTable.tableName;

    // Bundle plugin code from plugins/ directory
    const ingestorCode = this.bundlePluginCode(plugin.id, allPluginIds);

    // Every plugin gets a role of its own (8.00.00, G149), scoped to what its manifest asks for. A scheduled role
    // may query voc-workspaces' PLUGIN# partitions and invoke its OWN function (the tick's fan-out, and the
    // app-review continuation parts, plugins/_shared/app_reviews_parts.py), built from the NAME: a grant that
    // GetAtts the function would be a cycle (the function depends on this role's policy).
    const functionName = this.uniqueName(ingestorFunctionBaseName(plugin.id));
    const role = this.ingestorRoles.roleFor(plugin.id, {
      bedrock: infra.bedrock, browser: infra.browser ? this.browser.get() : undefined, webSearch: infra.webSearch,
      scheduleRuleName, functionName,
    });

    const fn = new lambda.Function(this, `Ingestor${capitalize(plugin.id)}`, {
      functionName,
      runtime: lambda.Runtime.PYTHON_3_15,
      architecture: lambda.Architecture.ARM_64,
      handler: 'handler.lambda_handler',
      code: ingestorCode,
      role,
      timeout: cdk.Duration.seconds(infra.timeout),
      memorySize: infra.memory,
      environment: lambdaEnv,
      layers: [dependenciesLayer],
      logGroup: new logs.LogGroup(this, `IngestorLogs${capitalize(plugin.id)}`, {
        logGroupName: this.uniqueName(`/aws/lambda/voc-ingestor-${plugin.id}`),
        retention: LOG_RETENTION,
        removalPolicy: cdk.RemovalPolicy.DESTROY,
      }),
    });

    // Create schedule rule if schedule is defined.
    // NOTE the rule name is built HERE, by hand — it does not come from any
    // shared construct — so a change to uniqueName() alone would miss it.
    if (schedule && scheduleRuleName) {
      new events.Rule(this, `Schedule${capitalize(plugin.id)}`, {
        ruleName: scheduleRuleName,
        schedule,
        targets: [new targets.LambdaFunction(fn, {
          retryAttempts: SCHEDULE_TARGET_RETRY_ATTEMPTS,
          maxEventAge: SCHEDULE_TARGET_MAX_EVENT_AGE,
          deadLetterQueue: this.scheduleDeadLetterQueue(),
        })],
        enabled: false, // Disabled by default - enable via Settings UI
      });
    }

    // A run the API started tells its starter when it ends (docs/realtime.md): its dedicated role publishes on `jobs`.
    if (infra.jobNotices) grantRealtimePublish(this.realtime, 'jobs', [fn]);
    this.ingestionLambdas.set(plugin.id, fn);
  }

  private bundlePluginCode(pluginId: string, allPluginIds: string[]): lambda.Code {
    // Root-based staging (this bundle spans plugins/ AND lambda/shared):
    // everything not excluded feeds the asset hash. The exclude list lives
    // in lambda-asset-excludes.ts — see its doc for why GIT ignore mode
    // (issue #203: GLOB's 'dir/**' leaked dot-children like cdk.out/.cache,
    // churning every ingestor hash on every deploy) and why sibling plugins
    // are excluded per-id (their edits must not redeploy THIS ingestor).
    return pythonLambdaAsset('.', {
      exclude: rootPluginAssetExcludes(pluginId, allPluginIds),
      copy: [
        'mkdir -p /asset-output',
        // Copy plugin ingestor code
        `cp -r /asset-input/plugins/${pluginId}/ingestor/* /asset-output/`,
        // Copy plugin shared modules
        'cp -r /asset-input/plugins/_shared /asset-output/',
        // Copy lambda shared modules (logging, aws, http)
        'cp -r /asset-input/lambda/shared /asset-output/',
      ],
    });
  }

  private parseSchedule(scheduleExpr: string | undefined): events.Schedule | null {
    if (!scheduleExpr) return null;

    // Parse rate expressions: rate(5 minutes), rate(1 hour), etc.
    const rateMatch = /^rate\((\d+)\s+(minute|minutes|hour|hours|day|days)\)$/.exec(scheduleExpr);
    if (rateMatch) {
      const [, amount = '', unit = ''] = rateMatch;
      const value = parseInt(amount, 10);

      if (unit === 'minute' || unit === 'minutes') {
        return events.Schedule.rate(cdk.Duration.minutes(value));
      }
      if (unit === 'hour' || unit === 'hours') {
        return events.Schedule.rate(cdk.Duration.hours(value));
      }
      if (unit === 'day' || unit === 'days') {
        return events.Schedule.rate(cdk.Duration.days(value));
      }
    }

    // Parse cron expressions
    const cronMatch = /^cron\((.+)\)$/.exec(scheduleExpr);
    if (cronMatch) {
      return events.Schedule.expression(scheduleExpr);
    }

    console.warn(`Unknown schedule expression: ${scheduleExpr}`);
    return null;
  }

  private setupS3Trigger(plugin: PluginManifest, workspacesTable: dynamodb.ITable, enabledPluginIds: readonly string[]): void {
    const s3Trigger = plugin.infrastructure.s3Trigger;
    if (!s3Trigger?.enabled) return;

    const fn = this.ingestionLambdas.get(plugin.id);
    if (!fn) {
      console.warn(`Cannot setup S3 trigger for ${plugin.id}: Lambda not found`);
      return;
    }

    // Grant S3 permissions
    // Read-only (IAM-13): the ingestor only head/get_objects the staged file; staging and delete are the API's.
    this.s3ImportBucket.grantRead(fn);
    // The ingestor reads only records naming this bucket: the API also invokes it
    // directly (POST /s3-import/reprocess), so the bucket in an event is not trusted.
    fn.addEnvironment(S3_IMPORT_BUCKET_ENV, this.s3ImportBucket.bucketName);
    // A refused upload in a workspace being deleted goes to its delete (8.00.00, G108; ingestion-late-uploads.ts), and
    // one that lands with the plugin turned off there is left unread (ingestion-import-plugin-check.ts).
    grantRefusedUploadHandling(this, fn, workspacesTable, enabledPluginIds, (baseName) => this.uniqueName(baseName));

    // Add event notifications for each suffix
    for (const suffix of s3Trigger.suffixes) {
      this.s3ImportBucket.addEventNotification(
        s3.EventType.OBJECT_CREATED,
        new s3n.LambdaDestination(fn),
        { suffix }
      );
    }
  }
}
