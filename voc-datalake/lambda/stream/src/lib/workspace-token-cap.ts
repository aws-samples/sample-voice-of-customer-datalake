/**
 * The optional daily token cap per workspace (8.00.00, G34; off unless `-c workspaceDailyTokens=<n>`;
 * docs/multi-workspace.md, "A daily token cap per workspace"): the stream Lambda's and the plan step's half of
 * lambda/shared/workspace_token_cap.py, on the same rows, with the same words.
 *
 * With the cap on (lib/utils/workspace-token-cap.ts sets `WORKSPACE_DAILY_TOKENS` and `WORKSPACE_TOKENS_TABLE` on
 * every Lambda whose role may invoke the Claude models), a model call counted to a workspace (lib/usage-meter.ts: the
 * attribution the run's claims set) first reads that workspace's row of the day, `WS#{ws}#TOKENS` / `YYYY-MM-DD`
 * (UTC, one GetItem); at or over the cap it is refused before Bedrock (`WorkspaceTokenCapError`, a 429 whose run ends
 * `RUN_ERROR {code: workspace_token_cap}`, runtime/errors.ts). After it, its tokens (input, output, cache read and
 * cache write) are added to the row (one UpdateItem `ADD`), kept 3 days after its day. The deployment's own calls
 * and unattributed ones are never capped, read or counted; without the env nothing is read or written. A read or
 * write that fails never fails the call (logged with the error's name only).
 *
 * @module lib/workspace-token-cap
 */
import type { TokenUsage } from '@aws-sdk/client-bedrock-runtime';
import { DynamoDBClient } from '@aws-sdk/client-dynamodb';
import { DynamoDBDocumentClient, GetCommand, UpdateCommand } from '@aws-sdk/lib-dynamodb';

import { errorName } from './error-name.js';
import { ApiError } from './errors.js';
import { tokenCount, writeLine } from './usage-meter.js';
import { WORKSPACE_ID } from './workspace-id.js';
import { tokenDayPartition } from './workspace-keys.js';

/** LOCKSTEP with lambda/shared/workspace_token_cap.py `CAP_ENV`, `TABLE_ENV`, `CAP_MESSAGE`, `TOKENS_ATTRIBUTE`
 *  and `TTL_DAYS` (its `CAP_CODE` is assistant/contract.ts `WORKSPACE_TOKEN_CAP_CODE`, which the SPA reads). */
export const CAP_ENV = 'WORKSPACE_DAILY_TOKENS';
export const TABLE_ENV = 'WORKSPACE_TOKENS_TABLE';
export const WORKSPACE_TOKEN_CAP_MESSAGE = "This workspace has used today's AI tokens. AI features work again after "
  + 'midnight UTC; an administrator of the deployment sets the daily limit.';
const TOKENS_ATTRIBUTE = 'tokens';
const TTL_DAYS = 3;
const TTL_ATTRIBUTE = 'ttl';
const DAY_SECONDS = 86_400;

/** The call's workspace has used its tokens for the day. */
export class WorkspaceTokenCapError extends ApiError {
  constructor() {
    super(WORKSPACE_TOKEN_CAP_MESSAGE, 429);
    this.name = 'WorkspaceTokenCapError';
  }
}

/**
 * For a catch that turns a failed model call into a "no answer" (a persona's card, a focus group's moderator): the
 * cap is no failed answer, so it is thrown on and ends the run with its own RUN_ERROR (`workspace_token_cap`,
 * assistant/runtime/errors.ts) at once, never a run reported as finished whose every retry fails until the cap's day
 * ends (8.00.00 review, stream-01).
 */
export function rethrowWorkspaceTokenCap(err: unknown): void {
  if (err instanceof WorkspaceTokenCapError) throw err;
}

/** The two DynamoDB calls the cap makes (the real client by default; a spec passes its fakes). */
export interface TokenCapStore {
  get(table: string, key: Record<string, string>): Promise<Record<string, unknown> | undefined>;
  add(table: string, key: Record<string, string>, tokens: number, ttl: number): Promise<void>;
}

interface CapSettings {
  dailyTokens: number;
  table: string;
}

/** The cap from `env`, or undefined (off: no env, or a value that is not a positive whole number). */
export function capSettings(env: Readonly<Record<string, string | undefined>> = process.env): CapSettings | undefined {
  const raw = env[CAP_ENV]?.trim() ?? '';
  const table = env[TABLE_ENV]?.trim() ?? '';
  const dailyTokens = /^\d+$/.test(raw) ? Number(raw) : 0;
  return dailyTokens > 0 && table !== '' ? { dailyTokens, table } : undefined;
}

