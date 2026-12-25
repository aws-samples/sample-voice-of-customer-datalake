/**
 * The model check's row, read by the stream Lambda with its model settings: `checkVerdicts` answers the row's
 * verdicts on the settings' cache, as model_config.py reads them: no row or another release's row is no check yet;
 * a failed read keeps the verdicts this container last read; a container that has read none yet runs every model;
 * `MODEL_CHECK_ENFORCE=false` reads none.
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import type { DynamoDBDocumentClient } from '@aws-sdk/lib-dynamodb';

const HAIKU55 = 'global.anthropic.claude-haiku-5-5';
const SONNET55 = 'global.anthropic.claude-sonnet-5-5';

type Reply = { Item?: Record<string, unknown> } | Error;

/** A table answering each read by its key's pk: the check's row as `check` says (an Error rejects that read). */
function table(check: () => Reply): DynamoDBDocumentClient & { send: ReturnType<typeof vi.fn> } {
  const send = vi.fn((command: unknown) => {
    const key = Reflect.get(Reflect.get(command as object, 'input') as object, 'Key') as { pk: string };
    if (key.pk !== 'SETTINGS#model_check') return Promise.resolve({});
    const reply = check();
    return reply instanceof Error ? Promise.reject(reply) : Promise.resolve(reply);
  });
  return Object.assign(Object.create(null) as DynamoDBDocumentClient, { send });
}

const row = (release: string, models: Record<string, string>) => ({
  Item: { release, models: Object.fromEntries(Object.entries(models).map(([id, status]) => [id, { status }])) },
});

let checkVerdicts: typeof import('./model-override.js').checkVerdicts;
let now = 1_000_000;

beforeEach(async () => {
  vi.resetModules();
  vi.stubEnv('APP_VERSION', '7.623.0');
  vi.spyOn(Date, 'now').mockImplementation(() => now);
  vi.spyOn(console, 'warn').mockImplementation(() => undefined);
  ({ checkVerdicts } = await import('./model-override.js'));
});

afterEach(() => {
  vi.unstubAllEnvs();
  vi.restoreAllMocks();
});

describe('checkVerdicts', () => {
  it('reads this release\'s row as its verdicts, a lasting failure not usable', async () => {
    const verdicts = await checkVerdicts(table(() => row('7.623.0', { [HAIKU55]: 'no_access', [SONNET55]: 'available' })),
      'agg');
    expect(verdicts).toStrictEqual({ [HAIKU55]: false, [SONNET55]: true });
  });

  it('reads no row, and another release\'s row, as no check yet (every model usable)', async () => {
    expect(await checkVerdicts(table(() => ({})), 'agg')).toBeUndefined();
    vi.resetModules();
    ({ checkVerdicts } = await import('./model-override.js'));
    expect(await checkVerdicts(table(() => row('7.622.0', { [HAIKU55]: 'no_access' })), 'agg')).toBeUndefined();
  });

  it('keeps the verdicts it last read when a later read fails', async () => {
    let reply: Reply = row('7.623.0', { [HAIKU55]: 'no_access' });
    const client = table(() => reply);
    await checkVerdicts(client, 'agg');
    reply = new Error('Throttled');
    now += 60_001;
    expect(await checkVerdicts(client, 'agg')).toStrictEqual({ [HAIKU55]: false });
  });

  it('says only the check\'s own words when only its read fails, and tries it again after the short window',
    async () => {
      const warn = vi.mocked(console.warn);
      const client = table(() => new Error('Throttled'));
      await checkVerdicts(client, 'agg');
      now += 10_001;
      await checkVerdicts(client, 'agg');
      expect([warn.mock.calls, client.send.mock.calls.length]).toStrictEqual([[
        ['Model check read failed; keeping the verdicts last read:', new Error('Throttled')],
        ['Model check read failed; keeping the verdicts last read:', new Error('Throttled')],
      ], 6]);
    });

  it('runs every model in a container whose first read fails, until a read works', async () => {
    let reply: Reply = new Error('AccessDenied');
    const client = table(() => reply);
    expect(await checkVerdicts(client, 'agg')).toBeUndefined();
    reply = row('7.623.0', { [HAIKU55]: 'no_quota' });
    now += 10_001;
    expect(await checkVerdicts(client, 'agg')).toStrictEqual({ [HAIKU55]: false });
  });

  it('reads no check, and sends no read of its row, with MODEL_CHECK_ENFORCE=false', async () => {
    vi.stubEnv('MODEL_CHECK_ENFORCE', 'false');
    const client = table(() => row('7.623.0', { [HAIKU55]: 'no_access' }));
    expect(await checkVerdicts(client, 'agg')).toBeUndefined();
    const keys = client.send.mock.calls.map(([command]) =>
      (Reflect.get(Reflect.get(command as object, 'input') as object, 'Key') as { pk: string }).pk);
    expect(keys).toStrictEqual(['SETTINGS#model', 'SETTINGS#model_default']);
  });

  it('reads the row once per cache window, with the settings', async () => {
    const client = table(() => row('7.623.0', {}));
    await checkVerdicts(client, 'agg');
    await checkVerdicts(client, 'agg');
    expect(client.send).toHaveBeenCalledTimes(3);
  });

  it('answers no check, and reads nothing, with no table', async () => {
    const client = table(() => row('7.623.0', { [HAIKU55]: 'no_access' }));
    expect(await checkVerdicts(client, '')).toBeUndefined();
    expect(client.send).not.toHaveBeenCalled();
  });
});
