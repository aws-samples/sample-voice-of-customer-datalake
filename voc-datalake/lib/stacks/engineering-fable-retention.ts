/**
 * (7.614.00) The Bedrock data retention resource, in the engineering runtime's stack (VocProcessingStack, with
 * `-c engineeringAgents=true` only): docs/deployment.md `engineeringFableRetention`, docs/autonomous-engineering.md
 * "Fable 5.2 and the data retention", the design note's section 7.
 *
 * Claude Fable 5.2 runs only where the account's Bedrock data retention in the region is `aws_review`. Only where some
 * native role is granted Fable (not under `-c inferenceScope=eu`, not with every role on Kiro), on by default
 * (`-c engineeringFableRetention=false` turns it to reads only), a custom resource on create and update reads the mode,
 * puts `aws_review` only from `inherit` or `default`, leaves every other (`none` too) as found, reads it back (after
 * the property checks no failure fails the deploy, on a Create as on an Update, the lead's ruling of 12-18: it
 * records `unknown` unless the read-back completed or the last read was `aws_review`, a refused put the mode found and
 * its code, and the notice says which; so a rollback never sticks), and, where it reads `aws_review`, accepts Fable's
 * model agreement when it is not accepted (best effort); on delete it does nothing
 * (lambda/custom_resources/fable_retention/fable_retention.py). It runs again only when one of its properties changes
 * (the switch, a new `-c modelAgreementRetry=<value>`, or a release that changes its notice), so what it recorded is
 * the mode at its last run. Its read-back (`mode`) goes:
 *
 * - to the runtime, the start and the delivery functions as `ENGINEERING_FABLE_RETENTION` (the same stack: the
 *   attribute itself);
 * - to an SSM parameter, `/[<prefix>-]voc/engineering-fable/retention-mode` (beside the connections' path, never under
 *   it, so no grant on the connections reaches it), which VocApiStack's Agents API takes when that stack deploys
 *   (`ssm.StringParameter.valueForStringParameter`, a template parameter CloudFormation resolves): an export would lock
 *   the value (CloudFormation refuses to change an export another stack imports), and the mode moves the day the switch
 *   is turned on. The five templates stay five;
 * - to the stack outputs: the mode, the mode found, whether it put, the agreement's availability, and the notice,
 *   switched on or off (when it set the mode, the sentence `FABLE_RETENTION_SENTENCE` docs/deployment.md says word for
 *   word).
 *
 * Least privilege: the handler's own role alone holds `bedrock:GetAccountDataRetention` and
 * `bedrock:PutAccountDataRetention` (account-level, resource `*`, held to the stack's region by `aws:RequestedRegion`;
 * no IAM condition key on the requested mode is verified, so none is written: the handler's `put_mode` refusing any mode
 * but `aws_review` before the call is the guard); the three agreement actions (on `*`, not Fable's model ARN, in the
 * region too) and the Marketplace
 * pair, which the core stack's ModelAgreementProvider holds as well (bedrock-access-stack.ts). Switched off, it holds
 * the two reads alone. Its SDK: a layer of its own that keeps boto3 and botocore (bedrock-sdk-deps, `keepSdk`).
 */
import * as path from 'path';

import * as cdk from 'aws-cdk-lib';
import * as iam from 'aws-cdk-lib/aws-iam';
import * as lambda from 'aws-cdk-lib/aws-lambda';
import * as ssm from 'aws-cdk-lib/aws-ssm';
import * as cr from 'aws-cdk-lib/custom-resources';
import type { Construct } from 'constructs';

import { booleanContextFlag } from '../utils/context-flag';
import { ModelAgreementRetrySchema } from './bedrock-access-stack';
import { BEDROCK_SDK_LAYER_DIR, dependencyLayer } from '../utils/dependency-layers';
import { inferenceScopeOf } from '../utils/inference-scope';
import { AGENT_ONLY_MODEL_IDS, toFoundationModelId } from '../utils/model-allowlist';
import { agentModelsOf } from './engineering-runtime-grants';
import { acknowledgeNag } from '../utils/nag-ack';
import { cdkCustomResourceSuppressions } from '../utils/nag-suppressions';
import { lambdaLogGroup } from './core-auth';

/** `-c engineeringFableRetention`: true by default; false keeps the resource to reads. */
const FABLE_RETENTION_CONTEXT = 'engineeringFableRetention';
/** The resource's own type. */
export const FABLE_RETENTION_TYPE = 'Custom::FableRetention';
/** The environment variable the runtime and the Agents API read it as (lambda/engineering/runtime/harness_switch.py
 *  FABLE_RETENTION_ENV). */
