import { describe, expect, it } from 'vitest';
import { clientToolLookup, fakeContext, fakeDeps } from '../tools/test-fixtures.js';
import { CASE_ENV } from './write-request-fixtures.js';
import { ALL, fixture } from './plan-rule-fixtures.js';
import { withPlanPersonas } from './plan-personas.js';
import { planSchema, type VocPlan } from './schema.js';
import { validatePlan } from './validate.js';
import { buildWriteRequest } from './write-requests.js';

/** The one-plan recipe (valid-example.json): personas s6, their wait s7, then the PR/FAQ s8 naming no personas. */
function example(): VocPlan {
  return planSchema.parse(fixture('valid-example'));
}

function argsOf(plan: VocPlan, id: string): Readonly<Record<string, unknown>> {
  const step = plan.steps.find((candidate) => candidate.id === id);
  if (step?.kind !== 'write') throw new Error(`no write step ${id}`);
  return step.write.args;
}

function withDocumentAt(plan: VocPlan, after: string[], args: Record<string, unknown> = {}): VocPlan {
  return { ...plan, steps: plan.steps.map((step) => (step.id === 's8' && step.kind === 'write'
    ? { ...step, after, write: { ...step.write, args: { ...step.write.args, ...args } } } : step)) };
}

describe('withPlanPersonas', () => {
  it("the PR/FAQ after the plan's personas job is written for the project's personas", () => {
    const wired = withPlanPersonas(example());
    expect(argsOf(wired, 's8').all_personas).toBe(true);
    const request = buildWriteRequest('generate_document', argsOf(wired, 's8'), CASE_ENV);
    expect(request.body).toMatchObject({
      data_sources: { feedback: true, personas: true, documents: false, research: false },
      selected_persona_ids: [],
    });
  });

  it('the wired plan is still valid as the card shows it, its other steps unchanged', () => {
    const plan = example();
    const wired = withPlanPersonas(plan);
    expect(validatePlan(wired, ALL).ok).toBe(true);
    expect(wired.steps.filter((step) => step.id !== 's8')).toStrictEqual(plan.steps.filter((step) => step.id !== 's8'));
  });

  it('a plan with no personas step is unchanged', () => {
    const plan = example();
    const without = { ...plan, steps: plan.steps.filter((step) => step.id !== 's6' && step.id !== 's7')
      .map((step) => (step.id === 's8' ? { ...step, after: ['s5'] } : step)) };
    expect(withPlanPersonas(without)).toStrictEqual(without);
  });

  it("a document not after the personas' wait is unchanged (the personas are not made yet)", () => {
    const early = withDocumentAt(example(), ['s6']);
    expect(argsOf(withPlanPersonas(early), 's8').all_personas).toBeUndefined();
  });

  it('a PRD is wired too', () => {
    const prd = withDocumentAt(example(), ['s7'], { doc_type: 'prd' });
    expect(argsOf(withPlanPersonas(prd), 's8')).toMatchObject({ doc_type: 'prd', all_personas: true });
  });

  it("an existing project's document is unchanged: its older personas are not the plan's", () => {
    const plan = example();
    const literal = { ...plan, steps: plan.steps.map((step) => {
      if (step.kind === 'write' && (step.id === 's6' || step.id === 's8')) {
        const args = { ...step.write.args, project_id: 'proj_1', ...(step.id === 's8' ? { doc_type: 'prd' } : {}) };
        return { ...step, write: { ...step.write, args } };
      }
      if (step.kind !== 'wait' || step.id !== 's7') return step;
      return { ...step, wait: { ...step.wait, project_id: 'proj_1' } };
    }) } as VocPlan;
    expect(argsOf(withPlanPersonas(literal), 's8').all_personas).toBeUndefined();
  });

  it('a document that names its personas keeps them', () => {
    const named = withDocumentAt(example(), ['s7'], { persona_ids: ['pe_1'] });
    expect(argsOf(withPlanPersonas(named), 's8')).toStrictEqual(argsOf(named, 's8'));
  });

  it("the model's flag on an existing project's document is dropped before the card", () => {
    const plan = example();
    const existing = { ...plan, steps: plan.steps.map((step) => (step.id === 's8' && step.kind === 'write'
      ? { ...step, write: { ...step.write, args: { ...step.write.args, project_id: 'proj_1', all_personas: true } } }
      : step)) };
    expect(argsOf(withPlanPersonas(existing), 's8')).not.toHaveProperty('all_personas');
  });

  it("the model's flag where no personas step comes first is dropped", () => {
    const plan = example();
    const without = { ...plan, steps: plan.steps.filter((step) => step.id !== 's6' && step.id !== 's7')
      .map((step) => (step.id === 's8' && step.kind === 'write'
        ? { ...step, after: ['s5'], write: { ...step.write, args: { ...step.write.args, all_personas: true } } }
        : step)) };
    expect(argsOf(withPlanPersonas(without), 's8')).not.toHaveProperty('all_personas');
  });

  it("the model's false where the condition holds is the plan's true", () => {
    const own = withDocumentAt(example(), ['s7'], { all_personas: false });
    expect(argsOf(withPlanPersonas(own), 's8').all_personas).toBe(true);
  });

  it('named personas drop a flag beside them: the ids are the selection', () => {
    const named = withDocumentAt(example(), ['s7'], { persona_ids: ['pe_1'], all_personas: true });
    expect(argsOf(withPlanPersonas(named), 's8')).toMatchObject({ persona_ids: ['pe_1'] });
    expect(argsOf(withPlanPersonas(named), 's8')).not.toHaveProperty('all_personas');
  });

  it("a document after another job's wait is unchanged", () => {
    const plan = example();
    const research = { ...plan, steps: plan.steps.map((step) => (step.id === 's6' && step.kind === 'write'
      ? { ...step, write: { tool: 'start_research', args: { project_id: step.write.args.project_id, question: 'Q' } } }
      : step)) };
    expect(argsOf(withPlanPersonas(research), 's8').all_personas).toBeUndefined();
  });

  it('a document of another project the plan creates is not written for these personas', () => {
    const plan = withDocumentAt(example(), ['s7', 's12'], { project_id: '{{s12.project_id}}' });
    const second = { id: 's12', pack: 'core', kind: 'write', title: 'Create a second project',
      write: { tool: 'create_project', args: { name: 'Second' } }, produces: ['project_id'] } as const;
    const other = { ...plan, steps: [...plan.steps, second] } as VocPlan;
    expect(argsOf(withPlanPersonas(other), 's8').all_personas).toBeUndefined();
  });
});

