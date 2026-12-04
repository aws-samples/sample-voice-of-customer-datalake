/**
 * The owner's request (import a company's reviews, find the top issue, make a project with personas, a PR/FAQ and a
 * prototype for it) is ONE plan with one approval: the guidance says how it is built (a connector per app or page,
 * one import per kind of source, since run_source imports every configured app or page of its kind), how much fits the
 * plan's caps, that a connector's run inside a plan needs no approval of its own, that the plan has no PRD and says so
 * (the methodology), and that the plan's choosing step reads the new sources with list_feedback (which reads exactly
 * one source). The plan it describes is the shared fixture valid-one-plan-three-imports.json, which every validator
 * accepts at the caps.
 */
import { describe, expect, it } from 'vitest';
import { TOOL_PACKS } from '../contract.js';
import { PLAN_LIMITS } from '../plan/schema.js';
import { buildCatalogue } from './catalogue.js';
import { buildToolGuidance, ONE_PLAN_CONNECTORS, ONE_PLAN_RUNS } from './guidance.js';
import { toolsetOf } from './registry.js';
import { fakeDeps } from './test-fixtures.js';

const guidance = buildToolGuidance(toolsetOf([...TOOL_PACKS], buildCatalogue(fakeDeps())));
const lines = guidance.split('\n');
const onePlan = lines.find((line) => line.startsWith('- Import, analyse and build in ONE plan, one approval'));

describe('the one-plan guidance', () => {
  it('builds a connector per app or page, a run and a wait per kind of source, one choosing step, then the jobs with waits', () => {
    expect(onePlan).toBeDefined();
    const order = ['create_app_connector', 'ONE run_source {source: <kind>} after all its connectors', 'source_run wait',
      'choose_from', 'create_project', 'generate_personas', 'generate_document prfaq', 'build_prototype', 'project_job wait'];
    const at = order.map((name) => onePlan?.indexOf(name) ?? -1);
    expect(at.every((index) => index >= 0)).toBe(true);
    expect(at).toStrictEqual([...at].sort((a, b) => a - b));
    expect(onePlan).toContain('which imports every configured app or page of that kind: title it for its kind');
  });

  it('names as many imports and connectors as the four caps leave after the three generation jobs', () => {
    expect(ONE_PLAN_RUNS).toBe(3);
    expect(ONE_PLAN_CONNECTORS).toBe(5);
    expect(onePlan).toContain(`leave room for ${ONE_PLAN_RUNS} imports and ${ONE_PLAN_CONNECTORS} connectors`);
    expect(onePlan).toContain('Never split such a request into several plans or approval cards.');
  });

  it('fits that room to the caps: a run and a wait per import, three jobs with a wait each, two more steps', () => {
    expect(ONE_PLAN_CONNECTORS + 2 * ONE_PLAN_RUNS + 2 * 3 + 2).toBeLessThanOrEqual(PLAN_LIMITS.steps);
    expect(ONE_PLAN_CONNECTORS + ONE_PLAN_RUNS + 3 + 1).toBe(PLAN_LIMITS.writes);
    expect(ONE_PLAN_RUNS + 3).toBe(Math.min(PLAN_LIMITS.jobs, PLAN_LIMITS.waits));
  });

  it('says the plan leaves out the PRD and offers it afterwards', () => {
    expect(onePlan).toContain('The plan has no PRD');
    expect(onePlan).toContain('say so when you propose it and offer one afterwards');
  });

  it('points the choosing step and every reading of one source to list_feedback', () => {
    expect(onePlan).toContain('read each new source with list_feedback {source}');
    expect(lines.find((line) => line.startsWith('- Counts, trends and distributions'))).toContain('list_feedback {source}');
  });

  it('never says a connector run is a step the user approves on its own', () => {
    expect(guidance).not.toMatch(/approves on its own|separate step: offer/);
    expect(lines.find((line) => line.startsWith('- A connector exists only once'))).toContain('In a plan, its import is a run_source');
  });
});
