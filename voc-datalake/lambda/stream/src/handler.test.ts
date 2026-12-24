/**
 * Handler wiring: the Lambda entry streams an AG-UI run through the real
 * runtime, resolves the `chat` surface model, and always closes the stream.
 */
import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { DynamoDBClient } from '@aws-sdk/client-dynamodb';
import { PutCommand } from '@aws-sdk/lib-dynamodb';

const {
  mockConverseStream, mockResolveModelOverride, mockCheckVerdicts, mockIsWebSearchConfigured, mockStartHeartbeat,
  mockStopHeartbeat, mockDocFrom,
  docSend, fakeDocClient, mockFrozen, mockCreateFreeze, mockWriteJson, mockMoveState, mockSetMove,
} = vi.hoisted(() => {
  // The handler's one document client, so its options and the session writes are visible.
  const send = vi.fn();
  const frozen = vi.fn();
  const moveState = vi.fn<() => Promise<unknown>>(() => Promise.resolve(undefined));
  return {
    mockConverseStream: vi.fn(),
    mockResolveModelOverride: vi.fn(),
    mockCheckVerdicts: vi.fn(),
    mockIsWebSearchConfigured: vi.fn(),
    mockStartHeartbeat: vi.fn(),
    mockStopHeartbeat: vi.fn(),
    mockDocFrom: vi.fn(),
    docSend: send,
    fakeDocClient: { send },
    // M3's freeze (deployment-freeze.ts, tested on its own): not frozen unless a test says so. `mockFrozen` answers
    // true (the 503), false or undefined (none), or a refusal of its own (slice D's `workspace_required`).
    mockFrozen: frozen,
    mockMoveState: moveState,
    // The move the assistant's invoker reads (slice D), captured as the handler sets it at start (a plain holder:
    // the tests' mock resets clear a mock's calls, and the handler sets it once, on import).
    mockSetMove: { reader: undefined as (() => Promise<boolean>) | undefined },
    mockCreateFreeze: vi.fn(() => ({
      moveState,
      refusalOf: async (workspace: string | undefined) => {
        const answer: unknown = await frozen(workspace);
        if (answer === true) return 'moving';
        return typeof answer === 'string' ? answer : undefined;
      },
    })),
    mockWriteJson: vi.fn(),
  };
});

vi.mock('./assistant/tools/internal-api.js', async (importOriginal) => ({
  ...(await importOriginal<typeof import('./assistant/tools/internal-api.js')>()),
  setInternalApiMove: (reader: () => Promise<boolean>) => { mockSetMove.reader = reader; },
}));

vi.mock('./assistant/runtime/deployment-freeze.js', async (importOriginal) => ({
  ...(await importOriginal<typeof import('./assistant/runtime/deployment-freeze.js')>()),
  createDeploymentFreeze: mockCreateFreeze,
}));

vi.mock('@aws-sdk/lib-dynamodb', async (importOriginal) => ({
  ...(await importOriginal<typeof import('@aws-sdk/lib-dynamodb')>()),
  DynamoDBDocumentClient: { from: mockDocFrom.mockReturnValue(fakeDocClient) },
}));

vi.mock('./lib/streaming.js', () => ({
  streamifyResponse: (handler: unknown) => handler,
  wrapStreamWithHeaders: (stream: NodeJS.WritableStream) => stream,
  writeJsonResponse: mockWriteJson,
  writeSSE: (stream: NodeJS.WritableStream, payload: unknown) => stream.write(`data: ${JSON.stringify(payload)}\n\n`),
  startHeartbeat: mockStartHeartbeat,
}));

vi.mock('./bedrock/converse-stream.js', async (importOriginal) => ({
  ...(await importOriginal<typeof import('./bedrock/converse-stream.js')>()),
  converseStream: mockConverseStream,
}));

// Partial: the allowlist and capability sets stay real (the model fallback chain reads them).
vi.mock('./bedrock/model-override.js', async (importOriginal) => ({
  ...(await importOriginal<typeof import('./bedrock/model-override.js')>()),
  resolveModelOverride: mockResolveModelOverride,
  checkVerdicts: mockCheckVerdicts,
}));
vi.mock('./tools/web-search.js', () => ({ isWebSearchConfigured: mockIsWebSearchConfigured }));

import { handler } from './handler.js';
import { ALLOWED_MODEL_IDS } from './bedrock/model-override.js';

