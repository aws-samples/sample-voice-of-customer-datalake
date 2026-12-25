import { describe, expect, it } from 'vitest';
import { buildCatalogue } from '../tools/catalogue.js';
import { fakeDeps } from '../tools/test-fixtures.js';
import { catalogueArgsSchemaFor } from './catalogue-args.js';
import { errorKeys, PLAN_FIXTURES } from './plan-fixtures.js';
import { JOB_TOOLS, PLAN_LIMITS } from './schema.js';
import { validatePlan, type PlanValidationContext } from './validate.js';

const argsSchemaFor = catalogueArgsSchemaFor(buildCatalogue(fakeDeps()));
const withSchemas = (ctx: Omit<PlanValidationContext, 'argsSchemaFor'>): PlanValidationContext => ({ ...ctx, argsSchemaFor });
const VALID = PLAN_FIXTURES.filter((fixture) => fixture.valid);
const INVALID = PLAN_FIXTURES.filter((fixture) => !fixture.valid);
const STRUCTURAL = INVALID.filter((fixture) => !fixture.needs_args_schema);
const LITERAL = INVALID.filter((fixture) => fixture.needs_args_schema);

type FixtureStep = { id: string; produces?: string[]; write?: { tool?: string; args: Record<string, unknown> } };

/** The example plan with s6's personas scoped to the s1 connector's `source_platform`, s1 producing `s1Produces`. */
function scopedByConnector(plan: unknown, s1Produces: string[]): unknown {
  const steps = (plan as { steps: FixtureStep[] }).steps.map((step) => {
    if (step.id === 's1') return { ...step, produces: s1Produces };
    if (step.id !== 's6' || step.write === undefined) return step;
    return { ...step, write: { ...step.write, args: { ...step.write.args, sources: ['{{s1.source_platform}}'] } } };
  });
  return { ...(plan as object), steps };
}

describe('validatePlan over the shared fixtures', () => {
  it('loads the shared fixture set (positive control)', () => {
    expect(VALID.length).toBeGreaterThanOrEqual(2);
    expect(INVALID.length).toBeGreaterThanOrEqual(10);
  });

  it.each(VALID.map((fixture) => [fixture.name, fixture] as const))('accepts %s', (_name, fixture) => {
    expect(validatePlan(fixture.plan, withSchemas(fixture.ctx))).toMatchObject({ ok: true });
  });

  it.each(INVALID.map((fixture) => [fixture.name, fixture] as const))('rejects %s at the expected step and field', (_name, fixture) => {
    const result = validatePlan(fixture.plan, withSchemas(fixture.ctx));
    expect(result.ok).toBe(false);
    expect(result.ok ? [] : errorKeys(result.errors)).toStrictEqual(expect.arrayContaining(fixture.errors));
  });

  it.each(STRUCTURAL.map((fixture) => [fixture.name, fixture] as const))('rejects %s without any tool schema too', (_name, fixture) => {
    expect(validatePlan(fixture.plan, fixture.ctx).ok).toBe(false);
  });

  it.each(LITERAL.map((fixture) => [fixture.name, fixture] as const))('needs the tool schema to reject %s', (_name, fixture) => {
    expect(validatePlan(fixture.plan, fixture.ctx).ok).toBe(true);
  });
});

