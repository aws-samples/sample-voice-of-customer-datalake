/**
 * @fileoverview The text models' list prices the stream reads (8.00.00): USD per million input, output, cache-read and
 * cache-write tokens for Haiku, Sonnet and Opus 5.5 (read 2026-11-16 from the AWS Price List API, the global standard
 * tier) and Fable 5.2 (read 2026-12-17 from the same API), as `lambda/shared/model_prices.py` `_READ_PRICES` holds
 * them. LOCKSTEP with that table: `evals/prices.test.ts` reads it and fails on any difference. Read by the eval
 * harness's cost cap (evals/prices.ts) and the voice relay's citation calls (voice/citation-cost.ts).
 *
 * @module bedrock/token-prices
 */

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
};

/** Each figure's dearest over every listed model: what a model with no figure is priced at where an estimate must
 *  err high, never low (a cost cap's read). */
export function dearestPrice(): TokenPrice {
  const listed = Object.values(MODEL_PRICES);
  const most = (pick: (price: TokenPrice) => number): number => Math.max(0, ...listed.map(pick));
  return {
    inputPerMillion: most((price) => price.inputPerMillion), outputPerMillion: most((price) => price.outputPerMillion),
    cacheReadPerMillion: most((price) => price.cacheReadPerMillion),
    cacheWritePerMillion: most((price) => price.cacheWritePerMillion),
  };
}