function mockStream() {
  return { write: vi.fn(), end: vi.fn() };
}

function frames(stream: ReturnType<typeof mockStream>): Record<string, unknown>[] {
  return stream.write.mock.calls.map(([frame]) => JSON.parse(String(frame).slice('data: '.length)));
}

const body = {
  threadId: 't', runId: 'r', tools: [], context: [],
  messages: [{ id: 'u', role: 'user', content: 'hello' }],
  forwardedProps: { page: { kind: 'home', path: '/' }, useWebSearch: true },
};

/** A run that answers "Hi!" with the chat model, logs silenced. */
function primeMocks(): void {
  vi.clearAllMocks();
  vi.spyOn(console, 'log').mockImplementation(() => {});
  vi.spyOn(console, 'warn').mockImplementation(() => {});
  mockResolveModelOverride.mockResolvedValue('global.anthropic.claude-opus-5');
  mockIsWebSearchConfigured.mockReturnValue(false);
  mockStartHeartbeat.mockReturnValue(mockStopHeartbeat);
  mockConverseStream.mockImplementation(async function* () {
    yield await Promise.resolve({ contentBlockDelta: { contentBlockIndex: 0, delta: { text: 'Hi!' } } });
    yield { messageStop: { stopReason: 'end_turn' } };
  });
  docSend.mockResolvedValue({});
  mockFrozen.mockResolvedValue(false);
}

const signedInEvent = { body: JSON.stringify(body), requestContext: { authorizer: { claims: { sub: 'u1' } } } };

describe('handler', () => {
  beforeEach(primeMocks);

  async function runOk(): Promise<{ stream: ReturnType<typeof mockStream>; events: Record<string, unknown>[] }> {
    const stream = mockStream();
    await handler(signedInEvent, stream);
    return { stream, events: frames(stream) };
  }

  it('streams a full AG-UI run and closes the stream', async () => {
    const { stream, events } = await runOk();

    expect(events.map((e) => e.type)).toStrictEqual([
      'RUN_STARTED', 'CUSTOM', 'TEXT_MESSAGE_START', 'TEXT_MESSAGE_CONTENT', 'TEXT_MESSAGE_END', 'CUSTOM', 'RUN_FINISHED',
    ]);
    expect(stream.end).toHaveBeenCalledExactlyOnceWith();
  });

  it('resolves the chat surface model and streams Bedrock with it, cached', async () => {
    const { events } = await runOk();

    expect(events[1]).toMatchObject({ value: { model: 'global.anthropic.claude-opus-5', webSearch: false } });
    expect(mockResolveModelOverride).toHaveBeenCalledWith(fakeDocClient, '', 'chat');
    expect(mockConverseStream).toHaveBeenCalledWith(expect.objectContaining({ modelId: 'global.anthropic.claude-opus-5', cache: true }));
  });

  it('reads the model check\'s verdicts through its one client and table, and is refused when none passes', async () => {
    await runOk();
    expect(mockCheckVerdicts).toHaveBeenCalledWith(fakeDocClient, '');
    mockConverseStream.mockClear();
    mockCheckVerdicts.mockResolvedValueOnce(Object.fromEntries(
      [...ALLOWED_MODEL_IDS].map((model) => [model, false])));
    const { events } = await runOk();
    expect([mockConverseStream.mock.calls.length, events.find((e) => e.type === 'RUN_ERROR')])
      .toStrictEqual([0, expect.objectContaining({ code: 'model_unavailable' })]);
  });

  it('keeps the stream alive for the whole run and stops the heartbeat before closing', async () => {
    const order: string[] = [];
    mockStopHeartbeat.mockImplementation(() => order.push('stop'));
    const stream = mockStream();
    stream.end.mockImplementation(() => order.push('end'));
    await handler(signedInEvent, stream);

    expect(mockStartHeartbeat).toHaveBeenCalledExactlyOnceWith(stream);
    expect(order).toStrictEqual(['stop', 'end']);
  });

  it('stops the heartbeat even when the request is bad', async () => {
    await handler({ body: '[]' }, mockStream());
    expect(mockStopHeartbeat).toHaveBeenCalledExactlyOnceWith();
  });

  it('ends with RUN_ERROR and still closes the stream on a bad request', async () => {
    const stream = mockStream();
    await handler({ body: '[]' }, stream);
    expect(frames(stream)).toStrictEqual([expect.objectContaining({ type: 'RUN_ERROR', code: 'invalid_request' })]);
    expect(stream.end).toHaveBeenCalledExactlyOnceWith();
  });

  it('logs one invocation_cost line per run (the sizing policy CPU figure), with no content', async () => {
    vi.stubEnv('AWS_LAMBDA_FUNCTION_MEMORY_SIZE', '1024');
    try {
      await runOk();
    } finally {
      vi.unstubAllEnvs();
    }
    const logSpy = vi.mocked(console.log);
    const costLines = logSpy.mock.calls.map(([line]) => String(line)).filter((line) => line.includes('"invocation_cost"'));
    expect(costLines).toHaveLength(1);
    expect(JSON.parse(costLines[0] ?? '')).toMatchObject({ message: 'invocation_cost', function_memory_size: 1024 });
    expect(costLines[0]).not.toContain('hello');
  });
});

