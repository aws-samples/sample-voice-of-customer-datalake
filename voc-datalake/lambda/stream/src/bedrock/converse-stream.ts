/**
 * Bedrock ConverseStreamCommand wrapper.
 *
 * ## Prompt caching
 *
 * With `cache: true` (and a model that supports it) up to three Converse cache
 * checkpoints are placed, all with the default (5-minute) TTL:
 *
 *   1. after the tool specs (`toolConfig.tools`) — the toolset is deterministic
 *      for a page's pack list, so it is the most reusable prefix;
 *   2. after the static system block — base rules + tool guidance;
 *   3. at the end of the message at `cacheMessageIndex` — the last flattened
 *      history turn, so a follow-up question re-reads the conversation prefix
 *      from cache;
 *   4. (8.00.00, `cacheTail`) at the end of the last message on a tool round after
 *      the first — the round's tool results — so the next round reads every
 *      round so far from cache.
 *
 * Bedrock allows four checkpoints per request; that is all four. The
 * dynamic system suffix (page, date, time window) sits AFTER checkpoint 2 so a
 * page change does not invalidate the cached base prompt.
 */
import {
  BedrockRuntimeClient,
  ConverseStreamCommand,
  type ContentBlock,
  type Message,
  type SystemContentBlock,
  type Tool,
  type ConverseStreamOutput,
  type ConverseCommand,
  type ConverseCommandOutput,
} from '@aws-sdk/client-bedrock-runtime';
import { currentAttribution, logBedrockUsage } from '../lib/usage-meter.js';
import { countTokens, refuseOverCap } from '../lib/workspace-token-cap.js';
import { invocationModelId, takesThinkingBudget } from './model-override.js';
import { CHAT_SURFACE_DEFAULT } from './model-fallback.js';
import { MAX_OUTPUT_TOKENS } from '../history-budget.js';

/**
 * Fallback when no per-surface override is configured and no env is set.
 * The 'chat' surface default is Sonnet 5.5 (kept in sync with model_config.py).
 */
const DEFAULT_CHAT_MODEL_ID = CHAT_SURFACE_DEFAULT;

const DEFAULT_THINKING_BUDGET = 5000;

/**
 * The stream Lambda's Bedrock request timeout: 15 minutes, matching its Lambda
 * timeout and the `/chat/stream` integration timeout (900 s, the API Gateway
 * streaming maximum).
 */
const STREAM_BEDROCK_TIMEOUT_MS = 900_000;

/** One client per request timeout (a process only ever uses one). */
const clients = new Map<number, BedrockRuntimeClient>();

/**
 * The shared Bedrock client. `requestTimeoutMs` defaults to the stream's;
 * another Lambda bundling this module (plan-step) passes its own, aligned to
 * ITS Lambda timeout.
 */
export function getBedrockClient(requestTimeoutMs: number = STREAM_BEDROCK_TIMEOUT_MS): BedrockRuntimeClient {
  const existing = clients.get(requestTimeoutMs);
  if (existing) return existing;
  const client = new BedrockRuntimeClient({ requestHandler: { requestTimeout: requestTimeoutMs } });
  clients.set(requestTimeoutMs, client);
  return client;
}

/** The model a call will actually use: explicit override > env > default. */
export function resolveChatModelId(modelId?: string): string {
  return modelId ?? process.env.BEDROCK_MODEL_ID ?? DEFAULT_CHAT_MODEL_ID;
}

/**
 * True when the model accepts Converse `cachePoint` blocks. Every allowlisted
 * model is an Anthropic Claude model, all of which support prompt caching; the
 * check stays local and simple so a non-Claude id never gets a cache block.
 */
export function supportsPromptCache(modelId: string): boolean {
  return modelId.includes('anthropic.claude');
}

export interface ConverseStreamParams {
  messages: Message[];
  /** Static system prompt (cached when `cache` is on). */
  systemPrompt: string;
  /** Per-request system text placed after the static block's cache checkpoint. */
  systemSuffix?: string;
  tools?: Tool[];
  maxTokens?: number;
  thinkingBudget?: number;
  /** Admin-configured model override (per-surface); falls back to the env default. */
  modelId?: string;
  /** Place prompt-cache checkpoints (ignored for models without cache support). */
  cache?: boolean;
  /** Index of the message whose end gets the conversation-prefix checkpoint. */
  cacheMessageIndex?: number;
  /**
   * (8.00.00) A fourth checkpoint at the end of the last message — a tool round's results — so the run's next round
   * reads the rounds so far from cache instead of sending them again uncached (the run's first turn has none: nothing
   * would read it). Ignored without `cache`, or when the last message is the one at `cacheMessageIndex`.
   */
  cacheTail?: boolean;
  /** Aborted when the user stops the run (session/cancel.ts): the SDK cancels the stream. */
  abortSignal?: AbortSignal;
}

const CACHE_POINT = { cachePoint: { type: 'default' } } as const;

function buildSystem(params: ConverseStreamParams, cache: boolean): SystemContentBlock[] {
  const system: SystemContentBlock[] = [{ text: params.systemPrompt }];
  if (cache) system.push(CACHE_POINT);
  if (params.systemSuffix) system.push({ text: params.systemSuffix });
  return system;
}

