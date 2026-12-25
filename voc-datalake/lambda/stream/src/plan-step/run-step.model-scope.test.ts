/**
 * A plan step's model picks per workspace (8.00.00, every feature per workspace): a step of a plan approved in a
 * workspace asks for the `agent_worker` model and the model check's verdicts of that workspace (its claims'
 * `voc:workspace`; bedrock/model-override.ts reads its picks over the deployment's default), and one approved outside
 * a workspace asks for the deployment's.
 */
import type { ConverseCommandOutput } from '@aws-sdk/client-bedrock-runtime';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { planStepDeps } from './deps-fixtures.js';
import type { PlanStepDeps } from './deps.js';
import { runPlanStep } from './run-step.js';

const PLAN = 'pl_0123456789ab';
const WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8';
const CLAIMS = { sub: 'sub-1', 'cognito:username': 'jane', 'cognito:groups': 'users', 'voc:acting_subject': 'sub-1',
  'voc:principal': `plan:${PLAN}` };
const THINK = { id: 's1', pack: 'core', kind: 'think', title: 'Summarise', think: { brief: 'Summarise the complaints.' } };

const done = (): ConverseCommandOutput => ({ output: { message: { role: 'assistant', content: [{ text: 'Done.' }] } },
  stopReason: 'end_turn', $metadata: {}, metrics: undefined, usage: undefined });

/** The scope each of the step's model reads was asked for: the pick's, then the verdicts'. */
async function scopesAsked(claims: Record<string, string>): Promise<(string | undefined)[]> {
  const asked: (string | undefined)[] = [];
  const base = planStepDeps({ invoke: () => Promise.resolve({}), converse: () => Promise.resolve(done()) });
  // Each read records the scope it was asked for, then answers as the fixture does.
  const recording = <T>(read: (scope?: string) => Promise<T>) => (scope?: string): Promise<T> => {
    asked.push(scope);
    return read(scope);
  };
  const deps: PlanStepDeps = {
    ...base,
    resolveModel: recording((scope) => base.resolveModel(scope)),
    checkVerdicts: recording((scope) => base.checkVerdicts(scope)),
  };
  await runPlanStep({ plan_id: PLAN, step: THINK, resolved: {}, think_outputs: {}, claims }, deps);
  return asked;
}

beforeEach(() => {
  vi.spyOn(console, 'log').mockImplementation(() => undefined);
});

afterEach(() => vi.restoreAllMocks());

describe("a plan step's model", () => {
  it("is the plan's workspace's pick, with that workspace's verdicts", async () => {
    expect(await scopesAsked({ ...CLAIMS, 'voc:workspace': WS })).toStrictEqual([WS, WS]);
  });

  it("is the deployment's for a plan approved outside a workspace", async () => {
    expect(await scopesAsked(CLAIMS)).toStrictEqual([undefined, undefined]);
  });
});
