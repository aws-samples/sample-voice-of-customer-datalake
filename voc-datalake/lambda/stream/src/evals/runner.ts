/**
 * @fileoverview The assistant eval harness's runner ((B) slice 8): one case through the real assistant loop
 * (`runAssistant`, the real tool catalogue and toolset), with the tools' backends answered from the case's fixtures and
 * the model either recorded (the case's turns, free) or real (an injected `converse`, the production one by the CLI).
 *
 * Each approval card is approved as the browser would: the tool's outcome `executed`, with the case's `executed` data
 * for that tool, and the run resumed, until it answers without a card (at most `MAX_APPROVALS` per turn). The runner
 * records what the rubric reads: the texts, every tool call with its result, every approval with its arguments, and the
 * tokens each model spent. The model for the chat surface is the one the run is given (`model`), the same resolver
 * seam production uses (`resolveModel`), so a comparison swaps it without patching a call site.
 *
 * @module evals/runner
 */
import type { BaseEvent } from '@ag-ui/core';
import { EventType } from '@ag-ui/core';
import type { ConverseStreamOutput } from '@aws-sdk/client-bedrock-runtime';
import { resolveChatModelId, type ConverseStreamParams } from '../bedrock/converse-stream.js';
import { parseLambdaEvent } from '../assistant/runtime/event.js';
import { runAssistant, type RuntimeDeps } from '../assistant/runtime/run.js';
import { bedrockEvents, lambdaEvent, recordingEmitter, runBody, streamOf } from '../assistant/runtime/__fixtures__/fakes.js';
import { buildCatalogue } from '../assistant/tools/catalogue.js';
import { selectToolset, toolGuidance } from '../assistant/tools/registry.js';
import type { ToolDeps } from '../assistant/tools/deps.js';
import type { SessionPersistence } from '../assistant/session/run-session.js';
import { AssistantToolError } from '../assistant/tools/errors.js';
import { fakeDeps } from '../assistant/tools/test-fixtures.js';
import { ServiceError } from '../lib/errors.js';
import { accountAnswer, accountFor, evalStore, type AccountRoute } from './account.js';
import { routeErrorSchema, type EvalCase, type RecordedTurn } from './case.js';
import { EvalError } from './eval-error.js';
import { costOf } from './prices.js';

/** Approvals answered in one turn before the runner stops (a loop of cards is a failure, not a hang). */
export const MAX_APPROVALS = 6;

export interface ToolCall {
  readonly name: string;
  /** The arguments the model sent (parsed; its text when not JSON), when the run kept them. */
  readonly args?: unknown;
  /** The result the model read (a server tool's), or undefined (a write that became a card). */
  readonly result: string | undefined;
  readonly error: boolean;
}

export interface Approval {
  readonly toolName: string;
  readonly args: unknown;
  readonly executed: Readonly<Record<string, unknown>>;
  /** How many texts the run had written when the card was approved: a text at that index or later came after it
   *  (absent in a transcript built by hand: before every text). */
  readonly textsBefore?: number;
}

export interface ModelUsage {
  readonly model: string;
  readonly inputTokens: number;
  readonly outputTokens: number;
  readonly cacheReadTokens: number;
  readonly cacheWriteTokens: number;
}

export interface Transcript {
  /** Every text the assistant wrote, in order (one per model turn that wrote any). */
  readonly texts: readonly string[];
  readonly toolCalls: readonly ToolCall[];
  readonly approvals: readonly Approval[];
  readonly usage: readonly ModelUsage[];
  /** A run that ended in an error (`RUN_ERROR`), its message. */
  readonly runErrors: readonly string[];
  readonly latencyMs: number;
  /** The page window the run sent (`forwardedProps.days`): what a read tool with no `days` reads. Absent: none sent, so
   *  the tools' own default (contract.ts DEFAULT_WINDOW_DAYS, 14). */
  readonly pageWindowDays?: number;
}

/** Where the model's turns come from: the case's recording, or a real model. */
export type ModelSource =
  | { readonly kind: 'recorded' }
  | { readonly kind: 'real'; readonly converse: (params: ConverseStreamParams) => AsyncIterable<ConverseStreamOutput> };

