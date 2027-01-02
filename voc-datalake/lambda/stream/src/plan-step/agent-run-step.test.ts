/**
 * A plan's run_agent step (a refused run fails for good): in a workspace the agents API refuses a run (409
 * `runs_not_in_workspace`: runs inside a workspace come with a later release). The step fails for good, saying why,
 * and offers no retry, which would meet the same refusal.
 */
import { describe, expect, it } from 'vitest';
import { buildCatalogue } from '../assistant/tools/catalogue.js';
import { AssistantToolError } from '../assistant/tools/errors.js';
import { fakeDeps } from '../assistant/tools/test-fixtures.js';
import type { PlanStepDeps } from './deps.js';
import { runPlanStep } from './run-step.js';

const CLAIMS = { sub: 'sub-1', 'cognito:username': 'jane', 'cognito:groups': 'admins,users', 'voc:acting_subject': 'sub-1', 'voc:principal': 'plan:pl_0123456789ab' };
const STEP = { id: 's1', pack: 'agents', kind: 'write', title: 'Run the triage agent', write: { tool: 'run_agent', args: { agent_id: 'ag_triage' } }, produces: ['run_id'] };
const IN_WORKSPACE = 'Invalid request: an automation inside a workspace is kept and edited here, and is not turned on or run yet: '
  + 'runs inside a workspace come with a later release';

function deps(answer: unknown): PlanStepDeps {
  return {
    invoke: (call) => {
      if (answer instanceof Error) return Promise.reject(answer);
      const route = `${call.method} ${call.path}`;
      return route === 'POST /agents/ag_triage/run' ? Promise.resolve(answer) : Promise.reject(new AssistantToolError('not_found', 'Not found.'));
    },
    lookupStoreApp: () => Promise.resolve({ status: 'found', app: { name: '', developer: '' } }),
    resolveModel: () => Promise.resolve('global.anthropic.claude-sonnet-5-5'),
    checkVerdicts: () => Promise.resolve(undefined),
    converse: () => Promise.reject(new Error('a write step calls no model')),
    catalogue: buildCatalogue(fakeDeps()),
  };
}

const event = { plan_id: 'pl_0123456789ab', step: STEP, resolved: {}, think_outputs: {}, claims: CLAIMS };

describe('a plan’s run_agent step', () => {
  it('outputs the run it started, for the wait on it', async () => {
    expect(await runPlanStep(event, deps({ run_id: 'ar_9', status: 'queued' }))).toMatchObject({ status: 'done', outputs: { run_id: 'ar_9' } });
  });

  it('fails for good, saying why, when the agents API refuses a run inside a workspace', async () => {
    const refused = new AssistantToolError('invalid_input', IN_WORKSPACE, { serverCode: 'runs_not_in_workspace' });
    expect(await runPlanStep(event, deps(refused))).toStrictEqual({ status: 'failed', error: IN_WORKSPACE, final: true, model_calls: 0 });
  });
});
