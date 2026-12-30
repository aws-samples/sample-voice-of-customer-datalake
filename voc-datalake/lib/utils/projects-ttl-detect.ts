/**
 * voc-projects' TTL when the operator gives none (8.00.00, G123; lib/utils/projects-ttl.ts): no `-c enableProjectsTtl`
 * and no key in cdk.context.json. bin/ resolves it once, before any stack is built, the way it detects the projects'
 * switch (workspaces-native-detect.ts), with the same two reads and the same trust:
 *
 *   - the deployed record (SSM `/[<prefix>-]voc/projects/ttl`) says `true` or `false`: that (what the last deploy
 *     built);
 *   - no record, and VocCoreStack does not exist in the account and region: on, a new deployment (it then writes the
 *     record, which keeps it on);
 *   - no record, and VocCoreStack exists: off, as before 8.00.00, with one info line saying how to turn it on (after
 *     scripts/projects/scan_projects_ttl.py, a deploy with `-c enableProjectsTtl=true`, which records it).
 *
 * VocCoreStack's read is bin/'s one DescribeStacks (`onceStackReader`), shared with the region check and the switch.
 * A run the CDK CLI does not run (the unit tests, the audit's synth, `npx ts-node bin/…`) reads nothing and builds it
 * off, so their templates keep one shape; a CLI run with no account builds it off too, and says so. Every read that
 * cannot be trusted stops the synth (deployed-value-read.ts, coreStackExists): a "new" guessed over an existing
 * table would start expiring rows nobody checked.
 */
import { deploymentOf } from './context-record';
import { trustedDeployedValue, type DeployedValueWords } from './deployed-value-read';
import { PROJECTS_TTL_CONTEXT, projectsTtlParameterName } from './projects-ttl';
import { coreStackExists, coreStackName, type StackReadPurpose, type SwitchReaders } from './workspaces-native-detect';
import { bootstrapVersionParameterName } from './workspaces-native';

/** Where bin/ resolves it: the value given (undefined: none), the deployment, its account (undefined when the CDK CLI
 *  found none) and region, the bootstrap's qualifier context, and whether the CDK CLI runs it. */
export interface ProjectsTtlResolution {
  readonly given: boolean | undefined;
  readonly prefix: string | undefined;
  readonly account: string | undefined;
  readonly region: string;
  readonly bootstrapQualifier: unknown;
  readonly viaCli: boolean;
}

/** The TTL as built: `on`; `notice`, the info line for VocCoreStack; `note`, what to print. */
export interface ResolvedProjectsTtl {
  readonly on: boolean;
  readonly notice?: string;
  readonly note?: string;
}

const WORDS: DeployedValueWords = {
  subject: "voc-projects' TTL as deployed",
  reason: `A synth given no -c ${PROJECTS_TTL_CONTEXT} reads it to keep the TTL the last deploy built`,
};

const PURPOSE: StackReadPurpose = {
  given: `no -c ${PROJECTS_TTL_CONTEXT} and no deployed record of it`,
  decides: "to decide voc-projects' TTL (an existing deployment keeps it off)",
};

/** The info line of an existing deployment the detection keeps off. */
function existingProjectsTtlNotice(prefix: string | undefined): string {
  return `${PROJECTS_TTL_CONTEXT} is off for ${deploymentOf(prefix)}: ${coreStackName(prefix)} already exists in ` +
    `this account and region and SSM parameter ${projectsTtlParameterName(prefix)} is absent, so voc-projects ` +
    'expires nothing, as before 8.00.00. To turn it on, run scripts/projects/scan_projects_ttl.py on the table, then ' +
    `deploy once with -c ${PROJECTS_TTL_CONTEXT}=true (later deploys keep it): docs/deployment.md#projects-ttl.`;
}

function undetectedNote(prefix: string | undefined): string {
  return `${PROJECTS_TTL_CONTEXT} is off for this synth of ${deploymentOf(prefix)}: it was not detected, the CDK CLI ` +
    `having found no account (no credentials). Give -c ${PROJECTS_TTL_CONTEXT}=true|false, or synthesize with ` +
    'credentials.';
}

/** The record's value: `"true"` or `"false"`; anything else stops the synth, naming the parameter. */
function recordedOn(value: string, parameterName: string): boolean {
  if (value === 'true' || value === 'false') return value === 'true';
  throw new Error(`Invalid SSM parameter ${parameterName}: ${JSON.stringify(value)}. It holds "true" or "false" ` +
    `only, voc-projects' TTL as last deployed; give -c ${PROJECTS_TTL_CONTEXT}=true|false to rewrite it.`);
}

/** voc-projects' TTL for the deployment, before any stack is built (the module comment). */
export async function resolveProjectsTtl(check: ProjectsTtlResolution,
  readers: SwitchReaders): Promise<ResolvedProjectsTtl> {
  if (check.given !== undefined) return { on: check.given };
  if (!check.viaCli) return { on: false };
  const { account, prefix, region } = check;
  if (account === undefined) return { on: false, note: undetectedNote(prefix) };
  const parameterName = projectsTtlParameterName(prefix);
  const request = { parameterName, region, account,
    bootstrapParameterName: bootstrapVersionParameterName(check.bootstrapQualifier) };
  const deployed = trustedDeployedValue(await readers.record(request), { prefix, parameterName }, WORDS);
  if (deployed !== undefined) return { on: recordedOn(deployed, parameterName) };
  const stackName = coreStackName(prefix);
  if (coreStackExists(await readers.stack({ stackName, region, account }), prefix, stackName, PURPOSE)) {
    return { on: false, notice: existingProjectsTtlNotice(prefix) };
  }
  return { on: true };
}
