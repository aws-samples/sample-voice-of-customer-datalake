/**
 * The projects' switch (3h-S12a-1; docs/multi-workspace.md, "3h, the switch"): on, the projects seam resolves the
 * request's workspace; off, the projects API ignores `X-Workspace-Id`, as it always has.
 *
 *   -c workspacesNative=false  the seam off.
 *   -c workspacesNative=true   `PROJECTS_RESOLVE=true` on every Lambda: lambda/shared/project_request_scope.py
 *                              `RESOLVE` reads it once at start, so every project route resolves the request's
 *                              workspace, and a route not yet per workspace (`NOT_YET`) answers 409
 *                              `not_per_workspace_yet` naming its slice.
 *   (no -c, no record)         detected (8.00.00, workspaces-native-detect.ts): on for a new deployment (VocCoreStack
 *                              not there yet) and for one whose deployed record says on; off, with an info line, for
 *                              an existing deployment that has not migrated. A run that reads nothing builds it off.
 *
 * A deployment that already holds the deployment's own projects turns the seam on only through the migration's
 * cut-over (3h-S12b, M3), which deploys `-c workspacesNative=true` once its rows are in `default`; detection never
 * turns it on there. Read from CDK context like `inferenceScope`; an unknown value throws, so a typo never deploys a
 * half-switched app. Off sets nothing, so an off deployment's templates do not move.
 *
 * Recorded per deployment (3h-S12a-2a), as an operator's local, uncommitted edit (a committed record would ship to
 * every clone; lib/test-support/synth-app.ts leaves the key out of the fixtures' context): `"workspacesNative":
 * {"b": true}` in `voc-datalake/cdk.context.json`, keyed by
 * the deployment prefix (`"(no prefix)"` for the deployment without one), because one checkout deploys several
 * (docs/deployment.md, "Two Deployments"). Without a `-c`, CDK reads the record as the context itself and the current
 * prefix's key decides (absent: detected). bin/voc-datalake.ts checks a `-c` against the file's record for the current
 * prefix (`workspacesNativeSwitch`) and hands the answer to the aspect: a `-c` that contradicts it fails the synth,
 * naming the key to edit; on from `-c` alone, the synth warns. That local record guards only against an explicit
 * `-c workspacesNative=false`.
 * With it on, the projects API refuses a request that names no workspace (409 `workspace_required`).
 *
 * Deployed, the switch records itself too, outside the checkout: with it on, VocCoreStack writes the SSM parameter
 * `/[<prefix>-]voc/projects/workspaces-native` = `"true"` (`writeDeployedRecord`), kept on a stack delete exactly
 * when the tables are (`protectData`). A synth the CDK CLI runs reads it back directly, before any stack is built,
 * unless the switch is given on (SSM GetParameter, lib/utils/deployed-record-read.ts, nothing cached), and trusts
 * "not found" only from the deployment's own account. Given off (`checkDeployedRecord`), `"true"` fails the synth (a
 * `-c workspacesNative=false`, a record saying false; the way off on purpose is deleting the parameter,
 * docs/deployment.md); not given, `"true"` turns it on (workspaces-native-detect.ts). Any other value, an answer from
 * another account or from one nothing confirms, no usable credentials for the app, and a failed read fail the synth
 * either way. The read
 * uses the app's own credentials (the SDK's default chain: AWS_PROFILE, the environment's keys, an instance role),
 * not the CLI's `--profile`. Read nothing, and only the local record and the `-c` decide: the switch given on, no
 * account (the CLI found no credentials: the synth says so), and any runner that is
 * not the CDK CLI (`npx ts-node bin/…`, the unit tests, the audit's synth), as when an assembly synthesized that
 * way is deployed later (`cdk deploy --app cdk.out`); not given, such a run builds the switch off.
 *
 * The deployment's other shared stores (people, a Promote, the automations, the brief) are split per workspace on
 * every deployment since 8.00.00, whatever this switch says (lambda/shared/project_request_scope.py): a request that
 * names a workspace reads and writes that workspace's rows, one that names none the deployment's.
 */
