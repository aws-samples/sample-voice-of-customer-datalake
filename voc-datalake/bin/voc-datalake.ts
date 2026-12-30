#!/usr/bin/env node
import 'source-map-support/register';
import * as path from 'path';
import * as cdk from 'aws-cdk-lib';
import { Tags, Validations } from 'aws-cdk-lib';
import * as cxapi from 'aws-cdk-lib/cx-api';
import { z } from 'zod';
import { AwsSolutionsChecks } from 'cdk-nag';
import { VocCoreStack } from '../lib/stacks/core-stack';
import { VocIngestionStack } from '../lib/stacks/ingestion-stack';
import { VocProcessingStack, type VocProcessingStackProps } from '../lib/stacks/processing-stack-consolidated';
import { VocApiStack, type VocApiStackProps } from '../lib/stacks/api-stack';
import { addVoiceRelay } from '../lib/stacks/voice-relay';
import { warnAwsReviewUnchecked } from '../lib/stacks/engineering-fable-retention';
import { AGENT_ROLES } from '../lib/stacks/engineering-runtime';
import { addTrialExpiry } from '../lib/stacks/trial-expiry';
import { addProjectsTtlAudit } from '../lib/stacks/projects-ttl-audit';
import {
  PROJECTS_TTL_CONTEXT, parseProjectsTtl, projectsTtlEnabled, writeProjectsTtlRecord,
} from '../lib/utils/projects-ttl';
import { resolveProjectsTtl } from '../lib/utils/projects-ttl-detect';
import {
  RETIRED_SECRETS_CONTEXT, parseRetiredSecrets, resolveRetiredSecrets, retiredSecretsKept, writeRetiredSecretsRecord,
} from '../lib/utils/retired-secrets';
import { VocWebSearchStack } from '../lib/stacks/web-search-stack';
import {
  AnthropicUseCaseSchema, AnthropicUseCaseConfig, BedrockModelAgreements, ModelAgreementRetrySchema,
} from '../lib/stacks/bedrock-access-stack';
import { acknowledgeStackFindings } from '../lib/utils/nag-stack-acknowledgements';
import { suppressReviewedResourceStar } from '../lib/utils/nag-resource-star';
import { shouldDeployWebSearchInScope } from '../lib/utils/web-search-default';
import { inferenceScopeOf } from '../lib/utils/inference-scope';
import { applyAppAspects } from '../lib/utils/app-aspects';
import {
  dropStaleManifest, recordedWorkspacesNative, unrecordedNote, workspacesNativeSwitch, writeDeployedRecord,
} from '../lib/utils/workspaces-native';
import { onceStackReader, resolveWorkspacesNative, type SwitchReaders } from '../lib/utils/workspaces-native-detect';
import { deployedRecordReader } from '../lib/utils/deployed-record-read';
import { REGION_CONTEXT, appRegion, checkDeployRegion } from '../lib/utils/deploy-region';
import {
  engineeringWorkspaceSwitch, recordedEngineeringWorkspace, unrecordedEngineeringNote,
} from '../lib/utils/engineering-workspace';
import {
  checkEngineeringWorkspaceRecord, writeEngineeringWorkspaceRecord,
} from '../lib/utils/engineering-workspace-record';
import { shouldDeployAiEnablement } from '../lib/utils/ai-enablement-default';
import { validateDeploymentPrefix } from '../lib/utils/naming';
import { recordOrEmpty, stringOr } from '../lib/utils/context';
import { wafEnabled } from '../lib/utils/waf';
import { getEnabledPlugins, loadPlugins } from '../lib/plugin-loader';
import { webSearchModelsInUse } from '../lib/utils/web-search-models';

// No auto-synth: the stacks are built, and the assembly written by the app.synth() at the end, only once the projects'
// switch is resolved and the deployed records have been read (a refused synth leaves no assembly for a later
// `cdk deploy --app cdk.out`).
const app = new cdk.App({ autoSynth: false });

// Deployment prefix — lets two independent copies share ONE account and region.
// See docs/deployment.md ("Two Deployments in One Account and Region") for usage
// and the length budget.
//
// OPT-IN, and it must stay that way: applying a prefix unconditionally would
// rename tables, buckets and the user pool, which CloudFormation implements as a
// REPLACEMENT — silent data loss on every existing deployment. Hence also no
// default for this key in cdk.context.json; it is a per-deployment `-c` flag.
// lib/app-baseline.test.ts proves the unset case is byte-identical.
const deploymentPrefix = validateDeploymentPrefix(app.node.tryGetContext('deploymentPrefix'));

