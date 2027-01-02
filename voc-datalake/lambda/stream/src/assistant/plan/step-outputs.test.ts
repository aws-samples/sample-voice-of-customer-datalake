/**
 * A plan step declares only an output it records (step-outputs.ts; the 8.00.00 live run: the Just Eat plan declared
 * `document_id` on `generate_document`, which answers a job id, used it in `build_prototype`, passed proposal and
 * approval and failed at run time with "An earlier step did not record s7.document_id, s5.document_id").
 *
 * The catalogue is held against `extractOutputs` on an answer of each route's shape (the handlers' return values:
 * api/projects.py, projects_handler.py, memory_handler.py, agents_handler.py, scrapers_handler.py,
 * integrations_handler.py), so it lists exactly what a step records.
 */
import { describe, expect, it } from 'vitest';
import { ALL, errorsOf, fixture } from './plan-rule-fixtures.js';
import { JOB_TOOLS, PLAN_WAIT_KINDS, planSchema } from './schema.js';
import { DOCUMENT_JOB_TOOLS, WAIT_OUTPUTS, WRITE_OUTPUTS } from './step-outputs.js';
import { validatePlan } from './validate.js';
import { PLAN_STEP_WRITE_TOOLS, extractOutputs } from './write-requests.js';

const byName = (a: string, b: string) => a.localeCompare(b);
const job = { success: true, job_id: 'job_1', status: 'pending', message: 'Started.' };
const memory = { memory: { memory_id: 'mem_1', statement: 'x' } };
const agent = { agent: { agent_id: 'ag_1', name: 'A', workflow_id: 'wf_1' } };
const run = { run: { run_id: 'ar_1', agent_id: 'ag_1', project_id: null, workflow_id: 'wf_1', status: 'running' } };
const workflow = { workflow: { workflow_id: 'wf_1', name: 'Flow' } };

/** Each plan write's answer, as its route returns it. */
const ANSWERS: Readonly<Record<string, readonly [unknown, Record<string, unknown>?]>> = {
  create_project: [{ success: true, project: { project_id: 'p1', name: 'P' } }],
  remember: [{ ...memory, deduplicated: false }],
  update_company_memory: [memory],
  set_problem_resolved: [{ success: true, resolved: {} }],
  set_feedback_category: [{ success: true, feedback_id: 'f1', category: 'delivery' }],
  update_document: [{ success: true, document: { document_id: 'd1', title: 'T' } }],
  create_document: [{ success: true, document: { document_id: 'd1' } }],
  delete_document: [{ success: true }],
  update_persona: [{ success: true }],
  add_persona_note: [{ success: true, note: { note_id: 'n1', text: 'x' } }],
  update_project: [{ success: true }],
  update_product_context: [{ context: { one_liner: 'x', updated_at: 'now' } }],
  start_research: [job],
  generate_document: [{ ...job, methodology: { step: 'prd', skipped: [], warnings: [] } }],
  generate_personas: [{ ...job, status: 'running' }],
  merge_documents: [job],
  build_prototype: [job],
  update_feedback_form: [{ success: true, form: { form_id: 'fm_1' } }],
  run_scraper: [{ success: true, execution_id: 'ex_1', status: 'running' }],
  create_scraper: [{ success: true, scraper: { id: 'acme' } }, { id: 'acme' }],
  update_scraper: [{ success: true, scraper: { id: 'acme' } }],
  create_app_connector: [{ success: true, app: { id: 'app_1' }, source_platform: 'ExampleAir_iOS' }],
  run_source: [{ success: true, execution_id: 'ex_1' }],
  set_source_enabled: [{ success: true, source: 'app_reviews_ios', enabled: true }],
  forget_memory: [memory],
  confirm_memory: [{ ...memory, counted: true }],
  merge_memories: [memory],
  resolve_memory_conflict: [memory],
  create_agent: [agent],
  update_agent: [agent],
  enable_agent: [agent],
  disable_agent: [agent],
  run_agent: [run],
  cancel_agent_run: [run],
  create_workflow: [workflow],
  update_workflow: [{ workflow: { ...workflow.workflow, used_by: [] } }],
  duplicate_workflow: [workflow],
  update_company_context: [{ success: true, settings: { vision: 'v' } }],
  update_my_context: [{ success: true }],
  update_design_system: [{ success: true }],
};

