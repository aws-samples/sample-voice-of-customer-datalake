/**
 * The optional daily token cap per workspace at the stream's two Bedrock entry points (8.00.00, G34;
 * lib/workspace-token-cap.ts holds the rows and the rule, its own spec): each call is checked with the run's
 * attribution BEFORE it reaches Bedrock, a refusal sends nothing, and a finished call's usage is counted after it.
 */
import { describe, it, expect, vi, beforeEach } from 'vitest';

const mockSend = vi.fn();
const cap = vi.hoisted(() => ({
  refuseOverCap: vi.fn<(attribution: string) => Promise<void>>(() => Promise.resolve()),
  countTokens: vi.fn<(attribution: string, usage: unknown) => Promise<void>>(() => Promise.resolve()),
}));

vi.mock('@aws-sdk/client-bedrock-runtime', () => {
  class MockBedrockRuntimeClient {
    send = mockSend;
  }
  class MockCommand {
    input: unknown;
    constructor(input: unknown) {
      this.input = input;
    }
  }
  return { BedrockRuntimeClient: MockBedrockRuntimeClient, ConverseStreamCommand: MockCommand, ConverseCommand: MockCommand };
});
vi.mock('../lib/workspace-token-cap.js', () => cap);

import { ConverseCommand } from '@aws-sdk/client-bedrock-runtime';

import { converseStream, meteredConverse } from './converse-stream.js';
import { attributeFrom, resetAttribution } from '../lib/usage-meter.js';

const WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8';
const HI = [{ role: 'user' as const, content: [{ text: 'hi' }] }];
const USAGE = { inputTokens: 120, outputTokens: 30 };
const command = (): ConverseCommand => new ConverseCommand({ modelId: 'global.anthropic.claude-haiku-5-5', messages: HI });

async function drain(stream: AsyncIterable<unknown>): Promise<void> {
  const iterator = stream[Symbol.asyncIterator]();
  let result = await iterator.next();
  while (!result.done) {
    result = await iterator.next();
  }
}

/** A refusal as the real module throws it (the mock replaces the module, so the class is built here). */
class Refused extends Error {
  constructor() {
    super('capped');
    this.name = 'WorkspaceTokenCapError';
  }
}

describe('the daily token cap at the stream\'s Bedrock calls', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    resetAttribution();
    attributeFrom({ 'voc:workspace': WS });
  });

  it('checks a streamed turn with the run\'s workspace before it is sent, and counts its usage after', async () => {
    mockSend.mockResolvedValueOnce({ stream: (async function* () {
      await Promise.resolve();
      yield { metadata: { usage: USAGE } };
    })() });
    await drain(converseStream({ messages: HI, systemPrompt: 'test' }));
    expect(cap.refuseOverCap).toHaveBeenCalledExactlyOnceWith(WS);
    expect(cap.refuseOverCap.mock.invocationCallOrder[0]).toBeLessThan(mockSend.mock.invocationCallOrder[0] ?? 0);
    expect(cap.countTokens).toHaveBeenCalledExactlyOnceWith(WS, USAGE);
  });

  it('sends nothing when the workspace is at its cap', async () => {
    cap.refuseOverCap.mockRejectedValueOnce(new Refused());
    await expect(drain(converseStream({ messages: HI, systemPrompt: 'test' }))).rejects.toThrow('capped');
    cap.refuseOverCap.mockRejectedValueOnce(new Refused());
    await expect(meteredConverse(command())).rejects.toThrow('capped');
    expect([mockSend.mock.calls.length, cap.countTokens.mock.calls.length]).toStrictEqual([0, 0]);
  });

  it('checks and counts a Converse call (a persona, a citation, a plan step) the same way', async () => {
    mockSend.mockResolvedValueOnce({ usage: USAGE, output: { message: { role: 'assistant', content: [] } } });
    await meteredConverse(command());
    expect([cap.refuseOverCap.mock.calls, cap.countTokens.mock.calls]).toStrictEqual([[[WS]], [[WS, USAGE]]]);
  });
});
