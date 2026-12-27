import { afterEach, describe, expect, it, vi } from 'vitest';

import { THINKING_HEADROOM_TOKENS, type CallTokens } from '../bedrock/answer-text.js';
import { dearestPrice, LONG_CONTEXT_PRICES, MODEL_PRICES } from '../bedrock/token-prices.js';
import {
  callMicroUsd, CitationBudget, citationPrice, INPUT_MARGIN_TOKENS, microUsdOf, worstCaseTokens,
} from './citation-cost.js';
import { Meter, pricesFor } from './meter.js';

const SONNET = 'global.anthropic.claude-sonnet-5-5';
const HAIKU = 'global.anthropic.claude-haiku-5-5';
/** A short call's tokens: far under any long-context threshold. */
const SHORT: CallTokens = { inputTokens: 1_000, outputTokens: 100, cacheReadTokens: 0, cacheWriteTokens: 0 };
/** `value`, which the table lists (a test of the listed figures fails at once without it). */
function listed<T>(value: T | undefined, what: string): T {
  if (value === undefined) throw new Error(`${what} is listed`);
  return value;
}
const HAIKU_STANDARD = listed(MODEL_PRICES[HAIKU], 'Haiku 5.5');
const HAIKU_LONG = listed(LONG_CONTEXT_PRICES[HAIKU], 'Haiku 5.5\'s long-context tier').price;
/** A call whose prompt (input + cache read + cache write) is `prompt` tokens, its input alone at most a third. */
const prompted = (prompt: number): CallTokens => {
  const input = Math.floor(prompt / 3);
  return { inputTokens: input, outputTokens: 50, cacheReadTokens: prompt - 2 * input, cacheWriteTokens: input };
};

afterEach(() => {
  vi.unstubAllEnvs();
});

describe('citationPrice (8.00.00)', () => {
  it('is the listed model\'s own figure', () => {
    expect(citationPrice(SONNET, SHORT)).toStrictEqual(MODEL_PRICES[SONNET]);
  });

  it('is the dearest listed figure, part by part, for a model with none, or one sent under another inference scope', () => {
    vi.stubEnv('BEDROCK_INFERENCE_SCOPE', '');
    const dearest = { inputPerMillion: 8, outputPerMillion: 40, cacheReadPerMillion: 0.5, cacheWritePerMillion: 10 };
    expect([dearestPrice(), citationPrice('global.anthropic.claude-example-1', SHORT)])
      .toStrictEqual([dearest, dearest]);
    vi.stubEnv('BEDROCK_INFERENCE_SCOPE', 'eu');
    expect(citationPrice(SONNET, SHORT)).toStrictEqual(dearest);
  });

  it('prices a Haiku 5.5 call by its prompt: standard up to 100,000 tokens, long-context over, cache tokens counted', () => {
    vi.stubEnv('BEDROCK_INFERENCE_SCOPE', '');
    expect([
      citationPrice(HAIKU, prompted(99_999)), citationPrice(HAIKU, prompted(100_000)),
      citationPrice(HAIKU, prompted(100_001)),
      citationPrice(HAIKU, { inputTokens: 1_000, outputTokens: 0, cacheReadTokens: 99_001, cacheWriteTokens: 0 }),
      citationPrice(SONNET, prompted(150_000)),
    ]).toStrictEqual([HAIKU_STANDARD, HAIKU_STANDARD, HAIKU_LONG, HAIKU_LONG, MODEL_PRICES[SONNET]]);
    expect(HAIKU_LONG).toStrictEqual(
      { inputPerMillion: 0.50, outputPerMillion: 2.50, cacheReadPerMillion: 0.05, cacheWritePerMillion: 0.625 });
  });
});

