/**
 * The chat's and the plan step's model picks inside a workspace (8.00.00, every feature per workspace; LOCKSTEP with
 * lambda/shared/model_config.py `_workspace_picks` and shared/model_picks.py `deployment_floor`): a run in a workspace
 * reads that workspace's picks, `WS#{ws}#SETTINGS#model`, over the deployment's default (its pick for all surfaces,
 * else the pin made at deploy), never another workspace's picks nor the deployment's per-surface picks; a run that
 * names no workspace, or a malformed id, reads the deployment's rows as before. Each scope is cached on its own.
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import type { DynamoDBDocumentClient } from '@aws-sdk/lib-dynamodb';

const WS_A = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8';
const WS_B = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9';
const OPUS55 = 'global.anthropic.claude-opus-5-5';
const SONNET55 = 'global.anthropic.claude-sonnet-5-5';
const SONNET46 = 'global.anthropic.claude-sonnet-4-6';
const HAIKU55 = 'global.anthropic.claude-haiku-5-5';
const HAIKU45 = 'global.anthropic.claude-haiku-4-5-20251001-v1:0';

interface DocClientLike {
  send: ReturnType<typeof vi.fn>;
}

function isDocClient(client: DocClientLike): client is DocClientLike & DynamoDBDocumentClient {
  return typeof client.send === 'function';
}

/** The partition key a GetCommand reads. */
function pkOf(command: unknown): unknown {
  const input: unknown = Reflect.get(Object(command), 'input');
  return Reflect.get(Object(Reflect.get(Object(input), 'Key')), 'pk');
}

/** A table holding `rows` by partition key (each `config` row; any other partition absent); `failing` partitions
 *  reject their read (a throttled read). */
function table(rows: Readonly<Record<string, Record<string, unknown>>>, failing: readonly string[] = [])
  : DynamoDBDocumentClient & DocClientLike {
  const send = vi.fn((command: unknown) => {
    const pk = pkOf(command);
    if (typeof pk === 'string' && failing.includes(pk)) return Promise.reject(new Error('Throttled'));
    return Promise.resolve({ Item: typeof pk === 'string' ? rows[pk] : undefined });
  });
  const double: DocClientLike = { send };
  if (!isDocClient(double)) throw new Error('test double is not send-able');
  return double;
}

const DEPLOYMENT_ROWS = {
  'SETTINGS#model': { surfaces: { chat: HAIKU45, agent_worker: HAIKU45 }, model_id: SONNET46 },
  'SETTINGS#model_default': { model_id: OPUS55 },
};

// A fresh module per test is a fresh container: no cached settings leak between cases.
let override: typeof import('./model-override.js');

beforeEach(async () => {
  vi.resetModules();
  override = await import('./model-override.js');
});

afterEach(() => vi.restoreAllMocks());

