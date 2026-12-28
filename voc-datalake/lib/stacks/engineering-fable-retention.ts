/**
 * (7.614.00) The Bedrock data retention resource, in the engineering runtime's stack (VocProcessingStack, with
 * the engineering agents only): docs/deployment.md `engineeringFableRetention`, docs/autonomous-engineering.md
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
 *   it, so no grant on the connections reaches it), which VocApiStack's Agents API reads at request time (7.616.00:
 *   by name, `ssm:GetParameter` on that one ARN, cached up to 60 s per warm function: {@link grantFableRetentionRecord};
 *   7.614.00's template parameter, resolved only when VocApiStack deployed, went: stale after a deploy that skipped it,
 *   and its deploy or rollback failed once the parameter was deleted). Never an export: it would lock the value
 *   (CloudFormation refuses to change an export another stack imports), and the mode moves the day the switch is
 *   turned on. The five templates stay five;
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
import { marketplaceProductIdsOf, marketplaceSubscriptionStatements } from '../utils/marketplace-product-ids';
import { stackCustomModels } from '../utils/custom-models';
import { voiceSettings } from '../utils/voice-personas';
import { WEB_SEARCH_MODELS } from '../utils/web-search-models';
import { engineeringAgentsEnabled } from './engineering-broker';
import { agentModelsOf } from './engineering-runtime-grants';
import { acknowledgeNag } from '../utils/nag-ack';
import { cdkCustomResourceSuppressions } from '../utils/nag-suppressions';
import { lambdaLogGroup } from './core-auth';
import { parameterBesideConnections } from './engineering-kiro';

/** `-c engineeringFableRetention`: true by default; false keeps the resource to reads. */
const FABLE_RETENTION_CONTEXT = 'engineeringFableRetention';
/** The resource's own type. */
export const FABLE_RETENTION_TYPE = 'Custom::FableRetention';
/** The environment variable the runtime reads it as (lambda/engineering/runtime/harness_switch.py
 *  FABLE_RETENTION_ENV). */
const FABLE_RETENTION_ENV = 'ENGINEERING_FABLE_RETENTION';
/** (7.616.00) The record's parameter, by name, the Agents API reads at request time
 *  (lambda/engineering/runtime/harness/retention_record.py FABLE_RETENTION_PARAMETER_ENV). */
const FABLE_RETENTION_PARAMETER_ENV = 'ENGINEERING_FABLE_RETENTION_PARAMETER';
/** `off` on the Agents API where the deployment is switched off (engineering/readiness_aws.py
 *  FABLE_RETENTION_SWITCH_ENV). */
const FABLE_RETENTION_SWITCH_ENV = 'ENGINEERING_FABLE_RETENTION_SWITCH';
/** What the handler reads (all it may do with the switch off), and what it may change with the switch on. */
const READS = ['bedrock:GetAccountDataRetention', 'bedrock:GetFoundationModelAvailability'];
const RETENTION_ACTIONS = ['bedrock:GetAccountDataRetention', 'bedrock:PutAccountDataRetention'];
const AGREEMENT_ACTIONS = ['bedrock:ListFoundationModelAgreementOffers', 'bedrock:CreateFoundationModelAgreement',
  'bedrock:GetFoundationModelAvailability'];
/** The record's last path segments, beside the connections' `/[<prefix>-]voc/engineering/`; (7.617.00) and the Fable
 *  price record's (engineering-fable-price.ts), beside it. */
const RETENTION_PARAMETER_PATH = '/engineering-fable/retention-mode';
const PRICE_PARAMETER_PATH = '/engineering-fable/price-read';
/** (7.617.00) The price record's SSM parameter, by name, which the Agents API's readiness reads
 *  (lambda/engineering/runtime/harness/retention_record.py FABLE_PRICE_PARAMETER_ENV). */
const FABLE_PRICE_PARAMETER_ENV = 'ENGINEERING_FABLE_PRICE_PARAMETER';
/** Fable 5.2's global inference profile id (its agreement is the foundation model's: `toFoundationModelId`). */
export const FABLE_MODEL_ID = 'global.anthropic.claude-fable-5-2';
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
  + 'account\'s setting alone, deploy with -c engineeringFableRetention=false (Fable on Amazon Bedrock is then refused '
  + 'by name unless the account is already set; Fable on Kiro does not depend on it).';