/**
 * Stack id, namespaced when a deployment prefix is in force.
 *
 * Load-bearing beyond the id itself: without it a second deploy UPDATES the
 * first deployment's stacks rather than creating new ones, and CDK derives its
 * automatic cross-stack export names from the stack name, so prefixing the id
 * namespaces all of those too.
 */
const stackId = (id: string): string => (deploymentPrefix ? `${deploymentPrefix}-${id}` : id);

// Cost allocation tag helper. `Environment` reads the same `environment` context key the
// API stack uses for its CORS mode (cdk.context.json, default production), so the tag can
// never say dev on a stack that serves production origins. CDK_ENV still overrides it.
const environmentName = stringOr(process.env.CDK_ENV, stringOr(app.node.tryGetContext('environment'), 'production'));

function tagStack(stack: cdk.Stack, feature: string) {
  Tags.of(stack).add('Project', 'VoC-DataLake');
  Tags.of(stack).add('Feature', feature);
  Tags.of(stack).add('Environment', environmentName);
  Tags.of(stack).add('ManagedBy', 'CDK');
}

// Derive enabled sources from pluginStatus
const pluginStatus = recordOrEmpty(app.node.tryGetContext('pluginStatus'));
const enabledSources = Object.entries(pluginStatus)
  .filter(([, enabled]) => enabled === true)
  .map(([pluginId]) => pluginId);

// Configuration
const config = {
  brandName: stringOr(app.node.tryGetContext('brandName'), 'MyBrand'),
  primaryLanguage: stringOr(app.node.tryGetContext('primaryLanguage'), 'en'),
  enabledSources,
};

// The credentials' region the CDK CLI hands the app, else us-east-1 (lib/utils/deploy-region.ts). The rule that a new
// deployment goes to us-east-1 and an existing one stays where it is never moves this: it lets the synth go on here or
// stops it, before any stack is built (checkDeployRegion, at the end of this file).
const env = {
  account: process.env.CDK_DEFAULT_ACCOUNT,
  region: appRegion(process.env.CDK_DEFAULT_REGION),
};

// CloudFormation takes a template body of at most 1,000,000 characters, and VocProcessingStack passed CDK's 80% warning
// with 8.00.00 (816,802 with every feature on). The app is capped at five stacks, so every template is written without
// indentation: the same resources and the same canonical template (app-baseline.test.ts), about a third fewer characters.
const suppressTemplateIndentation = true;

// ============================================
// Stack 0: VocWebSearchStack — the us-east-1 AI-enablement stack
// ============================================
// Two independently switchable halves in ONE stack, because they are one
// deployment unit: both run in us-east-1 (the web-search connector exists only
// there; the use-case form has only ever been submitted there), both are
// one-shot account enablement, and neither depends on the core stack chain.
// They used to be two stacks, which put the app at six CloudFormation
// templates — one over Workshop Studio's ceiling of five.
//
//   half 1: AgentCore Gateway for the AWS-managed web-search connector.
//           Deploys by default; `enableWebSearch: false` opts out;
//           unrecognized values throw. Flag semantics live in
//           lib/utils/web-search-default.ts (single source of truth).
//           Per-request search stays opt-in in both UIs ($7/1k queries; the
//           gateway itself has no standing cost).
//   half 2: Anthropic use-case form submission. Opt-in: only when the
//           deployer passes their own `anthropicUseCase` block (-c or a local
//           context file) and `skipUseCaseSubmission` is not set. Unset by
//           default, so the form is filed in the Bedrock console instead.
//
// The model agreements are NOT here: VocCoreStack creates them in the app's
// region on every deploy (BedrockModelAgreements). So with web search off and
// no form to submit, this stack is not created and nothing goes to us-east-1.
//
// The BASE id stays `VocWebSearchStack` deliberately: it determines the
// CloudFormation export names VocProcessingStack and VocApiStack import. It goes
// through stackId() like every other stack, so a prefixed deployment namespaces
// the exports and both importers in lockstep — which is what keeps two copies
// from importing each other's gateway.
// Where Bedrock inference may run: `global` (default) or `eu` (docs/eu-deployment.md).
// Validated here, before any stack is built, so a typo fails the synth up front.
const inferenceScope = inferenceScopeOf(app);
// The projects' switch as the operator gave it (lib/utils/workspaces-native.ts, 3h-S12a-2a), for this deployment
// prefix, against cdk.context.json's own record (a -c that contradicts it fails the synth here). Not given, it is
// detected before any stack is built (lib/utils/workspaces-native-detect.ts, at the end of this file).
const workspacesNativeAsk = workspacesNativeSwitch(app.node.tryGetContext('workspacesNative'),
  recordedWorkspacesNative(path.join(__dirname, '..', 'cdk.context.json')), deploymentPrefix);
