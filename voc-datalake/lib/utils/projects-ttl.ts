/**
 * `-c enableProjectsTtl=true` (7.552.00; the owner's go, after scripts/projects/scan_projects_ttl.py on the live table):
 * voc-projects expires the rows that carry a `ttl` and, since 8.00.00 (G123), streams their keys (KEYS_ONLY) to
 * voc-projects-ttl-audit, which records each TTL removal (lib/stacks/projects-ttl-audit.ts). Off by default: a deploy
 * without it leaves the table, and the app, as they were. Read once per construct tree, only `true` / 'true' (CLI
 * context arrives as a string): anything else is off. VocCoreStack (the table's TTL and stream) and bin/voc-datalake.ts
 * (the audit) read the same answer.
 */
import type { Node } from 'constructs';

const PROJECTS_TTL_CONTEXT = 'enableProjectsTtl';

/** Whether this deployment turned voc-projects' TTL (and its audit) on. */
export function projectsTtlEnabled(node: Node): boolean {
  const value: unknown = node.tryGetContext(PROJECTS_TTL_CONTEXT);
  return value === true || value === 'true';
}