/**
 * (7.616.00) One live check of models under `aws_review`: when, in which region, and the models that answered; how
 * they were invoked and what they answered is the comment above each check (the warning quotes region and date only).
 */
interface AwsReviewCheck {
  /** The day of the check, `YYYY-MM-DD`. */
  readonly date: string;
  /** The region it ran in (the mode is per account and region). */
  readonly region: string;
  /** The models that answered, by the id the deployment grants. */
  readonly models: readonly string[];
}

/**
 * (7.616.00) The live checks of models under `aws_review`, the one list (7.614.00's note, the lead's ask): under that
 * mode Bedrock invokes only models that support it, account-wide in the region, so every model this deployment grants
 * must be in one of these checks or in {@link AWS_REVIEW_NOT_CHECKED}, never both (engineering-fable-retention-models
 * .test.ts reads every model list and every Bedrock grant of a whole-app synth). A new model is checked before it
 * ships: invoke it once in a test account and region whose data retention reads `aws_review`; when it answers, add a
 * check of its own (its date, region and model, and how in the comment above it), never re-dating an earlier one. A cross-region profile and
 * its foundation model are taken as one model (`global.anthropic.x` is `anthropic.x`). A model counts as checked by
 * its check, whatever the deployment's region; the mode is per account and region, so where the deployment's region is
 * no check's region the synth warns of it (`voc:awsReviewUnchecked:region`, {@link warnAwsReviewUnchecked}).
 */
export const AWS_REVIEW_CHECKED: readonly AwsReviewCheck[] = [
  // How: each invoked once with the account's Bedrock data retention in the region at aws_review; every one answered
  // (Haiku 4.5 was noted by its short name; its granted id, global.anthropic.claude-haiku-4-5-20251001-v1:0, answered a
  // Converse there on 2026-12-23).
  {
    date: '2026-12-18',
    region: 'us-west-2',
    models: [
      'global.anthropic.claude-haiku-5-5',
      'global.anthropic.claude-haiku-4-5-20251001-v1:0',
      'global.anthropic.claude-sonnet-5-5',
      'global.anthropic.claude-sonnet-5',
      'global.anthropic.claude-sonnet-4-6',
      'global.anthropic.claude-opus-5-5',
      'global.anthropic.claude-opus-5',
      'global.anthropic.claude-opus-4-8',
      'global.anthropic.claude-fable-5-2',
      'stability.stable-image-core-v1:1',
      'amazon.titan-embed-text-v2:0',
    ],
  },
  // How: the web search surface's GPT models, the account's mode in us-west-2 at aws_review. openai.gpt-5.6-luna,
  // openai.gpt-5.6-terra and openai.gpt-5.4: one SigV4 POST each to bedrock-mantle's Responses API
  // (/openai/v1/responses, as shared/mantle_responses.py signs it), each answered "ok". openai.gpt-5.5 and
  // openai.gpt-5.6-sol: bedrock-mantle does not serve them in us-west-2 (absent from its /v1/models there, 404 "does
  // not exist" in any account and mode; us-east-1's mantle serves both), so they were invoked by their global.
  // profiles on Converse, each answering "ok": the mode lets them run.
  {
    date: '2026-12-23',
    region: 'us-west-2',
    models: ['openai.gpt-5.6-luna', 'openai.gpt-5.6-terra', 'openai.gpt-5.6-sol', 'openai.gpt-5.5', 'openai.gpt-5.4'],
  },
  // How: the voice personas' Nova Sonic, the account's mode in us-east-1 set to aws_review for the check (and put back
  // to inherit after it). Each opened one InvokeModelWithBidirectionalStream (as lambda/stream/src/voice/bedrock-stream
  // .ts does: a text and a silent audio content) and answered completionStart, then the text "ok". The same models also
  // answered in us-west-2 at aws_review that day. In us-east-1, in the same window, every Claude model and Fable 5.2 of
  // the first check (Converse) and the embedder (InvokeModel) answered too; the image model is not offered there.
  {
    date: '2026-12-23',
    region: 'us-east-1',
    models: ['amazon.nova-2-5-sonic', 'amazon.nova-2-sonic-v1:0'],
  },
];