import { rmSync } from 'node:fs';
import { join } from 'node:path';
import * as cdk from 'aws-cdk-lib';
import * as lambda from 'aws-cdk-lib/aws-lambda';
import * as ssm from 'aws-cdk-lib/aws-ssm';
import type { IConstruct } from 'constructs';

import {
  CONTEXT_FILE as FILE, contextFileEntry, deploymentOf, prefixRecordValue, recordKey,
} from './context-record';
import { dataProtectionOf } from './data-protection';
import { validateDeploymentPrefix } from './naming';

const CONTEXT_KEY = 'workspacesNative';
/** LOCKSTEP with lambda/shared/project_request_scope.py `RESOLVE_ENV` and its one value, `RESOLVE_ON`. */
export const PROJECTS_RESOLVE_ENV = 'PROJECTS_RESOLVE';
export const PROJECTS_RESOLVE_ON = 'true';

/** A raw context value: absent, empty, `false` or `'false'` → off; `true` or `'true'` → on; anything else throws. */
export function parseWorkspacesNative(raw: unknown): boolean {
  if (raw === undefined || raw === null || raw === '' || raw === false || raw === 'false') return false;
  if (raw === true || raw === 'true') return true;
  throw new Error(`Invalid -c ${CONTEXT_KEY}=${JSON.stringify(raw)}: expected true or false.`);
}


/** The value cdk.context.json records for `prefix` (undefined: no record, or none for it); a record that is not keyed
 *  by prefix, or a value that is not a boolean, throws, naming the file. */
function recordedFor(record: unknown, prefix: string | undefined): boolean | undefined {
  const value = prefixRecordValue(record, prefix, { key: CONTEXT_KEY, what: 'the switch', example: '{"b": true}' });
  if (value === undefined || value === true || value === false) return value;
  throw new Error(`Invalid "${CONTEXT_KEY}": {"${recordKey(prefix)}": ${JSON.stringify(value)}} in ${FILE}: ` +
    'expected true or false.');
}

function contradiction(prefix: string | undefined, recorded: boolean): string {
  const undo = recorded ? ' Turning it off strands every project already in a workspace, and new ones land in the ' +
    "deployment's PROJECT# rows." : '';
  return `-c ${CONTEXT_KEY}=${String(!recorded)} contradicts ${FILE}, which records "${CONTEXT_KEY}": ` +
    `{"${recordKey(prefix)}": ${String(recorded)}} for ${deploymentOf(prefix)}. To change it, edit or remove that ` +
    `key and deploy without the -c.${undo}`;
}

/** What a synth says when the switch is on from `-c` alone for `prefix`. */
export function unrecordedNote(prefix: string | undefined): string {
  return `-c ${CONTEXT_KEY}=true is given on the command line only, for ${deploymentOf(prefix)}: a later CLI ` +
    'deploy without the -c keeps it on once the deployed record says on, but a run that reads nothing (no account, ' +
    `not the CDK CLI) builds it off again. Record "${CONTEXT_KEY}": {"${recordKey(prefix)}": true} in ${FILE} for ` +
    'this prefix to keep it on there too.';
}

/** cdk.context.json's own `workspacesNative` (`file`); undefined when the file or the key is absent. */
export function recordedWorkspacesNative(file: string): unknown {
  return contextFileEntry(file, CONTEXT_KEY);
}

/** The switch as the operator gave it: `on`, and whether they gave it at all (`explicit`: a `-c`, or this prefix's key in
 *  cdk.context.json's record). Not given, bin/ detects it (workspaces-native-detect.ts); `on` is then false, what a
 *  run that reads nothing builds. `unrecorded`: on from `-c` alone. */
