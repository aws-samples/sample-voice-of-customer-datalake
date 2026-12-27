/**
 * A think step's `search_feature_requests` (8.00.00): the board routes know their caller by the app pool's issuer and
 * a verified email (shared/engagement_identity.py `board_viewer`), which the step's event never carries (Step
 * Functions keeps its input and history 90 days). The step asks Cognito for them at the call (board-identity.ts),
 * adds them to that one engagement call's claims, and nowhere else: not the event, not the model's context, not a log
 * line, not the answer. An approver whose account is disabled or whose email is unverified gets a tool answer that the
 * boards are unavailable, and no call is made. In a workspace the call names the plan's workspace, whose membership
 * the route resolves itself. A write step never gets the identity.
 */
import type { ConverseCommand, ConverseCommandOutput } from '@aws-sdk/client-bedrock-runtime';
import { describe, expect, it, vi } from 'vitest';
import { buildCatalogue } from '../assistant/tools/catalogue.js';
import { buildProxyEvent, type ApiCall } from '../assistant/tools/internal-api.js';
import { fakeDeps } from '../assistant/tools/test-fixtures.js';
import type { CallerClaims } from '../assistant/types.js';
import { createBoardIdentity, type BoardIdentity } from './board-identity.js';
import type { PlanStepDeps } from './deps.js';
import { planStepDeps } from './deps-fixtures.js';
import { runPlanStep } from './run-step.js';
import { BOARDS_UNAVAILABLE } from './think.js';

const PLAN = 'pl_0123456789ab';
const WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8';
const POOL = 'eu-west-1_AbC123xyz';
const EMAIL = 'jane@example.com';
const CLAIMS = {
  sub: 'sub-1', 'cognito:username': 'jane', 'cognito:groups': 'users', 'voc:acting_subject': 'sub-1',
  'voc:principal': `plan:${PLAN}`,
};
const THINK = { id: 's1', pack: 'core', kind: 'think', title: 'Requests', think: { brief: 'What do people ask for?' } };
const SEARCH_ANSWER = {
  success: true, total: 1, truncated: false,
  items: [{ request_id: 'fr_1', board_id: 'brd_sales', title: 'Dark mode', status: 'open', supporters: 3 }],
};

const answer = (content: NonNullable<NonNullable<ConverseCommandOutput['output']>['message']>['content'],
  stopReason: ConverseCommandOutput['stopReason']): ConverseCommandOutput => ({
  output: { message: { role: 'assistant', content } }, stopReason, $metadata: {}, metrics: undefined, usage: undefined,
});
const SEARCH = answer([{ toolUse: { toolUseId: 't1', name: 'search_feature_requests', input: { query: 'dark' } } }], 'tool_use');

/** An AdminGetUser answer of the approver. */
const account = (enabled: boolean, verified: string) => ({
  Enabled: enabled,
  UserAttributes: [{ Name: 'sub', Value: 'sub-1' }, { Name: 'email', Value: EMAIL }, { Name: 'email_verified', Value: verified }],
});

interface Run {
  result: unknown;
  event: unknown;
  /** The catalogue's engagement calls, each with the claims it carried. */
  reads: { call: ApiCall; claims: CallerClaims }[];
  commands: ConverseCommand[];
  logged: unknown[][];
  identityAsks: number;
}

async function thinkStep(options: { identity?: BoardIdentity; claims?: Record<string, string> } = {}): Promise<Run> {
  const reads: Run['reads'] = [];
  const commands: ConverseCommand[] = [];
  const queue = [SEARCH, answer([{ text: 'Dark mode leads.' }], 'end_turn')];
  const asks = { count: 0 };
  const { identity } = options;
  const tools = fakeDeps({}, {
    invoke: (call, claims) => {
      reads.push({ call, claims: { ...claims } });
      return Promise.resolve(SEARCH_ANSWER);
    },
  });
  const scripted = planStepDeps({
    invoke: () => Promise.reject(new Error('a think step makes no write')),
    converse: (command) => {
      commands.push(command);
      return Promise.resolve(queue.shift() ?? answer([{ text: 'done' }], 'end_turn'));
    },
  });
  const deps: PlanStepDeps = {
    ...scripted,
    catalogue: buildCatalogue(tools),
    ...(options.claims?.['voc:workspace'] === undefined ? {} : {
      membership: { isMember: (ws: string) => Promise.resolve(ws === WS), isActive: (ws: string) => Promise.resolve(ws === WS) },
    }),
    ...(identity === undefined ? {} : { boardIdentity: (claims: CallerClaims) => {
      asks.count += 1;
      return identity(claims);
    } }),
  };
  const event = { plan_id: PLAN, step: THINK, resolved: {}, think_outputs: {}, claims: options.claims ?? CLAIMS };
  const spies = (['log', 'info', 'warn', 'error', 'debug'] as const).map((level) => vi.spyOn(console, level));
  const result = await runPlanStep(event, deps);
  const logged = spies.flatMap((spy) => spy.mock.calls);
  for (const spy of spies) spy.mockRestore();
  return { result, event, reads, commands, logged, identityAsks: asks.count };
}