if (workspacesNativeAsk.unrecorded) console.warn(`⚠️  ${unrecordedNote(deploymentPrefix)}`);
// voc-projects' TTL as the operator gave it (lib/utils/projects-ttl.ts): a typo fails here; not given (undefined), it is
// detected before any stack is built (lib/utils/projects-ttl-detect.ts, at the end of this file).
const projectsTtlGiven = parseProjectsTtl(app.node.tryGetContext(PROJECTS_TTL_CONTEXT));
// The secrets 8.00.00 retires, kept only for an existing deployment's upgrade (lib/utils/retired-secrets.ts): detected
// the same way when not given.
const retiredSecretsGiven = parseRetiredSecrets(app.node.tryGetContext(RETIRED_SECRETS_CONTEXT));
// The engineering agents' scope (lib/utils/engineering-workspace.ts, docs/multi-workspace.md 3g3-c): `default`, or the
// default workspace's id from the migration's cut-over on. Decided the same way, against the same file's per-prefix
// record; the grants read the same answer from the context where each is built (engineeringWorkspaceOf).
const engineeringWorkspace = engineeringWorkspaceSwitch(app.node.tryGetContext('engineeringWorkspace'),
  recordedEngineeringWorkspace(path.join(__dirname, '..', 'cdk.context.json')), deploymentPrefix);
if (engineeringWorkspace.unrecorded && engineeringWorkspace.id !== undefined) {
  console.warn(`⚠️  ${unrecordedEngineeringNote(deploymentPrefix, engineeringWorkspace.id)}`);
}
const webSearchContextRaw = app.node.tryGetContext('enableWebSearch');
const deployWebSearch = shouldDeployWebSearchInScope(webSearchContextRaw, inferenceScope);
const webSearchCrossRegion = deployWebSearch && env.region !== 'us-east-1';

// Accept either boolean true (from cdk.context.json) or string "true"
// (from `--context skipUseCaseSubmission=true` on the CLI, which CDK always
// parses as a string).
const skipRaw = app.node.tryGetContext('skipUseCaseSubmission');
const skipUseCaseSubmission = skipRaw === true || skipRaw === 'true';

const anthropicUseCaseRaw = app.node.tryGetContext('anthropicUseCase');
let anthropicUseCase: AnthropicUseCaseConfig | undefined;
if (anthropicUseCaseRaw) {
  const parseResult = AnthropicUseCaseSchema.safeParse(anthropicUseCaseRaw);
  if (parseResult.success) {
    anthropicUseCase = parseResult.data;
  } else {
    console.warn('⚠️  Invalid anthropicUseCase config in cdk.context.json:');
    console.warn(z.prettifyError(parseResult.error));
    console.warn('Skipping the use case submission. See "Bedrock model access" in docs/deployment.md for the required format.');
  }
}

// What half 2 submits, if anything. Skipping applies here, so a skipped
// submission with web search off leaves no reason to create the stack.
const useCaseToSubmit = skipUseCaseSubmission ? undefined : anthropicUseCase;

// Opt-in AWS WAF (`-c enableWaf=true` / performanceTier, lib/utils/waf.ts): the SPA distribution's CLOUDFRONT-scope
// web ACL must be in us-east-1, so it lives in this stack and VocCoreStack reads its ARN cross-region.
const deployWaf = wafEnabled(app);

// The web search surface's OpenAI GPT models (lib/utils/web-search-models.ts), while an enabled plugin reads review
// pages with them (`infrastructure.ingestor.webSearch`: web_reviews): VocCoreStack's agreements and VocProcessingStack's
// data-retention warnings both name them.
const webSearchModels = webSearchModelsInUse(app, getEnabledPlugins(loadPlugins(path.join(__dirname, '../plugins')), enabledSources));

