/**
 * The server says why, whatever the model writes (7.272.00's live check: propose_plan was refused for a workspace
 * that shares the deployment's data, then the model proposed a reduced card and streamed no text, so the user never
 * saw the reason). When the workspace refuses a plan's write for sharing the deployment's data, the stream itself
 * emits the server's sentence as an assistant message, once per run; a later card of the same run, accepted only
 * with no refused write, carries the same notice. In a workspace with its own data neither happens.
 */
import { describe, expect, it } from 'vitest';
import type { BaseEvent } from '@ag-ui/core';
import { EventType } from '@ag-ui/core';
import { PLAN_FIXTURES } from '../plan/plan-fixtures.js';
import type { SessionStore } from '../session/store.js';
import type { WorkspaceMembership } from '../session/workspace-member.js';
import {
  SHARED_MOVED_ASK_ADMINISTRATOR, SHARED_UNTIL_SWITCHED, SHARED_UNTIL_SWITCHED_MOVED, type WorkspaceSharing,
} from '../session/workspace-sharing.js';
import { buildCatalogue } from '../tools/catalogue.js';
import { selectToolset } from '../tools/registry.js';
import { fakeDeps } from '../tools/test-fixtures.js';
import { parseLambdaEvent } from './event.js';
import { runAssistant, type RuntimeDeps } from './run.js';
import { lambdaEvent, recordingEmitter, runBody } from './__fixtures__/fakes.js';
import { finished, harness, silenceConsole } from './__fixtures__/harness.js';

silenceConsole();

const WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8';
const ADMIN = { sub: 'user-sub-1', 'cognito:groups': 'admins' };
const member: WorkspaceMembership = { isMember: (ws, sub) => Promise.resolve(ws === WS && sub === 'user-sub-1') };
const store: SessionStore = { load: () => Promise.resolve(null), cancelRequested: () => Promise.resolve(false), put: () => Promise.resolve('written') };

type RawPlan = { schema: string; goal: string; steps: { pack: string }[] };
const fixture = PLAN_FIXTURES.find((candidate) => candidate.name === 'valid-one-plan-three-imports');
const fullPlan = fixture?.plan as RawPlan;
/** The same imports alone: no write this workspace refuses. */
const importsOnly: RawPlan = { ...fullPlan, goal: 'Import the reviews', steps: fullPlan.steps.filter((step) => step.pack === 'scrapers') };

/** The full plan, then the imports alone: in a workspace that shares, one refusal, then the card. */
// `propose` scripts one propose_plan per model turn, in order, and returns the run's events.
const FULL_THEN_IMPORTS: RawPlan[] = [fullPlan, importsOnly];

async function propose(shares: boolean, plans: RawPlan[] = FULL_THEN_IMPORTS,
  sentence: string = SHARED_UNTIL_SWITCHED): Promise<BaseEvent[]> {
  const h = harness(plans.map((plan, index) => ({
    toolUses: [{ id: plan === importsOnly ? 'tu_imports' : `tu_full_${index}`, name: 'propose_plan', input: plan }],
  })));
  const catalogue = buildCatalogue(fakeDeps());
  h.deps.getToolset = (options) => selectToolset(catalogue, options);
  const event = lambdaEvent(runBody({ messages: [{ id: 'u1', role: 'user', content: 'Import the reviews and make a project' }] }), ADMIN);
  event.headers = { ...(event.headers as Record<string, string>), 'X-Workspace-Id': WS };
  const sharing: WorkspaceSharing = {
    sharesDeployment: () => Promise.resolve(shares),
    refusalIn: () => Promise.resolve(shares ? sentence : undefined),
  };
  const deps: RuntimeDeps = { ...h.deps, sessions: { store, nowMs: () => 0, membership: member }, workspaceSharing: sharing };
  const { emitter, events } = recordingEmitter();
  const { persisted } = await runAssistant(parseLambdaEvent(event), emitter, deps);
  await persisted;
  return events;
}

/** The text of every assistant message the run streamed. */
const texts = (events: BaseEvent[]): string[] => events.flatMap((event) =>
  (event.type === EventType.TEXT_MESSAGE_CONTENT ? [(event as BaseEvent & { delta: string }).delta] : []));

describe('a plan refused for a workspace that shares the deployment\'s data', () => {
  it('has the stream tell the user the server\'s sentence itself, once, whatever the model writes', async () => {
    const shown = texts(await propose(true)).filter((text) => text.includes(SHARED_UNTIL_SWITCHED));
    expect(shown).toStrictEqual([SHARED_UNTIL_SWITCHED]);
  });

  it('says it once in a run whose model proposes the refused plan twice before a card', async () => {
    const events = await propose(true, [fullPlan, fullPlan, importsOnly]);
    expect(texts(events).filter((text) => text.includes(SHARED_UNTIL_SWITCHED))).toStrictEqual([SHARED_UNTIL_SWITCHED]);
    const outcome = finished(events).outcome as { interrupts?: { toolCallId: string; message: string }[] };
    expect(outcome.interrupts?.map((interrupt) => interrupt.toolCallId)).toStrictEqual(['tu_imports']);
  });

  it('accepts a later plan with no refused write, its card carrying the same notice', async () => {
    const outcome = finished(await propose(true)).outcome as { type: string; interrupts?: { toolCallId: string; message: string }[] };
    expect(outcome.type).toBe('interrupt');
    expect(outcome.interrupts?.map((interrupt) => interrupt.toolCallId)).toStrictEqual(['tu_imports']);
    expect(outcome.interrupts?.[0]?.message.startsWith(`${SHARED_UNTIL_SWITCHED} `)).toBe(true);
  });

  it('says nothing of the kind in a workspace with its own data, where the full plan is its card', async () => {
    const events = await propose(false);
    expect(texts(events).some((text) => text.includes(SHARED_UNTIL_SWITCHED))).toBe(false);
    const outcome = finished(events).outcome as { interrupts?: { toolCallId: string; message: string }[] };
    expect(outcome.interrupts?.map((interrupt) => interrupt.toolCallId)).toStrictEqual(['tu_full_0']);
    expect(outcome.interrupts?.[0]?.message.includes(SHARED_UNTIL_SWITCHED)).toBe(false);
  });
});

// The route split, slice D: after the move the server refuses by a moved sentence, which points to default or asks an
// administrator; the stream's notice and the card that follows say that sentence, never the one before the move.
describe('a plan refused after the move into default', () => {
  /** The run's notice and its card, for a workspace the server refuses by `sentence`. */
  async function saysOnce(sentence: string): Promise<void> {
    const events = await propose(true, FULL_THEN_IMPORTS, sentence);
    expect(texts(events).filter((text) => text.includes(sentence))).toStrictEqual([sentence]);
    expect(texts(events).some((text) => text.includes(SHARED_UNTIL_SWITCHED))).toBe(false);
    const outcome = finished(events).outcome as { interrupts?: { toolCallId: string; message: string }[] };
    expect(outcome.interrupts?.[0]?.message.startsWith(`${sentence} `)).toBe(true);
  }

  it('has the stream say the sentence pointing to default, once, and the card carry it', async () => {
    await expect(saysOnce(SHARED_UNTIL_SWITCHED_MOVED)).resolves.toBeUndefined();
  });

  it('has the stream say the sentence asking an administrator, once, and the card carry it', async () => {
    await expect(saysOnce(SHARED_MOVED_ASK_ADMINISTRATOR)).resolves.toBeUndefined();
  });
});
