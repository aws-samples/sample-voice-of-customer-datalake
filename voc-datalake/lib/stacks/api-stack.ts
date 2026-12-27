import * as cdk from 'aws-cdk-lib';
import * as dynamodb from 'aws-cdk-lib/aws-dynamodb';
import * as kms from 'aws-cdk-lib/aws-kms';
import * as lambda from 'aws-cdk-lib/aws-lambda';
import * as lambdaDestinations from 'aws-cdk-lib/aws-lambda-destinations';
import * as apigateway from 'aws-cdk-lib/aws-apigateway';
import * as iam from 'aws-cdk-lib/aws-iam';
import * as logs from 'aws-cdk-lib/aws-logs';
import { LOG_RETENTION } from '../utils/log-retention';
import {
  grantDefaultGuardRead, grantMigrationFreezeRead, grantMigrationMarkRead,
  grantWorkspaceAttributeRead, grantWorkspaceStatusRead, PLUGIN_ROW_KEY, PLUGIN_ROW_PARTITIONS,
} from '../utils/workspace-resolution-grants';
import * as cognito from 'aws-cdk-lib/aws-cognito';
import * as s3 from 'aws-cdk-lib/aws-s3';
import * as s3deploy from 'aws-cdk-lib/aws-s3-deployment';
import * as cloudfront from 'aws-cdk-lib/aws-cloudfront';
import * as sfn from 'aws-cdk-lib/aws-stepfunctions';
import * as path from 'path';
import { Construct } from 'constructs';
import { acknowledgeNag } from '../utils/nag-ack';
import { WORKSPACE_PARAMETER_BASE_PATH, grantWorkspaceParameterRead } from '../utils/workspace-secrets';
import { WORKSPACE_RAW_LAYER_PREFIX } from './core-buckets';
import { DEFAULT_WEBHOOK_MEMORY_MB, getEnabledPlugins, getPluginsWithWebhook, capitalize, pluginDirectoryIds, type PluginManifest } from '../plugin-loader';
import { pluginVersion } from '../utils/connector-version';
import { applyAppClientEnv } from '../utils/app-client-env';
import { assertFrontendBuildFresh } from '../utils/assert-frontend-build';
import { cdkCustomResourceSuppressions, cdkAssetsSuppressions } from '../utils/nag-suppressions';
import { imageModelArn } from '../utils/model-allowlist';
import { attachSigningLayer, dependencyLayer } from '../utils/dependency-layers';
import { PII_REDACTION_ENV, piiDetectionStatement } from '../utils/pii-redaction';
import {
  PY_LAMBDA_ASSET_EXCLUDES, VERIFICATION_FIXTURE_PROVIDER_ASSET_EXCLUDES,
  WORKER_TREE_ASSET_EXCLUDES, rootPluginAssetExcludes,
} from '../utils/lambda-asset-excludes';
import { pythonLambdaAsset } from '../utils/python-lambda-asset';
import { isDevDeployment } from '../utils/context';
import { VocStack, VocStackProps } from '../utils/voc-stack';
import type { ApiCodeOptions, ApiStackContext } from './api-context';
import { createAssistantLambdas } from './api-assistant-lambdas';
import { s3ImportIngestorDeployed } from './api-s3-import-lambda';
import { createDataLambdas } from './api-data-lambdas';
import { createEngagementLambdas } from './api-engagement-lambdas';
import { engineeringAgentsEnabled } from './engineering-broker';
import { wireGitHubAppWebhook } from './engineering-app-tokens';
import { addWorkspaceDeleteAvailableOutput, workspaceHardDeleteEnabled } from '../utils/workspace-hard-delete';
import { projectsSwitchFeature } from './api-projects-switch';
import { addVoiceAvailableOutput, voiceFeature } from './api-voice-sessions';
import { bedrockWebSearchFeature } from '../utils/web-search-models';
import { createVerificationFixtureProvider } from './api-fixture-provider';
import { createApiGateway, restApiBaseUrl } from './api-gateway';
import { createJobLambdas } from './api-job-lambdas';
import { createMcpApi } from './api-mcp';
import { cognitoHostedUiHost } from './api-mcp-oauth';
import { createProjectsLambda } from './api-projects-lambda';
import { type CoreRealtime, realtimeRuntimeConfig } from './core-realtime';
import { grantRealtimePublish } from '../utils/realtime';
import { addApiRoutes } from './api-routes';
import { createRadarLambda } from './api-radar-lambda';
import { createParticipantsLambda } from './api-participants-lambda';
import { grantWorkspaceDeleteRoutes } from './api-workspace-delete';
import { grantWorkspaceExportRoutes } from './api-workspace-export';
import { createWorkspacesLambda } from './api-workspaces-lambda';
import { emailSenderOf } from '../utils/email-sender';
import { API_ASYNC_FAILURES_QUEUE_BASE_NAME, importApiAsyncFailureQueue } from './dlq-alarms';

