/**
 * Every console line of an invocation names the workspace it acts in and, for e2e traffic, its test run.
 *
 * The stream Lambda's mirror of two Python tags (TENETS.md D8; .kiro/steering/testing.md → "Production E2E Traffic
 * and Log Sweeps"):
 *
 * - `workspace_id`: lambda/shared/usage_meter.py's filter puts the context's attribution on every line of the shared
 *   logger; here it is this invocation's (lib/usage-meter.ts `currentAttribution`: UNATTRIBUTED until a run or a plan
 *   step reads its claims, then the workspace id, or DEPLOYMENT). Read when the line is written, so a line before the
 *   claims are read stays UNATTRIBUTED, never a guessed workspace. Administration → System → Logs reads it
 *   (lambda/shared/system_log_scope.py): a line of a workspace is held back from the deployment's view.
 * - `test_run`: lambda/shared/e2e_tag.py reads the `voc-e2e/<run id>` token of the request's User-Agent (strictly; the
 *   User-Agent itself is never logged), so a sweep drops e2e lines with `filter not ispresent(test_run)`. Reset at each
 *   invocation, so an untagged request after a tagged one never inherits it. `voc-plan-step` is invoked by the plan
 *   conductor with no User-Agent: it reads the run id its event carries instead (`carriedRunId`, the same rule; the
 *   plan's approval stored it from that request's token, lambda/shared/plans_store.py `create_plan`).
 *
 * HOW. The handlers have no logger: their lines are `console.*` calls all over the package. `withLogTags` wraps a
 * handler:
 * for the invocation, each console method writes one JSON object (Logs Insights discovers the fields of the first
 * JSON fragment of a Lambda line, after the runtime's time / request id / level prefix): a line that is already one
 * JSON object keeps its fields and gains the tags it does not name itself (as `tag_record` keeps a line's own
 * `workspace_id`); any other line becomes `{message, level, workspace_id, test_run?}`, its text as the runtime would
 * have formatted it. The console's own methods are put back when the invocation ends, also when it throws: one
 * invocation at a time per container.
 *
 * @module lib/log-tags
 */
import { format } from 'node:util';
import { z } from 'zod';

import { isRecord } from './is-record.js';
import { currentAttribution } from './usage-meter.js';

/** LOCKSTEP with lambda/shared/system_log_scope.py `WORKSPACE_TAG` (lambda/shared/workspace_ids.py `WORKSPACE_FIELD`). */
export const WORKSPACE_TAG = 'workspace_id';
/** LOCKSTEP with lambda/shared/e2e_tag.py `TEST_RUN_KEY`. */
export const TEST_RUN_KEY = 'test_run';
/** LOCKSTEP with lambda/shared/e2e_tag.py `_E2E_TOKEN`: `voc-e2e/` + 1-64 of `[A-Za-z0-9._-]`, delimited by a space or
 *  a tab or the value's ends, never a newline. */
const E2E_TOKEN = /(?:^|[ \t])voc-e2e\/([A-Za-z0-9._-]{1,64})(?=[ \t]|$)/;
/** LOCKSTEP with lambda/shared/e2e_tag.py `_MAX_USER_AGENT_CHARS`: a longer User-Agent is not searched. */
const MAX_USER_AGENT_CHARS = 2048;
/** LOCKSTEP with lambda/shared/e2e_tag.py `_RUN_ID` (`carried_run_id`): a run id carried past the request, whole. */
const RUN_ID = /^[A-Za-z0-9._-]{1,64}$/;

/** Where an invocation's run id comes from: a request's User-Agent (`e2eRunId`) or a direct invoke's event
 *  (`carriedRunId`). */
type RunIdOf = (event: unknown) => string | undefined;

/** The console methods a handler writes with, and the level each one's line carries (the runtime's own word). */
const LEVELS = { log: 'INFO', info: 'INFO', warn: 'WARN', error: 'ERROR', debug: 'DEBUG' } satisfies Record<string, string>;
type ConsoleMethod = keyof typeof LEVELS;
const METHODS: readonly ConsoleMethod[] = ['log', 'info', 'warn', 'error', 'debug'];

/** A REST proxy event's header maps, either absent (a direct invoke, the plan step's): read leniently. */
const headerMapsSchema = z.object({
  headers: z.record(z.string(), z.unknown()).nullish(),
  multiValueHeaders: z.record(z.string(), z.unknown()).nullish(),
});

/** This invocation's e2e run id (one invocation at a time per container). */
const tags: { testRun: string | undefined } = { testRun: undefined };