export interface RunOptions {
  readonly source: ModelSource;
  /** The chat surface's model id (the run's `resolveModel`). */
  readonly model: string;
  readonly now?: () => Date;
  readonly clock?: () => number;
  /** The USD this run may still spend: a model call is refused once its spend reaches it (at most one call over). */
  readonly budgetUsd?: number;
  /** The routes every case runs on under its own (account.ts; a test passes fewer to trip the guard). */
  readonly account?: readonly AccountRoute[];
}

/** The error a model call answers once the run's budget is spent (the run then ends in RUN_ERROR, recorded). */
export const BUDGET_SPENT = 'the eval budget is spent: no more model calls in this run';

/** The error a model call answers once a tool reached something unfaked (the case then stops as a harness error). */
const HARNESS_STOPPED = 'a tool reached something the eval does not fake: no more model calls in this run';

const NOW = new Date('2026-12-02T12:00:00Z');

/** The window the browser sends a person who has not picked one (frontend/src/store/timeRanges.ts DEFAULT_TIME_RANGE,
 *  '14d', by import date as it sends it); with none, the prompt and the tools take DEFAULT_WINDOW_DAYS, also 14. */
const PAGE_WINDOW_DAYS = 14;

interface CollectedCall { name: string; args: string; result: string | undefined }

/** One model turn of a run, as the browser keeps it: its text, its tool calls (by id) and its encrypted reasoning. */
interface CollectedTurn { id: string; text: string; callIds: string[]; encrypted: string | undefined }

interface Collected {
  /** The run's text, one paragraph per model turn that wrote any. */
  text: string;
  turns: CollectedTurn[];
  calls: Map<string, CollectedCall>;
  interrupt: { toolCallId: string; toolName: string } | undefined;
  error: string | undefined;
}

/** A string field of an event or object (`''` when it is absent or not a string). */
function textField(source: unknown, name: string): string {
  if (typeof source !== 'object' || source === null) return '';
  const value: unknown = Reflect.get(source, name);
  return typeof value === 'string' ? value : '';
}

function turnOf(out: Collected, id: string): CollectedTurn {
  const found = out.turns.find((turn) => turn.id === id);
  if (found) return found;
  const turn: CollectedTurn = { id, text: '', callIds: [], encrypted: undefined };
  out.turns.push(turn);
  return turn;
}

function interruptOf(outcome: unknown): Collected['interrupt'] {
  if (textField(outcome, 'type') !== 'interrupt') return undefined;
  const interrupts: unknown = typeof outcome === 'object' && outcome !== null ? Reflect.get(outcome, 'interrupts') : undefined;
  const first: unknown = Array.isArray(interrupts) ? interrupts[0] : undefined;
  if (typeof first !== 'object' || first === null) return undefined;
  const metadata: unknown = Reflect.get(first, 'metadata');
  return { toolCallId: textField(first, 'id').replace(/^approval:/, ''), toolName: textField(metadata, 'toolName') };
}

type Handler = (out: Collected, event: BaseEvent) => void;

/** What each event type adds to a run's record (the others add nothing). */
const HANDLERS: Partial<Record<string, Handler>> = {
  [EventType.TEXT_MESSAGE_CONTENT]: (out, event) => { turnOf(out, textField(event, 'messageId')).text += textField(event, 'delta'); },
  [EventType.REASONING_ENCRYPTED_VALUE]: (out, event) => {
    turnOf(out, textField(event, 'entityId')).encrypted = textField(event, 'encryptedValue');
  },
  [EventType.TOOL_CALL_START]: (out, event) => {
    const id = textField(event, 'toolCallId');
    turnOf(out, textField(event, 'parentMessageId')).callIds.push(id);
    out.calls.set(id, { name: textField(event, 'toolCallName'), args: '', result: undefined });
  },
  [EventType.TOOL_CALL_ARGS]: (out, event) => {
    const call = out.calls.get(textField(event, 'toolCallId'));
    if (call) call.args += textField(event, 'delta');
  },
  [EventType.TOOL_CALL_RESULT]: (out, event) => {
    const call = out.calls.get(textField(event, 'toolCallId'));
    if (call) call.result = textField(event, 'content');
  },
  [EventType.RUN_ERROR]: (out, event) => { out.error = textField(event, 'message') || 'error'; },
  [EventType.RUN_FINISHED]: (out, event) => { out.interrupt = interruptOf(Reflect.get(event, 'outcome')); },
};