/** BucketDeployment provider memory for the SPA upload (lib/sizing/policy.ts sizes it too). */
const WEBSITE_DEPLOYMENT_MEMORY_MB = 1024;
export interface VocApiStackProps extends VocStackProps {
  // Core stack resources
  feedbackTable: dynamodb.Table;
  aggregatesTable: dynamodb.Table;
  projectsTable: dynamodb.Table;
  jobsTable: dynamodb.Table;
  conversationsTable: dynamodb.Table;
  /** voc-memory — served by the memory API (docs/memory.md). */
  memoryTable: dynamodb.Table;
  /** voc-agents — served by the agents API (docs/autonomous-agents.md). */
  agentsTable: dynamodb.Table;
  /**
   * voc-engineering and voc-eng-workspace (VocCoreStack, with the engineering agents, on by default): the agents API
   * reads an engineering run's board, conversation and reports from them (`/agents/engineering/<run_id>/…`).
   */
  engineeringTable?: dynamodb.ITable;
  engineeringWorkspaceBucket?: s3.IBucket;
  /** voc-radar — served by the Radar API (docs/radar.md). */
  radarTable: dynamodb.Table;
  /** voc-participants — the engagement API (people, lists, asks); the feedback-form API attributes responses. */
  participantsTable: dynamodb.Table;
  /** voc-feature-requests — the engagement API's feature-request board. */
  featureRequestsTable: dynamodb.Table;
  /** voc-workspaces — the workspaces API reads it (docs/multi-workspace.md). */
  workspacesTable: dynamodb.Table;
  /** The SSM SecureString `/[<prefix>-]voc/design/integrations` (Figma/GitHub tokens) — settings API only, granted by
   *  name (lib/utils/deployment-parameters.ts), for the KMS cycle reason above. */
  designIntegrationsParameterName: string;
  kmsKey: kms.Key;
  rawDataBucket: s3.Bucket;
  avatarsCdnUrl: string;
  prototypesCdnUrl: string;
  // CloudFront URL-signing material for the private /avatars/* and
  // /prototypes/* behaviors (issue #229). Only the Lambdas that hand asset
  // URLs to a browser get read access to the key pair's SSM SecureString
  // (`/[<prefix>-]voc/cdn/signing-key`, 8.00.00).
  //
  // A name, not a construct: a construct grant would add a KMS key-policy
  // statement naming these roles, and the key lives in CoreStack — that makes
  // CoreStack depend on ApiStack, which is a cycle.
  cdnSigningParameterName: string;
  cdnSigningKeyPairId: string;
  websiteBucket: s3.Bucket;
  frontendDistribution: cloudfront.Distribution;
  frontendDomainName: string;
  userPool: cognito.UserPool;
  userPoolClient: cognito.UserPoolClient;
  identityPool: cognito.CfnIdentityPool;
  /** The board pool (boards and review links) and its client — on every deployment since 5.45.00 (core-board-auth.ts). */
  boardUserPool: cognito.IUserPool;
  boardUserPoolClient: cognito.IUserPoolClient;
  /** Whether the board pool takes self sign-ups: the Core stack's own reading of `-c boardSelfSignUp`. */
  boardSelfSignUp: boolean;
  /** The app pool's hosted-UI domain prefix: MCP OAuth forwards sign-in and token calls there (api-mcp-oauth.ts). */
  userPoolDomainPrefix: string;
  /** VocCoreStack's AppSync Events API: its hosts and per-namespace publish policies (core-realtime.ts). */
  realtime: CoreRealtime;
  /** VocCoreStack's read of the uploaded company logo, for the document generator's prototypes. */
  companyLogoReadPolicy: iam.IManagedPolicy;

  // Ingestion stack resources
  processingQueueUrl: string;
  processingQueueArn: string;
  /** The shared plugin-credentials secret (VocIngestionStack): on a deployment NOT on workspaces only; undefined on
   *  workspaces (8.00.00), where no Lambda of this stack is told it or granted it. */
  secretsArn?: string;
  s3ImportBucket: s3.Bucket;

  // Processing stack resources
  researchStateMachine: sfn.StateMachine;
  /** voc-agent-run — the agents API starts ("Run now") and stops (cancel) executions. */
  agentRunStateMachine: sfn.StateMachine;
  /** memory-extract queue — the memory API enqueues page imports onto it. */
  memoryExtractQueueUrl: string;
  memoryExtractQueueArn: string;
  /** The voice personas' relay runtime (VocProcessingStack, with the voice personas, on by default where Nova Sonic
   *  runs; voice-relay.ts). */
  voiceRuntimeArn?: string;
  // Web search (AgentCore Gateway) — absent when the feature isn't deployed
  // (non-us-east-1 regions or enableWebSearch=false).
  webSearchGatewayUrl?: string;
  webSearchGatewayArn?: string;
  webSearchToolName?: string;

