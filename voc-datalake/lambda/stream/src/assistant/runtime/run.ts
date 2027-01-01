/**
 * One assistant run, end to end:
 *
 *   body → RunAgentInput → RUN_STARTED → identity → forwardedProps + limits →
 *   toolset + model → CUSTOM assistant.context → Bedrock messages (flattened
 *   history + structured tail) → agent loop (polling Stop) → [CUSTOM assistant.stopped] → CUSTOM assistant.sources →
 *   RUN_FINISHED (success | interrupt)
 *
 * Any error becomes RUN_ERROR{message, code} and the run ends; the HTTP status
 * stays 200 because the SSE headers are already sent.
 */
import type { Message as AguiMessage, ResumeEntry, RunFinishedOutcome, UserMessage } from '@ag-ui/core';
import type { ContentBlock, Message } from '@aws-sdk/client-bedrock-runtime';
import { AGUI_PROTOCOL_VERSION, CUSTOM_EVENTS, type ForwardedProps, type Mentions } from '../contract.js';
import type {
  AssistantRunContext,
  AssistantToolset,
  CallerClaims,
  FeedbackSource,
  LibrarySourceRef,
  ToolsetOptions,
  WebSourceRef,
} from '../types.js';
import { resolveChatModelId } from '../../bedrock/converse-stream.js';
import { checkedStart } from '../../bedrock/model-fallback.js';
import type { Verdicts } from '../../bedrock/model-pick.js';
import { ValidationError } from '../../lib/errors.js';
import { attributeFrom } from '../../lib/usage-meter.js';
import { rethrowWorkspaceTokenCap } from '../../lib/workspace-token-cap.js';
import { ProjectAccessLedger } from '../tools/project-access.js';
import { readScopeForOwner, type ReadScope } from '../tools/read-scope.js';
import { withoutDocumentGeneration, withoutProjectWrites } from '../tools/registry.js';
import { events, type Emitter } from './emitter.js';
import { NoModelAvailableError, isClientError, toRunError } from './errors.js';
import { extractCallerClaims, getBodyText, isAdminCaller, type LambdaEvent } from './event.js';
import { flatTurnsToBedrock, flattenHistory } from './flatten.js';
import { enforceLimits, isUserMessage, lastUserIndex, parseForwardedProps, parseRunAgentInput, textOfParts } from './input.js';
import { runAgentLoop, type ConverseFn } from './loop.js';
import { briefForRun, buildCompanyBlock, type LoadCompanyBrief } from './company-brief.js';
import { restrictionForRun, type LoadCategoryRestriction } from './category-restriction.js';
import { aiWritingForRun, type AiWritingPolicy, type LoadAiWritingPolicy } from './ai-writing.js';
import { buildMemoryBlock, recallForRun, type RecallMemory } from './memory-recall.js';
import { buildPageContextBlock, withDataBlocks } from './page-context.js';
import { preloadDefaultProject, type ProjectPreload } from './preload.js';
import { buildDynamicPrompt, buildStaticPrompt } from './system-prompt.js';
import { buildTail, inspectTail } from './tail.js';
import { logUsage, toAguiUsage, type UsageTotals } from './usage.js';
import { createSessionEmitter, startRunSession, type SessionEmitter, type SessionPersistence } from '../session/run-session.js';
import { stopKeyFor, watchForStop, type CancelWatch } from '../session/cancel.js';
import type { PersonaRound } from './persona-round.js';
import type { FocusGroupOutcome, FocusGroupRunner } from './focus-group.js';
import {
  supportsDocumentBlocks, withLibraryDocuments, type LibraryMentions, type LibraryMentionsInput,
} from './library-mentions.js';
import { resolveRunMember, workspaceLiveCheck, type SessionOwner } from '../session/workspace-member.js';

