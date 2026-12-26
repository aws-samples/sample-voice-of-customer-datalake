/**
 * @fileoverview What an eval run cost ((B) slice 8): its tokens at the text models' list prices, the stream's one
 * table (bedrock/token-prices.ts, since 8.00.00, which the voice relay's citation calls read too; LOCKSTEP with
 * `lambda/shared/model_prices.py` `_READ_PRICES`: `prices.test.ts` reads it and fails on any difference).
 *
 * @module evals/prices
 */
import { MODEL_PRICES } from '../bedrock/token-prices.js';
import { EvalError } from './eval-error.js';
import type { ModelUsage } from './runner.js';

export { MODEL_PRICES };

/** The USD a run's tokens cost; a model with no price throws (a cost cap must never read an unpriced run as free). */
export function costOf(usage: readonly ModelUsage[]): number {
  return usage.reduce((total, spent) => {
    const price = MODEL_PRICES[spent.model];
    if (price === undefined) throw new EvalError(`no price for ${spent.model}`);
    return total + (spent.inputTokens * price.inputPerMillion + spent.outputTokens * price.outputPerMillion
      + spent.cacheReadTokens * price.cacheReadPerMillion + spent.cacheWriteTokens * price.cacheWritePerMillion) / 1_000_000;
  }, 0);
}
