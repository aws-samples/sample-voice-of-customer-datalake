/**
 * What each plan step can record as an output (docs/assistant-plan-mode.md → "Outputs"), and the rule that a step
 * declares (`produces`) only those: validatePlan runs it, the plan rules the model reads list it
 * (tools/server/plan.ts), and `lambda/shared/plan_contract.json` carries it for the Python validator
 * (`lambda/shared/plan_outputs.py`), so a plan is refused at proposal and at approval, not at run time.
 *
 * A write records the ids its route's answer carries (`write-requests.ts` `extractOutputs`; `step-outputs.test.ts`
 * holds each tool's catalogue against an answer of its route's shape). A job's write answers its job id only: the
 * document a document job writes is known once the job ends, so a `project_job` wait on the job of one of the plan's
 * own DOCUMENT_JOB_TOOLS steps records its `document_id` (lambda/agents/plan_waits.py). A think step's outputs are
 * its own text (any name; a choosing step's are choice-rules.ts's).
 *
 * The 8.00.00 live run: a plan declared `document_id` on `generate_document`, which answers a job id, and referenced
 * it in `build_prototype`; it passed proposal and approval and failed at run time.
 *
 * The SPA imports this module through `@stream` (browser-safe: no I/O).
 */
import { REFERENCE_RE, type PlanStep } from './schema.js';

/** Every write a plan may name → the outputs its route's answer carries (none: it records nothing). */
export const WRITE_OUTPUTS: Readonly<Record<string, readonly string[]>> = {
  create_project: ['project_id'],
  remember: ['memory_id'],
  update_company_memory: ['memory_id'],
  set_problem_resolved: [],
  set_feedback_category: [],
  update_document: ['document_id'],
  create_document: ['document_id'],
  delete_document: [],
  update_persona: [],
  add_persona_note: ['note_id'],
  update_project: [],
  update_product_context: [],
  start_research: ['job_id'],
  generate_document: ['job_id'],
  generate_personas: ['job_id'],
  merge_documents: ['job_id'],
  build_prototype: ['job_id'],
  update_feedback_form: [],
  run_scraper: ['execution_id'],
  create_scraper: ['scraper_id'],
  update_scraper: ['scraper_id'],
  create_app_connector: ['app_config_id', 'source_platform'],
  run_source: ['execution_id'],
  set_source_enabled: [],
  forget_memory: ['memory_id'],
  confirm_memory: ['memory_id'],
  merge_memories: ['memory_id'],
  resolve_memory_conflict: ['memory_id'],
  create_agent: ['agent_id'],
  update_agent: ['agent_id'],
  enable_agent: ['agent_id'],
  disable_agent: ['agent_id'],
  run_agent: ['run_id'],
  cancel_agent_run: ['run_id'],
  create_workflow: ['workflow_id'],
  update_workflow: ['workflow_id'],
  duplicate_workflow: ['workflow_id'],
  update_company_context: [],
  update_my_context: [],
  update_design_system: [],
};

/** The job writes whose job, once it ends, has written one document (its row's `result.document_id`). */
export const DOCUMENT_JOB_TOOLS = ['generate_document', 'merge_documents', 'start_research', 'build_prototype'] as const;

/** The output a `project_job` wait records from its document job's row. */
export const WAIT_DOCUMENT_OUTPUT = 'document_id';

/** Every wait kind → the outputs it records (lambda/agents/plan_waits.py `poll`): a status, an import's count, and a
 *  project job's document (WAIT_DOCUMENT_OUTPUT, only for a DOCUMENT_JOB_TOOLS step's job, `documentJobError`). */
export const WAIT_OUTPUTS: Readonly<Record<string, readonly string[]>> = {
  source_run: ['status', 'items_found'],
  scraper_run: ['status', 'items_found'],
  project_job: ['status', WAIT_DOCUMENT_OUTPUT],
  agent_run: ['status'],
};

interface OutputError {
  step: string;
  field: string;
  message: string;
}

const DOCUMENT_JOBS: ReadonlySet<string> = new Set(DOCUMENT_JOB_TOOLS);

function listed(names: readonly string[]): string {
  return names.length === 0 ? 'no output' : names.join(', ');
}

/** The hint after a write's refusal of `document_id` when the write starts a document job. */
function documentHint(tool: string, name: string): string {
  return DOCUMENT_JOBS.has(tool) && name === WAIT_DOCUMENT_OUTPUT
    ? `; the document its job writes is the ${WAIT_DOCUMENT_OUTPUT} of the project_job wait on its job_id (that wait produces ${WAIT_DOCUMENT_OUTPUT})`
    : '';
}

/** The write step `{{sN.job_id}}` names, when `jobId` is that reference. */
function jobStepOf(jobId: string, byId: ReadonlyMap<string, PlanStep>): PlanStep | undefined {
  const match = REFERENCE_RE.exec(jobId);
  return match?.[1] === undefined || match[2] !== 'job_id' ? undefined : byId.get(match[1]);
}

/** A project_job wait's `document_id` needs the job of one of the plan's own document job steps (reference checked
 *  against `after` by the placeholder rules): a literal job id could be any job, which the wait must not read. */
function documentJobError(step: Extract<PlanStep, { kind: 'wait' }>, byId: ReadonlyMap<string, PlanStep>): string | undefined {
  if (step.wait.for !== 'project_job') return undefined;
  const job = jobStepOf(step.wait.job_id, byId);
  if (job?.kind === 'write' && DOCUMENT_JOBS.has(job.write.tool)) return undefined;
  return `a project_job wait produces ${WAIT_DOCUMENT_OUTPUT} only when its job_id is {{sN.job_id}} of a `
    + `${DOCUMENT_JOB_TOOLS.join(', ')} step it runs after`;
}

function unknownOutput(step: PlanStep, name: string, byId: ReadonlyMap<string, PlanStep>): string | undefined {
  if (step.kind === 'write') {
    const known = WRITE_OUTPUTS[step.write.tool] ?? [];
    return known.includes(name) ? undefined
      : `${step.write.tool} does not produce ${name}: it produces ${listed(known)}${documentHint(step.write.tool, name)}`;
  }
  if (step.kind === 'wait') {
    const known = WAIT_OUTPUTS[step.wait.for] ?? [];
    if (!known.includes(name)) return `a ${step.wait.for} wait does not produce ${name}: it produces ${listed(known)}`;
    return name === WAIT_DOCUMENT_OUTPUT ? documentJobError(step, byId) : undefined;
  }
  return undefined;
}

/** The errors of `step` declaring an output it never records (none for a think step: its outputs are its text). */
export function stepOutputErrors(step: PlanStep, byId: ReadonlyMap<string, PlanStep>): OutputError[] {
  return (step.produces ?? []).flatMap((name) => {
    const message = unknownOutput(step, name, byId);
    return message === undefined ? [] : [{ step: step.id, field: 'produces', message }];
  });
}
