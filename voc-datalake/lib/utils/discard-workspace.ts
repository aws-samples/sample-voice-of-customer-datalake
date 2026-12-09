/**
 * M4's discard of the migration's default with the engineering agents on (the owner's decision, 2026-12-09: the
 * discard gets its own engineering sweep, its IAM grant scoped to default's engineering data only, tenet 6).
 *
 *   (absent)                      no discard grant: with the engineering agents, scripts/workspaces/migrate_discard.py
 *                                 refuses `engineering_copies_unreached` (the job could not reach default's copies).
 *   -c discardWorkspace=ws_<26>   the migration's default's id, for its discard, before any cut-over: the delete job
 *                                 gets voc-engineering's, voc-eng-workspace's and voc-agents' grants for that one id
 *                                 (the literal id, never the any-id pattern: every delete held to its keys; the
 *                                 keys-only Scan, which `LeadingKeys` cannot bind, reads every key of voc-engineering
 *                                 and the code filters it, as the cut-over's) and `DISCARD_ENGINEERING_WORKSPACE`,
 *                                 which its engineering sweeps take for a discard's job of that id alone
 *                                 (lambda/jobs/workspace_delete/sweeps.py `engineering_workspace`). No SSM grant: the
 *                                 copies name only the deployment's own credentials, which a discard keeps.
 *
 * Refused with -c engineeringWorkspace (the cut-over's setting: after it there is no discard, and the delete's own
 * engineering grant is that one's) and without -c workspaceHardDelete=true (no delete job to give it). The operator
 * deploys with it for the discard and without it after the discard has ended (docs/multi-workspace.md, "The discard").
 */
import type { IConstruct } from 'constructs';

import { ENGINEERING_WORKSPACE_CONTEXT_KEY, WORKSPACE_ID, engineeringWorkspaceOf } from './engineering-workspace';
import { WORKSPACE_HARD_DELETE_CONTEXT, workspaceHardDeleteEnabled } from './workspace-hard-delete';

/** The context key. */
export const DISCARD_WORKSPACE_CONTEXT_KEY = 'discardWorkspace';
/** The delete job's variable. LOCKSTEP with lambda/shared/workspace_deletes.py `DISCARD_ENGINEERING_ENV`. */
export const DISCARD_ENGINEERING_ENV = 'DISCARD_ENGINEERING_WORKSPACE';

/** The id `-c discardWorkspace` names, or undefined without it; a value that is not a workspace id, or the flag with
 *  -c engineeringWorkspace or without the hard delete, throws, saying what to do. */
export function discardWorkspaceOf(scope: IConstruct): string | undefined {
  const raw: unknown = scope.node.tryGetContext(DISCARD_WORKSPACE_CONTEXT_KEY);
  if (raw === undefined || raw === null || raw === '') return undefined;
  if (typeof raw !== 'string' || !WORKSPACE_ID.test(raw)) {
    throw new Error(`Invalid -c ${DISCARD_WORKSPACE_CONTEXT_KEY}=${JSON.stringify(raw)}: expected the migration's ` +
      "default workspace's id (ws_ and 26 Crockford base32 characters, the first 0-7), or leave it out.");
  }
  // The id as the stack reads it (the -c, or the deployment's record in cdk.context.json).
  if (engineeringWorkspaceOf(scope) !== undefined) {
    throw new Error(`-c ${DISCARD_WORKSPACE_CONTEXT_KEY} is for a discard before the cut-over, and ` +
      `-c ${ENGINEERING_WORKSPACE_CONTEXT_KEY} is set only at the cut-over: drop one of them.`);
  }
  if (!workspaceHardDeleteEnabled(scope)) {
    throw new Error(`-c ${DISCARD_WORKSPACE_CONTEXT_KEY} needs -c ${WORKSPACE_HARD_DELETE_CONTEXT}=true: the discard ` +
      'runs in the workspace delete job.');
  }
  return raw;
}
