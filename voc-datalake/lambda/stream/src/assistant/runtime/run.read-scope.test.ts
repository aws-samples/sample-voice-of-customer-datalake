/**
 * (B) slice 1: the chat run hands its tools the read scope its session owner says (tools/read-scope.ts): a member's
 * workspace; refused for a named workspace with no owner (an entered platform admin, no session table); the deployment
 * when no workspace is named.
 */
import { describe, expect, it } from 'vitest';
import type { AssistantRunContext } from '../types.js';
import type { SessionStore } from '../session/store.js';
import type { WorkspaceMembership } from '../session/workspace-member.js';
import { parseLambdaEvent } from './event.js';
import { runAssistant, type RuntimeDeps } from './run.js';
import { fakeServerTool, fakeToolset, lambdaEvent, recordingEmitter, runBody } from './__fixtures__/fakes.js';
import { harness, silenceConsole } from './__fixtures__/harness.js';

silenceConsole();

const WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8';
const member = (...members: string[]): WorkspaceMembership => ({
  isMember: (ws, sub) => Promise.resolve(ws === WS && members.includes(sub)),
  isActive: (ws) => Promise.resolve(ws === WS),
});
const store: SessionStore = { load: () => Promise.resolve(null), cancelRequested: () => Promise.resolve(false), put: () => Promise.resolve('written') };

async function scopeSeen(options: { ws?: string; membership?: WorkspaceMembership; sessions?: boolean; claims?: Record<string, string> }) {
  const seen: AssistantRunContext['readScope'][] = [];
  const tool = fakeServerTool('search_feedback', (_input, ctx) => { seen.push(ctx.readScope); return Promise.resolve({ content: 'none' }); });
  const h = harness([{ toolUses: [{ id: 't1', name: 'search_feedback', input: { query: 'late' } }] }, { text: 'done' }], fakeToolset([tool]));
  const event = lambdaEvent(runBody(), options.claims);
  if (options.ws !== undefined) event.headers = { ...(event.headers as Record<string, string>), 'X-Workspace-Id': options.ws };
  const deps: RuntimeDeps = options.sessions === false
    ? h.deps
    : { ...h.deps, sessions: { store, nowMs: () => 0, ...(options.membership ? { membership: options.membership } : {}) } };
  const { persisted } = await runAssistant(parseLambdaEvent(event), recordingEmitter().emitter, deps);
  await persisted;
  return seen;
}

describe('the read scope a chat run hands its tools', () => {
  it('is the workspace for its member', async () => {
    expect(await scopeSeen({ ws: WS, membership: member('user-sub-1') })).toStrictEqual([{ kind: 'workspace', workspace: WS }]);
  });

  it('is refused for an entered platform admin who is not a member', async () => {
    expect(await scopeSeen({ ws: WS, membership: member(), claims: { sub: 'user-sub-1', 'cognito:groups': '[platform-admins, users]' } }))
      .toStrictEqual([{ kind: 'refused' }]);
  });

  it('is refused for a named workspace on a deployment with no session table', async () => {
    expect(await scopeSeen({ ws: WS, sessions: false })).toStrictEqual([{ kind: 'refused' }]);
  });

  it('is the deployment when no workspace is named', async () => {
    expect(await scopeSeen({ membership: member('user-sub-1') })).toStrictEqual([{ kind: 'deployment' }]);
    expect(await scopeSeen({ sessions: false })).toStrictEqual([{ kind: 'deployment' }]);
  });
});