  // Config
  brandName: string;
  /** The deployment's primary language (`-c primaryLanguage`, default `en`): a version 1 feedback form without a
   * language is migrated to it (lambda/api/feedback_form_handler.py PRIMARY_LANGUAGE, docs/feedback-forms.md). */
  primaryLanguage?: string;
  enabledSources: string[];  // Plugin IDs enabled in pluginStatus
}

/**
 * The runtime config's `board` block: the board pool's ids and how it emails sign-in codes
 * (core-board-auth.ts: `email_otp` with -c emailFrom, else `code`), and whether a new person may create their own
 * board account (`-c boardSelfSignUp`, lib/utils/board-self-sign-up.ts), as the Core stack built the pool.
 */
function boardRuntimeConfig(props: VocApiStackProps, withSender: boolean): Record<string, unknown> {
  return {
    board: {
      userPoolId: props.boardUserPool.userPoolId,
      clientId: props.boardUserPoolClient.userPoolClientId,
      signIn: withSender ? 'email_otp' : 'code',
      selfSignUp: props.boardSelfSignUp,
    },
  };
}

/**
 * VocApiStack - Consolidated API and Frontend deployment
 * 
 * Merges: VocAnalyticsStack + VocFrontendStack
 * 
 * Contains:
 * - API Gateway with all REST endpoints
 * - All API Lambda functions (metrics, integrations, scrapers, settings, chat, projects, etc.)
 * - Webhook Lambdas for plugins
 * - Frontend S3 deployment
 */
export class VocApiStack extends VocStack {
  public readonly api: apigateway.RestApi;
  /** The SPA's runtime config.json (unresolved tokens), exposed so tests can resolve and pin it. */
  public readonly runtimeConfig: Record<string, unknown>;