function buildWebSearchStack(): VocWebSearchStack | undefined {
  if (!shouldDeployAiEnablement(deployWebSearch, useCaseToSubmit, deployWaf)) return undefined;
  const webSearchStack = new VocWebSearchStack(app, stackId('VocWebSearchStack'), {
    env: { account: env.account, region: 'us-east-1' },
    deploymentPrefix,
    suppressTemplateIndentation,
    // Unconditionally true, matching what the model-access half required when
    // it was its own us-east-1 stack. CDK only emits the SSM cross-region
    // machinery when the regions actually differ, so this only *permits* it.
    crossRegionReferences: true,
    description: 'VoC Data Lake - AI Enablement and us-east-1 resources (web search gateway, Anthropic use-case form, opt-in CloudFront web ACL) (uksb-0q2jyqfvlm)(tag:VocWebSearchStack)',
    deployWebSearch,
    anthropicUseCase: useCaseToSubmit,
    cloudFrontWebAcl: deployWaf,
  });
  tagStack(webSearchStack, 'AiEnablement');
  if (inferenceScope === 'eu') {
    // Only the use-case half and the opt-in CloudFront web ACL can be here (web search is never deployed for eu).
    cdk.Annotations.of(webSearchStack).addInfo(
      'inferenceScope=eu: VocWebSearchStack carries only account-level items in us-east-1 (the Anthropic use-case ' +
      'form, the opt-in CloudFront web ACL). No inference and no customer data go through it.',
    );
  }
  if (webSearchCrossRegion) {
    // Upgrade hint (issue #205): web search now deploys by default, and a
    // non-us-east-1 app needs a us-east-1 bootstrap for the cross-region
    // references. Say so at synth, before `cdk bootstrap`'s error becomes
    // the first (and cryptic) signal.
    cdk.Annotations.of(webSearchStack).addInfo(
      `Web search deploys by default and requires a us-east-1 bootstrap when the app region is ${env.region} ` +
      '(npm run cdk:bootstrap -- aws://unknown-account/us-east-1). Opt out with -c enableWebSearch=false.',
    );
  }
  return webSearchStack;
}

/** The web search gateway's props the two stacks that import its exports take (all undefined without the stack). */
type WebSearchExports = Pick<VocProcessingStackProps & VocApiStackProps,
  'webSearchGatewayUrl' | 'webSearchGatewayArn' | 'webSearchToolName'>;

/** The web search gateway's exports, for the two stacks that import them (none without VocWebSearchStack). */
function webSearchExports(webSearchStack: VocWebSearchStack | undefined): WebSearchExports {
  return {
    webSearchGatewayUrl: webSearchStack?.gatewayUrl,
    webSearchGatewayArn: webSearchStack?.gatewayArn,
    webSearchToolName: webSearchStack?.toolName,
  };
}

