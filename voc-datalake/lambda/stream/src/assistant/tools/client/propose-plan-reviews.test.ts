/**
 * P3-1 (7.616.00): in a new workspace with no reviews, the assistant's plan promised personas "from the brief", which
 * the persona route refuses (projects.py `ensure_persona_feedback`), so the PR/FAQ and the prototype after it were
 * skipped. propose_plan now reads the workspace's sources in the jobs' window before the card (plan/review-rules.ts):
 * with none, each personas, document or research job that has no import before it comes back as an error. With an
 * import and its wait first, or reviews in the workspace, the plan goes to its card; a failed or partial read
 * refuses nothing, as the routes still refuse an empty window.
 */
import { describe, expect, it } from 'vitest';
import { PLAN_FIXTURES } from '../../plan/plan-fixtures.js';
import { clientToolLookup, fakeContext, fakeDeps } from '../test-fixtures.js';

const WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8';
const SOURCES = 'GET /metrics/sources';
const NO_REVIEWS = { period_days: 30, is_partial: false, sources: {} };

function plan(name: string): unknown {
  return structuredClone(PLAN_FIXTURES.find((fixture) => fixture.name === name)?.plan);
}

/** propose_plan on `raw` for a workspace's administrator, the sources route answering `answer` (none: it fails). */
async function proposed(raw: unknown, answer?: unknown): Promise<{ refusal: string | undefined; reads: unknown[] }> {
  const deps = fakeDeps(answer === undefined ? {} : { [SOURCES]: answer });
  const tool = clientToolLookup(deps)('propose_plan');
  const ctx = fakeContext('home', {}, { isAdmin: true, claims: { sub: 'admin-sub', 'voc:workspace': WS } });
  const validation = tool.validate(raw, ctx);
  if (!validation.ok) throw new TypeError(validation.error);
  const refusal = await tool.precheck?.(validation.args, ctx);
  return { refusal, reads: deps.calls.map(({ call, sub }) => [call.path, call.query, sub]) };
}

describe('a plan whose personas and PR/FAQ have no import before them (P3-1)', () => {
  it('is refused in a workspace with no reviews, naming each such step, after one read of its sources', async () => {
    const { refusal, reads } = await proposed(plan('valid-jobs-without-import'), NO_REVIEWS);
    const steps = [...(refusal ?? '').matchAll(/"step":"(s\d+)"/g)].map((match) => match[1]);
    expect([steps, reads]).toStrictEqual([['s2', 's4'], [['/metrics/sources', { days: 30 }, 'admin-sub']]]);
    expect(refusal).toContain('the plan is not valid');
    expect(refusal).toContain('this workspace has no reviews imported in the last 30 days');
    expect(refusal).toContain('never plan personas, a PR/FAQ or a prototype from the brief alone');
  });

  it('goes to its card where the workspace holds reviews', async () => {
    const { refusal, reads } = await proposed(plan('valid-jobs-without-import'), {
      period_days: 30, is_partial: false, sources: { web_reviews_example: 12 },
    });
    expect([refusal, reads.length]).toStrictEqual([undefined, 1]);
  });

  it('refuses nothing when the read fails or its count is partial: the routes still refuse it', async () => {
    const failed = await proposed(plan('valid-jobs-without-import'));
    const partial = await proposed(plan('valid-jobs-without-import'), { ...NO_REVIEWS, is_partial: true });
    expect([failed.refusal, failed.reads.length, partial.refusal]).toStrictEqual([undefined, 1, undefined]);
  });
});

/** P3-1's plan without its personas step: a project, then the PR/FAQ (with `args` added) and the prototype. */
function documentPlan(args: Record<string, unknown>): unknown {
  const raw = plan('valid-jobs-without-import');
  if (typeof raw !== 'object' || raw === null || !('steps' in raw) || !Array.isArray(raw.steps)) {
    throw new TypeError('the fixture has no steps');
  }
  const steps: unknown[] = raw.steps.filter((step) => !['s2', 's3'].includes(String(step?.id))).map((step) => (
    step?.id === 's4'
      ? { ...step, after: ['s1'], write: { ...step.write, args: { ...step.write.args, ...args } } }
      : step));
  return { ...raw, steps };
}

describe('a document step the plan grounds beside the feedback (the route refuses no more)', () => {
  it('goes to its card in a workspace with no reviews, unread, naming persona ids', async () => {
    const { refusal, reads } = await proposed(documentPlan({ persona_ids: ['pe_1'] }), NO_REVIEWS);
    expect([refusal, reads]).toStrictEqual([undefined, []]);
  });

  it('goes to its card in a workspace with no reviews, unread, naming document ids', async () => {
    const { refusal, reads } = await proposed(documentPlan({ document_ids: ['doc_1'] }), NO_REVIEWS);
    expect([refusal, reads]).toStrictEqual([undefined, []]);
  });

  it('with only the feedback is still refused there', async () => {
    const { refusal, reads } = await proposed(documentPlan({}), NO_REVIEWS);
    const steps = [...(refusal ?? '').matchAll(/"step":"(s\d+)"/g)].map((match) => match[1]);
    expect([steps, reads.length]).toStrictEqual([['s4'], 1]);
  });

  it('cannot turn the feedback off: its args take no such key, so the draft is not valid', () => {
    const tool = clientToolLookup(fakeDeps())('propose_plan');
    const ctx = fakeContext('home', {}, { isAdmin: true, claims: { sub: 'admin-sub', 'voc:workspace': WS } });
    const validation = tool.validate(documentPlan({ feedback: false }), ctx);
    expect(validation.ok ? '' : validation.error).toMatch(/feedback/);
  });
});

describe('the same jobs behind an import and its wait', () => {
  it('go to their card without reading the sources, whatever the workspace holds', async () => {
    const { refusal, reads } = await proposed(plan('valid-one-plan-three-imports'), NO_REVIEWS);
    expect([refusal, reads]).toStrictEqual([undefined, []]);
  });
});