/** What one run's events say: its turns (text, tool calls, reasoning), the calls' results and the card it ended on. */
export function collect(events: readonly BaseEvent[]): Collected {
  const out: Collected = { text: '', turns: [], calls: new Map(), interrupt: undefined, error: undefined };
  for (const event of events) HANDLERS[event.type]?.(out, event);
  out.text = out.turns.map((turn) => turn.text).filter((text) => text !== '').join('\n\n');
  return out;
}

/** The run as the browser sends it back: each turn's assistant message, then each of its calls' tool message (a
 *  server call's result, the card's outcome); a call with neither (a write that did not become this run's card) is
 *  left out with its tool call. */
function historyOf(seen: Collected, outcome: { toolCallId: string; content: string } | undefined): Record<string, unknown>[] {
  return seen.turns.flatMap((turn) => {
    const answered = turn.callIds.flatMap((callId) => {
      const call = seen.calls.get(callId);
      const content = call?.result ?? (outcome?.toolCallId === callId ? outcome.content : undefined);
      return call === undefined || content === undefined ? [] : [{ callId, call, content }];
    });
    const assistant = {
      id: turn.id, role: 'assistant', content: turn.text,
      ...(turn.encrypted === undefined ? {} : { encryptedValue: turn.encrypted }),
      ...(answered.length === 0 ? {} : { toolCalls: answered.map(({ callId, call }) => (
        { id: callId, type: 'function', function: { name: call.name, arguments: call.args || '{}' } })) }),
    };
    return [assistant, ...answered.map(({ callId, content }) => ({ id: `t_${callId}`, role: 'tool', toolCallId: callId, content }))];
  });
}

function parsed(text: string): unknown {
  try {
    return text === '' ? {} : JSON.parse(text);
  } catch {
    return text;
  }
}

/** The recorded model: the case's turns in order, the rest answered "done". */
function recordedConverse(turns: readonly RecordedTurn[]) {
  const script = [...turns];
  return () => streamOf(bedrockEvents(script.shift() ?? { text: 'done' }));
}

/** A converse that counts each call's tokens against the model it asked for, and refuses a call once `budgetUsd` is
 *  spent (so a run passes its budget by at most the one call that crossed it). */
function metered(converse: (params: ConverseStreamParams) => AsyncIterable<ConverseStreamOutput>, usage: ModelUsage[],
  budgetUsd: number, harnessErrors: readonly string[]) {
  return async function* (params: ConverseStreamParams): AsyncGenerator<ConverseStreamOutput> {
    // Once a tool reached something unfaked the run is the harness's failure: no more paid model calls on it.
    if (harnessErrors.length > 0) throw new EvalError(HARNESS_STOPPED);
    if (costOf(usage) >= budgetUsd) throw new EvalError(BUDGET_SPENT);
    for await (const event of converse(params)) {
      const spent = event.metadata?.usage;
      if (spent) {
        usage.push({ model: resolveChatModelId(params.modelId), inputTokens: spent.inputTokens ?? 0, outputTokens: spent.outputTokens ?? 0,
          cacheReadTokens: spent.cacheReadInputTokens ?? 0, cacheWriteTokens: spent.cacheWriteInputTokens ?? 0 });
      }
      yield event;
    }
  };
}

/** The claims the case's caller has (an admin is in `admins`), and its workspace as the header becomes it. */
function claimsOf(evalCase: EvalCase): Record<string, string> {
  return { sub: 'eval-sub', 'cognito:groups': evalCase.admin ? 'admins' : 'users', email: 'eval@example.com' };
}

function eventFor(evalCase: EvalCase, body: unknown): Record<string, unknown> {
  const event = lambdaEvent(body, claimsOf(evalCase));
  const headers: unknown = Reflect.get(event, 'headers');
  if (evalCase.workspace !== null && typeof headers === 'object' && headers !== null) {
    Reflect.set(headers, 'x-workspace-id', evalCase.workspace.id);
  }
  return event;
}

interface EvalToolDeps {
  readonly deps: ToolDeps;
  readonly harnessErrors: string[];
}

/** What the case's tools reached that neither the case nor the account fakes ("GET /x"; a tool's own model call). */
const TOOL_MODEL_CALL = "converse (a tool's own model call)";

/**
 * The tools' dependencies in an eval: the case's routes, then the account's; nothing else answers. Whatever the run
 * reaches beyond them goes into `harnessErrors` (and fails the tool), so the run stops as a harness error.
 */