  constructor(scope: Construct, id: string, props: VocApiStackProps) {
    super(scope, id, props);

    const {
      aggregatesTable, kmsKey, rawDataBucket, websiteBucket, frontendDistribution, frontendDomainName,
      userPool, userPoolClient, identityPool, processingQueueUrl, processingQueueArn, secretsArn, brandName,
    } = props;

    // Guard: fail fast (before any asset bundling) if frontend/dist is missing
    // or stale, so an out-of-date UI can never be shipped. CDK packages
    // frontend/dist as-is via s3deploy.Source.asset and never rebuilds it.
    // Bypass with: cdk deploy -c skipFrontendBuildCheck=true (or SKIP_FRONTEND_BUILD_CHECK=1).
    assertFrontendBuildFresh({
      frontendRoot: path.join(__dirname, '../../frontend'),
      skip: this.node.tryGetContext('skipFrontendBuildCheck') === true
        || this.node.tryGetContext('skipFrontendBuildCheck') === 'true',
    });



    // CORS configuration - defaults to production
    // Set context environment=dev to allow localhost for local development
    const isDev = isDevDeployment(this.node);

    if (isDev) {
      console.log('WARNING: Deploying in DEV mode with CORS=* for local development');
    }
    
    const allowedOrigin = isDev ? '*' : `https://${frontendDomainName}`; 

    // Shared Lambda Layer
    const apiLayer = dependencyLayer(this, 'ApiDepsLayer', 'lambda/layers/processing-deps',
      'Dependencies for API lambdas (ARM64/Graviton)');

    /**
     * Creates an optimized Lambda code bundle containing only the specified handler
     * and the shared modules. This reduces deployment size and improves cold start times.
     * 
     * @param handlerFileName - The handler file name (e.g., 'metrics_handler.py')
     * @returns Lambda Code asset with only the required files
     */
    const createApiLambdaCode = (handlerFileName: string, options: ApiCodeOptions = {}): lambda.Code => {
      const providerSourceExcludes = handlerFileName === 'verification_fixture_provider.py'
        ? []
        : VERIFICATION_FIXTURE_PROVIDER_ASSET_EXCLUDES;
      return pythonLambdaAsset('lambda', {
        // Stages only api/ + shared/ — everything else is hash noise. The
        // provider source affects only its own bundle, not every API Lambda.
        exclude: [
          ...PY_LAMBDA_ASSET_EXCLUDES, ...WORKER_TREE_ASSET_EXCLUDES,
          // With `engineering`, the engineering agents' package ships beside the handler (the agents API's
          // /agents/engineering/* reads, with the engineering agents); every other bundle leaves it out.
          ...(options.engineering ? ['!/engineering/'] : []),
          ...providerSourceExcludes,
          '/aggregator/',
          '/jobs/',
          '/processor/',
          '/research/',
        ],
        copy: [
          'mkdir -p /asset-output',
          `cp /asset-input/api/${handlerFileName} /asset-output/`,
          'cp -r /asset-input/shared /asset-output/',
          'if [ -f /asset-input/api/projects.py ]; then cp /asset-input/api/projects.py /asset-output/; fi',
          'if [ -f /asset-input/api/product_context.py ]; then cp /asset-input/api/product_context.py /asset-output/; fi',
          // INVARIANT: prompts land at the bundle ROOT (/var/task/prompts) —
          // shared/prompts.py::get_prompts_dir resolves that path first and
          // its other branches are dev-only. Keep it root-level.
          'if [ -d /asset-input/api/prompts ]; then cp -r /asset-input/api/prompts /asset-output/; fi',
          'if [ -d /asset-input/api/static ]; then cp -r /asset-input/api/static /asset-output/; fi',
          ...(options.engineering ? ['cp -r /asset-input/engineering /asset-output/'] : []),
        ],
      });
    };

    const ctx: ApiStackContext = {
      stack: this,
      props,
      allowedOrigin,
      apiLayer,
      apiCode: createApiLambdaCode,
      role: (roleId) => this.createLambdaRole(roleId),
      logGroup: (logGroupId, name) => this.createLogGroup(logGroupId, name),
      uniqueName: (baseName) => this.uniqueName(baseName),
      uniqueNamePattern: (baseNameTemplate) => this.uniqueNamePattern(baseNameTemplate),
      prefixed: (name) => this.prefixed(name),
      prefixOnlyEnv: (entries) => this.prefixOnlyEnv(entries),
      deploymentPrefix: this.deploymentPrefix,
      // Persona avatar image generation (projects API + persona jobs).
      // Single-sourced in model-allowlist.ts so the grant tracks the model
      // through its EOL migration.
      avatarImageModelArn: imageModelArn(),
      // Where a failed or expired async invocation lands (#253). An invocation
      // that dies before it can record its own failure (init error, OOM, the
      // timeout kill, a throttled event that ages out) would otherwise vanish and
      // leave its job row `running` forever. Lambda writes the original event plus
      // the error here, so the loss is recorded and the job id recoverable. The
      // function's own role sends the record; SqsDestination grants it exactly
      // sqs:SendMessage on this queue plus the CMK. The queue is VocCoreStack's
      // (dlq-alarms.ts API_ASYNC_FAILURES_QUEUE_BASE_NAME: resource ceiling).
      asyncFailureDestination: new lambdaDestinations.SqsDestination(importApiAsyncFailureQueue(
        this, 'AsyncInvokeFailures', this.uniqueName(API_ASYNC_FAILURES_QUEUE_BASE_NAME), kmsKey,
      )),
    };

    // ============================================
    // LAMBDA FUNCTIONS (creation order is template order — keep it)
    // ============================================
    const data = createDataLambdas(ctx);
    const engagement = createEngagementLambdas(ctx, { enabledSourcesEnv: data.enabledSourcesEnv });
    const projects = createProjectsLambda(ctx);
    createVerificationFixtureProvider(ctx);
    const jobs = createJobLambdas(ctx, projects);
    const radarLambda = createRadarLambda(ctx);
    const engagementLambda = createParticipantsLambda(ctx);
    const workspacesLambda = createWorkspacesLambda(ctx, { enabledSourcesEnv: data.enabledSourcesEnv });
    // A workspace's export (docs/multi-workspace.md "Export and delete"): its routes' grants; the job is
    // VocProcessingStack's (workspace-export-worker.ts), invoked by name.
    grantWorkspaceExportRoutes(ctx, workspacesLambda);
    // Its hard delete: the request, the cancel and the resume (the job: workspace-delete-worker.ts, by name).
    grantWorkspaceDeleteRoutes(ctx, workspacesLambda);
    const assistant = createAssistantLambdas(ctx, {
      projectsLambda: projects.projectsLambda,
      metricsLambda: data.metricsLambda,
      feedbackFormLambda: engagement.feedbackFormLambda,
      settingsLambda: data.settingsLambda,
      scrapersLambda: data.scrapersLambda,
      usersLambda: engagement.usersLambda,
      radarLambda, engagementLambda, manualImportLambda: data.manualImportLambda,
    }, {
      s3ImportIngestorDeployed: s3ImportIngestorDeployed(getEnabledPlugins(data.allPlugins, props.enabledSources)),
    });
    // cryptography only where live code can sign CloudFront URLs (py_layers derives the set).
    const signingLayer = attachSigningLayer(this);


    // ============================================
    // WEBHOOKS
    // ============================================
    // allPlugins is loaded once, up where the integrations Lambda needs its
    // secret defaults.
    const enabledPlugins = getEnabledPlugins(data.allPlugins, props.enabledSources);
    const webhookPlugins = getPluginsWithWebhook(enabledPlugins);

    const webhookRole = this.createLambdaRole('WebhookLambdaRole');
    // No feedback-table grant: a webhook only archives to raw/ and queues to SQS.
    kmsKey.grantEncryptDecrypt(webhookRole);
    webhookRole.addToPolicy(new iam.PolicyStatement({ actions: ['sqs:SendMessage'], resources: [processingQueueArn] }));
    // The shared secret, for a delivery to /webhooks/{plugin} (no workspace): off workspaces only (8.00.00).
    if (secretsArn !== undefined) {
      webhookRole.addToPolicy(new iam.PolicyStatement({ actions: ['secretsmanager:GetSecretValue'], resources: [secretsArn] }));
    }
    // A delivery gets its source's PII policy (profile row in aggregates) before archive + queue.
    aggregatesTable.grant(webhookRole, 'dynamodb:GetItem');
    webhookRole.addToPolicy(piiDetectionStatement());
    // A workspace's endpoint, /webhooks/{plugin}/{ws} (plugins/_shared/base_webhook.py): the workspace's META read
    // (GetItem on WS#* only, of its routing attributes only: is it active), and its webhook plugins' own credentials
    // parameters read (decision 19), the names built from the routed workspace only (any one workspace id: only the
    // code keeps a delivery to its own, decision 1's soft isolation), and no other plugin's.
    const webhookWorkspaceSecrets = this.grantWebhookWorkspaces(webhookRole, props.workspacesTable,
      webhookPlugins.map((plugin) => plugin.id), kmsKey);

    const webhookLambdas = new Map<string, lambda.Function>();
    for (const plugin of webhookPlugins) {
      // Each webhook may write only its OWN source's raw-archive prefix, like
      // every other raw/ writer in this stack (the ingestors own the rest),
      // deployment-wide and in each workspace (one workspace id per pattern).
      rawDataBucket.grantPut(webhookRole, `raw/${plugin.id}/*`);
      rawDataBucket.grantPut(webhookRole, `${WORKSPACE_RAW_LAYER_PREFIX}${plugin.id}/*`);
      const webhookFn = this.createWebhookLambda(plugin, webhookRole, apiLayer, {
        processingQueueUrl, secretsArn, brandName,
        rawDataBucketName: rawDataBucket.bucketName, aggregatesTableName: aggregatesTable.tableName,
        workspaceEnv: { WORKSPACES_TABLE: props.workspacesTable.tableName, ...webhookWorkspaceSecrets },
      });
      webhookLambdas.set(plugin.id, webhookFn);
    }


    // ============================================
    // API GATEWAY, ROUTES, MCP
    // ============================================
    const gateway = createApiGateway(ctx, webhookPlugins);
    this.api = gateway.api;
    // A prototype opened standalone posts its pins straight to its own form's
    // public submit route (docs/feedback-forms.md); the generator writes that URL
    // into the widget and the S3 object metadata the prototype CSP reads. The
    // projects API writes prototype versions from HTML too (Back to vN,
    // shared/prototype_versions.py), so it gets the same value, as does its assist
    // twin (the same function, environment included).
    const pinSubmitApiBase = restApiBaseUrl(this, gateway.api);
    // The github_issues webhook takes the deployment's GitHub Apps' deliveries too (7.45.00, with the engineering agents
    // on): their webhook secrets for the shared webhook role, the hook's address for the Agents API's manifests.
    wireGitHubAppWebhook({ role: webhookRole, webhooks: webhookLambdas, agentsApi: assistant.agentsLambda,
      agentsTable: props.agentsTable, apiBaseUrl: pinSubmitApiBase, deploymentPrefix: this.deploymentPrefix });
    for (const fn of [jobs.documentGeneratorLambda, projects.projectsLambda, projects.projectsAssistWorker]) {
      fn.addEnvironment('PIN_SUBMIT_API_BASE', pinSubmitApiBase);
    }
    addApiRoutes(this, gateway, {
      ...data, ...engagement, ...assistant, projectsLambda: projects.projectsLambda, radarLambda, engagementLambda,
      workspacesLambda, webhookPlugins, webhookLambdas,
    });
    // The global MCP endpoint (/mcp/global) and personal token API (/connect/tokens).
    createMcpApi(ctx, gateway, {
      metricsLambda: data.metricsLambda,
      projectsLambda: projects.projectsLambda,
      settingsLambda: data.settingsLambda,
      memoryLambda: assistant.memoryLambda,
      agentsLambda: assistant.agentsLambda,
      engagementLambda,
      radarLambda,
      feedbackEditLambda: data.feedbackEditLambda,
      integrationsLambda: data.integrationsLambda,
      feedbackFormLambda: engagement.feedbackFormLambda,
    }, signingLayer);
    const { webSearch } = assistant;

    // ============================================
    // PUSH NOTIFICATIONS (AppSync Events, docs/realtime.md)
    // ============================================
    // The Event API is VocCoreStack's (core-realtime.ts): each publisher's role carries the namespace's policy.
    const { realtime } = props;
    grantRealtimePublish(realtime, 'jobs', [
      projects.projectsLambda, projects.projectsAssistWorker,
      data.settingsLambda, data.settingsAssistWorker, data.scrapersLambda, data.scrapersAssistWorker,
      ...jobs.projectJobLambdas, data.manualImportProcessorLambda,
    ]);
    grantRealtimePublish(realtime, 'chat', [assistant.chatStreamLambda]);


    // ============================================
    // FRONTEND DEPLOYMENT
    // ============================================
    // Runtime config.json - loaded by frontend at startup
    // This allows the same build to work across multiple environments
    const runtimeConfig: Record<string, unknown> = {
      apiEndpoint: this.api.url,
      cognito: {
        userPoolId: userPool.userPoolId,
        clientId: userPoolClient.userPoolClientId,
        region: this.region,
        // TRANSITIONAL (5.64.00): the SPA no longer reads it, but a browser may still run a cached
        // pre-5.64 bundle whose schema requires it (index.html carries no Cache-Control here). Removed
        // with the identity pool (lib/utils/deploy-scripts.test.ts TRANSITIONAL_CONFIG_KEYS).
        identityPoolId: identityPool.attrId,
        // The hosted UI the MCP OAuth consent page may send the browser to (docs/mcp.md → OAuth sign-in).
        hostedUiDomain: cognitoHostedUiHost(props.userPoolDomainPrefix, this.region),
      },
      // Capability flags so the same frontend build can show/hide features
      // per environment (web search only exists when the gateway deployed).
      features: {
        webSearch: webSearch !== undefined,
        // Participant email (asks) can be sent: `-c emailFrom` is set.
        email: emailSenderOf(this.node) !== undefined,
        // Opt-in passkeys: the app user pool allows WebAuthn sign-in (core-auth.ts), on every deployment.
        passkey: true,
        // The engineering agents module (on by default; -c engineeringAgents=false leaves it out): the SPA offers
        // "New engineering flow" only with it.
        engineering: engineeringAgentsEnabled(this),
        // A workspace's hard delete (on by default; -c workspaceHardDelete=false leaves it out): Workspace settings
        // offers "Delete workspace" only with it.
        workspaceDelete: workspaceHardDeleteEnabled(this),
        // Talk to the personas by voice (7.69.00; on by default where Nova Sonic runs, -c voicePersonas=false leaves
        // it out): a persona offers Talk only with it. Projects per
        // workspace (-c workspacesNative=true, the Lambdas' PROJECTS_RESOLVE): api-projects-switch.ts. Review pages
        // read with Amazon Bedrock web search (not under -c inferenceScope=eu; with its output): web-search-models.ts.
        ...voiceFeature(this), ...projectsSwitchFeature(this), ...bedrockWebSearchFeature(this, enabledPlugins),
      },
      // The board pool (/board and /review): its ids and how it emails sign-in codes.
      ...boardRuntimeConfig(props, emailSenderOf(this.node) !== undefined),
      // Where the SPA subscribes to its notices (docs/realtime.md); polling stays the fallback.
      ...realtimeRuntimeConfig(realtime),
    };

    this.runtimeConfig = runtimeConfig;

    new s3deploy.BucketDeployment(this, 'DeployWebsite', {
      sources: [
        s3deploy.Source.asset('frontend/dist'),
        s3deploy.Source.data('config.json', JSON.stringify(this.runtimeConfig, null, 2)),
      ],
      destinationBucket: websiteBucket,
      distribution: frontendDistribution,
      distributionPaths: ['/*'],
      // The default 128 MB starved `aws s3 sync` of the ~7 MB / 400-file SPA (5.36.01 deploy: 128 of 128 MB
      // used, ~35 KiB/s, the first attempt timed out after 15 min). CDK's documented knob for large deployments.
      memoryLimit: WEBSITE_DEPLOYMENT_MEMORY_MB,
    });

    // Suppress CDK custom resource Lambda runtime warnings for BucketDeployment
    // Find and suppress the CDK-managed custom resource (hash-based ID)
    for (const child of this.node.findAll()) {
      if (child.node.id.startsWith('Custom::CDKBucketDeployment')) {
        acknowledgeNag(child, [...cdkCustomResourceSuppressions, ...cdkAssetsSuppressions(child)]);
      }
    }

    // Only the SPA's and the board pool's tokens reach the REST handlers (an MCP OAuth client's token of the
    // same pool is refused, shared/app_clients.py; security review of 5.63.00).
    applyAppClientEnv(this, [userPoolClient.userPoolClientId, props.boardUserPoolClient.userPoolClientId],
      [assistant.chatStreamLambda]);

    // ============================================
    // OUTPUTS
    // ============================================
    new cdk.CfnOutput(this, 'ApiEndpoint', { value: this.api.url });
    new cdk.CfnOutput(this, 'ApiId', { value: this.api.restApiId });
    new cdk.CfnOutput(this, 'WebhookPlugins', { value: webhookPlugins.map(p => p.id).join(',') });
    new cdk.CfnOutput(this, 'CognitoUserPoolId', { value: userPool.userPoolId, description: 'Cognito User Pool ID' });
    new cdk.CfnOutput(this, 'CognitoClientId', { value: userPoolClient.userPoolClientId, description: 'Cognito User Pool Client ID' });
    new cdk.CfnOutput(this, 'WebSearchAvailable', {
      value: webSearch !== undefined ? 'true' : 'false',
      description: 'Whether the AgentCore web search gateway is deployed (drives the frontend feature flag)',
    });
    // Only with `-c emailFrom`, like the board pool outputs on VocCoreStack, so the default templates do not
    // change: frontend/scripts/deploy.sh reads a missing output as `features.email: false`.
    if (emailSenderOf(this.node) !== undefined) {
      new cdk.CfnOutput(this, 'EmailAvailable', {
        value: 'true',
        description: 'Participant email can be sent (-c emailFrom; drives the frontend features.email flag)',
      });
    }
    // With the engineering agents (on by default); -c engineeringAgents=false leaves the output out (config.json then
    // carries `features.engineering: false`): deploy.sh reads a missing output as false.
    if (engineeringAgentsEnabled(this)) {
      new cdk.CfnOutput(this, 'EngineeringAvailable', {
        value: 'true',
        description: 'The engineering agents module is deployed (drives the frontend features.engineering flag)',
      });
    }
    // With the hard delete (on by default; not with -c workspaceHardDelete=false; deploy.sh reads a missing output as
    // false).
    addWorkspaceDeleteAvailableOutput(this);
    // With the voice personas (on by default where Nova Sonic runs; not with -c voicePersonas=false; deploy.sh reads a
    // missing output as false).
    addVoiceAvailableOutput(this);
  }

