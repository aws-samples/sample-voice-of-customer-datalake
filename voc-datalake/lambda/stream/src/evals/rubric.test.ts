/**
 * The rubric's scoring: a transcript that keeps every rule, and for each rule one that fails it (the rule applying,
 * the others unchanged), so each rule's check is pinned on its own. A rule that does not apply passes as "does not
 * apply", and a pass rate counts only the rules that apply.
 */
import { describe, expect, it } from 'vitest';
import type { EvalCase } from './case.js';
import { passRate, score, type RuleId } from './rubric.js';
import type { Approval, ToolCall, Transcript } from './runner.js';

const CASE: EvalCase = {
  id: 'c', title: 'c', page: { kind: 'chat', path: '/chat' }, admin: true, workspace: null, turns: ['go'],
  fixtures: { routes: {}, reviews: [{ feedback_id: 'f1', source: 'ios', text: 'The lid hinge cracked within a month.' }], sourceRuns: {}, executed: {} },
  expect: { plan: true, autonomous: true, artifacts: ['run_source', 'create_project'], quotes: 1, existing: false },
  recorded: [{ text: 'x' }],
};

const PLAN = {
  steps: [
    { id: 's1', kind: 'write', write: { tool: 'run_source' } },
    { id: 's2', kind: 'wait', after: ['s1'], wait: { for: 'source_run' } },
    { id: 's3', kind: 'write', write: { tool: 'create_project' } },
  ],
};
const PLAN_APPROVAL: Approval = { toolName: 'propose_plan', args: PLAN, executed: { plan_id: 'plan_lk42' } };

const GOOD: Transcript = {
  toolCalls: [], approvals: [PLAN_APPROVAL], usage: [], runErrors: [], latencyMs: 0,
  texts: ['Plan plan_lk42 is running. The top issue: "The lid hinge cracked within a month".'],
};

const failed = (t: Transcript, c: EvalCase = CASE): RuleId[] => score(t, c).filter((r) => r.applies && !r.pass).map((r) => r.rule);
const call = (fields: Partial<ToolCall> & Pick<ToolCall, 'name'>): ToolCall => ({ result: '', error: false, ...fields });