const FABLE_RETENTION_ENV = 'ENGINEERING_FABLE_RETENTION';
/** `off` on the Agents API where the deployment is switched off (engineering/readiness_aws.py
 *  FABLE_RETENTION_SWITCH_ENV). */
const FABLE_RETENTION_SWITCH_ENV = 'ENGINEERING_FABLE_RETENTION_SWITCH';
/** What the handler reads (all it may do with the switch off), and what it may change with the switch on. */
const READS = ['bedrock:GetAccountDataRetention', 'bedrock:GetFoundationModelAvailability'];
const RETENTION_ACTIONS = ['bedrock:GetAccountDataRetention', 'bedrock:PutAccountDataRetention'];
const AGREEMENT_ACTIONS = ['bedrock:ListFoundationModelAgreementOffers', 'bedrock:CreateFoundationModelAgreement',
  'bedrock:GetFoundationModelAvailability'];
/** The record's last path segments, beside the connections' `/[<prefix>-]voc/engineering/`. */
const RETENTION_PARAMETER_PATH = '/engineering-fable/retention-mode';
const CONNECTIONS_SEGMENT = '/engineering/';
/** Fable 5.2's global inference profile id (its agreement is the foundation model's: `toFoundationModelId`). */
const FABLE_MODEL_ID = 'global.anthropic.claude-fable-5-2';
/** The handler's own directory (only it ships: no shared/). */
const HANDLER_DIR = path.join(__dirname, '../../lambda/custom_resources/fable_retention');

/**
 * What the deployment says it does, before (docs/deployment.md's flag row) and after (the deploy output), word for
 * word: engineering-fable-retention.test.ts holds the two equal. `<region>` is the deployment's region.
 */
export const FABLE_RETENTION_SENTENCE = 'This deployment sets Amazon Bedrock\'s data retention in <region> to '
  + 'aws_review for the whole account, which lets AWS review prompts and responses for abuse and keep Claude Fable '
  + '5.2\'s request data (its inputs and outputs) within AWS for up to 30 days, so that Fable 5.2 can run. It also '
  + 'accepts Fable 5.2\'s model agreement. It never lowers the setting and leaves it as it is on removal. To leave the '
  + 'account\'s setting alone, deploy with -c engineeringFableRetention=false (Fable is then refused by name unless '
  + 'the account is already set).';

/*
 * The models checked under `aws_review` (us-west-2, 2026-12-18; the lead's ask): global.anthropic.claude-haiku-5-5,
 * claude-haiku-4-5, claude-sonnet-5-5, claude-sonnet-5, claude-sonnet-4-6, claude-opus-5-5, claude-opus-5,
 * claude-opus-4-8, global.anthropic.claude-fable-5-2, stability.stable-image-core-v1:1 and amazon.titan-embed-text-v2:0
 * all answered. A model added to the deployment later is checked under `aws_review` too before it ships.
 */

/** {@link FABLE_RETENTION_SENTENCE} for `region`. */
export function fableRetentionSentence(region: string): string {
  return FABLE_RETENTION_SENTENCE.replace('<region>', region);
}

/** The agent role never launched as a session (Learn's coach): its grant runs no Fable session. */
const NEVER_LAUNCHED = 'coach';

/**
 * Whether the deployment has the resource at all: only where some native role of `roles` is granted Fable
 * (engineering-runtime-grants.ts `agentModelsOf`: not a role on Kiro), and never under `-c inferenceScope=eu`, which
 * grants Fable to nobody (no `eu.` profile: model-allowlist.ts agentModelArns). Elsewhere nothing would run on the
 * setting, so the account's mode is never touched nor read, and the runtime and the Agents API have no
 * `ENGINEERING_FABLE_RETENTION` (Fable refused).
 */
function fableRetentionApplies(scope: Construct, roles: readonly string[]): boolean {
  return inferenceScopeOf(scope) !== 'eu'
    && roles.some((role) => role !== NEVER_LAUNCHED && agentModelsOf(scope, role, roles).length > 0);
}

/** `-c engineeringFableRetention`, strictly parsed (a typo fails the synth, never the opposite deployed). */
function fableRetentionOn(scope: Construct): boolean {
  return booleanContextFlag(scope.node.tryGetContext(FABLE_RETENTION_CONTEXT), FABLE_RETENTION_CONTEXT, true,
    `Use -c ${FABLE_RETENTION_CONTEXT}=true (the default) or false.`);
}

/** The record's name beside the connections' path (`parameterPrefix` is `/[<prefix>-]voc/engineering/`). */
export function fableRetentionParameterName(parameterPrefix: string): string {
  if (!parameterPrefix.endsWith(CONNECTIONS_SEGMENT)) {
    throw new Error(`the connections' path ends in ${CONNECTIONS_SEGMENT}: ${parameterPrefix}`);
  }
  return `${parameterPrefix.slice(0, -CONNECTIONS_SEGMENT.length)}${RETENTION_PARAMETER_PATH}`;
}