describe('microUsdOf and worstCaseTokens', () => {
  it('prices tokens in micro-dollars, rounded up', () => {
    const price = citationPrice(SONNET, SHORT);
    expect([
      microUsdOf(price, { inputTokens: 1_000, outputTokens: 100, cacheReadTokens: 10, cacheWriteTokens: 0 }),
      microUsdOf(price, { inputTokens: 1, outputTokens: 0, cacheReadTokens: 1, cacheWriteTokens: 0 }),
    ]).toStrictEqual([1_000 * 2 + 100 * 10 + 1, 3]);
  });

  it('takes every prompt byte (UTF-8: Ü and ï two each) for a token, the framing margin and the whole output '
    + 'allowance', () => {
    expect(worstCaseTokens(SONNET, 'Sys', 'Ünï', 120)).toStrictEqual({
      inputTokens: 3 + 5 + INPUT_MARGIN_TOKENS, outputTokens: 120 + THINKING_HEADROOM_TOKENS, cacheReadTokens: 0,
      cacheWriteTokens: 0,
    });
    expect(INPUT_MARGIN_TOKENS).toBe(10_000);
  });
});

describe('a citation call\'s reservation (8.00.00: by its model\'s long-context tier)', () => {
  it('is priced at Haiku 5.5\'s long-context figures once its prompt could exceed 100,000 tokens, every part', () => {
    vi.stubEnv('BEDROCK_INFERENCE_SCOPE', '');
    // (the worst case takes every prompt byte for a token and the framing margin: a prompt of 90,001 bytes could be
    // 100,001 tokens once Bedrock frames it)
    const over = worstCaseTokens(HAIKU, 'S', 'u'.repeat(100_000 - INPUT_MARGIN_TOKENS), 120);
    const at = worstCaseTokens(HAIKU, 'S', 'u'.repeat(99_999 - INPUT_MARGIN_TOKENS), 120);
    expect([over.inputTokens, at.inputTokens]).toStrictEqual([100_001, 100_000]);
    expect([callMicroUsd(HAIKU, over), callMicroUsd(HAIKU, at)]).toStrictEqual(
      [microUsdOf(HAIKU_LONG, over), microUsdOf(HAIKU_STANDARD, at)]);
    expect(callMicroUsd(HAIKU, over)).toBeGreaterThan(microUsdOf(HAIKU_STANDARD, over) * 4);
  });

  it('reserves a prompt just under the threshold by its bytes at the long figures: its framing could pass it', () => {
    vi.stubEnv('BEDROCK_INFERENCE_SCOPE', '');
    const near = worstCaseTokens(HAIKU, 'S', 'u'.repeat(95_000), 120);
    expect(citationPrice(HAIKU, near)).toStrictEqual(HAIKU_LONG);
  });

  it('charges the call\'s real tokens by their own tier: a long reservation may settle at the standard figures', () => {
    vi.stubEnv('BEDROCK_INFERENCE_SCOPE', '');
    const real: CallTokens = { inputTokens: 30_000, outputTokens: 40, cacheReadTokens: 0, cacheWriteTokens: 0 };
    expect(callMicroUsd(HAIKU, real)).toBe(microUsdOf(HAIKU_STANDARD, real));
  });
});

describe('CitationBudget', () => {
  function budget(session: number, month: number, monthSpent: () => number): { meter: Meter; spend: CitationBudget } {
    const meter = new Meter(pricesFor('amazon.nova-2-5-sonic', 'us-west-2'));
    return { meter, spend: new CitationBudget(meter, { sessionMicroUsd: session, monthMicroUsd: month, monthSpentMicroUsd: monthSpent }) };
  }

  it('reserves within both caps, the session\'s meter and the calls out counted', () => {
    const { meter, spend } = budget(1_000, 10_000, () => 0);
    meter.addCall(400);
    expect([spend.reserve(300), spend.reserve(300), spend.reserve(1)]).toStrictEqual([true, true, false]);
  });

  it('refuses a call the month\'s spend leaves no room for', () => {
    const { spend } = budget(10_000, 10_000, () => 9_800);
    expect([spend.reserve(201), spend.reserve(200)]).toStrictEqual([false, true]);
  });

  it('releases a reservation once the call is spent, its real cost on the meter', () => {
    const { meter, spend } = budget(1_000, 10_000, () => 0);
    expect(spend.reserve(900)).toBe(true);
    spend.spent(900, 50);
    expect([meter.costMicroUsd(), spend.reserve(950), spend.reserve(1)]).toStrictEqual([50, true, false]);
  });
});
