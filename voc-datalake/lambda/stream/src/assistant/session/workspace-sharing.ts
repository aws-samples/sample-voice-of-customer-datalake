/**
 * Whether a workspace still shares the deployment's data (the owner's item A, 7.240.00; docs/multi-workspace.md
 * "Before the switch"): every workspace but default does until the flip, none after. The rule is the server's
 * (lambda/api/workspaces_handler.py `deployment_shared`, LOCKSTEP), read from the workspace's own `META` slug.
 *
 * Two readers: the plan step (plan-step/deployment-shared.ts: an automation create's refusal at run time, 7.258.00)
 * and the chat run (runtime/run.ts, once per run in a workspace: a plan or a write the workspace would refuse is
 * refused before its card, 7.272.00). Each Lambda holds its own grant of this read, a statement beside its status read,
 * never merged into it (lib/utils/workspace-resolution-grants.ts `WORKSPACE_SLUG_ATTRIBUTES`, LOCKSTEP).
 *
 * @module assistant/session/workspace-sharing
 */
import { readWorkspaceRow, type StatusDocClient } from './workspace-status.js';

/** Whether the deployment's shared stores (the people, a board's Promote, the automations) are split into workspaces
 *  yet: LOCKSTEP with lambda/shared/project_request_scope.py `SHARED_STORES_SPLIT` (false until their own slices; the
 *  projects' switch, `RESOLVE`, never turns it). */
const DEPLOYMENT_RESOLVED = false;

/** Whether the projects are split into workspaces (3h-S12a-1): the deployment's switch, read once at start as
 *  lambda/shared/project_request_scope.py `RESOLVE` reads it (LOCKSTEP). With it on, a project's create is no shared
 *  write, and default shares the other stores too (its projects are its own then). */
export const PROJECTS_RESOLVED = process.env['PROJECTS_RESOLVE'] === 'true';

/** LOCKSTEP with lambda/shared/workspace_ids.py `DEFAULT_WORKSPACE_SLUG`. */
const DEFAULT_WORKSPACE_SLUG = 'default';

/** LOCKSTEP with lambda/shared/project_request_scope.py `SHARED_UNTIL_SWITCHED`: the same sentence the server and the
 *  web app give. */
export const SHARED_UNTIL_SWITCHED = 'Projects, people and agents are shared across the deployment until workspaces are '
  + 'switched on: do this outside a workspace or in the default workspace.';

/** The same refusal with the projects' switch on: every workspace is refused then, default too, so it names only the
 *  deployment (LOCKSTEP with lambda/shared/project_request_scope.py `SHARED_IN_EVERY_WORKSPACE`). */
const SHARED_IN_EVERY_WORKSPACE = 'People and agents are shared across the deployment until workspaces are '
  + 'switched on: do this outside a workspace.';

/** The refusal's sentence on this deployment, as the server gives it ({@link PROJECTS_RESOLVED}). */
export const SHARED_SENTENCE = PROJECTS_RESOLVED ? SHARED_IN_EVERY_WORKSPACE : SHARED_UNTIL_SWITCHED;

/** What the slug read names: a subset of lambda/shared/workspace.py `META_READ_ATTRIBUTES`, and exactly the grant's
 *  (lib/utils/workspace-resolution-grants.ts `WORKSPACE_SLUG_ATTRIBUTES`, LOCKSTEP). A read of its own, beside the
 *  status read (`STATUS_READ_ATTRIBUTES`), never merged into it. */
export const SLUG_READ_ATTRIBUTES = ['pk', 'sk', 'slug'] as const;

export interface WorkspaceSharing {
  /** Whether `workspace` still shares the deployment's data (read fresh; a failed read rejects as it is). */
  sharesDeployment(workspace: string): Promise<boolean>;
}

/** The server's rule over a workspace's slug (`resolved`: the flip, {@link DEPLOYMENT_RESOLVED}): a missing slug is
 *  not default, so it is refused (fail closed). */
export function slugSharesDeployment(slug: unknown, resolved: boolean = DEPLOYMENT_RESOLVED,
  projects: boolean = PROJECTS_RESOLVED): boolean {
  return !resolved && (projects || slug !== DEFAULT_WORKSPACE_SLUG);
}

/** The sharing read over voc-workspaces (`resolved`: the flip, for the tests; the deployment's constant otherwise). */
export function createWorkspaceSharing(client: StatusDocClient, tableName: string,
  resolved: boolean = DEPLOYMENT_RESOLVED): WorkspaceSharing {
  return {
    async sharesDeployment(workspace) {
      const meta = await readWorkspaceRow(client, tableName, { pk: `WS#${workspace}`, sk: 'META' }, SLUG_READ_ATTRIBUTES);
      return slugSharesDeployment(meta.slug, resolved);
    },
  };
}
