/**
 * Whether a workspace still shares the deployment's data (the owner's item A, 7.240.00; docs/multi-workspace.md
 * "Before the switch"): every workspace but default does until the flip, none after. The rule is the server's
 * (lambda/shared/project_request_scope.py `shared_refused`, which api/workspaces_handler.py `deployment_shared`
 * shows the banner by; LOCKSTEP), read from the workspace's own `META` slug and, after the move into default (the
 * route split, slice D), the cut-over's mark (assistant/runtime/deployment-freeze.ts `moveState`): the moved default
 * no longer shares, a workspace that only took the slug `default` does, and the refusal's sentence points to default
 * or asks an administrator (`_refusal_sentence`).
 *
 * Two readers: the plan step (plan-step/deployment-shared.ts: an automation create's refusal at run time, 7.258.00)
 * and the chat run (runtime/run.ts, once per run in a workspace: a plan or a write the workspace would refuse is
 * refused before its card, 7.272.00). Each Lambda holds its own grant of this read, a statement beside its status read,
 * never merged into it (lib/utils/workspace-resolution-grants.ts `WORKSPACE_SLUG_ATTRIBUTES`, LOCKSTEP).
 *
 * @module assistant/session/workspace-sharing
 */
import type { MoveState } from '../runtime/deployment-freeze.js';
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

/** The refusal's sentence on this deployment before the move, as the server gives it ({@link PROJECTS_RESOLVED}). */
export const SHARED_SENTENCE = PROJECTS_RESOLVED ? SHARED_IN_EVERY_WORKSPACE : SHARED_UNTIL_SWITCHED;

/** The two refusals once the deployment has moved into default: they point to default (LOCKSTEP with
 *  lambda/shared/project_request_scope.py `SHARED_UNTIL_SWITCHED_MOVED`, `SHARED_IN_EVERY_WORKSPACE_MOVED`). */
export const SHARED_UNTIL_SWITCHED_MOVED = 'Projects, people and agents are shared across the deployment until '
  + 'workspaces are switched on: do this in the default workspace.';
export const SHARED_IN_EVERY_WORKSPACE_MOVED = 'People and agents are shared across the deployment until workspaces '
  + 'are switched on: do this in the default workspace.';
/** Once moved, where pointing to default is a dead end: a workspace itself slugged `default` but not the mark's, or a
 *  mark naming no workspace (LOCKSTEP with `SHARED_MOVED_ASK_ADMINISTRATOR`). */
export const SHARED_MOVED_ASK_ADMINISTRATOR = "People and agents can't be changed in this workspace until the "
  + "deployment's move into the default workspace is finished: ask your administrator.";
/** Whether `sentence` is one the server refuses by only once the deployment has moved into default. */
export function isMovedSentence(sentence: string | undefined): boolean {
  return sentence === SHARED_UNTIL_SWITCHED_MOVED || sentence === SHARED_IN_EVERY_WORKSPACE_MOVED
    || sentence === SHARED_MOVED_ASK_ADMINISTRATOR;
}

/** Every sentence the server refuses a shared write by, before the move and after it. */
export const SHARED_SENTENCES: readonly string[] = [SHARED_UNTIL_SWITCHED, SHARED_IN_EVERY_WORKSPACE,
  SHARED_UNTIL_SWITCHED_MOVED, SHARED_IN_EVERY_WORKSPACE_MOVED, SHARED_MOVED_ASK_ADMINISTRATOR];

/** What the slug read names: a subset of lambda/shared/workspace.py `META_READ_ATTRIBUTES`, and exactly the grant's
 *  (lib/utils/workspace-resolution-grants.ts `WORKSPACE_SLUG_ATTRIBUTES`, LOCKSTEP). A read of its own, beside the
 *  status read (`STATUS_READ_ATTRIBUTES`), never merged into it. */
export const SLUG_READ_ATTRIBUTES = ['pk', 'sk', 'slug'] as const;