/**
 * (7.616.00) The models this deployment can grant that were NOT checked under `aws_review`, each with why (the docs
 * name them: docs/deployment.md `engineeringFableRetention`): a live check by someone with AWS access moves each one to
 * {@link AWS_REVIEW_CHECKED}, with its date. A model named nowhere fails the test, which also pins this list's exact
 * keys (growing it is a visible test edit, never a way out of a check); a synth that grants one of them warns
 * ({@link warnAwsReviewUnchecked}). Empty since the 2026-12-23 checks.
 */
export const AWS_REVIEW_NOT_CHECKED: Readonly<Record<string, string>> = {};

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
export function fableRetentionApplies(scope: Construct, roles: readonly string[]): boolean {
  return inferenceScopeOf(scope) !== 'eu'
    && roles.some((role) => role !== NEVER_LAUNCHED && agentModelsOf(scope, role, roles).length > 0);
}

/** `-c engineeringFableRetention`, strictly parsed (a typo fails the synth, never the opposite deployed). */
function fableRetentionOn(scope: Construct): boolean {
  return booleanContextFlag(scope.node.tryGetContext(FABLE_RETENTION_CONTEXT), FABLE_RETENTION_CONTEXT, true,
    `Use -c ${FABLE_RETENTION_CONTEXT}=true (the default) or false.`);
}

/** The foundation id of a model (a cross-region profile and its foundation model are one model). */
function foundationOf(id: string): string {
  return id.replace(/^(?:global|us|eu|apac)\./, '');
}

/** Every model one of {@link AWS_REVIEW_CHECKED}'s checks answered, by its foundation id. */
function checkedModels(): Set<string> {
  return new Set(AWS_REVIEW_CHECKED.flatMap((check) => check.models.map(foundationOf)));
}

/** Why a custom model is in the warning: no list can hold the deployment's own models. */
const CUSTOM_UNCHECKED = 'the deployment\'s own -c customModels: nothing checks them under aws_review';
/** Why a granted model is in the warning when AWS_REVIEW_NOT_CHECKED does not name it (its test then fails too). */
const UNLISTED = 'in no check and not in AWS_REVIEW_NOT_CHECKED';
/** Where the warning sends the operator for the account's mode and the way back (written there once, not here). */
const SEE_DOCS = 'To see the account\'s mode and how to set it back, see docs/deployment.md, engineeringFableRetention.';

/** What is so, by the switch: this deployment sets the mode, or may run in an account already at it. */
function modeSaid(on: boolean): string {
  return (on
    ? 'This deployment sets this account\'s Bedrock data retention in the region to aws_review '
      + `(-c ${FABLE_RETENTION_CONTEXT})`
    : `This deployment (-c ${FABLE_RETENTION_CONTEXT}=false) may run in an account already at aws_review in the region `
      + '(set by an earlier deploy with the switch on, by hand, or by another deployment or application)')
    + ', under which Bedrock invokes only models that support it';
}

/** Switched on, what turning the switch off does and does not do; switched off, nothing more. */
function switchWayOut(on: boolean): string {
  return on
    ? `; and -c ${FABLE_RETENTION_CONTEXT}=false stops this deployment setting the mode (Fable on Amazon Bedrock is `
      + 'then refused by name unless the account is already set; Fable on Kiro does not depend on it) but does not '
      + 'lower an account already at aws_review'
    : '';
}

