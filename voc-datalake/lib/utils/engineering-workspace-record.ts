/**
 * The engineering scope's deployed record (lib/utils/engineering-workspace.ts; the pattern of workspaces-native.ts's
 * own, 3h-S12a-2a): with `-c engineeringWorkspace=<id>`, VocCoreStack writes the SSM parameter
 * `/[<prefix>-]voc/migration/engineering-workspace` = the id (`writeEngineeringWorkspaceRecord`), kept on a stack delete exactly
 * when the tables are (`protectData`). Every synth the CDK CLI runs reads it back, before any stack is built (bin/, after
 * the projects' switch is resolved; `checkEngineeringWorkspaceRecord`, through lib/utils/deployed-record-read.ts, nothing
 * cached), and stops when:
 *
 *   - the parameter names an id and this synth has none (a fresh clone, a dropped key, a `cdk context --clear`): its
 *     engineering agents would go back to the `default` keys, which M2 left behind, and every run since the cut-over
 *     would vanish from them;
 *   - the parameter names another id than this synth's;
 *   - it holds anything but a workspace id;
 *   - the read cannot be trusted: another account answered, nothing confirms the answering account, no usable
 *     credentials for the app, or the read failed (closed: an unknown answer is never taken for "not deployed").
 *
 * Only the deployment's own "not found" lets a synth go ahead without an id or with its first one. Unlike the
 * projects' switch, it is read with the flag given too (so a second id is refused). Outside the CDK CLI (the unit
 * tests, the audit's synth, `npx ts-node bin/…`) nothing is read, and with no account (the CLI found no credentials)
 * nothing is read and the note says so: only cdk.context.json's record guards then. The way back on purpose is
 * deleting the parameter (docs/deployment.md).
 */
import type * as cdk from 'aws-cdk-lib';
import * as ssm from 'aws-cdk-lib/aws-ssm';

import { deploymentOf } from './context-record';
import { dataProtectionOf } from './data-protection';
import { ENGINEERING_WORKSPACE_CONTEXT_KEY, parseEngineeringWorkspace } from './engineering-workspace';
import {
  SET_PROFILE, bootstrapVersionParameterName, type DeployedRead, type DeployedRecordReader,
} from './workspaces-native';

/** The parameter's path, the prefix on its `voc` segment as `DeploymentNaming.prefixed` places it. Never under
 *  `voc/engineering/`: the connections' parameters live there, and the Agents API may write and delete them. */
const PARAMETER_PATH = 'voc/migration/engineering-workspace';

/** `/voc/migration/engineering-workspace`, `/<prefix>-voc/migration/engineering-workspace` on a prefixed
 *  deployment. */
export function engineeringWorkspaceParameterName(prefix: string | undefined): string {
  return prefix === undefined ? `/${PARAMETER_PATH}` : `/${prefix}-${PARAMETER_PATH}`;
}

/** Where bin/ is synthesizing: the id as decided (undefined: the scope `default`), the deployment, its account
 *  (undefined when the CDK CLI found none) and region, the bootstrap's qualifier context, and whether the CDK CLI runs
 *  it. */
export interface EngineeringWorkspaceCheck {
  readonly id: string | undefined;
  readonly prefix: string | undefined;
  readonly account: string | undefined;
  readonly region: string;
  readonly bootstrapQualifier: unknown;
  readonly viaCli: boolean;
}

function refusal(prefix: string | undefined, parameterName: string, what: string, remedy: string): string {
  return `The read of SSM parameter ${parameterName}, the engineering agents' workspace as deployed for ` +
    `${deploymentOf(prefix)}, ${what}. A synth reads it to refuse moving a deployment's engineering agents off the ` +
    `workspace they were deployed in, so it stops here: ${remedy}, then synthesize again.`;
}