export interface WorkspacesNativeAsk {
  readonly on: boolean;
  readonly explicit: boolean;
  readonly unrecorded: boolean;
}

/**
 * The one decision of the switch for the deployment with `prefix`: `context` is the value the synth runs with, a
 * `-c` or, without one, cdk.context.json's record itself; `recorded` the file's own (`recordedWorkspacesNative`,
 * undefined where it is not read). A `-c` that contradicts the record for this prefix throws, naming the key to edit;
 * `unrecorded`: on from `-c` alone, which a run that reads nothing could drop.
 */
export function workspacesNativeSwitch(context: unknown, recorded: unknown,
  prefix: string | undefined): WorkspacesNativeAsk {
  const kept = recordedFor(recorded, prefix);
  if (typeof context === 'object' && context !== null) {
    // No -c: CDK read cdk.context.json's record as the context itself.
    const value = recordedFor(context, prefix);
    return { on: value === true, explicit: value !== undefined, unrecorded: false };
  }
  const on = parseWorkspacesNative(context);
  if (context !== undefined && kept !== undefined && kept !== on) throw new Error(contradiction(prefix, kept));
  return { on, explicit: context !== undefined || kept !== undefined, unrecorded: on && kept !== true };
}

/** Whether `scope`'s app turned the projects seam on, from its context alone (a fixture's app; bin/ passes its own). */
export function workspacesNativeOf(scope: IConstruct): boolean {
  const prefix = validateDeploymentPrefix(scope.node.tryGetContext('deploymentPrefix'));
  return workspacesNativeSwitch(scope.node.tryGetContext(CONTEXT_KEY), undefined, prefix).on;
}

/** Every Lambda, Python and Node alike: a missed reader would stay on the deployment's rows while the others split. */
class ProjectsResolveEnvAspect implements cdk.IAspect {
  visit(node: IConstruct): void {
    if (node instanceof lambda.Function) node.addEnvironment(PROJECTS_RESOLVE_ENV, PROJECTS_RESOLVE_ON);
  }
}

/** Set `PROJECTS_RESOLVE=true` on every function under `scope` when the switch is on (`on`, as bin/ decided it;
 *  else the scope's context, by the same `workspacesNativeSwitch`); a no-op when off. */
export function applyWorkspacesNativeEnv(scope: IConstruct, on: boolean = workspacesNativeOf(scope)): void {
  if (!on) return;
  cdk.Aspects.of(scope).add(new ProjectsResolveEnvAspect());
}

// ── The deployed record, read from SSM ───────────────────────────────────────────────────────────────────────────

/** The parameter's path, the prefix on its `voc` segment as `DeploymentNaming.prefixed` places it (as Radar's). */
const PARAMETER_PATH = 'voc/projects/workspaces-native';
/** The parameter's one value: the switch on. */
export const DEPLOYED_ON = 'true';
/** `/voc/projects/workspaces-native`, `/<prefix>-voc/projects/workspaces-native` on a prefixed deployment (SSM is
 *  account- and region-scoped, so neither is in the name). */
export function workspacesNativeParameterName(prefix: string | undefined): string {
  return prefix === undefined ? `/${PARAMETER_PATH}` : `/${prefix}-${PARAMETER_PATH}`;
}

/** The CDK bootstrap's version parameter for `qualifier` (absent: the default), which every bootstrapped account and
 *  region holds: its ARN names the account that answered a read. */
export function bootstrapVersionParameterName(qualifier: unknown): string {
  const named = typeof qualifier === 'string' && qualifier !== ''
    ? qualifier : cdk.DefaultStackSynthesizer.DEFAULT_QUALIFIER;
  return `/cdk-bootstrap/${named}/version`;
}

/** Whose answer a read is: the deployment's account; another account; or none confirmed, the bootstrap's version
 *  parameter not there (`unbootstrapped`) or not readable (`unreadable`), and no account id on the credentials. */
export type AnsweringAccount = 'deployment' | 'other' | 'unbootstrapped' | 'unreadable';

