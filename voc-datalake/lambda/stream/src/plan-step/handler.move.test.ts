/**
 * The plan step's wiring of the move into default (the route split, slice D): once moved, a plan's agents steps send
 * the plan's own workspace, the move read from the step's freeze reader and passed to the transport on every call.
 */
import { describe, expect, it, vi } from 'vitest';

// The freeze reader's arguments in a plain holder: the handler builds it once, on import, and the tests' mock
// resets clear a mock's calls.
const { mockInvoke, mockMoveState, freezeArgs } = vi.hoisted(() => ({
  mockInvoke: vi.fn(() => Promise.resolve({ success: true })),
  mockMoveState: vi.fn<() => Promise<unknown>>(() => Promise.resolve(undefined)),
  freezeArgs: [] as unknown[][],
}));

vi.mock('../assistant/tools/internal-api.js', async (importOriginal) => ({
  ...(await importOriginal<typeof import('../assistant/tools/internal-api.js')>()),
  invokeDomainRoute: mockInvoke,
}));

vi.mock('../assistant/runtime/deployment-freeze.js', async (importOriginal) => ({
  ...(await importOriginal<typeof import('../assistant/runtime/deployment-freeze.js')>()),
  createDeploymentFreeze: (...args: unknown[]) => {
    freezeArgs.push(args);
    return { moveState: mockMoveState, refusalOf: () => Promise.resolve(undefined) };
  },
}));

describe("the plan step's agents calls after the move", () => {
  it('passes the transport the move: true only once the deployment is known to have moved', async () => {
    const { deps } = await import('./handler.js');
    const call = { fn: 'agents', method: 'POST', path: '/agents', resource: '/agents' } as const;
    const claims = { sub: 'approver-sub', 'voc:workspace': 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8' };
    mockMoveState.mockResolvedValueOnce({ moved: true, marked: 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8' });
    await deps.invoke(call, claims);
    mockMoveState.mockResolvedValueOnce({ moved: undefined, marked: undefined });
    await deps.invoke(call, claims);
    expect(mockInvoke.mock.calls.map((args: unknown[]) => args[4])).toStrictEqual([true, false]);
  });

  it("counts an unreadable freeze under the plan step's own service (voc-plan-step)", async () => {
    await import('./handler.js');
    expect(freezeArgs.map((args) => args[5])).toStrictEqual(['voc-plan-step']);
  });
});
