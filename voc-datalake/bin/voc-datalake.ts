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
import { VocProcessingStack } from '../lib/stacks/processing-stack-consolidated';
import { VocApiStack } from '../lib/stacks/api-stack';
import { addVoiceRelay } from '../lib/stacks/voice-relay';
import { warnAwsReviewUnchecked } from '../lib/stacks/engineering-fable-retention';
import { AGENT_ROLES } from '../lib/stacks/engineering-runtime';
import { addTrialExpiry } from '../lib/stacks/trial-expiry';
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
  checkDeployedRecord, dropStaleManifest, recordedWorkspacesNative, unrecordedNote, workspacesNativeSwitch,
  writeDeployedRecord,
} from '../lib/utils/workspaces-native';
import { deployedRecordReader } from '../lib/utils/deployed-record-read';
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

// No auto-synth: the assembly is written only by the app.synth() at the end, once the projects' switch's deployed
// record has been read (a refused synth leaves no assembly for a later `cdk deploy --app cdk.out`).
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

const env = {
  account: process.env.CDK_DEFAULT_ACCOUNT,
  region: stringOr(process.env.CDK_DEFAULT_REGION, 'us-east-1'),
};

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
// The projects' switch (lib/utils/workspaces-native.ts, 3h-S12a-2a), decided once, for this deployment prefix, against
// cdk.context.json's own record before any stack is built (a -c that contradicts it fails the synth here), and handed
// to the aspects below.
const workspacesNative = workspacesNativeSwitch(app.node.tryGetContext('workspacesNative'),
  recordedWorkspacesNative(path.join(__dirname, '..', 'cdk.context.json')), deploymentPrefix);
if (workspacesNative.unrecorded) console.warn(`⚠️  ${unrecordedNote(deploymentPrefix)}`);
// The engineering agents' scope (lib/utils/engineering-workspace.ts, docs/multi-workspace.md 3g3-c): `default`, or the
// default workspace's id from the migration's cut-over on. Decided the same way, against the same file's per-prefix
// record; the grants read the same answer from the context where each is built (engineeringScopeOf).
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

