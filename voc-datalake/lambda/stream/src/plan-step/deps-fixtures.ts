/**
 * Test fixtures for the plan-step runner's deps (imported by the specs and example-run-fixtures.ts only):
 * a fake catalogue, a fixed model and a store lookup that finds an empty app, around the delegates and
 * the Bedrock answers each caller scripts.
 */
import { buildCatalogue } from '../assistant/tools/catalogue.js';
import { AssistantToolError } from '../assistant/tools/errors.js';
import type { ApiCall } from '../assistant/tools/internal-api.js';
import { fakeDeps } from '../assistant/tools/test-fixtures.js';
import type { PlanStepDeps } from './deps.js';

export const FIXTURE_MODEL_ID = 'global.anthropic.claude-sonnet-5-5';

/** The answer `routes` scripts for `call`, keyed `METHOD path`: an Error rejects, an absent route is not_found. */
export function answerFromRoutes(routes: Readonly<Record<string, unknown>> | undefined, call: ApiCall): Promise<unknown> {
  const answer = routes?.[`${call.method} ${call.path}`];
  if (answer instanceof Error) return Promise.reject(answer);
  return answer === undefined ? Promise.reject(new AssistantToolError('not_found', 'Not found.')) : Promise.resolve(answer);
}

/** Plan-step deps with the caller's delegates and Bedrock. */
export function planStepDeps(scripted: Pick<PlanStepDeps, 'invoke' | 'converse'>): PlanStepDeps {
  return {
    ...scripted,
    catalogue: buildCatalogue(fakeDeps()),
    resolveModel: () => Promise.resolve(FIXTURE_MODEL_ID),
    checkVerdicts: () => Promise.resolve(undefined),
    lookupStoreApp: () => Promise.resolve({ status: 'found', app: { name: '', developer: '' } }),
  };
}
