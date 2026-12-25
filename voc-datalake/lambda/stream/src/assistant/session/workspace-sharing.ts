/**
 * What is left of the workspace sharing read. Since 8.00.00 the deployment's shared stores (the participants, a
 * board request's Promote, the automations, the morning brief) are split per workspace on every deployment
 * (lambda/shared/project_request_scope.py; docs/multi-workspace.md): a run or a plan step that names a workspace acts
 * on that workspace's rows, so nothing is refused for sharing the deployment's data and no workspace's `META` slug is
 * read for it.
 *
 * Kept only until their last importers are gone: `createWorkspaceSharing` and `WorkspaceSharing` (src/handler.ts,
 * plan-step/handler.ts, plan-step/deps.ts still build or name the reader; it never refuses and reads nothing), and
 * `SHARED_UNTIL_SWITCHED` (the evals' rubric still quotes the old sentence). Then this module is deleted.
 *
 * @module assistant/session/workspace-sharing
 */

/** The sentence the server once refused a shared write by (before 8.00.00). Kept only for evals/rubric.ts, which
 *  still looks for it; nothing gives it any more. */
export const SHARED_UNTIL_SWITCHED = 'Projects, people and agents are shared across the deployment until workspaces are '
  + 'switched on: do this outside a workspace or in the default workspace.';

export interface WorkspaceSharing {
  /** The refusal's sentence for a shared write in `workspace`: always undefined (the stores are split). */
  refusalIn(workspace: string): Promise<string | undefined>;
}

/** A sharing reader that never refuses and reads nothing (its arguments are the old reader's, ignored). */
export function createWorkspaceSharing(..._ignored: readonly unknown[]): WorkspaceSharing {
  return { refusalIn: () => Promise.resolve(undefined) };
}
