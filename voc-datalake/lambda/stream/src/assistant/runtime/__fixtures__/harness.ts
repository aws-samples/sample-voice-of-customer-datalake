/**
 * Run harness: drives `runAssistant` with scripted Bedrock turns and records
 * every Converse request and toolset request it makes.
 */
import type { BaseEvent } from '@ag-ui/core';
import { EventType } from '@ag-ui/core';
import { afterEach, beforeEach, vi } from 'vitest';
import type { ContentBlock } from '@aws-sdk/client-bedrock-runtime';
import type { ConverseStreamParams } from '../../../bedrock/converse-stream.js';
import { cooldownUntil } from '../../../bedrock/model-fallback.js';
import { ServiceError } from '../../../lib/errors.js';
import type { AssistantToolset, ToolsetOptions } from '../../types.js';
import { UNSET } from '../../tools/test-fixtures.js';
import { parseLambdaEvent } from '../event.js';
import { runAssistant, type RuntimeDeps } from '../run.js';
import {
  bedrockEvents,
  fakeClientTool,
  fakeServerTool,
  fakeToolset,
  lambdaEvent,
  recordingEmitter,
  streamOf,
  type ScriptedTurn,
} from './fakes.js';

const NOW = new Date('2026-03-01T12:00:00Z');

export const searchTool = fakeServerTool('search_feedback', () => Promise.resolve({
  content: 'Found 3 complaints about delivery',
  sources: [{ feedback_id: 'f1', text: 'late' }, { feedback_id: 'f1', text: 'dup' }],
  webSources: [{ title: 'x', url: 'https://x.test' }],
}));

export const createProject = fakeClientTool('create_project', (input) => {
  const name: unknown = typeof input === 'object' && input !== null ? Reflect.get(input, 'name') : null;
  return typeof name === 'string' && name.length > 0
    ? { ok: true, args: { name: name.trim() } }
    : { ok: false, error: 'name is required' };
});

export const updateDocument = fakeClientTool(
  'update_document',
  () => ({ ok: true, args: { project_id: 'p1', document_id: 'd1', content: 'x', change_summary: 's' } }),
  { pack: 'project' },
);

export interface Harness {
  deps: RuntimeDeps;
  calls: ConverseStreamParams[];
  toolsetOptions: ToolsetOptions[];
}

export function harness(
  turns: ScriptedTurn[],
  toolset: AssistantToolset = fakeToolset([searchTool, createProject, updateDocument]),
): Harness {
  const calls: ConverseStreamParams[] = [];
  const toolsetOptions: ToolsetOptions[] = [];
  const script = [...turns];
  return {
    calls,
    toolsetOptions,
    deps: {
      converse: (params) => {
        calls.push({ ...params, messages: structuredClone(params.messages) });
        return streamOf(bedrockEvents(script.shift() ?? { text: 'done' }));
      },
      getToolset: (options) => {
        toolsetOptions.push(options);
        return toolset;
      },
      toolGuidance: () => 'TOOL GUIDANCE',
      // No admin override configured: the runtime falls back to the default model.
      resolveModel: () => Promise.resolve(UNSET.value),
      // No model check yet: every model usable unless a spec gives verdicts.
      checkVerdicts: () => Promise.resolve(undefined),
      webSearchConfigured: () => false,
      // No memories recalled unless a spec scripts them.
      recallMemory: () => Promise.resolve([]),
      now: () => NOW,
    },
  };
}

export async function run(body: unknown, h: Harness, claims?: Record<string, string> | null): Promise<BaseEvent[]> {
  const { emitter, events } = recordingEmitter();
  await runAssistant(parseLambdaEvent(lambdaEvent(body, claims)), emitter, h.deps);
  return events;
}

/**
 * Run `event` as sent from `workspace` (its X-Workspace-Id header; undefined: from none) to its end, the session's last
 * save included.
 */
export async function runSettledIn(workspace: string | undefined, event: Record<string, unknown>,
  deps: RuntimeDeps): Promise<void> {
  const headers = { origin: 'https://app.example.com', ...(workspace === undefined ? {} : { 'X-Workspace-Id': workspace }) };
  const { persisted } = await runAssistant(parseLambdaEvent({ ...event, headers }), recordingEmitter().emitter, deps);
  await persisted;
}

/**
 * A model-run suite's quiet start: the console silenced, its log spy cleared before each case (the suite reads the
 * EMF lines it writes), and every model's cooldown forgotten after each.
 */
export function quietModelRuns(): void {
  silenceConsole();
  beforeEach(() => vi.mocked(console.log).mockClear());
  afterEach(() => cooldownUntil.clear());
}

/** Silence the runtime's structured logs and warnings for every case of the enclosing file. */
export function silenceConsole(): void {
  beforeEach(() => {
    vi.spyOn(console, 'log').mockImplementation(() => {});
    vi.spyOn(console, 'warn').mockImplementation(() => {});
    vi.spyOn(console, 'error').mockImplementation(() => {});
  });
}

export function types(events: BaseEvent[]): string[] {
  return events.map((event) => (event.type === EventType.CUSTOM ? `CUSTOM:${String(event.name)}` : event.type));
}

export function finished(events: BaseEvent[]): BaseEvent {
  const event = events.find((e) => e.type === EventType.RUN_FINISHED);
  if (!event) throw new ServiceError('no RUN_FINISHED');
  return event;
}

/** The first Bedrock call the harness recorded; fails the spec when there was none. */
export function firstCall(h: Harness): ConverseStreamParams {
  const call = h.calls.at(0);
  if (!call) throw new ServiceError('no Bedrock call was recorded');
  return call;
}

/** Names of the tools Bedrock was offered on the first turn. */
export function offeredTools(h: Harness): string[] {
  return (firstCall(h).tools ?? []).flatMap((tool) => (tool.toolSpec?.name === undefined ? [] : [tool.toolSpec.name]));
}

export function lastUserContent(params: ConverseStreamParams): ContentBlock[] {
  return params.messages.at(-1)?.content ?? [];
}

/** The `toolResult` block the runtime hands back for a refused or failed call. */
export function errorToolResult(toolUseId: string, text: string): ContentBlock[] {
  return [{ toolResult: { toolUseId, content: [{ text }], status: 'error' } }];
}

/** The parsed arguments of the last TOOL_CALL_ARGS event (a client tool's normalised args). */
export function lastToolCallArgs(events: BaseEvent[]): unknown {
  const delta: unknown = [...events].reverse().find((e) => e.type === EventType.TOOL_CALL_ARGS)?.delta;
  return JSON.parse(typeof delta === 'string' ? delta : 'null');
}
