/**
 * M3's freeze read for the chat stream: one keys-only, strongly consistent GetItem of the freeze row, kept 30 s, and
 * fail closed (a failed read, or no table, is read as frozen and never kept). While the freeze stands the cut-over's
 * mark is read with it (its three attributes, one answer kept the same 30 s): a run in the workspace it names is
 * refused too, and a mark that cannot be read refuses a run in any workspace. The `default` slug's guard is read
 * third: a run in the workspace it names is refused, mark or no mark, and a guard that cannot be read or
 * names no workspace refuses a run in any workspace.
 */
import { describe, expect, it, vi } from 'vitest';
import { GetCommand } from '@aws-sdk/lib-dynamodb';

import {
  createDeploymentFreeze, deploymentMovingBody, FREEZE_CACHE_MS, FREEZE_KEY, FREEZE_READ_ATTRIBUTES, GUARD_KEY,
  GUARD_READ_ATTRIBUTES, MARK_KEY, MARK_READ_ATTRIBUTES, freezeUnreadableMetricLine, workspaceRequiredBody,
  WORKSPACE_REQUIRED_CODE, WORKSPACE_REQUIRED_MESSAGE, type DeploymentFreeze,
} from './deployment-freeze.js';

/** A client answering the freeze row's reads and, under the freeze, the mark's and the guard's in turn from
 *  `answers` (none left: no row); with no freeze the mark is read to tell the move (slice D), and that read answers
 *  `moveMark` (no mark unless given), never one of `answers`. */
function clientAnsweringMoved(moveMark: Record<string, unknown> | Error, ...answers: (Record<string, unknown> | Error)[]) {
  let frozen = false;
  const send = vi.fn((command: GetCommand) => {
    const key = command.input.Key as { pk?: string } | undefined;
    const next = !frozen && key?.pk === 'MIGRATION#mark' ? moveMark : answers.shift() ?? {};
    if (key?.pk === 'MIGRATION#freeze') frozen = !(next instanceof Error) && 'Item' in next;
    return next instanceof Error ? Promise.reject(next) : Promise.resolve(next);
  });
  return { send };
}

function clientAnswering(...answers: (Record<string, unknown> | Error)[]) {
  return clientAnsweringMoved({}, ...answers);
}

type FreezeArgs = Parameters<typeof createDeploymentFreeze>;
/** The freeze read over `client` on voc-workspaces, its clock `now` and its warnings `warn`. */
function freezeOver(client: FreezeArgs[0], now: FreezeArgs[2] = () => 0, warn: FreezeArgs[3] = vi.fn()): DeploymentFreeze {
  return createDeploymentFreeze(client, 'voc-workspaces', now, warn);
}

/** The key of every GetItem `client` was sent, in order. */
const sentKeys = (client: ReturnType<typeof clientAnswering>) => client.send.mock.calls.map(([command]) => command.input.Key);

/** Whether `freeze` refuses a run in `workspace` now (any refusal: the 503 or the move's 409). */
async function refuses(freeze: DeploymentFreeze, workspace: string | undefined): Promise<boolean> {
  return await freeze.refusalOf(workspace) !== undefined;
}

const FROZEN = { Item: { pk: 'MIGRATION#freeze', sk: 'freeze' } };
const MARKED = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8';
const OTHER = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9';
const MARK = { Item: { pk: 'MIGRATION#mark', sk: 'mark', migrated_to: MARKED } };
const NO_MARK = {};
/** A mark read that fails (an error, or a row naming no workspace) and the error name its log line says. */
const MARK_FAILURES: [string, Record<string, unknown> | Error, string][] = [
  ['a failed read', Object.assign(new Error('secret detail'), { name: 'AccessDeniedException' }), 'AccessDeniedException'],
  ['a mark naming no workspace', { Item: { pk: 'MIGRATION#mark', sk: 'mark' } }, 'MalformedMark'],
];
/** The workspace the `default` slug's guard names, and its row. */
const GUARDED = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7DA';
const GUARD = { Item: { pk: 'SLUG#default', sk: 'META', workspace_id: GUARDED } };