  // ============================================
  // HELPER METHODS
  // ============================================

  private createLambdaRole(id: string): iam.Role {
    return new iam.Role(this, id, {
      assumedBy: new iam.ServicePrincipal('lambda.amazonaws.com'),
    });
  }

  private createLogGroup(id: string, name: string): logs.LogGroup {
    return new logs.LogGroup(this, id, {
      logGroupName: `/aws/lambda/${name}`,
      retention: LOG_RETENTION,
      removalPolicy: cdk.RemovalPolicy.DESTROY,
    });
  }


  /**
   * The webhook role's reach into the workspaces (docs/multi-workspace.md, "Public and non-user entry points"):
   * GetItem on voc-workspaces' `WS#*` partitions only, of a `META`'s status only (`grantWorkspaceStatusRead`: `pk`,
   * `sk`, `status`, `dynamodb:Attributes`, with the projection the code always sends, lambda/shared/ws_repo.py
   * STATUS_READ_ATTRIBUTES), so IAM keeps a MEMBER# row's email and name out of reach, and of `PLUGIN#*` rows their
   * key only (the workspace enabled the plugin, 7.14.00); no write. And GetParameter
   * (and kms:Decrypt through SSM) on `voc/ws/{one workspace id}/credentials/{plugin}` of the webhook plugins only
   * (decision 19, lib/utils/workspace-secrets.ts). Returns the parameter prefix's environment.
   */
  private grantWebhookWorkspaces(role: iam.Role, workspacesTable: dynamodb.ITable, pluginIds: readonly string[],
    kmsKey: kms.IKey): Record<string, string> {
    grantWorkspaceStatusRead(role, workspacesTable);
    // Since 7.14.00 a delivery is taken in only for a workspace that enabled the plugin: its PLUGIN# row's key.
    grantWorkspaceAttributeRead(role, workspacesTable, PLUGIN_ROW_KEY, PLUGIN_ROW_PARTITIONS);
    // The old address's route (7.465.00): a delivery on /webhooks/{plugin} reads M3's mark and freeze row. Those two
    // and the default slug's guard serve M3's freeze (M3-2, 7.551.00, plugins/_shared/base_webhook.py): a
    // deployment-wide delivery answers a retryable 503 while the freeze stands, and so does one routed to the
    // workspace the mark or the guard names.
    grantMigrationMarkRead(role, workspacesTable);
    grantMigrationFreezeRead(role, workspacesTable);
    grantDefaultGuardRead(role, workspacesTable);
    return grantWorkspaceParameterRead(this, role, this.prefixed(WORKSPACE_PARAMETER_BASE_PATH), kmsKey, pluginIds);
  }