// ============================================
// Stack 1: VocCoreStack
// Merges: Storage + Auth + FrontendInfra
// ============================================
// The projects' switch (lib/utils/workspaces-native.ts), resolved once and handed to VocCoreStack: a stack created
// with it writes the platform's empty retention row (retention-defaults-seed.ts). app-aspects.ts gives every Lambda
// the same switch as PROJECTS_RESOLVE.
function buildCoreStack(webSearchStack: VocWebSearchStack | undefined, workspacesNativeOn: boolean): VocCoreStack {
  const coreStack = new VocCoreStack(app, stackId('VocCoreStack'), {
    env,
    deploymentPrefix,
    suppressTemplateIndentation,
    // Only the opt-in WAF reads from VocWebSearchStack; SSM-backed only when the app region is not us-east-1.
    crossRegionReferences: deployWaf && env.region !== 'us-east-1',
    frontendWebAclArn: webSearchStack?.frontendWebAclArn,
    workspacesNative: workspacesNativeOn,
    description: 'VoC Data Lake - Core Infrastructure (Storage, Auth, Frontend Hosting) (uksb-0q2jyqfvlm)(tag:VocCoreStack)',
  });
  tagStack(coreStack, 'Core');
  // The projects' switch as deployed (lib/utils/workspaces-native.ts): with it on, VocCoreStack writes an SSM
  // parameter, which a later synth reads back before building anything (below).
  writeDeployedRecord(coreStack, deploymentPrefix, workspacesNativeOn);
  // The engineering agents' scope as deployed (lib/utils/engineering-workspace-record.ts): with the id, VocCoreStack
  // writes it to SSM, which every later synth the CDK CLI runs reads back (below).
  writeEngineeringWorkspaceRecord(coreStack, deploymentPrefix, engineeringWorkspace.id);
  // voc-projects' TTL as deployed (lib/utils/projects-ttl.ts, 8.00.00, G123): "true" or "false" in SSM, which a later
  // synth given no -c enableProjectsTtl reads back (below), so a new deployment's TTL stays on and an existing one's off.
  writeProjectsTtlRecord(coreStack, deploymentPrefix, projectsTtlEnabled(app.node));
  // Whether it keeps the retired secrets, as deployed (lib/utils/retired-secrets.ts): a new deployment's "false" keeps
  // its later deploys from building them once its VocCoreStack exists.
  writeRetiredSecretsRecord(coreStack, deploymentPrefix, retiredSecretsKept(app.node));
  // The Bedrock model agreements / Marketplace subscriptions, on every deployment
  // (no flag), best effort: every allowlisted Claude model in the app region, and
  // the persona-avatar image model. Hosted by Core because it always exists, deploys
  // first and runs in the app region. The id is the construct's earlier name
  // (image agreement only), kept so that resource keeps its logical id.
  // `-c modelAgreementRetry=<value>` re-attempts every agreement on the next deploy (a new value
  // each time; docs/deployment.md → "Retry a refused agreement").
  const modelAgreementRetry = ModelAgreementRetrySchema.safeParse(app.node.tryGetContext('modelAgreementRetry'));
  if (!modelAgreementRetry.success) {
    cdk.Annotations.of(coreStack).addWarningV2('voc:modelAgreementRetry',
      'modelAgreementRetry must be 1-64 letters, digits, dots, dashes or underscores; ignored');
  }
  // The web search surface's OpenAI GPT models join them while an enabled plugin reads review pages with them, best
  // effort like the others.
  BedrockModelAgreements.addTo(coreStack, 'ImageModelAccess',
    { retry: modelAgreementRetry.success ? modelAgreementRetry.data : undefined, webSearchModels });
  // The form goes in before Core's agreements are attempted, as it did when both
  // lived in one construct. Only when there IS a form: otherwise Core must not wait
  // on (or, with `cdk deploy VocCoreStack`, drag in) a us-east-1 stack.
  if (webSearchStack && useCaseToSubmit) {
    coreStack.addStackDependency(webSearchStack);
  }
  return coreStack;
}

// ============================================
// Stack 2: VocIngestionStack
// (unchanged - plugin-based ingestors)
// ============================================
function buildIngestionStack(coreStack: VocCoreStack): VocIngestionStack {
  const ingestionStack = new VocIngestionStack(app, stackId('VocIngestionStack'), {
    env,
    deploymentPrefix,
    suppressTemplateIndentation,
    description: 'VoC Data Lake - Ingestion Layer (Lambda, EventBridge, SQS) (uksb-0q2jyqfvlm)(tag:VocIngestionStack)',
    watermarksTable: coreStack.watermarksTable,
    aggregatesTable: coreStack.aggregatesTable,
    workspacesTable: coreStack.workspacesTable,
    idempotencyTable: coreStack.idempotencyTable,
    rawDataBucket: coreStack.rawDataBucket,
    accessLogsBucket: coreStack.accessLogsBucket,
    kmsKey: coreStack.kmsKey,
    config,
    frontendDomain: coreStack.frontendDomainName,
    realtime: coreStack.realtime,
  });
  ingestionStack.addStackDependency(coreStack);
  tagStack(ingestionStack, 'Ingestion');
  return ingestionStack;
}

