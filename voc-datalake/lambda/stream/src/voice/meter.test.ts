import { describe, expect, it } from 'vitest';

import { centsOf, Meter, pricesFor } from './meter.js';

describe('pricesFor', () => {
  it('reads the model\'s figures in its region', () => {
    expect(pricesFor('amazon.nova-2-5-sonic', 'us-west-2')).toStrictEqual({ speech_in: 0.0031832, speech_out: 0.0127329, text_in: 0.000319, text_out: 0.002651 });
  });

  it('prices a region with no figure at the dearest listed, part by part, and another model as 2.5', () => {
    expect(pricesFor('amazon.nova-2-sonic-v1:0', 'ap-northeast-1')).toStrictEqual({ speech_in: 0.003, speech_out: 0.012, text_in: 0.000363, text_out: 0.002992 });
    expect(pricesFor('amazon.other', 'us-east-1')).toStrictEqual(pricesFor('amazon.nova-2-5-sonic', 'us-east-1'));
  });
});

describe('Meter', () => {
  it('keeps each stream\'s last totals and sums the streams', () => {
    const meter = new Meter(pricesFor('amazon.nova-2-5-sonic', 'us-west-2'));
    meter.record(0, { speech_in: 10, speech_out: 0, text_in: 0, text_out: 0 });
    meter.record(0, { speech_in: 157, speech_out: 143, text_in: 953, text_out: 41 });
    meter.record(1, { speech_in: 3, speech_out: 7, text_in: 0, text_out: 0 });
    expect(meter.tokens()).toStrictEqual({ speech_in: 160, speech_out: 150, text_in: 953, text_out: 41 });
  });

  it('prices the tokens in micro-dollars (the spike\'s probe: about a third of a cent)', () => {
    const meter = new Meter(pricesFor('amazon.nova-2-5-sonic', 'us-west-2'));
    meter.record(0, { speech_in: 157, speech_out: 143, text_in: 953, text_out: 41 });
    expect(meter.costMicroUsd()).toBe(2733);
    expect(centsOf(meter.costMicroUsd())).toBeCloseTo(0.27, 6);
  });
});

describe('Meter\'s calls beside Nova Sonic (8.00.00: the citation calls)', () => {
  it('adds each call\'s cost to the session\'s, never to its Nova Sonic tokens', () => {
    const meter = new Meter(pricesFor('amazon.nova-2-5-sonic', 'us-west-2'));
    meter.record(0, { speech_in: 157, speech_out: 143, text_in: 953, text_out: 41 });
    meter.addCall(5100);
    meter.addCall(299.2);
    expect([meter.costMicroUsd(), meter.tokens()]).toStrictEqual([
      2733 + 5100 + 300, { speech_in: 157, speech_out: 143, text_in: 953, text_out: 41 }]);
  });

  it('counts a negative call as nothing', () => {
    const meter = new Meter(pricesFor('amazon.nova-2-5-sonic', 'us-west-2'));
    meter.addCall(-40);
    expect(meter.costMicroUsd()).toBe(0);
  });

  it('sums the answered calls\' tokens by model, in first-call order, never in the cost or the Nova Sonic tokens (stream-04)', () => {
    const meter = new Meter(pricesFor('amazon.nova-2-5-sonic', 'us-west-2'));
    meter.addCallTokens('model-a', { inputTokens: 100, outputTokens: 20, cacheReadTokens: 3, cacheWriteTokens: 4 });
    meter.addCallTokens('model-b', { inputTokens: 7, outputTokens: Number.NaN, cacheReadTokens: -2, cacheWriteTokens: 1.9 });
    meter.addCallTokens('model-a', { inputTokens: 50, outputTokens: 5, cacheReadTokens: 0, cacheWriteTokens: 0 });
    expect([meter.citationUsage(), meter.costMicroUsd(), meter.tokens().text_in]).toStrictEqual([[
      { model_id: 'model-a', calls: 2, input_tokens: 150, output_tokens: 25, cache_read_tokens: 3, cache_write_tokens: 4 },
      { model_id: 'model-b', calls: 1, input_tokens: 7, output_tokens: 0, cache_read_tokens: 0, cache_write_tokens: 1 },
    ], 0, 0]);
  });
});
