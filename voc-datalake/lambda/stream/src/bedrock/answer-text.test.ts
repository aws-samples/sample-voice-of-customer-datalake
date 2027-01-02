import type { ConverseCommand } from '@aws-sdk/client-bedrock-runtime';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

const metered = vi.hoisted(() => vi.fn());
vi.mock('./converse-stream.js', () => ({ meteredConverse: metered }));

import { converseAnswer } from '../assistant/tools/test-fixtures.js';
import { answerText, answerTokenCap, textAnswer, THINKING_HEADROOM_TOKENS } from './answer-text.js';

const SONNET55 = 'global.anthropic.claude-sonnet-5-5';

beforeEach(() => {
  metered.mockReset();
});

afterEach(() => {
  vi.unstubAllEnvs();
});

describe('answerText', () => {
  it('joins and trims a Converse answer\'s text blocks, and is empty for an answer without one', () => {
    expect([
      answerText({ ...converseAnswer(''), output: { message: { role: 'assistant', content: [{ text: ' ["fb1"' }, { text: '] ' }] } } }),
      answerText({ ...converseAnswer(''), output: undefined }),
    ]).toStrictEqual(['["fb1"]', '']);
  });
});

describe('textAnswer (7.627.00)', () => {
  it('sends one short metered Converse call with its signal, no temperature, and answers its text', async () => {
    metered.mockResolvedValue({ output: { message: { role: 'assistant', content: [{ text: '["fb1"]' }] } }, $metadata: {} });
    const signal = new AbortController().signal;
    const { text } = await textAnswer('global.anthropic.claude-haiku-4-5-20251001-v1:0', 'Match it.', 'The turn.', 120, signal);
    const [command, timeout, sent] = metered.mock.calls[0] as [ConverseCommand, number | undefined, AbortSignal];
    expect([text, command.input.modelId, command.input.system, command.input.messages, command.input.inferenceConfig,
      timeout, sent === signal]).toStrictEqual(['["fb1"]', 'global.anthropic.claude-haiku-4-5-20251001-v1:0',
      [{ text: 'Match it.' }], [{ role: 'user', content: [{ text: 'The turn.' }] }], { maxTokens: 120 },
      undefined, true]);
  });

  it('puts the model on the wire under the deployment\'s inference scope, with no temperature and room to think',
    async () => {
    vi.stubEnv('BEDROCK_INFERENCE_SCOPE', 'eu');
    metered.mockResolvedValue({ output: { message: { role: 'assistant', content: [{ text: '[]' }] } }, $metadata: {} });
    await textAnswer(SONNET55, 'Match it.', 'The turn.', 120, new AbortController().signal);
    const [command] = metered.mock.calls[0] as [ConverseCommand];
    expect([command.input.modelId, command.input.inferenceConfig]).toStrictEqual([
      'eu.anthropic.claude-sonnet-5-5', { maxTokens: 120 + THINKING_HEADROOM_TOKENS }]);
  });
});

describe('textAnswer\'s tokens (8.00.00: the voice citations\' cost)', () => {
  it('answers the call\'s tokens as Converse reports them, 0 for a count it leaves out', async () => {
    metered.mockResolvedValue({ output: { message: { role: 'assistant', content: [{ text: '[]' }] } }, $metadata: {},
      usage: { inputTokens: 2400, outputTokens: 30, totalTokens: 2430, cacheReadInputTokens: 0 } });
    const { tokens } = await textAnswer(SONNET55, 'Match it.', 'The turn.', 120, new AbortController().signal);
    expect(tokens).toStrictEqual({ inputTokens: 2400, outputTokens: 30, cacheReadTokens: 0, cacheWriteTokens: 0 });
  });

  it('counts nothing for an answer without usage', async () => {
    metered.mockResolvedValue({ output: { message: { role: 'assistant', content: [{ text: '[]' }] } }, $metadata: {} });
    const { tokens } = await textAnswer(SONNET55, 'Match it.', 'The turn.', 120, new AbortController().signal);
    expect(tokens).toStrictEqual({ inputTokens: 0, outputTokens: 0, cacheReadTokens: 0, cacheWriteTokens: 0 });
  });

  it('caps the output at the answer plus the thinking headroom for an adaptive-thinking model only', () => {
    expect([answerTokenCap(SONNET55, 120), answerTokenCap('global.anthropic.claude-haiku-4-5-20251001-v1:0', 120)])
      .toStrictEqual([120 + THINKING_HEADROOM_TOKENS, 120]);
  });
});