/** The JSON body of the handler's one answer (writeJsonResponse's fourth argument). */
function answeredBody(): unknown {
  return JSON.parse(String(mockWriteJson.mock.calls[0]?.[3]));
}

/** What a run did: its model calls, its heartbeats and the frames it wrote (none for a refused run). */
function whatRan(stream: ReturnType<typeof mockStream>) {
  return { modelCalls: mockConverseStream.mock.calls.length, heartbeats: mockStartHeartbeat.mock.calls.length,
    frames: stream.write.mock.calls.length };
}
describe("handler under M3's freeze (deployment-freeze.ts)", () => {
  beforeEach(() => {
    primeMocks();
    vi.spyOn(console, 'info').mockImplementation(() => {});
  });

  it("answers a run in the deployment's scope the retryable 503 and runs nothing", async () => {
    mockFrozen.mockResolvedValue(true);
    const stream = mockStream();
    await handler(signedInEvent, stream);

    expect(mockWriteJson).toHaveBeenCalledExactlyOnceWith(stream, 503, { 'Retry-After': '60' }, expect.any(String));
    expect(JSON.parse(String(mockWriteJson.mock.calls[0]?.[3]))).toStrictEqual({
      success: false, error: 'This deployment is moving into its workspace; please try again shortly.',
      code: 'deployment_moving', retry_after: 60,
    });
    // Nothing ran: no model call, no heartbeat, no event frame.
    expect([mockConverseStream.mock.calls.length, mockStartHeartbeat.mock.calls.length, stream.write.mock.calls.length])
      .toStrictEqual([0, 0, 0]);
  });

  it('asks for a run in a workspace by its trimmed id, and lets it go on when that workspace is not refused', async () => {
    mockFrozen.mockImplementation((workspace: unknown) => Promise.resolve(workspace === undefined));
    const stream = mockStream();
    await handler({ ...signedInEvent, headers: { 'X-Workspace-Id': ' ws_0123456789abcdef ' } }, stream);

    expect(mockFrozen).toHaveBeenCalledExactlyOnceWith('ws_0123456789abcdef');
    expect(mockWriteJson).not.toHaveBeenCalled();
    expect(frames(stream)[0]).toMatchObject({ type: 'RUN_STARTED' });
  });

  // The cut-over's mark (docs/multi-workspace.md, "The cut-over mark", step 4): a run in the marked workspace is
  // answered as the deployment's, before anything runs.
  it('answers a run in the workspace the mark names the retryable 503 and runs nothing', async () => {
    mockFrozen.mockImplementation((workspace: unknown) => Promise.resolve(workspace === 'ws_0123456789abcdef'));
    const stream = mockStream();
    await handler({ ...signedInEvent, headers: { 'x-workspace-id': 'ws_0123456789abcdef' } }, stream);

    expect(mockWriteJson).toHaveBeenCalledExactlyOnceWith(stream, 503, { 'Retry-After': '60' }, expect.any(String));
    expect([mockConverseStream.mock.calls.length, stream.write.mock.calls.length]).toStrictEqual([0, 0]);
  });

  // The route split, slice D: once moved, a run naming no workspace answers the 409 workspace_required, which is not
  // retryable (no Retry-After), before anything runs.
  it("answers a run naming no workspace after the move the 409 workspace_required and runs nothing", async () => {
    mockFrozen.mockResolvedValue('workspace_required');
    const stream = mockStream();
    await handler(signedInEvent, stream);

    expect(mockFrozen).toHaveBeenCalledExactlyOnceWith(undefined);
    expect(mockWriteJson).toHaveBeenCalledExactlyOnceWith(stream, 409, {}, expect.any(String));
    expect(answeredBody()).toStrictEqual({ success: false, code: 'workspace_required',
      error: 'This deployment has moved into its default workspace: open a workspace first.' });
    expect(whatRan(stream)).toStrictEqual({ modelCalls: 0, heartbeats: 0, frames: 0 });
  });

  // M3-2's review: a header that is there but blank names no workspace: the freeze is read, and the run refused.
  it.each(['', '  '])('refuses a run whose header is blank (%j) like one with none', async (blank) => {
    mockFrozen.mockResolvedValue(true);
    const stream = mockStream();
    await handler({ ...signedInEvent, headers: { 'X-Workspace-Id': blank } }, stream);

    expect(mockFrozen).toHaveBeenCalledExactlyOnceWith(undefined);
    expect(mockWriteJson).toHaveBeenCalledExactlyOnceWith(stream, 503, { 'Retry-After': '60' }, expect.any(String));
  });

  it("runs the deployment's run as before when the freeze is not set", async () => {
    const stream = mockStream();
    await handler(signedInEvent, stream);

    expect(mockFrozen).toHaveBeenCalledExactlyOnceWith(undefined);
    expect(mockWriteJson).not.toHaveBeenCalled();
    expect(frames(stream).at(-1)).toMatchObject({ type: 'RUN_FINISHED' });
  });
});

