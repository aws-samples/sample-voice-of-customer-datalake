/**
 * The migration's default for the erasure, between M2's engineering copy and M3's step 7 (3g3-c Option A's rest,
 * slice 2b; TENETS.md D5).
 *
 *   (absent)                        the erasure walks the engineering scope (`default`, or with
 *                                   -c engineeringWorkspace `default` then the id), then every listed workspace.
 *   -c migrationDefault=ws_<26>     the migration's default's id, deployed after create-default and before M2's
 *                                   `engineering` and `engineering-agents` steps: voc-retention gets
 *                                   `MIGRATION_DEFAULT_WORKSPACE`, so an erasure by email walks the copies M2 writes
 *                                   under it as the deployment's (lambda/jobs/retention/engineering_lineage.py
 *                                   `walked_scopes`: default's own job does not reach them before the cut-over). M2's two
 *                                   steps refuse until the function carries it (scripts/workspaces/migrate_copy.py).
 *
 * The grants (`erasureScopesOf`) name `default` and any one workspace id since 8.00.00 per workspace (every
 * workspace's engineering data is the erasure's), so they no longer spell the id (before: voc-lead's choice (b),
 * 2026-12-12, the literal id).
 *
 * Refused beside -c engineeringWorkspace: M3's step 7 deploy sets that one to the same id, which gives the erasure the
 * same two scopes, so the operator drops this flag at that deploy (docs/multi-workspace.md, the runbook).
 */
import type { IConstruct } from 'constructs';

import { WORKSPACE_ID_PATTERN } from '../stacks/core-buckets';
import { HARD_CAP_PARTITION } from '../stacks/engineering-runtime-grants';
import {
  DEFAULT_ENGINEERING_SCOPE, ENGINEERING_WORKSPACE_CONTEXT_KEY, engineeringWorkspaceOf, workspaceIdContextOf,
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

/** The engineering scopes an erasure's grants name (D5; 8.00.00 per workspace): `default` and any one workspace id
 *  (`WORKSPACE_ID_PATTERN`, exactly the 26 characters of one id, never a bare `*`), whatever the flags: since 8.00.00
 *  the deployment's erasure by email walks every workspace's own engineering data, and `default`'s rows stay M2's
 *  originals until the cleanup even with -c engineeringWorkspace (where an engineering runtime grant names the pattern
 *  alone, core-buckets.ts `engineeringGrantScopesOf`), the id among the ids the pattern matches. The Python walks
 *  `walked_scopes` (`default`, the engineering scope's id, -c migrationDefault's), then every listed workspace
 *  (lambda/jobs/retention/engineering_scopes.py), each under one of these. LOCKSTEP:
 *  lambda/jobs/retention/test/test_engineering_erasure_every_workspace.py. */
export function erasureScopesOf(): string[] {
  return [DEFAULT_ENGINEERING_SCOPE, WORKSPACE_ID_PATTERN];
}

/** voc-retention's variable for -c migrationDefault (`MIGRATION_DEFAULT_ENV`: the id), only with the engineering
 *  agents (`engineering`), else nothing; the flag is checked on every synth either way (a bad value fails it). */
export function migrationDefaultEnvironment(scope: IConstruct, engineering: boolean): Record<string, string> {
  const migration = migrationDefaultOf(scope);
  return migration === undefined || !engineering ? {} : { [MIGRATION_DEFAULT_ENV]: migration };
}

/** The deployment's setup guide's and engineering settings' partitions in voc-agents
 *  (lambda/shared/engineering_settings_rows.py `setting_partition`; the second the hard cap's Deny's own constant); a
 *  workspace's are `WS#<ws>#` and each (8.00.00, stream R3D: the notes walk). */
const SETUP_GUIDE_PARTITION = 'SETTINGS#engineering_setup';
const ENGINEERING_SETTINGS_PARTITION = HARD_CAP_PARTITION;
/** The partitions an erasure walks, under one engineering scope `workspace` (`default`, or any one workspace id:
 *  `erasureScopesOf`). */
const engineeringErasurePartitions = (workspace: string) => ({
  issueClaims: [`ISSUE_RUN#${workspace}`],
  runReads: [`WS#${workspace}#RUNLIST#*`, `WS#${workspace}#RUN#*`],
  runUpdates: [`WS#${workspace}#RUN#*`],
  agentMemory: [`WS#${workspace}#AMEM#*`],
  // (8.00.00, G70) The knowledge packs' walk (lib/stacks/retention-engineering-knowledge.ts): the scope's connections
  // in voc-agents, then each connection's partition in voc-engineering.
  connections: [`CONNECTIONS#${workspace}`],
  repos: [`WS#${workspace}#REPO#*`],
  // (8.00.00, stream R3D) The notes walk (lambda/jobs/retention/engineering_notes.py): a scope's skills in
  // voc-engineering, and its administrators' rows in voc-agents: the setup guide's and the engineering settings'
  // partitions (the deployment's for `default`), the connections' and each connection's CI attestations'.
  skills: [`WS#${workspace}#SKILL#*`],
  adminRows: [
    ...[SETUP_GUIDE_PARTITION, ENGINEERING_SETTINGS_PARTITION].map((partition) =>
      (workspace === DEFAULT_ENGINEERING_SCOPE ? partition : `WS#${workspace}#${partition}`)),
    `CONNECTIONS#${workspace}`, `CONNECTIONS#${workspace}#CI#*`,
  ],
});
/** The partitions an erasure walks under every scope it reads (D5; voc-retention's grants, lib/stacks/retention-worker.ts):
 *  `erasureScopesOf` (`default`, then any one workspace id), each list in that order. */
export function engineeringErasurePartitionsOf(): ReturnType<typeof engineeringErasurePartitions> {
  const each = erasureScopesOf().map((workspace) => engineeringErasurePartitions(workspace));
  return {
    issueClaims: each.flatMap((partitions) => partitions.issueClaims),
    runReads: each.flatMap((partitions) => partitions.runReads),
    runUpdates: each.flatMap((partitions) => partitions.runUpdates),
    agentMemory: each.flatMap((partitions) => partitions.agentMemory),
    connections: each.flatMap((partitions) => partitions.connections),
    repos: each.flatMap((partitions) => partitions.repos),
    skills: each.flatMap((partitions) => partitions.skills),
    adminRows: each.flatMap((partitions) => partitions.adminRows),
  };
}
