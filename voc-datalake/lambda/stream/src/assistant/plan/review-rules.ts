/**
 * A plan's feedback jobs need reviews to read (P3-1, 7.616.00). A `generate_personas`, `generate_document` or
 * `start_research` step reads the workspace's reviews. With none in its window, their routes answer 400 after the
 * plan was approved (lambda/api projects.py `ensure_persona_feedback`, `ensure_research_feedback` and, for a document
 * on the feedback alone, `ensure_document_feedback`, which since 7.616.00 refuses the brief-only document the owner's
 * ruling refuses: no personas, PR/FAQ or prototype from the brief). So a plan
 * whose feedback job has no import before it (a `source_run` or `scraper_run` wait among the step's `after` chain;
 * `import_reviews` is a card, never a plan step) is checked against the reviews imported in the jobs' window:
 * propose_plan reads `GET /metrics/sources` in the caller's scope, and when the window holds none, each such step
 * comes back as an error, so the planner puts the import first (or asks which app or page) instead of promising a job
 * from the brief alone. The plan refuses no more than the route: a document step that names personas or reference
 * documents (`persona_ids`, `document_ids`) has evidence beside the feedback, so it is not checked here, and the
 * route re-checks they are present (`document_has_other_evidence`). A plan's document always keeps the feedback on
 * (write-requests-project.ts `generateDocument`; its args take no flag to turn it off).
 *
 * The read is made only for such a plan. A failed read, a partial count or an answer it cannot read refuses nothing
 * ({@link holdsReviews} `undefined`): the routes' 400 stays the backstop. The count never
 * holds more than the routes would read: an unrestricted caller's is the workspace's source counters, a restricted
 * caller's the feedback in their categories and sources (lambda/api metrics_handler.py `get_source_metrics`), both
 * by import date as the routes read. The counters trail an import by seconds, so a plan proposed just after one made
 * outside it can be told to import first; the planner then imports again or asks, and the next proposal passes.
 *
 * @module assistant/plan/review-rules
 */
import { isRecord } from '../../lib/is-record.js';
import { ancestorsOf } from './graph.js';
import type { PlanStep, VocPlan } from './schema.js';
import { DEFAULT_PLAN_DAYS } from './write-requests.js';

/** The plan write tools whose job reads the workspace's reviews (P3-1: none planned on a window with no review). */
export const FEEDBACK_JOB_TOOLS: readonly string[] = ['generate_personas', 'generate_document', 'start_research'];

/** The waits a later step's import is done behind: a source's run, or a scraper's. */
const IMPORT_WAITS: ReadonlySet<string> = new Set(['source_run', 'scraper_run']);

/** What the model reads for each refused step. */
export const NO_REVIEWS_MESSAGE = `this workspace has no reviews imported in the last ${DEFAULT_PLAN_DAYS} days, which `
  + 'this step reads, so it would fail: put the import before it (a create_app_connector step for each app or review '
  + 'page, then run_source and its source_run wait, as the one-plan recipe says); never plan personas, a PR/FAQ or a '
  + 'prototype from the brief alone. If the user named no app or review page, ask which to import.';

type PlanError = { step: string; field: string; message: string };

/** Whether a `generate_document` step names personas or reference documents to ground it, as the request it sends
 *  turns them on (write-requests-project.ts `generateDocument`: a list that is not empty). A placeholder for a whole
 *  list resolves to a string, which the step's own schema refuses at run time, so it grounds nothing here. */
function groundedBesideFeedback(args: Readonly<Record<string, unknown>>): boolean {
  return ['persona_ids', 'document_ids'].some((key) => {
    const ids = args[key];
    return Array.isArray(ids) && ids.length > 0;
  });
}

function importsReviews(step: PlanStep): boolean {
  return step.kind === 'wait' && IMPORT_WAITS.has(step.wait.for);
}

/** The feedback job steps of `plan` (a validated, acyclic one) with no import in their `after` chain, in plan order. */
export function jobsWithoutImport(plan: VocPlan): string[] {
  const ancestors = ancestorsOf(plan.steps);
  const imports = new Set(plan.steps.filter(importsReviews).map((step) => step.id));
  return plan.steps
    .filter((step) => step.kind === 'write' && FEEDBACK_JOB_TOOLS.includes(step.write.tool)
      && !(step.write.tool === 'generate_document' && groundedBesideFeedback(step.write.args)))
    .filter((step) => ![...(ancestors.get(step.id) ?? [])].some((id) => imports.has(id)))
    .map((step) => step.id);
}

/** The `GET /metrics/sources` call for the jobs' window (the plan step's own, `DEFAULT_PLAN_DAYS`). */
export const SOURCES_IN_JOB_WINDOW = {
  fn: 'metrics',
  method: 'GET',
  path: '/metrics/sources',
  resource: '/metrics/{proxy+}',
  pathParameters: { proxy: 'sources' },
  query: { days: DEFAULT_PLAN_DAYS },
} as const;

/**
 * Whether a `GET /metrics/sources` answer says the window holds reviews: `false` only for a whole count of none (no
 * source with a positive count, `is_partial` not set); `undefined` when it cannot tell (a partial count, a shape it
 * does not know), so nothing is refused on it.
 */
export function holdsReviews(body: unknown): boolean | undefined {
  if (!isRecord(body) || body.is_partial === true || !isRecord(body.sources)) return undefined;
  const counts = Object.values(body.sources);
  if (!counts.every((count) => typeof count === 'number')) return undefined;
  return counts.some((count) => count > 0);
}

/** Each step of `steps` as propose_plan's error. */
export function noReviewsErrors(steps: readonly string[]): PlanError[] {
  return steps.map((step) => ({ step, field: 'write.tool', message: NO_REVIEWS_MESSAGE }));
}
