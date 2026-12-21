/**
 * Runtime per-surface model resolution for streaming chat (issue #96).
 *
 * Admins pick a Bedrock model per AI surface in Settings; the choices live in
 * the aggregates table under SETTINGS#model. Streaming chat is the "chat"
 * surface: this module resolves the chat override (per-surface first, then the
 * legacy global override, then the deployment's default pinned at deploy,
 * SETTINGS#model_default), returning `undefined` when nothing valid is
 * configured so the caller falls back to its env default. The lookup must
 * never break a chat turn.
 *
 * The allowlist and the adaptive-thinking capability set MIRROR
 * lambda/shared/model_config.py and are enforced here too, so a tampered DB
 * value can't steer inference to an arbitrary model. The Python lockstep tests
 * read this file and assert the allowlist matches. A per-surface pick may also
 * name one of the deployment's own models (7.65.00, custom-models.ts) that
 * declares the surface and calls tools; the other levels stay Claude.
 */
import { GetCommand, type DynamoDBDocumentClient } from '@aws-sdk/lib-dynamodb';
import { z } from 'zod';

import { customModel, streamCustomModel } from './custom-models.js';
import { CHECK_KEY, ofThisRelease, releaseNow, verdictsOf, type Verdicts } from './model-pick.js';

const settingsRecordSchema = z.record(z.string(), z.unknown());

const MODEL_SETTINGS_PK = 'SETTINGS#model';
/** The deployment's default model, pinned at deploy (lambda/custom_resources/model_pin.py), below the picks. */
const MODEL_DEFAULT_PK = 'SETTINGS#model_default';
/** Where fetchSettings puts the deployment default's model id in the settings it returns (no stored attribute). */
const DEPLOYMENT_DEFAULT = 'deployment_default';
const MODEL_SETTINGS_SK = 'config';

// Curated allowlist — MUST stay in lockstep with model_config.py::ALLOWED_MODELS
// and lib/stacks/api-stack.ts::allowlistedModelArns.
export const ALLOWED_MODEL_IDS = new Set<string>([
  'global.anthropic.claude-opus-5-5',
  'global.anthropic.claude-sonnet-5-5',
  'global.anthropic.claude-sonnet-5',
  'global.anthropic.claude-sonnet-4-6',
  'global.anthropic.claude-opus-5',
  'global.anthropic.claude-opus-4-8',
  'global.anthropic.claude-haiku-5-5',
  'global.anthropic.claude-haiku-4-5-20251001-v1:0',
]);

// Models with always-on adaptive thinking that reject an explicit thinking
// budget with a 400 (Sonnet 5 / 5.5, Haiku 5.5, and Opus 4.7 and later) — skip the `thinking`
// request field for these. Mirrors model_config.py (`adaptive_thinking`).
const ADAPTIVE_THINKING_IDS = new Set<string>([
  'global.anthropic.claude-opus-5-5',
  'global.anthropic.claude-sonnet-5-5',
  'global.anthropic.claude-sonnet-5',
  'global.anthropic.claude-opus-5',
  'global.anthropic.claude-opus-4-8',
  'global.anthropic.claude-haiku-5-5',
]);

/**
 * The id to put on the wire for a canonical (`global.`) model id under the
 * deployment's inference scope (docs/eu-deployment.md). An EU deployment sets
 * BEDROCK_INFERENCE_SCOPE=eu and is granted only the `eu.` profiles, so every
 * Converse command must go through this. Allowlist checks, capabilities, the
 * fallback chain and usage reporting keep using the canonical id. Mirrors
 * shared/model_config.py::invocation_model_id and lib/utils/model-allowlist.ts::scopedModelId.
 */
export function invocationModelId(modelId: string, scope = process.env.BEDROCK_INFERENCE_SCOPE): string {
  if (scope?.trim().toLowerCase() !== 'eu' || !modelId.startsWith('global.')) return modelId;
  return `eu.${modelId.slice('global.'.length)}`;
}

/** True when the model runs adaptive thinking always-on (no explicit budget). */
export function usesAdaptiveThinking(modelId: string): boolean {
  return ADAPTIVE_THINKING_IDS.has(modelId);
}

/** True when a request may carry an explicit `thinking` budget: not an adaptive-thinking Claude, never a custom
 *  model (Anthropic's field). Mirrors model_config.py::takes_thinking_budget. */
export function takesThinkingBudget(modelId: string): boolean {
  return !usesAdaptiveThinking(modelId) && customModel(modelId) === undefined;
}

const CACHE_TTL_MS = 60_000;
// A failed read caches for a shorter window so a throttling blip doesn't silently pin streaming chat to the default
// (or to the verdicts last read) for a full minute.
const ERROR_CACHE_TTL_MS = 10_000;

/**
 * The settings this container read: the picks' row with the deployment default (`item`), and the model check's
 * verdicts (undefined: no check yet, or none read yet in this container).
 */
interface SettingsEntry {
  item: Record<string, unknown>;
  verdicts: Verdicts;
}

// Empty until the first read; `entry` is the last read and `expires` when it goes stale. A failed read of the check's
// row keeps the verdicts of the entry before it (as model_config.py keeps the verdicts it last read).
const settingsCache: { entry?: SettingsEntry & { expires: number } } = {};

/** Whether the model check is enforced: `MODEL_CHECK_ENFORCE=false` (`-c modelCheckEnforce=false`) reads none. */
export function checkEnforced(env: Readonly<Record<string, string | undefined>> = process.env): boolean {
  return env.MODEL_CHECK_ENFORCE?.trim().toLowerCase() !== 'false';
}

