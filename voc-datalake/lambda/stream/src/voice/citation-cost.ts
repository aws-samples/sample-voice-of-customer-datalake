/**
 * What a persona turn's citation call costs, and the caps it is held to (8.00.00, docs/voice-personas.md → Cost).
 *
 * The call (turn-citations.ts) is a text-model call beside Nova Sonic, so its cost goes into the session's meter
 * (meter.ts `addCall`), which the session's cost cap and the month's voice row both read: the month's row adds the
 * meter's cost since its last write (voice-session.ts `writeMeter`), so the citations count in both caps.
 *
 * - Priced at the text models' list prices (bedrock/token-prices.ts, `lambda/shared/model_prices.py`'s figures), each
 *   call by its own tier (`priceForCall`): a Haiku 5.5 call whose prompt (input, cache read and cache write tokens)
 *   exceeds 100,000 tokens at its long-context figures, every part. A model the list has no figure for (the
 *   deployment's own), or one sent under another inference scope than the listed profile (an `eu.` id: its figure was
 *   not read), is priced at the dearest listed figure, part by part, long-context figures included, as the meter
 *   prices a Region it lacks: an estimate errs high, never low.
 * - Before the call, its worst case is reserved: every byte of its prompt a token (a token is at least one byte),
 *   `INPUT_MARGIN_TOKENS` more for what Bedrock frames around them, and its whole output allowance (answer-text.ts
 *   `answerTokenCap`). That worst case is priced by the same rule, so a call whose prompt could exceed its model's
 *   threshold (its bytes and the margin do) is reserved at the long-context figures. A call whose worst case would
 *   take the session's cost or the month's past its cap is not made: the turn keeps no citations and says so
 *   (transcript.ts `skipCitations`). Calls still out hold their reservations, so several at once cannot pass a cap together.
 * - After the call its real tokens are counted; a call that failed or timed out (its tokens unknown) counts its worst
 *   case.
 */
import { answerTokenCap, type CallTokens } from '../bedrock/answer-text.js';
import { invocationModelId } from '../bedrock/model-override.js';
import { dearestPrice, priceForCall, type TokenPrice } from '../bedrock/token-prices.js';
import type { Meter } from './meter.js';

/** `modelId`'s list price for one call of `tokens` as it is sent (its tier's: `priceForCall`), or the dearest listed
 *  figure (the module docstring). */
export function citationPrice(modelId: string, tokens: CallTokens): TokenPrice {
  const listed = invocationModelId(modelId) === modelId ? priceForCall(modelId, tokens) : undefined;
  return listed ?? dearestPrice();
}

/** `tokens` at `price`, in micro-dollars, rounded up (a price in USD per million tokens is micro-dollars per token). */
export function microUsdOf(price: TokenPrice, tokens: CallTokens): number {
  const microUsd = tokens.inputTokens * price.inputPerMillion + tokens.outputTokens * price.outputPerMillion
    + tokens.cacheReadTokens * price.cacheReadPerMillion + tokens.cacheWriteTokens * price.cacheWritePerMillion;
  return Math.ceil(microUsd);
}

/** What one call of `tokens` to `modelId` costs, in micro-dollars rounded up: its worst case before it is made, its
 *  real tokens after (each priced by its own tier). */
export function callMicroUsd(modelId: string, tokens: CallTokens): number {
  return microUsdOf(citationPrice(modelId, tokens), tokens);
}

/** (8.00.00) The tokens a worst case adds to its prompt's bytes for what Bedrock frames around them (the role and
 *  block markers, the model's own prompt template), which the bytes do not count: so a call whose real prompt ends
 *  past its model's long-context threshold is never reserved at the standard figures (the benchmark's driver adds the
 *  same: benchmark/drive.py INPUT_MARGIN_TOKENS). */
export const INPUT_MARGIN_TOKENS = 10_000;

/** The most a call of `system` and `user` to `modelId` with `maxTokens` of answer can spend. */
export function worstCaseTokens(modelId: string, system: string, user: string, maxTokens: number): CallTokens {
  return {
    inputTokens: Buffer.byteLength(system) + Buffer.byteLength(user) + INPUT_MARGIN_TOKENS,
    outputTokens: answerTokenCap(modelId, maxTokens),
    cacheReadTokens: 0, cacheWriteTokens: 0,
  };
}

/** The session's caps and how much of the month's is spent, its meter's cost not yet written included. */
interface CitationCaps {
  readonly sessionMicroUsd: number;
  readonly monthMicroUsd: number;
  monthSpentMicroUsd(): number;
}

/** The session's citation calls against its caps: a call is made only once `reserve` holds its worst case. */
export class CitationBudget {
  private reserved = 0;

  constructor(private readonly meter: Meter, private readonly caps: CitationCaps) {}

  /** Whether a call costing at most `worstMicroUsd` keeps the session's cost and the month's within their caps, the
   *  calls still out included; when it does, it is held until `spent`. */
  reserve(worstMicroUsd: number): boolean {
    const held = this.reserved + worstMicroUsd;
    if (this.meter.costMicroUsd() + held > this.caps.sessionMicroUsd) return false;
    if (this.caps.monthSpentMicroUsd() + held > this.caps.monthMicroUsd) return false;
    this.reserved = held;
    return true;
  }

  /** A reserved call is over: its reservation released and its cost (`microUsd`) on the meter. */
  spent(worstMicroUsd: number, microUsd: number): void {
    this.reserved = Math.max(0, this.reserved - worstMicroUsd);
    this.meter.addCall(microUsd);
  }

  /** A call to `modelId` answered with `tokens`: kept on the meter, under the id as sent (after the inference scope, as
   *  every usage line names it), for the transcript job's usage line (meter.ts `citationUsage`), whether or not its
   *  deadline charged its worst case first. */
  answered(modelId: string, tokens: CallTokens): void {
    this.meter.addCallTokens(invocationModelId(modelId), tokens);
  }
}
