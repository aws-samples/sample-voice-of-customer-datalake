/**
 * M3's freeze for the chat stream (docs/multi-workspace.md, "The cut-over mark", steps 1 and 4; M3-2, 7.551.00):
 * while the freeze row stands, a `POST /chat/stream` that names no workspace (no `X-Workspace-Id`) answers a retryable
 * 503 before anything runs, the same answer the Python APIs give (lambda/shared/deployment_freeze.py
 * `DeploymentMoving`, code `deployment_moving`, `Retry-After`), and so does a run in the workspace the cut-over's mark
 * names (default's, read-only from the mark until the freeze lifts), and so does one in the workspace the `default`
 * slug's guard names (default's from M2's create-default on, so a container whose cache still says "frozen, no mark"
 * for 30 seconds after the mark refuses default's runs all the same); a run in any other workspace goes on. Without
 * the freeze nothing is refused (the owner's choice (a′), 2026-12-10: the freeze half only).
 *
 * LOCKSTEP with lambda/shared/deployment_freeze.py, lambda/shared/migration_freeze.py and migration_mark.py:
 * - one strongly consistent GetItem of voc-workspaces `MIGRATION#freeze` / `freeze`, its keys only (the role's grant,
 *   lib/utils/workspace-resolution-grants.ts `grantMigrationFreezeRead`); a row there is the freeze;
 * - while it stands, a second one of the mark, `MIGRATION#mark` / `mark`, its `pk`, `sk` and `migrated_to` (the
 *   marked workspace's id; `grantMigrationMarkRead`), and a third of the guard, `SLUG#default` / `META`, its `pk`,
 *   `sk` and `workspace_id` (lambda/shared/platform_workspaces.py `DEFAULT_GUARD_KEY`, `DEFAULT_GUARD_ATTRIBUTES`;
 *   `grantDefaultGuardRead`); without the freeze neither is read;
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
/** The metric of a failed read and the service it is counted under (lambda/shared/ops_alerts.py
 *  `FREEZE_UNREADABLE_METRIC`; lib/stacks/dlq-alarms.ts names this service among the alarm's). */
export const FREEZE_UNREADABLE_METRIC = 'DeploymentFreezeUnreadable';
export const FREEZE_METRIC_SERVICE = 'voc-chat-stream';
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

export interface DeploymentFreeze {
  /** Whether a run must be refused now: in `workspace` (its id), or with undefined in the deployment's scope. True
   *  while the freeze stands for the deployment's run and for one in the workspace the mark or the `default` slug's
   *  guard names; true for every run when the freeze, or while it stands the mark or the guard, cannot be read, or
   *  the guard names no workspace (fail closed). Never rejects. */
  refusesRunIn(workspace: string | undefined): Promise<boolean>;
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
  if (typeof marked !== 'string' || !WORKSPACE_ID.test(marked)) throw new UnreadableAnswer();
  return marked;
}

/** What one read found: whether the freeze stands, and while it does the workspaces the mark and the guard name. */
interface FreezeState { frozen: boolean; marked: string | undefined; guarded: string | undefined }

async function readState(client: FreezeDocClient, tableName: string): Promise<FreezeState> {
  if (await readStrictly(client, tableName, FREEZE_KEY, FREEZE_READ_ATTRIBUTES) === undefined) {
    return { frozen: false, marked: undefined, guarded: undefined };
  }
  const marked = await readMarkRow(client, tableName).catch((error: unknown) => { throw new MarkUnreadable(error); });
  const guarded = await readGuardRow(client, tableName).catch((error: unknown) => { throw new GuardUnreadable(error); });
  return { frozen: true, marked, guarded };
}

/** The EMF line of one failed read (lambda/shared/deployment_freeze.py's metric, the ops alarm's: shared/ops_alerts.py
 *  `FREEZE_UNREADABLE_METRIC`, summed over lib/stacks/dlq-alarms.ts `DEPLOYMENT_FREEZE_API_SERVICES`). */
export function freezeUnreadableMetricLine(nowMs: number): string {
  return JSON.stringify({
    _aws: {
      Timestamp: nowMs,
      CloudWatchMetrics: [{
        Namespace: METRIC_NAMESPACE, Dimensions: [['service']],
        Metrics: [{ Name: FREEZE_UNREADABLE_METRIC, Unit: 'Count' }],
      }],
    },
    service: FREEZE_METRIC_SERVICE,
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

export function createDeploymentFreeze(
  client: FreezeDocClient, tableName: string, nowMs: () => number = () => Date.now(),
  warn: (line: string) => void = (line) => { console.warn(line); },
  emit: (line: string) => void = (line) => { console.log(line); },
): DeploymentFreeze {
  // The one answer this container keeps (a failed read is never kept).
  const kept = new Map<'freeze', FreezeState & { at: number }>();

  function failed(line: string, asked: number): undefined {
    warn(line);
    emit(freezeUnreadableMetricLine(asked));
  }

  async function state(asked: number): Promise<FreezeState | undefined> {
    const held = kept.get('freeze');
    // Wall time, as the Python copy keeps it; a clock that went back since the read leaves the answer untrusted.
    if (held !== undefined && held.at <= asked && asked < held.at + FREEZE_CACHE_MS) return held;
    if (!tableName) {
      return failed("The migration's freeze cannot be read (WORKSPACES_TABLE is not configured): the run is refused",
        asked);
    }
    try {
      const read = await readState(client, tableName);
      kept.set('freeze', { ...read, at: asked });
      return read;
    } catch (error) {
      return failed(failureLine(error), asked);
    }
  }

  return {
    async refusesRunIn(workspace) {
      const read = await state(nowMs());
      if (read === undefined) return true;
      return read.frozen && (workspace === undefined || workspace === read.marked || workspace === read.guarded);
    },
  };
}

/** The 503's JSON body, the Python APIs' shape (`success`, `error`, `code`, `retry_after`). */
export function deploymentMovingBody(): string {
  return JSON.stringify({
    success: false, error: DEPLOYMENT_MOVING_MESSAGE, code: DEPLOYMENT_MOVING_CODE,
    retry_after: DEPLOYMENT_MOVING_RETRY_AFTER_SECONDS,
  });
}