describe('propose_plan', () => {
  it('sends the card the wired plan', () => {
    const tool = clientToolLookup(fakeDeps())('propose_plan');
    const validation = tool.validate(fixture('valid-example'), fakeContext('home', {}, { isAdmin: true }));
    expect(validation.ok && argsOf(planSchema.parse(validation.args), 's8').all_personas).toBe(true);
  });
});

describe('a direct generate_document call', () => {
  const base = { project_id: 'p1', doc_type: 'prfaq', title: 'T', feature_idea: 'I' };

  it("drops the model's all_personas before its card", () => {
    const validation = clientToolLookup(fakeDeps())('generate_document').validate(
      { ...base, all_personas: true, persona_ids: [] }, fakeContext('home', {}, { isAdmin: true }));
    expect(validation.ok ? validation.args : validation.error).toStrictEqual({ ...base, persona_ids: [] });
  });

  it("keeps the flag in a plan step's arguments, which propose_plan approved", () => {
    const schema = clientToolLookup(fakeDeps())('generate_document').argsSchema;
    expect(schema?.parse({ ...base, all_personas: true })).toMatchObject({ all_personas: true });
  });
});

describe('generate_document requests', () => {
  it('all_personas turns personas on with none named; named ids are the selection', () => {
    const base = { project_id: 'p1', doc_type: 'prfaq', title: 'T', feature_idea: 'I' };
    const sources = (args: Record<string, unknown>) => (buildWriteRequest('generate_document', { ...base, ...args },
      CASE_ENV).body as { data_sources: { personas: boolean } }).data_sources.personas;
    expect([sources({}), sources({ all_personas: true }), sources({ all_personas: false }),
      sources({ persona_ids: ['pe_1'] })]).toStrictEqual([false, true, false, true]);
  });
});
