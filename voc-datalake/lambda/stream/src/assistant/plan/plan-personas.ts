/**
 * A plan's PR/FAQ or PRD after the personas the plan makes is written for them (O7, 7.617.00). P3-1's flow is the
 * reviews, then the personas, then the documents grounded in them; but a persona job answers with its job id only, and
 * its wait learns a status, never the ids it made (lambda/agents/plan_waits.py records only a document job's
 * document: plan-documents.ts), so no later step can name them. So propose_plan sets `all_personas` on each `generate_document` step that names no personas and runs after
 * the wait for a `generate_personas` job of the same project, when the plan creates that project (its `project_id` is
 * a `create_project` step's): its request turns personas on with none named (write-requests-project.ts
 * `generateDocument`), which the job reads as every persona of the project, and in a project the plan made those are
 * the plan's own. A persona job adds to an existing project's personas, so a document of a project the plan did not
 * create is left as it is. The flag is propose_plan's alone: one the model wrote on any other document step is
 * dropped, and one it wrote where the condition holds is set true.
 * It is set before the card, so the person approves the step as it runs and the runner's
 * matching stays exact (plan-step/matching.ts). A plan with no personas step, or a document not after the personas'
 * wait, is unchanged but for a flag the model wrote there, which is dropped.
 *
 * @module assistant/plan/plan-personas
 */
import { canonicalJson } from './canonical.js';
import { ancestorsOf } from './graph.js';
import { REFERENCE_RE, type PlanStep, type VocPlan } from './schema.js';

/** The id of the write step whose `job_id` a `project_job` wait reads, when it is a reference. */
function waitedJobStep(step: PlanStep): string | undefined {
  if (step.kind !== 'wait' || step.wait.for !== 'project_job') return undefined;
  return REFERENCE_RE.exec(step.wait.job_id)?.[1];
}

/** The project of each `generate_personas` step whose job a wait in `steps` waits for, by the wait's id. */
function personasWaits(steps: readonly PlanStep[]): ReadonlyMap<string, string> {
  const byId = new Map(steps.map((step) => [step.id, step]));
  return new Map(steps.flatMap((step) => {
    const job = byId.get(waitedJobStep(step) ?? '');
    if (job?.kind !== 'write' || job.write.tool !== 'generate_personas') return [];
    return [[step.id, canonicalJson(job.write.args.project_id ?? null)] as const];
  }));
}

/** The `project_id` values that name a project this plan creates (`{{sN.project_id}}` of a `create_project` step). */
function createdProjects(steps: readonly PlanStep[]): ReadonlySet<string> {
  return new Set(steps.flatMap((step) => (step.kind === 'write' && step.write.tool === 'create_project'
    ? [canonicalJson(`{{${step.id}.project_id}}`)] : [])));
}

function namesPersonas(args: Readonly<Record<string, unknown>>): boolean {
  return Array.isArray(args.persona_ids) && args.persona_ids.length > 0;
}

/** `args` without `all_personas` (whatever the model wrote there): a plan's step before propose_plan decides, and a
 *  direct call's always (tools/client/project.ts). */
export function withoutFlag<T extends { all_personas?: unknown }>(args: T): T {
  const next = { ...args };
  delete next.all_personas;
  return next;
}

/** `plan` (a validated, acyclic one) with `all_personas: true` on each document step after the personas of a
 *  project the plan creates, and on no other step (a flag the model wrote elsewhere is dropped). */
export function withPlanPersonas(plan: VocPlan): VocPlan {
  const waits = personasWaits(plan.steps);
  const ancestors = ancestorsOf(plan.steps);
  const created = createdProjects(plan.steps);
  const steps = plan.steps.map((step) => {
    if (step.kind !== 'write' || step.write.tool !== 'generate_document') return step;
    const args = withoutFlag(step.write.args);
    const project = canonicalJson(args.project_id ?? null);
    const wired = !namesPersonas(args) && created.has(project)
      && [...(ancestors.get(step.id) ?? [])].some((id) => waits.get(id) === project);
    const next = wired ? { ...args, all_personas: true } : args;
    if (canonicalJson(next) === canonicalJson(step.write.args)) return step;
    return { ...step, write: { ...step.write, args: next } };
  });
  return { ...plan, steps };
}
