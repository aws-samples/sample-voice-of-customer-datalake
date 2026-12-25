/**
 * @fileoverview What an eval run cost ((B) slice 8): USD per million input, output, cache-read and cache-write tokens
 * for the three assistant models (Haiku, Sonnet and Opus 5.5), as `lambda/shared/model_prices.py` `_READ_PRICES` holds them (read 2026-11-16 from
 * the AWS Price List API, the global standard tier), and (7.614.00) Fable 5.2, the engineering agents' own model (read
 * 2026-12-17 from the same API, the global standard tier). LOCKSTEP with that table: `prices.test.ts` reads it and fails
 * on any difference.
 *
 * @module evals/prices
 */
import { EvalError } from './eval-error.js';
import type { ModelUsage } from './runner.js';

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

/** The USD a run's tokens cost; a model with no price throws (a cost cap must never read an unpriced run as free). */
export function costOf(usage: readonly ModelUsage[]): number {
  return usage.reduce((total, spent) => {
    const price = MODEL_PRICES[spent.model];
    if (price === undefined) throw new EvalError(`no price for ${spent.model}`);
    return total + (spent.inputTokens * price.inputPerMillion + spent.outputTokens * price.outputPerMillion
      + spent.cacheReadTokens * price.cacheReadPerMillion + spent.cacheWriteTokens * price.cacheWritePerMillion) / 1_000_000;
  }, 0);
}
