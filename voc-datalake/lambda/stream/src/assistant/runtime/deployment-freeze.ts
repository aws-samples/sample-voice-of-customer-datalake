/**
 * M3's freeze for the chat stream (docs/multi-workspace.md, "The cut-over mark", steps 1 and 4; M3-2, 7.551.00):
 * while the freeze row stands, a `POST /chat/stream` that names no workspace (no `X-Workspace-Id`) answers a retryable
 * 503 before anything runs, the same answer the Python APIs give (lambda/shared/deployment_freeze.py
 * `DeploymentMoving`, code `deployment_moving`, `Retry-After`), and so does a run in the workspace the cut-over's mark
 * names (default's, read-only from the mark until the freeze lifts), and so does one in the workspace the `default`
 * slug's guard names (default's from M2's create-default on, so a container whose cache still says "frozen, no mark"
 * for 30 seconds after the mark refuses default's runs all the same); a run in any other workspace goes on.
 *
 * After the move (the route split, slice D: a mark row and no freeze), a run that names no workspace answers the
 * route split's 409 `workspace_required` (lambda/shared/deployment_freeze.py `WorkspaceRequired`, its sentence
 * `WORKSPACE_REQUIRED_MESSAGE`), as the Python APIs answer a write naming no workspace there; a run in a workspace
 * goes on. A mark that cannot be read with no freeze leaves the move unknown: a run naming no workspace answers the
 * retryable 503 (logged and counted), one in a workspace goes on (the agents API's own middleware decides its calls).
 *
 * LOCKSTEP with lambda/shared/deployment_freeze.py, lambda/shared/migration_freeze.py and migration_mark.py:
 * - one strongly consistent GetItem of voc-workspaces `MIGRATION#freeze` / `freeze`, its keys only (the role's grant,
 *   lib/utils/workspace-resolution-grants.ts `grantMigrationFreezeRead`); a row there is the freeze;
 * - while it stands, a second one of the mark, `MIGRATION#mark` / `mark`, its `pk`, `sk` and `migrated_to` (the
 *   marked workspace's id; `grantMigrationMarkRead`), and a third of the guard, `SLUG#default` / `META`, its `pk`,
 *   `sk` and `workspace_id` (lambda/shared/platform_workspaces.py `DEFAULT_GUARD_KEY`, `DEFAULT_GUARD_ATTRIBUTES`;
 *   `grantDefaultGuardRead`);
 * - without the freeze the guard is not read, and the mark is read to tell the move (`FreezeCache._moved`): any mark
 *   row is the move, a malformed one (naming no well-formed workspace id) too, moved to no workspace (`MalformedMark`);
 *   once moved is seen the mark is never read again for the container's life, its workspace kept (the answer is
 *   sticky), while the freeze row still is; a failed mark read leaves the move unknown and is never kept;
 * - one answer for all three, kept {@link FREEZE_CACHE_MS} (30 s) of wall time per warm container, from when its read
 *   was sent, and read again if the clock went back meanwhile;
 * - a failed read, an answer it cannot parse, a mark or a guard that names no well-formed workspace id, or no
 *   `WORKSPACES_TABLE`, cannot tell (fail closed): every run is refused, a run in a workspace too (it cannot tell
 *   whether the mark names it); logged by the error's name, counted (`DeploymentFreezeUnreadable`, an EMF line under
 *   the service `voc-chat-stream`, which the ops alarm sums with the Python APIs'), never kept, so the next run reads
 *   again.
 */
import type { GetCommand } from '@aws-sdk/lib-dynamodb';
import { z } from 'zod';

import { errorName } from '../../lib/error-name.js';
import { METRIC_NAMESPACE } from '../../lib/metric-namespace.js';
import { WORKSPACE_ID } from '../../lib/workspace-id.js';
import { getWorkspaceRow } from '../session/workspace-status.js';