// ============================================
// Stack 3: VocProcessingStack
// Merges: Processing + Research
// ============================================
function buildProcessingStack(coreStack: VocCoreStack, ingestionStack: VocIngestionStack,
  webSearchStack: VocWebSearchStack | undefined): { processingStack: VocProcessingStack; voiceRuntimeArn: string | undefined } {
  const processingStack = new VocProcessingStack(app, stackId('VocProcessingStack'), {
    env,
    deploymentPrefix,
    suppressTemplateIndentation,
    crossRegionReferences: webSearchCrossRegion,
    description: 'VoC Data Lake - Processing Layer (Lambda, Bedrock, Step Functions) (uksb-0q2jyqfvlm)(tag:VocProcessingStack)',
    feedbackTable: coreStack.feedbackTable,
    aggregatesTable: coreStack.aggregatesTable,
    projectsTable: coreStack.projectsTable,
    jobsTable: coreStack.jobsTable,
    idempotencyTable: coreStack.idempotencyTable,
    memoryTable: coreStack.memoryTable,
    agentsTable: coreStack.agentsTable,
    engineeringTable: coreStack.engineeringTable,
    engineeringWorkspaceBucket: coreStack.engineeringWorkspaceBucket,
    radarTable: coreStack.radarTable,
    featureRequestsTable: coreStack.featureRequestsTable,
    conversationsTable: coreStack.conversationsTable,
    workspacesTable: coreStack.workspacesTable,
    watermarksTable: coreStack.watermarksTable,
    participantsTable: coreStack.participantsTable,
    frontendDomainName: coreStack.frontendDomainName,
    userPool: coreStack.userPool,
    realtime: coreStack.realtime,
    processingQueue: ingestionStack.processingQueue,
    // The GitHub Issues settings function's one secret (7.50.02, lib/stacks/engineering-issues-config.ts).
    apiSecretsArn: ingestionStack.secretsArn,
    kmsKey: coreStack.kmsKey,
    rawDataBucket: coreStack.rawDataBucket,
    // The S3 import's staging bucket: the hard delete removes a workspace's staged files (with -c workspaceHardDelete).
    s3ImportBucket: ingestionStack.s3ImportBucket,
    ...webSearchExports(webSearchStack),
    config,
  });
  processingStack.addStackDependency(coreStack);
  processingStack.addStackDependency(ingestionStack);
  tagStack(processingStack, 'Processing');
  // The voice personas' relay (on by default where Nova Sonic runs, lib/stacks/voice-relay.ts): an AgentCore Runtime in
  // VocProcessingStack, whose ARN VocApiStack's projects API presigns its URLs for. Nothing without the flag.
  const voiceRuntimeArn = addVoiceRelay(processingStack, {
    deploymentPrefix, projectsTable: coreStack.projectsTable, aggregatesTable: coreStack.aggregatesTable,
    rawDataBucket: coreStack.rawDataBucket, kmsKey: coreStack.kmsKey,
  });
  // (7.616.00) Where the engineering agents' retention resource sets the account's Bedrock data retention to aws_review,
  // a warning for each feature that grants models never checked under it (lib/stacks/engineering-fable-retention.ts):
  // the web search surface's GPT models, Nova Sonic. No template changes.
  warnAwsReviewUnchecked(processingStack, AGENT_ROLES, { webSearchModels });
  // A trial workspace's end (7.71.00, lib/stacks/trial-expiry.ts): its one-time schedules' group and voc-trial-expiry on
  // VocProcessingStack, which pause a trial and delete nothing; the workspaces API builds the same names for its grants.
  addTrialExpiry(processingStack, {
    deploymentPrefix, workspacesTable: coreStack.workspacesTable, aggregatesTable: coreStack.aggregatesTable,
    kmsKey: coreStack.kmsKey, enabledSources,
  });
  // voc-projects' TTL removals, each recorded (8.00.00, G123, lib/stacks/projects-ttl-audit.ts): only with
  // the TTL on (lib/utils/projects-ttl.ts: a new deployment's by default, an existing one's with -c enableProjectsTtl=true),
  // which also gives the table its TTL and its stream (VocCoreStack); nothing without it.
  if (projectsTtlEnabled(app.node)) {
    addProjectsTtlAudit(processingStack, {
      deploymentPrefix, projectsTable: coreStack.projectsTable, kmsKey: coreStack.kmsKey,
    });
  }
  return { processingStack, voiceRuntimeArn };
}

