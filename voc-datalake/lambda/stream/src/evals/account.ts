/**
 * @fileoverview The account every eval case runs in: each route a tool of the assistant can reach, answered as a
 * small, quiet deployment answers it (an admin who sees every category; its categories set up, nothing else yet), so
 * a real-model run reaches no backend but the model. A case's own `fixtures.routes` win over it, and its reviews are the account's
 * feedback. A route neither answers is a harness error (runner.ts), never a lookup the model is scored on: the Mac's
 * 7.242.00 calibration (2026-12-03 10:44) saw every lookup fail because no case faked the category-access scope read.
 *
 * One limit, written down: an item's routes by id answer not found whatever the case lists, so a case that lists a
 * project under `GET /projects` lists its own `GET /projects/<id>/…` routes too.
 *
 * @module evals/account
 */
import type { AppStoreApp } from '../tools/app-store-search.js';
import type { StoreAppLookup } from '../tools/store-app-lookup.js';
import type { ApiCall } from '../assistant/tools/internal-api.js';
import { AssistantToolError } from '../assistant/tools/errors.js';
import type { EvalCase } from './case.js';

/** One route of the account: `METHOD /path` with `:name` for one path segment and a last `**` for one or more, and
 *  its answer (an Error rejects) or a responder that answers from the call. */
export interface AccountRoute {
  readonly route: string;
  readonly answer?: unknown;
  readonly respond?: (call: ApiCall) => unknown;
}

/** The caller every case runs as (runner.ts claimsOf). */
const CALLER = 'eval-sub';

/** An item the account does not hold, as the backend says it (HTTP 404, no detail); a new one for each answer. */
const notFound = (): AssistantToolError => new AssistantToolError('not_found', 'Not found.');

/** The days a windowed read asked for (`query.days`), else the routes' default 30. */
function daysOf(call: ApiCall): number {
  const days = Number(call.query?.days);
  return Number.isInteger(days) && days > 0 ? days : 30;
}

/** Each metric with no feedback in its window, by the keys lambda/api/metrics_handler.py answers it with. */
const EMPTY_METRICS: Readonly<Record<string, Record<string, unknown>>> = {
  summary: { total_feedback: 0, avg_sentiment: 0, urgent_count: 0, daily_totals: [], daily_sentiment: [] },
  sentiment: { total: 0, breakdown: {}, percentages: {} },
  categories: { categories: {} },
  sources: { sources: {} },
  personas: { personas: {}, has_legacy_persona_buckets: false },
  dimensions: { values: {}, unassigned: 0 },
  github: { releases: [], thresholds: {} },
};

function emptyMetric(call: ApiCall): Record<string, unknown> | AssistantToolError {
  const metric = call.path.split('/').at(-1) ?? '';
  const body = EMPTY_METRICS[metric];
  if (body === undefined) return notFound();
  const window = metric === 'github' ? { window_days: daysOf(call) } : {};
  const key = metric === 'dimensions' ? { key: String(call.query?.key ?? '') } : {};
  return { period_days: daysOf(call), is_partial: false, ...window, ...key, ...body };
}

/** A source the account has never run, as GET /scrapers/{id}/status answers it (lambda/shared/run_rows.py). */
function neverRun(call: ApiCall): unknown {
  return { scraper_id: call.path.split('/').at(-2) ?? '', status: 'never_run' };
}

/** The caller's own access (an admin: every category, every source; lambda/api/users_handler.py), anyone else's not
 *  found. */
function accessOf(call: ApiCall): unknown {
  return call.path.split('/').at(-2) === CALLER
    ? { all: true, categories: ['*'], sources: null, owned_categories: [] } : notFound();
}

/** A route with its answer; the marker NONE answers not found. */
const NONE = Symbol('not found');
const answers = (entries: Readonly<Record<string, unknown>>): AccountRoute[] =>
  Object.entries(entries).map(([route, answer]) => (answer === NONE ? { route, respond: notFound } : { route, answer }));

/** A configured category of the product, with its subcategories (name, one line each). */
function category(name: string, description: string, subcategories: readonly (readonly [string, string])[]) {
  return { name, description, product: 'Lumen Kettle', subcategories: subcategories.map(([sub, line]) => ({ name: sub, description: line })) };
}