function buildTools(tools: Tool[] | undefined, cache: boolean): Tool[] | undefined {
  if (!tools || tools.length === 0) return undefined;
  return cache ? [...tools, CACHE_POINT] : tools;
}

/**
 * Whether the model takes a tool result's `status` and a replayed `reasoningContent` block: Claude and Nova do; any
 * other model is sent neither, so a tool round with an
 * error, or a turn replayed after a Claude one, never fails on a field it does not know (7.66.00). An error's result
 * text still says so ("Error: …").
 */
function takesClaudeTurnFields(modelId: string): boolean {
  return modelId.includes('anthropic.claude') || modelId.includes('amazon.nova');
}

function withoutClaudeFields(block: ContentBlock): ContentBlock[] {
  if (block.reasoningContent !== undefined) return [];
  if (block.toolResult?.status === undefined) return [block];
  const { toolUseId, content } = block.toolResult;
  return [{ toolResult: { toolUseId, content } }];
}

/** `messages` as the model takes them: unchanged for Claude and Nova, else without those fields (copy-on-write). */
function messagesFor(modelId: string, messages: Message[]): Message[] {
  if (takesClaudeTurnFields(modelId)) return messages;
  return messages.map((message) => ({ ...message, content: (message.content ?? []).flatMap(withoutClaudeFields) }));
}

/** Copy-on-write: the caller's message array is never mutated. Each index in `indexes` gets one checkpoint. */
function withMessageCachePoints(messages: Message[], indexes: readonly (number | undefined)[]): Message[] {
  const marked = new Set(indexes.filter((index): index is number => index !== undefined && index >= 0
    && index < messages.length));
  if (marked.size === 0) return messages;
  return messages.map((message, i) => {
    if (!marked.has(i)) return message;
    const content: ContentBlock[] = [...(message.content ?? []), CACHE_POINT];
    return { ...message, content };
  });
}

/** The messages that end with a checkpoint: the history's last, and the last one on a later tool round. */
function cachedMessageIndexes(params: ConverseStreamParams, messages: Message[]): (number | undefined)[] {
  return [params.cacheMessageIndex, params.cacheTail === true ? messages.length - 1 : undefined];
}

export async function* converseStream(
  params: ConverseStreamParams,
): AsyncGenerator<ConverseStreamOutput> {
  const {
    tools,
    maxTokens = MAX_OUTPUT_TOKENS,
    thinkingBudget = DEFAULT_THINKING_BUDGET,
  } = params;

  const resolvedModel = resolveChatModelId(params.modelId);
  const messages = messagesFor(resolvedModel, params.messages);
  const cache = params.cache === true && supportsPromptCache(resolvedModel);
  const toolList = buildTools(tools, cache);

  const command = new ConverseStreamCommand({
    // Scoped on the wire only (`eu.` for an EU deployment); everything else uses the canonical id.
    modelId: invocationModelId(resolvedModel),
    messages: cache ? withMessageCachePoints(messages, cachedMessageIndexes(params, messages)) : messages,
    system: buildSystem(params, cache),
    toolConfig: toolList ? { tools: toolList } : undefined,
    inferenceConfig: { maxTokens },
    // Models with always-on adaptive thinking (Sonnet 5 / 5.5) reject an
    // explicit budget — omit the field and let their thinking run automatically.
    ...(takesThinkingBudget(resolvedModel)
      ? {
          additionalModelRequestFields: {
            thinking: { type: 'enabled', budget_tokens: thinkingBudget },
          },
        }
      : {}),
  });

  const bedrockClient = getBedrockClient();
  const attribution = currentAttribution();
  // The optional daily token cap per workspace (lib/workspace-token-cap.ts): a workspace at its cap is refused here.
  await refuseOverCap(attribution);
  const response = await bedrockClient.send(command, params.abortSignal ? { abortSignal: params.abortSignal } : {});

  if (response.stream) yield* meteredEvents(response.stream, command.input.modelId ?? '', attribution);
}

/** The stream's events as Bedrock sent them; the turn's usage, in its last event, logged as its bedrock_usage line
 *  (lib/usage-meter.ts), with the model id as sent, and added to its workspace's day (lib/workspace-token-cap.ts). */
async function* meteredEvents(stream: AsyncIterable<ConverseStreamOutput>, modelId: string,
  attribution: string): AsyncGenerator<ConverseStreamOutput> {
  for await (const event of stream) {
    if (event.metadata?.usage) {
      logBedrockUsage(modelId, 'ConverseStream', event.metadata.usage, attribution);
      await countTokens(attribution, event.metadata.usage);
    }
    yield event;
  }
}

/** One Converse call on the stream's client, its usage logged as the cost rollup reads it (lib/usage-meter.ts);
 *  `abortSignal` cancels it (the voice relay's bounded citation call, 7.627.00). */
export async function meteredConverse(command: ConverseCommand, requestTimeoutMs?: number,
  abortSignal?: AbortSignal): Promise<ConverseCommandOutput> {
  const attribution = currentAttribution();
  await refuseOverCap(attribution);
  const output = await getBedrockClient(requestTimeoutMs).send(command, abortSignal ? { abortSignal } : {});
  logBedrockUsage(command.input.modelId ?? '', 'Converse', output.usage, attribution);
  await countTokens(attribution, output.usage);
  return output;
}
