/**
 * The eval harness's prices: LOCKSTEP with lambda/shared/model_prices.py `_READ_PRICES` (the input and output figures
 * of each model, read from that file), and a run's cost from its tokens; an unpriced model throws.
 */
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { describe, expect, it } from 'vitest';
import { MODEL_PRICES, costOf } from './prices.js';

const PYTHON = join(import.meta.dirname, '..', '..', '..', 'shared', 'model_prices.py');

/** `_READ_PRICES`' four prices of each model (input, output, cache read, cache write), as the Python table spells them. */
function pythonPrices(): Record<string, number[]> {
  const source = readFileSync(PYTHON, 'utf8');
  const table = source.slice(source.indexOf('_READ_PRICES'), source.indexOf('}', source.indexOf('_READ_PRICES')));
  // Each model's entry runs from its line (`'<id>': TokenPrices(`) to the next one's (a long entry wraps onto two lines).
  const lines = table.split('\n');
  const starts = lines.flatMap((line, at) => (line.trimStart().startsWith("'") ? [at] : []));
  return Object.fromEntries(starts.map((at, n) => {
    const entry = lines.slice(at, starts[n + 1] ?? lines.length).join('\n').trimStart();
    return [entry.slice(1, entry.indexOf("'", 1)), [...entry.matchAll(/Decimal\('([\d.]+)'\)/g)].map((d) => Number(d[1]))];
  }));
}

describe('prices', () => {
  it("are model_prices.py's, model by model", () => {
    const python = pythonPrices();
    const byName = (a: string, b: string) => a.localeCompare(b);
    expect(Object.keys(python).sort(byName)).toStrictEqual(Object.keys(MODEL_PRICES).sort(byName));
    for (const [model, price] of Object.entries(MODEL_PRICES)) {
      expect([price.inputPerMillion, price.outputPerMillion, price.cacheReadPerMillion, price.cacheWritePerMillion], model)
        .toStrictEqual(python[model]);
    }
  });

  it("cost a run's tokens, per model", () => {
    expect(costOf([
      { model: 'global.anthropic.claude-sonnet-5-5', inputTokens: 1_000_000, outputTokens: 100_000, cacheReadTokens: 1_000_000, cacheWriteTokens: 0 },
      { model: 'global.anthropic.claude-haiku-5-5', inputTokens: 2_000_000, outputTokens: 0, cacheReadTokens: 0, cacheWriteTokens: 1_000_000 },
    ])).toBeCloseTo(2 + 1 + 0.1 + 0.2 + 0.125);
    expect(costOf([])).toBe(0);
  });

  it('refuse a model with no price (a cap must never read a run as free)', () => {
    expect(() => costOf([{ model: 'some-model', inputTokens: 1, outputTokens: 1, cacheReadTokens: 0, cacheWriteTokens: 0 }]))
      .toThrow('no price for some-model');
  });
});
