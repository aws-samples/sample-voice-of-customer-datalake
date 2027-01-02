/**
 * The partitions the stream reads directly, on either path (docs/multi-workspace.md):
 * - in a workspace, the workspace layer's keys, `WS#{ws}#…` (LOCKSTEP with lambda/shared/ws_repo.py `WorkspaceScope.key`,
 *   `date_pk`, `feedback_id_pk`, `source_run_pk`);
 * - without one (`undefined`), the deployment's keys, as before (lambda/shared/feedback_partitions.py,
 *   lambda/shared/run_rows.py).
 *
 * The workspace passed here must be one the caller was verified a member of; these builders only check its shape.
 *
 * @module lib/workspace-keys
 */
import { ValidationError } from './errors.js';
import { WORKSPACE_ID } from './workspace-id.js';

/** A workspace id that is not one (`WS#` keys are built only from a verified id). */
export const NOT_A_WORKSPACE_ID = 'not a workspace id';
/** An empty key part (`WorkspaceScope.key` refuses one). */
export const EMPTY_KEY_PART = 'a key needs non-empty parts';

/** `WS#{ws}#a#b` (`WorkspaceScope.key`): refuses a malformed id or an empty part. */
function workspaceKey(workspace: string, ...parts: string[]): string {
  if (!WORKSPACE_ID.test(workspace)) throw new ValidationError(NOT_A_WORKSPACE_ID);
  if (parts.length === 0 || parts.includes('')) throw new ValidationError(EMPTY_KEY_PART);
  return ['WS', workspace, ...parts].join('#');
}

/** `name#{value}`, or the workspace's `WS#{ws}#name#{value}`. */
function partition(workspace: string | undefined, name: string, value: string): string {
  if (workspace !== undefined) return workspaceKey(workspace, name, value);
  if (value === '') throw new ValidationError(EMPTY_KEY_PART);
  return `${name}#${value}`;
}

/** gsi1 (by date): `DATE#{yyyy-mm-dd}`, or `WS#{ws}#DATE#…`. */
export const datePartition = (workspace: string | undefined, day: string): string => partition(workspace, 'DATE', day);

/** gsi4 (by feedback id): `FEEDBACK#{id}`, or `WS#{ws}#FEEDBACK#…`. */
export const feedbackIdPartition = (workspace: string | undefined, feedbackId: string): string =>
  partition(workspace, 'FEEDBACK', feedbackId);

/** A source's run rows in the aggregates table: `SOURCE_RUN#{source}`, or `WS#{ws}#SOURCE_RUN#…`. */
export const sourceRunPartition = (workspace: string | undefined, source: string): string =>
  partition(workspace, 'SOURCE_RUN', source);

/** The workspace's daily token counts of the optional cap (lib/workspace-token-cap.ts): `WS#{ws}#TOKENS`
 *  (LOCKSTEP with lambda/shared/ws_repo.py `token_day_pk`). A workspace's only: the deployment is never capped. */
export const tokenDayPartition = (workspace: string): string => workspaceKey(workspace, 'TOKENS');