/** How long a warm container keeps what it read (the Python reader's `CACHE_SECONDS`). */
export const FREEZE_CACHE_MS = 30_000;
/** The answer's code and its `Retry-After` (lambda/shared/deployment_freeze.py `DEPLOYMENT_MOVING_CODE` and
 *  `DEPLOYMENT_MOVING_RETRY_AFTER_SECONDS`). */
const DEPLOYMENT_MOVING_CODE = 'deployment_moving';
export const DEPLOYMENT_MOVING_RETRY_AFTER_SECONDS = 60;
const DEPLOYMENT_MOVING_MESSAGE = 'This deployment is moving into its workspace; please try again shortly.';
/** The metric of a failed read and the service it is counted under by default, the chat stream's (lambda/shared/
 *  ops_alerts.py `FREEZE_UNREADABLE_METRIC`; lib/stacks/dlq-alarms.ts names it among the alarm's services, with the
 *  plan step's, plan-step/handler.ts `FREEZE_METRIC_SERVICE`). */
const FREEZE_UNREADABLE_METRIC = 'DeploymentFreezeUnreadable';
const FREEZE_METRIC_SERVICE = 'voc-chat-stream';
/** The freeze row and what is read of it (lambda/shared/migration_freeze.py `FREEZE_KEY`, `FREEZE_READ_ATTRIBUTES`). */
export const FREEZE_KEY = { pk: 'MIGRATION#freeze', sk: 'freeze' } as const;
export const FREEZE_READ_ATTRIBUTES = ['pk', 'sk'] as const;
/** The cut-over's mark and what is read of it (lambda/shared/migration_mark.py `MARK_KEY`, `MARK_READ_ATTRIBUTES`). */
export const MARK_KEY = { pk: 'MIGRATION#mark', sk: 'mark' } as const;
export const MARK_READ_ATTRIBUTES = ['pk', 'sk', 'migrated_to'] as const;
/** The `default` slug's guard and what is read of it (lambda/shared/platform_workspaces.py `DEFAULT_GUARD_KEY`,
 *  `DEFAULT_GUARD_ATTRIBUTES`). */
export const GUARD_KEY = { pk: 'SLUG#default', sk: 'META' } as const;
export const GUARD_READ_ATTRIBUTES = ['pk', 'sk', 'workspace_id'] as const;

/** What the freeze read needs of a document client. */
export interface FreezeDocClient {
  send(command: GetCommand): Promise<unknown>;
}

/** A run's refusal: the retryable 503 (`moving`), the move's 409 (`workspace_required`), or none (undefined). */
type RunRefusal = 'moving' | 'workspace_required' | undefined;

/** What this container knows of the move (lambda/shared/deployment_freeze.py `FreezeState`): whether the freeze
 *  stands; with no freeze, whether the deployment has moved (undefined: the mark could not be read) and the workspace
 *  the mark names (undefined for a malformed mark). */
export interface MoveState { moved: boolean | undefined; marked: string | undefined }

export interface DeploymentFreeze {
  /** A run's refusal now, in `workspace` (its id), or with undefined in the deployment's scope: `moving` while the
   *  freeze stands for the deployment's run and for one in the workspace the mark or the `default` slug's guard
   *  names, and for every run when the freeze, or while it stands the mark or the guard, cannot be read, or the guard
   *  names no workspace (fail closed); with no freeze, for a run naming no workspace, `workspace_required` once moved
   *  and `moving` when the mark cannot be read (logged and counted); none otherwise. Never rejects. */
  refusalOf(workspace: string | undefined): Promise<RunRefusal>;
  /** What this container knows of the move, for a reader that only says less (`move_state`): undefined when the
   *  freeze, or while it stands the mark or the guard, cannot be read, with no log and no count (the caller fails
   *  closed). A malformed mark is logged and counted once per container, when the answer first records it, whoever
   *  asked (a run or this), never on each answer. Never rejects. */
  moveState(): Promise<MoveState | undefined>;
}

const answerSchema = z.object({ Item: z.record(z.string(), z.unknown()).optional() }).loose();

