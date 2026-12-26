/**
 * @fileoverview The text models' list prices the stream reads (8.00.00): USD per million input, output, cache-read and
 * cache-write tokens of the global (cross-region) inference profiles, standard tier, as `lambda/shared/model_prices.py`
 * `_READ_PRICES` holds them: Haiku, Sonnet and Opus 5.5 read 2026-11-16 from the AWS Price List API, Fable 5.2 read
 * 2026-12-17, Opus 5, Opus 4.8, Sonnet 5, Sonnet 4.6 and Haiku 4.5 read 2026-12-26 from the same API. Read by the eval
 * harness's cost cap (evals/prices.ts) and the voice relay's citation calls (voice/citation-cost.ts).
 *
 * LONG CONTEXT (8.00.00, `model_prices.py` `_LONG_CONTEXT_PRICES`, the one rule `past_threshold`): a model with a
 * long-context tier is priced by call. A call whose prompt (`callInputTokens`: its input, cache read and cache write
 * tokens) exceeds the tier's `fromTokens` costs the tier's figures, for every part (output included); any other call,
 * one of exactly `fromTokens` included, the standard ones. Only Haiku 5.5 has such a tier: its Price List rows
 * "Long Context" (read 2026-12-26: input 0.50, output 2.50, cache read 0.05, cache write 0.625, the 5-minute write as
 * every row) and its threshold from its Amazon Bedrock model card, Pricing ("Prompts of 100,000 tokens or fewer are
 * billed at the standard per-token rates. Prompts that exceed 100,000 tokens are billed at higher rates", read
 * 2026-12-26). The other eight models' cards name no tier, and their Price List rows hold none.
 *
 * LOCKSTEP with that file: `evals/prices.test.ts` reads both of its tables (the figures, the long-context thresholds)
 * and fails on any difference.
 *
 * @module bedrock/token-prices
 */
import type { CallTokens } from './answer-text.js';

export interface TokenPrice {
  readonly inputPerMillion: number;
  readonly outputPerMillion: number;
  readonly cacheReadPerMillion: number;
  readonly cacheWritePerMillion: number;
}

export const MODEL_PRICES: Readonly<Record<string, TokenPrice>> = {
  'global.anthropic.claude-haiku-5-5': { inputPerMillion: 0.10, outputPerMillion: 0.50, cacheReadPerMillion: 0.01, cacheWritePerMillion: 0.125 },
  'global.anthropic.claude-sonnet-5-5': { inputPerMillion: 2.00, outputPerMillion: 10.00, cacheReadPerMillion: 0.10, cacheWritePerMillion: 2.50 },
  'global.anthropic.claude-opus-5-5': { inputPerMillion: 4.00, outputPerMillion: 20.00, cacheReadPerMillion: 0.20, cacheWritePerMillion: 5.00 },
  'global.anthropic.claude-fable-5-2': { inputPerMillion: 8.00, outputPerMillion: 40.00, cacheReadPerMillion: 0.20, cacheWritePerMillion: 10.00 },
  'global.anthropic.claude-opus-5': { inputPerMillion: 5.00, outputPerMillion: 25.00, cacheReadPerMillion: 0.50, cacheWritePerMillion: 6.25 },
  'global.anthropic.claude-opus-4-8': { inputPerMillion: 5.00, outputPerMillion: 25.00, cacheReadPerMillion: 0.50, cacheWritePerMillion: 6.25 },
  'global.anthropic.claude-sonnet-5': { inputPerMillion: 2.00, outputPerMillion: 10.00, cacheReadPerMillion: 0.20, cacheWritePerMillion: 2.50 },
  'global.anthropic.claude-sonnet-4-6': { inputPerMillion: 3.00, outputPerMillion: 15.00, cacheReadPerMillion: 0.30, cacheWritePerMillion: 3.75 },
  'global.anthropic.claude-haiku-4-5-20251001-v1:0': { inputPerMillion: 1.00, outputPerMillion: 5.00, cacheReadPerMillion: 0.10, cacheWritePerMillion: 1.25 },
};

/** A listed model's long-context tier (`model_prices.py` `LongContext`): a call whose prompt exceeds `fromTokens`
 *  costs `price`; `fromTokens` null: AWS names no threshold, so every call does (an upper bound; no tier is so today). */
export interface LongContextTier {
  readonly fromTokens: number | null;
  readonly price: TokenPrice;
}

export const LONG_CONTEXT_PRICES: Readonly<Record<string, LongContextTier>> = {
  'global.anthropic.claude-haiku-5-5': {
    fromTokens: 100_000,
    price: { inputPerMillion: 0.50, outputPerMillion: 2.50, cacheReadPerMillion: 0.05, cacheWritePerMillion: 0.625 },
  },
};

/** The prompt a call's context held, the one AWS bills a tier by (`model_prices.py` `call_input_tokens`): its input,
 *  cache read and cache write tokens. */
export function callInputTokens(tokens: CallTokens): number {
  return tokens.inputTokens + tokens.cacheReadTokens + tokens.cacheWriteTokens;
}

/** The long-context rule (`model_prices.py` `past_threshold`): a call of `inputTokens` prompt is past a tier whose
 *  threshold is `fromTokens` when it exceeds it (exactly `fromTokens` is standard), and always past one with none. */
export function pastThreshold(fromTokens: number | null, inputTokens: number): boolean {
  return fromTokens === null || inputTokens > fromTokens;
}

/** A listed model's price for ONE call of `tokens`: its long-context figures when the call's prompt is past its
 *  tier's threshold, else its standard ones; undefined for a model the table does not list. Several calls are priced
 *  one by one (a sum of calls may pass a threshold no one of them passed). */
export function priceForCall(modelId: string, tokens: CallTokens): TokenPrice | undefined {
  const standard = MODEL_PRICES[modelId];
  if (standard === undefined) return undefined;
  const tier = LONG_CONTEXT_PRICES[modelId];
  return tier !== undefined && pastThreshold(tier.fromTokens, callInputTokens(tokens)) ? tier.price : standard;
}

/** Each figure's dearest over every listed model, their long-context figures included: what a model with no figure
 *  is priced at where an estimate must err high, never low (a cost cap's read). */
export function dearestPrice(): TokenPrice {
  const listed = [...Object.values(MODEL_PRICES), ...Object.values(LONG_CONTEXT_PRICES).map((tier) => tier.price)];
  const most = (pick: (price: TokenPrice) => number): number => Math.max(0, ...listed.map(pick));
  return {
    inputPerMillion: most((price) => price.inputPerMillion), outputPerMillion: most((price) => price.outputPerMillion),
    cacheReadPerMillion: most((price) => price.cacheReadPerMillion),
    cacheWritePerMillion: most((price) => price.cacheWritePerMillion),
  };
}