/** A freeze read at 1 s on a manual clock whose first read finds no freeze and the next ones the freeze. */
function freezingLater() {
  const clock = { now: 1_000 };
  const client = clientAnswering({}, FROZEN, NO_MARK, GUARD);
  return { clock, client, freeze: freezeOver(client, () => clock.now) };
}

/** Two runs in another workspace over `client` (warnings to `warn`): whether each was refused, then the reads made. */
async function twoRunsElsewhere(client: ReturnType<typeof clientAnswering>, warn: FreezeArgs[3]): Promise<unknown[]> {
  const freeze = freezeOver(client, () => 0, warn);
  return [await refuses(freeze, OTHER), await refuses(freeze, OTHER), client.send.mock.calls.length];
}

describe('createDeploymentFreeze', () => {
  it('reads the freeze row, its keys only, strongly consistent', async () => {
    const client = clientAnswering(FROZEN, NO_MARK, GUARD);
    const freeze = freezeOver(client);

    expect(await refuses(freeze, undefined)).toBe(true);
    const [command] = client.send.mock.calls[0] ?? [];
    expect(command).toBeInstanceOf(GetCommand);
    expect(command?.input).toStrictEqual({
      TableName: 'voc-workspaces', Key: { pk: 'MIGRATION#freeze', sk: 'freeze' }, ConsistentRead: true,
      ProjectionExpression: '#a0, #a1', ExpressionAttributeNames: { '#a0': 'pk', '#a1': 'sk' },
    });
    expect([FREEZE_KEY, FREEZE_READ_ATTRIBUTES]).toStrictEqual([{ pk: 'MIGRATION#freeze', sk: 'freeze' }, ['pk', 'sk']]);
  });

  it('reads no row as not frozen', async () => {
    const freeze = createDeploymentFreeze(clientAnswering({}), 'voc-workspaces', () => 0, vi.fn());
    expect(await refuses(freeze, undefined)).toBe(false);
  });

  it('reads at most once in 30 seconds, and sees a freeze set inside the window once it ends', async () => {
    const { clock, client, freeze } = freezingLater();
    const answers: boolean[] = [];

    answers.push(await refuses(freeze, undefined));
    clock.now += FREEZE_CACHE_MS - 1;
    answers.push(await refuses(freeze, undefined));
    const readsInTheWindow = client.send.mock.calls.length;
    clock.now += 1;
    answers.push(await refuses(freeze, undefined));

    expect(answers).toStrictEqual([false, false, true]);
    // with no freeze the mark is read too, to tell the move (slice D): two reads, then three under the freeze
    expect([readsInTheWindow, client.send.mock.calls.length, FREEZE_CACHE_MS]).toStrictEqual([2, 5, 30_000]);
  });

  it('reads once for two calls at the same instant (the window includes its own start)', async () => {
    const client = clientAnswering({}, FROZEN);
    const freeze = freezeOver(client, () => 1_000);

    const answers = [await refuses(freeze, undefined), await refuses(freeze, undefined)];
    expect([answers, client.send.mock.calls.length]).toStrictEqual([[false, false], 2]);
  });

  it('reads the row again when the wall clock goes back (as lambda/shared/deployment_freeze.py does)', async () => {
    const { clock, client, freeze } = freezingLater();

    const first = await refuses(freeze, undefined);
    clock.now -= 1;
    expect([first, await refuses(freeze, undefined), client.send.mock.calls.length]).toStrictEqual([false, true, 5]);
  });

  it('fails closed on a failed read, logs its name only, and reads again next time', async () => {
    const warn = vi.fn();
    const client = clientAnswering(
      Object.assign(new Error('secret detail'), { name: 'ProvisionedThroughputExceeded' }), {});
    const freeze = createDeploymentFreeze(client, 'voc-workspaces', () => 0, warn, vi.fn());

    const answers = [await refuses(freeze, undefined), await refuses(freeze, undefined)];
    expect(answers).toStrictEqual([true, false]);
    expect(warn).toHaveBeenCalledExactlyOnceWith(
      "The migration's freeze could not be read (ProvisionedThroughputExceeded): the run is refused");
    expect(client.send).toHaveBeenCalledTimes(3);
  });

  it('fails closed on a failed freeze read for a run in a workspace too (it cannot tell the mark)', async () => {
    const client = clientAnswering(new Error('throttled'));
    const freeze = freezeOver(client);
    expect([await refuses(freeze, MARKED), client.send.mock.calls.length]).toStrictEqual([true, 1]);
  });

  it.each([
    ['an Item that is no map', { Item: 'frozen' }],
    ['no answer object', null],
  ])('fails closed on a response it cannot read (%s), and keeps nothing', async (_label, answer) => {
    const warn = vi.fn();
    const send = vi.fn((_command: GetCommand) => Promise.resolve(answer));
    const freeze = createDeploymentFreeze({ send }, 'voc-workspaces', () => 0, warn);

    expect([await refuses(freeze, undefined), await refuses(freeze, undefined), send.mock.calls.length])
      .toStrictEqual([true, true, 2]);
    expect(warn).toHaveBeenCalledWith(
      "The migration's freeze could not be read (UnreadableAnswer): the run is refused");
  });

  it('fails closed without a workspaces table, reading nothing', async () => {
    const warn = vi.fn();
    const client = clientAnswering();
    const freeze = createDeploymentFreeze(client, '', () => 0, warn);

    expect([await refuses(freeze, undefined), await refuses(freeze, MARKED)]).toStrictEqual([true, true]);
    expect(client.send).not.toHaveBeenCalled();
    expect(warn).toHaveBeenCalledWith(
      "The migration's freeze cannot be read (WORKSPACES_TABLE is not configured): the run is refused");
  });
});

