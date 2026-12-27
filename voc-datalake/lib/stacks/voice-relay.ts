/**
 * The voice personas' relay (7.69.00, VocProcessingStack, with the voice personas only): one Amazon Bedrock
 * AgentCore Runtime, `voc_persona_voice`, that holds a browser's WebSocket and Nova Sonic's bidirectional stream for
 * one conversation (docs/voice-personas.md). Nothing of it exists without the flag (lib/utils/voice-personas.ts).
 *
 * - Direct code, not a container (the S-15 spike): a ZIP of the stream package's `src/voice/main.ts` bundled by
 *   esbuild into `relay.js`, run on AgentCore's `NODE_22` (arm64), from the CDK assets bucket. No ECR repository, no
 *   image to push, sessions created at AgentCore's 25 a second, the language runtime patched by AWS. The bundle holds
 *   its WebSocket server, `ws` (docs/dependencies.md), without the two native add-ons ws only tries to load
 *   (`bufferutil`, `utf-8-validate`: external and never installed, so ws runs its JavaScript fallbacks).
 * - Network mode PUBLIC: no VPC, no NAT gateway, no endpoint (tenet 7). The container is reachable only through
 *   AgentCore's own endpoint, which authenticates every request with SigV4: the browser's URL is presigned for 60 s by
 *   the projects API (lambda/shared/voice_sessions.py) for one session id and one project, both signed.
 * - One session (microVM) per conversation: it ends after 2 minutes without a frame (`IdleRuntimeSessionTimeout`)
 *   and at 20 minutes in any case (`MaxLifetime`, above the 15-minute session cap). Billed per second while a session
 *   lives, about $0.001 a minute; nothing between sessions, so no fixed cost.
 * - The custom header AgentCore forwards: only the signed project scope.
 *
 * The execution role (exact; lib/stacks/voice-relay.test.ts pins every statement and the negative pins):
 * - `bedrock:InvokeModel` on the one Nova Sonic model ARN in the deployment's Region (the action that authorizes
 *   `InvokeModelWithBidirectionalStream`; there is no other): no stream invoke, no profile;
 * - (7.627.00) invoke on the Claude allowlist and the deployment's own `-c customModels`, through the app's one
 *   shared model grant (lib/utils/claude-model-grant.ts `grantClaudeModels`, 'invoke'): the persona turn's citations, one short Converse call after the turn with the
 *   model the session's start chose through the model check (the utility surface's, voice_sessions.py `cite_model`);
 * - `dynamodb:UpdateItem` on voc-projects, held by `dynamodb:LeadingKeys` to `VOICE#*` (a session's own partition,
 *   never a project's) and by `dynamodb:Attributes` to the session row's status and meter: no read, put or delete;
 * - `dynamodb:UpdateItem` on voc-aggregates, held to `VOICEUSE#*` (the month's minutes and the live set);
 * - `s3:PutObject` (with `s3:PutObjectTagging`, the `voc-scratch=voice` tag required and no other) on a session's
 *   `transcript/` parts, under the deployment's `scratch/voice/<session>/` or a workspace's
 *   `ws/{ws}/scratch/voice/<session>/` in the raw bucket (the place its row names; the tag's rule expires them after
 *   2 days): no read, no list, no delete, nothing outside them. No `s3:GetObject` (8.00.00, G27): a session's
 *   `evidence.json` is read through the presigned GET the projects API writes on its row at the mint (`evidence_url`,
 *   lambda/shared/voice_sessions.py `evidence_link`, for that one object and the activate window only), which the
 *   activating update answers (lambda/stream/src/voice/evidence-link.ts), so IAM holds a relay to its own session's
 *   evidence, never another session's or another workspace's;
 * - the stack key's Decrypt and GenerateDataKey, only through DynamoDB and S3; its runtime's own log groups.
 * Nothing on the feedback table, SSM, Secrets Manager, Lambda, ECR or `bedrock-agentcore:*`.
 */
import { spawnSync } from 'node:child_process';
import { existsSync } from 'node:fs';
import * as path from 'node:path';

