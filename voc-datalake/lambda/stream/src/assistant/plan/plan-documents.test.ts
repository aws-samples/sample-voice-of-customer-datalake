import { describe, expect, it } from 'vitest';
import { ALL, withoutDocumentWiring } from './plan-rule-fixtures.js';
import { withPlanPrfaq } from './plan-documents.js';
import { PLAN_FIELD_LIMITS, type PlanStep, type VocPlan } from './schema.js';
import { validatePlan } from './validate.js';

/** The fixed live plan (valid-documents-from-their-waits) without its document wiring: PR/FAQ s5 + wait s6, PRD s7 +
 *  wait s8, prototype s9 + wait s10, all in project {{s1.project_id}}. */
const unwired = () => withoutDocumentWiring('valid-documents-from-their-waits');

function step(plan: VocPlan, id: string): PlanStep | undefined {
  return plan.steps.find((candidate) => candidate.id === id);
}

function documentIds(plan: VocPlan, id: string): unknown {
  const found = step(plan, id);
  return found?.kind === 'write' ? found.write.args.document_ids : undefined;
}

function editing(plan: VocPlan, id: string, edit: (found: PlanStep) => PlanStep): VocPlan {
  return { ...plan, steps: plan.steps.map((candidate) => (candidate.id === id ? edit(candidate) : candidate)) };
}

describe('withPlanPrfaq', () => {
  it('the PRD after the PR/FAQ\u2019s wait reads the PR/FAQ, and that wait records it', () => {
    const wired = withPlanPrfaq(unwired());
    expect(documentIds(wired, 's7')).toStrictEqual(['{{s6.document_id}}']);
    expect(step(wired, 's6')?.produces).toStrictEqual(['document_id']);
    expect(validatePlan(wired, ALL).ok).toBe(true);
  });

  it('changes nothing else', () => {
    const plan = unwired();
    const wired = withPlanPrfaq(plan);
    const untouched = (candidate: PlanStep) => candidate.id !== 's6' && candidate.id !== 's7';
    expect(wired.steps.filter(untouched)).toStrictEqual(plan.steps.filter(untouched));
  });

  it('adds the PR/FAQ beside the documents the PRD names, once', () => {
    const plan = editing(unwired(), 's7', (found) => (found.kind === 'write'
      ? { ...found, write: { ...found.write, args: { ...found.write.args, document_ids: ['research_1'] } } } : found));
    const wired = withPlanPrfaq(plan);
    expect(documentIds(wired, 's7')).toStrictEqual(['research_1', '{{s6.document_id}}']);
    expect(withPlanPrfaq(wired)).toStrictEqual(wired);
  });

  it('leaves a PRD that is not after the PR/FAQ\u2019s wait, or in another project, as it is', () => {
    const early = editing(unwired(), 's7', (found) => ({ ...found, after: ['s5'] }));
    expect(withPlanPrfaq(early)).toStrictEqual(early);
    const other = editing(unwired(), 's7', (found) => (found.kind === 'write'
      ? { ...found, write: { ...found.write, args: { ...found.write.args, project_id: 'proj_other' } } } : found));
    expect(withPlanPrfaq(other)).toStrictEqual(other);
  });

  it('leaves the PRD as it is when the wait declares the most outputs or its list is full', () => {
    const full = editing(unwired(), 's6', (found) => ({ ...found, produces: Array.from({ length: PLAN_FIELD_LIMITS.producesItems }, (_, i) => `out_${'abcdefgh'[i] ?? 'z'}`) }));
    expect(withPlanPrfaq(full)).toStrictEqual(full);
    const many = editing(unwired(), 's7', (found) => (found.kind === 'write'
      ? { ...found, write: { ...found.write, args: { ...found.write.args, document_ids: Array.from({ length: 20 }, (_, i) => `d${i}`) } } } : found));
    expect(withPlanPrfaq(many)).toStrictEqual(many);
  });

  it('a plan with no PR/FAQ is unchanged', () => {
    const plan = unwired();
    const without = { ...plan, steps: plan.steps.filter((candidate) => candidate.id !== 's5' && candidate.id !== 's6')
      .map((candidate) => (candidate.id === 's7' ? { ...candidate, after: ['s1'] } : candidate)) };
    expect(withPlanPrfaq(without)).toBe(without);
  });
});