describe("the cut-over's mark (docs/multi-workspace.md, \"The cut-over mark\", step 4)", () => {
  it('reads the mark right after the freeze, its three attributes only, strongly consistent', async () => {
    const client = clientAnswering(FROZEN, MARK, GUARD);
    const freeze = freezeOver(client);

    expect(await refuses(freeze, MARKED)).toBe(true);
    const [command] = client.send.mock.calls[1] ?? [];
    expect(command?.input).toStrictEqual({
      TableName: 'voc-workspaces', Key: { pk: 'MIGRATION#mark', sk: 'mark' }, ConsistentRead: true,
      ProjectionExpression: '#a0, #a1, #a2', ExpressionAttributeNames: { '#a0': 'pk', '#a1': 'sk', '#a2': 'migrated_to' },
    });
    expect([MARK_KEY, MARK_READ_ATTRIBUTES]).toStrictEqual([{ pk: 'MIGRATION#mark', sk: 'mark' }, ['pk', 'sk', 'migrated_to']]);
  });

  it('refuses a run in the marked workspace and the deployment, and lets another workspace go on', async () => {
    const client = clientAnswering(FROZEN, MARK, GUARD);
    const freeze = freezeOver(client);

    const answers = [await refuses(freeze, MARKED), await refuses(freeze, OTHER),
      await refuses(freeze, undefined)];
    expect([answers, client.send.mock.calls.length]).toStrictEqual([[true, false, true], 3]);
  });

  it("lets every workspace but the guard's go on while frozen with no mark", async () => {
    const freeze = createDeploymentFreeze(clientAnswering(FROZEN, NO_MARK, GUARD), 'voc-workspaces', () => 0, vi.fn());
    expect([await refuses(freeze, MARKED), await refuses(freeze, GUARDED)]).toStrictEqual([false, true]);
  });

  it('reads the mark without the freeze only to tell the move: before it, nothing is refused', async () => {
    const client = clientAnswering({}, MARK);
    const freeze = freezeOver(client);

    expect([await refuses(freeze, MARKED), await refuses(freeze, undefined), client.send.mock.calls.length])
      .toStrictEqual([false, false, 2]);
    expect(sentKeys(client)).toStrictEqual([FREEZE_KEY, MARK_KEY]);
  });

  it('keeps the freeze and the mark together for 30 seconds, then reads both again', async () => {
    const clock = { now: 1_000 };
    const client = clientAnswering(FROZEN, MARK, GUARD, FROZEN, NO_MARK, GUARD);
    const freeze = freezeOver(client, () => clock.now);

    const inWindow = [await refuses(freeze, MARKED)];
    clock.now += FREEZE_CACHE_MS - 1;
    inWindow.push(await refuses(freeze, MARKED));
    const reads = client.send.mock.calls.length;
    clock.now += 1;
    expect([inWindow, reads, await refuses(freeze, MARKED), client.send.mock.calls.length])
      .toStrictEqual([[true, true], 3, false, 6]);
  });

  it.each([
    ...MARK_FAILURES,
    ['a blank workspace', { Item: { pk: 'MIGRATION#mark', sk: 'mark', migrated_to: ' ' } }, 'MalformedMark'],
    // Not a well-formed workspace id (lib/workspace-id.ts WORKSPACE_ID): it would never equal a header, so fail open.
    ['the slug', { Item: { pk: 'MIGRATION#mark', sk: 'mark', migrated_to: 'default' } }, 'MalformedMark'],
    ['a lowercased id', { Item: { pk: 'MIGRATION#mark', sk: 'mark', migrated_to: MARKED.toLowerCase() } }, 'MalformedMark'],
    ['a typo', { Item: { pk: 'MIGRATION#mark', sk: 'mark', migrated_to: MARKED.slice(0, -1) } }, 'MalformedMark'],
    ['a padded id', { Item: { pk: 'MIGRATION#mark', sk: 'mark', migrated_to: ` ${MARKED} ` } }, 'MalformedMark'],
    ['an answer it cannot read', { Item: 'marked' }, 'UnreadableAnswer'],
  ])('fails closed on %s while frozen: a run in any workspace is refused, and nothing is kept', async (_label, answer, name) => {
    const warn = vi.fn();
    const client = clientAnswering(FROZEN, answer, FROZEN, NO_MARK, GUARD);
    expect(await twoRunsElsewhere(client, warn)).toStrictEqual([true, false, 5]);
    expect(warn).toHaveBeenCalledExactlyOnceWith(`The cut-over's mark could not be read (${name}): the run is refused`);
  });
});