let webSearchStack: VocWebSearchStack | undefined;
if (shouldDeployAiEnablement(deployWebSearch, useCaseToSubmit, deployWaf)) {
  webSearchStack = new VocWebSearchStack(app, stackId('VocWebSearchStack'), {
    env: { account: env.account, region: 'us-east-1' },
    deploymentPrefix,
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
}

// ============================================
// Stack 1: VocCoreStack
// Merges: Storage + Auth + FrontendInfra
// ============================================
// The projects' switch (lib/utils/workspaces-native.ts), read once and handed to VocCoreStack: a stack created with
// it writes the platform's empty retention row (retention-defaults-seed.ts). app-aspects.ts gives every Lambda the
// same switch as PROJECTS_RESOLVE.
const coreStack = new VocCoreStack(app, stackId('VocCoreStack'), {
  env,
  deploymentPrefix,
  // Only the opt-in WAF reads from VocWebSearchStack; SSM-backed only when the app region is not us-east-1.
  crossRegionReferences: deployWaf && env.region !== 'us-east-1',
  frontendWebAclArn: webSearchStack?.frontendWebAclArn,
  workspacesNative: workspacesNative.on,
  description: 'VoC Data Lake - Core Infrastructure (Storage, Auth, Frontend Hosting) (uksb-0q2jyqfvlm)(tag:VocCoreStack)',
});
tagStack(coreStack, 'Core');
// The projects' switch as deployed (lib/utils/workspaces-native.ts): with it on, VocCoreStack writes an SSM
// parameter, which a synth with it off reads back before synthesizing (below).
writeDeployedRecord(coreStack, deploymentPrefix, workspacesNative.on);
// The engineering agents' scope as deployed (lib/utils/engineering-workspace-record.ts): with the id, VocCoreStack
// writes it to SSM, which every later synth the CDK CLI runs reads back (below).
writeEngineeringWorkspaceRecord(coreStack, deploymentPrefix, engineeringWorkspace.id);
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
// The web search surface's OpenAI GPT models (lib/utils/web-search-models.ts) join them while an enabled plugin
// reads review pages with them (`infrastructure.ingestor.webSearch`: web_reviews), best effort like the others.
const webSearchModels = webSearchModelsInUse(getEnabledPlugins(loadPlugins(path.join(__dirname, '../plugins')), enabledSources));
BedrockModelAgreements.addTo(coreStack, 'ImageModelAccess',
  { retry: modelAgreementRetry.success ? modelAgreementRetry.data : undefined, webSearchModels });
// The form goes in before Core's agreements are attempted, as it did when both
// lived in one construct. Only when there IS a form: otherwise Core must not wait
// on (or, with `cdk deploy VocCoreStack`, drag in) a us-east-1 stack.
if (webSearchStack && useCaseToSubmit) {
  coreStack.addStackDependency(webSearchStack);
}

// ============================================
// Stack 2: VocIngestionStack
// (unchanged - plugin-based ingestors)
// ============================================
const ingestionStack = new VocIngestionStack(app, stackId('VocIngestionStack'), {
  env,
  deploymentPrefix,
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

// ============================================
// Stack 3: VocProcessingStack
// Merges: Processing + Research
// ============================================
const processingStack = new VocProcessingStack(app, stackId('VocProcessingStack'), {
  env,
  deploymentPrefix,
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
  userPool: coreStack.userPool,
  realtime: coreStack.realtime,
  processingQueue: ingestionStack.processingQueue,
  // The GitHub Issues settings function's one secret (7.50.02, lib/stacks/engineering-issues-config.ts).
  apiSecretsArn: ingestionStack.secretsArn,
  kmsKey: coreStack.kmsKey,
  rawDataBucket: coreStack.rawDataBucket,
  // The S3 import's staging bucket: the hard delete removes a workspace's staged files (with -c workspaceHardDelete).
  s3ImportBucket: ingestionStack.s3ImportBucket,
  webSearchGatewayUrl: webSearchStack?.gatewayUrl,
  webSearchGatewayArn: webSearchStack?.gatewayArn,
  webSearchToolName: webSearchStack?.toolName,
  config,
});
processingStack.addStackDependency(coreStack);
processingStack.addStackDependency(ingestionStack);
tagStack(processingStack, 'Processing');
// The voice personas' relay (-c voicePersonas=true, lib/stacks/voice-relay.ts): an AgentCore Runtime in
// VocProcessingStack, whose ARN VocApiStack's projects API presigns its URLs for. Nothing without the flag.
const voiceRuntimeArn = addVoiceRelay(processingStack, {
  deploymentPrefix, projectsTable: coreStack.projectsTable, aggregatesTable: coreStack.aggregatesTable,
  rawDataBucket: coreStack.rawDataBucket, kmsKey: coreStack.kmsKey,
});
// (7.616.00) Where the engineering agents' retention resource sets the account's Bedrock data retention to aws_review,
// a warning for each feature that grants models never checked under it (lib/stacks/engineering-fable-retention.ts):
// the web search surface's GPT models, Nova Sonic, the deployment's own custom models. No template changes.
warnAwsReviewUnchecked(processingStack, AGENT_ROLES, { webSearchModels });
// A trial workspace's end (7.71.00, lib/stacks/trial-expiry.ts): its one-time schedules' group and voc-trial-expiry on
// VocProcessingStack, which pause a trial and delete nothing; the workspaces API builds the same names for its grants.
addTrialExpiry(processingStack, {
  deploymentPrefix, workspacesTable: coreStack.workspacesTable, aggregatesTable: coreStack.aggregatesTable,
  kmsKey: coreStack.kmsKey, enabledSources,
});

// ============================================
// Stack 4: VocApiStack
// Merges: Analytics + Frontend deployment
// ============================================
const apiStack = new VocApiStack(app, stackId('VocApiStack'), {
  env,
  deploymentPrefix,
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
  designIntegrationsSecretArn: coreStack.designIntegrationsSecretArn,
  kmsKey: coreStack.kmsKey,
  rawDataBucket: coreStack.rawDataBucket,
  avatarsCdnUrl: coreStack.avatarsCdnUrl,
  prototypesCdnUrl: coreStack.prototypesCdnUrl,
  cdnSigningSecretArn: coreStack.cdnSigningSecretArn,
  cdnSigningKeyPairId: coreStack.cdnSigningKeyPairId,
  websiteBucket: coreStack.websiteBucket,
  frontendDistribution: coreStack.frontendDistribution,
  frontendDomainName: coreStack.frontendDomainName,
  userPool: coreStack.userPool,
  userPoolClient: coreStack.userPoolClient,
  identityPool: coreStack.identityPool,
  boardUserPool: coreStack.boardUserPool,
  boardUserPoolClient: coreStack.boardUserPoolClient,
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
  webSearchGatewayUrl: webSearchStack?.gatewayUrl,
  webSearchGatewayArn: webSearchStack?.gatewayArn,
  webSearchToolName: webSearchStack?.toolName,
  brandName: config.brandName,
  primaryLanguage: config.primaryLanguage,
  enabledSources,
});
apiStack.addStackDependency(coreStack);
apiStack.addStackDependency(ingestionStack);
apiStack.addStackDependency(processingStack);
tagStack(apiStack, 'Api');

// The whole-app rewrites (lib/utils/app-aspects.ts; the per-stack test fixtures apply the same ones): each Lambda
// logs to its own retained group, protectData retains every log group, inferenceScope=eu sets the EU inference env,
// and CDK grant wildcards become exact actions and index ARNs. After every stack is built. First of them, the
// audit-row Denies on the tables VocCoreStack holds AUDIT# rows in (lib/utils/audit-row-guard.ts).
applyAppAspects(app, {
  auditRowTables: coreStack, workspacesNative: workspacesNative.on, engineeringWorkspace: engineeringWorkspace.id,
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

// The one asynchronous step: with the switch off, run by the CDK CLI, the deployed record is read (SSM
// GetParameter with the app's own credentials, in the deployment's account; lib/utils/workspaces-native.ts
// checkDeployedRecord): on, another value, another account's answer, no usable credentials or a failed read, and the
// synth stops here with no assembly written (autoSynth is off) and a stale manifest an earlier synth left in
// CDK_OUTDIR removed (the CLI never clears cdk.out), so a checkout that lost its local record does not
// turn a born deployment's seam off. It changes no template. app.synth() runs in the last fulfilled callback, so an error
// it throws (a cdk-nag failure, say) never reaches the rejection callback beside it: it surfaces as an unhandled rejection with its own stack
// trace, as when app.synth() ran at the top level, and dropStaleManifest does not run for it, so a manifest an
// earlier synth left in CDK_OUTDIR is not removed then (only a refused read removes one). The engineering agents'
// scope is checked the same way, after it (lib/utils/engineering-workspace-record.ts: read with the flag given too, so
// a dropped id and another id both stop the synth).
const recordCheck = {
  prefix: deploymentPrefix, account: env.account, region: env.region,
  bootstrapQualifier: app.node.tryGetContext('@aws-cdk/core:bootstrapQualifier'),
  viaCli: process.env[cxapi.CLI_VERSION_ENV] !== undefined,
};
const readRecord = (request: Parameters<typeof deployedRecordReader.read>[0]) => deployedRecordReader.read(request);
void checkDeployedRecord({ ...recordCheck, on: workspacesNative.on }, readRecord).then(async (note) => {
  const engineeringNote = await checkEngineeringWorkspaceRecord({ ...recordCheck, id: engineeringWorkspace.id },
    readRecord);
  return [note, engineeringNote];
}).then((notes) => {
  for (const note of notes) if (note !== undefined) console.warn(`⚠️  ${note}`);
  app.synth();
}, (error: unknown) => {
  dropStaleManifest(process.env[cxapi.OUTDIR_ENV]);
  console.error(`❌ ${error instanceof Error ? error.message : String(error)}`);
  process.exitCode = 1;
});
