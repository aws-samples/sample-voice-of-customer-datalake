import type { EvalCase } from './case.js';

/**
 * An eval case with nothing in it: one turn, an admin outside any workspace, no fixtures, no expectations, one
 * recorded answer; `overrides` names what a spec's case has of its own.
 */
export function bareCase(overrides: Partial<EvalCase> & Pick<EvalCase, 'id' | 'title' | 'page'>): EvalCase {
  return {
    admin: true, workspace: null, turns: ['go'],
    fixtures: { routes: {}, reviews: [], sourceRuns: {}, executed: {} },
    expect: { plan: false, autonomous: false, artifacts: [], quotes: 0, existing: false },
    recorded: [{ text: 'x' }],
    ...overrides,
  };
}