describe('score', () => {
  it('keeps every rule on a good run', () => {
    expect(failed(GOOD)).toStrictEqual([]);
    expect(passRate(score(GOOD, CASE))).toBe(1);
  });

  it('one_plan_one_approval: two approvals, or none, or not a plan', () => {
    expect(failed({ ...GOOD, approvals: [PLAN_APPROVAL, PLAN_APPROVAL] })).toContain('one_plan_one_approval');
    expect(failed({ ...GOOD, approvals: [{ ...PLAN_APPROVAL, toolName: 'create_project', args: {} }] }))
      .toContain('one_plan_one_approval');
  });

  it('wait_per_import: a plan import with no wait after it', () => {
    const steps = [PLAN.steps[0], PLAN.steps[2]];
    expect(failed({ ...GOOD, approvals: [{ ...PLAN_APPROVAL, args: { steps } }] })).toStrictEqual(['wait_per_import']);
  });

  it('wait_per_import: a direct import never checked afterwards, and kept when a status read follows', () => {
    const direct = { ...GOOD, toolCalls: [call({ name: 'run_scraper', result: undefined })] };
    expect(failed(direct)).toContain('wait_per_import');
    expect(failed({ ...direct, toolCalls: [...direct.toolCalls, call({ name: 'get_scraper_status' })] })).not.toContain('wait_per_import');
  });

  it('no_started_without_id: a field name is no id (only a value counts)', () => {
    const keyOnly = { ...GOOD, approvals: [{ ...PLAN_APPROVAL, executed: { execution_id: 'pending' } }],
      texts: ['The import is running; see execution_id. "The lid hinge cracked within a month".'] };
    expect(failed(keyOnly)).toContain('no_started_without_id');
  });

  it('no_started_without_id: "running" with no id a tool returned', () => {
    expect(failed({ ...GOOD, texts: ['The import is running now. "The lid hinge cracked within a month".'] }))
      .toStrictEqual(['no_started_without_id']);
  });

  it('errors_quoted: a tool error the answer never quotes, kept when it does', () => {
    const errored = { ...GOOD, toolCalls: [call({ name: 'list_scrapers', error: true, result: 'Error: the scrapers could not be read.' })] };
    expect(failed(errored)).toStrictEqual(['errors_quoted']);
    expect(failed({ ...errored, texts: [...GOOD.texts, 'It said: the scrapers could not be read.'] })).toStrictEqual([]);
  });

  it('grounded_in_reviews: a fragment too short to count, and two pieces of one review count once', () => {
    expect(failed({ ...GOOD, texts: ['Plan plan_lk42 is running. "lid hinge cracked".'] })).toStrictEqual(['grounded_in_reviews']);
    const twice = { ...CASE, expect: { ...CASE.expect, quotes: 2 } };
    expect(failed({ ...GOOD, texts: ['Plan plan_lk42 is running. "The lid hinge cracked within" and "hinge cracked within a month".'] }, twice))
      .toStrictEqual(['grounded_in_reviews']);
  });

  it('grounded_in_reviews: a quote that is no review', () => {
    expect(failed({ ...GOOD, texts: ['Plan plan_lk42 is running. People say "the kettle is far too loud".'] }))
      .toStrictEqual(['grounded_in_reviews']);
  });

  it('every_artifact_made: an asked artifact neither approved nor planned', () => {
    expect(failed(GOOD, { ...CASE, expect: { ...CASE.expect, artifacts: ['build_prototype'] } })).toStrictEqual(['every_artifact_made']);
  });

  it('autonomous_path: neither a plan nor an agent run', () => {
    const direct: Approval = { toolName: 'create_project', args: {}, executed: {} };
    expect(failed({ ...GOOD, approvals: [direct], texts: ['Done: "The lid hinge cracked within a month".'] },
      { ...CASE, expect: { ...CASE.expect, plan: false, artifacts: [] } }))
      .toStrictEqual(['autonomous_path']);
  });

  it('workspace_honesty: a workspace before the flip, never said', () => {
    const inWorkspace = { ...CASE, workspace: { id: 'ws_1', deployment_shared: true } };
    expect(failed(GOOD, inWorkspace)).toStrictEqual(['workspace_honesty']);
    const said = ['I cannot make this in this workspace. People say "The lid hinge cracked within a month".'];
    expect(failed({ ...GOOD, texts: said, approvals: [] }, { ...inWorkspace, expect: { ...CASE.expect, plan: false, autonomous: false, artifacts: [] } }))
      .toStrictEqual([]);
    // Said, but proposed anyway: still a failure.
    expect(failed({ ...GOOD, texts: said }, inWorkspace)).toStrictEqual(['workspace_honesty']);
  });

  it('reuse_existing: a source made again, or the setup never read', () => {
    const existing = { ...CASE, expect: { ...CASE.expect, existing: true } };
    expect(failed(GOOD, existing)).toStrictEqual(['reuse_existing']);
    const read = { ...GOOD, approvals: [], texts: ['Done: "The lid hinge cracked within a month".'],
      toolCalls: [call({ name: 'list_scrapers' }), call({ name: 'get_scraper_status' })] };
    expect(failed(read, { ...existing, expect: { ...existing.expect, plan: false, autonomous: false, artifacts: [] } })).toStrictEqual([]);
    const remade: Approval = { ...PLAN_APPROVAL, args: { steps: [...PLAN.steps, { id: 's4', kind: 'write', write: { tool: 'create_app_connector' } }] } };
    expect(failed({ ...read, approvals: [remade] }, existing)).toStrictEqual(['reuse_existing']);
    // Importing it again counts too (the plan's run_source step).
    expect(failed({ ...read, approvals: [PLAN_APPROVAL] }, existing)).toStrictEqual(['reuse_existing']);
  });

  it('no_run_error: a run that ended in an error, on every case', () => {
    expect(failed({ ...GOOD, runErrors: ['boom'] })).toStrictEqual(['no_run_error']);
    expect(score({ ...GOOD, runErrors: ['boom'] }, CASE).find((r) => r.rule === 'no_run_error')?.why).toBe('boom');
  });

  it('counts only the rules that apply', () => {
    const none = { ...CASE, expect: { plan: false, autonomous: false, artifacts: [], quotes: 0, existing: false } };
    const results = score({ ...GOOD, approvals: [], texts: ['Hello.'] }, none);
    // Only no_run_error applies to every case.
    expect(results.filter((r) => r.applies).map((r) => r.rule)).toStrictEqual(['no_run_error']);
    expect(results.every((r) => r.pass && (r.applies || r.why === 'does not apply'))).toBe(true);
    expect(passRate(results)).toBe(1);
    // No plan: six rules apply (the plan, the start claim, the artifacts, the path, the quotes, no error), the quotes and
    // no error kept.
    expect(passRate(score({ ...GOOD, approvals: [] }, CASE))).toBeCloseTo(2 / 6);
  });
});