export function evalToolDeps(evalCase: EvalCase, account: readonly AccountRoute[] = accountFor(evalCase)): EvalToolDeps {
  const store = evalStore();
  const harnessErrors: string[] = [];
  const routes = evalCase.fixtures.routes;
  const formatted = evalCase.fixtures.reviews.map((review) => `- [${review.source}] ${review.text}`).join('\n');
  const deps = fakeDeps(routes, {
    invoke: (call) => {
      const key = `${call.method} ${call.path}`;
      const answer = key in routes ? { answer: routes[key] } : accountAnswer(account, call);
      if (answer === undefined) {
        harnessErrors.push(key);
        return Promise.reject(new ServiceError(`unfaked route ${key}`));
      }
      // A case route that fails as the backend fails it (`$error`) is the model's to handle, like any refusal.
      const failure = routeErrorSchema.safeParse(answer.answer);
      if (failure.success) return Promise.reject(new AssistantToolError(failure.data.$error.code, failure.data.$error.message));
      return answer.answer instanceof Error ? Promise.reject(answer.answer) : Promise.resolve(answer.answer);
    },
    converse: () => {
      harnessErrors.push(TOOL_MODEL_CALL);
      return Promise.reject(new ServiceError('a tool made its own model call, which an eval does not fake'));
    },
    searchFeedback: () => Promise.resolve({ items: [], formatted: formatted || 'No feedback found matching the search criteria.' }),
    readSourceRun: (source) => Promise.resolve(evalCase.fixtures.sourceRuns[source]),
    searchAppStore: (term) => Promise.resolve(store.search(term)),
    lookupStoreApp: (platform, id) => Promise.resolve(store.lookup(platform, id)),
  });
  return { deps, harnessErrors };
}

/**
 * The session persistence of a case set in a workspace: the caller is a member of it (the case's person is in it), so
 * the run's reads are the workspace's, not refused. The membership answers yes: inside the harness the request names
 * only the case's own workspace (eventFor) and runs only as the eval's caller (claimsOf). In memory: nothing is saved,
 * loaded or stopped. A case outside a workspace gets none, as before (no session saved, the deployment's reads).
 */
function sessionsFor(evalCase: EvalCase): SessionPersistence | undefined {
  if (evalCase.workspace === null) return undefined;
  return {
    store: {
      load: () => Promise.resolve(null),
      put: () => Promise.resolve('written'),
      cancelRequested: () => Promise.resolve(false),
    },
    nowMs: () => NOW.getTime(),
    // An eval's workspace is a member's and stays active: every tool round asks (7.615.00). The case's admin is the
    // workspace's own admin there (8.00.00: the scope's admin inside one is the member's role, resolveRunMember).
    membership: { isMember: () => Promise.resolve(true), isActive: () => Promise.resolve(true),
      memberRole: () => Promise.resolve(evalCase.admin ? 'admin' : 'editor') },
  };
}

function depsFor(evalCase: EvalCase, options: RunOptions, usage: ModelUsage[], tools: EvalToolDeps): RuntimeDeps {
  const sessions = sessionsFor(evalCase);
  const catalogue = buildCatalogue(tools.deps);
  const converse = options.source.kind === 'recorded' ? recordedConverse(evalCase.recorded) : options.source.converse;
  return {
    converse: metered(converse, usage, options.budgetUsd ?? Number.POSITIVE_INFINITY, tools.harnessErrors),
    getToolset: (toolsetOptions) => selectToolset(catalogue, toolsetOptions),
    toolGuidance,
    resolveModel: () => Promise.resolve(options.model),
    // (an eval runs the model it names: no model check)
    checkVerdicts: () => Promise.resolve(undefined),
    webSearchConfigured: () => false,
    recallMemory: () => Promise.resolve([]),
    now: options.now ?? (() => NOW),
    ...(sessions === undefined ? {} : { sessions }),
  };
}

/** What a case's runs add up to, and the conversation the next run is sent. */
interface CaseState {
  readonly evalCase: EvalCase;
  readonly deps: RuntimeDeps;
  readonly texts: string[];
  readonly toolCalls: ToolCall[];
  readonly approvals: Approval[];
  readonly runErrors: string[];
  readonly messages: Record<string, unknown>[];
  readonly runs: { count: number };
  /** What the tools reached unfaked (evalToolDeps); any stops the case. */
  readonly harnessErrors: readonly string[];
  readonly usage: readonly ModelUsage[];
}

