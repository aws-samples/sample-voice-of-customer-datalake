/**
 * voc-projects' TTL (7.552.00; on by default for a new deployment since 8.00.00, G123): on, voc-projects expires the
 * rows that carry a `ttl` and streams their keys (KEYS_ONLY) to voc-projects-ttl-audit, which records each TTL removal
 * (lib/stacks/projects-ttl-audit.ts). Every TTL removal is recorded and none is a fixed cost (tenet 7, D4, D5).
 *
 *   -c enableProjectsTtl=true   on (an existing deployment, after scripts/projects/scan_projects_ttl.py on its table).
 *   -c enableProjectsTtl=false  off.
 *   (no -c)                     detected by bin/ before any stack is built (projects-ttl-detect.ts): on for a new
 *                               deployment, off for an existing one that has not turned it on, as its deployed record
 *                               says otherwise. A run that reads nothing builds it off.
 *
 * Deployed, the answer records itself: VocCoreStack writes the SSM parameter `/[<prefix>-]voc/projects/ttl` =
 * `"true"` or `"false"` (`writeProjectsTtlRecord`), kept on a stack delete exactly when the tables are
 * (`protectData`), so a later deploy without the `-c` keeps what the last one built: a new deployment's TTL stays on,
 * and an existing one's stays off until a deploy with `-c enableProjectsTtl=true`.
 *
 * bin/ resolves it once and sets the context to `"true"` or `"false"`; VocCoreStack (the table's TTL and stream) and
 * bin/ (the audit) read the same answer here. Only `true` / `'true'` and `false` / `'false'` (CLI context arrives as
 * a string); anything else throws, so a typo never deploys the opposite of what was meant.
 */
import type * as cdk from 'aws-cdk-lib';
import * as ssm from 'aws-cdk-lib/aws-ssm';
import type { Node } from 'constructs';

import { dataProtectionOf } from './data-protection';

export const PROJECTS_TTL_CONTEXT = 'enableProjectsTtl';

/** A raw context value: absent or empty → undefined (not given); `true` / `'true'` → on; `false` / `'false'` → off;
 *  anything else throws. */
export function parseProjectsTtl(raw: unknown): boolean | undefined {
  if (raw === undefined || raw === null || raw === '') return undefined;
  if (raw === true || raw === 'true') return true;
  if (raw === false || raw === 'false') return false;
  throw new Error(`Invalid -c ${PROJECTS_TTL_CONTEXT}=${JSON.stringify(raw)}: expected true or false.`);
}

/** Whether this deployment turned voc-projects' TTL (and its audit) on, from its context (bin/ sets it). */
export function projectsTtlEnabled(node: Node): boolean {
  return parseProjectsTtl(node.tryGetContext(PROJECTS_TTL_CONTEXT)) === true;
}

/** The parameter's path, the prefix on its `voc` segment as `DeploymentNaming.prefixed` places it. */
const PARAMETER_PATH = 'voc/projects/ttl';

/** `/voc/projects/ttl`, `/<prefix>-voc/projects/ttl` on a prefixed deployment. */
export function projectsTtlParameterName(prefix: string | undefined): string {
  return prefix === undefined ? `/${PARAMETER_PATH}` : `/${prefix}-${PARAMETER_PATH}`;
}

/** The TTL as deployed, written in `stack` (bin/: VocCoreStack, which holds the table and is always deployed) for the
 *  deployment with `prefix`: `"true"` or `"false"`, its removal policy the tables' (`protectData`). */
export function writeProjectsTtlRecord(stack: cdk.Stack, prefix: string | undefined, on: boolean): void {
  new ssm.StringParameter(stack, 'ProjectsTtlRecord', {
    parameterName: projectsTtlParameterName(prefix),
    stringValue: String(on),
    description: "The projects table's TTL (enableProjectsTtl) as last deployed: a deploy without -c enableProjectsTtl " +
      'keeps it (docs/deployment.md).',
  }).applyRemovalPolicy(dataProtectionOf(stack).removalPolicy);
}
