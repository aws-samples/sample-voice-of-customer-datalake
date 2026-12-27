/**
 * The eval harness's prices: LOCKSTEP with lambda/shared/model_prices.py (read from that file) — `_READ_PRICES`, the
 * four figures of each model, and (8.00.00) `_LONG_CONTEXT_PRICES`, each tier's threshold and four figures; a run's
 * cost from its tokens, each call by its own tier; an unpriced model throws.
 *
 * (8.00.00) This lockstep passes once wt/split-y6 is merged: there model_prices.py lists the nine models read on
 * 2026-12-26 and Haiku 5.5's tier with its 100,000-token threshold from the Amazon Bedrock model card (stream Y6e);
 * before that merge the Python file lists four models and no threshold.
 */
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { describe, expect, it } from 'vitest';
import { LONG_CONTEXT_PRICES, MODEL_PRICES, pastThreshold, type TokenPrice } from '../bedrock/token-prices.js';
import { costOf } from './prices.js';
import type { ModelUsage } from './runner.js';

const PYTHON = join(import.meta.dirname, '..', '..', '..', 'shared', 'model_prices.py');

/** The entries of the Python table `name` (its `<name>: Final = {` up to the `}` that closes it), by model id: each
 *  entry's text from its line (`'<id>': ...`) to the next one's (a long entry wraps onto several lines). */
function pythonTable(name: string): Record<string, string> {
  const source = readFileSync(PYTHON, 'utf8');
  const start = source.indexOf(`${name}: Final = {`);
  if (start < 0) throw new Error(`model_prices.py has no ${name}`);
  const lines = source.slice(start, source.indexOf('\n}', start)).split('\n').slice(1);
  const starts = lines.flatMap((line, at) => (line.trimStart().startsWith("'") ? [at] : []));
  return Object.fromEntries(starts.map((at, n) => {
    const entry = lines.slice(at, starts[n + 1] ?? lines.length).join('\n').trimStart();
    return [entry.slice(1, entry.indexOf("'", 1)), entry];
  }));
}

/** An entry's `Decimal('…')` figures, in order (input, output, cache read, cache write). */
const decimals = (entry: string): number[] => [...entry.matchAll(/Decimal\('([\d.]+)'\)/g)].map((d) => Number(d[1]));
/** A long-context entry's threshold (`'<id>': (100_000, …`): null for `None`, undefined when it names none. */
function threshold(entry: string): number | null | undefined {
  const named = /':\s*\(\s*(None|\d[\d_]*)\s*,/.exec(entry)?.[1];
  if (named === undefined) return undefined;
  return named === 'None' ? null : Number(named.replaceAll('_', ''));
}
const figures = (price: TokenPrice): number[] =>
  [price.inputPerMillion, price.outputPerMillion, price.cacheReadPerMillion, price.cacheWritePerMillion];
const byName = (a: string, b: string) => a.localeCompare(b);

const HAIKU = 'global.anthropic.claude-haiku-5-5';
/** One Haiku 5.5 call: `inputTokens` input, `cacheReadTokens` cache read, 1,000 output. */
const haikuCall = (inputTokens: number, cacheReadTokens = 0): ModelUsage => ({
  model: HAIKU, inputTokens, outputTokens: 1_000, cacheReadTokens, cacheWriteTokens: 0,
});

describe('prices', () => {
  it("are model_prices.py's, model by model", () => {
    const python = pythonTable('_READ_PRICES');
    expect(Object.keys(python).sort(byName)).toStrictEqual(Object.keys(MODEL_PRICES).sort(byName));
    for (const [model, price] of Object.entries(MODEL_PRICES)) {
      expect(figures(price), model).toStrictEqual(decimals(python[model] ?? ''));
    }
  });

  it("hold model_prices.py's long-context tiers, threshold and figures, each of a listed model (8.00.00)", () => {
    const python = pythonTable('_LONG_CONTEXT_PRICES');
    expect(Object.keys(python).sort(byName)).toStrictEqual(Object.keys(LONG_CONTEXT_PRICES).sort(byName));
    for (const [model, tier] of Object.entries(LONG_CONTEXT_PRICES)) {
      const entry = python[model] ?? '';
      expect([tier.fromTokens, figures(tier.price)], model).toStrictEqual([threshold(entry), decimals(entry)]);
      expect(MODEL_PRICES[model], model).toBeDefined();
    }
    expect(LONG_CONTEXT_PRICES[HAIKU]?.fromTokens).toBe(100_000);
  });

  it('past a threshold means over it: exactly the threshold is standard, and no threshold is always past', () => {
    expect([pastThreshold(100_000, 99_999), pastThreshold(100_000, 100_000), pastThreshold(100_000, 100_001),
      pastThreshold(null, 0)]).toStrictEqual([false, false, true, true]);
  });

  it("cost a run's tokens, per model", () => {
    expect(costOf([
      { model: 'global.anthropic.claude-sonnet-5-5', inputTokens: 1_000_000, outputTokens: 100_000, cacheReadTokens: 1_000_000, cacheWriteTokens: 0 },
      { model: HAIKU, inputTokens: 20_000, outputTokens: 0, cacheReadTokens: 0, cacheWriteTokens: 10_000 },
    ])).toBeCloseTo(2 + 1 + 0.1 + (20_000 * 0.10 + 10_000 * 0.125) / 1_000_000, 12);
    expect(costOf([])).toBe(0);
  });

  it("price a Haiku 5.5 call under and at 100,000 prompt tokens at its standard figures, over it at its long-context ones", () => {
    const standard = (input: number) => (input * 0.10 + 1_000 * 0.50) / 1_000_000;
    const long = (input: number) => (input * 0.50 + 1_000 * 2.50) / 1_000_000;
    expect(costOf([haikuCall(99_999)])).toBeCloseTo(standard(99_999), 12);
    expect(costOf([haikuCall(100_000)])).toBeCloseTo(standard(100_000), 12);
    expect(costOf([haikuCall(100_001)])).toBeCloseTo(long(100_001), 12);
  });

  it('count the cache tokens in the prompt, and price them at the long-context figures too', () => {
    // (60,000 input + 40,001 cache read: 100,001 prompt tokens, past the threshold though the input alone is not)
    expect(costOf([haikuCall(60_000, 40_001)])).toBeCloseTo((60_000 * 0.50 + 40_001 * 0.05 + 1_000 * 2.50) / 1_000_000, 12);
    expect(costOf([haikuCall(60_000, 40_000)])).toBeCloseTo((60_000 * 0.10 + 40_000 * 0.01 + 1_000 * 0.50) / 1_000_000, 12);
  });

  it('price each call by its own prompt: two calls under the threshold stay standard though their sum is over it', () => {
    expect(costOf([haikuCall(60_000), haikuCall(60_000)])).toBeCloseTo(2 * (60_000 * 0.10 + 1_000 * 0.50) / 1_000_000, 12);
  });

  it('refuse a model with no price (a cap must never read a run as free)', () => {
    expect(() => costOf([{ model: 'some-model', inputTokens: 1, outputTokens: 1, cacheReadTokens: 0, cacheWriteTokens: 0 }]))
      .toThrow('no price for some-model');
  });
});
