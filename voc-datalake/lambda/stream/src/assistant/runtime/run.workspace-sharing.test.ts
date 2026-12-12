/**
 * A chat run in a workspace reads, once at its start, whether that workspace still shares the deployment's data (the
 * server's rule over its own `META` slug, session/workspace-sharing.ts), and hands its tools the answer; anything that
 * cannot tell fails closed. A direct write the workspace refuses is then refused before its card, in the server's
 * sentence, and goes to its card where the workspace has its own data.
 */
import { describe, expect, it } from 'vitest';
import { EventType } from '@ag-ui/core';
import type { AssistantRunContext } from '../types.js';
import type { SessionStore } from '../session/store.js';
import type { WorkspaceMembership } from '../session/workspace-member.js';
import { SHARED_UNTIL_SWITCHED, type WorkspaceSharing } from '../session/workspace-sharing.js';
import { buildCatalogue } from '../tools/catalogue.js';
import { selectToolset } from '../tools/registry.js';
import { fakeDeps } from '../tools/test-fixtures.js';
import { nth } from '../../lib/nth-fixtures.js';
import { parseLambdaEvent } from './event.js';
import { runAssistant, type RuntimeDeps } from './run.js';
import { fakeServerTool, fakeToolset, lambdaEvent, recordingEmitter, runBody } from './__fixtures__/fakes.js';
import { finished, harness, lastUserContent, silenceConsole, type Harness } from './__fixtures__/harness.js';

silenceConsole();

const WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8';
const member: WorkspaceMembership = { isMember: (ws, sub) => Promise.resolve(ws === WS && sub === 'user-sub-1') };
const store: SessionStore = { load: () => Promise.resolve(null), cancelRequested: () => Promise.resolve(false), put: () => Promise.resolve('written') };
/** A sharing read answering `answer`, recording each workspace it was asked about in `asked`. */
const sharingOf = (answer: boolean | Error, asked: string[] = []): WorkspaceSharing => ({
  sharesDeployment: (workspace) => {
    asked.push(workspace);
    return answer instanceof Error ? Promise.reject(answer) : Promise.resolve(answer);
  },
  // The sentence it refuses by (slice D): the one before the move when it shares, none when it does not.
  refusalIn: (workspace) => {
    asked.push(workspace);
    if (answer instanceof Error) return Promise.reject(answer);
    return Promise.resolve(answer ? SHARED_UNTIL_SWITCHED : undefined);
  },
});
const PLATFORM_ADMIN = { sub: 'admin-sub-9', 'cognito:groups': '[platform-admins, users]' };

function withWorkspace(h: Harness, sharing: WorkspaceSharing | undefined, ws: string | null,
  claims?: Record<string, string>): { deps: RuntimeDeps; event: ReturnType<typeof lambdaEvent> } {
  const event = lambdaEvent(runBody({ messages: [{ id: 'u1', role: 'user', content: 'Make a project for refunds' }] }), claims);
  if (ws !== null) event.headers = { ...(event.headers as Record<string, string>), 'X-Workspace-Id': ws };
  const deps: RuntimeDeps = { ...h.deps, sessions: { store, nowMs: () => 0, membership: member },
    ...(sharing === undefined ? {} : { workspaceSharing: sharing }) };
  return { deps, event };
}

async function flagSeen(sharing: WorkspaceSharing | undefined, ws: string | null = WS,
  claims?: Record<string, string>): Promise<AssistantRunContext['workspaceSharesDeployment'][]> {
  const seen: AssistantRunContext['workspaceSharesDeployment'][] = [];
  const tool = fakeServerTool('search_feedback', (_input, ctx) => {
    seen.push(ctx.workspaceSharesDeployment);
    return Promise.resolve({ content: 'none' });
  });
  const h = harness([{ toolUses: [{ id: 't1', name: 'search_feedback', input: { query: 'late' } }] }, { text: 'done' }], fakeToolset([tool]));
  const { deps, event } = withWorkspace(h, sharing, ws, claims);
  const { persisted } = await runAssistant(parseLambdaEvent(event), recordingEmitter().emitter, deps);
  await persisted;
  return seen;
}

describe('whether a chat run\'s workspace shares the deployment\'s data', () => {
  it('is the server\'s answer for a member\'s workspace, and absent outside a workspace', async () => {
    expect([await flagSeen(sharingOf(true)), await flagSeen(sharingOf(false)), await flagSeen(sharingOf(true), null)])
      .toStrictEqual([[true], [false], [undefined]]);
  });

  it('is read once per run in a workspace, and never outside one', async () => {
    const asked: string[] = [];
    await flagSeen(sharingOf(true, asked));
    await flagSeen(sharingOf(true, asked), null);
    expect(asked).toStrictEqual([WS]);
  });

  it('is the named workspace\'s own answer for an entered platform admin who is not a member', async () => {
    const asked: string[] = [];
    expect(await flagSeen(sharingOf(false, asked), WS, PLATFORM_ADMIN)).toStrictEqual([false]);
    expect(asked).toStrictEqual([WS]);
  });

  it('never reads a malformed workspace id (the run refuses it at its start, before any tool)', async () => {
    const asked: string[] = [];
    expect(await flagSeen(sharingOf(false, asked), 'not-a-workspace', PLATFORM_ADMIN)).toStrictEqual([]);
    expect(asked).toStrictEqual([]);
  });

  it('fails closed when it cannot be told: a read that errors, or no reader', async () => {
    expect([await flagSeen(sharingOf(new Error('throttled'))), await flagSeen(undefined)]).toStrictEqual([[true], [true]]);
  });
});

describe('a direct write the workspace refuses', () => {
  async function proposeProject(shares: boolean) {
    const h = harness([
      { toolUses: [{ id: 'tu_p', name: 'create_project', input: { name: 'Refunds' } }] },
      { text: 'That cannot be done in this workspace.' },
    ]);
    const catalogue = buildCatalogue(fakeDeps());
    h.deps.getToolset = (options) => selectToolset(catalogue, options);
    const { deps, event } = withWorkspace(h, sharingOf(shares), WS);
    const { emitter, events } = recordingEmitter();
    const { persisted } = await runAssistant(parseLambdaEvent(event), emitter, deps);
    await persisted;
    return { h, events };
  }

  it('is refused before its card in a workspace that shares, in the server\'s sentence', async () => {
    const { h, events } = await proposeProject(true);
    const refusal = nth(lastUserContent(nth(h.calls, 1)), 0);
    expect(refusal.toolResult).toMatchObject({ toolUseId: 'tu_p', status: 'error' });
    expect(refusal.toolResult?.content?.at(0)).toMatchObject({ text: expect.stringContaining(SHARED_UNTIL_SWITCHED) });
    expect(finished(events)).toMatchObject({ outcome: { type: 'success' } });
  });

  it('goes to its card where the workspace has its own data', async () => {
    const { events } = await proposeProject(false);
    expect(finished(events).outcome).toMatchObject({ type: 'interrupt', interrupts: [{ toolCallId: 'tu_p' }] });
    expect(events.some((event) => event.type === EventType.TOOL_CALL_START)).toBe(true);
  });
});