describe('the output catalogue', () => {
  it('names every write a plan may name, and nothing else', () => {
    expect(Object.keys(WRITE_OUTPUTS).sort(byName)).toStrictEqual([...PLAN_STEP_WRITE_TOOLS].sort(byName));
    expect(Object.keys(WAIT_OUTPUTS).sort(byName)).toStrictEqual([...PLAN_WAIT_KINDS].sort(byName));
    const jobs: ReadonlySet<string> = new Set(JOB_TOOLS);
    expect(DOCUMENT_JOB_TOOLS.filter((tool) => !jobs.has(tool))).toStrictEqual([]);
  });

  it.each(Object.keys(WRITE_OUTPUTS))('%s lists exactly what its answer records', (tool) => {
    const [answer, args] = ANSWERS[tool] ?? [undefined];
    expect(answer).toBeDefined();
    expect(Object.keys(extractOutputs(tool, answer, args)).sort(byName)).toStrictEqual([...(WRITE_OUTPUTS[tool] ?? [])].sort(byName));
  });
});

describe('validatePlan holds produces to the catalogue', () => {
  it('refuses the live plan at each document job write declaring document_id, naming the wait that records it', () => {
    const errors = errorsOf(fixture('invalid-document-id-on-a-document-job-write'));
    expect(errors.map(({ step, field }) => [step, field])).toStrictEqual([['s5', 'produces'], ['s7', 'produces']]);
    expect(errors[0]?.message).toBe('generate_document does not produce document_id: it produces job_id; the document its job '
      + 'writes is the document_id of the project_job wait on its job_id (that wait produces document_id)');
  });

  it('accepts the live plan fixed: the waits record the documents, the PRD and the prototype read them', () => {
    expect(validatePlan(fixture('valid-documents-from-their-waits'), ALL).ok).toBe(true);
  });

  it('lets a project_job wait record a document only for a document job step of the plan', () => {
    expect(errorsOf(fixture('invalid-document-id-on-a-personas-wait'))).toStrictEqual([{
      step: 's3', field: 'produces', message: 'a project_job wait produces document_id only when its job_id is {{sN.job_id}} '
        + 'of a generate_document, merge_documents, start_research, build_prototype step it runs after',
    }]);
    const plan = planSchema.parse(fixture('valid-documents-from-their-waits'));
    const literal = { ...plan, steps: plan.steps.map((step) => (step.id === 's6' && step.kind === 'wait'
      ? { ...step, wait: { ...step.wait, job_id: 'job_5' } } : step)) };
    expect(errorsOf(literal).map(({ step, field }) => [step, field])).toStrictEqual([['s6', 'produces']]);
  });

  it('refuses a wait output its kind never records, and a write that records nothing', () => {
    const plan = planSchema.parse(fixture('valid-documents-from-their-waits'));
    const changed = { ...plan, steps: plan.steps.map((step) => {
      if (step.id === 's1') return { ...step, produces: ['project_id', 'run_id'] };
      return step.id === 's10' ? { ...step, produces: ['items_found'] } : step;
    }) };
    expect(errorsOf(changed)).toStrictEqual([
      { step: 's1', field: 'produces', message: 'create_project does not produce run_id: it produces project_id' },
      { step: 's10', field: 'produces', message: 'a project_job wait does not produce items_found: it produces status, document_id' },
    ]);
    const nothing = { ...plan, steps: [...plan.steps, { id: 's11', pack: 'project', kind: 'write', after: ['s1'], title: 'Describe it',
      write: { tool: 'update_project', args: { project_id: '{{s1.project_id}}', description: 'x' } }, produces: ['project_id'] }] };
    expect(errorsOf(nothing)).toStrictEqual([
      { step: 's11', field: 'produces', message: 'update_project does not produce project_id: it produces no output' },
    ]);
  });

  it('leaves a think step free to name its outputs', () => {
    const plan = planSchema.parse(fixture('valid-example'));
    const named = { ...plan, steps: plan.steps.map((step) => (step.kind === 'think' ? { ...step, produces: ['findings'] } : step)) };
    expect(errorsOf(named).filter((error) => error.field === 'produces')).toStrictEqual([]);
  });
});