/** The categories a real setup has (the owner's live workspace has its own): a case with none answers its own. */
const CATEGORIES = [
  category('heating', 'How fast it boils and how well it keeps the temperature.', [['boil_time', 'Time to boil'], ['keep_warm', 'Holding a set temperature'], ['temperature_accuracy', 'The set temperature reached']]),
  category('lid_and_build', 'The lid, the hinge, leaks and how the kettle holds up.', [['lid', 'Opening and closing the lid'], ['hinge', 'The hinge wearing or breaking'], ['leaks', 'Water where it should not be']]),
  category('app_and_connection', 'The companion app: pairing, staying connected, schedules.', [['pairing', 'Pairing the kettle'], ['disconnects', 'The app losing the kettle'], ['schedules', 'Scheduled boils']]),
  category('noise_and_alerts', 'How loud it is and the sounds it makes when done.', [['boil_noise', 'Noise while boiling'], ['alerts', 'The done chime and notifications']]),
  category('delivery_and_setup', 'Getting it: shipping, the box and the first setup.', [['shipping', 'Delivery'], ['first_setup', 'Setting it up the first time']]),
  category('support_and_warranty', 'Help, returns, repairs and the warranty.', [['returns', 'Returning it'], ['warranty', 'Warranty claims and repairs'], ['help', 'Getting help']]),
];

/**
 * A quiet deployment: the admin (the only user) sees every category and source; its categories are set up (a case
 * with none answers `GET /settings/categories` itself, as a fresh deployment does); no dimension, project,
 * source, form, list, memory, agent, workflow or tracked brand is set up yet; no feedback has come in (but the case's
 * reviews, accountFor). Any one item asked for by id is not found, as the backend answers it (a source's status: never
 * run). The first match wins, so exact routes come before their `:id` and `**` siblings.
 */
export const ACCOUNT: readonly AccountRoute[] = [
  ...answers({
    'GET /feedback/access': { all: true, categories: [], sources_all: true, sources: [], source_rule: 'all', sources_denied: [] },
    'GET /settings/categories': { categories: CATEGORIES },
    'GET /settings/dimensions': { dimensions: [] },
    'GET /settings/sources': { sources: [] },
    'GET /settings/resolved-problems': { resolved: {} },
    'GET /settings/brand': {},
    'GET /settings/company-context': {},
    'GET /settings/design-system': {},
    'GET /settings/my-context': {},
    'GET /feedback': { items: [], total: 0, offset: 0 },
    'GET /feedback/urgent': { items: [] },
    'GET /feedback/entities': { entities: {} },
    'GET /feedback/:id/**': NONE,
    'GET /feedback/:id': NONE,
    'GET /feedback-forms': { forms: [] },
    'GET /feedback-forms/:id/**': NONE,
    'GET /feature-requests/search': { items: [], total: 0 },
    'GET /memory': { items: [] },
    'GET /memory/review': { items: [] },
    'GET /memory/conflict-check': { conflicts: [] },
    'GET /participants/lists': { lists: [] },
    'GET /projects': { projects: [] },
    'GET /projects/prioritization': { axes: [] },
    'POST /projects/library/context': { items: [], native: [], passages: [], missing: 0, pending: [] },
    'GET /projects/:id/**': NONE,
    'POST /projects/:id/chat-context': NONE,
    'POST /projects/:id/personas/evidence-pack': NONE,
    // (8.00.00, Q6) update_document's quote check before its card (the account holds no project: not found, so the
    // card is refused as production refuses it; a case's own project answers it, accountFor).
    'POST /projects/:id/documents/:document_id/quote-check': NONE,
    // (REVIEW-3 documents-01) create_document's, the same way.
    'POST /projects/:id/documents/quote-check': NONE,
    'GET /projects/:id': NONE,
    'GET /agents': { items: [], count: 0 },
    'GET /agents/:id/**': NONE,
    'GET /agents/:id': NONE,
    'POST /workflows/validate': { valid: true, errors: [] },
    'GET /workflows/:id/**': NONE,
    'GET /workflows/:id': NONE,
    'GET /radar': { brands: [] },
    'GET /radar/brands': { brands: [] },
    'GET /radar/brands/:brand/**': NONE,
    'GET /radar/brands/:brand': NONE,
    'GET /scrapers': { scrapers: [] },
    'GET /scrapers/connectors': { connectors: [] },
    'GET /scrapers/review-methods': { methods: [] },
    // The import runs (list_import_runs): none imported yet.
    'GET /scrapers/manual/history': { runs: [] },
    // The page analysis: its job starts and finds no selectors on the page.
    'POST /scrapers/analyze-url': { job_id: 'job_eval' },
    'GET /scrapers/jobs/:id': { status: 'completed', result: { selectors: {} } },
    'GET /users': { users: [{ username: CALLER, sub: CALLER, email: 'eval@example.com', groups: ['admins'], enabled: true }] },
  }),
  { route: 'GET /users/:username/category-access', respond: accessOf },
  { route: 'GET /metrics/:metric', respond: emptyMetric },
  { route: 'GET /scrapers/:id/status', respond: neverRun },
];