/** The warning's text for `models` one feature grants, with that feature's own way out. */
function uncheckedWarning(feature: string, models: readonly string[], turnOff: string, on: boolean): string {
  // (the models that share a why, named together before it)
  const byWhy = new Map<string, string[]>();
  for (const id of models) {
    const why = feature === 'customModels' ? CUSTOM_UNCHECKED : (AWS_REVIEW_NOT_CHECKED[id] ?? UNLISTED);
    byWhy.set(why, [...(byWhy.get(why) ?? []), id]);
  }
  const named = [...byWhy].map(([why, ids]) => `${ids.join(', ')} (${why})`);
  const checks = AWS_REVIEW_CHECKED.map((check) => `${check.region}, ${check.date}`).join('; ');
  return `${modeSaid(on)}; it grants models that no aws_review check has covered: ${named.join('; ')}. Check each `
    + `under aws_review in a test account as the others were (${checks}) and add it as a check of its own to `
    + `AWS_REVIEW_CHECKED (lib/stacks/engineering-fable-retention.ts); or ${turnOff}${switchWayOut(on)}. ${SEE_DOCS}`;
}

/** The region warning's text: the checks' regions, and this deployment's (or that it is not known at synth). */
function regionWarning(region: string, on: boolean): string {
  const regions = [...new Set(AWS_REVIEW_CHECKED.map((check) => check.region))].join(', ');
  const here = cdk.Token.isUnresolved(region) ? 'this deployment\'s region is not known at synth'
    : `this deployment is in ${region}`;
  return `${modeSaid(on)}; the models in AWS_REVIEW_CHECKED were checked under aws_review in ${regions} only, and `
    + `${here} (the mode is per account and region). Check them in a test account in this region and add a check of `
    + `this region to AWS_REVIEW_CHECKED (lib/stacks/engineering-fable-retention.ts)${switchWayOut(on)}. ${SEE_DOCS}`;
}

/**
 * (7.616.00) A synth-time warning (`cdk synth` and `cdk deploy` print it with its ack id, `voc:awsReviewUnchecked:<id>`;
 * it fails neither, and changes no template: an annotation is in the assembly's metadata, never in a template)
 * wherever the retention resource is (the engineering agents on, {@link fableRetentionApplies}): switched on it sets
 * the mode, switched off the account may already be at it (switching off never lowers it), and the text says which.
 * One for each feature that grants models no check in {@link AWS_REVIEW_CHECKED} answered: the web search surface's GPT
 * models (`webSearch`: an enabled plugin reads with them, web-search-models.ts webSearchModelsInUse, on by default
 * with the web reviews plugin; only bin/ knows the plugins), the voice relay's Nova Sonic (`voicePersonas`) and the
 * deployment's own `-c customModels` (`customModels`); and one (`region`) where the stack's region is no check's
 * region, or is not known at synth. Returns the ack ids it warned.
 */
export function warnAwsReviewUnchecked(stack: cdk.Stack, roles: readonly string[],
  features: { readonly webSearchModels: boolean }): string[] {
  if (!engineeringAgentsEnabled(stack) || !fableRetentionApplies(stack, roles)) return [];
  const on = fableRetentionOn(stack);
  const checked = checkedModels();
  const voice = voiceSettings(stack);
  const granted: [string, readonly string[], string][] = [
    ['webSearch', features.webSearchModels ? WEB_SEARCH_MODELS : [],
      'disable the web reviews plugin (pluginStatus.web_reviews false in cdk.context.json; its web search reads with them)'],
    ['voicePersonas', voice === undefined ? [] : [voice.modelId], 'deploy with -c voicePersonas=false'],
    ['customModels', stackCustomModels(stack).map((model) => model.id), 'drop them from -c customModels'],
  ];
  const warnings = granted.map(([feature, models, turnOff]) => {
    const unchecked = models.filter((id) => !checked.has(foundationOf(id)));
    return [feature, unchecked.length === 0 ? undefined : uncheckedWarning(feature, unchecked, turnOff, on)] as const;
  });
  const checkedHere = AWS_REVIEW_CHECKED.some((check) => check.region === stack.region);
  const all = [...warnings, ['region', checkedHere ? undefined : regionWarning(stack.region, on)] as const];
  const warned = all.flatMap(([id, text]): [string, string][] => (text === undefined ? []
    : [[`voc:awsReviewUnchecked:${id}`, text]]));
  for (const [id, text] of warned) cdk.Annotations.of(stack).addWarningV2(id, text);
  return warned.map(([id]) => id);
}

