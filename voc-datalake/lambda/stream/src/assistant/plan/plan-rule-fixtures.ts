/**
 * What the plan-rule tests share (wait-rules.test.ts, choice-rules.test.ts): a fixture
 * plan by name, copied, and the validator's errors for an administrator with every pack.
 */
import { PLAN_FIXTURES } from './plan-fixtures.js';
import { planSchema, type VocPlan } from './schema.js';
import { validatePlan } from './validate.js';

/** An administrator with every pack. */
export const ALL = { isAdmin: true, packsAllowed: ['core', 'insights', 'project', 'forms', 'prioritization', 'scrapers', 'settings', 'memory', 'agents', 'company'] } as const;

/** A copy of the fixture plan of that name (each test types it as it reads it). */
export function fixture(name: string): unknown {
  return structuredClone(PLAN_FIXTURES.find((candidate) => candidate.name === name)?.plan);
}

export function errorsOf(plan: unknown): { step?: string; field?: string; message: string }[] {
  const result = validatePlan(plan, ALL);
  return result.ok ? [] : result.errors;
}

const WIRED_ARGS: ReadonlySet<string> = new Set(['document_ids', 'source_prfaq_id', 'source_prd_id']);

/** A fixture plan without its document wiring (no wait produces, no document_ids / source_prfaq_id / source_prd_id):
 *  a plan as the model wrote it in the 8.00.00 live run (plan-documents.ts wires it). */
export function withoutDocumentWiring(name: string): VocPlan {
  const plan = planSchema.parse(fixture(name));
  return { ...plan, steps: plan.steps.map((step) => {
    if (step.kind === 'wait') return { ...step, produces: undefined };
    if (step.kind !== 'write') return step;
    const args = Object.fromEntries(Object.entries(step.write.args).filter(([key]) => !WIRED_ARGS.has(key)));
    return { ...step, write: { ...step.write, args } };
  }) };
}