  private createWebhookLambda(
    plugin: PluginManifest,
    webhookRole: iam.Role,
    apiLayer: lambda.LayerVersion,
    env: {
      processingQueueUrl: string;
      secretsArn: string | undefined;
      brandName: string;
      rawDataBucketName: string;
      aggregatesTableName: string;
      /** voc-workspaces and the workspaces' secret prefix, for `/webhooks/{plugin}/{ws}`. */
      workspaceEnv: Record<string, string>;
    },
  ): lambda.Function {
    const { processingQueueUrl, secretsArn, brandName, rawDataBucketName, aggregatesTableName, workspaceEnv } = env;
    // Staged from the PROJECT ROOT, exactly like an ingestor bundle
    // (ingestion-stack.ts bundlePluginCode): `_shared/base_webhook.py` imports
    // `shared.aws` / `shared.logging`, which live in lambda/shared. The bundle
    // used to be rooted at plugins/ and copied only `<id>/webhook` + `_shared`,
    // so the first deployed webhook would have died on `No module named 'shared'`
    // — latent while no manifest declared a webhook. Sibling plugins are excluded
    // per id so their edits do not redeploy this function.
    const pluginIds = pluginDirectoryIds(path.join(__dirname, '../../plugins'));
    const webhookCode = pythonLambdaAsset('.', {
      exclude: rootPluginAssetExcludes(plugin.id, pluginIds),
      copy: [
        'mkdir -p /asset-output',
        `cp -r /asset-input/plugins/${plugin.id}/webhook/* /asset-output/`,
        'cp -r /asset-input/plugins/_shared /asset-output/',
        'cp -r /asset-input/lambda/shared /asset-output/',
      ],
    });

    const pascalPluginId = capitalize(plugin.id);

    return new lambda.Function(this, `${pascalPluginId}Webhook`, {
      functionName: this.uniqueName(`voc-webhook-${plugin.id}`),
      runtime: lambda.Runtime.PYTHON_3_15,
      architecture: lambda.Architecture.ARM_64,
      handler: 'handler.lambda_handler',
      code: webhookCode,
      role: webhookRole,
      timeout: cdk.Duration.seconds(30),
      // The manifest's `infrastructure.webhook.memory` (schema default 256 MB; lib/sizing/policy.ts pins each).
      memorySize: plugin.infrastructure.webhook?.memory ?? DEFAULT_WEBHOOK_MEMORY_MB,
      environment: {
        PROCESSING_QUEUE_URL: processingQueueUrl,
        // The shared secret, for a delivery to /webhooks/{plugin}: off workspaces only (8.00.00; on workspaces such a
        // delivery finds no secret to verify it with and is refused, plugins/_shared/base_webhook.py).
        ...(secretsArn === undefined ? {} : { SECRETS_ARN: secretsArn }),
        BRAND_NAME: brandName,
        // The plugin identity `base_webhook.py` scopes the shared secret by (an
        // empty one is a hard ConfigurationError since issue #251). It once got
        // only PLUGIN_ID, which nothing reads, so every delivery would have
        // failed. Pinned by api-stack-webhook-env.test.ts.
        SOURCE_PLATFORM: plugin.id,
        // The connector-version of its raw archives (connector `webhook_<plugin>`, _shared/raw_archive.py).
        PLUGIN_VERSION: pluginVersion(plugin),
        // The raw archive (`raw/<plugin_id>/…`), written by `_shared/raw_archive.py`
        // like every ingestor's; the role may put only under this plugin's prefix.
        RAW_DATA_BUCKET: rawDataBucketName,
        // Source profile (PII policy, retention) — shared/source_profiles.py.
        AGGREGATES_TABLE: aggregatesTableName,
        ...workspaceEnv,
        ...PII_REDACTION_ENV,
        POWERTOOLS_SERVICE_NAME: `voc-webhook-${plugin.id}`,
        LOG_LEVEL: 'INFO',
      },
      layers: [apiLayer],
      logGroup: this.createLogGroup(`${pascalPluginId}WebhookLogs`, this.uniqueName(`voc-webhook-${plugin.id}`)),
    });
  }
}
