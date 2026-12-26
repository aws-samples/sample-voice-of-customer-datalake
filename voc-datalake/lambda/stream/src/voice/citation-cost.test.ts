import { afterEach, describe, expect, it, vi } from 'vitest';

import { THINKING_HEADROOM_TOKENS } from '../bedrock/answer-text.js';
import { MODEL_PRICES } from '../bedrock/token-prices.js';
import { CitationBudget, citationPrice, microUsdOf, worstCaseTokens } from './citation-cost.js';
import { Meter, pricesFor } from './meter.js';

const SONNET = 'global.anthropic.claude-sonnet-5-5';
const FABLE = MODEL_PRICES['global.anthropic.claude-fable-5-2'];

afterEach(() => {
  vi.unstubAllEnvs();
});

describe('citationPrice (8.00.00)', () => {
  it('is the listed model\'s own figure', () => {
    expect(citationPrice(SONNET)).toStrictEqual(MODEL_PRICES[SONNET]);
  });

  it('is the dearest listed figure for a model with none, or one sent under another inference scope', () => {
    vi.stubEnv('BEDROCK_INFERENCE_SCOPE', '');
    expect(citationPrice('global.anthropic.claude-haiku-4-5-20251001-v1:0')).toStrictEqual(FABLE);
    vi.stubEnv('BEDROCK_INFERENCE_SCOPE', 'eu');
    expect(citationPrice(SONNET)).toStrictEqual(FABLE);
  });
});

describe('microUsdOf and worstCaseTokens', () => {
  it('prices tokens in micro-dollars, rounded up', () => {
    const price = citationPrice(SONNET);
    expect([
      microUsdOf(price, { inputTokens: 1_000, outputTokens: 100, cacheReadTokens: 10, cacheWriteTokens: 0 }),
      microUsdOf(price, { inputTokens: 1, outputTokens: 0, cacheReadTokens: 1, cacheWriteTokens: 0 }),
    ]).toStrictEqual([1_000 * 2 + 100 * 10 + 1, 3]);
  });

  it('takes every prompt byte (UTF-8: Ü and ï two each) for a token and the whole output allowance, thinking included', () => {
    expect(worstCaseTokens(SONNET, 'Sys', 'Ünï', 120)).toStrictEqual({
      inputTokens: 3 + 5, outputTokens: 120 + THINKING_HEADROOM_TOKENS, cacheReadTokens: 0, cacheWriteTokens: 0,
    });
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