describe("the default slug's guard, read with the freeze (the 30 seconds after the mark)", () => {
  it('reads the guard third, its three attributes only, strongly consistent', async () => {
    const client = clientAnswering(FROZEN, NO_MARK, GUARD);
    const freeze = freezeOver(client);

    expect(await refuses(freeze, GUARDED)).toBe(true);
    const [command] = client.send.mock.calls[2] ?? [];
    expect(command?.input).toStrictEqual({
      TableName: 'voc-workspaces', Key: { pk: 'SLUG#default', sk: 'META' }, ConsistentRead: true,
      ProjectionExpression: '#a0, #a1, #a2', ExpressionAttributeNames: { '#a0': 'pk', '#a1': 'sk', '#a2': 'workspace_id' },
    });
    expect([GUARD_KEY, GUARD_READ_ATTRIBUTES]).toStrictEqual([{ pk: 'SLUG#default', sk: 'META' }, ['pk', 'sk', 'workspace_id']]);
  });

  it.each([
    ['no mark', NO_MARK],
    ['the mark naming it', { Item: { pk: 'MIGRATION#mark', sk: 'mark', migrated_to: GUARDED } }],
    ['a mark naming another workspace', MARK],
  ])("refuses a run in the guard's workspace under the freeze with %s, and lets another go on", async (_label, mark) => {
    const freeze = createDeploymentFreeze(clientAnswering(FROZEN, mark, GUARD), 'voc-workspaces', () => 0, vi.fn());
    expect([await refuses(freeze, GUARDED), await refuses(freeze, OTHER)]).toStrictEqual([true, false]);
  });

  it('never reads the guard without the freeze', async () => {
    const client = clientAnswering({}, GUARD);
    const freeze = freezeOver(client);
    expect([await refuses(freeze, GUARDED), client.send.mock.calls.length]).toStrictEqual([false, 2]);
    expect(sentKeys(client)).toStrictEqual([FREEZE_KEY, MARK_KEY]);
  });

  it.each([
    ['no guard row', {}, 'UnreadableAnswer'],
    ['a guard naming no workspace', { Item: { pk: 'SLUG#default', sk: 'META' } }, 'UnreadableAnswer'],
    ['a guard naming the slug', { Item: { pk: 'SLUG#default', sk: 'META', workspace_id: 'default' } }, 'UnreadableAnswer'],
    ['a failed read', Object.assign(new Error('secret detail'), { name: 'AccessDeniedException' }), 'AccessDeniedException'],
  ])('fails closed on %s while frozen: a run in any workspace is refused, and nothing is kept', async (_label, guard, name) => {
    const warn = vi.fn();
    const client = clientAnswering(FROZEN, NO_MARK, guard, FROZEN, NO_MARK, GUARD);
    expect(await twoRunsElsewhere(client, warn)).toStrictEqual([true, false, 6]);
    expect(warn).toHaveBeenCalledExactlyOnceWith(
      `The default slug's guard could not be read or names no workspace (${name}): the run is refused`);
  });
});

