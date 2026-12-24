/**
 * The projects' switch when the operator gives none (8.00.00, the owner's decision; lib/utils/workspaces-native.ts):
 * no `-c workspacesNative` and no key for this prefix in cdk.context.json's record. bin/ resolves it once, before any
 * stack is built, and every stack and Lambda is built from the answer:
 *
 *   - the deployed record (SSM `/[<prefix>-]voc/projects/workspaces-native`) says `true`: on (born on workspaces, or
 *     migrated);
 *   - no record, and VocCoreStack does not exist in the account and region: on, a new deployment is born on
 *     workspaces (it then writes the record, which keeps it on);
 *   - no record, and VocCoreStack exists: off, as before 8.00.00, with one info line saying why (the migration into
 *     `default` is what turns such a deployment on, with `-c workspacesNative=true`).
 *
 * The record is read with workspaces-native.ts `deployedSwitchState`, the same read and the same account checks as
 * the guard of a switch given off; VocCoreStack's existence is CloudFormation DescribeStacks on its name, with the
 * same credentials (lib/utils/deployed-record-read.ts `readStack`), asked only once the record's "not found" came
 * from the deployment's own account. A stack in `REVIEW_IN_PROGRESS` (a change set never run), `DELETE_COMPLETE`, or
 * `ROLLBACK_COMPLETE` (a failed first create: every data resource is `RetainExceptOnCreate` or deleted, so it holds
 * nothing, and the CLI replaces it) counts as not there. One whose create is still running or failed to roll back
 * stops the synth, and so does every read that cannot be trusted: a "new" guessed over an existing stack would
 * strand its projects.
 *
 * bin/ hands it the same stack reader as the deployment's region check (lib/utils/deploy-region.ts, run first), wrapped
 * by `onceStackReader`, so a synth that needs VocCoreStack for both makes one DescribeStacks.
 *
 * A run the CDK CLI does not run (the unit tests, the audit's synth, `npx ts-node bin/…`) reads nothing and builds the
 * switch off, so their templates keep one deterministic shape; a CLI run with no account (no credentials) builds it
 * off too, and says so.
 */
import { deploymentOf } from './context-record';
import {
  SET_PROFILE, checkDeployedRecord, deployedRecordRequest, deployedSwitchState, workspacesNativeParameterName,
} from './workspaces-native';
import type {
  DeployedRead, DeployedRecordCheck, DeployedRecordReader, WorkspacesNativeAsk,
} from './workspaces-native';

/** What one DescribeStacks of VocCoreStack answered (lib/utils/deployed-record-read.ts reads it; a test passes its
 *  own): the stack's status, with whether the deployment's account holds it; no such stack; or, as for the deployed
 *  record, no usable credentials or the read's error by cause. */
export type StackRead =
  | { readonly kind: 'found'; readonly status: string; readonly account: 'deployment' | 'other' }
  | { readonly kind: 'not-found' }
  | Extract<DeployedRead, { kind: 'no-credentials' | 'failed' }>;

/** One read: the stack `stackName` in `region`, compared with `account` (the deployment's). */
export interface StackRequest {
  readonly stackName: string;
  readonly region: string;
  readonly account: string;
}

/** Reads a stack with the app's own credentials. */
export type StackReader = (request: StackRequest) => Promise<StackRead>;

/** `read`, asked at most once per stack, region and account: bin/'s one DescribeStacks of VocCoreStack serves both the
 *  deployment's region (lib/utils/deploy-region.ts) and the projects' switch, which ask for the same stack. */
export function onceStackReader(read: StackReader): StackReader {
  const reads = new Map<string, Promise<StackRead>>();
  return (request) => {
    const key = JSON.stringify([request.stackName, request.region, request.account]);
    const known = reads.get(key);
    if (known !== undefined) return known;
    const fresh = read(request);
    reads.set(key, fresh);
    return fresh;
  };
}

/** The two reads the resolution may make. */
export interface SwitchReaders {
  readonly record: DeployedRecordReader;
  readonly stack: StackReader;
}

/** VocCoreStack's name for the deployment with `prefix`, as bin/'s `stackId` names it (no `stackName` override). */
export function coreStackName(prefix: string | undefined): string {
  return prefix === undefined ? 'VocCoreStack' : `${prefix}-VocCoreStack`;
}

/** Statuses of a stack that holds nothing of a deployment. */
const NOT_THERE = new Set(['REVIEW_IN_PROGRESS', 'DELETE_COMPLETE', 'ROLLBACK_COMPLETE']);
/** Statuses of a first create not settled: neither "new" nor "existing" can be told yet. */
const UNSETTLED = new Set(['CREATE_IN_PROGRESS', 'ROLLBACK_IN_PROGRESS', 'ROLLBACK_FAILED']);

/** Why a synth reads VocCoreStack, for a refusal's words: what it was not given, and what the read decides. */
export interface StackReadPurpose {
  readonly given: string;
  readonly decides: string;
}

/** The projects' switch's read (this file). */
const SWITCH_PURPOSE: StackReadPurpose = {
  given: 'no -c workspacesNative and no record for this prefix',
  decides: "to decide the projects' switch (an existing deployment keeps it off)",
};