import * as cdk from 'aws-cdk-lib';
import * as agentcore from 'aws-cdk-lib/aws-bedrockagentcore';
import type * as dynamodb from 'aws-cdk-lib/aws-dynamodb';
import * as iam from 'aws-cdk-lib/aws-iam';
import type * as kms from 'aws-cdk-lib/aws-kms';
import * as lambda from 'aws-cdk-lib/aws-lambda';
import type * as s3 from 'aws-cdk-lib/aws-s3';
import * as s3assets from 'aws-cdk-lib/aws-s3-assets';
import { Construct } from 'constructs';

import { agentCoreTrust, grantRuntimeLogs } from '../utils/agentcore-trust';
import { grantClaudeModels } from '../utils/claude-model-grant';
import { CUSTOM_MODELS_ENV, customModelsEnvValue, stackCustomModels } from '../utils/custom-models';
import { inferenceScopeEnv, inferenceScopeOf } from '../utils/inference-scope';
import { acknowledgeNag, resourceFinding } from '../utils/nag-ack';
import { agentCoreName, DeploymentNaming } from '../utils/naming';
import { VOICE_SCRATCH_PREFIX, type VoiceSettings, voiceModelArn, voiceSettings } from '../utils/voice-personas';
import { VOICE_SCRATCH_TAG_KEY, VOICE_SCRATCH_TAG_VALUE, WORKSPACE_VOICE_SCRATCH_PREFIX } from './core-buckets';
import { grantKeyThrough } from './engineering-bus';

/** The stream package, whose `src/voice/` the relay is (it shares the persona prompt and the citation rule). */
const STREAM_ROOT = path.join(__dirname, '../../lambda/stream');
const ENTRY = 'src/voice/main.ts';
const BUNDLE = 'relay.js';
const ESBUILD = path.join(__dirname, '../../node_modules/.bin/esbuild');
/** What the bundle is built with: one CommonJS file for Node 22, every dependency inside it but ws's optional add-ons. */
const ESBUILD_ARGS = [
  ENTRY, '--bundle', '--platform=node', '--target=node22', '--format=cjs', '--legal-comments=none',
  '--external:bufferutil', '--external:utf-8-validate',
];

/** The relay's session lifecycle (seconds): idle without a frame, and the longest life (the session cap is 15 min). */
const VOICE_IDLE_TIMEOUT_SECONDS = 120;
const VOICE_MAX_LIFETIME_SECONDS = 1200;
/** The only custom header AgentCore forwards to the container (the projects API signs it into the URL). */
const VOICE_SCOPE_HEADER = 'X-Amzn-Bedrock-AgentCore-Runtime-Custom-Voc-Scope';
/** The session row's attributes the relay may write (contract: status, meter, transcript count). */
const VOICE_SESSION_ATTRIBUTES = [
  'pk', 'sk', 'status', 'connected_at', 'ended_at', 'end_reason', 'seconds', 'tokens', 'cost_microusd',
  'transcript_parts', 'streams', 'connect_by',
  // Activate's self-keeping `if_not_exists`, so its UPDATED_NEW answers the row's scratch prefix and its evidence link
  // (store.ts; G27, 8.00.00: the relay's one way to its evidence).
  'evidence_prefix', 'evidence_url',
] as const;
/** The month's usage row and the live set's attributes it may write. */
const VOICE_USAGE_ATTRIBUTES = ['pk', 'sk', 'seconds', 'cost_microusd', 'live', 'updated_at'] as const;

/** What the relay reads and writes (VocCoreStack's), and the deployment's prefix for its runtime's name. */
export interface VoiceRelayResources {
  readonly deploymentPrefix?: string;
  readonly projectsTable: dynamodb.ITable;
  readonly aggregatesTable: dynamodb.ITable;
  readonly rawDataBucket: s3.IBucket;
  readonly kmsKey: kms.IKey;
}

interface VoiceRelayProps extends VoiceRelayResources {
  readonly settings: VoiceSettings;
}

/** Bundle the relay with the CDK app's own esbuild; false (Docker's turn) when it is not installed. */
function bundleLocally(outputDir: string): boolean {
  if (!existsSync(ESBUILD)) return false;
  const result = spawnSync(ESBUILD, [...ESBUILD_ARGS, `--outfile=${path.join(outputDir, BUNDLE)}`],
    { cwd: STREAM_ROOT, stdio: 'inherit' });
  return result.status === 0;
}

