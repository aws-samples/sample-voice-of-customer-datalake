/**
 * Whose conversation a run saves (docs/multi-workspace.md, "Request flow": the assistant's conversations): the verified caller's own, inside the
 * workspace the request names when it names one and the caller is a member of it.
 *
 * The request's `X-Workspace-Id` (claims `voc:workspace`, runtime/event.ts) is judged HERE before any session row is
 * read or written, as lambda/shared/workspace.py judges it for a member (LOCKSTEP; no platform admin's entry, as
 * api/chat_handler.py resolves with `elevate=False`, the other writer of these rows):
 * - no header: the caller's own partition outside any workspace, as before;
 * - a header that is there but blank: the APIs' 400, `The X-Workspace-Id header is required` (since 7.551.00);
 * - a malformed id, a service subject (`mcp:` / `agent:`), no `MEMBER#{sub}` row with a known role, or a workspace
 *   whose `META` status is not `active`: the one 404, `Workspace not found`, whatever the reason;
 * - a member: `WS#{ws}#USER#{sub}` (record.ts `callerPartition`);
 * - a non-member whose token is in the `platform-admins` group, in an active workspace (its `META`'s status,
 *   7.614.00, as api/chat_handler.py's list; a deleted or unknown one is the one 404): no owner, so the run answers
 *   but saves nothing (no session row read or written; Stop still reaches it through a marker in their own partition
 *   outside the workspace, cancel.ts `stopKeyFor`). Decision 2 lets a platform admin into any
 *   workspace, and each domain API the run reads through checks that live (shared/platform_admin.py); the token's
 *   group alone is never enough to save in a workspace, so their conversations there are kept only once they add
 *   themselves as a member.
 * Read fresh (strongly consistent, no cache) once per run, at its start, as api/chat_handler.py reads it fresh for each
 * write: a removed member starts no run that saves there. The same read gives the run its scope's admin
 * (`resolveRunMember`, 8.00.00): which admin-only packs and tools the assistant offers (contract.ts `holdsAdminFor`).
 * Each session write inside the workspace then asks again whether it is still active
 * (`createWorkspaceStatusCheck`, called by the store's put), and so does each tool round, fresh (`isActive`,
 * runtime/loop.ts and plan-step/think.ts, 7.615.00: a workspace deleted mid-run ends it before that round reads).
 * IAM: GetItem on the `WS#*` partitions of voc-workspaces only, held to pk, sk, role and status
 * (lib/utils/workspace-resolution-grants.ts `grantWorkspaceRoleAndStatusReads`).
 */
import { ApiError, ValidationError } from '../../lib/errors.js';
import { isAdminCaller, parseGroups } from '../runtime/event.js';
import { WORKSPACE_ID } from '../../lib/workspace-id.js';
import type { CallerClaims } from '../types.js';
import { readWorkspaceRow, readWorkspaceStatus, type StatusDocClient } from './workspace-status.js';

/** LOCKSTEP with lambda/shared/workspace.py `NOT_FOUND`. */
export const WORKSPACE_NOT_FOUND = 'Workspace not found';
/** LOCKSTEP with lambda/shared/workspace.py `_workspace_id`'s 400: a header that is there but blank. */
const WORKSPACE_HEADER_REQUIRED = 'The X-Workspace-Id header is required';
/** LOCKSTEP with lambda/shared/workspace.py `ROLES`. */
const ROLES = ['viewer', 'editor', 'admin'] as const;
export type WorkspaceRole = (typeof ROLES)[number];

function isWorkspaceRole(value: unknown): value is WorkspaceRole {
  return typeof value === 'string' && ROLES.some((role) => role === value);
}
/** LOCKSTEP with lambda/shared/platform_admin.py `PLATFORM_ADMIN_GROUP`. */
const PLATFORM_ADMIN_GROUP = 'platform-admins';
/** LOCKSTEP with lambda/shared/project_access.py `SYNTHETIC_SUBJECT_PREFIXES`. */
export const SERVICE_SUBJECT_PREFIXES: readonly string[] = ['mcp:', 'agent:'];

/** A request naming a workspace the caller may not save in: the one answer, never which reason. */
export class WorkspaceNotFoundError extends ApiError {
  constructor() {
    super(WORKSPACE_NOT_FOUND, 404);
    this.name = 'WorkspaceNotFoundError';
  }
}

/** Whose conversations a run reaches: the verified caller, inside a workspace they are a member of (or none). */
export interface SessionOwner {
  readonly sub: string;
  readonly workspace?: string;
}

export interface WorkspaceMembership {
  isMember(workspace: string, sub: string): Promise<boolean>;
  /** The caller's role in an active workspace (its `MEMBER#` row, then its `META`'s status, fresh), undefined for a
   *  non-member, an unknown role or a workspace that is not active: `isMember` with the role it read. Absent (a
   *  double that answers membership only): the run knows no role, so the caller administers nothing there. */
  memberRole?(workspace: string, sub: string): Promise<WorkspaceRole | undefined>;
  /** Whether the workspace is active (its `META`'s status, fresh): an entered platform admin's run answers only in a
   *  live one (7.614.00, as api/chat_handler.py's list), and every run in a workspace asks it again before each of
   *  its tool rounds (7.615.00, `workspaceLiveCheck`). */
  isActive(workspace: string): Promise<boolean>;
}

/** What the membership needs of a document client: the status read's own (one GetItem). */
export type MembershipDocClient = StatusDocClient;