// ============================================
// Stack 4: VocApiStack
// Merges: Analytics + Frontend deployment
// ============================================
function buildApiStack(coreStack: VocCoreStack, ingestionStack: VocIngestionStack, processingStack: VocProcessingStack,
  voiceRuntimeArn: string | undefined, webSearchStack: VocWebSearchStack | undefined): VocApiStack {
  const apiStack = new VocApiStack(app, stackId('VocApiStack'), {
    env,
    deploymentPrefix,
    suppressTemplateIndentation,
    crossRegionReferences: webSearchCrossRegion,
    description: 'VoC Data Lake - API & Frontend (API Gateway, Lambda, S3 Deploy) (uksb-0q2jyqfvlm)(tag:VocApiStack)',
    feedbackTable: coreStack.feedbackTable,
    aggregatesTable: coreStack.aggregatesTable,
    projectsTable: coreStack.projectsTable,
    jobsTable: coreStack.jobsTable,
    conversationsTable: coreStack.conversationsTable,
    memoryTable: coreStack.memoryTable,
    agentsTable: coreStack.agentsTable,
    engineeringTable: coreStack.engineeringTable,
    engineeringWorkspaceBucket: coreStack.engineeringWorkspaceBucket,
    radarTable: coreStack.radarTable,
    participantsTable: coreStack.participantsTable,
    featureRequestsTable: coreStack.featureRequestsTable,
    workspacesTable: coreStack.workspacesTable,
    designIntegrationsParameterName: coreStack.designIntegrationsParameterName,
    kmsKey: coreStack.kmsKey,
    rawDataBucket: coreStack.rawDataBucket,
    avatarsCdnUrl: coreStack.avatarsCdnUrl,
    prototypesCdnUrl: coreStack.prototypesCdnUrl,
    cdnSigningParameterName: coreStack.cdnSigningParameterName,
    cdnSigningKeyPairId: coreStack.cdnSigningKeyPairId,
    websiteBucket: coreStack.websiteBucket,
    frontendDistribution: coreStack.frontendDistribution,
    frontendDomainName: coreStack.frontendDomainName,
    userPool: coreStack.userPool,
    userPoolClient: coreStack.userPoolClient,
    boardUserPool: coreStack.boardUserPool,
    boardUserPoolClient: coreStack.boardUserPoolClient,
    boardSelfSignUp: coreStack.boardSelfSignUp,
    userPoolDomainPrefix: coreStack.userPoolDomainPrefix,
    realtime: coreStack.realtime,
    companyLogoReadPolicy: coreStack.companyLogoReadPolicy,
    processingQueueUrl: ingestionStack.processingQueue.queueUrl,
    processingQueueArn: ingestionStack.processingQueue.queueArn,
    secretsArn: ingestionStack.secretsArn,
    s3ImportBucket: ingestionStack.s3ImportBucket,
    researchStateMachine: processingStack.researchStateMachine,
    agentRunStateMachine: processingStack.agentRunStateMachine,
    memoryExtractQueueUrl: processingStack.memoryExtractQueue.queueUrl,
    memoryExtractQueueArn: processingStack.memoryExtractQueue.queueArn,
    voiceRuntimeArn,
    ...webSearchExports(webSearchStack),
    brandName: config.brandName,
    primaryLanguage: config.primaryLanguage,
    enabledSources,
  });
  apiStack.addStackDependency(coreStack);
  apiStack.addStackDependency(ingestionStack);
  apiStack.addStackDependency(processingStack);
  tagStack(apiStack, 'Api');
  return apiStack;
}

/** Every stack, with the projects' switch `workspacesNativeOn` as resolved; VocCoreStack, for its annotations. */
function buildApp(workspacesNativeOn: boolean): VocCoreStack {
  const webSearchStack = buildWebSearchStack();
  const coreStack = buildCoreStack(webSearchStack, workspacesNativeOn);
  const ingestionStack = buildIngestionStack(coreStack);
  const { processingStack, voiceRuntimeArn } = buildProcessingStack(coreStack, ingestionStack, webSearchStack);
  const apiStack = buildApiStack(coreStack, ingestionStack, processingStack, voiceRuntimeArn, webSearchStack);

  // The whole-app rewrites (lib/utils/app-aspects.ts; the per-stack test fixtures apply the same ones): each Lambda
  // logs to its own retained group, protectData retains every log group, inferenceScope=eu sets the EU inference env,
  // and CDK grant wildcards become exact actions and index ARNs. After every stack is built. First of them, the
  // audit-row Denies on the tables VocCoreStack holds AUDIT# rows in (lib/utils/audit-row-guard.ts).
  applyAppAspects(app, {
    auditRowTables: coreStack, workspacesNative: workspacesNativeOn, engineeringWorkspace: engineeringWorkspace.id,
  });

  // cdk-nag (AwsSolutions) runs as a policy-validation plugin after synthesis: an unacknowledged finding,
  // error or warning, fails `cdk synth` and is listed in the assembly's validation report.
  Validations.of(app).addPlugins(new AwsSolutionsChecks(app, { verbose: true }));

  // Stack-wide acknowledgements (lib/utils/nag-stack-acknowledgements.ts); VocWebSearchStack gets none.
  acknowledgeStackFindings({ core: coreStack, ingestion: ingestionStack, processing: processingStack, api: apiStack });
  // `Resource::*` is suppressed per POLICY, never stack-wide: only a policy whose every "*" action is on the
  // reviewed list (lib/utils/resource-star-actions.ts) gets it, so a new unscoped grant elsewhere is reported.
  // After every stack is built, so each policy document is complete when it is read.
  for (const stack of [ingestionStack, processingStack, apiStack]) suppressReviewedResourceStar(stack);
  return coreStack;
}