describe('the metric of a failed read (the ops alarm on an unreadable freeze)', () => {
  it('emits DeploymentFreezeUnreadable under the service voc-chat-stream, in the VoC namespace', () => {
    expect(JSON.parse(freezeUnreadableMetricLine(1_000))).toStrictEqual({
      _aws: {
        Timestamp: 1_000,
        CloudWatchMetrics: [{ Namespace: 'VoC', Dimensions: [['service']],
          Metrics: [{ Name: 'DeploymentFreezeUnreadable', Unit: 'Count' }] }],
      },
      service: 'voc-chat-stream', DeploymentFreezeUnreadable: 1,
    });
  });

  it.each([
    ['the freeze', [new Error('throttled')]],
    ['the mark', [FROZEN, new Error('throttled')]],
    ['the guard', [FROZEN, NO_MARK, new Error('throttled')]],
  ])('emits one metric line on a failed read of %s', async (_label, answers) => {
    const emit = vi.fn();
    const freeze = createDeploymentFreeze(clientAnswering(...answers), 'voc-workspaces', () => 5, vi.fn(), emit);
    await refuses(freeze, OTHER);
    expect(emit).toHaveBeenCalledExactlyOnceWith(freezeUnreadableMetricLine(5));
  });

  it("counts a failed read under the plan step's own service when it is given (voc-plan-step)", async () => {
    const emit = vi.fn();
    const freeze = createDeploymentFreeze(clientAnswering(new Error('throttled')), 'voc-workspaces', () => 5, vi.fn(),
      emit, 'voc-plan-step');
    await refuses(freeze, undefined);
    expect(emit).toHaveBeenCalledExactlyOnceWith(freezeUnreadableMetricLine(5, 'voc-plan-step'));
    expect(JSON.parse(freezeUnreadableMetricLine(5, 'voc-plan-step'))).toMatchObject({ service: 'voc-plan-step' });
  });

  it('emits none on a read that succeeds, frozen or not', async () => {
    const emit = vi.fn();
    const freeze = createDeploymentFreeze(clientAnswering({}, NO_MARK), 'voc-workspaces', () => 0, vi.fn(), emit);
    await refuses(freeze, undefined);
    const frozen = createDeploymentFreeze(clientAnswering(FROZEN, MARK, GUARD), 'voc-workspaces', () => 0, vi.fn(), emit);
    await refuses(frozen, OTHER);
    expect(emit).not.toHaveBeenCalled();
  });
});

describe('deploymentMovingBody', () => {
  it("is the Python APIs' DeploymentMoving body (lambda/shared/deployment_freeze.py)", () => {
    expect(JSON.parse(deploymentMovingBody())).toStrictEqual({
      success: false, error: 'This deployment is moving into its workspace; please try again shortly.',
      code: 'deployment_moving', retry_after: 60,
    });
  });
});

