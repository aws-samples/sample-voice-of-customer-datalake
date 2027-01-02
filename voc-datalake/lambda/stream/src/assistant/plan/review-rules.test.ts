/**
 * The rule under propose_plan's reviews check (P3-1): which feedback jobs have no import in their `after` chain, and
 * what a `GET /metrics/sources` answer says about the window. The tool's own path is in
 * tools/client/propose-plan-reviews.test.ts.
 */
import { describe, expect, it } from 'vitest';
import { buildCatalogue } from '../tools/catalogue.js';
import { buildToolGuidance } from '../tools/guidance.js';
import { toolsetOf } from '../tools/registry.js';
import { fakeDeps } from '../tools/test-fixtures.js';
import { TOOL_PACKS } from '../contract.js';
import { ALL, fixture } from './plan-rule-fixtures.js';
import {
  FEEDBACK_JOB_TOOLS, holdsReviews, jobsWithoutImport, NO_REVIEWS_MESSAGE, noReviewsErrors,
} from './review-rules.js';
import type { PlanStep, VocPlan } from './schema.js';
import { validatePlan } from './validate.js';

function planOf(raw: unknown): VocPlan {
  const result = validatePlan(raw, ALL);
  if (!result.ok) throw new TypeError(JSON.stringify(result.errors));
  return result.plan;
}

const P31 = planOf(fixture('valid-jobs-without-import'));

/** P3-1's plan with `before` first and its personas step after it. */
function withFirst(...before: PlanStep[]): VocPlan {
  const steps = P31.steps.map((step) => (step.id === 's2'
    ? { ...step, after: [...(step.after ?? []), before.at(-1)?.id ?? ''] }
    : step));
  return { ...P31, steps: [...before, ...steps] };
}

const RUN: PlanStep = {
  id: 's8', pack: 'scrapers', kind: 'write', title: 'Import every configured review page',
  write: { tool: 'run_source', args: { source: 'web_reviews' } }, produces: ['execution_id'],
};
const RUN_WAIT: PlanStep = {
  id: 's9', pack: 'scrapers', kind: 'wait', after: ['s8'], title: 'Wait for the import',
  wait: { for: 'source_run', source: 'web_reviews', execution_id: '{{s8.execution_id}}' },
};

describe('jobsWithoutImport', () => {
  it('names the personas and document jobs of P3-1\'s plan, not its prototype, which reads the PR/FAQ', () => {
    expect([jobsWithoutImport(P31), FEEDBACK_JOB_TOOLS]).toStrictEqual([['s2', 's4'],
      ['generate_personas', 'generate_document', 'start_research']]);
  });

  it('names none behind an import\'s wait, or behind the one-plan recipe\'s three imports', () => {
    expect(jobsWithoutImport(withFirst(RUN, RUN_WAIT))).toStrictEqual([]);
    expect(jobsWithoutImport(planOf(fixture('valid-one-plan-three-imports')))).toStrictEqual([]);
  });

  it('still names a job behind a run with no wait, or beside an import it does not wait for', () => {
    expect(jobsWithoutImport(withFirst(RUN))).toStrictEqual(['s2', 's4']);
    const beside: VocPlan = { ...P31, steps: [RUN, RUN_WAIT, ...P31.steps] };
    expect(jobsWithoutImport(beside)).toStrictEqual(['s2', 's4']);
  });

  it('names none behind a scraper run\'s wait', () => {
    const scraper: PlanStep = {
      id: 's9', pack: 'scrapers', kind: 'wait', title: 'Wait for the scraper',
      wait: { for: 'scraper_run', scraper_id: 'sc_1', execution_id: 'ex_1' },
    };
    expect(jobsWithoutImport(withFirst(scraper))).toStrictEqual([]);
  });
});