/** The Agents API's `ENGINEERING_FABLE_RETENTION`: the record as its stack reads it at deploy time (a template
 *  parameter CloudFormation resolves each time VocApiStack deploys, so VocApiStack now updates on every full deploy:
 *  your usual full deploy, `npm run deploy:infra` with the same -c flags, never a CDK_DEPLOY_CHANGED=1 deploy that
 *  skips it); switched off, `ENGINEERING_FABLE_RETENTION_SWITCH` `off` too, so readiness does not warn of the mode
 *  (engineering/readiness_aws.py); none where the deployment has no resource ({@link fableRetentionApplies}). */
export function fableRetentionEnvironment(scope: Construct, parameterPrefix: string,
  roles: readonly string[]): Record<string, string> {
  if (!fableRetentionApplies(scope, roles)) return {};
  return {
    [FABLE_RETENTION_ENV]: ssm.StringParameter.valueForStringParameter(scope, fableRetentionParameterName(parameterPrefix)),
    ...(fableRetentionOn(scope) ? {} : { [FABLE_RETENTION_SWITCH_ENV]: 'off' }),
  };
}

export interface FableRetentionProps {
  /** The owning stack's prefix-aware `uniqueName()`. */
  readonly uniqueName: (baseName: string) => string;
  /** The connections' parameter path (`/[<prefix>-]voc/engineering/`). */
  readonly parameterPrefix: string;
  /** The agent roles (engineering-runtime.ts AGENT_ROLES): the resource exists only where one native role runs Fable. */
  readonly roles: readonly string[];
}

/** `-c modelAgreementRetry`, when set: a new value re-runs the resource (an Update), as it re-runs the agreements; a
 *  value off its shape is ignored here (bin/voc-datalake.ts warns of it). */
function agreementRetry(scope: Construct): string | undefined {
  const retry = ModelAgreementRetrySchema.safeParse(scope.node.tryGetContext('modelAgreementRetry'));
  return retry.success ? retry.data : undefined;
}

/**
 * The handler's grants (the module header), each Bedrock one held to the stack's region (`aws:RequestedRegion`):
 * switched on, the retention pair, Fable's agreement and the Marketplace pair an agreement needs; switched off, the two
 * reads alone (the mode, the agreement's availability).
 */
function grantRetention(handler: lambda.Function, setMode: boolean): void {
  const inRegion = { StringEquals: { 'aws:RequestedRegion': cdk.Stack.of(handler).region } };
  if (!setMode) {
    handler.addToRolePolicy(new iam.PolicyStatement({
      sid: 'FableDataRetentionReads', actions: READS, resources: ['*'], conditions: inRegion,
    }));
  } else {
    // Account-level operations with no resource ARN. No IAM condition key on the requested mode is verified for
    // PutAccountDataRetention, so none is written: the handler refuses any mode but aws_review before the call.
    handler.addToRolePolicy(new iam.PolicyStatement({
      sid: 'FableDataRetention', actions: RETENTION_ACTIONS, resources: ['*'], conditions: inRegion,
    }));
    handler.addToRolePolicy(new iam.PolicyStatement({
      sid: 'FableModelAgreement', actions: AGREEMENT_ACTIONS, resources: ['*'], conditions: inRegion,
    }));
    handler.addToRolePolicy(new iam.PolicyStatement({
      sid: 'FableModelSubscription', actions: ['aws-marketplace:ViewSubscriptions', 'aws-marketplace:Subscribe'],
      resources: ['*'],
    }));
  }
  acknowledgeNag(handler, [{
    id: 'AwsSolutions-IAM5',
    reason: 'Account-level operations with no resource-level permission, in the stack\'s region alone: Bedrock\'s data '
      + 'retention (Get/Put AccountDataRetention; the handler puts only aws_review, from inherit or default, refused '
      + 'before the call otherwise), the foundation model agreement APIs and the Marketplace subscription pair a model '
      + 'agreement needs (switched off: the two reads alone); this one role holds them, attached to this one handler',
    findings: ['Resource::*'],
  }]);
}

/**
 * The resource (the module header) in `scope`'s stack: its handler, layer, provider and the custom resource; the
 * record for the Agents API and the outputs (the mode, the mode found, whether it put, the agreement, and, switched on,
 * the notice). Returns the runtime's environment: `ENGINEERING_FABLE_RETENTION`, the mode read back (a token); nothing,
 * and no resource, where it does not apply ({@link fableRetentionApplies}).
 */