describe('the move (the route split, slice D: lambda/shared/deployment_freeze.py FreezeCache._moved)', () => {
  const MOVED_MARK = MARK;
  const MALFORMED = { Item: { pk: 'MIGRATION#mark', sk: 'mark', migrated_to: 'default' } };

  it("once moved, a run naming no workspace answers the 409 and a run in any workspace goes on", async () => {
    const freeze = createDeploymentFreeze(clientAnsweringMoved(MOVED_MARK), 'voc-workspaces', () => 0, vi.fn(), vi.fn());
    expect([await freeze.refusalOf(undefined), await freeze.refusalOf(MARKED), await freeze.refusalOf(OTHER)])
      .toStrictEqual(['workspace_required', undefined, undefined]);
  });

  it('keeps the move for the container: past 30 seconds only the freeze row is read again', async () => {
    const clock = { now: 0 };
    const client = clientAnsweringMoved(MOVED_MARK);
    const freeze = createDeploymentFreeze(client, 'voc-workspaces', () => clock.now, vi.fn(), vi.fn());
    await freeze.refusalOf(undefined);
    clock.now = FREEZE_CACHE_MS;
    expect(await freeze.refusalOf(undefined)).toBe('workspace_required');
    expect(sentKeys(client)).toStrictEqual([FREEZE_KEY, MARK_KEY, FREEZE_KEY]);
  });

  it('a freeze set again after the move refuses as the freeze does (M4 keeps the freeze row first)', async () => {
    const clock = { now: 0 };
    const client = clientAnsweringMoved(MOVED_MARK, {}, FROZEN, MARK, GUARD);
    const freeze = createDeploymentFreeze(client, 'voc-workspaces', () => clock.now, vi.fn(), vi.fn());
    expect(await freeze.refusalOf(OTHER)).toBeUndefined();
    clock.now = FREEZE_CACHE_MS;
    expect([await freeze.refusalOf(OTHER), await freeze.refusalOf(MARKED)]).toStrictEqual([undefined, 'moving']);
  });

  it('a malformed mark with no freeze is the move to no workspace: logged and counted once per container, when first recorded',
    async () => {
      // LOCKSTEP with lambda/shared/deployment_freeze.py FreezeCache: whoever asks first (here a run), never again on
      // later answers (a run or moveState), 30 seconds on too
      const clock = { now: 0 };
      const warn = vi.fn();
      const emit = vi.fn();
      const freeze = createDeploymentFreeze(clientAnsweringMoved(MALFORMED), 'voc-workspaces', () => clock.now, warn, emit);
      expect(await freeze.refusalOf(undefined)).toBe('workspace_required');
      expect([warn.mock.calls, emit.mock.calls.length]).toStrictEqual([[["The cut-over's mark names no workspace "
        + "(malformed): default is not told, its shared stores' writes are refused"]], 1]);
      const later = [await freeze.refusalOf(MARKED), await freeze.moveState(), await freeze.moveState()];
      clock.now = FREEZE_CACHE_MS;
      later.push(await freeze.moveState());
      const moved = { moved: true, marked: undefined };
      expect(later).toStrictEqual([undefined, moved, moved, moved]);
      expect([warn.mock.calls.length, emit.mock.calls.length]).toStrictEqual([1, 1]);
    });

  it("a malformed mark's log that throws never changes the answer, and is tried again at the next read", async () => {
    const clock = { now: 0 };
    const warn = vi.fn().mockImplementationOnce(() => { throw new Error('the log is broken'); });
    const emit = vi.fn();
    const fallback = vi.fn();
    const freeze = createDeploymentFreeze(clientAnsweringMoved(MALFORMED), 'voc-workspaces', () => clock.now, warn, emit,
      'voc-chat-stream', fallback);
    expect([await freeze.moveState(), await freeze.refusalOf(undefined)])
      .toStrictEqual([{ moved: true, marked: undefined }, 'workspace_required']);
    expect([warn.mock.calls.length, emit.mock.calls.length, fallback.mock.calls]).toStrictEqual([1, 0, [[
      "The cut-over's mark names no workspace (malformed): default is not told, its shared stores' writes are refused "
      + '(its log or count failed: Error)']]]);
    clock.now = FREEZE_CACHE_MS;
    const later = [await freeze.refusalOf(undefined)];
    clock.now = 2 * FREEZE_CACHE_MS;
    expect([...later, await freeze.moveState()]).toStrictEqual(['workspace_required', { moved: true, marked: undefined }]);
    expect([warn.mock.calls.length, emit.mock.calls.length, fallback.mock.calls.length]).toStrictEqual([2, 1, 1]);
  });

  it("a malformed mark's fallback line that throws too still never rejects", async () => {
    const broken = (): void => { throw new Error('the log is broken'); };
    const freeze = createDeploymentFreeze(clientAnsweringMoved(MALFORMED), 'voc-workspaces', () => 0, broken, broken,
      'voc-chat-stream', broken);
    expect([await freeze.moveState(), await freeze.refusalOf(undefined)])
      .toStrictEqual([{ moved: true, marked: undefined }, 'workspace_required']);
  });

  it('a mark that cannot be read with no freeze: a run naming no workspace gets the 503, logged and counted, never kept',
    async () => {
      const warn = vi.fn();
      const emit = vi.fn();
      const denied = Object.assign(new Error('secret detail'), { name: 'AccessDeniedException' });
      const client = clientAnsweringMoved(denied);
      const freeze = createDeploymentFreeze(client, 'voc-workspaces', () => 0, warn, emit);
      expect([await freeze.refusalOf(MARKED), await freeze.refusalOf(undefined)]).toStrictEqual([undefined, 'moving']);
      expect(warn).toHaveBeenCalledExactlyOnceWith("The cut-over's mark could not be read with no freeze "
        + '(AccessDeniedException): the run naming no workspace is refused');
      expect(emit).toHaveBeenCalledExactlyOnceWith(expect.any(String));
      // not kept: each run read the freeze row and the mark again (4 reads), and the move is still unknown
      expect([client.send.mock.calls.length, await freeze.moveState()])
        .toStrictEqual([4, { moved: undefined, marked: undefined }]);
    });

  it('tells the move to a reader that only says less: not moved, moved to the mark, frozen, or unknown', async () => {
    const at = (moveMark: Record<string, unknown> | Error, ...answers: (Record<string, unknown> | Error)[]) =>
      createDeploymentFreeze(clientAnsweringMoved(moveMark, ...answers), 'voc-workspaces', () => 0, vi.fn(), vi.fn())
        .moveState();
    expect(await at({})).toStrictEqual({ moved: false, marked: undefined });
    expect(await at(MOVED_MARK)).toStrictEqual({ moved: true, marked: MARKED });
    expect(await at({}, FROZEN, MARK, GUARD)).toStrictEqual({ moved: false, marked: MARKED });
    expect(await at({}, new Error('throttled'))).toBeUndefined();
  });

  it("answers the Python APIs' 409 body, which is not retryable", () => {
    expect(JSON.parse(workspaceRequiredBody())).toStrictEqual({
      success: false, error: WORKSPACE_REQUIRED_MESSAGE, code: WORKSPACE_REQUIRED_CODE,
    });
    expect([WORKSPACE_REQUIRED_CODE, WORKSPACE_REQUIRED_MESSAGE]).toStrictEqual([
      'workspace_required', 'This deployment has moved into its default workspace: open a workspace first.']);
  });
});

describe('the move told to a reader that only says less (lambda/shared/deployment_freeze.py move_state)', () => {
  it('logs and counts nothing for a read that fails, and answers it unknown', async () => {
    const warn = vi.fn();
    const emit = vi.fn();
    const freeze = createDeploymentFreeze(clientAnswering(new Error('throttled')), 'voc-workspaces', () => 0, warn, emit);
    expect(await freeze.moveState()).toBeUndefined();
    expect([warn.mock.calls.length, emit.mock.calls.length]).toStrictEqual([0, 0]);
  });
});