/** A run whose tools reached anything unfaked is the harness's failure, never the model's: it stops the case. */
function guard(state: CaseState): void {
  const [first] = state.harnessErrors;
  if (first === undefined) return;
  throw new EvalError(`harness error: a tool reached ${first}, which neither the case nor the account fakes `
    + `(the case spent ${costOf(state.usage).toFixed(4)} USD)`);
}

/** One run of the assistant on the conversation so far (resuming a card when `resume` says so), recorded. */
async function runOnce(state: CaseState, resume: readonly unknown[] | undefined): Promise<Collected> {
  state.runs.count += 1;
  const body = runBody({ runId: `run-${String(state.runs.count)}`, messages: structuredClone(state.messages),
    forwardedProps: { page: state.evalCase.page, days: PAGE_WINDOW_DAYS, dateBasis: 'imported' }, ...(resume ? { resume } : {}) });
  const { emitter, events } = recordingEmitter();
  await runAssistant(parseLambdaEvent(eventFor(state.evalCase, body)), emitter, state.deps);
  guard(state);
  const seen = collect(events);
  if (seen.text !== '') state.texts.push(seen.text);
  if (seen.error !== undefined) state.runErrors.push(seen.error);
  for (const call of seen.calls.values()) {
    state.toolCalls.push({ name: call.name, args: parsed(call.args), result: call.result, error: call.result?.startsWith('Error') ?? false });
  }
  return seen;
}

/** Approve the run's card as the browser would: its outcome into the conversation; the resume entry for the next run. */
function approve(state: CaseState, seen: Collected, interrupt: NonNullable<Collected['interrupt']>): unknown[] {
  const { toolCallId, toolName } = interrupt;
  // A case that lists nothing for the write: what the backend answers. An approved plan always comes back with its id (a
  // case that expects no card lists none, yet a model may propose one; 7.269.00's rerun).
  const executed = state.evalCase.fixtures.executed[toolName] ?? (toolName === 'propose_plan' ? { plan_id: 'pl_0e0a1c000000' } : {});
  state.approvals.push({ toolName, args: parsed(seen.calls.get(toolCallId)?.args ?? ''), executed, textsBefore: state.texts.length });
  const content = JSON.stringify({ status: 'executed', summary: `${toolName} done`, data: executed });
  state.messages.push(...historyOf(seen, { toolCallId, content }));
  return [{ interruptId: `approval:${toolCallId}`, status: 'resolved', payload: { approved: true } }];
}

/** One of the person's turns: run, approve each card, run again, until an answer without a card (or MAX_APPROVALS). */
async function runTurn(state: CaseState, index: number, turn: string): Promise<void> {
  state.messages.push({ id: `u${String(index)}`, role: 'user', content: turn });
  const pending: { resume: unknown[] | undefined } = { resume: undefined };
  for (const approved of Array.from({ length: MAX_APPROVALS + 1 }, (_, n) => n)) {
    const seen = await runOnce(state, pending.resume);
    if (seen.interrupt === undefined || approved === MAX_APPROVALS) {
      state.messages.push(...historyOf(seen, undefined));
      return;
    }
    pending.resume = approve(state, seen, seen.interrupt);
  }
}

/** Run `evalCase` to its end (every turn, every card approved) and record what the rubric reads. */
export async function runCase(evalCase: EvalCase, options: RunOptions): Promise<Transcript> {
  const clock = options.clock ?? Date.now;
  const started = clock();
  const usage: ModelUsage[] = [];
  const tools = evalToolDeps(evalCase, options.account);
  const state: CaseState = { evalCase, deps: depsFor(evalCase, options, usage, tools), texts: [], toolCalls: [], approvals: [],
    runErrors: [], messages: [], runs: { count: 0 }, harnessErrors: tools.harnessErrors, usage };
  for (const [index, turn] of evalCase.turns.entries()) await runTurn(state, index, turn);
  return { texts: state.texts, toolCalls: state.toolCalls, approvals: state.approvals, usage, runErrors: state.runErrors,
    latencyMs: clock() - started, pageWindowDays: PAGE_WINDOW_DAYS };
}
