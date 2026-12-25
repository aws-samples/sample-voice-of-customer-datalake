/**
 * The migration's default for the erasure, between M2's engineering copy and M3's step 7 (3g3-c Option A's rest,
 * slice 2b; TENETS.md D5; voc-lead's choice (b), 2026-12-12: the literal id, never the any-id pattern, tenet 6).
 *
 *   (absent)                        the erasure walks the engineering scope alone (`default`, or with
 *                                   -c engineeringWorkspace `default` then the id).
 *   -c migrationDefault=ws_<26>     the migration's default's id, deployed after create-default and before M2's
 *                                   `engineering` and `engineering-agents` steps: voc-retention gets the engineering
 *                                   erasure's grants for that one id beside `default`'s and `MIGRATION_DEFAULT_WORKSPACE`,
 *                                   so an erasure by email reaches the copies M2 writes under it
 *                                   (lambda/jobs/retention/engineering_lineage.py `walked_scopes`). M2's two steps
 *                                   refuse until the function carries it (scripts/workspaces/migrate_copy.py).
 *
 * Refused beside -c engineeringWorkspace: M3's step 7 deploy sets that one to the same id, which gives the erasure the
 * same two scopes, so the operator drops this flag at that deploy (docs/multi-workspace.md, the runbook).
 */
import type { IConstruct } from 'constructs';

import {
  DEFAULT_ENGINEERING_SCOPE, ENGINEERING_WORKSPACE_CONTEXT_KEY, engineeringScopeOf, engineeringWorkspaceOf,
  workspaceIdContextOf,
} from './engineering-workspace';

/** The context key. */
export const MIGRATION_DEFAULT_CONTEXT_KEY = 'migrationDefault';
/** voc-retention's variable. LOCKSTEP with lambda/jobs/retention/engineering_lineage.py `MIGRATION_DEFAULT_ENV` and
 *  scripts/workspaces/migrate_copy.py's check. */
const MIGRATION_DEFAULT_ENV = 'MIGRATION_DEFAULT_WORKSPACE';

/** The id `-c migrationDefault` names, or undefined without it; a value that is not a workspace id, or the flag beside
 *  -c engineeringWorkspace, throws, saying what to do. */
export function migrationDefaultOf(scope: IConstruct): string | undefined {
  const raw = workspaceIdContextOf(scope, MIGRATION_DEFAULT_CONTEXT_KEY);
  if (raw === undefined) return undefined;
  if (engineeringWorkspaceOf(scope) !== undefined) {
    throw new Error(`-c ${MIGRATION_DEFAULT_CONTEXT_KEY} is for the time before the cut-over's step 7, and ` +
      `-c ${ENGINEERING_WORKSPACE_CONTEXT_KEY} takes its place at that deploy: drop -c ${MIGRATION_DEFAULT_CONTEXT_KEY}.`);
  }
  return raw;
}

/** The engineering scopes an erasure walks (D5): `default` alone; with -c engineeringWorkspace `default` then the id
 *  (3g3-c part 3: M2's copies under the id, the originals under `default` until the cleanup); before M3's step 7,
 *  with -c migrationDefault, `default` then that id (slice 2b: the copies M2 writes before the scope is the id). Each
 *  once, in that order: voc-retention's grants (retention-worker.ts) and the Python's `walked_scopes`. */
export function erasureScopesOf(scope: IConstruct): string[] {
  const migration = migrationDefaultOf(scope);
  return [...new Set([DEFAULT_ENGINEERING_SCOPE, engineeringScopeOf(scope), ...(migration === undefined ? [] : [migration])])];
}

/** voc-retention's variable for -c migrationDefault (`MIGRATION_DEFAULT_ENV`: the id), only with the engineering
 *  agents (`engineering`), else nothing; the flag is checked on every synth either way (a bad value fails it). */
export function migrationDefaultEnvironment(scope: IConstruct, engineering: boolean): Record<string, string> {
  const migration = migrationDefaultOf(scope);
  return migration === undefined || !engineering ? {} : { [MIGRATION_DEFAULT_ENV]: migration };
}

/** The partitions an erasure walks, under one engineering scope `workspace` (`default`, or with
 *  -c engineeringWorkspace the default workspace's id: lib/utils/engineering-workspace.ts); with the flag the grants
 *  hold both scopes' (`engineeringErasurePartitionsOf`). */
const engineeringErasurePartitions = (workspace: string) => ({
  issueClaims: [`ISSUE_RUN#${workspace}`],
  runReads: [`WS#${workspace}#RUNLIST#*`, `WS#${workspace}#RUN#*`],
  runUpdates: [`WS#${workspace}#RUN#*`],
  agentMemory: [`WS#${workspace}#AMEM#*`],
});
/** The partitions an erasure walks under every scope it reads (D5; voc-retention's grants, lib/stacks/retention-worker.ts):
 *  `erasureScopesOf` (lambda/jobs/retention/engineering_lineage.py `walked_scopes`), each list in that order. */
export function engineeringErasurePartitionsOf(scope: IConstruct): ReturnType<typeof engineeringErasurePartitions> {
  const each = erasureScopesOf(scope).map((workspace) => engineeringErasurePartitions(workspace));
  return {
    issueClaims: each.flatMap((partitions) => partitions.issueClaims),
    runReads: each.flatMap((partitions) => partitions.runReads),
    runUpdates: each.flatMap((partitions) => partitions.runUpdates),
    agentMemory: each.flatMap((partitions) => partitions.agentMemory),
  };
}
