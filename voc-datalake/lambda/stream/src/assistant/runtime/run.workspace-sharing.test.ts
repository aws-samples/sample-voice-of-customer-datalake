/**
 * Since 8.00.00 the shared stores are split per workspace on every deployment: a chat run in a workspace never asks
 * whether it shares the deployment's data, hands its tools no such flag, and a write made there (a project's create,
 * a participant list's) goes to its card, never refused for sharing.
 */
import { describe, expect, it } from 'vitest';
import { EventType } from '@ag-ui/core';
import type { WorkspaceSharing } from '../session/workspace-sharing.js';
import { buildCatalogue } from '../tools/catalogue.js';
import { selectToolset } from '../tools/registry.js';
import { fakeDeps } from '../tools/test-fixtures.js';
import { parseLambdaEvent } from './event.js';
import { runAssistant, type RuntimeDeps } from './run.js';
import { emptySessionStore, fakeServerTool, fakeToolset, lambdaEvent, recordingEmitter, runBody } from './__fixtures__/fakes.js';
import { finished, harness, silenceConsole, type Harness } from './__fixtures__/harness.js';
import { FIXTURE_WS, membershipOf } from './__fixtures__/membership.js';

silenceConsole();

const WS = FIXTURE_WS;
const member = membershipOf('user-sub-1');
/** A reader that would still say the workspace shares, recording each workspace it was asked about. */
const legacySharing = (asked: string[]): WorkspaceSharing => ({
  refusalIn: (workspace) => {
    asked.push(workspace);
    return Promise.resolve('shared');
  },
});

function inWorkspace(h: Harness, sharing: WorkspaceSharing): { deps: RuntimeDeps; event: ReturnType<typeof lambdaEvent> } {
  const event = lambdaEvent(runBody({ messages: [{ id: 'u1', role: 'user', content: 'Make a project for refunds' }] }));
  // (the fixture's own headers, `origin` alone, with the workspace named)
  event.headers = { origin: 'https://app.example.com', 'X-Workspace-Id': WS };
  const deps: RuntimeDeps = { ...h.deps, sessions: { store: emptySessionStore, nowMs: () => 0, membership: member },
    workspaceSharing: sharing };
  return { deps, event };
}

describe('a chat run in a workspace', () => {
  it('never asks whether it shares the deployment\'s data and hands its tools no such flag', async () => {
    const asked: string[] = [];
    const seen: unknown[] = [];
    const tool = fakeServerTool('search_feedback', (_input, ctx) => {
      seen.push([ctx.workspaceSharesDeployment, ctx.workspaceSharedSentence]);
      return Promise.resolve({ content: 'none' });
    });
    const h = harness([{ toolUses: [{ id: 't1', name: 'search_feedback', input: { query: 'late' } }] }, { text: 'done' }],
      fakeToolset([tool]));
    const { deps, event } = inWorkspace(h, legacySharing(asked));
    const { persisted } = await runAssistant(parseLambdaEvent(event), recordingEmitter().emitter, deps);
    await persisted;
    expect([asked, seen]).toStrictEqual([[], [[undefined, undefined]]]);
  });

  it('takes a project\'s create to its card, never refused for sharing', async () => {
    const h = harness([{ toolUses: [{ id: 'tu_p', name: 'create_project', input: { name: 'Refunds' } }] }]);
    const catalogue = buildCatalogue(fakeDeps());
    h.deps.getToolset = (options) => selectToolset(catalogue, options);
    const { deps, event } = inWorkspace(h, legacySharing([]));
    const { emitter, events } = recordingEmitter();
    const { persisted } = await runAssistant(parseLambdaEvent(event), emitter, deps);
    await persisted;
    expect(finished(events).outcome).toMatchObject({ type: 'interrupt', interrupts: [{ toolCallId: 'tu_p' }] });
    expect(events.some((one) => one.type === EventType.TOOL_CALL_START)).toBe(true);
  });
});