/** What one read of the deployed record answered (lib/utils/deployed-record-read.ts reads it; a test passes its own):
 *  the parameter's value, or none there, each with whose account answered; no usable credentials for the app's own
 *  SDK; or the read's error, by cause: `denied` (access denied), `credentials` (the credentials refused or not
 *  obtained: an expired or invalid token, a role assumption refused), `other` (throttling, the network). */
export type DeployedRead =
  | { readonly kind: 'value'; readonly value: string; readonly account: AnsweringAccount }
  | { readonly kind: 'not-found'; readonly account: AnsweringAccount }
  | { readonly kind: 'no-credentials' }
  | { readonly kind: 'failed'; readonly error: string; readonly cause: 'denied' | 'credentials' | 'other' };

/** One read: `parameterName` in `region`, compared with `account` (the deployment's), the bootstrap's version
 *  parameter (`bootstrapParameterName`) naming the answering account when the record is not found. */
export interface DeployedRecordRequest {
  readonly parameterName: string;
  readonly region: string;
  readonly account: string;
  readonly bootstrapParameterName: string;
}

/** Reads the deployed record with the app's own credentials. */
export type DeployedRecordReader = (request: DeployedRecordRequest) => Promise<DeployedRead>;

/** Where bin/ is synthesizing: the switch as decided, the deployment, its account (undefined when the CDK CLI found
 *  none) and region, the bootstrap's qualifier context, and whether the CDK CLI runs it (`CDK_CLI_VERSION` set:
 *  `cdk synth`, `diff`, `deploy`, `destroy`, `ls`, `bootstrap`). */
export interface DeployedRecordCheck {
  readonly on: boolean;
  readonly prefix: string | undefined;
  readonly account: string | undefined;
  readonly region: string;
  readonly bootstrapQualifier: unknown;
  readonly viaCli: boolean;
}

/** How to point the app's own credentials at the deploying account (the CLI's `--profile` is not passed to it). */
export const SET_PROFILE = "set AWS_PROFILE to the deploying account's profile (the CDK CLI's --profile is not passed " +
  'to the app), or export its credentials';

function deployedContradiction(prefix: string | undefined, parameterName: string): string {
  return `SSM parameter ${parameterName} records the projects' switch on for ${deploymentOf(prefix)}, deployed ` +
    'with -c workspacesNative=true, but this synth has it off: its projects live in workspaces, and with the switch ' +
    `off the API would serve the deployment's empty rows. Keep it on: deploy with -c ${CONTEXT_KEY}=true and record ` +
    `"${CONTEXT_KEY}": {"${recordKey(prefix)}": true} in ${FILE}. To turn it off on purpose (docs/deployment.md), ` +
    `delete the parameter first (aws ssm delete-parameter --name ${parameterName}).`;
}

/** Why a synth reads the deployed record, as its refusals say: the switch given off (`guard`), or not given at all
 *  (`detect`, workspaces-native-detect.ts). */
export type ReadPurpose = 'guard' | 'detect';
const PURPOSES: Record<ReadPurpose, string> = {
  guard: 'A synth with the switch off reads it to refuse turning a deployment born on workspaces off',
  detect: `A synth given no -c ${CONTEXT_KEY} and no record for this prefix reads it to tell a deployment born on ` +
    'workspaces from one that is not',
};

function readRefusal(prefix: string | undefined, parameterName: string, what: string, remedy: string,
  purpose: ReadPurpose): string {
  return `The read of SSM parameter ${parameterName}, the projects' switch as deployed for ${deploymentOf(prefix)}, ` +
    `${what}. ${PURPOSES[purpose]}, so it stops here: ${remedy}, then synthesize again.`;
}

function unreadNote(prefix: string | undefined, parameterName: string, why: string): string {
  return `SSM parameter ${parameterName}, the projects' switch as deployed for ${deploymentOf(prefix)}, is ` +
    `UNKNOWN to this synth: ${why}. Only ${FILE}'s record guards it.`;
}