/** The record's name beside the connections' path (`parameterPrefix` is `/[<prefix>-]voc/engineering/`). */
export function fableRetentionParameterName(parameterPrefix: string): string {
  return parameterBesideConnections(parameterPrefix, RETENTION_PARAMETER_PATH);
}

/** (7.617.00) The Fable price record's name (engineering-fable-price.ts), beside the retention record's. */
export function fablePriceParameterName(parameterPrefix: string): string {
  const folder = fableRetentionParameterName(parameterPrefix).slice(0, -RETENTION_PARAMETER_PATH.length);
  return `${folder}${PRICE_PARAMETER_PATH}`;
}

/** (7.616.00) The Agents API's record: `ENGINEERING_FABLE_RETENTION_PARAMETER`, the parameter's name, and
 *  `ssm:GetParameter` on exactly that parameter's ARN (a String parameter: no key), so the API reads it at request
 *  time, cached up to 60 s in each warm function (lambda/engineering/runtime/harness/retention_record.py): a mode the
 *  resource records reaches it within a minute of VocProcessingStack's deploy (within three after a throttle),
 *  whatever the deploy mode, and nothing in
 *  VocApiStack's template resolves it, so neither its deploy nor its rollback fails once VocProcessingStack has
 *  deleted it (the API then reads the unreadable record: Fable refused, readiness names the failed read). Switched off,
 *  `ENGINEERING_FABLE_RETENTION_SWITCH` `off` too, so readiness does not warn of the mode
 *  (engineering/readiness_aws.py); no grant and no variable where the deployment has no resource
 *  ({@link fableRetentionApplies}). (7.617.00) The same statement reads the Fable price record
 *  (`ENGINEERING_FABLE_PRICE_PARAMETER`, {@link fablePriceParameterName}: engineering-fable-price.ts), which
 *  readiness's `fable_price` reads the same way. Since 8.00.00 the statement is in `policy`, the Agents API role's
 *  customer-managed policy in VocCoreStack that the readiness checks' grants share (api-engineering-readiness.ts):
 *  the role attaches it before the function, which uses the role, deploys, so it never reads before it may; and a
 *  deployment where the record stops applying (`-c inferenceScope=eu`) changes that policy's content, never an export
 *  (its own policy, `FableRetentionRecordPolicy` in VocApiStack before, cost the stack a resource). */
export function grantFableRetentionRecord(policy: iam.ManagedPolicy, parameterPrefix: string,
  roles: readonly string[]): Record<string, string> {
  if (!fableRetentionApplies(policy, roles)) return {};
  const name = fableRetentionParameterName(parameterPrefix);
  // (7.617.00: the Fable price record, which the price resource writes where this one is: readiness reads it)
  const price = fablePriceParameterName(parameterPrefix);
  const stack = cdk.Stack.of(policy);
  policy.addStatements(new iam.PolicyStatement({
    sid: 'FableRetentionRecordRead', actions: ['ssm:GetParameter'],
    resources: [name, price].map((parameter) => stack.formatArn({
      service: 'ssm', resource: 'parameter', resourceName: parameter.slice(1),
      arnFormat: cdk.ArnFormat.SLASH_RESOURCE_NAME,
    })),
  }));
  return {
    [FABLE_RETENTION_PARAMETER_ENV]: name,
    [FABLE_PRICE_PARAMETER_ENV]: price,
    ...(fableRetentionOn(policy) ? {} : { [FABLE_RETENTION_SWITCH_ENV]: 'off' }),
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
export function agreementRetry(scope: Construct): string | undefined {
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
    // Subscribe only to Fable's listing (aws-marketplace:ProductId); ViewSubscriptions has no condition key.
    const statements = marketplaceSubscriptionStatements(marketplaceProductIdsOf([FABLE_MODEL_ID]),
      { view: 'FableModelSubscriptionView', subscribe: 'FableModelSubscription' });
    for (const statement of statements) handler.addToRolePolicy(statement);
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
