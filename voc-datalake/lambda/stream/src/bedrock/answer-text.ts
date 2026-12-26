/**
 * The text of a non-streamed Converse answer: what the plan-step model calls and
 * the persona consultation read back; and one short text call that wants that text and the tokens it spent (the voice
 * relay's turn citations, 7.627.00; their cost counted in the session's caps since 8.00.00).
 */
import { ConverseCommand, type ConverseCommandOutput } from '@aws-sdk/client-bedrock-runtime';

import { meteredConverse } from './converse-stream.js';
import { capOutputTokens } from './custom-models.js';
import { invocationModelId, usesAdaptiveThinking } from './model-override.js';

/** Output tokens an adaptive-thinking model may spend thinking before a short answer (they count against
 *  maxTokens): shared/converse.py's THINKING_HEADROOM_TOKENS. */
export const THINKING_HEADROOM_TOKENS = 2048;

/** The text blocks of a Converse answer, joined and trimmed ('' when it has none). */
export function answerText(output: ConverseCommandOutput): string {
  const content = output.output?.message?.content ?? [];
  return content.flatMap((block) => (typeof block.text === 'string' ? [block.text] : [])).join('').trim();
}

/** The tokens one call spent, as Converse's `usage` reports them (0 for a count it leaves out). */
export interface CallTokens {
  readonly inputTokens: number;
  readonly outputTokens: number;
  readonly cacheReadTokens: number;
  readonly cacheWriteTokens: number;
}

/** A short call's text and what it spent. */
export interface TextAnswer {
  readonly text: string;
  readonly tokens: CallTokens;
}

/** The output tokens a short call to `modelId` may spend at most for `maxTokens` of answer: `THINKING_HEADROOM_TOKENS`
 *  more for an adaptive-thinking model, a custom model's own cap below it. */
export function answerTokenCap(modelId: string, maxTokens: number): number {
  return capOutputTokens(modelId, maxTokens + (usesAdaptiveThinking(modelId) ? THINKING_HEADROOM_TOKENS : 0));
}

const count = (value: number | undefined): number => (typeof value === 'number' && value > 0 ? value : 0);

/** One short Converse call's text and tokens: `system` and `user` to `modelId` (on the wire under the deployment's
 *  inference scope), at most `answerTokenCap` output tokens, no temperature (the utility default, Sonnet 5.5, and the
 *  other adaptive-thinking models refuse one), metered, `signal` cancelling it. */
export async function textAnswer(modelId: string, system: string, user: string, maxTokens: number,
  signal: AbortSignal): Promise<TextAnswer> {
  const command = new ConverseCommand({
    modelId: invocationModelId(modelId), system: [{ text: system }],
    messages: [{ role: 'user', content: [{ text: user }] }],
    inferenceConfig: { maxTokens: answerTokenCap(modelId, maxTokens) },
  });
  const output = await meteredConverse(command, undefined, signal);
  const usage = output.usage;
  return {
    text: answerText(output),
    tokens: { inputTokens: count(usage?.inputTokens), outputTokens: count(usage?.outputTokens),
      cacheReadTokens: count(usage?.cacheReadInputTokens), cacheWriteTokens: count(usage?.cacheWriteInputTokens) },
  };
}
