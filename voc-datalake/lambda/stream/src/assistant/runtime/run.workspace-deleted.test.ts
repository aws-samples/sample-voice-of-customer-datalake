/**
 * A chat run whose workspace is deleted while it runs (7.615.00): the workspace's status is read again, fresh, before
 * each tool round, and a workspace no longer `active` ends the run with the one 404 before that round reads anything.
 * A member's run and an entered platform admin's alike; a failed read ends it with its own error, reading nothing; a
 * run outside any workspace reads no status.
 */
import { EventType } from '@ag-ui/core';
import { describe, expect, it } from 'vitest';
import type { SessionStore } from '../session/store.js';
import { WORKSPACE_NOT_FOUND, type WorkspaceMembership } from '../session/workspace-member.js';
import { parseLambdaEvent } from './event.js';
import { runAssistant, type RuntimeDeps } from './run.js';
import { fakeServerTool, fakeToolset, lambdaEvent, recordingEmitter, runBody } from './__fixtures__/fakes.js';
import { harness, silenceConsole } from './__fixtures__/harness.js';

silenceConsole();

const WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8';
const ADMIN = { sub: 'user-sub-1', 'cognito:groups': '[platform-admins, users]' };
const store: SessionStore = {
  load: () => Promise.resolve(null), cancelRequested: () => Promise.resolve(false),
  put: () => Promise.resolve('written'),
};
const ROUND = (id: string) => ({ toolUses: [{ id, name: 'search_feedback', input: { query: 'late' } }] });

interface Outcome { reads: number; statusReads: number; error: unknown; finished: boolean }
interface Options { members?: string[]; claims?: Record<string, string>; ws?: string; failFrom?: number }

/** A run of two tool rounds whose workspace reads `active` for its first `liveReads` status reads, then not; with
 *  `failFrom`, that read and every later one fails instead. */
async function runDeletedAfter(liveReads: number, options: Options = {}): Promise<Outcome> {
  const counts = { reads: 0, statusReads: 0 };
  const isActive = () => {
    counts.statusReads += 1;
    if (options.failFrom !== undefined && counts.statusReads >= options.failFrom) {
      return Promise.reject(new Error('ProvisionedThroughputExceeded'));
    }
    return Promise.resolve(counts.statusReads <= liveReads);
  };
  const members = options.members ?? ['user-sub-1'];
  const membership: WorkspaceMembership = {
    isMember: async (ws, sub) => ws === WS && members.includes(sub) && await isActive(),
    isActive: async (ws) => ws === WS && await isActive(),
  };
  const tool = fakeServerTool('search_feedback', () => {
    counts.reads += 1;
    return Promise.resolve({ content: 'none' });
  });
  const h = harness([ROUND('t1'), ROUND('t2'), { text: 'done' }], fakeToolset([tool]));
  const event = lambdaEvent(runBody(), options.claims);
  const ws = options.ws ?? WS;
  if (ws !== '') event.headers = { ...(event.headers as Record<string, string>), 'X-Workspace-Id': ws };
  const deps: RuntimeDeps = { ...h.deps, sessions: { store, nowMs: () => 0, membership } };
  const { emitter, events } = recordingEmitter();
  const { persisted } = await runAssistant(parseLambdaEvent(event), emitter, deps);
  await persisted;
  const error = events.find((e) => e.type === EventType.RUN_ERROR);
  return { ...counts, error: error === undefined ? undefined : (error as { message?: unknown }).message,
    finished: events.some((e) => e.type === EventType.RUN_FINISHED) };
}

const GONE = { error: WORKSPACE_NOT_FOUND, finished: false };

describe('a chat run whose workspace is deleted while it runs', () => {
  it('ends with the one 404 before its next tool round reads anything', async () => {
    // Read 1: the start's membership check; read 2: before round 1; read 3, before round 2: deleting.
    expect(await runDeletedAfter(2)).toStrictEqual({ reads: 1, statusReads: 3, ...GONE });
  });

  it('ends so for an entered platform admin who is not a member too', async () => {
    expect(await runDeletedAfter(2, { members: [], claims: ADMIN }))
      .toStrictEqual({ reads: 1, statusReads: 3, ...GONE });
  });

  it('reads nothing when the workspace is deleted between the start and the first round', async () => {
    expect(await runDeletedAfter(1)).toStrictEqual({ reads: 0, statusReads: 2, ...GONE });
  });

  it('ends with its own error, reading nothing more, when the status read fails', async () => {
    const outcome = await runDeletedAfter(99, { failFrom: 3 });
    expect([outcome.reads, outcome.statusReads, outcome.finished]).toStrictEqual([1, 3, false]);
    expect(outcome.error).not.toBe(WORKSPACE_NOT_FOUND);
    expect(outcome.error).toBeDefined();
  });

  it('reads the status once per tool round while the workspace stays active', async () => {
    expect(await runDeletedAfter(99)).toStrictEqual({ reads: 2, statusReads: 3, error: undefined, finished: true });
  });

  it('reads no status outside a workspace', async () => {
    expect(await runDeletedAfter(0, { ws: '' }))
      .toStrictEqual({ reads: 2, statusReads: 0, error: undefined, finished: true });
  });
});