export interface RuntimeDeps {
  converse: ConverseFn;
  getToolset: (options: ToolsetOptions) => AssistantToolset;
  toolGuidance: (toolset: AssistantToolset) => string;
  /** Admin override for the `chat` surface, or undefined: the picks of `workspace` (the run's, from its claims; 8.00.00)
   *  over the deployment's default, or the deployment's with none (bedrock/model-override.ts). */
  resolveModel: (workspace?: string) => Promise<string | undefined>;
  /** The model check's verdicts (bedrock/model-override.ts checkVerdicts, read on `workspace`'s settings cache);
   *  undefined: no check yet, every model usable. */
  checkVerdicts: (workspace?: string) => Promise<Verdicts>;
  webSearchConfigured: () => boolean;
  /** Memory recall for the newest user message (fails open in recallForRun). */
  recallMemory: RecallMemory;
  /** Short company context + the caller's own objectives (fails open in briefForRun). Absent = none. */
  loadCompanyBrief?: LoadCompanyBrief;
  /** Whether the caller's category access is restricted (fails open in restrictionForRun). Absent = not read. */
  loadCategoryRestriction?: LoadCategoryRestriction;
  /** The caller's way of working with AI (fails closed in aiWritingForRun). Absent = AI-driven. */
  loadAiWriting?: LoadAiWritingPolicy;
  now: () => Date;
  /**
   * Server-side session persistence (session/run-session.ts): the run's
   * conversation is saved to the caller's own conversations partition while
   * it streams. Absent = not saved (the SPA's own saves still run).
   */
  sessions?: SessionPersistence;
  /** The @persona / @all round before the model's turn (persona-round.ts). Absent = mentions only name documents. */
  personaRound?: PersonaRound;
  /** `#slug` Documents Library mentions (library-mentions.ts). Absent = library mentions are ignored. */
  resolveLibrary?: (input: Omit<LibraryMentionsInput, 'invoke'>) => Promise<LibraryMentions>;
  /** A persona focus group (focus-group.ts, `forwardedProps.focusGroup`). Absent = a focus group is refused. */
  focusGroup?: FocusGroupRunner;
}

export function dedupeFeedback(sources: readonly FeedbackSource[]): FeedbackSource[] {
  const seen = new Set<string>();
  return sources.filter((source) => {
    if (!source.feedback_id || seen.has(source.feedback_id)) return false;
    seen.add(source.feedback_id);
    return true;
  });
}

function dedupeLibrary(sources: readonly LibrarySourceRef[]): LibrarySourceRef[] {
  const seen = new Set<string>();
  return sources.filter((source) => {
    const key = `${source.item_id}#${String(source.page)}`;
    if (seen.has(key)) return false;
    seen.add(key);
    return true;
  });
}

export function dedupeWeb(sources: readonly WebSourceRef[]): WebSourceRef[] {
  const seen = new Set<string>();
  return sources.filter((source) => {
    if (!source.url || seen.has(source.url)) return false;
    seen.add(source.url);
    return true;
  });
}

interface Conversation {
  messages: Message[];
  fallbackMessages?: Message[];
  cacheMessageIndex?: number;
}

interface ThreadSplit {
  user: UserMessage;
  before: readonly AguiMessage[];
  after: readonly AguiMessage[];
  toolNames: string[];
  idsValid: boolean;
}

/** Split at the newest user message: flattened history before, live tail after. */
function splitThread(thread: readonly AguiMessage[]): ThreadSplit {
  const index = lastUserIndex(thread);
  const user = thread[index];
  if (!isUserMessage(user)) throw new ValidationError('The run must contain a user message');
  const after = thread.slice(index + 1);
  return { user, before: thread.slice(0, index), after, ...inspectTail(after) };
}

interface ConversationInput {
  split: ThreadSplit;
  resume: readonly ResumeEntry[];
  toolset: AssistantToolset;
  /** Data blocks for the newest user message, in order: `<context>` (page-context.ts), `<memory>` (memory-recall.ts). */
  dataBlocks: readonly (string | undefined)[];
  /** Library files attached to the newest user message (library-mentions.ts), after the person's own. */
  documents: readonly ContentBlock[];
}

/** A project's personas and documents are mentioned on its page only; a library item on any page. */
function enforceMentionsPage(props: ForwardedProps): void {
  const mentions = props.mentions;
  if (mentions?.personas === undefined && mentions?.documents === undefined) return;
  if (props.page.kind !== 'project' || props.page.projectId === undefined) {
    throw new ValidationError('Mentions (@persona, #document) are only available on a project page');
  }
}

/** A focus group runs on its project's page, and names its own personas, documents and library items. */
function enforceFocusGroupPage(props: ForwardedProps): void {
  if (props.focusGroup === undefined) return;
  if (props.page.kind !== 'project' || props.page.projectId === undefined) {
    throw new ValidationError('A focus group is only available on a project page');
  }
  if (props.mentions !== undefined) {
    throw new ValidationError('A focus group names its own personas and documents: send it without mentions');
  }
}