export function addFableRetention(scope: Construct, props: FableRetentionProps): Record<string, string> {
  if (!fableRetentionApplies(scope, props.roles)) return {};
  if (!AGENT_ONLY_MODEL_IDS.includes(FABLE_MODEL_ID)) throw new Error(`${FABLE_MODEL_ID} is not an agents-only model`);
  const stack = cdk.Stack.of(scope);
  const retry = agreementRetry(scope);
  const setMode = fableRetentionOn(scope);
  const layer = dependencyLayer(scope, 'FableRetentionSdkLayer', BEDROCK_SDK_LAYER_DIR,
    'boto3 and botocore, a matched pair, for the Bedrock data retention resource (ARM64/Graviton)', { keepSdk: true });
  const functionName = props.uniqueName('voc-fable-retention');
  const handler = new lambda.Function(scope, 'FableRetentionLambda', {
    functionName,
    runtime: lambda.Runtime.PYTHON_3_15,
    architecture: lambda.Architecture.ARM_64,
    handler: 'fable_retention.handler',
    code: lambda.Code.fromAsset(HANDLER_DIR, { exclude: ['__pycache__', '*.pyc'] }),
    layers: [layer],
    // (5 minutes: the handler starts no call and makes no wait under its last 30 s, each call within its client's
    // short timeouts: fable_retention.py MIN_LEFT_SECONDS, CLIENT_CONFIG)
    timeout: cdk.Duration.minutes(5),
    description: 'Sets Bedrock data retention to aws_review from a lower mode for Fable 5.2, reads it back',
    logGroup: lambdaLogGroup(stack, 'FableRetentionLambdaLogs'),
  });
  grantRetention(handler, setMode);
  const provider = new cr.Provider(scope, 'FableRetentionProvider', {
    onEventHandler: handler,
    logGroup: lambdaLogGroup(stack, 'FableRetentionProviderLogs'),
  });
  acknowledgeNag(provider.node.findChild('framework-onEvent'), cdkCustomResourceSuppressions);
  const resource = new cdk.CustomResource(scope, 'FableRetention', {
    serviceToken: provider.serviceToken,
    resourceType: FABLE_RETENTION_TYPE,
    properties: {
      region: stack.region,
      setMode: setMode ? 'true' : 'false',
      fableModelId: toFoundationModelId(FABLE_MODEL_ID),
      // (the deploy output's sentence: the handler's `notice` says it when it set the mode, else the mode left as found)
      notice: fableRetentionSentence(stack.region),
      ...(retry === undefined ? {} : { retry }),
    },
  });
  const mode = resource.getAttString('mode');
  new ssm.StringParameter(scope, 'FableRetentionRecord', {
    parameterName: fableRetentionParameterName(props.parameterPrefix),
    // (the mode, and after a refused put `;put-refused=<code>`, which the Agents API's readiness names)
    stringValue: resource.getAttString('record'),
    description: 'The account\'s Bedrock data retention mode as the deployment read it back (Fable 5.2 runs at aws_review)',
  });
  outputs(scope, resource);
  return { [FABLE_RETENTION_ENV]: mode };
}

/** The resource's outputs: what it read back, found and did, the agreement's availability, and its notice, switched on
 *  or off: the sentence when it set the mode, "Left as found: <mode>." (and, but at aws_review, what to do) when not,
 *  else why it could not finish. */
function outputs(scope: Construct, resource: cdk.CustomResource): void {
  const said: [string, string, string][] = [
    ['FableRetentionMode', 'mode', 'The account\'s Bedrock data retention mode in this region, as the deployment '
      + 'read it back at the resource\'s last run (it runs again on the switch, a new -c modelAgreementRetry=<value>, '
      + 'or a release that changes its notice)'],
    ['FableRetentionModeFound', 'modeFound', 'The mode the resource found before it acted'],
    ['FableRetentionPut', 'put', 'Whether the resource set aws_review at its last run (true, false, or unknown: a put '
      + 'that was sent and failed may have taken effect)'],
    ['FableRetentionAgreement', 'agreement', 'Fable 5.2\'s model agreement availability as read back (UNAVAILABLE: '
      + 'the agreement step failed, accept it in the Bedrock console; NOT_TRIED: a run that did not set and read '
      + 'back the mode, or whose put was refused, or, switched off, whose client could not be built, tried no '
      + 'agreement)'],
    ['FableRetentionNotice', 'notice', 'What -c engineeringFableRetention did at the resource\'s last run, switched '
      + 'on or off (docs/deployment.md)'],
  ];
  for (const [id, attribute, description] of said) {
    new cdk.CfnOutput(scope, id, { value: resource.getAttString(attribute), description });
  }
}
