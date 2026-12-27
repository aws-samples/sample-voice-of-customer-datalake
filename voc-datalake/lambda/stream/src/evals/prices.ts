/**
 * @fileoverview What an eval run cost ((B) slice 8): its tokens at the text models' list prices, the stream's one
 * table (bedrock/token-prices.ts, since 8.00.00, which the voice relay's citation calls read too; LOCKSTEP with
 * `lambda/shared/model_prices.py` `_READ_PRICES` and `_LONG_CONTEXT_PRICES`: `prices.test.ts` reads them and fails on
 * any difference). Since 8.00.00 each call is priced by its own tier (`priceForCall`): a Haiku 5.5 call whose prompt
 * exceeds 100,000 tokens at its long-context figures.
 *
 * @module evals/prices
 */
import { MODEL_PRICES, priceForCall } from '../bedrock/token-prices.js';
import { EvalError } from './eval-error.js';
import type { ModelUsage } from './runner.js';

export { MODEL_PRICES };

/** The USD a run's tokens cost, each entry one call (runner.ts `metered` records one a call) priced by its own tier; a
 *  model with no price throws (a cost cap must never read an unpriced run as free). */
export function costOf(usage: readonly ModelUsage[]): number {
  return usage.reduce((total, spent) => {
    const price = priceForCall(spent.model, spent);
    if (price === undefined) throw new EvalError(`no price for ${spent.model}`);
    return total + (spent.inputTokens * price.inputPerMillion + spent.outputTokens * price.outputPerMillion
      + spent.cacheReadTokens * price.cacheReadPerMillion + spent.cacheWriteTokens * price.cacheWritePerMillion) / 1_000_000;
  }, 0);
}
