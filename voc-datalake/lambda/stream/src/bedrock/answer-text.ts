/**
 * The text of a non-streamed Converse answer: what the plan-step model calls and
 * the persona consultation read back; and one short text call that only wants that text (the voice relay's turn
 * citations, 7.627.00).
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

/** One short Converse call's text: `system` and `user` to `modelId` (on the wire under the deployment's inference
 *  scope), at most `maxTokens` of answer (plus `THINKING_HEADROOM_TOKENS` for an adaptive-thinking model; a custom
 *  model's own cap below it), no temperature (the utility default, Sonnet 5.5, and the other adaptive-thinking models refuse one), metered, `signal`
 *  cancelling it. */
export async function textAnswer(modelId: string, system: string, user: string, maxTokens: number,
  signal: AbortSignal): Promise<string> {
  const command = new ConverseCommand({
    modelId: invocationModelId(modelId), system: [{ text: system }],
    messages: [{ role: 'user', content: [{ text: user }] }],
    inferenceConfig: {
      maxTokens: capOutputTokens(modelId, maxTokens + (usesAdaptiveThinking(modelId) ? THINKING_HEADROOM_TOKENS : 0)),
    },
  });
  return answerText(await meteredConverse(command, undefined, signal));
}