/** The project mentions alone (the persona round's), or undefined when the message names none. */
function projectMentions(mentions: Mentions | undefined): Mentions | undefined {
  const personas = mentions?.personas;
  const documents = mentions?.documents;
  if (personas === undefined && documents === undefined) return undefined;
  return { ...(personas === undefined ? {} : { personas }), ...(documents === undefined ? {} : { documents }) };
}

interface MentionRoundInput {
  deps: RuntimeDeps;
  props: ForwardedProps;
  question: string;
  ctx: AssistantRunContext;
  signal: AbortSignal | undefined;
}

/** The `<mentions>` block: the persona round when personas were mentioned, else the tagged documents only. */
async function mentionsForRun({ deps, props, question, ctx, signal }: MentionRoundInput): Promise<string | undefined> {
  const mentions = projectMentions(props.mentions);
  if (mentions === undefined || deps.personaRound === undefined) return undefined;
  // The round fails open itself; this keeps a rejecting injection from skipping the stop-watch cleanup. The
  // workspace's token cap is thrown on (the caller stops the watch): the run ends with its RUN_ERROR at once.
  try {
    return await deps.personaRound({ mentions, question, ctx, ...(signal === undefined ? {} : { signal }) });
  } catch (err) {
    rethrowWorkspaceTokenCap(err);
    console.warn(`persona round rejected (${err instanceof Error ? err.name : 'unknown'})`);
    return undefined;
  }
}

const NO_LIBRARY: LibraryMentions = { block: undefined, documents: [], sources: [] };

/** The message's `#slug` library mentions (library-mentions.ts; fails open itself). */
async function libraryForRun(deps: RuntimeDeps, props: ForwardedProps, user: UserMessage, modelId: string,
  claims: CallerClaims): Promise<LibraryMentions> {
  if (props.mentions?.library === undefined || deps.resolveLibrary === undefined) return NO_LIBRARY;
  const attachedDocuments = typeof user.content === 'string' ? 0
    : user.content.filter((part) => part.type === 'document').length;
  return deps.resolveLibrary({
    mentions: props.mentions, question: textOfParts(user.content), claims, attachedDocuments,
    nativeAllowed: supportsDocumentBlocks(modelId),
  });
}

function buildConversation({ split, resume, toolset, dataBlocks, documents }: ConversationInput): Conversation {
  const history = flatTurnsToBedrock(flattenHistory(split.before));
  const structured = split.idsValid && split.toolNames.every((name) => toolset.byName.has(name));
  const tail = buildTail(split.user, split.after, resume, structured ? 'structured' : 'text');
  const fallback = structured && tail.hasToolCalls ? buildTail(split.user, split.after, resume, 'text') : undefined;
  // The tail opens on the newest user message, right after the flattened history.
  const userIndex = history.length;
  const shaped = (messages: Message[]) => withLibraryDocuments(withDataBlocks(messages, userIndex, dataBlocks), userIndex,
    documents);
  return {
    messages: shaped([...history, ...tail.messages]),
    ...(fallback ? { fallbackMessages: shaped([...history, ...fallback.messages]) } : {}),
    ...(history.length > 0 ? { cacheMessageIndex: history.length - 1 } : {}),
  };
}

/**
 * A view-only project on screen: no project write tools this run (reads stay, order kept).
 * No PR/FAQ or PRD the AI may write with this person: no `generate_document` (ai-writing.ts).
 */
function toolsetForRun(toolset: AssistantToolset, preload: ProjectPreload | undefined, aiWriting: AiWritingPolicy): AssistantToolset {
  const writable = preload?.status === 'loaded' && preload.readOnly ? withoutProjectWrites(toolset) : toolset;
  return aiWriting.interactive.size === 0 ? withoutDocumentGeneration(writable) : writable;
}

/** Where this run saves its conversation, and as whom; undefined when it saves nothing. */
interface RunSession {
  persistence: SessionPersistence;
  owner: SessionOwner;
}

/** What the run's start resolves of the caller: its session, and whether they administer the scope it acts in. */
interface RunStart {
  session: RunSession | undefined;
  scopeAdmin: boolean;
}

