/**
 * Every eval case (src/evals/cases.json) run through the real assistant loop on its recorded model: the recording is
 * a good run, so each keeps every rule that applies to it. This is the harness's free check (validate's opt-in step and
 * every vitest run): a case whose recording no longer passes the real tools' validation, or a rubric change that would
 * fail a good run, shows here.
 */
import { describe, expect, it } from 'vitest';
import { silenceConsole } from '../assistant/runtime/__fixtures__/harness.js';
import { loadCases } from './case.js';
import { score } from './rubric.js';
import { runCase } from './runner.js';

silenceConsole();

const CASES = loadCases();

describe('the eval cases on their recorded models', () => {
  it('are the six of slice 8, the build request whose lookup fails and the one with no categories', () => {
    expect(CASES.map((c) => c.id)).toStrictEqual([
      'in-a-workspace', 'one-source-ios', 'other-source-android', 'owner-two-apps', 'setup-exists', 'vaguer-ask',
      'plan-despite-failed-lookup', 'no-categories-asks-first',
    ]);
  });

  // One test over every case (a registered test must be one test the roadmap gate runs: '1 passed').
  it('each eval case keeps every rule that applies to it', async () => {
    for (const evalCase of CASES) {
      const transcript = await runCase(evalCase, { source: { kind: 'recorded' }, model: 'global.anthropic.claude-sonnet-5-5', clock: () => 0 });
      expect(transcript.runErrors, evalCase.id).toStrictEqual([]);
      expect(score(transcript, evalCase).filter((r) => r.applies && !r.pass), evalCase.id).toStrictEqual([]);
    }
  });
});