/** A GetItem answer this read cannot make sense of (or a mark that names no workspace): read as unreadable (fail
 *  closed), never as "no row". */
class UnreadableAnswer extends Error {
  constructor() {
    super('the freeze read answered something that is not a GetItem result');
    this.name = 'UnreadableAnswer';
  }
}

/** A mark row naming no well-formed workspace id (lambda/shared/migration_mark.py `MalformedMark`): with no freeze it
 *  is the move to no workspace; under the freeze, a failed mark read. */
class MalformedMark extends Error {
  constructor() {
    super("the cut-over's mark names no workspace");
    this.name = 'MalformedMark';
  }
}

/** A failed mark read while the freeze stands (its read's error is the `cause`). */
class MarkUnreadable extends Error {
  constructor(cause: unknown) {
    super("the cut-over's mark could not be read", { cause });
    this.name = 'MarkUnreadable';
  }
}

/** One voc-workspaces row's `attributes` read strictly: its item, or undefined for no row; an answer it cannot parse
 *  throws (the role's grant names exactly these attributes, so the projection is always sent). Unlike
 *  session/workspace-status.ts `readWorkspaceRow`, which reads such an answer as no row. */
async function readStrictly(client: FreezeDocClient, tableName: string, key: { pk: string; sk: string },
  attributes: readonly string[]): Promise<Record<string, unknown> | undefined> {
  const parsed = answerSchema.safeParse(await getWorkspaceRow(client, tableName, key, attributes));
  if (!parsed.success) throw new UnreadableAnswer();
  const item = parsed.data.Item;
  return item !== undefined && Object.keys(item).length > 0 ? item : undefined;
}

/** A failed or empty guard read while the freeze stands (its read's error, if any, is the `cause`). */
class GuardUnreadable extends Error {
  constructor(cause: unknown) {
    super("the default slug's guard could not be read or names no workspace", { cause });
    this.name = 'GuardUnreadable';
  }
}

/** The workspace id the guard names; no guard, or one naming no well-formed workspace id, throws (under the freeze
 *  it is a fault: a freeze row exists only once M2 made default). */
async function readGuardRow(client: FreezeDocClient, tableName: string): Promise<string> {
  const guard = await readStrictly(client, tableName, GUARD_KEY, GUARD_READ_ATTRIBUTES);
  const guarded = guard?.workspace_id;
  if (typeof guarded !== 'string' || !WORKSPACE_ID.test(guarded)) throw new UnreadableAnswer();
  return guarded;
}

/** The workspace id the mark names, or undefined for no mark; a mark that names none throws. */
async function readMarkRow(client: FreezeDocClient, tableName: string): Promise<string | undefined> {
  const mark = await readStrictly(client, tableName, MARK_KEY, MARK_READ_ATTRIBUTES);
  if (mark === undefined) return undefined;
  const marked = mark.migrated_to;
  // A well-formed id only (lib/workspace-id.ts, LOCKSTEP with lambda/shared/workspace_ids.py): the slug `default`, a
  // lowercased id or a typo would never equal a run's header, so reading one as the mark would refuse nothing.
  if (typeof marked !== 'string' || !WORKSPACE_ID.test(marked)) throw new MalformedMark();
  return marked;
}

/** What one read found: whether the freeze stands, and while it does the workspaces the mark and the guard name;
 *  with no freeze, whether the deployment has moved (undefined: unknown) and the workspace the mark names. */
interface FreezeState { frozen: boolean; marked: string | undefined; guarded: string | undefined; moved?: boolean }

/** The move read with no freeze: [moved, the workspace]; a malformed mark is moved to no workspace; a failed read
 *  answers undefined (unknown), its error's name kept for the log line. */
async function readMove(client: FreezeDocClient, tableName: string): Promise<[boolean | undefined, string | undefined,
  string | undefined]> {
  try {
    const marked = await readMarkRow(client, tableName);
    return [marked !== undefined, marked, undefined];
  } catch (error) {
    return error instanceof MalformedMark ? [true, undefined, undefined] : [undefined, undefined, errorName(error)];
  }
}

