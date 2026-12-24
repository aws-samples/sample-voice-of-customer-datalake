/**
 * What the plan-rule tests share (wait-rules.test.ts, choice-rules.test.ts, workspace-plan-rules*.test.ts): a fixture
 * plan by name, copied or validated, and the validator's errors for an administrator with every pack.
 */
import { PLAN_FIXTURES } from './plan-fixtures.js';
import type { VocPlan } from './schema.js';
import { validatePlan } from './validate.js';

/** An administrator with every pack. */
export const ALL = { isAdmin: true, packsAllowed: ['core', 'insights', 'project', 'forms', 'prioritization', 'scrapers', 'settings', 'memory', 'agents', 'company'] } as const;

/** A copy of the fixture plan of that name (each test types it as it reads it). */
export function fixture(name: string): unknown {
  return structuredClone(PLAN_FIXTURES.find((candidate) => candidate.name === name)?.plan);
}

/** The fixture of that name, validated under its own context: as written and as validated (throws if it fails). */
export function validFixture(name: string): { raw: unknown; plan: VocPlan } {
  const found = PLAN_FIXTURES.find((candidate) => candidate.name === name);
  const result = found === undefined ? undefined : validatePlan(found.plan, found.ctx);
  if (result?.ok !== true) throw new TypeError(`${name} does not validate`);
  return { raw: found?.plan, plan: result.plan };
}

export function errorsOf(plan: unknown): { step?: string; field?: string; message: string }[] {
  const result = validatePlan(plan, ALL);
  return result.ok ? [] : result.errors;
}