/** The workspace's row of `now`'s UTC day. */
export function dayKey(workspace: string, now: Date): Record<string, string> {
  return { pk: tokenDayPartition(workspace), sk: now.toISOString().slice(0, 10) };
}

/** The container's one real store, once made. */
const made: { store: TokenCapStore | undefined } = { store: undefined };

/** The real store, made on first use (a Lambda without the cap never makes it). */
function awsStore(): TokenCapStore {
  made.store ??= dynamoStore(DynamoDBDocumentClient.from(new DynamoDBClient({})));
  return made.store;
}

function dynamoStore(client: DynamoDBDocumentClient): TokenCapStore {
  return {
    async get(table, key) {
      const output = await client.send(new GetCommand({
        TableName: table, Key: key, ProjectionExpression: '#tokens', ExpressionAttributeNames: { '#tokens': TOKENS_ATTRIBUTE },
      }));
      return output.Item;
    },
    async add(table, key, tokens, ttl) {
      await client.send(new UpdateCommand({
        TableName: table, Key: key, UpdateExpression: 'ADD #tokens :tokens SET #ttl = if_not_exists(#ttl, :ttl)',
        ExpressionAttributeNames: { '#tokens': TOKENS_ATTRIBUTE, '#ttl': TTL_ATTRIBUTE },
        ExpressionAttributeValues: { ':tokens': tokens, ':ttl': ttl },
      }));
    },
  };
}

/** Where a cap call's dependencies come from (the process's by default). */
export interface TokenCapDeps {
  env?: Readonly<Record<string, string | undefined>>;
  store?: TokenCapStore;
  now?: Date;
  log?: (line: string) => void;
}

/** The cap and the call's workspace, when the call is one the cap holds; undefined otherwise. */
function capped(attribution: string, deps: TokenCapDeps): CapSettings | undefined {
  if (!WORKSPACE_ID.test(attribution)) return undefined;
  return capSettings(deps.env);
}

/** A failed read or write of the cap's row, by the error's name only. */
function logUnreadable(deps: TokenCapDeps, step: 'read' | 'write', workspace: string, error: unknown): void {
  (deps.log ?? writeLine)(JSON.stringify({
    message: 'workspace_token_cap_unreadable', step, workspace_id: workspace, reason: errorName(error),
  }));
}

/** The tokens `workspace` used today; undefined when its row cannot be read (logged). */
async function usedToday(settings: CapSettings, workspace: string, deps: TokenCapDeps): Promise<number | undefined> {
  try {
    const item = await (deps.store ?? awsStore()).get(settings.table, dayKey(workspace, deps.now ?? new Date()));
    const stored = item?.[TOKENS_ATTRIBUTE];
    return typeof stored === 'number' && Number.isFinite(stored) ? stored : 0;
  } catch (error) {
    logUnreadable(deps, 'read', workspace, error);
    return undefined;
  }
}

/** Refuse a call counted to `attribution` (a workspace id) whose day is at or over the cap: `WorkspaceTokenCapError`.
 *  Nothing for any other call; a failed read lets the call go on. */
export async function refuseOverCap(attribution: string, deps: TokenCapDeps = {}): Promise<void> {
  const settings = capped(attribution, deps);
  if (settings === undefined) return;
  const used = await usedToday(settings, attribution, deps);
  if (used === undefined || used < settings.dailyTokens) return;
  (deps.log ?? writeLine)(JSON.stringify({
    message: 'workspace_token_cap_reached', workspace_id: attribution, tokens: used, cap: settings.dailyTokens,
  }));
  throw new WorkspaceTokenCapError();
}

/** Every token a call processed (its usage line's four counts). */
export function tokensOf(usage: Partial<TokenUsage>): number {
  return tokenCount(usage.inputTokens) + tokenCount(usage.outputTokens) + tokenCount(usage.cacheReadInputTokens)
    + tokenCount(usage.cacheWriteInputTokens);
}

/** Add a finished call's tokens to its workspace's day (counted to `attribution`, the one current when it started).
 *  Never throws. */
export async function countTokens(attribution: string, usage: Partial<TokenUsage> | undefined,
  deps: TokenCapDeps = {}): Promise<void> {
  const settings = capped(attribution, deps);
  const tokens = usage === undefined ? 0 : tokensOf(usage);
  if (settings === undefined || tokens === 0) return;
  const now = deps.now ?? new Date();
  try {
    await (deps.store ?? awsStore()).add(settings.table, dayKey(attribution, now), tokens,
      Math.floor(now.getTime() / 1000) + TTL_DAYS * DAY_SECONDS);
  } catch (error) {
    logUnreadable(deps, 'write', attribution, error);
  }
}
