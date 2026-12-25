/**
 * The chat run's model picks per workspace (8.00.00, every feature per workspace): a run in a workspace asks for the
 * chat model and the model check's verdicts of that workspace (bedrock/model-override.ts reads its picks over the
 * deployment's default), and a run that names no workspace asks for the deployment's.
 */
import { describe, expect, it } from 'vitest';
import { parseLambdaEvent } from './event.js';
import { runAssistant, type RuntimeDeps } from './run.js';
import { emptySessionStore, lambdaEvent, recordingEmitter, runBody } from './__fixtures__/fakes.js';
import { harness, silenceConsole } from './__fixtures__/harness.js';
import { FIXTURE_WS, membershipOf } from './__fixtures__/membership.js';

silenceConsole();

/** The scope each of the run's model reads was asked for: the pick's, then the verdicts'. */
async function scopesAsked(workspace: string | undefined): Promise<(string | undefined)[]> {
  const asked: (string | undefined)[] = [];
  // Each read records the scope it was asked for and answers nothing configured (the default model, no check).
  const recorded = (scope?: string): Promise<undefined> => {
    asked.push(scope);
    return Promise.resolve(undefined);
  };
  const h = harness([{ text: 'done' }]);
  const deps: RuntimeDeps = {
    ...h.deps,
    resolveModel: recorded,
    checkVerdicts: recorded,
    sessions: { store: emptySessionStore, nowMs: () => 0, membership: membershipOf('user-sub-1') },
  };
  const event = lambdaEvent(runBody({ messages: [{ id: 'u1', role: 'user', content: 'Which model answers?' }] }));
  event.headers = { origin: 'https://app.example.com', ...(workspace === undefined ? {} : { 'X-Workspace-Id': workspace }) };
  const { persisted } = await runAssistant(parseLambdaEvent(event), recordingEmitter().emitter, deps);
  await persisted;
  return asked;
}

describe("a chat run's model", () => {
  it("is its workspace's pick, with its workspace's verdicts", async () => {
    expect(await scopesAsked(FIXTURE_WS)).toStrictEqual([FIXTURE_WS, FIXTURE_WS]);
  });

  it("is the deployment's for a run that names no workspace", async () => {
    expect(await scopesAsked(undefined)).toStrictEqual([undefined, undefined]);
  });
});
