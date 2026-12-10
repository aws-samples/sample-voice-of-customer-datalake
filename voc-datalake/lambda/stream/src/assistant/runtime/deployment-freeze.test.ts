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
  GUARD_READ_ATTRIBUTES, MARK_KEY, MARK_READ_ATTRIBUTES, freezeUnreadableMetricLine,
} from './deployment-freeze.js';

function clientAnswering(...answers: (Record<string, unknown> | Error)[]) {
  const send = vi.fn((_command: GetCommand) => {
    const next = answers.shift() ?? {};
    return next instanceof Error ? Promise.reject(next) : Promise.resolve(next);
  });
  return { send };
}

const FROZEN = { Item: { pk: 'MIGRATION#freeze', sk: 'freeze' } };
const MARKED = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8';
const OTHER = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9';
const MARK = { Item: { pk: 'MIGRATION#mark', sk: 'mark', migrated_to: MARKED } };
const NO_MARK = {};
/** A mark read that fails (an error, or a row naming no workspace) and the error name its log line says. */
const MARK_FAILURES: [string, Record<string, unknown> | Error, string][] = [
  ['a failed read', Object.assign(new Error('secret detail'), { name: 'AccessDeniedException' }), 'AccessDeniedException'],
  ['a mark naming no workspace', { Item: { pk: 'MIGRATION#mark', sk: 'mark' } }, 'UnreadableAnswer'],
];
/** The workspace the `default` slug's guard names, and its row. */
const GUARDED = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7DA';
const GUARD = { Item: { pk: 'SLUG#default', sk: 'META', workspace_id: GUARDED } };

describe('createDeploymentFreeze', () => {
  it('reads the freeze row, its keys only, strongly consistent', async () => {
    const client = clientAnswering(FROZEN, NO_MARK, GUARD);
    const freeze = createDeploymentFreeze(client, 'voc-workspaces', () => 0, vi.fn());

    expect(await freeze.refusesRunIn(undefined)).toBe(true);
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
    expect(await freeze.refusesRunIn(undefined)).toBe(false);
  });

  it('reads at most once in 30 seconds, and sees a freeze set inside the window once it ends', async () => {
    const clock = { now: 1_000 };
    const client = clientAnswering({}, FROZEN, NO_MARK, GUARD);
    const freeze = createDeploymentFreeze(client, 'voc-workspaces', () => clock.now, vi.fn());
    const answers: boolean[] = [];

    answers.push(await freeze.refusesRunIn(undefined));
    clock.now += FREEZE_CACHE_MS - 1;
    answers.push(await freeze.refusesRunIn(undefined));
    const readsInTheWindow = client.send.mock.calls.length;
    clock.now += 1;
    answers.push(await freeze.refusesRunIn(undefined));

    expect(answers).toStrictEqual([false, false, true]);
    expect([readsInTheWindow, client.send.mock.calls.length, FREEZE_CACHE_MS]).toStrictEqual([1, 4, 30_000]);
  });

  it('reads once for two calls at the same instant (the window includes its own start)', async () => {
    const client = clientAnswering({}, FROZEN);
    const freeze = createDeploymentFreeze(client, 'voc-workspaces', () => 1_000, vi.fn());

    const answers = [await freeze.refusesRunIn(undefined), await freeze.refusesRunIn(undefined)];
    expect([answers, client.send.mock.calls.length]).toStrictEqual([[false, false], 1]);
  });

  it('reads the row again when the wall clock goes back (as lambda/shared/deployment_freeze.py does)', async () => {
    const clock = { now: 1_000 };
    const client = clientAnswering({}, FROZEN, NO_MARK, GUARD);
    const freeze = createDeploymentFreeze(client, 'voc-workspaces', () => clock.now, vi.fn());

    const first = await freeze.refusesRunIn(undefined);
    clock.now -= 1;
    expect([first, await freeze.refusesRunIn(undefined), client.send.mock.calls.length]).toStrictEqual([false, true, 4]);
  });

  it('fails closed on a failed read, logs its name only, and reads again next time', async () => {
    const warn = vi.fn();
    const client = clientAnswering(
      Object.assign(new Error('secret detail'), { name: 'ProvisionedThroughputExceeded' }), {});
    const freeze = createDeploymentFreeze(client, 'voc-workspaces', () => 0, warn, vi.fn());

    const answers = [await freeze.refusesRunIn(undefined), await freeze.refusesRunIn(undefined)];
    expect(answers).toStrictEqual([true, false]);
    expect(warn).toHaveBeenCalledExactlyOnceWith(
      "The migration's freeze could not be read (ProvisionedThroughputExceeded): the run is refused");
    expect(client.send).toHaveBeenCalledTimes(2);
  });

  it('fails closed on a failed freeze read for a run in a workspace too (it cannot tell the mark)', async () => {
    const client = clientAnswering(new Error('throttled'));
    const freeze = createDeploymentFreeze(client, 'voc-workspaces', () => 0, vi.fn());
    expect([await freeze.refusesRunIn(MARKED), client.send.mock.calls.length]).toStrictEqual([true, 1]);
  });

  it.each([
    ['an Item that is no map', { Item: 'frozen' }],
    ['no answer object', null],
  ])('fails closed on a response it cannot read (%s), and keeps nothing', async (_label, answer) => {
    const warn = vi.fn();
    const send = vi.fn((_command: GetCommand) => Promise.resolve(answer));
    const freeze = createDeploymentFreeze({ send }, 'voc-workspaces', () => 0, warn);

    expect([await freeze.refusesRunIn(undefined), await freeze.refusesRunIn(undefined), send.mock.calls.length])
      .toStrictEqual([true, true, 2]);
    expect(warn).toHaveBeenCalledWith(
      "The migration's freeze could not be read (UnreadableAnswer): the run is refused");
  });

  it('fails closed without a workspaces table, reading nothing', async () => {
    const warn = vi.fn();
    const client = clientAnswering();
    const freeze = createDeploymentFreeze(client, '', () => 0, warn);

    expect([await freeze.refusesRunIn(undefined), await freeze.refusesRunIn(MARKED)]).toStrictEqual([true, true]);
    expect(client.send).not.toHaveBeenCalled();
    expect(warn).toHaveBeenCalledWith(
      "The migration's freeze cannot be read (WORKSPACES_TABLE is not configured): the run is refused");
  });
});

