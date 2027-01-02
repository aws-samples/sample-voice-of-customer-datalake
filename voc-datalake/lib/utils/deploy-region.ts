/**
 * The deployment's region (8.00.00, the owner's decision of 2026-12-23): us-east-1 is the recommended and default
 * region for a NEW deployment; an EXISTING deployment never moves; customer data never lands in a region nobody named.
 * docs/deployment.md "Region" (#region) is the operator's view.
 *
 * bin/ builds every stack in `appRegion(CDK_DEFAULT_REGION)`, which the CDK CLI fills from the credentials (the
 * profile's region, or `AWS_REGION`). Every repo script (`scripts/refresh-api-stage.sh`, `frontend/scripts/deploy.sh`,
 * `scripts/update-env.sh`, `scripts/test-api.sh`) reads the stacks in the credentials' region too, so the rule never
 * moves the app to another region: it only lets a synth go on in the credentials' region, or stops it. Under the CDK
 * CLI with an account, before any stack is built (`checkDeployRegion`):
 *
 *   - `-c region=<r>` given: strictly an AWS region name, and the credentials' region, else the synth stops and says
 *     to run with `AWS_REGION=<r>`; nothing is read;
 *   - not given, and `[<prefix>-]VocCoreStack` exists in the credentials' region (CloudFormation DescribeStacks,
 *     lib/utils/deployed-record-read.ts `readStack`, its statuses read by workspaces-native-detect.ts
 *     `coreStackExists`): the deployment stays there, nothing said;
 *   - not given, and no such stack (a new deployment): us-east-1 goes on; any other region stops the synth, naming
 *     `AWS_REGION=us-east-1` and `-c region=<that region>`. Once deployed, the stack exists, so no later deploy needs
 *     the flag.
 *
 * A stack read that failed or cannot be trusted stops the synth, as for the projects' switch: never a guess. A run the
 * CDK CLI does not run (the unit tests, the audit's synth, `npx ts-node bin/…`, a packaging synth), or one with no
 * account, checks and reads nothing: its region is `CDK_DEFAULT_REGION`, else us-east-1, as before.
 */
import { z } from 'zod';

import { coreStackExists, coreStackName, type StackReadPurpose, type StackReader } from './workspaces-native-detect';

/** The context key that names the deployment's region (no other key of the app is called `region`). */
export const REGION_CONTEXT = 'region';
/** The recommended region, and a new deployment's default: every feature runs there. */
const RECOMMENDED_REGION = 'us-east-1';
/** Where docs/deployment.md explains the rule. */
const REGION_DOC = 'docs/deployment.md, "Region" (#region)';

/** An AWS region name: `us-east-1`, `ap-southeast-2`, `us-gov-west-1`, `cn-north-1`, `us-isob-east-1`. */
const RegionName = z.string().regex(/^[a-z]{2}(?:-gov|-iso[a-z]?)?-[a-z]+-\d{1,2}$/);

/** The stack read's purpose, for the refusal's words (workspaces-native-detect.ts `stackRefusal`). */
const REGION_PURPOSE: StackReadPurpose = {
  given: `no -c ${REGION_CONTEXT}`,
  decides: "to decide the deployment's region (an existing deployment stays where it is, a new one goes to " +
    `${RECOMMENDED_REGION})`,
};

/** The app's region, as bin/ builds every stack in it: the credentials' region the CDK CLI hands the app
 *  (`CDK_DEFAULT_REGION`), else us-east-1. */
export function appRegion(credentialsRegion: string | undefined): string {
  return credentialsRegion === undefined || credentialsRegion === '' ? RECOMMENDED_REGION : credentialsRegion;
}

/** `-c region` strictly: absent (undefined), or a region name; anything else throws. */
export function parseRegionFlag(raw: unknown): string | undefined {
  if (raw === undefined) return undefined;
  const parsed = RegionName.safeParse(raw);
  if (parsed.success) return parsed.data;
  const shown = typeof raw === 'string' ? JSON.stringify(raw) : String(raw);
  throw new Error(`Invalid -c ${REGION_CONTEXT}: ${shown}. Give an AWS region name ` +
    `such as ${RECOMMENDED_REGION}, the region of the credentials you deploy with (${REGION_DOC}).`);
}

/** Where bin/ checks the region: the flag as given (`given`), the app's region (the credentials'), the deployment's
 *  prefix and account, and whether the CDK CLI runs the app. */
export interface RegionCheck {
  readonly given: unknown;
  readonly region: string;
  readonly prefix: string | undefined;
  readonly account: string | undefined;
  readonly viaCli: boolean;
}

function otherRegionRefusal(named: string, region: string): string {
  return `-c ${REGION_CONTEXT}=${named} names another region than the credentials' (${region}). Every repo script ` +
    "(the API stage refresh, the frontend deploy, update-env.sh, test-api.sh) reads the stacks in the credentials' " +
    `region, so the two must be one: run with AWS_REGION=${named} (${REGION_DOC}).`;
}

function newDeploymentRefusal(region: string): string {
  return `A new deployment goes to ${RECOMMENDED_REGION}, the recommended region (every feature runs there: see ` +
    `${REGION_DOC}). Run with AWS_REGION=${RECOMMENDED_REGION}, or deploy here with -c ${REGION_CONTEXT}=${region}.`;
}

/**
 * The rule (the file's header), before any stack is built: resolves when the synth may go on in `check.region`,
 * rejects with the refusal's words otherwise. `readStack` is asked only under the CDK CLI with an account and no flag.
 */
export async function checkDeployRegion(check: RegionCheck, readStack: StackReader): Promise<void> {
  if (!check.viaCli || check.account === undefined) return;
  const named = parseRegionFlag(check.given);
  if (named !== undefined) {
    if (named !== check.region) throw new Error(otherRegionRefusal(named, check.region));
    return;
  }
  const stackName = coreStackName(check.prefix);
  const read = await readStack({ stackName, region: check.region, account: check.account });
  if (coreStackExists(read, check.prefix, stackName, REGION_PURPOSE)) return;
  if (check.region !== RECOMMENDED_REGION) throw new Error(newDeploymentRefusal(check.region));
}