/** A case's reviews as the feedback routes list them (feedback-shape.ts reads these fields). */
function feedbackRows(evalCase: EvalCase): Record<string, unknown>[] {
  return evalCase.fixtures.reviews.map((review) => ({ feedback_id: review.feedback_id, source_platform: review.source, original_text: review.text }));
}

/** The reviews a call counts: all of them, or those of the sources it filters on (a comma list, trimmed, blanks dropped,
 *  as the handler's `parse_facet` reads it). */
function rowsFor(rows: readonly Record<string, unknown>[], call: ApiCall): Record<string, unknown>[] {
  const source = call.query?.source;
  const wanted = typeof source === 'string' ? source.split(',').map((part) => part.trim()).filter((part) => part !== '') : [];
  return wanted.length === 0 ? [...rows] : rows.filter((row) => wanted.includes(String(row.source_platform)));
}

/** Rows counted by source, most first (the metrics handler's `_ranked`). */
function bySource(rows: readonly Record<string, unknown>[]): Record<string, number> {
  const counts = rows.reduce<Map<string, number>>((acc, row) => acc.set(String(row.source_platform), (acc.get(String(row.source_platform)) ?? 0) + 1),
    new Map());
  return Object.fromEntries([...counts].sort((a, b) => b[1] - a[1]));
}

/**
 * Each review-derived answer for the rows a call counts, as the metrics handler gives it for reviews that carry no
 * category, sentiment label or persona: every one under `other` (it carries no category:
 * lambda/shared/other_category.py category_bucket), neutral (the four labels always present), and in the `unknown` persona bucket
 * (lambda/shared/feedback.py persona_bucket). An empty bucket is left out, as the handler's tallies leave it.
 */
function reviewAnswers(rows: readonly Record<string, unknown>[]): Record<string, Record<string, unknown>> {
  const n = rows.length;
  const some = (key: string): Record<string, number> => (n === 0 ? {} : { [key]: n });
  return {
    summary: { total_feedback: n },
    sources: { sources: bySource(rows) },
    categories: { categories: some('other') },
    sentiment: { total: n, breakdown: { positive: 0, neutral: n, negative: 0, mixed: 0 },
      percentages: { positive: 0, neutral: n === 0 ? 0 : 100, negative: 0, mixed: 0 } },
    personas: { personas: some('unknown') },
  };
}

/** The projects a case holds itself: each `<id>` a route of its own names under `/projects/<id>` (the account holds
 *  none: the module docstring's limit). */
function caseProjects(evalCase: EvalCase): Set<string> {
  return new Set(Object.keys(evalCase.fixtures.routes).flatMap((key) => /^[A-Z]+ \/projects\/([^/]+)/.exec(key)?.[1] ?? []));
}

/** A text `POST …/quote-check` sends (quote-check.ts `checkedDocumentText`), or undefined. */
function draftOf(call: ApiCall): string | undefined {
  const body: unknown = call.body;
  if (typeof body !== 'object' || body === null || !('content' in body)) return undefined;
  return typeof body.content === 'string' ? body.content : undefined;
}

/**
 * (8.00.00, Q6) update_document's quote check (lambda/api/projects.py `check_document_text`) of a case's own project's
 * document, so its card is built from the route's answer as in production: `{success, content, quotes}` with the
 * draft as the text. Its limit: the harness does not run the server's check (the reviews a case's document lists are
 * unknown to the account), so a quotation stays as the model wrote it, as a check that finds nothing to cite or mark
 * leaves it. Another project's is not found, as the account answers it. (REVIEW-3 documents-01) And create_document's
 * (`check_new_document_text`), whose answer also names the project.
 */
function quoteChecksOf(projects: ReadonlySet<string>): AccountRoute[] {
  const checked = (call: ApiCall, extra: Record<string, string>): unknown => {
    const draft = draftOf(call);
    return projects.has(call.path.split('/')[2] ?? '') && draft !== undefined
      ? { success: true, ...extra, content: draft, quotes: null } : notFound();
  };
  return [
    { route: 'POST /projects/:id/documents/:document_id/quote-check', respond: (call: ApiCall) => checked(call, {}) },
    { route: 'POST /projects/:id/documents/quote-check',
      respond: (call: ApiCall) => checked(call, { project_id: call.path.split('/')[2] ?? '' }) },
  ];
}