/**
 * The run's session: the caller's own conversation, inside the workspace the request names only when they are a
 * member there (session/workspace-member.ts `resolveRunMember`, which also gives the scope's admin: their own role
 * there). A workspace they are not is the one 404, before any session row, but for an entered platform admin, whose run
 * answers and saves nothing. No persistence configured saves nothing either, and with no membership to read, only a
 * request naming no workspace has an admin (the `admins` group).
 */
async function runStartFor(persistence: SessionPersistence | undefined, claims: CallerClaims): Promise<RunStart> {
  if (persistence === undefined) {
    return { session: undefined, scopeAdmin: claims['voc:workspace'] === undefined && isAdminCaller(claims) };
  }
  const { owner, scopeAdmin } = await resolveRunMember(persistence.membership, claims);
  return { session: owner === undefined ? undefined : { persistence, owner }, scopeAdmin };
}

/**
 * The workspace the run's model picks, model check and usage are its: the verified member owner's, never a header no
 * membership backs (8.00.00 review: an entered platform admin's run, or one with no session table, saves nothing and
 * runs on, and counts to, the deployment's). Sets the run's usage attribution (lib/usage-meter.ts).
 */
function verifiedScope(session: RunSession | undefined): string | undefined {
  const scope = session?.owner.workspace;
  attributeFrom({ 'voc:workspace': scope });
  return scope;
}

/**
 * Where this run's tools that read tables directly read (tools/read-scope.ts): a workspace's rows only for its verified
 * member, the session owner; a named workspace with no owner (an entered platform admin, no session table) is refused.
 */
function readScopeFor(session: RunSession | undefined, claims: CallerClaims): ReadScope {
  return readScopeForOwner(claims, session?.owner);
}

/** The run's status read before each tool round (session/workspace-member.ts `workspaceLiveCheck`, 7.615.00); its
 *  own function so `execute` stays within its complexity. */
function liveCheckFor(persistence: SessionPersistence | undefined,
  claims: CallerClaims): Pick<AssistantRunContext, 'workspaceLive'> {
  return workspaceLiveCheck(persistence?.membership, claims);
}

/** Stop in the SPA (session/cancel.ts): a run that saves polls its owner's marker, an entered platform admin's run
 *  (no owner) the one in their own partition (`stopKeyFor`). */
function stopWatchFor(persistence: SessionPersistence | undefined, session: RunSession | undefined, claims: CallerClaims,
  input: { threadId: string; runId: string }): CancelWatch | undefined {
  const key = stopKeyFor(session?.owner, claims, input.threadId);
  return key === undefined ? undefined : watchForStop(persistence, { key, threadId: input.threadId, runId: input.runId });
}