function stackRefusal(where: { prefix: string | undefined; stackName: string; purpose: StackReadPurpose },
  what: string, remedy: string): string {
  return `The read of CloudFormation stack ${where.stackName}, which tells a new deployment from an existing one ` +
    `for ${deploymentOf(where.prefix)}, ${what}. A synth given ${where.purpose.given} reads it ` +
    `${where.purpose.decides}, so it stops here: ${remedy}, then synthesize again.`;
}

const STACK_REMEDIES = {
  denied: `either the app's credentials are another account's (${SET_PROFILE}), or they lack ` +
    'cloudformation:DescribeStacks on it (grant it)',
  credentials: `the app's own credentials were refused or could not be obtained: refresh them, or ${SET_PROFILE}`,
  other: 'retry once the error has passed (a throttle, the network); if it names a missing module, install the ' +
    "app's dependencies (npm ci in voc-datalake)",
};

/** Whether `read` shows VocCoreStack there (`stackName`, the deployment with `prefix`); throws for every answer that
 *  cannot be trusted, and for a first create not settled, its words naming `purpose` (by default the switch's). */
export function coreStackExists(read: StackRead, prefix: string | undefined, stackName: string,
  purpose: StackReadPurpose = SWITCH_PURPOSE): boolean {
  const where = { prefix, stackName, purpose };
  if (read.kind === 'not-found') return false;
  if (read.kind === 'no-credentials') {
    throw new Error(stackRefusal(where, "could not run: the app's own AWS SDK found no usable credentials",
      SET_PROFILE));
  }
  if (read.kind === 'failed') {
    throw new Error(stackRefusal(where, `failed: ${read.error}`, STACK_REMEDIES[read.cause]));
  }
  if (read.account === 'other') {
    throw new Error(stackRefusal(where, "was answered by another account than the deployment's (the app's own " +
      "credentials are not the deploying account's)", SET_PROFILE));
  }
  if (UNSETTLED.has(read.status)) {
    throw new Error(stackRefusal(where, `found it ${read.status}, its first create not settled`,
      'wait for the create or its rollback to end, or delete a stack whose rollback failed'));
  }
  return !NOT_THERE.has(read.status);
}

/** The info line of an existing deployment the detection keeps off. */
export function existingDeploymentNotice(prefix: string | undefined): string {
  return `workspacesNative is off for ${deploymentOf(prefix)}: ${coreStackName(prefix)} already exists in this ` +
    `account and region and SSM parameter ${workspacesNativeParameterName(prefix)} is absent, so its projects stay ` +
    'in the deployment scope, as before 8.00.00. The migration turns it on: docs/multi-workspace.md, "The ' +
    'migration into `default`" (#the-migration-into-default-3h-m0-to-m4).';
}

function undetectedNote(prefix: string | undefined): string {
  return `workspacesNative is off for this synth of ${deploymentOf(prefix)}: it was not detected, the CDK CLI ` +
    'having found no account (no credentials). Give -c workspacesNative=true|false, or synthesize with credentials.';
}

/** The switch as built: `on`; `notice`, the info line for VocCoreStack; `note`, what to print. */
export interface ResolvedSwitch {
  readonly on: boolean;
  readonly notice?: string;
  readonly note?: string;
}

/** Where bin/ resolves the switch: as asked (`ask`), and where it reads (the fields of `DeployedRecordCheck`). */
export interface SwitchResolution extends Omit<DeployedRecordCheck, 'on'> {
  readonly ask: WorkspacesNativeAsk;
}

/** Whether the deployed record turns the switch on: `"true"` from the deployment's own account (one nothing confirms
 *  is refused, never taken for on); its "not found" from that account: not on. Every other read throws. */
function deployedOn(read: DeployedRead, prefix: string | undefined): boolean {
  if (deployedSwitchState(read, prefix, 'detect') === 'absent') return false;
  if (read.kind === 'value' && read.account !== 'deployment') {
    throw new Error(`SSM parameter ${workspacesNativeParameterName(prefix)} says on for ${deploymentOf(prefix)}, but ` +
      "nothing confirms the answering account as the deployment's, so the synth stops here: " + SET_PROFILE +
      ', then synthesize again.');
  }
  return true;
}

/**
 * The switch for the deployment, before any stack is built. Given (`ask.explicit`): its value, a switch given off
 * guarded by `checkDeployedRecord` as before. Not given: detected (the file's header), only by a CDK CLI run with an
 * account; any other run builds it off.
 */
export async function resolveWorkspacesNative(check: SwitchResolution,
  readers: SwitchReaders): Promise<ResolvedSwitch> {
  const { ask, ...where } = check;
  if (ask.explicit) return { on: ask.on, note: await checkDeployedRecord({ ...where, on: ask.on }, readers.record) };
  if (!where.viaCli) return { on: false };
  if (where.account === undefined) return { on: false, note: undetectedNote(where.prefix) };
  if (deployedOn(await readers.record(deployedRecordRequest(where, where.account)), where.prefix)) return { on: true };
  const stackName = coreStackName(where.prefix);
  const stack = await readers.stack({ stackName, region: where.region, account: where.account });
  if (coreStackExists(stack, where.prefix, stackName)) {
    return { on: false, notice: existingDeploymentNotice(where.prefix) };
  }
  return { on: true };
}