/** The EMF line of one failed read (lambda/shared/deployment_freeze.py's metric, the ops alarm's: shared/ops_alerts.py
 *  `FREEZE_UNREADABLE_METRIC`, summed over lib/stacks/dlq-alarms.ts `DEPLOYMENT_FREEZE_API_SERVICES`). */
export function freezeUnreadableMetricLine(nowMs: number, service: string = FREEZE_METRIC_SERVICE): string {
  return JSON.stringify({
    _aws: {
      Timestamp: nowMs,
      CloudWatchMetrics: [{
        Namespace: METRIC_NAMESPACE, Dimensions: [['service']],
        Metrics: [{ Name: FREEZE_UNREADABLE_METRIC, Unit: 'Count' }],
      }],
    },
    service,
    [FREEZE_UNREADABLE_METRIC]: 1,
  });
}

/** Why one read failed, as a log line (never the error's text, its name only). */
function failureLine(error: unknown): string {
  if (error instanceof MarkUnreadable) {
    return `The cut-over's mark could not be read (${errorName(error.cause)}): the run is refused`;
  }
  if (error instanceof GuardUnreadable) {
    return `The default slug's guard could not be read or names no workspace (${errorName(error.cause)}): the run is refused`;
  }
  return `The migration's freeze could not be read (${errorName(error)}): the run is refused`;
}

/** A malformed mark's log line, said once per container (LOCKSTEP with lambda/shared/deployment_freeze.py
 *  `_MARK_MALFORMED`, held by api/test/test_plan_step_shared_rule.py). */
const MARK_MALFORMED_LINE = "The cut-over's mark names no workspace (malformed): default is not told, its shared "
  + "stores' writes are refused";

/** The reader's log line of a failed read, and its metric line (both to the function's log). */
export const warnLine = (line: string): void => { console.warn(line); };
export const emitLine = (line: string): void => { console.log(line); };
/** Where a malformed mark's line goes when `warn` or `emit` threw (the Python copy's standard-library fallback). */
export const fallbackLine = (line: string): void => { console.error(line); };