describe("the cut-over's mark (docs/multi-workspace.md, \"The cut-over mark\", step 4)", () => {
  it('reads the mark right after the freeze, its three attributes only, strongly consistent', async () => {
    const client = clientAnswering(FROZEN, MARK, GUARD);
    const freeze = createDeploymentFreeze(client, 'voc-workspaces', () => 0, vi.fn());

    expect(await freeze.refusesRunIn(MARKED)).toBe(true);
    const [command] = client.send.mock.calls[1] ?? [];
    expect(command?.input).toStrictEqual({
      TableName: 'voc-workspaces', Key: { pk: 'MIGRATION#mark', sk: 'mark' }, ConsistentRead: true,
      ProjectionExpression: '#a0, #a1, #a2', ExpressionAttributeNames: { '#a0': 'pk', '#a1': 'sk', '#a2': 'migrated_to' },
    });
    expect([MARK_KEY, MARK_READ_ATTRIBUTES]).toStrictEqual([{ pk: 'MIGRATION#mark', sk: 'mark' }, ['pk', 'sk', 'migrated_to']]);
  });

  it('refuses a run in the marked workspace and the deployment, and lets another workspace go on', async () => {
    const client = clientAnswering(FROZEN, MARK, GUARD);
    const freeze = createDeploymentFreeze(client, 'voc-workspaces', () => 0, vi.fn());

    const answers = [await freeze.refusesRunIn(MARKED), await freeze.refusesRunIn(OTHER),
      await freeze.refusesRunIn(undefined)];
    expect([answers, client.send.mock.calls.length]).toStrictEqual([[true, false, true], 3]);
  });

  it("lets every workspace but the guard's go on while frozen with no mark", async () => {
    const freeze = createDeploymentFreeze(clientAnswering(FROZEN, NO_MARK, GUARD), 'voc-workspaces', () => 0, vi.fn());
    expect([await freeze.refusesRunIn(MARKED), await freeze.refusesRunIn(GUARDED)]).toStrictEqual([false, true]);
  });

  it('never reads the mark without the freeze, and refuses nothing (the freeze half only, 2026-12-10)', async () => {
    const client = clientAnswering({}, MARK);
    const freeze = createDeploymentFreeze(client, 'voc-workspaces', () => 0, vi.fn());

    expect([await freeze.refusesRunIn(MARKED), await freeze.refusesRunIn(undefined), client.send.mock.calls.length])
      .toStrictEqual([false, false, 1]);
  });

  it('keeps the freeze and the mark together for 30 seconds, then reads both again', async () => {
    const clock = { now: 1_000 };
    const client = clientAnswering(FROZEN, MARK, GUARD, FROZEN, NO_MARK, GUARD);
    const freeze = createDeploymentFreeze(client, 'voc-workspaces', () => clock.now, vi.fn());

    const inWindow = [await freeze.refusesRunIn(MARKED)];
    clock.now += FREEZE_CACHE_MS - 1;
    inWindow.push(await freeze.refusesRunIn(MARKED));
    const reads = client.send.mock.calls.length;
    clock.now += 1;
    expect([inWindow, reads, await freeze.refusesRunIn(MARKED), client.send.mock.calls.length])
      .toStrictEqual([[true, true], 3, false, 6]);
  });

  it.each([
    ...MARK_FAILURES,
    ['a blank workspace', { Item: { pk: 'MIGRATION#mark', sk: 'mark', migrated_to: ' ' } }, 'UnreadableAnswer'],
    // Not a well-formed workspace id (lib/workspace-id.ts WORKSPACE_ID): it would never equal a header, so fail open.
    ['the slug', { Item: { pk: 'MIGRATION#mark', sk: 'mark', migrated_to: 'default' } }, 'UnreadableAnswer'],
    ['a lowercased id', { Item: { pk: 'MIGRATION#mark', sk: 'mark', migrated_to: MARKED.toLowerCase() } }, 'UnreadableAnswer'],
    ['a typo', { Item: { pk: 'MIGRATION#mark', sk: 'mark', migrated_to: MARKED.slice(0, -1) } }, 'UnreadableAnswer'],
    ['a padded id', { Item: { pk: 'MIGRATION#mark', sk: 'mark', migrated_to: ` ${MARKED} ` } }, 'UnreadableAnswer'],
    ['an answer it cannot read', { Item: 'marked' }, 'UnreadableAnswer'],
  ])('fails closed on %s while frozen: a run in any workspace is refused, and nothing is kept', async (_label, answer, name) => {
    const warn = vi.fn();
    const client = clientAnswering(FROZEN, answer, FROZEN, NO_MARK, GUARD);
    const freeze = createDeploymentFreeze(client, 'voc-workspaces', () => 0, warn);

    expect([await freeze.refusesRunIn(OTHER), await freeze.refusesRunIn(OTHER), client.send.mock.calls.length])
      .toStrictEqual([true, false, 5]);
    expect(warn).toHaveBeenCalledExactlyOnceWith(`The cut-over's mark could not be read (${name}): the run is refused`);
  });
});

