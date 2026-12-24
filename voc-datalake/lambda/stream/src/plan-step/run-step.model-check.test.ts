/**
 * The model check in the plan-step Lambda (the agents' worker, `agent_worker`): a step that calls a model is a job of a
 * run, so when no model of its walk passes the check it fails before any model call, `final` (a retry would meet the
 * same check), in the check's words, counted `ModelRefused` under `agent_worker`; a pick that stopped passing runs on
 * the walk's first model (the agent_worker default's line, newest first), counted `ModelCheckFall`; the check judges the
 * model sent, the approver's e2e profile applied; a step that calls no model is not refused; with no check, as before.
 */
import type { ConverseCommand, ConverseCommandOutput } from '@aws-sdk/client-bedrock-runtime';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { buildCatalogue } from '../assistant/tools/catalogue.js';
import { AssistantToolError } from '../assistant/tools/errors.js';
import { fakeDeps } from '../assistant/tools/test-fixtures.js';
import { modelCheckCounts as counts } from '../assistant/runtime/__fixtures__/model-check-counts.js';
import { NO_MODEL, type Verdicts } from '../bedrock/model-pick.js';
import { AGENT_WORKER_DEFAULT, type PlanStepDeps } from './deps.js';
import { runPlanStep } from './run-step.js';

const PLAN = 'pl_0123456789ab';
const CLAIMS = { sub: 'sub-1', 'cognito:username': 'jane', 'cognito:groups': 'users', 'voc:acting_subject': 'sub-1',
  'voc:principal': `plan:${PLAN}` };
const OPUS55 = 'global.anthropic.claude-opus-5-5';
const SONNET55 = 'global.anthropic.claude-sonnet-5-5';
const SONNET5 = 'global.anthropic.claude-sonnet-5';
const EVERY_MODEL = [OPUS55, SONNET55, SONNET5, 'global.anthropic.claude-sonnet-4-6', 'global.anthropic.claude-haiku-5-5',
  'global.anthropic.claude-haiku-4-5-20251001-v1:0', 'global.anthropic.claude-opus-5', 'global.anthropic.claude-opus-4-8'];
const THINK = { id: 's1', pack: 'core', kind: 'think', title: 'Summarise', think: { brief: 'Summarise the complaints.' } };
const WRITE = { id: 's2', pack: 'core', kind: 'write', title: 'Create the project',
  write: { tool: 'create_project', args: { name: 'Ancillaries' } }, produces: ['project_id'] };

function done(): ConverseCommandOutput {
  return { output: { message: { role: 'assistant', content: [{ text: 'Done.' }] } }, stopReason: 'end_turn', $metadata: {},
    metrics: undefined, usage: undefined };
}

/** A plan step's dependencies: `pick` the agent_worker pick, `verdicts` the check's; every Converse call recorded. */
function stepDeps(pick: string, verdicts: Verdicts): { deps: PlanStepDeps; models: string[] } {
  const models: string[] = [];
  return {
    models,
    deps: {
      invoke: (call) => (call.path === '/projects'
        ? Promise.resolve({ project: { project_id: 'proj_9' } })
        : Promise.reject(new AssistantToolError('not_found', 'Not found.'))),
      catalogue: buildCatalogue(fakeDeps()),
      converse: (command: ConverseCommand) => {
        models.push(command.input.modelId ?? '');
        return Promise.resolve(done());
      },
      resolveModel: () => Promise.resolve(pick),
      checkVerdicts: () => Promise.resolve(verdicts),
      lookupStoreApp: () => Promise.resolve({ status: 'found', app: { name: '', developer: '' } }),
    },
  };
}

const step = (body: unknown, claims: Record<string, string> = CLAIMS) => ({ plan_id: PLAN, step: body, resolved: {},
  think_outputs: {}, claims });

beforeEach(() => {
  vi.spyOn(console, 'log').mockImplementation(() => undefined);
  vi.spyOn(console, 'info').mockImplementation(() => undefined);
  vi.spyOn(console, 'warn').mockImplementation(() => undefined);
});
afterEach(() => vi.restoreAllMocks());

describe('the plan step under the model check', () => {
  it('fails a step that calls a model, final and before any model call, when no model of its walk passes', async () => {
    const { deps, models } = stepDeps(SONNET55, Object.fromEntries(EVERY_MODEL.map((model) => [model, false])));
    const result = await runPlanStep(step(THINK), deps);
    expect([models, result, counts()]).toStrictEqual([
      [], { status: 'failed', error: NO_MODEL, final: true, model_calls: 0 }, [['ModelRefused', 'agent_worker']]]);
  });

  it('runs a pick that stopped passing on the agent_worker default\'s line, newest first, counted as a fall',
    async () => {
      const { deps, models } = stepDeps(OPUS55, { [OPUS55]: false });
      const result = await runPlanStep(step(THINK), deps);
      expect([models, result.status, counts()]).toStrictEqual([[SONNET55], 'done', [['ModelCheckFall', 'agent_worker']]]);
    });

  it('judges the model the approver\'s e2e profile sends, not the pick it replaced', async () => {
    // (an e2e test user's agent_worker runs on the profile's model, bedrock/model-profile.ts: the check walks that one)
    const e2e = { ...CLAIMS, 'cognito:groups': 'users,e2e' };
    const { deps, models } = stepDeps(OPUS55, { [OPUS55]: false });
    await runPlanStep(step(THINK, e2e), deps);
    expect([models, counts()]).toStrictEqual([['global.anthropic.claude-haiku-5-5'], []]);
  });

  it('fails a write step whose free field calls a model, final and in the check\'s words, before the call', async () => {
    const { deps, models } = stepDeps(SONNET55, Object.fromEntries(EVERY_MODEL.map((model) => [model, false])));
    const free = { ...WRITE, write: { tool: 'create_project', args: { name: 'Ancillaries', description: '{{free}}' } } };
    const result = await runPlanStep(step(free), deps);
    expect([models, result]).toStrictEqual([[], { status: 'failed', error: NO_MODEL, final: true, model_calls: 0 }]);
  });

  it('falls along agent_worker\'s own default line, which is model_config.py\'s agent_worker default', () => {
    const source = Object.values(import.meta.glob<string>('../../../shared/model_config.py',
      { eager: true, query: '?raw', import: 'default' }))[0] ?? '';
    const named = /^ {4}"agent_worker": (_[A-Z0-9]+),$/m.exec(source)?.[1] ?? '';
    const value = new RegExp(`^${named} = "([^"]+)"$`, 'm').exec(source)?.[1];
    expect(value).toBe(AGENT_WORKER_DEFAULT);
  });

  it('refuses nothing for a step that calls no model, whatever the check', async () => {
    const { deps, models } = stepDeps(SONNET55, Object.fromEntries(EVERY_MODEL.map((model) => [model, false])));
    const result = await runPlanStep(step(WRITE), deps);
    expect([models, result.status, counts()]).toStrictEqual([[], 'done', []]);
  });

  it('runs its pick as before with no check', async () => {
    const { deps, models } = stepDeps(OPUS55, undefined);
    await runPlanStep(step(THINK), deps);
    expect([models, counts()]).toStrictEqual([[OPUS55], []]);
  });
});
