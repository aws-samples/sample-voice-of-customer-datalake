/**
 * Where the tools that read tables directly (search_feedback, get_source_run) read, (B) slice 1: the deployment's
 * rows, or a workspace's own rows only for a caller verified a member of it (docs/multi-workspace.md, "Request flow").
 *
 * The workspace a request names (`claims['voc:workspace']`, its raw `X-Workspace-Id`) is never trusted here by itself:
 * - in the chat, the run's session owner says it (session/workspace-member.ts `resolveSessionOwner`, read fresh at the
 *   run's start): a member's workspace; a named workspace with no owner (a platform admin who is not a member, or a
 *   deployment with no session table) is refused;
 * - in a plan step, the same check (`verifyReadScope`, the approver's `MEMBER#` row and the workspace's `META` status,
 *   as `createWorkspaceMembership` reads them), made when a read tool first asks (`lazyReadScope`), so a step that
 *   reads nothing makes no read and cannot fail on one.
 * Refused: the tool answers how to proceed and reads nothing; never the deployment's keys when a workspace was named,
 * and never the named workspace's. A platform admin who is not a member is refused too, by the owner's model (no
 * access across workspaces unless explicitly granted); the domain APIs keep their own live checks for the rest.
 *
 * @module assistant/tools/read-scope
 */
import { WORKSPACE_ID } from '../../lib/workspace-id.js';
import { SERVICE_SUBJECT_PREFIXES, type SessionOwner, type WorkspaceMembership } from '../session/workspace-member.js';
import type { CallerClaims } from '../types.js';
import { AssistantToolError } from './errors.js';

export type ReadScope =
  | { readonly kind: 'deployment' }
  | { readonly kind: 'workspace'; readonly workspace: string }
  | { readonly kind: 'refused' };

/** What a refused read tool answers: how to proceed, never whether the workspace exists. */
export const NOT_A_MEMBER_TO_READ = 'You are not a member of this workspace, so its data cannot be read here: ask one of its admins to add you.';

const DEPLOYMENT: ReadScope = { kind: 'deployment' };
const REFUSED: ReadScope = { kind: 'refused' };

const namedWorkspace = (claims: Pick<CallerClaims, 'voc:workspace'>): string => claims['voc:workspace']?.trim() ?? '';

/** A plan step's read scope, checked at its start: a member's workspace, the deployment, or refused. */
export async function verifyReadScope(membership: WorkspaceMembership | undefined, claims: CallerClaims): Promise<ReadScope> {
  const named = namedWorkspace(claims);
  if (named === '') return DEPLOYMENT;
  if (membership === undefined || !WORKSPACE_ID.test(named)
    || SERVICE_SUBJECT_PREFIXES.some((prefix) => claims.sub.startsWith(prefix))) return REFUSED;
  return await membership.isMember(named, claims.sub) ? { kind: 'workspace', workspace: named } : REFUSED;
}

/** A read scope checked when a tool first asks for it, once (a plan step's: a step that reads nothing asks nobody). */
export interface LazyReadScope {
  readonly resolve: () => Promise<ReadScope>;
}

/** `verifyReadScope`, run only when a read tool first asks, then remembered for the step (a failed read too). */
export function lazyReadScope(membership: WorkspaceMembership | undefined, claims: CallerClaims): LazyReadScope {
  const cell: { scope?: Promise<ReadScope> } = {};
  return {
    resolve: () => {
      cell.scope ??= verifyReadScope(membership, claims);
      return cell.scope;
    },
  };
}

/** The chat's read scope, from the session owner its run resolved (undefined: none resolved). */
export function readScopeForOwner(claims: CallerClaims, owner: SessionOwner | undefined): ReadScope {
  if (owner?.workspace !== undefined) return { kind: 'workspace', workspace: owner.workspace };
  return namedWorkspace(claims) === '' ? DEPLOYMENT : REFUSED;
}

/** The run's scope: the given one (a lazy one resolved), or, with none set, refused when a workspace is named. */
async function scopeOf(ctx: { readonly claims: CallerClaims; readonly readScope?: ReadScope | LazyReadScope }): Promise<ReadScope> {
  const given = ctx.readScope;
  if (given === undefined) return namedWorkspace(ctx.claims) === '' ? DEPLOYMENT : REFUSED;
  return 'resolve' in given ? given.resolve() : given;
}

/**
 * The workspace a read tool reads, or undefined for the deployment's rows; throws the refusal when a named workspace
 * was not verified. With no scope set it fails closed: a named workspace is refused.
 */
export async function readWorkspaceOf(ctx: {
  readonly claims: CallerClaims; readonly readScope?: ReadScope | LazyReadScope;
}): Promise<string | undefined> {
  const scope = await scopeOf(ctx);
  if (scope.kind === 'refused') throw new AssistantToolError('not_permitted', NOT_A_MEMBER_TO_READ);
  return scope.kind === 'workspace' ? scope.workspace : undefined;
}