// The asynchronous steps, before any stack is built (they change no template by themselves). First the deployment's
// region is checked (lib/utils/deploy-region.ts: under the CDK CLI with an account, `-c region` must be the
// credentials' region; without it, an existing VocCoreStack stays where it is and a new deployment goes on only in
// us-east-1). Then the projects'
// switch is resolved (lib/utils/workspaces-native-detect.ts): given, its value, a switch given off guarded by the
// deployed record (workspaces-native.ts checkDeployedRecord); not given, detected by a CDK CLI run from that record
// and VocCoreStack's existence (SSM GetParameter, CloudFormation DescribeStacks, with the app's own credentials in the
// deployment's account), and built off by any other run. Then the engineering agents' scope is checked
// (lib/utils/engineering-workspace-record.ts: read with the flag given too, so a dropped id and another id both stop
// the synth). A refusal, an untrusted read or a failed one stops the synth here with no assembly written (autoSynth is
// off) and a stale manifest an earlier synth left in CDK_OUTDIR removed (the CLI never clears cdk.out), so a checkout
// that lost its local record does not turn a born deployment's seam off. The stacks are built, and app.synth() runs,
// in the last fulfilled callback, so an error either throws (a construct's validation, a cdk-nag failure) never
// reaches the rejection callback beside it: it surfaces as an unhandled rejection with its own stack trace, as when
// they ran at the top level, and dropStaleManifest does not run for it (only a refused read removes a manifest).
const recordCheck = {
  prefix: deploymentPrefix, account: env.account, region: env.region,
  bootstrapQualifier: app.node.tryGetContext('@aws-cdk/core:bootstrapQualifier'),
  viaCli: process.env[cxapi.CLI_VERSION_ENV] !== undefined,
};
// Through the seam object at call time, so a test preload's swap is the one called. The stack read is shared: the
// region check and the switch's detection ask for the same VocCoreStack, read once.
const readers: SwitchReaders = {
  record: (request) => deployedRecordReader.read(request),
  stack: onceStackReader((request) => deployedRecordReader.describeStack(request)),
};
void checkDeployRegion({ ...recordCheck, given: app.node.tryGetContext(REGION_CONTEXT) }, readers.stack).then(
  () => resolveWorkspacesNative({ ...recordCheck, ask: workspacesNativeAsk }, readers),
).then(async (resolved) => {
  const engineeringNote = await checkEngineeringWorkspaceRecord({ ...recordCheck, id: engineeringWorkspace.id },
    readers.record);
  const projectsTtl = await resolveProjectsTtl({ ...recordCheck, given: projectsTtlGiven }, readers);
  const retiredSecrets = await resolveRetiredSecrets({ ...recordCheck, given: retiredSecretsGiven }, readers);
  return { resolved, projectsTtl, retiredSecrets,
    notes: [resolved.note, engineeringNote, projectsTtl.note, retiredSecrets.note] };
}).then(({ resolved, projectsTtl, retiredSecrets, notes }) => {
  for (const note of notes) if (note !== undefined) console.warn(`⚠️  ${note}`);
  // Every reader of the context (the API stack's projectsPerWorkspace, a fixture's own workspacesNativeOf) sees the
  // switch as resolved, the one decision; no construct exists yet, so the app's context can still be set. The TTL too
  // (VocCoreStack's table, the audit, the record: projectsTtlEnabled).
  app.node.setContext('workspacesNative', String(resolved.on));
  app.node.setContext(PROJECTS_TTL_CONTEXT, String(projectsTtl.on));
  app.node.setContext(RETIRED_SECRETS_CONTEXT, String(retiredSecrets.on));
  const coreStack = buildApp(resolved.on);
  if (resolved.notice !== undefined) cdk.Annotations.of(coreStack).addInfo(resolved.notice);
  if (projectsTtl.notice !== undefined) cdk.Annotations.of(coreStack).addInfo(projectsTtl.notice);
  app.synth();
}, (error: unknown) => {
  dropStaleManifest(process.env[cxapi.OUTDIR_ENV]);
  console.error(`❌ ${error instanceof Error ? error.message : String(error)}`);
  process.exitCode = 1;
});