export function createDeploymentFreeze(
  client: FreezeDocClient, tableName: string, nowMs: () => number = () => Date.now(),
  warn: (line: string) => void = warnLine, emit: (line: string) => void = emitLine,
  service: string = FREEZE_METRIC_SERVICE, fallback: (line: string) => void = fallbackLine,
): DeploymentFreeze {
  // The one answer this container keeps (a failed read is never kept), and the move once seen (sticky: the mark is
  // not read again for the container's life, the freeze row still is).
  const kept = new Map<'freeze', FreezeState & { at: number }>();
  // `failure`: a failed mark read with no freeze, its error's name, for the refusal's log line.
  const move: { to?: { marked: string | undefined }; failure: string } = { failure: 'unknown' };
  // Whether a malformed mark was logged and counted (once per container, when the answer first records it).
  const malformed = { counted: false };

  function failed(line: string, asked: number): undefined {
    warn(line);
    emit(freezeUnreadableMetricLine(asked, service));
  }

  async function readState(): Promise<FreezeState> {
    if (await readStrictly(client, tableName, FREEZE_KEY, FREEZE_READ_ATTRIBUTES) !== undefined) {
      const marked = await readMarkRow(client, tableName).catch((error: unknown) => { throw new MarkUnreadable(error); });
      const guarded = await readGuardRow(client, tableName).catch((error: unknown) => { throw new GuardUnreadable(error); });
      return { frozen: true, marked, guarded };
    }
    if (move.to !== undefined) return { frozen: false, marked: move.to.marked, guarded: undefined, moved: true };
    const [moved, marked, failure] = await readMove(client, tableName);
    if (moved === undefined) {
      move.failure = failure ?? 'unknown';
      return { frozen: false, marked: undefined, guarded: undefined, moved: undefined };
    }
    if (moved) move.to = { marked };
    return { frozen: false, marked, guarded: undefined, moved };
  }

  /** This container's answer; a failed read is logged and counted unless `quiet` (a reader that only says less). */
  async function state(asked: number, quiet = false): Promise<FreezeState | undefined> {
    const held = kept.get('freeze');
    // Wall time, as the Python copy keeps it; a clock that went back since the read leaves the answer untrusted.
    if (held !== undefined && held.at <= asked && asked < held.at + FREEZE_CACHE_MS) return held;
    if (!tableName) {
      return quiet ? undefined : failed(
        "The migration's freeze cannot be read (WORKSPACES_TABLE is not configured): the run is refused", asked);
    }
    const read = await readState().then((found) => found, (error: unknown) => ({ unread: error }));
    if ('unread' in read) return quiet ? undefined : failed(failureLine(read.unread), asked);
    // a known answer is kept 30 s (the sticky move too); an unknown move is not, so the next run reads again
    if (read.frozen || read.moved !== undefined) kept.set('freeze', { ...read, at: asked });
    countMalformed(read, asked);
    return read;
  }

  /** A malformed mark (moved to no workspace), kept first by `state`, then logged and counted once per container
   *  (LOCKSTEP with FreezeCache.state); a log that throws never changes the answer, and the next fresh read tries
   *  again. */
  function countMalformed(read: FreezeState, asked: number): void {
    if (read.frozen || read.moved !== true || read.marked !== undefined || malformed.counted) return;
    try {
      failed(MARK_MALFORMED_LINE, asked);
      malformed.counted = true;
    } catch (error) {
      try {
        fallback(`${MARK_MALFORMED_LINE} (its log or count failed: ${errorName(error)})`);
      } catch {
        // the fallback failing too: the answer stands (never rejects), and the next fresh read tries again
      }
    }
  }

  async function refusalOf(workspace: string | undefined): Promise<RunRefusal> {
    const asked = nowMs();
    const read = await state(asked);
    if (read === undefined) return 'moving';
    if (read.frozen) {
      return workspace === undefined || workspace === read.marked || workspace === read.guarded ? 'moving' : undefined;
    }
    if (workspace !== undefined) return undefined;
    if (read.moved === undefined) {
      failed(`The cut-over's mark could not be read with no freeze (${move.failure}): the run naming no workspace is `
        + 'refused', asked);
      return 'moving';
    }
    return read.moved ? 'workspace_required' : undefined;
  }

  return {
    refusalOf,
    async moveState() {
      const asked = nowMs();
      const read = await state(asked, true);
      return read && { moved: read.frozen ? false : read.moved, marked: read.marked };
    },
  };
}

/** The move's 409 (lambda/shared/deployment_freeze.py `WORKSPACE_REQUIRED_CODE`, `WORKSPACE_REQUIRED_MESSAGE`): the
 *  route works in a workspace, so open one. */
export const WORKSPACE_REQUIRED_CODE = 'workspace_required';
export const WORKSPACE_REQUIRED_MESSAGE = 'This deployment has moved into its default workspace: open a workspace first.';

/** The 409's JSON body, the Python APIs' shape (`success`, `error`, `code`; no `Retry-After`: it is not retryable). */
export function workspaceRequiredBody(): string {
  return JSON.stringify({ success: false, error: WORKSPACE_REQUIRED_MESSAGE, code: WORKSPACE_REQUIRED_CODE });
}

/** The 503's JSON body, the Python APIs' shape (`success`, `error`, `code`, `retry_after`). */
export function deploymentMovingBody(): string {
  return JSON.stringify({
    success: false, error: DEPLOYMENT_MOVING_MESSAGE, code: DEPLOYMENT_MOVING_CODE,
    retry_after: DEPLOYMENT_MOVING_RETRY_AFTER_SECONDS,
  });
}