async function execute(event: LambdaEvent, emitter: SessionEmitter, deps: RuntimeDeps, limits: RunLimits): Promise<void> {
  const input = parseRunAgentInput(getBodyText(event));
  emitter.emit(events.runStarted(input.threadId, input.runId, AGUI_PROTOCOL_VERSION));

  const claims = extractCallerClaims(event);
  // Every model call of the run counts to the workspace it verifiably acts in (lib/usage-meter.ts): the deployment's
  // until the membership check below names it (a run that check refuses makes none).
  attributeFrom({});
  const props = parseForwardedProps(input);
  enforceLimits(input);
  enforceMentionsPage(props);
  enforceFocusGroupPage(props);
  const { page } = props;

  const split = splitThread(input.messages);
  const webSearch = props.useWebSearch === true && deps.webSearchConfigured();
  // Who the caller is where the request acts, before any tool is offered: the admin-only packs and tools follow the
  // scope's admin (a workspace's own admin role there), the user directory's the `admins` group (contract.ts).
  const { session, scopeAdmin: isAdmin } = await runStartFor(deps.sessions, claims);
  const scope = verifiedScope(session);
  const deploymentAdmin = isAdminCaller(claims);
  const pageToolset = deps.getToolset({ page, isAdmin, deploymentAdmin, webSearch, alsoInclude: split.toolNames });
  // The chat is not profiled (bedrock/model-profile.ts, the owner 2026-12-04): an e2e test user's chat runs on the
  // deployment's chat model, as anyone's.
  const asked = resolveChatModelId(await deps.resolveModel(scope));
  // (the model check: the chat is a run, refused before any model call when no model of its walk passes, after its
  // membership refusal; a pick that stopped passing runs on the walk's first model)
  const verdicts = await deps.checkVerdicts(scope);
  const modelId = checkedModel(asked, verdicts);
  // Packs never change below (only project write tools can be dropped), so the context event goes out first.
  emitter.emit(events.custom(CUSTOM_EVENTS.context, { page, packs: pageToolset.packs, model: modelId, webSearch }));
  const readScope = readScopeFor(session, claims);
  const ctx: AssistantRunContext = {
    // The web search the run offers (asked for and configured), which the tools read as props.useWebSearch.
    claims, isAdmin, deploymentAdmin, page, props: { ...props, useWebSearch: webSearch }, modelId, emit: (e) => emitter.emit(e),
    projectAccess: new ProjectAccessLedger(),
    readScope,
    // The workspace the request names, the one its start let it into (a member's, the same as its read scope's, or
    // an entered platform admin's), read again before each tool round (session/workspace-member.ts, 7.615.00).
    ...liveCheckFor(deps.sessions, claims),
    ...(limits.deadlineMs === undefined ? {} : { deadlineMs: limits.deadlineMs }),
  };
  const now = deps.now();
  // Independent work before the first turn: the project on screen, the memories
  // for this message, and starting the server-side save of this run (its
  // partition is the verified caller's sub from the authorizer claims, never
  // anything in the body).
  const [projectPreload, memories, companyBrief, categoryRestricted, aiWriting] = await Promise.all([
    preloadDefaultProject(pageToolset, ctx),
    recallForRun(deps.recallMemory, textOfParts(split.user.content), ctx),
    briefForRun(deps.loadCompanyBrief, ctx),
    restrictionForRun(deps.loadCategoryRestriction, ctx),
    aiWritingForRun(deps.loadAiWriting, claims.sub),
    session === undefined ? undefined : startRunSession(emitter, session.persistence, { owner: session.owner, input, page }),
  ]);
  ctx.aiWriting = aiWriting;
  // Stop in the SPA (session/cancel.ts): polled for the rest of the run (persona round included), ended with it.
  const stopWatch = stopWatchFor(deps.sessions, session, claims, input);
  if (props.focusGroup !== undefined) {
    // A persona focus group replaces the model's own turn (focus-group.ts); review-only, in every way of working.
    const outcome = await runFocusGroup(deps, { props, user: split.user, ctx, stopWatch });
    finishRun(emitter, input, { ...outcome, webSources: [], modelId, outcome: { type: 'success' } });
    return;
  }
  // Review-only persona answers, allowed in every way of working (the model's own turn keeps its mode).
  const mentionsBlock = await mentionsForRun({ deps, props, question: textOfParts(split.user.content), ctx, signal: stopWatch?.signal })
    .catch((err: unknown) => { stopWatch?.stop(); throw err; });
  const library = await libraryForRun(deps, props, split.user, modelId, claims);
  const toolset = toolsetForRun(pageToolset, projectPreload, aiWriting);
  const conversation = buildConversation({
    split,
    resume: input.resume ?? [],
    toolset,
    dataBlocks: [
      buildCompanyBlock(companyBrief), buildPageContextBlock({ page, projectPreload, scope: props.scope }), buildMemoryBlock(memories), mentionsBlock,
      library.block,
    ],
    documents: library.documents,
  });
  console.log(JSON.stringify({
    event: 'assistant_run', page: page.kind, packs: toolset.packs, model: modelId,
    tools: toolset.tools.length, messages: input.messages.length, resumed: (input.resume ?? []).length > 0,
    projectPreload: projectPreload?.status ?? 'none', memories: memories.length, aiMode: aiWriting.mode,
    mentions: props.mentions === undefined ? 'none' : 'present', libraryFiles: library.documents.length,
  }));

  const result = await runAgentLoop({
    converse: deps.converse,
    ...conversation,
    toolset,
    systemPrompt: buildStaticPrompt(deps.toolGuidance(toolset)),
    systemSuffix: buildDynamicPrompt({ page, props, isAdmin, deploymentAdmin, now, projectPreload, categoryRestricted, aiWriting }),
    modelId,
    verdicts,
    ctx,
    emitter,
    now: deps.now,
    ...(stopWatch === undefined ? {} : { signal: stopWatch.signal }),
  }).finally(() => stopWatch?.stop());

  finishRun(emitter, input, { ...result, librarySources: [...library.sources, ...result.librarySources] });
}