/** The verdicts of a fulfilled read of the check's row: another release's row, or none, is no check yet. */
function verdictsRead(item: unknown): Verdicts {
  return ofThisRelease(item, releaseNow()) ? verdictsOf(item) : undefined;
}

type Read = PromiseSettledResult<{ Item?: Record<string, unknown> }> | undefined;

/** The picks' row with the deployment default under DEPLOYMENT_DEFAULT (each read as it answered). */
function settingsItem(result: Read, pinned: Read): Record<string, unknown> {
  const parsed = settingsRecordSchema.safeParse(result?.status === 'fulfilled' ? result.value.Item : undefined);
  const item: Record<string, unknown> = parsed.success ? { ...parsed.data } : {};
  const pinnedItem = settingsRecordSchema.safeParse(pinned?.status === 'fulfilled' ? pinned.value.Item : undefined);
  if (pinnedItem.success && pinnedItem.data.model_id) item[DEPLOYMENT_DEFAULT] = pinnedItem.data.model_id;
  return item;
}

/** The check's verdicts of its read (`undefined`: enforcement off, none read); a failed read keeps `kept`, logged. */
function checkRead(check: Read, kept: Verdicts): Verdicts {
  if (check === undefined) return undefined;
  if (check.status === 'fulfilled') return verdictsRead(check.value.Item);
  console.warn('Model check read failed; keeping the verdicts last read:', check.reason);
  return kept;
}

async function fetchSettings(
  docClient: DynamoDBDocumentClient,
  tableName: string,
  kept: Verdicts,
): Promise<SettingsEntry & { ttl: number }> {
  const enforced = checkEnforced();
  try {
    // The rows at once; a failed read of one keeps what the others answered: the picks are never lost to a failed
    // read of the default or the check, and the verdicts last read are never lost to a failed read of the check.
    const keys = [{ pk: MODEL_SETTINGS_PK, sk: MODEL_SETTINGS_SK }, { pk: MODEL_DEFAULT_PK, sk: MODEL_SETTINGS_SK },
      ...(enforced ? [CHECK_KEY] : [])];
    const [result, pinned, check] = await Promise.allSettled(keys.map((key) =>
      docClient.send(new GetCommand({ TableName: tableName, Key: key }))));
    const item = settingsItem(result, pinned);
    const verdicts = checkRead(check, kept);
    const failed = [result, pinned].find((outcome) => outcome?.status === 'rejected');
    if (failed?.status === 'rejected') console.warn('Model override lookup failed; using default:', failed.reason);
    // (any failed read, the check's too, is tried again after the short window, as model_config.py does: a cold
    // container whose first read of the check failed starts checking within seconds)
    const anyFailed = failed !== undefined || check?.status === 'rejected';
    return { item, verdicts, ttl: anyFailed ? ERROR_CACHE_TTL_MS : CACHE_TTL_MS };
  } catch (error) {
    console.warn('Model override lookup failed; using default:', error);
    return { item: {}, verdicts: enforced ? kept : undefined, ttl: ERROR_CACHE_TTL_MS };
  }
}

async function loadSettings(
  docClient: DynamoDBDocumentClient,
  tableName: string,
): Promise<SettingsEntry> {
  const now = Date.now();
  const cached = settingsCache.entry;
  if (cached && now < cached.expires) {
    return cached;
  }
  const { item, verdicts, ttl } = await fetchSettings(docClient, tableName, cached?.verdicts);
  settingsCache.entry = { item, verdicts, expires: now + ttl };
  return { item, verdicts };
}

/**
 * The model check's verdicts for this deployment (`{model id: usable}`), read with the model settings on the same
 * cache, or undefined for no check yet (no row, another release's, none read yet in this container, or enforcement
 * off): every model usable then. Never throws.
 */
export async function checkVerdicts(docClient: DynamoDBDocumentClient, tableName: string): Promise<Verdicts> {
  if (!tableName) return undefined;
  return (await loadSettings(docClient, tableName)).verdicts;
}

/** A configured value for a log line: a string as is, anything else as JSON (never `[object Object]`). */
function shownValue(value: unknown): string {
  return typeof value === 'string' ? value : JSON.stringify(value);
}

function allowlisted(value: unknown): string | undefined {
  // A lookup by equality (not Set.has) so a non-string value needs no separate type check.
  const allowed = [...ALLOWED_MODEL_IDS].find((id) => id === value);
  if (allowed) {
    return allowed;
  }
  if (value) {
    console.warn(`Configured model '${shownValue(value).slice(0, 80)}' not in allowlist; ignoring`);
  }
  return undefined;
}

/**
 * Resolve the admin-configured model override for a surface, if any.
 *
 * Precedence: per-surface override > legacy global override > the
 * deployment's default (SETTINGS#model_default) > undefined (caller falls back
 * to its own env default). Returns an allowlisted model id or undefined;
 * never throws.
 */
export async function resolveModelOverride(
  docClient: DynamoDBDocumentClient,
  tableName: string,
  surface = 'chat',
): Promise<string | undefined> {
  if (!tableName) return undefined;
  const { item } = await loadSettings(docClient, tableName);
  const surfaces = settingsRecordSchema.safeParse(item.surfaces);
  if (surfaces.success) {
    const picked = surfaces.data[surface];
    const perSurface = streamCustomModel(picked, surface) ?? allowlisted(picked);
    if (perSurface) return perSurface;
  }
  return allowlisted(item.model_id) ?? allowlisted(item[DEPLOYMENT_DEFAULT]);
}