describe('validatePlan details', () => {
  const example = PLAN_FIXTURES.find((fixture) => fixture.name === 'valid-example');

  it('returns the parsed plan on success', () => {
    const result = example === undefined ? undefined : validatePlan(example.plan, withSchemas(example.ctx));
    expect(result?.ok === true ? result.plan.steps.map((step) => step.id) : []).toHaveLength(11);
  });

  it('reports a non-object as a shape error without a step', () => {
    const result = validatePlan('not a plan', { isAdmin: true, packsAllowed: ['core'] });
    expect(result.ok ? [] : result.errors.map((error) => error.step)).toStrictEqual([undefined]);
  });

  it('refuses a plan whose text is not valid Unicode', () => {
    const plan = { schema: 'voc-plan/1', goal: 'bad \uD800 text', steps: [{ id: 's1', pack: 'core', kind: 'think', title: 'T', think: { brief: 'b' } }] };
    const result = validatePlan(plan, { isAdmin: true, packsAllowed: ['core'] });
    expect(result.ok ? '' : result.errors[0]?.message).toContain('Unicode');
  });

  it('scopes a job to the source a connector step outputs, and only once that step declares it', () => {
    const ctx = withSchemas(example?.ctx ?? { isAdmin: true, packsAllowed: [] });
    const tools = (example?.plan as { steps: FixtureStep[] }).steps.filter((step) => ['s1', 's6'].includes(step.id)).map((step) => step.write?.tool);
    expect(tools).toStrictEqual(['create_app_connector', 'generate_personas']);
    const refused = validatePlan(scopedByConnector(example?.plan, ['app_config_id']), ctx);
    expect(refused.ok ? [] : refused.errors.map((error) => error.message))
      .toStrictEqual([expect.stringContaining('step s1 does not produce source_platform')]);
    expect(validatePlan(scopedByConnector(example?.plan, ['app_config_id', 'source_platform']), ctx).ok).toBe(true);
  });

  it('refuses a seventh step that starts a background job, naming the job tools, before the plan is approved', () => {
    const fixture = PLAN_FIXTURES.find((candidate) => candidate.name === 'invalid-seven-jobs');
    const result = fixture === undefined ? undefined : validatePlan(fixture.plan, withSchemas(fixture.ctx));
    expect(result?.ok === false ? result.errors : undefined).toStrictEqual([{
      field: 'steps',
      message: 'at most 6 steps that start a background job (run_source, run_scraper, run_agent, start_research, '
        + 'generate_personas, generate_document, build_prototype, merge_documents)',
    }]);
  });

  it('reports the jobs cap after the step-kind counts, as the Python mirror does', () => {
    const fixture = PLAN_FIXTURES.find((candidate) => candidate.name === 'invalid-seven-jobs');
    const plan = fixture?.plan as { steps: unknown[] } | undefined;
    const extra = { id: 's99', pack: 'core', kind: 'write', title: 'One write too many', write: { tool: 'create_project', args: { name: 'Extra' } } };
    const result = plan === undefined ? undefined : validatePlan({ ...plan, steps: [...plan.steps, extra] }, withSchemas(fixture?.ctx ?? { isAdmin: true, packsAllowed: [] }));
    expect(result?.ok === false ? result.errors.map((error) => error.message.split(' (')[0]) : undefined)
      .toStrictEqual(['at most 12 write steps', 'at most 6 steps that start a background job']);
  });

  it('fits the one-plan flow to the job and wait caps exactly, one import per kind of source', () => {
    const fixture = PLAN_FIXTURES.find((candidate) => candidate.name === 'valid-one-plan-three-imports');
    const result = fixture === undefined ? undefined : validatePlan(fixture.plan, withSchemas(fixture.ctx));
    const steps = result?.ok === true ? result.plan.steps : [];
    const jobs = steps.filter((step) => step.kind === 'write' && JOB_TOOLS.some((tool) => tool === step.write.tool));
    expect([jobs.length, steps.filter((step) => step.kind === 'wait').length]).toStrictEqual([PLAN_LIMITS.jobs, PLAN_LIMITS.waits]);
    const runs = steps.flatMap((step) => (step.kind === 'write' && step.write.tool === 'run_source' ? [step.write.args['source']] : []));
    expect(runs).toStrictEqual(['app_reviews_ios', 'app_reviews_android', 'web_reviews']);
  });

  it('allows a never-pre-approvable tool in a plan (it asks again at run time)', () => {
    const plan = {
      schema: 'voc-plan/1',
      goal: 'Remove the draft',
      steps: [{ id: 's1', pack: 'project', kind: 'write', title: 'Delete', write: { tool: 'delete_document', args: { project_id: 'p1', document_id: 'd1', reason: 'duplicate' } } }],
    };
    expect(validatePlan(plan, withSchemas({ isAdmin: false, packsAllowed: ['project'] })).ok).toBe(true);
  });
});