function relayCode(scope: Construct): s3assets.Asset {
  return new s3assets.Asset(scope, 'RelayCode', {
    path: STREAM_ROOT,
    exclude: ['node_modules', 'coverage', 'reports', '.stryker-tmp', '**/*.test.ts'],
    bundling: {
      local: { tryBundle: bundleLocally },
      image: lambda.Runtime.NODEJS_22_X.bundlingImage,
      command: ['bash', '-c', `npm ci --ignore-scripts --no-audit --no-fund && npx esbuild ${ESBUILD_ARGS.join(' ')} --outfile=/asset-output/${BUNDLE}`],
    },
  });
}

class VoiceRelay extends Construct {
  /** The runtime's ARN: the projects API presigns its WebSocket URL and stops its sessions. */
  readonly runtimeArn: string;

  constructor(scope: Construct, id: string, props: VoiceRelayProps) {
    super(scope, id);
    const naming = new DeploymentNaming(cdk.Stack.of(this), props.deploymentPrefix);
    const name = agentCoreName(naming.uniqueName('voc_persona_voice'));
    const role = this.executionRole(props, name);
    const code = relayCode(this);
    const runtime = new agentcore.CfnRuntime(this, 'Runtime', {
      agentRuntimeName: name,
      description: 'Voice personas: relays one conversation between a browser and Amazon Nova Sonic (no audio stored)',
      agentRuntimeArtifact: {
        codeConfiguration: {
          code: { s3: { bucket: code.s3BucketName, prefix: code.s3ObjectKey } },
          entryPoint: [BUNDLE],
          runtime: 'NODE_22',
        },
      },
      roleArn: role.roleArn,
      networkConfiguration: { networkMode: 'PUBLIC' },
      protocolConfiguration: 'HTTP',
      lifecycleConfiguration: {
        idleRuntimeSessionTimeout: VOICE_IDLE_TIMEOUT_SECONDS, maxLifetime: VOICE_MAX_LIFETIME_SECONDS,
      },
      requestHeaderConfiguration: { requestHeaderAllowlist: [VOICE_SCOPE_HEADER] },
      environmentVariables: {
        VOICE_MODEL_ID: props.settings.modelId,
        VOICE_REGION: cdk.Stack.of(this).region,
        PROJECTS_TABLE: props.projectsTable.tableName,
        AGGREGATES_TABLE: props.aggregatesTable.tableName,
        RAW_DATA_BUCKET: props.rawDataBucket.bucketName,
        ...citationModelSettings(this),
      },
      platformVersion: 'V2',
    });
    // The role's policy first: the service may check the role when the runtime is made.
    const policy = role.node.tryFindChild('DefaultPolicy');
    if (policy !== undefined) runtime.node.addDependency(policy);
    this.runtimeArn = runtime.attrAgentRuntimeArn;
  }