/**
 * What the membership read names (LOCKSTEP with lambda/shared/workspace.py `MEMBER_READ_ATTRIBUTES` and
 * lib/utils/workspace-resolution-grants.ts `ROLE_AND_STATUS_ATTRIBUTES`; never a member's email). The `META` read is
 * workspace-status.ts `readWorkspaceStatus`'s. The role's GetItem is held to pk, sk, role and status and refuses a read
 * that names none (`grantWorkspaceRoleAndStatusReads`), so every read sends its projection.
 */
const MEMBER_ROW_ATTRIBUTES = ['pk', 'sk', 'role'] as const;

export function createWorkspaceMembership(client: MembershipDocClient, tableName: string): WorkspaceMembership {
  // Fresh, uncached: a run that starts after the workspace is marked `deleting` saves nothing.
  const isActive = async (workspace: string) => await readWorkspaceStatus(client, tableName, workspace) === 'active';
  const memberRole = async (workspace: string, sub: string): Promise<WorkspaceRole | undefined> => {
    const { role: stored } = await readWorkspaceRow(client, tableName, { pk: `WS#${workspace}`, sk: `MEMBER#${sub}` },
      MEMBER_ROW_ATTRIBUTES);
    if (!isWorkspaceRole(stored)) return undefined;
    return await isActive(workspace) ? stored : undefined;
  };
  return {
    isMember: async (workspace, sub) => await memberRole(workspace, sub) !== undefined,
    memberRole,
    isActive,
  };
}

/**
 * The fresh status read a chat run or a plan step asks before each tool round (7.615.00; runtime/loop.ts,
 * plan-step/think.ts): whether the workspace the request names is still `active`; a failed read rejects as it is
 * (the run or step then ends with its error). None when no workspace is named or there is no
 * membership: a named workspace's direct reads are refused then (tools/read-scope.ts).
 */
export function workspaceLiveCheck(membership: WorkspaceMembership | undefined,
  claims: Pick<CallerClaims, 'voc:workspace'>): { workspaceLive?: () => Promise<boolean> } {
  const named = claims['voc:workspace']?.trim() ?? '';
  if (named === '' || membership === undefined) return {};
  return { workspaceLive: () => membership.isActive(named) };
}

/** Whether a run may go on to its next tool round: no check to make, or its workspace still `active`. */
export async function workspaceStillLive(ctx: { readonly workspaceLive?: () => Promise<boolean> }): Promise<boolean> {
  return ctx.workspaceLive === undefined || await ctx.workspaceLive();
}

/**
 * What a run's start knows of the caller where the request acts: whose conversation it saves (`owner`, undefined for
 * an entered platform admin who is not a member: the run saves nothing) and whether the caller administers that scope
 * (`scopeAdmin`, contract.ts `AdminRights.scope`).
 */
export interface RunMember {
  readonly owner: SessionOwner | undefined;
  readonly scopeAdmin: boolean;
}

/**
 * The caller's standing in an active workspace: a member, and whether an admin there (their own `MEMBER#` role, LOCKSTEP
 * with lambda/shared/workspace.py `is_workspace_admin` for a member); undefined for anyone else. A double without
 * `memberRole` answers membership only: never an admin.
 */
async function standingIn(membership: WorkspaceMembership, workspace: string,
  sub: string): Promise<{ readonly admin: boolean } | undefined> {
  if (membership.memberRole === undefined) return await membership.isMember(workspace, sub) ? { admin: false } : undefined;
  const role = await membership.memberRole(workspace, sub);
  return role === undefined ? undefined : { admin: role === 'admin' };
}

/**
 * The run's member (see the module docstring and `RunMember`). Outside a workspace the caller's own partition, and
 * the deployment's `admins` group is the scope's admin. Inside one the scope's admin is the caller's own `admin` role
 * there, never the `admins` group (lambda/shared/request_workspace.py `require_settings_admin`), nor a platform admin's
 * entry: the token's group alone makes no one a workspace's admin here, as it saves nothing there (each domain API
 * live-checks an entry itself). `WorkspaceNotFoundError` for any other caller the workspace is not theirs, and also
 * when the request names one but this deployment has no membership table to check it against.
 */
export async function resolveRunMember(membership: WorkspaceMembership | undefined,
  claims: Pick<CallerClaims, 'sub' | 'voc:workspace' | 'cognito:groups'>): Promise<RunMember> {
  const sent = claims['voc:workspace'];
  if (sent === undefined) return { owner: { sub: claims.sub }, scopeAdmin: isAdminCaller(claims) };
  const named = sent.trim();
  // A header that is there but blank: the APIs' 400 (lambda/shared/workspace.py `_workspace_id`), never the caller's
  // partition outside any workspace (M3-2's review: it would also have slipped past the freeze).
  if (named === '') throw new ValidationError(WORKSPACE_HEADER_REQUIRED);
  if (!WORKSPACE_ID.test(named) || SERVICE_SUBJECT_PREFIXES.some((prefix) => claims.sub.startsWith(prefix))
    || membership === undefined) {
    throw new WorkspaceNotFoundError();
  }
  const standing = await standingIn(membership, named, claims.sub);
  if (standing !== undefined) return { owner: { sub: claims.sub, workspace: named }, scopeAdmin: standing.admin };
  if (parseGroups(claims['cognito:groups']).includes(PLATFORM_ADMIN_GROUP)
    && await membership.isActive(named)) return { owner: undefined, scopeAdmin: false };
  throw new WorkspaceNotFoundError();
}