/** A refused read's words: no usable credentials, or a failed read, each cause with its remedy. */
function failureRefusal(read: Extract<DeployedRead, { kind: 'no-credentials' | 'failed' }>,
  prefix: string | undefined, parameterName: string, purpose: ReadPurpose): string {
  if (read.kind === 'no-credentials') {
    return readRefusal(prefix, parameterName, "could not run: the app's own AWS SDK found no usable credentials " +
      '(none, an expired SSO session, an MFA profile it cannot prompt for, a failed instance metadata read), while ' +
      "the CDK CLI has the deployment's account", SET_PROFILE, purpose);
  }
  const remedies = {
    denied: `either the app's credentials are another account's (${SET_PROFILE}), or they lack ssm:GetParameter ` +
      'on it (grant it)',
    credentials: `the app's own credentials were refused or could not be obtained: refresh them, or ${SET_PROFILE}`,
    // Throttling, the network, or an answer without a value (which no retry fixes): a denial is `denied`'s.
    other: 'retry once the error has passed (a throttle, the network); if it persists, check that the parameter ' +
      'holds a value and that the credentials have ssm:GetParameter on it',
  };
  return readRefusal(prefix, parameterName, `failed: ${read.error}`, remedies[read.cause], purpose);
}

/** A "not found" from an account nothing confirms as the deployment's: why it is refused. */
function unconfirmedRefusal(account: 'unbootstrapped' | 'unreadable', prefix: string | undefined,
  parameterName: string, purpose: ReadPurpose): string {
  if (account === 'unbootstrapped') {
    return readRefusal(prefix, parameterName, 'found nothing, and nothing confirms the answering account as the ' +
      "deployment's: the CDK bootstrap's version parameter is not there either", 'this account and region are not ' +
      "bootstrapped, or the app's credentials are another account's: bootstrap with npm run cdk:bootstrap (which " +
      "does not synthesize the app), or set AWS_PROFILE to the deployment's account's profile (the CDK CLI's " +
      '--profile is not passed to the app)', purpose);
  }
  return readRefusal(prefix, parameterName, "found nothing, but the answering account could not be confirmed as the " +
    "deployment's (the CDK bootstrap's version parameter was not readable, and the credentials carry no account id)",
  "set AWS_PROFILE to the deployment's account's profile (the CDK CLI's --profile is not passed to the app), grant " +
    'the credentials ssm:GetParameter on /cdk-bootstrap/* and on the parameter, or put the bootstrap qualifier in ' +
    'context (@aws-cdk/core:bootstrapQualifier)', purpose);
}

/**
 * The verdict on one read for the deployment with `prefix`: `on` (it holds `"true"`: the deployment was born on
 * workspaces, or migrated), or `absent` (the deployment's own "not found"). Throws (the synth stops) for any other
 * value; an answer from another account than the deployment's; a "not found" from an account nothing confirms as the
 * deployment's; no usable credentials for the app while the CLI has the deployment's account; a failed read (closed:
 * an unknown answer is never taken for "not deployed"). `purpose` words the refusals.
 */
