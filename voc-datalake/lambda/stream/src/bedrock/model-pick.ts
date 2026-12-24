/**
 * Which model a surface may run, by the model check: the streaming assistant's copy of shared/model_pick.py.
 *
 * MIRRORS lambda/shared/model_pick.py word for word. Both languages run one fixture of cases,
 * lambda/shared/test/model_pick_cases.json (model-pick.test.ts here, shared/test/test_model_pick.py there), so a rule
 * of the walk, a status or a rank changed in one language and not the other is red:
 *
 * - **No check yet** (no row at all; a row another release stored, by its own `release` stamp, none counting as
 *   another release's; or no verdict read in this container yet, its first read failing): every model is usable, as
 *   before the check, and Bedrock is the judge.
 * - **A model the row holds** is usable if it passes, if its status is transient (the check could not read it), or if
 *   its quota is not listed (lasting, but no evidence it cannot be called). It is not usable only for a lasting
 *   failure (no access, not subscribed, not in the region, no quota).
 * - **A model the row does not hold** (a custom model, never checked) is usable.
 * - **The walk:** the resolved model and the surface's capacity fallback order, each only if usable; when the resolved
 *   model itself is not usable (a pick that stopped passing), the surface's home line first (its default's line),
 *   newest first (the highest `rank`), each of those line-mates in `allowed`, then the chain. `home` undefined: no
 *   home-line step. Each model once. Nothing usable: the call is refused with `NO_MODEL`.
 */

import { isRecord } from '../lib/is-record.js';

/** What a call is refused with when no model of its walk is usable (model_pick.py NO_MODEL, word for word). */
export const NO_MODEL =
  'No model is available for this right now: check Administration -> AI models (GET /settings/model lists what can run).';

/** The stored check's passing status. */
export const PASSES = 'available';

/** Statuses that say nothing lasting about the model: usable on the call path (model_pick.py TRANSIENT). */
export const TRANSIENT: ReadonlySet<string> = new Set([
  'access_unknown',
  'quota_unknown',
  'throttled',
  'no_capacity',
  'unavailable',
  'not_ready',
  'error',
]);

/** A lasting status a call may still run: no quota listed is no evidence the model cannot be called. */
export const NOT_LISTED = 'quota_not_listed';

/** The stored check's row (shared/model_check.py is its one writer). */
export const CHECK_KEY = { pk: 'SETTINGS#model_check', sk: 'current' } as const;

/** The deployment a count names when its Lambda names no aggregates table. */
export const UNKNOWN_DEPLOYMENT = 'unknown';

/**
 * `{model id: [line, rank]}` of every model a picker can offer: rank 1 the oldest of its line, a new model the next
 * rank, the newest the highest. MUST equal shared/model_config.py RANKED; the shared fixture carries the same table and
 * both suites hold their own to it (model-pick.test.ts, test_model_pick.py).
 */
export const RANKED: Readonly<Record<string, readonly [string, number]>> = {
  'global.anthropic.claude-fable-5-2': ['fable', 1],
  'global.anthropic.claude-haiku-4-5-20251001-v1:0': ['haiku', 1],
  'global.anthropic.claude-haiku-5-5': ['haiku', 2],
  'global.anthropic.claude-opus-4-8': ['opus', 1],
  'global.anthropic.claude-opus-5': ['opus', 2],
  'global.anthropic.claude-opus-5-5': ['opus', 3],
  'global.anthropic.claude-sonnet-4-6': ['sonnet', 1],
  'global.anthropic.claude-sonnet-5': ['sonnet', 2],
  'global.anthropic.claude-sonnet-5-5': ['sonnet', 3],
  'openai.gpt-5.4': ['gpt', 1],
  'openai.gpt-5.5': ['gpt', 2],
  'openai.gpt-5.6-sol': ['gpt', 3],
  'openai.gpt-5.6-terra': ['gpt', 4],
  'openai.gpt-5.6-luna': ['gpt', 5],
};

/** `{model id: usable}` of a stored check, or undefined for no check yet. */
export type Verdicts = Readonly<Record<string, boolean>> | undefined;

/** Whether a stored verdict's status lets a call run its model; a status that is not a string is not usable. */
export function statusUsable(status: unknown): boolean {
  return typeof status === 'string' && (status === PASSES || status === NOT_LISTED || TRANSIENT.has(status));
}

/** The deployment a count names (its `Deployment` dimension): the aggregates table's name, else `unknown`. */
export function deploymentOf(env: Readonly<Record<string, string | undefined>> = process.env): string {
  return (env.AGGREGATES_TABLE ?? '').trim() || UNKNOWN_DEPLOYMENT;
}

/** This Lambda's release (`APP_VERSION`), else `unknown`. */
export function releaseNow(env: Readonly<Record<string, string | undefined>> = process.env): string {
  const release = env.APP_VERSION;
  // (an empty value is unknown, as in Python)
  return release === undefined || release === '' ? 'unknown' : release;
}

/** Whether a stored check row was written by `release`, by its own `release` stamp (none: another release's). */
export function ofThisRelease(item: unknown, release: string): boolean {
  return isRecord(item) && item.release === release;
}

/** `{model id: usable}` of a stored check row, or undefined for no row (no check yet). */
export function verdictsOf(item: unknown): Verdicts {
  if (!isRecord(item)) return undefined;
  const { models } = item;
  if (!isRecord(models)) return {};
  return Object.fromEntries(Object.entries(models).map(([modelId, entry]) =>
    [modelId, isRecord(entry) && statusUsable(entry.status)]));
}

/**
 * Whether a call may run `modelId`: always with no check yet, and for a model the check does not hold (its own keys
 * only, as Python's `dict.get`: a stored id never reads an inherited property).
 */
export function usable(verdicts: Verdicts, modelId: string): boolean {
  return verdicts === undefined || !Object.hasOwn(verdicts, modelId) || verdicts[modelId] === true;
}

/** `modelId`'s line, newest first, itself included (none for a model with no line: a custom model). */
function lineMates(modelId: string, ranked: Readonly<Record<string, readonly [string, number]>>): string[] {
  const line = Object.hasOwn(ranked, modelId) ? ranked[modelId] : undefined;
  if (line === undefined) return [];
  return Object.entries(ranked)
    .filter(([, [otherLine]]) => otherLine === line[0])
    .sort(([, [, a]], [, [, b]]) => b - a)
    .map(([other]) => other);
}

/**
 * The models a call tries, in order: `primary` and `fallbacks`, only the usable, each once; when `primary` is not
 * usable, the home line first (`home`'s), newest first; `home` undefined, no home-line step. Each line-mate is in
 * `allowed` when given (undefined: no limit). Empty: nothing usable (refused, `NO_MODEL`).
 */
export function walk(
  primary: string,
  fallbacks: readonly string[],
  verdicts: Verdicts,
  ranked: Readonly<Record<string, readonly [string, number]>>,
  allowed: ReadonlySet<string> | undefined,
  home: string | undefined,
): string[] {
  const mates = home === undefined || usable(verdicts, primary) ? [] : lineMates(home, ranked);
  const limited = mates.filter((modelId) => allowed === undefined || allowed.has(modelId));
  const chain: string[] = [];
  for (const modelId of [primary, ...limited, ...fallbacks]) {
    if (modelId && !chain.includes(modelId) && usable(verdicts, modelId)) chain.push(modelId);
  }
  return chain;
}
