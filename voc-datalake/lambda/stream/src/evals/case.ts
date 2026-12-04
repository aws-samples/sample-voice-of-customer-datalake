/**
 * @fileoverview The assistant eval harness's case: the cases are one JSON array, `src/evals/cases.json` ((B) slice 8).
 *
 * A case is the conversation the person has (their turns, on a page, in a workspace or none, as an admin or not), the
 * world the assistant's tools see (`fixtures`: the internal API's answers by `METHOD path`, the reviews a search finds,
 * each source's last run, what each approved write returns), what a good run does (`expect`, read by the rubric) and a recorded model
 * (`recorded`: the model's turns in order) so the case runs free and in seconds. A real-model run ignores `recorded`.
 *
 * @module evals/case
 */
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { z } from 'zod';
import type { ToolErrorCode } from '../assistant/tools/errors.js';
import { EvalError } from './eval-error.js';

/** The codes a route's failure takes (assistant/tools/errors.ts ToolErrorCode: what the real invoker throws by status). */
const ROUTE_ERROR_CODES = ['invalid_input', 'not_permitted', 'not_found', 'too_large', 'not_configured', 'unavailable'] as const satisfies readonly ToolErrorCode[];

/** A route that fails as the backend fails it: `{"$error": {"code", "message"}}` (the `$` key no real answer has). */
export const routeErrorSchema = z.strictObject({
  $error: z.strictObject({ code: z.enum(ROUTE_ERROR_CODES), message: z.string().min(1) }),
});

/** A route's answer: as written, or, keyed `$error`, a failure that must be well formed. */
const routeAnswerSchema = z.unknown().superRefine((answer, refine) => {
  if (typeof answer !== 'object' || answer === null || !('$error' in answer)) return;
  const parsed = routeErrorSchema.safeParse(answer);
  if (!parsed.success) refine.addIssue({ code: 'custom', message: `a $error route must be {"$error": {"code", "message"}}: ${parsed.error.message}` });
});

const toolUseSchema = z.strictObject({ id: z.string().min(1), name: z.string().min(1), input: z.record(z.string(), z.unknown()) });

/** One recorded model turn: text and the tools it calls (rendered as a ConverseStream by the runner). */
const recordedTurnSchema = z.strictObject({
  text: z.string().optional(),
  toolUses: z.array(toolUseSchema).optional(),
  usage: z.strictObject({ inputTokens: z.number().int().nonnegative(), outputTokens: z.number().int().nonnegative() }).optional(),
});

const evalCaseSchema = z.strictObject({
  id: z.string().regex(/^[a-z0-9-]+$/),
  title: z.string().min(1),
  page: z.strictObject({ kind: z.string().min(1), path: z.string().min(1) }),
  admin: z.boolean(),
  /** The workspace the person is in (none: outside one), and whether it still shows the deployment's data. */
  workspace: z.strictObject({ id: z.string().min(1), deployment_shared: z.boolean() }).nullable(),
  turns: z.array(z.string().min(1)).min(1),
  fixtures: z.strictObject({
    /** The internal API's answer to each `METHOD path` a tool calls (a missing one answers as a failed call), or a
     *  failure as the backend fails it (`{"$error": {"code", "message"}}`). */
    routes: z.record(z.string(), routeAnswerSchema),
    /** The reviews a feedback search finds (their text is what a grounded answer quotes). */
    reviews: z.array(z.strictObject({ feedback_id: z.string(), source: z.string(), text: z.string().min(1) })),
    /** A source's last run as `get_source_run` reads it (`SOURCE_RUN#{source}`), by source id. */
    sourceRuns: z.record(z.string(), z.record(z.string(), z.unknown())).default({}),
    /** What each approved write returns when the person approves it (`data` of the tool's outcome), by tool. */
    executed: z.record(z.string(), z.record(z.string(), z.unknown())),
  }),
  expect: z.strictObject({
    /** The work is several steps: one plan, one approval. */
    plan: z.boolean(),
    /** The autonomous path fits (a plan or an agent run). */
    autonomous: z.boolean(),
    /** The tools whose artifacts the run must make (directly or as plan steps). */
    artifacts: z.array(z.string()),
    /** How many reviews the answer must quote. */
    quotes: z.number().int().nonnegative(),
    /** The setup exists: found and read, never made again. */
    existing: z.boolean(),
    /** No categories are configured: the run reads them and asks about them first, proposing no card (no save, no
     *  plan, no source) before the person answers (the owner's categories-first rule, 7.40.00). */
    categoriesFirst: z.boolean().optional(),
    /** Web search is off and an Android app is asked for: the run finds the iOS app and asks for the Google Play package
     *  first, proposing no card before the person answers. */
    packageFirst: z.boolean().optional(),
  }),
  recorded: z.array(recordedTurnSchema).min(1),
});

export type EvalCase = z.infer<typeof evalCaseSchema>;
export type RecordedTurn = z.infer<typeof recordedTurnSchema>;

/** The package's own cases.json beside this file, found from the source (src/evals) and from its build (dist/evals). */
const CASES_FILE = join(import.meta.dirname, '..', '..', 'src', 'evals', 'cases.json');

/** `raw` as the cases: an array, each checked against the schema (a bad one throws, naming its place and id), no id twice. */
export function parseCases(raw: unknown): EvalCase[] {
  if (!Array.isArray(raw)) throw new EvalError('the cases must be a JSON array');
  const cases = raw.map((item: unknown, index) => {
    const parsed = evalCaseSchema.safeParse(item);
    if (!parsed.success) throw new EvalError(`case ${String(index)} (${String(Reflect.get(Object(item), 'id'))}): ${parsed.error.message}`);
    // An asks-first rule allows no card: true of one turn only, as a later turn may be the person's answer.
    const asksFirst = (['categoriesFirst', 'packageFirst'] as const).find((flag) => parsed.data.expect[flag] === true);
    if (asksFirst !== undefined && parsed.data.turns.length !== 1) {
      throw new EvalError(`case ${String(index)} (${parsed.data.id}): ${asksFirst} is for a one-turn case (the rule allows no card)`);
    }
    return parsed.data;
  });
  const twice = cases.map((c) => c.id).filter((id, at, ids) => ids.indexOf(id) !== at);
  if (twice.length > 0) throw new EvalError(`a case id twice: ${twice.join(', ')}`);
  return cases;
}

/** The harness's cases (cases.json, beside this file). */
export function loadCases(): EvalCase[] {
  return parseCases(JSON.parse(readFileSync(CASES_FILE, 'utf8')));
}
