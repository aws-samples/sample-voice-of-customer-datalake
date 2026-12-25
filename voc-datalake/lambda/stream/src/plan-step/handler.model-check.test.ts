/**
 * The plan step's wiring of the model check: its verdicts are read through the handler's one document client and the
 * aggregates table, the same read (and cache) as the agent_worker pick's.
 */
import { afterEach, describe, expect, it, vi } from 'vitest';

const { mockCheckVerdicts, mockResolveModelOverride } = vi.hoisted(() => ({
  mockCheckVerdicts: vi.fn((_client: unknown, _table: string) => Promise.resolve(undefined)),
  mockResolveModelOverride: vi.fn((_client: unknown, _table: string) => Promise.resolve(undefined)),
}));

vi.mock('../bedrock/model-override.js', async (importOriginal) => ({
  ...(await importOriginal<typeof import('../bedrock/model-override.js')>()),
  checkVerdicts: mockCheckVerdicts,
  resolveModelOverride: mockResolveModelOverride,
}));

afterEach(() => vi.unstubAllEnvs());

describe("the plan step's model check read", () => {
  it('reads the verdicts through the client and table its agent_worker pick reads', async () => {
    vi.stubEnv('AGGREGATES_TABLE', 'voc-aggregates-x');
    vi.resetModules();
    const { deps } = await import('./handler.js');
    await deps.resolveModel();
    await deps.checkVerdicts();
    const [pickClient, pickTable] = mockResolveModelOverride.mock.calls[0] ?? [];
    expect([mockCheckVerdicts.mock.calls[0]?.[0] === pickClient, mockCheckVerdicts.mock.calls[0]?.[1], pickTable])
      .toStrictEqual([true, 'voc-aggregates-x', 'voc-aggregates-x']);
  });
});