export interface WorkspaceSharing {
  /** Whether `workspace` still shares the deployment's data (read fresh; a failed read rejects as it is). */
  sharesDeployment(workspace: string): Promise<boolean>;
  /** The refusal's sentence for a shared write in `workspace`, or undefined when it goes on (read fresh, the move
   *  from the freeze's cache; a failed slug read rejects as it is). */
  refusalIn(workspace: string): Promise<string | undefined>;
}

/** Whether `workspace` (slugged `slug`) is the default the deployment has moved into, by `state`
 *  (lambda/shared/project_request_scope.py `is_moved_default`): a mark row and no freeze, and the workspace both
 *  slugged `default` and the one the mark names; never when the move cannot be told or the mark names no workspace. */
export function isMovedDefault(slug: unknown, workspace: string | undefined, state: MoveState | undefined): boolean {
  return state?.moved === true && slug === DEFAULT_WORKSPACE_SLUG && workspace !== undefined && workspace === state.marked;
}

/** Whether a shared write in `workspace` (slugged `slug`) is refused (`shared_refused`): nothing once the stores are
 *  split (`resolved`); every workspace not slugged `default`; the moved default never; any other `default` with the
 *  projects' switch on, and with it off once moved (a squatter is refused either way). A move that cannot be told
 *  reads as not moved. */
export function sharedRefused(slug: unknown, workspace: string | undefined, state: MoveState | undefined,
  resolved: boolean = DEPLOYMENT_RESOLVED, projects: boolean = PROJECTS_RESOLVED): boolean {
  if (resolved) return false;
  if (slug !== DEFAULT_WORKSPACE_SLUG) return true;
  if (isMovedDefault(slug, workspace, state)) return false;
  return projects || state?.moved === true;
}

/** The refusal's sentence (`_refusal_sentence`): before the move (or a move that cannot be told) the switch's own;
 *  once moved, pointing to default only from a workspace not slugged `default` under a mark that names one, else
 *  asking an administrator. */
export function refusalSentence(slug: unknown, state: MoveState | undefined,
  projects: boolean = PROJECTS_RESOLVED): string {
  if (state?.moved !== true) return projects ? SHARED_IN_EVERY_WORKSPACE : SHARED_UNTIL_SWITCHED;
  if (slug === DEFAULT_WORKSPACE_SLUG || state.marked === undefined) return SHARED_MOVED_ASK_ADMINISTRATOR;
  return projects ? SHARED_IN_EVERY_WORKSPACE_MOVED : SHARED_UNTIL_SWITCHED_MOVED;
}

/** The server's rule over a workspace's slug before the move (`resolved`: the flip, {@link DEPLOYMENT_RESOLVED}): a
 *  missing slug is not default, so it is refused (fail closed). */
export function slugSharesDeployment(slug: unknown, resolved: boolean = DEPLOYMENT_RESOLVED,
  projects: boolean = PROJECTS_RESOLVED): boolean {
  return sharedRefused(slug, undefined, undefined, resolved, projects);
}

/** The sharing read over voc-workspaces (`resolved`: the flip, for the tests; the deployment's constant otherwise),
 *  the move told by `moveState` (the freeze reader's; none: not moved, as before slice D). */
export function createWorkspaceSharing(client: StatusDocClient, tableName: string,
  resolved: boolean = DEPLOYMENT_RESOLVED,
  moveState: () => Promise<MoveState | undefined> = () => Promise.resolve(undefined)): WorkspaceSharing {
  async function refusalIn(workspace: string): Promise<string | undefined> {
    const meta = await readWorkspaceRow(client, tableName, { pk: `WS#${workspace}`, sk: 'META' }, SLUG_READ_ATTRIBUTES);
    const state = await moveState();
    return sharedRefused(meta.slug, workspace, state, resolved) ? refusalSentence(meta.slug, state) : undefined;
  }
  return {
    refusalIn,
    async sharesDeployment(workspace) {
      return await refusalIn(workspace) !== undefined;
    },
  };
}
