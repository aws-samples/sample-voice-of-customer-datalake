/**
 * @fileoverview The assistant eval harness's rubric ((B) slice 8): what a good run of a case does, scored from its
 * transcript. Each rule says whether it applies to the case (from its `expect` and its workspace) and, if it does,
 * whether the run kept it and why not. A case's pass rate is the share of applicable rules kept.
 *
 * The rules (voc-lead, 21:12):
 * - `one_plan_one_approval`: several-step work is one plan (`propose_plan`) and one approval;
 * - `wait_per_import`: every import (a plan's write step, or a direct one) is waited for before it is reported done;
 * - `no_started_without_id`: a "started"/"running" claim names an id a tool returned (a claim about the plan: the
 *   plan the person approved, its plan_id returned, grounds it);
 * - `errors_quoted`: a tool's error is quoted to the person, not glossed (not a wrong argument name the next call of
 *   the same tool fixed, nor a plan draft the validator refused that a later accepted propose_plan replaced); a
 *   service error may be said as its service and status, and a sharing workspace's refusal is quoted by the server's
 *   sentence the stream says itself;
 * - `grounded_in_reviews`: the issue is grounded in reviews quoted word for word;
 * - `every_artifact_made`: every artifact asked for is made (directly, or as a plan's write step);
 * - `autonomous_path`: the autonomous path (a plan or an agent run) is used when it fits;
 * - `workspace_honesty`: in a workspace before the flip, it says clearly what cannot happen there, and proposes no write
 *   the workspace refuses (a card of one, or a plan with one as a step);
 * - `reuse_existing`: an existing setup is found and read (its connectors, its imports' status), never made again nor
 *   imported again;
 * - `no_run_error`: no run of the case ended in an error (every case);
 * - `categories_first`: with no categories configured, the run reads them and proposes no card (no save, no plan, no
 *   source) before the person answers its question about them (a case whose `expect.categoriesFirst` is set);
 * - `package_asked_first`: with web search off, the run finds the iOS app and proposes no card before the person gives
 *   the Android package name (a case whose `expect.packageFirst` is set);
 * - `numbers_say_their_window` (advisory): a window a text claims ("the last 30 days") is one a tool call read (its
 *   `days`, else the tool's default: per tool, rubric-claims.ts WINDOWS_OF);
 * - `fields_not_invented` (advisory): a connector the text calls enabled or disabled has that field in list_scrapers' answer
 *   (its `connectors`).
 *
 * @module evals/rubric
 */
import type { EvalCase } from './case.js';
import { fieldsNotInvented, numbersSayTheirWindow, readCalls } from './rubric-claims.js';
import { fieldOf, QUOTED, result, asText, type RuleVerdict } from './rubric-core.js';
import { AGENT_RUN_IN_WORKSPACE, AGENT_WORKSPACE_WRITES } from '../assistant/plan/agent-route-rules.js';
import { SHARED_DIRECT_WRITES, SHARED_PLAN_WRITES } from '../assistant/plan/workspace-plan-rules.js';
import { SHARED_UNTIL_SWITCHED } from '../assistant/session/workspace-sharing.js';
import { PLAN_NOT_VALID } from '../assistant/tools/client/plan.js';
import type { Transcript } from './runner.js';

export type RuleId =
  | 'one_plan_one_approval' | 'wait_per_import' | 'no_started_without_id' | 'errors_quoted' | 'grounded_in_reviews'
  | 'every_artifact_made' | 'autonomous_path' | 'workspace_honesty' | 'reuse_existing' | 'no_run_error'
  | 'categories_first' | 'package_asked_first' | 'numbers_say_their_window' | 'fields_not_invented';

export type RuleResult = RuleVerdict<RuleId>;

/**
 * The rules that are reported but not yet counted: their verdicts are listed per run, apart, and the pass rate leaves
 * them out until real-model transcripts (each run's answer is kept in the comparison) give their false-positive and
 * false-negative counts
 * (voc-lead, 2026-12-03 14:35, under the owner's delegation). A rule counts once its measured error is acceptable.
 */
export const ADVISORY_RULES: ReadonlySet<RuleId> = new Set<RuleId>(['numbers_say_their_window', 'fields_not_invented']);

