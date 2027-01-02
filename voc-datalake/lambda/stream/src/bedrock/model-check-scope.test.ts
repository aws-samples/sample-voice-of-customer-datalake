/**
 * What the stream's model check does not reach: the chat's sub-calls (consult_personas, the persona round, the focus
 * group) keep the model the turn settled on, with no walk of their own, so a model the check refuses is never asked by
 * them while the run's walk moved off it. (The plan step's agent_worker walk and refusal: plan-step's
 * run-step.model-check.test.ts.)
 */
import { describe, expect, it } from 'vitest';

describe('the model check\'s reach in the stream package', () => {
  it('keeps the chat\'s sub-calls on the turn\'s model, with no walk of their own', () => {
    const sources = import.meta.glob<string>(
      '../assistant/{tools/server/consult-personas,runtime/persona-round,runtime/focus-group}.ts',
      { eager: true, query: '?raw', import: 'default' });
    expect(Object.keys(sources)).toHaveLength(3);
    for (const [path, source] of Object.entries(sources)) {
      expect([path, /\b(?:fallbackChain|checkedChain|orderForAttempt|checkVerdicts)\b/.test(source)])
        .toStrictEqual([path, false]);
      expect([path, /ctx\.modelId/.test(source)]).toStrictEqual([path, true]);
    }
  });
});
