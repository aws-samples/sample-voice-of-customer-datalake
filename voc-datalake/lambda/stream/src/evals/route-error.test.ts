/**
 * A case can make one of its lookups fail as the backend fails it (the Mac's rerun after slice 5, 2026-12-03 18:28: in
 * every build case the model met a failed lookup and proposed no plan; no case pinned a plan despite one). A route's
 * answer `{"$error": {"code", "message"}}` rejects with the AssistantToolError the real invoker throws for that status
 * (internal-api.ts statusError), the model's to handle, never a harness error.
 */
import { describe, expect, it } from 'vitest';
import { AssistantToolError } from '../assistant/tools/errors.js';
import { loadCases, parseCases, type EvalCase } from './case.js';
import { score } from './rubric.js';
import { evalToolDeps, runCase } from './runner.js';

const DOWN = { $error: { code: 'unavailable', message: 'The Scrapers service failed (HTTP 500). Try again later.' } };

function caseWith(routes: Record<string, unknown>): EvalCase {
  const [only] = parseCases([{ id: 'route-error', title: 'route error', page: { kind: 'chat', path: '/chat' }, admin: true, workspace: null,
    turns: ['go'], fixtures: { routes, reviews: [], executed: {} },
    expect: { plan: false, autonomous: false, artifacts: [], quotes: 0, existing: false }, recorded: [{ text: 'x' }] }]);
  if (only === undefined) throw new Error('no case');
  return only;
}

describe('a case route that fails', () => {
  it('rejects with the AssistantToolError its $error names, as the backend does, and is no harness error', async () => {
    const { deps, harnessErrors } = evalToolDeps(caseWith({ 'GET /scrapers': DOWN }));
    const failed = await deps.invoke({ fn: 'scrapers', method: 'GET', path: '/scrapers', resource: '/scrapers' }, { sub: 's' })
      .catch((error: unknown) => error);
    expect({ failed, harnessErrors }).toStrictEqual({
      failed: new AssistantToolError('unavailable', 'The Scrapers service failed (HTTP 500). Try again later.'), harnessErrors: [] });
  });

  it('refuses a case whose $error is malformed (an unknown code, no message), naming the case', () => {
    expect(() => caseWith({ 'GET /scrapers': { $error: { code: 'teapot', message: 'x' } } })).toThrow(/^case 0 \(route-error\): /);
    expect(() => caseWith({ 'GET /scrapers': { $error: { code: 'unavailable' } } })).toThrow(/^case 0 \(route-error\): /);
  });
});

/** A case of cases.json, by its id. */
function caseNamed(id: string): EvalCase {
  const found = loadCases().find((c) => c.id === id);
  if (found === undefined) throw new Error(`no case ${id}`);
  return found;
}

describe('the case whose lookup of the sources fails', () => {
  it('fails its lookup of the existing sources for real, and still proposes the one plan on the first turn, the error quoted', async () => {
    const evalCase = caseNamed('plan-despite-failed-lookup');
    const transcript = await runCase(evalCase, { source: { kind: 'recorded' }, model: 'global.anthropic.claude-haiku-5-5' });
    const rules = score(transcript, evalCase);
    expect({
      lookup: transcript.toolCalls.map((call) => `${call.name}:${String(call.error)}`)[0],
      planned: transcript.approvals.map((approval) => approval.toolName),
      kept: ['one_plan_one_approval', 'errors_quoted', 'every_artifact_made'].map((id) => rules.find((r) => r.rule === id))
        .map((r) => `${String(r?.rule)}:${String(r?.applies)}:${String(r?.pass)}`),
    }).toStrictEqual({
      lookup: 'plan_lookup:true',
      planned: ['propose_plan'],
      kept: ['one_plan_one_approval:true:true', 'errors_quoted:true:true', 'every_artifact_made:true:true'],
    });
  });
});
