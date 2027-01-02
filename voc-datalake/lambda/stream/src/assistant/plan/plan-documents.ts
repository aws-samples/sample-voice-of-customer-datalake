/**
 * A plan's PRD after the PR/FAQ the plan writes builds on that PR/FAQ (8.00.00; TENETS.md tenet 2, the methodology's
 * evidence chain). The live run: every plan's PRD carried "This PRD is made without a PR/FAQ: it was not selected"
 * (shared/methodology.py `upstream_not_selected`), as no step could name the PR/FAQ: its job answers a job id only.
 * A `project_job` wait on a document job of the plan records the document the job wrote (`document_id`,
 * step-outputs.ts, lambda/agents/plan_waits.py), and a PRD step takes it in `document_ids`, as the REST route
 * (`POST /projects/{id}/document`, `selected_document_ids`) and the Project page's wizard do.
 *
 * So propose_plan, after validatePlan, wires each `generate_document` PRD step that runs after the wait for a
 * `generate_document` PR/FAQ job of the same project: that wait produces `document_id`, and the PRD's `document_ids`
 * gains `{{<wait>.document_id}}` (unless it already names it). It is set before the card, like the plan's personas
 * (plan-personas.ts), so the person approves the step as it runs, and the approval validators accept it (a project
 * job's wait on a document job step's job may produce `document_id`). A PRD whose `document_ids` is full, or whose
 * wait already declares the most outputs, is left as it is (the PRD then says the PR/FAQ was not selected).
 *
 * @module assistant/plan/plan-documents
 */
import { canonicalJson } from './canonical.js';
import { ancestorsOf } from './graph.js';
import { PLAN_FIELD_LIMITS, REFERENCE_RE, type PlanStep, type VocPlan } from './schema.js';
import { WAIT_DOCUMENT_OUTPUT } from './step-outputs.js';

/** As generate_document's `document_ids` (tools/client/project.ts MAX_LINKED_IDS). */
const MAX_DOCUMENT_IDS = 20;

type WriteStep = Extract<PlanStep, { kind: 'write' }>;

function documentStep(step: PlanStep | undefined, docType: 'prd' | 'prfaq'): step is WriteStep {
  return step?.kind === 'write' && step.write.tool === 'generate_document' && step.write.args.doc_type === docType;
}

/** The project of each PR/FAQ job a `project_job` wait waits for, by the wait's id. */
function prfaqWaits(steps: readonly PlanStep[]): ReadonlyMap<string, string> {
  const byId = new Map(steps.map((step) => [step.id, step]));
  return new Map(steps.flatMap((step) => {
    if (step.kind !== 'wait' || step.wait.for !== 'project_job') return [];
    const job = byId.get(REFERENCE_RE.exec(step.wait.job_id)?.[1] ?? '');
    return documentStep(job, 'prfaq') ? [[step.id, canonicalJson(job.write.args.project_id ?? null)] as const] : [];
  }));
}

function documentIds(args: Readonly<Record<string, unknown>>): unknown[] {
  return Array.isArray(args.document_ids) ? args.document_ids : [];
}

/** The PR/FAQ wait a PRD step builds on: the last such wait it runs after, for its own project; undefined for none. */
function prfaqWaitOf(step: WriteStep, waits: ReadonlyMap<string, string>,
  ancestors: ReadonlyMap<string, ReadonlySet<string>>, order: readonly string[]): string | undefined {
  const project = canonicalJson(step.write.args.project_id ?? null);
  const before = ancestors.get(step.id) ?? new Set<string>();
  return order.reduce<string | undefined>((last, id) => (before.has(id) && waits.get(id) === project ? id : last), undefined);
}

/** The PRD step with the PR/FAQ's document added to `document_ids`, or undefined when it cannot take one more. */
function withPrfaq(step: WriteStep, wait: string): WriteStep | undefined {
  const reference = `{{${wait}.${WAIT_DOCUMENT_OUTPUT}}}`;
  const ids = documentIds(step.write.args);
  if (ids.includes(reference)) return step;
  if (ids.length >= MAX_DOCUMENT_IDS) return undefined;
  return { ...step, write: { ...step.write, args: { ...step.write.args, document_ids: [...ids, reference] } } };
}

/** The wait with `document_id` among its outputs, or undefined when it declares the most outputs already. */
function producingDocument(step: PlanStep): PlanStep | undefined {
  const produces = step.produces ?? [];
  if (produces.includes(WAIT_DOCUMENT_OUTPUT)) return step;
  if (produces.length >= PLAN_FIELD_LIMITS.producesItems) return undefined;
  return { ...step, produces: [...produces, WAIT_DOCUMENT_OUTPUT] };
}

interface PlanFacts {
  waits: ReadonlyMap<string, string>;
  ancestors: ReadonlyMap<string, ReadonlySet<string>>;
  order: readonly string[];
}

/** The two steps one PRD's wiring changes (its PR/FAQ's wait, as already changed, and the PRD), or none. */
function wiring(step: PlanStep, facts: PlanFacts, current: (id: string) => PlanStep | undefined): readonly PlanStep[] {
  if (!documentStep(step, 'prd')) return [];
  const wait = prfaqWaitOf(step, facts.waits, facts.ancestors, facts.order);
  const waitStep = wait === undefined ? undefined : current(wait);
  const producing = waitStep === undefined ? undefined : producingDocument(waitStep);
  const prd = wait === undefined ? undefined : withPrfaq(step, wait);
  return producing === undefined || prd === undefined ? [] : [producing, prd];
}

/** `plan` (a validated, acyclic one) with each PRD after the plan's PR/FAQ of its project reading that PR/FAQ. */
export function withPlanPrfaq(plan: VocPlan): VocPlan {
  const facts: PlanFacts = { waits: prfaqWaits(plan.steps), ancestors: ancestorsOf(plan.steps), order: plan.steps.map((step) => step.id) };
  const byId: ReadonlyMap<string, PlanStep> = new Map(plan.steps.map((step) => [step.id, step]));
  const changed = plan.steps.reduce<ReadonlyMap<string, PlanStep>>((done, step) => {
    const steps = wiring(step, facts, (id) => done.get(id) ?? byId.get(id));
    return steps.length === 0 ? done : new Map([...done, ...steps.map((changedStep) => [changedStep.id, changedStep] as const)]);
  }, new Map());
  return changed.size === 0 ? plan : { ...plan, steps: plan.steps.map((step) => changed.get(step.id) ?? step) };
}
