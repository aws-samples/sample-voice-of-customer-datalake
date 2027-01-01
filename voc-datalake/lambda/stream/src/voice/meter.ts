/**
 * What a voice session costs, from Nova Sonic's own usage (S-15 findings 6.2): each stream's last `usageEvent`
 * totals (speech and text, in and out), summed over every stream of the session (a rollover opens another), priced
 * per model and region at the AWS Price List's figures, read 2026-11-21 (USD per 1,000 tokens).
 *
 * A region the list has no figure for (ap-northeast-1, read nowhere) is priced at the dearest figure listed for the
 * model, part by part: an estimate errs high, never low. The cost is an estimate for the person's live display and
 * the budget's record; the daily cost rollup prices nothing itself (lambda/shared/model_prices.py). Since 8.00.00 the
 * cost also holds the session's citation calls (`addCall`), which their own `bedrock_usage` lines log apart; `tokens`
 * stays Nova Sonic's alone (the transcript job logs them as the voice model's). The citation calls' tokens are kept
 * apart too (`addCallTokens`, `citationUsage`: the session row's `citation_usage`, 8.00.00), because the relay's own
 * lines are counted to no workspace and its log group is not one the cost rollup reads: the transcript job logs them
 * as `Converse` lines under the session's workspace (shared/voice_citation_usage.py).
 */
import type { CallTokens } from '../bedrock/answer-text.js';
import type { TokenTotals } from './sonic-events.js';

type Prices = Readonly<TokenTotals>;

const PRICES: Readonly<Record<string, Readonly<Record<string, Prices>>>> = {
  'amazon.nova-2-5-sonic': {
    'us-west-2': { speech_in: 0.0031832, speech_out: 0.0127329, text_in: 0.000319, text_out: 0.002651 },
    'us-east-1': { speech_in: 0.003, speech_out: 0.012, text_in: 0.00033, text_out: 0.00275 },
    'eu-north-1': { speech_in: 0.0033266, speech_out: 0.0133066, text_in: 0.000363, text_out: 0.002992 },
  },
  'amazon.nova-2-sonic-v1:0': {
    'us-west-2': { speech_in: 0.003, speech_out: 0.012, text_in: 0.000319, text_out: 0.002651 },
    'us-east-1': { speech_in: 0.003, speech_out: 0.012, text_in: 0.00033, text_out: 0.00275 },
    'eu-north-1': { speech_in: 0.00291, speech_out: 0.01165, text_in: 0.000363, text_out: 0.002992 },
  },
};

const PARTS = ['speech_in', 'speech_out', 'text_in', 'text_out'] as const;
const ZERO: TokenTotals = { speech_in: 0, speech_out: 0, text_in: 0, text_out: 0 };
/** Micro-dollars per dollar, and per US cent. */
const MICRO = 1_000_000;
const MICRO_PER_CENT = 10_000;
const TOKENS_PER_PRICE = 1000;

/** Each part's dearest figure over `table`'s regions. */
function dearest(table: Readonly<Record<string, Prices>>): Prices {
  const listed = Object.values(table);
  return { ...ZERO, ...Object.fromEntries(PARTS.map((part) => [part, Math.max(0, ...listed.map((one) => one[part]))])) };
}

/** The prices of `modelId` in `region` (the synth allows only the two models listed; any other is priced as 2.5). */
export function pricesFor(modelId: string, region: string): Prices {
  const table = PRICES[modelId] ?? PRICES['amazon.nova-2-5-sonic'] ?? {};
  return table[region] ?? dearest(table);
}

function sum(a: TokenTotals, b: TokenTotals): TokenTotals {
  return { speech_in: a.speech_in + b.speech_in, speech_out: a.speech_out + b.speech_out,
    text_in: a.text_in + b.text_in, text_out: a.text_out + b.text_out };
}

/** The tokens a session's answered citation calls to one model spent (the session row's `citation_usage` entries:
 *  LOCKSTEP with lambda/shared/voice_citation_usage.py `CITATION_FIELDS`). */
export interface CitationUsage {
  model_id: string;
  calls: number;
  input_tokens: number;
  output_tokens: number;
  cache_read_tokens: number;
  cache_write_tokens: number;
}

/** A model with no call yet. */
const NO_CALLS: Omit<CitationUsage, 'model_id'> = {
  calls: 0, input_tokens: 0, output_tokens: 0, cache_read_tokens: 0, cache_write_tokens: 0,
};

/** A token count as a call answered it: a finite positive number, else 0. */
const counted = (value: number): number => (Number.isFinite(value) && value > 0 ? Math.floor(value) : 0);

/** The session's usage: the last totals of each of its streams, and (8.00.00) the cost of the text-model calls it made
 *  beside them (a persona turn's citations, citation-cost.ts), so the session's cost cap and the month's row count
 *  them too, and those calls' tokens by model. */
export class Meter {
  private readonly byStream = new Map<number, TokenTotals>();
  private readonly byCallModel = new Map<string, CitationUsage>();
  private callsMicroUsd = 0;

  constructor(private readonly prices: Prices) {}

  /** A stream's `usageEvent` totals (cumulative for that stream: the last one wins). */
  record(stream: number, totals: TokenTotals): void {
    this.byStream.set(stream, totals);
  }

  tokens(): TokenTotals {
    return [...this.byStream.values()].reduce(sum, ZERO);
  }

  /** A text-model call's cost in micro-dollars (a negative or fractional one counted as 0 or rounded up). */
  addCall(microUsd: number): void {
    this.callsMicroUsd += Math.max(0, Math.ceil(microUsd));
  }

  /** The tokens an answered text-model call to `modelId` spent (a call that failed or timed out answers none: an
   *  undercount, never a guess, as the stream's own usage lines). */
  addCallTokens(modelId: string, tokens: CallTokens): void {
    const before = this.byCallModel.get(modelId) ?? { model_id: modelId, ...NO_CALLS };
    this.byCallModel.set(modelId, {
      model_id: modelId, calls: before.calls + 1,
      input_tokens: before.input_tokens + counted(tokens.inputTokens),
      output_tokens: before.output_tokens + counted(tokens.outputTokens),
      cache_read_tokens: before.cache_read_tokens + counted(tokens.cacheReadTokens),
      cache_write_tokens: before.cache_write_tokens + counted(tokens.cacheWriteTokens),
    });
  }

  /** The answered text-model calls' tokens, one entry per model, in the order each was first called. */
  citationUsage(): CitationUsage[] {
    return [...this.byCallModel.values()].map((usage) => ({ ...usage }));
  }

  /** The cost in micro-dollars: Nova Sonic's tokens, rounded, and the calls beside them. */
  costMicroUsd(): number {
    const tokens = this.tokens();
    const sonic = Math.round(PARTS.reduce((total, part) => total + tokens[part] * this.prices[part], 0) * MICRO / TOKENS_PER_PRICE);
    return sonic + this.callsMicroUsd;
  }
}

/** Micro-dollars as US cents, to two decimals (the live display). */
export function centsOf(microUsd: number): number {
  return Math.round(microUsd / MICRO_PER_CENT * 100) / 100;
}
