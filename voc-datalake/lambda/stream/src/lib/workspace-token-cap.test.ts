import { describe, expect, it, vi } from 'vitest';
import { z } from 'zod';

import { toRunError } from '../assistant/runtime/errors.js';
import { WORKSPACE_TOKEN_CAP_CODE } from '../assistant/contract.js';
import {
  CAP_ENV, TABLE_ENV, WORKSPACE_TOKEN_CAP_MESSAGE, WorkspaceTokenCapError, capSettings, countTokens, dayKey,
  refuseOverCap, tokensOf, type TokenCapStore,
} from './workspace-token-cap.js';
import { DEPLOYMENT, UNATTRIBUTED } from './usage-meter.js';

const WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8';
const NOW = new Date('2026-12-24T23:59:30.000Z');
const ENV = { [CAP_ENV]: '2000', [TABLE_ENV]: 'voc-aggregates' };
const KEY = { pk: `WS#${WS}#TOKENS`, sk: '2026-12-24' };

function store(tokens?: number) {
  const get = vi.fn<TokenCapStore['get']>(() => Promise.resolve(tokens === undefined ? undefined : { tokens }));
  const add = vi.fn<TokenCapStore['add']>(() => Promise.resolve());
  return { get, add, store: { get, add } };
}

describe('the daily token cap per workspace (G34, LOCKSTEP with lambda/shared/workspace_token_cap.py)', () => {
  it('is off without its env or with a value that is no positive whole number', () => {
    expect([capSettings({}), capSettings({ [CAP_ENV]: '0', [TABLE_ENV]: 't' }), capSettings({ [CAP_ENV]: '1e6', [TABLE_ENV]: 't' }),
      capSettings({ [CAP_ENV]: '2000' }), capSettings(ENV)])
      .toStrictEqual([undefined, undefined, undefined, undefined, { dailyTokens: 2000, table: 'voc-aggregates' }]);
  });

  it('reads the workspace\'s row of the UTC day, the one the Python side writes', () => {
    expect(dayKey(WS, NOW)).toStrictEqual(KEY);
  });

  it('lets a workspace under its cap call, reading its day once', async () => {
    const run = store(1999);
    await expect(refuseOverCap(WS, { env: ENV, store: run.store, now: NOW, log: vi.fn() })).resolves.toBeUndefined();
    expect(run.get).toHaveBeenCalledExactlyOnceWith('voc-aggregates', KEY);
  });

  it('refuses a workspace at its cap with a 429 in the cap\'s words, which the run reports under its own code', async () => {
    const run = store(2000);
    const log = vi.fn<(line: string) => void>();
    const refused = refuseOverCap(WS, { env: ENV, store: run.store, now: NOW, log });
    await expect(refused).rejects.toThrow(new WorkspaceTokenCapError());
    expect(new WorkspaceTokenCapError().statusCode).toBe(429);
    expect(toRunError(new WorkspaceTokenCapError())).toStrictEqual({ message: WORKSPACE_TOKEN_CAP_MESSAGE, code: WORKSPACE_TOKEN_CAP_CODE });
    expect(JSON.parse(log.mock.calls[0]?.[0] ?? '{}')).toStrictEqual(
      { message: 'workspace_token_cap_reached', workspace_id: WS, tokens: 2000, cap: 2000 });
  });

  it('never reads, counts or refuses the deployment\'s own or an unattributed call, nor anything with the cap off', async () => {
    const run = store(1_000_000);
    for (const attribution of [DEPLOYMENT, UNATTRIBUTED]) {
      await refuseOverCap(attribution, { env: ENV, store: run.store, now: NOW });
      await countTokens(attribution, { inputTokens: 5 }, { env: ENV, store: run.store, now: NOW });
    }
    await refuseOverCap(WS, { env: {}, store: run.store, now: NOW });
    await countTokens(WS, { inputTokens: 5 }, { env: {}, store: run.store, now: NOW });
    expect([run.get.mock.calls.length, run.add.mock.calls.length]).toStrictEqual([0, 0]);
  });

  it('adds every token a call processed to the day, kept three days', async () => {
    const run = store();
    await countTokens(WS, { inputTokens: 100, outputTokens: 20, cacheReadInputTokens: 7, cacheWriteInputTokens: 3 },
      { env: ENV, store: run.store, now: NOW });
    expect(run.add).toHaveBeenCalledExactlyOnceWith('voc-aggregates', KEY, 130, Math.floor(NOW.getTime() / 1000) + 3 * 86_400);
    expect(tokensOf({ inputTokens: Number.NaN, outputTokens: -4 })).toBe(0);
  });

  it('never fails a call when the row cannot be read or written, logging the error\'s name only', async () => {
    const log = vi.fn<(line: string) => void>();
    const broken: TokenCapStore = {
      get: () => Promise.reject(Object.assign(new Error('secret detail'), { name: 'AccessDeniedException' })),
      add: () => Promise.reject(new Error('secret detail')),
    };
    await expect(refuseOverCap(WS, { env: ENV, store: broken, now: NOW, log })).resolves.toBeUndefined();
    await expect(countTokens(WS, { inputTokens: 1 }, { env: ENV, store: broken, now: NOW, log })).resolves.toBeUndefined();
    const lines = log.mock.calls.map(([line]) => line);
    const stepOf = (line: string): string => z.object({ step: z.string() }).parse(JSON.parse(line)).step;
    expect(lines.map(stepOf)).toStrictEqual(['read', 'write']);
    expect(lines.join('')).not.toContain('secret detail');
  });
});