/** Every value of the `user-agent` header (case-insensitive) in an event's `headers` and `multiValueHeaders`. */
function userAgents(event: unknown): string[] {
  const parsed = headerMapsSchema.safeParse(event);
  if (!parsed.success) return [];
  const named = (map: Record<string, unknown> | null | undefined): unknown[] =>
    Object.entries(map ?? {}).filter(([name]) => name.toLowerCase() === 'user-agent').map(([, value]) => value);
  const multi = named(parsed.data.multiValueHeaders).flatMap((values) => (Array.isArray(values) ? Array.from<unknown>(values) : []));
  return [...named(parsed.data.headers), ...multi].filter((value): value is string => typeof value === 'string');
}

/** The run id of a `voc-e2e/<run id>` User-Agent token on the request, else undefined (lambda/shared/e2e_tag.py
 *  `e2e_run_id`). */
export function e2eRunId(event: unknown): string | undefined {
  for (const userAgent of userAgents(event)) {
    if (userAgent.length > MAX_USER_AGENT_CHARS) continue;
    const match = E2E_TOKEN.exec(userAgent);
    if (match?.[1] !== undefined) return match[1];
  }
  return undefined;
}

/** A direct invoke's carried run id (`voc-plan-step`'s event `test_run`, which the plan conductor copies from the
 *  plan's META, stored at its approval from that request's User-Agent token): read leniently, so a malformed one is
 *  dropped and never fails the invocation. */
const carriedSchema = z.object({ test_run: z.string().regex(RUN_ID) });

/** The run id an event carries (lambda/shared/e2e_tag.py `carried_run_id`: the token's rule, whole), else undefined.
 *  Never read from a request's body: only a direct invoke's event, which no caller outside the account can shape. */
export function carriedRunId(event: unknown): string | undefined {
  const parsed = carriedSchema.safeParse(event);
  return parsed.success ? parsed.data.test_run : undefined;
}

/** A line that is one JSON object, as its fields; undefined for anything else. */
function jsonObject(args: readonly unknown[]): Record<string, unknown> | undefined {
  const [only] = args;
  if (args.length !== 1 || typeof only !== 'string' || !only.trimStart().startsWith('{')) return undefined;
  try {
    const parsed: unknown = JSON.parse(only);
    return isRecord(parsed) ? parsed : undefined;
  } catch {
    return undefined;
  }
}

/** The line `method` writes for `args`, tagged (see the module docstring). */
export function taggedLine(method: ConsoleMethod, args: readonly unknown[]): string {
  const added: Record<string, string> = { level: LEVELS[method] };
  added[WORKSPACE_TAG] = currentAttribution();
  if (tags.testRun !== undefined) added[TEST_RUN_KEY] = tags.testRun;
  const own = jsonObject(args);
  if (own === undefined) return JSON.stringify({ message: format(...args), ...added });
  const missing = Object.fromEntries(Object.entries(added).filter(([key]) => !Object.hasOwn(own, key)));
  return JSON.stringify({ ...own, ...missing });
}

/** Tag `target`'s methods for one invocation; the returned function puts its own properties back exactly. */
function tagConsole(target: Console): () => void {
  const saved = METHODS.map((method) => ({ method, own: Object.getOwnPropertyDescriptor(target, method) }));
  const write: Record<ConsoleMethod, (line: string) => void> = {
    log: target.log.bind(target), info: target.info.bind(target), warn: target.warn.bind(target),
    error: target.error.bind(target), debug: target.debug.bind(target),
  };
  for (const method of METHODS) {
    target[method] = (...args: unknown[]): void => { write[method](taggedLine(method, args)); };
  }
  return () => {
    for (const { method, own } of saved) {
      if (own === undefined) Reflect.deleteProperty(target, method);
      else Object.defineProperty(target, method, own);
    }
  };
}

/** How `withLogTags` reads an invocation: `runIdOf` its run id (a request's User-Agent token by default), `target` the
 *  console it tags. */
interface LogTagOptions {
  readonly runIdOf?: RunIdOf;
  readonly target?: Console;
}

/** Wrap a handler so every console line of each invocation carries the tags (see the module docstring). */
export function withLogTags<A extends unknown[], R>(
  handler: (...args: A) => Promise<R>,
  { runIdOf = e2eRunId, target = console }: LogTagOptions = {},
): (...args: A) => Promise<R> {
  return async (...args: A): Promise<R> => {
    tags.testRun = runIdOf(args[0]);
    const restore = tagConsole(target);
    try {
      return await handler(...args);
    } finally {
      restore();
      tags.testRun = undefined;
    }
  };
}
