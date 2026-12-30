/**
 * A chat run counts its model calls to the workspace it acts in (lib/usage-meter.ts): the cost rollup's
 * `bedrock_usage` lines carry it, so the platform console's cost per workspace includes the assistant. The workspace is
 * the verified member's (8.00.00 review): a header no membership backs (an entered platform admin who is not a member,
 * no session table) runs on, and counts to, the deployment's.
 */
import { beforeEach, describe, expect, it } from 'vitest';

import { currentAttribution, resetAttribution } from '../../lib/usage-meter.js';
import { emptySessionStore, lambdaEvent, recordingEmitter, runBody } from './__fixtures__/fakes.js';
import { harness } from './__fixtures__/harness.js';
import { FIXTURE_WS, membershipOf } from './__fixtures__/membership.js';
import { parseLambdaEvent } from './event.js';
import { runAssistant, type RuntimeDeps } from './run.js';

const WS = FIXTURE_WS;
const PLATFORM_ADMIN = { sub: 'user-sub-1', 'cognito:groups': '[platform-admins, users]' };

interface RunIn {
  workspace?: string;
  /** The members of WS the session table's membership knows; none: no session table at all. */
  members?: string[];
  claims?: Record<string, string>;
}

/** One run, its request naming `workspace` in `X-Workspace-Id`; the workspaces its model picks and checks were read for. */
async function runIn({ workspace, members, claims }: RunIn): Promise<(string | undefined)[]> {
  const event = lambdaEvent(runBody(), claims);
  if (workspace !== undefined) event.headers = { origin: 'https://app.example.com', 'X-Workspace-Id': workspace };
  const h = harness([{ text: 'x' }]);
  const asked: (string | undefined)[] = [];
  const deps: RuntimeDeps = {
    ...h.deps,
    resolveModel: (scope) => { asked.push(scope); return h.deps.resolveModel(scope); },
    checkVerdicts: (scope) => { asked.push(scope); return h.deps.checkVerdicts(scope); },
    ...(members === undefined ? {} : { sessions: { store: emptySessionStore, nowMs: () => 0, membership: membershipOf(...members) } }),
  };
  const { persisted } = await runAssistant(parseLambdaEvent(event), recordingEmitter().emitter, deps);
  await persisted;
  return asked;
}

beforeEach(() => resetAttribution());

describe("a chat run's model calls", () => {
  it("count to the workspace its member's run acts in, on that workspace's model picks", async () => {
    expect(await runIn({ workspace: WS, members: ['user-sub-1'] })).toStrictEqual([WS, WS]);
    expect(currentAttribution()).toBe(WS);
  });

  it('count to the deployment for a request that names none', async () => {
    expect(await runIn({})).toStrictEqual([undefined, undefined]);
    expect(currentAttribution()).toBe('DEPLOYMENT');
  });

  it("never count to, nor read the picks of, a workspace the caller is no member of (a platform admin's token)", async () => {
    expect(await runIn({ workspace: WS, members: [], claims: PLATFORM_ADMIN })).toStrictEqual([undefined, undefined]);
    expect(currentAttribution()).toBe('DEPLOYMENT');
  });

  it('never count to a named workspace when no membership can be read (no session table)', async () => {
    expect(await runIn({ workspace: WS })).toStrictEqual([undefined, undefined]);
    expect(currentAttribution()).toBe('DEPLOYMENT');
  });
});