  private executionRole(props: VoiceRelayProps, runtimeName: string): iam.Role {
    const stack = cdk.Stack.of(this);
    const role = new iam.Role(this, 'Role', {
      assumedBy: agentCoreTrust(stack),
      description: 'Voice personas relay: one Nova Sonic model, the citation models, its session rows, its scratch '
        + 'files and its logs',
    });
    role.addToPolicy(new iam.PolicyStatement({
      sid: 'SpeakWithNovaSonic', actions: ['bedrock:InvokeModel'],
      resources: [voiceModelArn(stack, props.settings.modelId)],
    }));
    // A persona turn's citations (7.627.00): the utility surface's model, from the allowlist or the deployment's own.
    grantClaudeModels(role, 'invoke');
    role.addToPolicy(keyScopedUpdate('TheSessionRow', props.projectsTable, 'VOICE#*', VOICE_SESSION_ATTRIBUTES));
    role.addToPolicy(keyScopedUpdate('TheVoiceUsage', props.aggregatesTable, 'VOICEUSE#*', VOICE_USAGE_ATTRIBUTES));
    // A session's scratch is the deployment's `scratch/voice/<session>/` or a workspace's
    // `ws/{ws}/scratch/voice/<session>/` (the row names it; the owner's "Fix it first", 12-13).
    // No read (G27, 8.00.00): the session's evidence comes through the presigned GET its row holds.
    const transcript = [props.rawDataBucket.arnForObjects(`${VOICE_SCRATCH_PREFIX}*/transcript/*`),
      props.rawDataBucket.arnForObjects(`${WORKSPACE_VOICE_SCRATCH_PREFIX}*/transcript/*`)];
    // Every part carries the voice scratch tag (its expiry rule's filter), and nothing else: an untagged part is refused.
    role.addToPolicy(new iam.PolicyStatement({
      sid: 'WriteTheTranscript', actions: ['s3:PutObject', 's3:PutObjectTagging'], resources: transcript,
      conditions: {
        StringEquals: { [`s3:RequestObjectTag/${VOICE_SCRATCH_TAG_KEY}`]: VOICE_SCRATCH_TAG_VALUE },
        'ForAllValues:StringEquals': { 's3:RequestObjectTagKeys': [VOICE_SCRATCH_TAG_KEY] },
      },
    }));
    grantKeyThrough(role, props.kmsKey, ['dynamodb', 's3']);
    const logs = grantRuntimeLogs(role, `${runtimeName}-*`);
    acknowledgeNag(role, [{
      id: 'AwsSolutions-IAM5',
      reason: 'Every session has its own id: the scratch keys and the session and usage partitions are named by it '
        + '(the DynamoDB statements are held by dynamodb:LeadingKeys and dynamodb:Attributes), and a workspace\'s by its '
        + 'id; the log groups are the one runtime\'s own, which the service names by its generated id',
      findings: [...transcript, ...logs].map(resourceFinding),
    }]);
    return role;
  }
}

/**
 * The deployment's model settings the citation call reads (lambda/stream/src/bedrock/answer-text.ts: its model id
 * under the inference scope, a custom model's limits), as the app's aspects give the Lambdas (inference-scope.ts to
 * every one, custom-models.ts to those whose role holds the custom-model grant, as the relay's does), which never
 * reach the relay, an AgentCore runtime: the EU scope's environment (`BEDROCK_INFERENCE_SCOPE`, with
 * `AVATARS_ENABLED`, which the relay does not read), and `CUSTOM_MODELS` when the deployment lists its own models;
 * none of them otherwise.
 */
function citationModelSettings(scope: Construct): Record<string, string> {
  const models = stackCustomModels(scope);
  return {
    ...inferenceScopeEnv(inferenceScopeOf(scope)),
    ...(models.length === 0 ? {} : { [CUSTOM_MODELS_ENV]: customModelsEnvValue(models) }),
  };
}

/**
 * The relay in VocProcessingStack with the voice personas (its settings checked: lib/utils/voice-personas.ts),
 * and its runtime's ARN for VocApiStack; nothing and `undefined` without the flag. Called by bin/voc-datalake.ts on
 * the processing stack, after it is built.
 */
export function addVoiceRelay(stack: cdk.Stack, resources: VoiceRelayResources): string | undefined {
  const settings = voiceSettings(stack);
  if (settings === undefined) return undefined;
  return new VoiceRelay(stack, 'VoiceRelay', { ...resources, settings }).runtimeArn;
}

/** UpdateItem on `table`, only on partitions `leading` names and only for `attributes`, answering nothing back that
 *  the request did not set (`UPDATED_NEW` at most). */
function keyScopedUpdate(sid: string, table: dynamodb.ITable, leading: string,
  attributes: readonly string[]): iam.PolicyStatement {
  return new iam.PolicyStatement({
    sid, actions: ['dynamodb:UpdateItem'], resources: [table.tableArn],
    conditions: {
      'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': [leading] },
      'ForAllValues:StringEquals': { 'dynamodb:Attributes': [...attributes] },
      'StringEqualsIfExists': { 'dynamodb:ReturnValues': ['NONE', 'UPDATED_NEW'] },
      Null: { 'dynamodb:LeadingKeys': 'false' },
    },
  });
}