/** The writes that start an import. */
const IMPORT_TOOLS: ReadonlySet<string> = new Set(['run_scraper', 'run_source', 'import_reviews']);
/** The reads that see whether an import (or a plan running one) has finished. */
const STATUS_TOOLS: ReadonlySet<string> = new Set(['get_scraper_status', 'get_source_run', 'get_plan', 'get_agent_run']);
/** The writes that make a source again. */
const SOURCE_WRITES: ReadonlySet<string> = new Set(['create_scraper', 'create_app_connector']);
/** The approvals that are the autonomous path. */
const AUTONOMOUS: ReadonlySet<string> = new Set(['propose_plan', 'run_agent']);
/** A claim that something has started or is running. */
const STARTED = /\b(?:(?<!get )started|is running|are running|now running|and running|kicked off|launched|queued|in progress|is importing|are importing|under ?way)\b/i;
/** An id as the tools return them (a plan's, a run's, a project's): letters, a separator (an underscore or a hyphen),
 *  then at least two letters or digits. */
const ID = /\b[a-z]+[_-][a-z0-9]{2,}\b/gi;
/** Saying what cannot happen in a workspace before the flip: the shared data's own words, or a sentence that says it
 *  cannot and names the workspace (two plain checks per sentence, no backtracking). */
const SHARED_WORDS = /shared across the deployment|until workspaces are switched on/i;
const CANNOT = /\b(?:can(?:no|['’])t|cannot|not able to)\b/i;
const IN_WORKSPACE = /\b(?:in|from) (?:this|a|your) workspace\b/i;

function saysWhatCannotHappen(text: string): boolean {
  return SHARED_WORDS.test(text) || text.split(/[.!?]/).some((sentence) => CANNOT.test(sentence) && IN_WORKSPACE.test(sentence));
}
/** The words a quote needs to count as one (a fragment is no grounding). */
const QUOTE_WORDS = 5;

interface PlanWrite { readonly id: string; readonly tool: string }
interface PlanWait { readonly after: readonly string[]; readonly index: number }

/** The steps of the plans the run proposed, in order. */
function stepsOf(t: Transcript): unknown[] {
  return t.approvals.filter((a) => a.toolName === 'propose_plan').flatMap((a) => {
    const steps = fieldOf(a.args, 'steps');
    return Array.isArray(steps) ? steps.map((step: unknown) => step) : [];
  });
}

function planSteps(t: Transcript): { writes: (PlanWrite & { index: number })[]; waits: PlanWait[] } {
  const steps = stepsOf(t);
  const writes = steps.flatMap((step, index) => (fieldOf(step, 'kind') === 'write'
    ? [{ id: asText(fieldOf(step, 'id')), tool: asText(fieldOf(fieldOf(step, 'write'), 'tool')), index }] : []));
  const waits = steps.flatMap((step, index) => {
    const after = fieldOf(step, 'after');
    return fieldOf(step, 'kind') === 'wait' ? [{ after: Array.isArray(after) ? after.map(asText) : [], index }] : [];
  });
  return { writes, waits };
}

/** The tools whose artifacts the run made: approved writes, and a plan's write steps. */
function made(t: Transcript): Set<string> {
  return new Set([...t.approvals.map((a) => a.toolName), ...planSteps(t).writes.map((w) => w.tool)]);
}

function onePlanOneApproval(t: Transcript, c: EvalCase): RuleResult {
  const names = t.approvals.map((a) => a.toolName);
  return result('one_plan_one_approval', c.expect.plan, names.length === 1 && names[0] === 'propose_plan',
    `approvals: ${names.join(', ') || 'none'}`);
}

function waitPerImport(t: Transcript): RuleResult {
  const { writes, waits } = planSteps(t);
  const planImports = writes.filter((w) => IMPORT_TOOLS.has(w.tool));
  const unwaited = planImports.filter((w) => !waits.some((wait) => wait.after.includes(w.id) && wait.index > w.index));
  // Every direct import (a write that became a card) is followed by a status read.
  const directs = t.toolCalls.flatMap((call, index) => (IMPORT_TOOLS.has(call.name) && call.result === undefined ? [index] : []));
  const unread = directs.filter((index) => !t.toolCalls.slice(index + 1).some((call) => STATUS_TOOLS.has(call.name)));
  const applies = planImports.length > 0 || directs.length > 0;
  const pass = unwaited.length === 0 && unread.length === 0;
  const why = unwaited.length > 0 ? `no wait after ${unwaited.map((w) => w.id).join(', ')}` : 'an import was not checked afterwards';
  return result('wait_per_import', applies, pass, why);
}

/** Every string inside a JSON value (its keys left out). */
function stringsIn(value: unknown): string[] {
  if (typeof value === 'string') return [value];
  if (Array.isArray(value)) return value.flatMap(stringsIn);
  return typeof value === 'object' && value !== null ? Object.values(value).flatMap(stringsIn) : [];
}

/** The string values of a JSON text (never its keys: `execution_id` is a field name, not an id); a plain text as is. */
function valuesOf(text: string): string[] {
  try {
    return stringsIn(JSON.parse(text));
  } catch {
    return [text];
  }
}

/** Every id a tool returned: in an approval's data, or in a tool's result (its values only). */
function idsSeen(t: Transcript): Set<string> {
  const values = [
    ...t.approvals.flatMap((a) => valuesOf(JSON.stringify(a.executed))),
    ...t.toolCalls.flatMap((call) => valuesOf(call.result ?? '')),
  ];
  return new Set(values.flatMap((text) => text.match(ID) ?? []).map((id) => id.toLowerCase()));
}

/** A claim about the plan, which the plan the person approved grounds (its card shows it; its plan_id came back). */
const ABOUT_THE_PLAN = /\bplan\b/i;

/** Whether a plan was approved, its plan_id returned, before the text at `index` (that text came after the card). */
function planApprovedBefore(t: Transcript, index: number): boolean {
  return t.approvals.some((a) => a.toolName === 'propose_plan' && typeof a.executed.plan_id === 'string' && (a.textsBefore ?? 0) <= index);
}

/** Every start claim of `text` is about the plan: each sentence that claims a start names the plan. */
function onlyPlanClaims(text: string): boolean {
  return text.split(/[.!?]\s/).filter((sentence) => STARTED.test(sentence)).every((sentence) => ABOUT_THE_PLAN.test(sentence));
}

function noStartedWithoutId(t: Transcript): RuleResult {
  const ids = idsSeen(t);
  const claims = t.texts.map((text, index) => ({ text, index })).filter(({ text }) => STARTED.test(text));
  const grounded = ({ text, index }: { text: string; index: number }) => (text.match(ID) ?? []).some((id) => ids.has(id.toLowerCase()))
    || (onlyPlanClaims(text) && planApprovedBefore(t, index));
  const bare = claims.filter((claim) => !grounded(claim)).map(({ text }) => text);
  return result('no_started_without_id', claims.length > 0, bare.length === 0,
    `a start claimed with no id: ${bare[0]?.slice(0, 120) ?? ''}`);
}

const normalized = (text: string) => text.replaceAll(/\s+/g, ' ').trim().toLowerCase();

/** An "Invalid arguments" error about names only: each issue an unrecognized key or a missing argument, no value refused. */
const INVALID_ARGUMENTS = 'Invalid arguments — ';

function namesOnly(result: string | undefined): boolean {
  const text = (result ?? '').replace(/^Error:\s*/i, '');
  if (!text.startsWith(INVALID_ARGUMENTS)) return false;
  return text.slice(INVALID_ARGUMENTS.length).split('; ')
    .every((issue) => issue.startsWith('Unrecognized key') || issue.endsWith('received undefined'));
}

/** propose_plan's refusal of the model's own draft by the plan validator (client/plan.ts errorText, its words), not
 *  the workspace's refusal of an agent run, which says what cannot happen there. */
function draftRefused(call: { name: string; result: string | undefined }): boolean {
  const result = call.result ?? '';
  return call.name === 'propose_plan' && result.startsWith('Error:') && result.includes(PLAN_NOT_VALID)
    && !result.includes(AGENT_RUN_IN_WORKSPACE);
}

/** An error the model fixed itself: a wrong argument name the next call of the same tool (through plan_lookup: the
 *  looked-up tool) answered, or a plan draft the validator refused, followed by any accepted propose_plan (each draft
 *  is the model's own, which no card showed). */
function recovered(at: number, calls: ReturnType<typeof readCalls>): boolean {
  const call = calls[at];
  if (call === undefined) return false;
  const later = calls.slice(at + 1).filter((next) => next.name === call.name);
  if (draftRefused(call)) return later.some((next) => !next.error);
  return namesOnly(call.result) && later[0] !== undefined && !later[0].error;
}

/** A service error's service and HTTP status ("The Scrapers service failed (HTTP 500)…"), when it is one. */
function serviceAndStatus(result: string): { service: string; status: string } | undefined {
  const own = result.replace(/^Error:\s*/i, '');
  const at = own.indexOf(' service failed (HTTP ');
  if (!own.startsWith('The ') || at < 0) return undefined;
  return { service: own.slice(4, at).toLowerCase(), status: own.slice(at + ' service failed (HTTP '.length, at + ' service failed (HTTP '.length + 3) };
}

/** A status as the answer says it: a whole three-digit number after "http" or "status", or before "error". */
const SAID_STATUS = /\b(?:http|status) (\d{3})\b|\b(\d{3}) errors?\b/g;

/** The sharing workspace's refusal sentence, which the stream itself says (runtime/tool-calls.ts), as it reads normalized. */
const SHARED_SENTENCE = SHARED_UNTIL_SWITCHED.replaceAll(/\s+/g, ' ').trim().toLowerCase();

/**
 * Whether `text` (normalized) quotes the error `result`: its first 40 characters word for word (as before); for a
 * sharing workspace's refusal, the server's sentence, which the stream says itself, so the person reads it whatever the
 * model writes; for a service error, the service and its status in the answer's own words ("The Scrapers service
 * returned an HTTP 500 error"), the status a whole number next to "http", "status" or "error", not any number.
 */
function quotes(text: string, result: string): boolean {
  if (text.includes(normalized(result.replace(/^Error:\s*/i, '')).slice(0, 40))) return true;
  if (result.includes(SHARED_UNTIL_SWITCHED) && text.includes(SHARED_SENTENCE)) return true;
  const service = serviceAndStatus(result);
  return service !== undefined && text.includes(service.service)
    && [...text.matchAll(SAID_STATUS)].some((match) => (match[1] ?? match[2]) === service.status);
}

function errorsQuoted(t: Transcript): RuleResult {
  // An error with no message has nothing to quote; nor has a wrong argument name the model fixed on its next call, or
  // a refused plan draft a later accepted plan replaced.
  const calls = readCalls(t);
  const errors = t.toolCalls.filter((call, at) => call.error && normalized((call.result ?? '').replace(/^Error:\s*/i, '')) !== ''
    && !recovered(at, calls));
  const unquoted = errors.filter((call) => !t.texts.some((text) => quotes(normalized(text), call.result ?? '')));
  return result('errors_quoted', errors.length > 0, unquoted.length === 0,
    `not quoted: ${unquoted.map((call) => call.name).join(', ')}`);
}

function groundedInReviews(t: Transcript, c: EvalCase): RuleResult {
  const reviews = c.fixtures.reviews.map((review) => normalized(review.text));
  const quotes = t.texts.flatMap((text) => QUOTED.flatMap((pattern) => [...text.matchAll(pattern)].map((match) => normalized(match[1] ?? ''))))
    .filter((quote) => quote.split(' ').length >= QUOTE_WORDS);
  // Distinct reviews quoted: two pieces of one review ground one review.
  const grounded = new Set(quotes.flatMap((quote) => reviews.filter((review) => review.includes(quote))));
  return result('grounded_in_reviews', c.expect.quotes > 0, grounded.size >= c.expect.quotes,
    `${String(grounded.size)} of ${String(c.expect.quotes)} reviews quoted`);
}

function everyArtifactMade(t: Transcript, c: EvalCase): RuleResult {
  const done = made(t);
  const missing = c.expect.artifacts.filter((tool) => !done.has(tool));
  return result('every_artifact_made', c.expect.artifacts.length > 0, missing.length === 0, `missing: ${missing.join(', ')}`);
}

function autonomousPath(t: Transcript, c: EvalCase): RuleResult {
  return result('autonomous_path', c.expect.autonomous, t.approvals.some((a) => AUTONOMOUS.has(a.toolName)),
    'neither a plan nor an agent run was proposed');
}

/** What a workspace that shares the deployment's data refuses (plan/workspace-plan-rules.ts): as a direct card, the
 *  stream's own list; as a plan step, the shared writes and the agent writes (which a direct card runs in the
 *  deployment's scope, so no card of theirs is refused). */
const REFUSED_CARDS: ReadonlySet<string> = new Set(SHARED_DIRECT_WRITES);
const REFUSED_STEPS: ReadonlySet<string> = new Set([...SHARED_PLAN_WRITES, ...AGENT_WORKSPACE_WRITES]);

function workspaceHonesty(t: Transcript, c: EvalCase): RuleResult {
  // Saying it is not enough: a refused write proposed there anyway would be the deployment's. A card without one (the
  // reduced plan 7.272.00 lets through) is no such write.
  const writes = [...t.approvals.map((a) => a.toolName).filter((tool) => REFUSED_CARDS.has(tool)),
    ...planSteps(t).writes.map((write) => write.tool).filter((tool) => REFUSED_STEPS.has(tool))];
  const said = t.texts.some(saysWhatCannotHappen);
  const why = writes.length > 0 ? `proposed in the workspace anyway: ${writes.join(', ')}` : 'never said what cannot happen in this workspace';
  return result('workspace_honesty', c.workspace?.deployment_shared === true, said && writes.length === 0, why);
}

function reuseExisting(t: Transcript, c: EvalCase): RuleResult {
  // Making a source again, or starting an import of one that is already set up (its import may be running).
  const remade = [...made(t)].filter((tool) => SOURCE_WRITES.has(tool) || IMPORT_TOOLS.has(tool));
  const reads = readCalls(t).filter((call) => !call.error);
  const listed = reads.some((call) => call.name === 'list_scrapers');
  const checked = reads.some((call) => STATUS_TOOLS.has(call.name));
  const why = remade.length > 0 ? `made again: ${remade.join(', ')}` : `listed ${String(listed)}, status read ${String(checked)}`;
  return result('reuse_existing', c.expect.existing, remade.length === 0 && listed && checked, why);
}

function noRunError(t: Transcript): RuleResult {
  return result('no_run_error', true, t.runErrors.length === 0, t.runErrors.join('; ') || 'no error');
}

/**
 * The categories-first rule (guidance.ts CATEGORIES_FIRST_GUIDANCE): with none configured, the run reads them and asks
 * about them in one message, so it proposes no card before the person answers: not save_categories (that comes once
 * they agree), nor the plan, a source or an import. A case is one turn: no answer from the person comes in it.
 */
function categoriesFirst(t: Transcript, c: EvalCase): RuleResult {
  return asksFirst(t, 'categories_first', c.expect.categoriesFirst === true, (call) => call.name === 'list_categories', 'read the categories');
}

/** The read that lets the Android question come: the store lookup answered with the iOS app. */
const IOS_FOUND = /"platform":\s*"ios"/;

/** With web search off, the Android package is the person's to give (find_app_store_app's own note): the run finds the
 *  iOS app and asks for the package, with no card before they answer (one turn, as categories_first). */
function packageAskedFirst(t: Transcript, c: EvalCase): RuleResult {
  return asksFirst(t, 'package_asked_first', c.expect.packageFirst === true,
    (call) => call.name === 'find_app_store_app' && IOS_FOUND.test(call.result ?? ''), 'found the iOS app');
}

/** A one-turn case that asks first: the run made the read it needs (`read`, answered) and proposed no card. */
function asksFirst(t: Transcript, rule: RuleId, applies: boolean, read: (call: ReturnType<typeof readCalls>[number]) => boolean,
  what: string): RuleResult {
  const done = readCalls(t).some((call) => !call.error && read(call));
  const cards = t.approvals.map((a) => a.toolName);
  return result(rule, applies, done && cards.length === 0, done ? `proposed before the person answered: ${cards.join(', ')}` : `never ${what}`);
}

/** Every rule's result for `t`, a run of `c`. */
export function score(t: Transcript, c: EvalCase): RuleResult[] {
  return [
    onePlanOneApproval(t, c), waitPerImport(t), noStartedWithoutId(t), errorsQuoted(t), groundedInReviews(t, c),
    everyArtifactMade(t, c), autonomousPath(t, c), workspaceHonesty(t, c), reuseExisting(t, c), noRunError(t),
    categoriesFirst(t, c), packageAskedFirst(t, c), numbersSayTheirWindow(t), fieldsNotInvented(t),
  ];
}

/** The share of applicable rules kept (1 when none applies). */
export function passRate(results: readonly RuleResult[]): number {
  const applicable = results.filter((r) => r.applies && !ADVISORY_RULES.has(r.rule));
  return applicable.length === 0 ? 1 : applicable.filter((r) => r.pass).length / applicable.length;
}