const cognito = (answerOf: unknown): BoardIdentity => createBoardIdentity(POOL, () => Promise.resolve(answerOf));
/** The text of the tool result the model got back for its search. */
const toolAnswer = (run: Run) => JSON.stringify(run.commands[1]?.input.messages?.at(-1)?.content ?? []);

describe("a think step's board search", () => {
  it("reads as the approver, with the app pool's issuer and their verified email from Cognito, asked at the call", async () => {
    const run = await thinkStep({ identity: cognito(account(true, 'true')) });
    expect(run.result).toMatchObject({ status: 'done', outputs: { summary: 'Dark mode leads.' }, model_calls: 2 });
    expect(run.identityAsks).toBe(1);
    expect(run.reads.map((read) => read.call.path)).toStrictEqual(['/feature-requests/search']);
    expect(run.reads[0]?.claims).toStrictEqual({
      ...CLAIMS, iss: `https://cognito-idp.eu-west-1.amazonaws.com/${POOL}`, email: EMAIL, email_verified: 'true',
    });
  });

  it("keeps the email out of the step's event, the model's context, every log line and the answer", async () => {
    const run = await thinkStep({ identity: cognito(account(true, 'true')) });
    expect(run.reads).toHaveLength(1);
    expect([run.event, run.commands.map((command) => command.input), run.logged, run.result].map((part) => JSON.stringify(part).includes(EMAIL)))
      .toStrictEqual([false, false, false, false]);
  });

  it.each([
    ['a disabled account', account(false, 'true')],
    ['an unverified email', account(true, 'false')],
    ['no account', undefined],
  ])('answers that the boards are unavailable, and calls nothing, for %s', async (_case, user) => {
    const run = await thinkStep({ identity: cognito(user) });
    expect(run.reads).toStrictEqual([]);
    expect(toolAnswer(run)).toContain(BOARDS_UNAVAILABLE);
    expect(run.result).toMatchObject({ status: 'done', outputs: { summary: 'Dark mode leads.' } });
  });

  it('answers that the boards are unavailable when the step has no user pool to ask', async () => {
    const run = await thinkStep();
    expect(run.reads).toStrictEqual([]);
    expect(toolAnswer(run)).toContain(BOARDS_UNAVAILABLE);
  });

  it("names the plan's workspace to the engagement call, beside the board claims, so the route reads that workspace's boards", async () => {
    const claims = { ...CLAIMS, 'voc:workspace': WS };
    const run = await thinkStep({ identity: cognito(account(true, 'true')), claims });
    const read = run.reads[0];
    expect(read?.claims).toMatchObject({ 'voc:workspace': WS, email: EMAIL, email_verified: 'true' });
    const proxy = read === undefined ? {} : buildProxyEvent(read.call, read.claims);
    expect(proxy).toMatchObject({
      headers: { 'X-Workspace-Id': WS },
      requestContext: { authorizer: { claims: { sub: 'sub-1', email: EMAIL, email_verified: 'true' } } },
    });
  });
});

describe('a write step', () => {
  it('never asks for the board identity, and its call carries no email', async () => {
    const asks: CallerClaims[] = [];
    const writes: CallerClaims[] = [];
    const deps: PlanStepDeps = {
      ...planStepDeps({
        invoke: (_call, claims) => {
          writes.push({ ...claims });
          return Promise.resolve({ success: true, project: { project_id: 'proj_9' } });
        },
        converse: () => Promise.reject(new Error('no model call in a write step')),
      }),
      boardIdentity: (claims) => {
        asks.push(claims);
        return cognito(account(true, 'true'))(claims);
      },
    };
    const step = { id: 's2', pack: 'core', kind: 'write', title: 'Create', write: { tool: 'create_project', args: { name: 'Ancillaries' } },
      produces: ['project_id'] };
    const result = await runPlanStep({ plan_id: PLAN, step, resolved: {}, think_outputs: {}, claims: CLAIMS }, deps);
    expect(result).toMatchObject({ status: 'done', outputs: { project_id: 'proj_9' } });
    expect(asks).toStrictEqual([]);
    expect(writes).toStrictEqual([CLAIMS]);
  });
});