describe('a document step grounded beside the feedback', () => {
  /** P3-1's plan with its PR/FAQ step (s4) given `args` too. */
  function withDocumentArgs(args: Record<string, unknown>): VocPlan {
    return { ...P31, steps: P31.steps.map((step) => (step.id === 's4' && step.kind === 'write'
      ? { ...step, write: { ...step.write, args: { ...step.write.args, ...args } } }
      : step)) };
  }

  it('is not the feedback alone with persona ids, so only the personas step is named', () => {
    expect(jobsWithoutImport(withDocumentArgs({ persona_ids: ['pe_1'] }))).toStrictEqual(['s2']);
  });

  it('is not the feedback alone with document ids, so only the personas step is named', () => {
    expect(jobsWithoutImport(withDocumentArgs({ document_ids: ['doc_1'] }))).toStrictEqual(['s2']);
  });

  it('is still the feedback alone with empty lists', () => {
    expect(jobsWithoutImport(withDocumentArgs({ persona_ids: [], document_ids: [] }))).toStrictEqual(['s2', 's4']);
  });

  it('is still the feedback alone with a whole-list placeholder, which resolves to a string the step refuses', () => {
    expect(jobsWithoutImport(withDocumentArgs({ persona_ids: '{{s2.persona_ids}}' }))).toStrictEqual(['s2', 's4']);
  });

  it('leaves a research step naming personas to the rule: its route refuses an empty window anyway', () => {
    const research: PlanStep = {
      id: 's8', pack: 'project', kind: 'write', after: ['s1'], title: 'Research the returns',
      write: {
        tool: 'start_research',
        args: { project_id: '{{s1.project_id}}', question: 'Why?', persona_ids: ['pe_1'] },
      },
    };
    expect(jobsWithoutImport({ ...P31, steps: [...P31.steps, research] })).toStrictEqual(['s2', 's4', 's8']);
  });
});

describe('holdsReviews', () => {
  it('reads a whole count of none as: holds none', () => {
    expect(holdsReviews({ is_partial: false, sources: {} })).toBe(false);
  });

  it('reads a source counted at zero as: holds none', () => {
    expect(holdsReviews({ sources: { web_reviews_example: 0 } })).toBe(false);
  });

  it('reads a source with reviews as: holds reviews', () => {
    expect(holdsReviews({ sources: { web_reviews_example: 3 } })).toBe(true);
  });

  it('reads a partial count as: cannot tell', () => {
    expect(holdsReviews({ is_partial: true, sources: {} })).toBeUndefined();
  });

  it('reads a count that is not a number as: cannot tell', () => {
    expect(holdsReviews({ sources: { web_reviews_example: '3' } })).toBeUndefined();
  });

  it('reads sources that are not a record as: cannot tell', () => {
    expect(holdsReviews({ sources: [] })).toBeUndefined();
  });

  it('reads no answer as: cannot tell', () => {
    expect(holdsReviews(null)).toBeUndefined();
  });
});

describe('the refusal and the guidance', () => {
  it('names each step on its tool, in the message the model reads', () => {
    expect(noReviewsErrors(['s2', 's4'])).toStrictEqual([
      { step: 's2', field: 'write.tool', message: NO_REVIEWS_MESSAGE },
      { step: 's4', field: 'write.tool', message: NO_REVIEWS_MESSAGE },
    ]);
    expect(NO_REVIEWS_MESSAGE).toContain('If the user named no app or review page, ask which to import.');
  });

  it('tells the planner to read the sources, import before the jobs, and never plan them from the brief', () => {
    const guidance = buildToolGuidance(toolsetOf([...TOOL_PACKS], buildCatalogue(fakeDeps())));
    const line = guidance.split('\n').find((text) => text.startsWith('- Personas, a PR/FAQ and research read'));
    expect(line).toContain('plan_lookup {tool: "get_metrics", args: {metric: "sources", days: 30}}');
    expect(line).toContain('never plan them from the brief alone');
    expect(line).toContain('ask which before you propose the plan');
  });
});