describe('handler wiring read at module load', () => {
  const NOW = new Date('2026-03-04T05:06:07.000Z');

  async function freshHandler(env: Record<string, string>): Promise<typeof handler> {
    vi.resetModules();
    for (const [name, value] of Object.entries(env)) vi.stubEnv(name, value);
    return (await import('./handler.js')).handler;
  }

  beforeEach(() => {
    primeMocks();
    vi.useFakeTimers({ toFake: ['Date'] });
    vi.setSystemTime(NOW);
  });

  afterEach(() => {
    vi.useRealTimers();
    vi.unstubAllEnvs();
  });


  it('builds one document client that drops undefined attributes', async () => {
    await freshHandler({});

    expect(mockDocFrom).toHaveBeenCalledExactlyOnceWith(expect.any(DynamoDBClient), { marshallOptions: { removeUndefinedValues: true } });
  });

  it('saves the session to the conversations table, clocked by the real time', async () => {
    const fresh = await freshHandler({ CONVERSATIONS_TABLE: 'voc-conversations' });
    await fresh(signedInEvent, mockStream());

    const puts = docSend.mock.calls.map(([command]: unknown[]) => command).filter((command) => command instanceof PutCommand);
    expect(puts.length).toBeGreaterThanOrEqual(1);
    expect(puts.map((command) => command.input.TableName)).toStrictEqual(puts.map(() => 'voc-conversations'));
    expect(puts.at(-1)?.input.Item).toMatchObject({ pk: 'USER#u1', created_at: NOW.toISOString() });
  });

  it("reads M3's freeze through the one document client, in the configured workspaces table", async () => {
    await freshHandler({ WORKSPACES_TABLE: 'voc-workspaces' });

    expect(mockCreateFreeze).toHaveBeenCalledExactlyOnceWith(fakeDocClient, 'voc-workspaces');
  });

  it('saves nothing when no conversations table is configured', async () => {
    const fresh = await freshHandler({});
    await fresh(signedInEvent, mockStream());

    expect(docSend).not.toHaveBeenCalled();
  });
});

// The route split, slice D: once moved, the assistant's agents calls send the run's workspace header, the move read
// from the handler's own freeze reader (set once at start, assistant/tools/internal-api.ts setInternalApiMove).
describe('the move the assistant reads (slice D)', () => {
  it("hands the invoker the freeze reader's move: true only once the deployment is known to have moved", async () => {
    await import('./handler.js');
    const reader = mockSetMove.reader;
    expect(reader).toBeTypeOf('function');
    mockMoveState.mockResolvedValueOnce({ moved: true, marked: 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8' });
    mockMoveState.mockResolvedValueOnce({ moved: undefined, marked: undefined });
    mockMoveState.mockResolvedValueOnce(undefined);
    expect([await reader?.(), await reader?.(), await reader?.()]).toStrictEqual([true, false, false]);
  });
});