describe("the default slug's guard, read with the freeze (the 30 seconds after the mark)", () => {
  it('reads the guard third, its three attributes only, strongly consistent', async () => {
    const client = clientAnswering(FROZEN, NO_MARK, GUARD);
    const freeze = createDeploymentFreeze(client, 'voc-workspaces', () => 0, vi.fn());

    expect(await freeze.refusesRunIn(GUARDED)).toBe(true);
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
    expect([await freeze.refusesRunIn(GUARDED), await freeze.refusesRunIn(OTHER)]).toStrictEqual([true, false]);
  });

  it('never reads the guard without the freeze', async () => {
    const client = clientAnswering({}, GUARD);
    const freeze = createDeploymentFreeze(client, 'voc-workspaces', () => 0, vi.fn());
    expect([await freeze.refusesRunIn(GUARDED), client.send.mock.calls.length]).toStrictEqual([false, 1]);
  });

  it.each([
    ['no guard row', {}, 'UnreadableAnswer'],
    ['a guard naming no workspace', { Item: { pk: 'SLUG#default', sk: 'META' } }, 'UnreadableAnswer'],
    ['a guard naming the slug', { Item: { pk: 'SLUG#default', sk: 'META', workspace_id: 'default' } }, 'UnreadableAnswer'],
    ['a failed read', Object.assign(new Error('secret detail'), { name: 'AccessDeniedException' }), 'AccessDeniedException'],
  ])('fails closed on %s while frozen: a run in any workspace is refused, and nothing is kept', async (_label, guard, name) => {
    const warn = vi.fn();
    const client = clientAnswering(FROZEN, NO_MARK, guard, FROZEN, NO_MARK, GUARD);
    const freeze = createDeploymentFreeze(client, 'voc-workspaces', () => 0, warn);

    expect([await freeze.refusesRunIn(OTHER), await freeze.refusesRunIn(OTHER), client.send.mock.calls.length])
      .toStrictEqual([true, false, 6]);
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
    await freeze.refusesRunIn(OTHER);
    expect(emit).toHaveBeenCalledExactlyOnceWith(freezeUnreadableMetricLine(5));
  });

  it('emits none on a read that succeeds, frozen or not', async () => {
    const emit = vi.fn();
    const freeze = createDeploymentFreeze(clientAnswering({}, NO_MARK), 'voc-workspaces', () => 0, vi.fn(), emit);
    await freeze.refusesRunIn(undefined);
    const frozen = createDeploymentFreeze(clientAnswering(FROZEN, MARK, GUARD), 'voc-workspaces', () => 0, vi.fn(), emit);
    await frozen.refusesRunIn(OTHER);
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
