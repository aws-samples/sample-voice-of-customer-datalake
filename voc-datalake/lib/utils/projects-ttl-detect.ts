/**
 * voc-projects' TTL when the operator gives none (8.00.00, G123; lib/utils/projects-ttl.ts): no `-c enableProjectsTtl`
 * and no key in cdk.context.json. bin/ resolves it once, before any stack is built, the way it detects the projects'
 * switch (workspaces-native-detect.ts), with the same two reads and the same trust (deployed-flag-detect.ts):
 *
 *   - the deployed record (SSM `/[<prefix>-]voc/projects/ttl`) says `true` or `false`: that (what the last deploy
 *     built);
 *   - no record, and VocCoreStack does not exist in the account and region: on, a new deployment (it then writes the
 *     record, which keeps it on);
 *   - no record, and VocCoreStack exists: off, as before 8.00.00, with one info line saying how to turn it on (after
 *     scripts/projects/scan_projects_ttl.py, a deploy with `-c enableProjectsTtl=true`, which records it).
 *
 * A run the CDK CLI does not run reads nothing and builds it off, so their templates keep one shape; a CLI run with
 * no account builds it off too, and says so. Every read that cannot be trusted stops the synth: a "new" guessed over
 * an existing table would start expiring rows nobody checked.
 */
import { deploymentOf } from './context-record';
import { resolveDeployedFlag, type DeployedFlagResolution, type ResolvedDeployedFlag } from './deployed-flag-detect';
import { PROJECTS_TTL_CONTEXT, projectsTtlParameterName } from './projects-ttl';
import { coreStackName, type SwitchReaders } from './workspaces-native-detect';

/** Where bin/ resolves it (deployed-flag-detect.ts). */
export type ProjectsTtlResolution = DeployedFlagResolution;

/** The TTL as built: `on`; `notice`, the info line for VocCoreStack; `note`, what to print. */
export type ResolvedProjectsTtl = ResolvedDeployedFlag;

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

/** voc-projects' TTL for the deployment, before any stack is built (the module comment). */
export async function resolveProjectsTtl(check: ProjectsTtlResolution,
  readers: SwitchReaders): Promise<ResolvedProjectsTtl> {
  return resolveDeployedFlag(check, {
    context: PROJECTS_TTL_CONTEXT,
    parameterName: projectsTtlParameterName(check.prefix),
    recordMeaning: "voc-projects' TTL as last deployed",
    words: {
      subject: "voc-projects' TTL as deployed",
      reason: `A synth given no -c ${PROJECTS_TTL_CONTEXT} reads it to keep the TTL the last deploy built`,
    },
    purpose: {
      given: `no -c ${PROJECTS_TTL_CONTEXT} and no deployed record of it`,
      decides: "to decide voc-projects' TTL (an existing deployment keeps it off)",
    },
    withoutCli: false, withoutAccount: false, onNew: true, onExisting: false,
    existingNotice: existingProjectsTtlNotice(check.prefix),
    undetectedNote: undetectedNote(check.prefix),
  }, readers);
}