interface RunEnd {
  stopped: boolean;
  sources: readonly FeedbackSource[];
  webSources: readonly WebSourceRef[];
  librarySources: readonly LibrarySourceRef[];
  usage: UsageTotals;
  modelId: string;
  outcome: RunFinishedOutcome;
}

/** [CUSTOM assistant.stopped] → CUSTOM assistant.sources → RUN_FINISHED, with the run's usage logged. */
function finishRun(emitter: SessionEmitter, input: { threadId: string; runId: string }, end: RunEnd): void {
  if (end.stopped) emitter.emit(events.custom(CUSTOM_EVENTS.stopped, {}));
  emitter.emit(events.custom(CUSTOM_EVENTS.sources, {
    feedback: dedupeFeedback(end.sources),
    web: dedupeWeb(end.webSources),
    library: dedupeLibrary(end.librarySources),
  }));
  logUsage(end.usage, end.modelId);
  emitter.emit(events.runFinished(input.threadId, input.runId, end.outcome, toAguiUsage(end.usage, end.modelId)));
}

interface FocusGroupRun {
  props: ForwardedProps;
  user: UserMessage;
  ctx: AssistantRunContext;
  stopWatch: CancelWatch | undefined;
}

/** The focus group of this message (focus-group.ts); refused when this deployment's stream does not run them. */
async function runFocusGroup(deps: RuntimeDeps, { props, user, ctx, stopWatch }: FocusGroupRun): Promise<FocusGroupOutcome> {
  const focusGroup = props.focusGroup;
  if (focusGroup === undefined || deps.focusGroup === undefined) {
    stopWatch?.stop();
    throw new ValidationError('Focus groups are not available here');
  }
  console.log(JSON.stringify({
    event: 'assistant_focus_group', personas: focusGroup.persona_ids.length, rounds: focusGroup.rounds,
    documents: focusGroup.documents?.length ?? 0, library: focusGroup.library?.length ?? 0, model: ctx.modelId,
  }));
  return deps.focusGroup({
    focusGroup, topic: textOfParts(user.content), ctx, ...(stopWatch === undefined ? {} : { signal: stopWatch.signal }),
  }).finally(() => stopWatch?.stop());
}

const MAX_LOGGED_ERROR_CHARS = 300;

/** Error class always; message only for service errors (they describe structure, not content). */
function logRunFailure(err: unknown): void {
  const name = err instanceof Error ? err.name : 'UnknownError';
  if (err instanceof NoModelAvailableError) {
    // A run the model check refused is designed, counted (ModelRefused) and alarmed: INFO, as a refused request.
    console.info(`Assistant run refused: ${name} (no model of its walk passes the model check)`);
    return;
  }
  if (isClientError(err)) {
    // A refused request (bad input, over a limit) is the API working as designed: INFO keeps
    // WARN meaningful for operators, matching the Python APIs' 400/404/409/413 handlers.
    console.info(`Assistant run rejected: ${name}`);
    return;
  }
  const detail = err instanceof Error ? err.message.slice(0, MAX_LOGGED_ERROR_CHARS) : '';
  console.error(`Assistant run failed: ${name} ${detail}`);
}

export interface RunOutcome {
  /** Every server-side session write of the run has landed or failed. Never rejects. */
  persisted: Promise<void>;
}

export interface RunLimits {
  /** Epoch ms the Lambda invocation is cut off (handler.ts reads it from the Lambda context). */
  deadlineMs?: number;
}

/**
 * The model a chat run starts on under the model check (bedrock/model-fallback.ts `checkedStart`: a fall counted and
 * logged once per container). Nothing usable: refused, before any model call.
 */
function checkedModel(asked: string, verdicts: Verdicts): string {
  const first = checkedStart(asked, verdicts, 'chat');
  if (first === undefined) throw new NoModelAvailableError();
  return first;
}

/**
 * Run the assistant; never throws — failures end the stream with RUN_ERROR.
 * Resolves when the stream's last event is emitted; the session writes still
 * in flight are `persisted`, for the handler to await AFTER ending the stream.
 */
export async function runAssistant(event: LambdaEvent, emitter: Emitter, deps: RuntimeDeps, limits: RunLimits = {}): Promise<RunOutcome> {
  const out = createSessionEmitter(emitter);
  try {
    await execute(event, out, deps, limits);
  } catch (err) {
    logRunFailure(err);
    const { message, code } = toRunError(err);
    out.emit(events.runError(message, code));
  }
  return { persisted: out.settled() };
}
