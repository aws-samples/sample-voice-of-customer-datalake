/**
 * What the stream's model check does not reach. agent_worker (the plan-step Lambda) reads the check's row with the
 * settings, but its pick is not walked or refused yet: `resolveModelOverride` answers its pick whatever the check reads.
 * And the chat's sub-calls (consult_personas, the persona round, the focus group) keep the model the turn settled on:
 * no walk of their own, so a model the check refuses is never asked by them while the run's walk moved off it.
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import type { DynamoDBDocumentClient } from '@aws-sdk/lib-dynamodb';

const OPUS55 = 'global.anthropic.claude-opus-5-5';

function table(rows: Record<string, Record<string, unknown>>): DynamoDBDocumentClient {
  const send = vi.fn((command: unknown) => {
    const key = Reflect.get(Reflect.get(command as object, 'input') as object, 'Key') as { pk: string };
    return Promise.resolve({ Item: rows[key.pk] });
  });
  return Object.assign(Object.create(null) as DynamoDBDocumentClient, { send });
}

let resolveModelOverride: typeof import('./model-override.js').resolveModelOverride;

beforeEach(async () => {
  vi.resetModules();
  vi.stubEnv('APP_VERSION', '7.623.0');
  ({ resolveModelOverride } = await import('./model-override.js'));
});

afterEach(() => vi.unstubAllEnvs());

describe('the model check\'s reach in the stream package', () => {
  it('answers agent_worker\'s pick whatever the check reads (its walk and refusal are not built yet)', async () => {
    const client = table({
      'SETTINGS#model': { surfaces: { agent_worker: OPUS55 } },
      'SETTINGS#model_check': { release: '7.623.0', models: { [OPUS55]: { status: 'no_access' } } },
    });
    expect(await resolveModelOverride(client, 'agg', 'agent_worker')).toBe(OPUS55);
  });

  it('keeps the chat\'s sub-calls on the turn\'s model, with no walk of their own', () => {
    const sources = import.meta.glob<string>(
      '../assistant/{tools/server/consult-personas,runtime/persona-round,runtime/focus-group}.ts',
      { eager: true, query: '?raw', import: 'default' });
    expect(Object.keys(sources)).toHaveLength(3);
    for (const [path, source] of Object.entries(sources)) {
      expect([path, /\b(?:fallbackChain|checkedChain|orderForAttempt|checkVerdicts)\b/.test(source)])
        .toStrictEqual([path, false]);
      expect([path, /ctx\.modelId/.test(source)]).toStrictEqual([path, true]);
    }
  });
});