export function deployedSwitchState(read: DeployedRead, prefix: string | undefined,
  purpose: ReadPurpose): 'on' | 'absent' {
  const parameterName = workspacesNativeParameterName(prefix);
  if (read.kind === 'no-credentials' || read.kind === 'failed') {
    throw new Error(failureRefusal(read, prefix, parameterName, purpose));
  }
  if (read.account === 'other') {
    throw new Error(readRefusal(prefix, parameterName, "was answered by another account than the deployment's (the " +
      "app's own credentials are not the deploying account's)", SET_PROFILE, purpose));
  }
  if (read.kind === 'not-found') {
    // Unconfirmed is refused too (decided by voc-mp-e under the owner's standing word, 2026-12-05): a deploy, diff or
    // synth with the default synthesizer needs the target account bootstrapped, so the deploying account's own
    // credentials find the bootstrap's version parameter and its ARN; "not found" from an account nothing names
    // could be another account's, with the deploy going ahead against the deployment's. The first bootstrap, before
    // that parameter exists, does not come here: npm run cdk:bootstrap runs the CLI without the app (`--app=`).
    if (read.account === 'deployment') return 'absent';
    throw new Error(unconfirmedRefusal(read.account, prefix, parameterName, purpose));
  }
  if (read.value === DEPLOYED_ON) return 'on';
  throw new Error(`Invalid SSM parameter ${parameterName}: ${JSON.stringify(read.value)}. It holds ` +
    `"${DEPLOYED_ON}" only, the projects' switch on; to turn the switch off on purpose, delete the parameter ` +
    '(docs/deployment.md).');
}

/** The request for the deployed record of `check`'s deployment, in its account (`account`). */
export function deployedRecordRequest(check: Omit<DeployedRecordCheck, 'on'>, account: string): DeployedRecordRequest {
  return { parameterName: workspacesNativeParameterName(check.prefix), region: check.region, account,
    bootstrapParameterName: bootstrapVersionParameterName(check.bootstrapQualifier) };
}

/**
 * The guard of a switch given off, before any stack is built (it changes no template, it can only refuse): with the
 * CDK CLI running the app, `read` the deployed record in the deployment's account and refuse a `"true"` (and every
 * read `deployedSwitchState` refuses). With the switch on, or outside the CLI (the unit tests, the audit's synth,
 * `npx ts-node bin/…`: nothing calls AWS), nothing is read and the local record and the `-c` decide alone; with no
 * account (the CLI found no credentials) nothing is read either, and the note says so. Resolves to what to print.
 */
export async function checkDeployedRecord(check: DeployedRecordCheck,
  read: DeployedRecordReader): Promise<string | undefined> {
  if (check.on || !check.viaCli) return undefined;
  const parameterName = workspacesNativeParameterName(check.prefix);
  if (check.account === undefined) {
    return unreadNote(check.prefix, parameterName, 'it was not read, the CDK CLI having found no account (no ' +
      'credentials)');
  }
  if (deployedSwitchState(await read(deployedRecordRequest(check, check.account)), check.prefix, 'guard') === 'on') {
    throw new Error(deployedContradiction(check.prefix, parameterName));
  }
  return undefined;
}

/**
 * The switch's deployed record, written in `stack` (bin/: VocCoreStack, which holds the tables and is always
 * deployed) while the switch is `on`, for the deployment with `prefix`: `"true"`, its removal policy the tables'
 * (`protectData`: kept on a stack delete that keeps them). Nothing with the switch off.
 */
export function writeDeployedRecord(stack: cdk.Stack, prefix: string | undefined, on: boolean): void {
  if (!on) return;
  new ssm.StringParameter(stack, 'WorkspacesNativeRecord', {
    parameterName: workspacesNativeParameterName(prefix),
    stringValue: DEPLOYED_ON,
    description: "The projects' switch (workspacesNative) is on for this deployment: its projects live in " +
      'workspaces. Delete only to turn the switch off on purpose (docs/deployment.md).',
  }).applyRemovalPolicy(dataProtectionOf(stack).removalPolicy);
}

/** On a refused synth: the assembly's manifest in `outdir` (`CDK_OUTDIR`, set by the CDK CLI), removed if a
 *  previous synth left one, so a later `cdk deploy --app cdk.out` finds no assembly to deploy. Only that file, and
 *  nothing without an outdir; the rest of a stale cdk.out stays (without its manifest it is no assembly). */
export function dropStaleManifest(outdir: string | undefined): void {
  if (outdir === undefined || outdir === '') return;
  rmSync(join(outdir, 'manifest.json'), { force: true });
}
