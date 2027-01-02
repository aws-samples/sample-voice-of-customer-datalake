/**
 * propose_plan against the 8.00.00 live run (three demo workspaces, log ISSUES 4-6):
 *
 * 4. The first propose_plan failed in 3 of 3 conversations on a step title over 120 characters, refused with zod's
 *    bare "Too big". The limit is now in the tool's step schema and the plan rules, and the refusal names the step,
 *    the field, the limit and the title's length, so one retry fixes it.
 * 5. A plan declared `document_id` on generate_document (it answers a job id) for a later build_prototype; it passed
 *    proposal. It is refused now, naming the wait that records the document.
 * 6. Every plan's PRD said "made without a PR/FAQ: it was not selected": no step could name the PR/FAQ. A PRD after the
 *    plan's PR/FAQ now reads it (`document_ids` its wait's `document_id`), set before the card.
 */
import { describe, expect, it } from 'vitest';
import { PLAN_FIELD_LIMITS, planSchema, type VocPlan } from '../../plan/schema.js';
import { fixture, withoutDocumentWiring } from '../../plan/plan-rule-fixtures.js';
import { CASE_ENV } from '../../plan/write-request-fixtures.js';
import { buildWriteRequest } from '../../plan/write-requests.js';
import { clientToolLookup, fakeContext, fakeDeps, serverTool } from '../test-fixtures.js';

const admin = fakeContext('home', {}, { isAdmin: true });
const proposePlan = clientToolLookup(fakeDeps())('propose_plan');

function validated(raw: unknown): VocPlan {
  const result = proposePlan.validate(raw, admin);
  if (!result.ok) throw new TypeError(result.error);
  return planSchema.parse(result.args);
}

function stepOf(plan: VocPlan, id: string): VocPlan['steps'][number] | undefined {
  return plan.steps.find((step) => step.id === id);
}

describe('issue 4: a step title over the limit', () => {
  const long = 'Generate personas from the Amazon Shopping iOS and Android reviews about locked accounts, refunds and '
    + 'delivery tracking problems';

  it('is refused with the step, the field, the limit and its length', () => {
    const plan = planSchema.parse(fixture('valid-example'));
    const raw = { ...plan, steps: plan.steps.map((step) => (step.id === 's6' ? { ...step, title: long } : step)) };
    const result = proposePlan.validate(raw, admin);
    expect(result.ok).toBe(false);
    const error = result.ok ? '' : result.error;
    expect(error).toContain('"step":"s6","field":"title"');
    expect(error).toContain(`the step title must be 1-${PLAN_FIELD_LIMITS.titleChars} characters (it has ${long.length})`);
  });

  it('is in the tool schema the model reads, and in the plan rules', async () => {
    const steps: unknown = proposePlan.spec.toolSpec?.inputSchema?.json;
    expect(steps).toMatchObject({ properties: { steps: { items: { properties: { title: { maxLength: PLAN_FIELD_LIMITS.titleChars } } } } } });
    expect(JSON.stringify(steps)).toContain(`at most ${PLAN_FIELD_LIMITS.titleChars} characters`);
    const rules = (await serverTool(fakeDeps(), 'plan_catalogue').execute({}, admin)).content;
    expect(rules).toContain(`A title is a short label of at most ${PLAN_FIELD_LIMITS.titleChars} characters`);
  });
});

describe('issue 5: an output the step never records', () => {
  it('is refused at proposal, naming the wait that records the document', () => {
    const result = proposePlan.validate(fixture('invalid-document-id-on-a-document-job-write'), admin);
    expect(result.ok).toBe(false);
    expect(result.ok ? '' : result.error).toContain('"step":"s5","field":"produces","message":"generate_document does not produce '
      + 'document_id: it produces job_id; the document its job writes is the document_id of the project_job wait');
  });

  it('the plan rules list what each write and wait records', async () => {
    const rules = (await serverTool(fakeDeps(), 'plan_catalogue').execute({}, admin)).content;
    expect(rules).toContain('generate_document (job_id)');
    expect(rules).toContain('project_job (status, document_id)');
    expect(rules).not.toContain('Outputs a write produces:');
  });
});

describe('issue 6: the PRD of a plan builds on its PR/FAQ', () => {
  /** The one-plan fixture as the model wrote it in the live run: no document wiring. */
  const unwired = () => withoutDocumentWiring('valid-one-plan-three-imports');

  it('propose_plan wires the PRD to the PR/FAQ wait\u2019s document before the card', () => {
    const plan = validated(unwired());
    expect(stepOf(plan, 's16')?.produces).toStrictEqual(['document_id']);
    const prd = stepOf(plan, 's17');
    expect(prd?.kind === 'write' ? prd.write.args.document_ids : undefined).toStrictEqual(['{{s16.document_id}}']);
    expect(stepOf(plan, 's18')?.produces).toBeUndefined();
  });

  it('the wired PRD request reads the PR/FAQ: documents on, the PR/FAQ selected', () => {
    const prd = stepOf(validated(unwired()), 's17');
    const args = prd?.kind === 'write' ? { ...prd.write.args, project_id: 'p1', document_ids: ['prfaq_ab12'] } : {};
    expect(buildWriteRequest('generate_document', args, CASE_ENV).body).toMatchObject({
      data_sources: { documents: true, research: true }, selected_document_ids: ['prfaq_ab12'],
    });
  });

  it('a plan the model already wired keeps its wiring as written', () => {
    const wiring = (plan: VocPlan) => plan.steps.map((step) => (step.kind === 'write'
      ? [step.id, step.write.args.document_ids, step.write.args.source_prfaq_id, step.write.args.source_prd_id]
      : [step.id, step.produces]));
    const plan = planSchema.parse(fixture('valid-one-plan-three-imports'));
    expect(wiring(validated(plan))).toStrictEqual(wiring(plan));
  });
});