/** Throws unless `read` is the deployment's own trusted answer; the read's value, or undefined for its not found. */
function trustedValue(read: DeployedRead, prefix: string | undefined, parameterName: string): string | undefined {
  if (read.kind === 'no-credentials') {
    throw new Error(refusal(prefix, parameterName, "could not run: the app's own AWS SDK found no usable credentials " +
      "while the CDK CLI has the deployment's account", SET_PROFILE));
  }
  if (read.kind === 'failed') {
    const remedies = {
      denied: `the app's credentials are another account's (${SET_PROFILE}), or they lack ssm:GetParameter on it`,
      credentials: `the app's own credentials were refused or could not be obtained: refresh them, or ${SET_PROFILE}`,
      other: 'retry once the error has passed (a throttle, the network)',
    };
    throw new Error(refusal(prefix, parameterName, `failed: ${read.error}`, remedies[read.cause]));
  }
  if (read.account === 'other') {
    throw new Error(refusal(prefix, parameterName, "was answered by another account than the deployment's",
      SET_PROFILE));
  }
  if (read.kind === 'not-found') {
    if (read.account === 'deployment') return undefined;
    throw new Error(refusal(prefix, parameterName, "found nothing, and nothing confirms the answering account as the " +
      `deployment's (the CDK bootstrap's version parameter was ${read.account === 'unbootstrapped' ? 'not there' :
        'not readable'})`, "bootstrap the account with npm run cdk:bootstrap, or point the app's credentials at the " +
      "deployment's account (AWS_PROFILE; the CDK CLI's --profile is not passed to the app)"));
  }
  return read.value;
}

/**
 * bin/'s check of the engineering scope against its deployed record, after every stack is built and before the
 * assembly is written (it changes no template, it can only refuse; see the module comment). Resolves to what to print.
 */
export async function checkEngineeringWorkspaceRecord(check: EngineeringWorkspaceCheck,
  read: DeployedRecordReader): Promise<string | undefined> {
  if (!check.viaCli) return undefined;
  const parameterName = engineeringWorkspaceParameterName(check.prefix);
  if (check.account === undefined) {
    return `SSM parameter ${parameterName}, the engineering agents' workspace as deployed for ` +
      `${deploymentOf(check.prefix)}, is UNKNOWN to this synth: it was not read, the CDK CLI having found no account ` +
      "(no credentials). Only voc-datalake/cdk.context.json's record guards it.";
  }
  const deployed = trustedValue(await read({ parameterName, region: check.region, account: check.account,
    bootstrapParameterName: bootstrapVersionParameterName(check.bootstrapQualifier) }), check.prefix, parameterName);
  if (deployed === undefined || deployed === check.id) return undefined;
  try {
    parseEngineeringWorkspace(deployed);
  } catch {
    throw new Error(`Invalid SSM parameter ${parameterName}: ${JSON.stringify(deployed)}. It holds the default ` +
      "workspace's id only; to put the engineering agents back on the scope default on purpose, delete the parameter " +
      '(docs/deployment.md).');
  }
  const given = check.id === undefined ? 'this synth has none' : `this synth names ${check.id}`;
  throw new Error(`SSM parameter ${parameterName} records the engineering agents' workspace ${deployed} for ` +
    `${deploymentOf(check.prefix)}, deployed with -c ${ENGINEERING_WORKSPACE_CONTEXT_KEY}=${deployed}, but ${given}: ` +
    'their runs, connections and memory since the cut-over are under that id. Keep it: deploy with ' +
    `-c ${ENGINEERING_WORKSPACE_CONTEXT_KEY}=${deployed} and record it in voc-datalake/cdk.context.json. To change it on ` +
    `purpose (docs/deployment.md), delete the parameter first (aws ssm delete-parameter --name ${parameterName}).`);
}

/**
 * The scope's deployed record, written in `stack` (bin/: VocCoreStack, which holds the tables and is always deployed)
 * with the flag (`id`), for the deployment with `prefix`: the id, its removal policy the tables' (`protectData`).
 * Nothing without the flag, so the default synth does not move.
 */
export function writeEngineeringWorkspaceRecord(stack: cdk.Stack, prefix: string | undefined,
  id: string | undefined): void {
  if (id === undefined) return;
  new ssm.StringParameter(stack, 'EngineeringWorkspaceRecord', {
    parameterName: engineeringWorkspaceParameterName(prefix),
    stringValue: id,
    description: "The engineering agents' workspace (engineeringWorkspace) for this deployment: their data is keyed " +
      'under this id. Delete only to change it on purpose (docs/deployment.md).',
  }).applyRemovalPolicy(dataProtectionOf(stack).removalPolicy);
}