/** The routes a case's reviews answer (accountFor). */
function reviewRoutes(rows: readonly Record<string, unknown>[]): AccountRoute[] {
  // A review by its id; any other `/feedback/<x>` (urgent, access, an id it does not hold) as the account answers it.
  const byId = (call: ApiCall): unknown => rows.find((row) => call.path === `/feedback/${String(row.feedback_id)}`)
    ?? accountAnswer(ACCOUNT, call)?.answer;
  const metric = (call: ApiCall): unknown => {
    const empty = emptyMetric(call);
    const name = call.path.split('/').at(-1) ?? '';
    return empty instanceof AssistantToolError ? empty : { ...empty, ...reviewAnswers(rowsFor(rows, call))[name] };
  };
  return [
    { route: 'GET /feedback', respond: (call: ApiCall): unknown => {
      const counted = rowsFor(rows, call);
      return { items: counted, total: counted.length, offset: 0 };
    } },
    { route: 'GET /feedback/:id', respond: byId },
    ...['summary', 'sources', 'categories', 'sentiment', 'personas'].map((name): AccountRoute => ({ route: `GET /metrics/${name}`, respond: metric })),
  ];
}

/**
 * The account for one case: its reviews are the account's feedback, so the list, an item by id, the summary and the
 * sources, categories, sentiment and personas breakdowns agree with what its feedback search finds, counted over the
 * call's `source` filter, the feedback list too (a case with none: the quiet account as it is). Its limits:
 * `/feedback/entities` stays empty (account.test.ts's accepted verdicts pin it so), the summary's daily series stays
 * empty (the reviews carry no date), and the channel, tag, dimension, category, subcategory, sentiment, usefulness,
 * rating and urgent filters are not applied (the reviews carry none of those fields: the handler would count none of
 * them under such a filter, or all of them under `category=other`). (8.00.00, Q6) A case that holds a project
 * (`caseProjects`) also gets its documents' quote checks (`quoteChecksOf`).
 */
export function accountFor(evalCase: EvalCase): readonly AccountRoute[] {
  const rows = feedbackRows(evalCase);
  const projects = caseProjects(evalCase);
  if (rows.length === 0 && projects.size === 0) return ACCOUNT;
  return [
    ...(projects.size === 0 ? [] : quoteChecksOf(projects)),
    ...(rows.length === 0 ? [] : reviewRoutes(rows)),
    ...ACCOUNT,
  ];
}

/** Whether `template` ("GET /projects/:id", "GET /projects/:id/**") names `key` ("GET /projects/p1"), by segment. */
export function routeMatches(template: string, key: string): boolean {
  const want = template.split('/');
  const got = key.split('/');
  const rest = want.at(-1) === '**';
  const fixed = rest ? want.slice(0, -1) : want;
  const sized = rest ? got.length > fixed.length : got.length === fixed.length;
  return sized && fixed.every((part, i) => part === got[i] || (part.startsWith(':') && (got[i] ?? '') !== ''));
}

/** The account's answer to `call`, or undefined when it has none. */
export function accountAnswer(account: readonly AccountRoute[], call: ApiCall): { answer: unknown } | undefined {
  const key = `${call.method} ${call.path}`;
  const found = account.find((entry) => routeMatches(entry.route, key));
  if (found === undefined) return undefined;
  return { answer: found.respond === undefined ? found.answer : found.respond(call) };
}

/** The stores one run sees: a search names the app it was asked for (one id per name), and a lookup finds only an id
 *  a search gave; an Android package is never found (web search is off, so the model asks for it). */
interface EvalStore {
  search: (term: string) => AppStoreApp[];
  lookup: (platform: 'ios' | 'android', id: string) => StoreAppLookup;
}

export function evalStore(): EvalStore {
  const names = new Map<string, string>();
  return {
    search: (term) => {
      const name = term.trim();
      if (name === '') return [];
      const id = [...names].find(([, known]) => known === name)?.[0] ?? String(6_450_000_001 + names.size);
      names.set(id, name);
      return [{ id, name, developer: 'Example Apps', url: `https://apps.apple.com/app/id${id}` }];
    },
    lookup: (platform, id) => {
      const name = platform === 'ios' ? names.get(id) : undefined;
      return name === undefined ? { status: 'missing' } : { status: 'found', app: { name, developer: 'Example Apps' } };
    },
  };
}