describe('the model picks in a workspace', () => {
  it("reads the workspace's picks, then the deployment's picks and pin for its floor, then the model check", async () => {
    const client = table(DEPLOYMENT_ROWS);
    await override.resolveModelOverride(client, 'agg', 'chat', WS_A);
    expect(client.send.mock.calls.map(([command]) => Reflect.get(Object(command), 'input'))).toStrictEqual([
      { TableName: 'agg', Key: { pk: `WS#${WS_A}#SETTINGS#model`, sk: 'config' } },
      { TableName: 'agg', Key: { pk: 'SETTINGS#model', sk: 'config' } },
      { TableName: 'agg', Key: { pk: 'SETTINGS#model_default', sk: 'config' } },
      { TableName: 'agg', Key: { pk: 'SETTINGS#model_check', sk: 'current' } },
    ]);
  });

  it("runs the workspace's per-surface pick, then its pick for all surfaces", async () => {
    const client = table({ ...DEPLOYMENT_ROWS, [`WS#${WS_A}#SETTINGS#model`]: { surfaces: { chat: SONNET55 }, model_id: HAIKU55 } });
    expect([await override.resolveModelOverride(client, 'agg', 'chat', WS_A),
      await override.resolveModelOverride(client, 'agg', 'agent_worker', WS_A)]).toStrictEqual([SONNET55, HAIKU55]);
  });

  it("never runs the deployment's per-surface picks: its floor is the deployment's pick for all surfaces", async () => {
    const client = table(DEPLOYMENT_ROWS);
    expect([await override.resolveModelOverride(client, 'agg', 'chat', WS_A),
      await override.resolveModelOverride(client, 'agg', 'chat')]).toStrictEqual([SONNET46, HAIKU45]);
  });

  it('falls to the pin made at deploy when the deployment picked nothing for all surfaces', async () => {
    const client = table({ 'SETTINGS#model': { surfaces: { chat: HAIKU45 } }, 'SETTINGS#model_default': { model_id: OPUS55 } });
    expect(await override.resolveModelOverride(client, 'agg', 'chat', WS_A)).toBe(OPUS55);
  });

  it('keeps each workspace to its own picks, and the deployment to its own', async () => {
    const client = table({
      ...DEPLOYMENT_ROWS,
      [`WS#${WS_A}#SETTINGS#model`]: { surfaces: { chat: SONNET55 } },
      [`WS#${WS_B}#SETTINGS#model`]: { surfaces: { chat: HAIKU55 } },
    });
    expect([await override.resolveModelOverride(client, 'agg', 'chat', WS_A),
      await override.resolveModelOverride(client, 'agg', 'chat', WS_B),
      await override.resolveModelOverride(client, 'agg', 'chat')]).toStrictEqual([SONNET55, HAIKU55, HAIKU45]);
  });

  it('caches each scope on its own: a second run in each reads nothing more', async () => {
    vi.spyOn(Date, 'now').mockReturnValue(1_000_000);
    const client = table(DEPLOYMENT_ROWS);
    for (const scope of [WS_A, WS_B, undefined, WS_A, WS_B, undefined]) {
      await override.resolveModelOverride(client, 'agg', 'chat', scope);
    }
    // a workspace's fill reads 4 rows, the deployment's 3
    expect(client.send).toHaveBeenCalledTimes(4 + 4 + 3);
  });

  it("reads the deployment's rows for a malformed or blank workspace id", async () => {
    const client = table(DEPLOYMENT_ROWS);
    expect([await override.resolveModelOverride(client, 'agg', 'chat', 'ws_nope'),
      await override.resolveModelOverride(client, 'agg', 'chat', '  ')]).toStrictEqual([HAIKU45, HAIKU45]);
    expect(client.send.mock.calls.map(([command]) => pkOf(command)))
      .toStrictEqual(['SETTINGS#model', 'SETTINGS#model_default', 'SETTINGS#model_check']);
  });

  it("keeps the workspace's picks when a floor read fails, and retries after the short window", async () => {
    vi.spyOn(console, 'warn').mockImplementation(() => undefined);
    const now = vi.spyOn(Date, 'now').mockReturnValue(1_000_000);
    const client = table({ ...DEPLOYMENT_ROWS, [`WS#${WS_A}#SETTINGS#model`]: { surfaces: { chat: SONNET55 } } },
      ['SETTINGS#model_default']);
    expect(await override.resolveModelOverride(client, 'agg', 'chat', WS_A)).toBe(SONNET55);
    now.mockReturnValue(1_010_000);
    await override.resolveModelOverride(client, 'agg', 'chat', WS_A);
    // two fills of 4 rows: the failed read kept the slot only for the 10-second error window
    expect(client.send).toHaveBeenCalledTimes(8);
  });

  it("reads the model check's verdicts on the workspace's cache", async () => {
    const client = table(DEPLOYMENT_ROWS);
    await override.checkVerdicts(client, 'agg', WS_A);
    await override.resolveModelOverride(client, 'agg', 'chat', WS_A);
    expect(client.send).toHaveBeenCalledTimes(4);
  });
});

describe('deploymentFloor (shared/model_picks.py deployment_floor)', () => {
  it("is the deployment's pick for all surfaces, else the pin, each only while allowlisted", () => {
    expect([override.deploymentFloor({ model_id: SONNET46 }, OPUS55), override.deploymentFloor({}, OPUS55),
      override.deploymentFloor({ model_id: 'evil-model' }, OPUS55), override.deploymentFloor({ model_id: 'evil-model' }, 'other'),
      override.deploymentFloor({}, undefined)]).toStrictEqual([SONNET46, OPUS55, OPUS55, undefined, undefined]);
  });
});
