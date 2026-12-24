/**
 * The account every eval case runs in (the Mac's calibration of 7.242.00, 2026-12-03 10:44: a real-model run saw every
 * lookup fail, because no case faked the category-access scope read): every tool a case can reach answers from the
 * account or the case's own routes, never AWS, and anything unfaked stops the run as a harness error, never scored.
 */
import { BedrockRuntimeClient } from '@aws-sdk/client-bedrock-runtime';
import { DynamoDBClient } from '@aws-sdk/client-dynamodb';
import { LambdaClient } from '@aws-sdk/client-lambda';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { z } from 'zod';
import { bedrockEvents, streamOf } from '../assistant/runtime/__fixtures__/fakes.js';
import { PLAN_FIXTURES } from '../assistant/plan/plan-fixtures.js';
import { NEW_TOOL_VALID_ARGS, SAMPLE_WORKFLOW } from '../assistant/tools/client/new-tools-fixtures.js';
import { AssistantToolError } from '../assistant/tools/errors.js';
import { buildCatalogue } from '../assistant/tools/catalogue.js';
import { fakeContext, fakeDeps } from '../assistant/tools/test-fixtures.js';
import type { ToolDeps } from '../assistant/tools/deps.js';
import type { AssistantToolDefinition } from '../assistant/types.js';
import type { ConverseStreamParams } from '../bedrock/converse-stream.js';
import { ACCOUNT, accountFor, routeMatches } from './account.js';
import type { EvalCase } from './case.js';
import { compare } from './compare.js';
import { EvalError } from './eval-error.js';
import { evalToolDeps, runCase } from './runner.js';

const CASE: EvalCase = {
  id: 'account', title: 'account', page: { kind: 'chat', path: '/chat' }, admin: true, workspace: null, turns: ['go'],
  fixtures: { routes: {}, reviews: [], sourceRuns: {}, executed: {} },
  expect: { plan: false, autonomous: false, artifacts: [], quotes: 0, existing: false },
  recorded: [{ text: 'x' }],
};
const HAIKU = 'global.anthropic.claude-haiku-5-5';

/** A valid input for each server tool that takes ids or text (ids the account does not hold: it answers not found). */
const INPUTS: Readonly<Record<string, Record<string, unknown>>> = {
  search_feedback: { query: 'kettle' },
  get_metrics: { metric: 'summary', days: 14 },
  get_feedback_item: { feedback_id: 'fb_1', include_similar: true },
  get_project: { project_id: 'proj_1' },
  search_memory: { mode: 'conflicts', query: 'Kettles should boil in 60 seconds.' },
  get_plan: { plan_id: 'pl_0123456789ab' },
  get_radar: { brand: 'lumen', view: 'reviews' },
  search_feature_requests: { query: 'kettle' },
  library_search: { query: 'kettle' },
  get_documents: { project_id: 'proj_1', document_ids: ['doc_1'] },
  get_persona: { project_id: 'proj_1', persona_id: 'per_1' },
  get_product_context: { project_id: 'proj_1' },
  list_project_jobs: { project_id: 'proj_1' },
  consult_personas: { project_id: 'proj_1', question: 'Would you buy it?' },
  get_prototype_feedback: { project_id: 'proj_1', document_id: 'doc_1' },
  get_prototype_outline: { project_id: 'proj_1', document_id: 'doc_1' },
  get_feedback_form_stats: { form_id: 'form_1' },
  get_feedback_form_submissions: { form_id: 'form_1' },
  get_scraper_status: { scraper_id: 'lumen_ios' },
  analyze_scraper_url: { url: 'https://example.com/reviews' },
  get_user_access: { username: 'eval-sub' },
  get_agent: { agent_id: 'agent_1' },
  get_workflow: { workflow_id: 'wf_1' },
  list_agent_runs: { agent_id: 'agent_1' },
  get_agent_run: { agent_id: 'agent_1', run_id: 'run_1' },
  validate_workflow: { definition: SAMPLE_WORKFLOW },
  get_engineering_run: { run_id: '01JDA7K3M9Q2R5T8V0W4X6Y1Z3' },
  suggest_navigation: { path: '/projects', label: 'Projects' },
  plan_lookup: { tool: 'list_projects', args: {} },
};

/** A second input for a tool whose modes read different routes (search_memory's search, beside its conflicts). */
const MORE_INPUTS: readonly (readonly [string, Record<string, unknown>])[] = [['search_memory', { query: 'kettle' }]];

/** The server tools that read no route: what they read is faked as a dependency of its own (the web, the stores,
 *  the source runs), or they answer from the catalogue or the page. */
const NO_ROUTE = new Set(['web_search', 'plan_catalogue', 'suggest_navigation', 'find_app_store_app', 'get_source_run',
  'list_source_runs']);

/** A valid input for each client tool with a check or a description (the client tools' fixtures, and the rest). */
const CLIENT_INPUTS: Readonly<Record<string, Record<string, unknown>>> = {
  ...NEW_TOOL_VALID_ARGS,
  save_categories: { categories: [{ label: 'Delivery', subcategories: ['Late', 'Damaged', 'Missing'] }] },
  import_reviews: { source_name: 'Survey', source_id: 'survey', items: [{ text: 'Checkout keeps failing.' }] },
  create_users: { users: [{ email: 'p1@example.com', role: 'users' }] },
  add_participants: { list_id: 'lst_0123456789abcdef', people: [{ email: 'p1@example.com' }] },
  // Personas with no import before them, so its precheck reads the workspace's sources (plan/review-rules.ts, P3-1).
  propose_plan: z.record(z.string(), z.unknown())
    .parse(PLAN_FIXTURES.find((fixture) => fixture.name === 'valid-jobs-without-import')?.plan),
};

const NOT_FOUND = new AssistantToolError('not_found', 'Not found.');

/** The smallest input a tool's schema admits: each required property at its first enum value, its minimum, or a word. */
function minimalInput(tool: Pick<AssistantToolDefinition, 'spec'>): Record<string, unknown> {
  const schema = (tool.spec.toolSpec?.inputSchema?.json ?? {}) as { properties?: Record<string, Record<string, unknown>>; required?: string[] };
  return Object.fromEntries((schema.required ?? []).map((key) => {
    const prop = schema.properties?.[key] ?? {};
    const options = prop.enum;
    if (Array.isArray(options)) return [key, options[0]];
    if (prop.type === 'integer' || prop.type === 'number') return [key, typeof prop.minimum === 'number' ? prop.minimum : 1];
    if (prop.type === 'boolean') return [key, false];
    if (prop.type === 'array') return [key, []];
    if (prop.type === 'object') return [key, {}];
    return [key, 'eval'];
  }));
}

const inputOf = (tool: Pick<AssistantToolDefinition, 'spec'>, name: string) => INPUTS[name] ?? minimalInput(tool);

/** A rejection the test reads (or ignores, as a tool error the model would see). */
const settled = (error: unknown): unknown => error;

/** Every AWS client's `send` (the SDK's clients share one base); none may be called. */
function spyOnAws() {
  const bases = new Set([LambdaClient, DynamoDBClient, BedrockRuntimeClient].map((client) => Object.getPrototypeOf(client.prototype) as { send: () => unknown }));
  return [...bases].map((base) => vi.spyOn(base, 'send').mockRejectedValue(new Error('an eval reached AWS')));
}

/** The routes the tools reach through `deps.invoke` (answered or not), in order. */
function recordRoutes(deps: ToolDeps): string[] {
  const reached: string[] = [];
  const invoke = deps.invoke.bind(deps);
  deps.invoke = (call, claims) => {
    reached.push(`${call.method} ${call.path}`);
    return invoke(call, claims);
  };
  return reached;
}

const adminCtx = () => fakeContext('chat', { path: '/chat' }, { isAdmin: true, claims: { sub: 'eval-sub', 'cognito:groups': 'admins' } });

afterEach(() => vi.restoreAllMocks());

describe('the account', () => {
  it('answers every route each server tool reaches with a valid input (and each read through plan_lookup), with no AWS call', async () => {
    const aws = spyOnAws();
    const { deps, harnessErrors } = evalToolDeps(CASE);
    const reached = recordRoutes(deps);
    const ctx = adminCtx();
    const silent: string[] = [];
    for (const tool of buildCatalogue(deps).filter((t) => t.kind === 'server')) {
      const before = reached.length;
      await tool.execute(inputOf(tool, tool.name), ctx).catch(settled);
      if (reached.length === before && !NO_ROUTE.has(tool.name)) silent.push(tool.name);
    }
    for (const [name, input] of MORE_INPUTS) {
      const tool = buildCatalogue(deps).find((t) => t.name === name);
      if (tool?.kind === 'server') await tool.execute(input, ctx).catch(settled);
    }
    const lookup = buildCatalogue(deps).find((t) => t.name === 'plan_lookup');
    for (const tool of buildCatalogue(deps).filter((t) => t.kind === 'server')) {
      if (lookup?.kind === 'server') await lookup.execute({ tool: tool.name, args: inputOf(tool, tool.name) }, ctx).catch(settled);
    }
    expect({ unfaked: [...new Set(harnessErrors)].sort((x, y) => x.localeCompare(y)), silent, aws: aws.map((spy) => spy.mock.calls.length) })
      .toStrictEqual({ unfaked: [], silent: [], aws: aws.map(() => 0) });
    // The reads the calibration saw fail (the scope read, list_categories, list_projects, search_memory, list_dimensions,
    // get_metrics, the scrapers' list) were reached and answered.
    expect(reached).toStrictEqual(expect.arrayContaining(['GET /feedback/access', 'GET /settings/categories', 'GET /projects',
      'GET /memory', 'GET /settings/dimensions', 'GET /metrics/summary', 'GET /scrapers', 'GET /scrapers/connectors']));
  });

  it('answers every route a client tool\'s check and description reach, each given a valid input, with no AWS call', async () => {
    const aws = spyOnAws();
    const { deps, harnessErrors } = evalToolDeps(CASE);
    const ctx = adminCtx();
    const skipped: string[] = [];
    for (const tool of buildCatalogue(deps)) {
      if (tool.kind === 'server' || (tool.precheck === undefined && tool.describe === undefined)) continue;
      const checked = tool.validate(CLIENT_INPUTS[tool.name] ?? minimalInput(tool), ctx);
      if (!checked.ok) {
        skipped.push(`${tool.name}: ${checked.error.slice(0, 60)}`);
        continue;
      }
      await tool.precheck?.(checked.args, ctx).catch(settled);
      await tool.describe?.(checked.args, ctx).catch(settled);
    }
    expect({ skipped, unfaked: [...new Set(harnessErrors)].sort((x, y) => x.localeCompare(y)), aws: aws.map((spy) => spy.mock.calls.length) })
      .toStrictEqual({ skipped: [], unfaked: [], aws: aws.map(() => 0) });
  });

  it('matches a route by segment: `:name` one, a last `**` one or more, nothing else', () => {
    expect([routeMatches('GET /projects/:id', 'GET /projects/p1'), routeMatches('GET /projects/:id', 'GET /projects/p1/jobs'),
      routeMatches('GET /projects/:id/**', 'GET /projects/p1/jobs'), routeMatches('GET /projects/:id/**', 'GET /projects/p1'),
      routeMatches('GET /projects/:id', 'POST /projects/p1'), routeMatches('GET /projects/:id', 'GET /projects/')])
      .toStrictEqual([true, false, true, false, false, false]);
  });

  it('answers as the backend does: an item by id not found, a source never run, each metric by its own keys, the caller listed with its access', async () => {
    const { deps } = evalToolDeps(CASE);
    const get = (path: string, query?: Record<string, string>) => deps.invoke({ fn: 'metrics', method: 'GET', path, resource: path, ...(query ? { query } : {}) }, { sub: 's' })
      .catch(settled);
    expect([await get('/projects/proj_1/jobs'), await get('/scrapers/lumen_ios/status'), await get('/metrics/sentiment', { days: '7' }),
      await get('/users'), await get('/users/eval-sub/category-access'), await get('/users/someone/category-access')])
      .toStrictEqual([NOT_FOUND, { scraper_id: 'lumen_ios', status: 'never_run' },
        { period_days: 7, is_partial: false, total: 0, breakdown: {}, percentages: {} },
        { users: [{ username: 'eval-sub', sub: 'eval-sub', email: 'eval@example.com', groups: ['admins'], enabled: true }] },
        { all: true, categories: ['*'], sources: null, owned_categories: [] }, NOT_FOUND]);
  });

  it('holds a case\'s reviews as its feedback: the list, an item by id and the summary agree with the search', async () => {
    const reviewed: EvalCase = { ...CASE, fixtures: { ...CASE.fixtures, reviews: [
      { feedback_id: 'fb_1', source: 'app_reviews_ios', text: 'It boils fast.' }, { feedback_id: 'fb_2', source: 'app_reviews_ios', text: 'Lid sticks.' }] } };
    const { deps } = evalToolDeps(reviewed);
    const get = (path: string) => deps.invoke({ fn: 'metrics', method: 'GET', path, resource: path }, { sub: 's' }).catch(settled);
    const row = { feedback_id: 'fb_2', source_platform: 'app_reviews_ios', original_text: 'Lid sticks.' };
    expect([await get('/feedback/fb_2'), await get('/feedback/fb_9'), await get('/metrics/summary'), accountFor(CASE)])
      .toStrictEqual([row, NOT_FOUND, { period_days: 30, is_partial: false, total_feedback: 2, avg_sentiment: 0, urgent_count: 0,
        daily_totals: [], daily_sentiment: [] }, ACCOUNT]);
    expect(await get('/feedback')).toMatchObject({ total: 2, items: [{ feedback_id: 'fb_1' }, row] });
    // The feedback routes beside an item's answer as the account does: the item route catches none of them.
    expect([await get('/feedback/urgent'), await get('/feedback/entities'), await get('/feedback/access')])
      .toStrictEqual([{ items: [] }, { entities: {} }, { all: true, categories: [], sources_all: true, sources: [], source_rule: 'all', sources_denied: [] }]);
  });

  it('changes, for a case with reviews, only the feedback list and the summary: every other exact route answers as the account does', async () => {
    const reviewed: EvalCase = { ...CASE, fixtures: { ...CASE.fixtures, reviews: [{ feedback_id: 'fb_1', source: 'app_reviews_ios', text: 'It boils fast.' }] } };
    const quiet = evalToolDeps(CASE).deps;
    const withReviews = evalToolDeps(reviewed).deps;
    const exactRoutes = ACCOUNT.map((entry) => entry.route).filter((route) => !route.includes(':') && !route.includes('**'))
      .filter((route) => route !== 'GET /feedback');
    const answer = (deps: ToolDeps, route: string) => {
      const [method, path] = route.split(' ');
      return deps.invoke({ fn: 'metrics', method: method === 'POST' ? 'POST' : 'GET', path: path ?? '', resource: path ?? '' }, { sub: 's' }).catch(settled);
    };
    const differing: string[] = [];
    for (const route of exactRoutes) {
      if (JSON.stringify(await answer(quiet, route)) !== JSON.stringify(await answer(withReviews, route))) differing.push(route);
    }
    expect({ checked: exactRoutes.length > 20, differing }).toStrictEqual({ checked: true, differing: [] });
  });

  it('has a store that finds the app it was asked for, and only an id its search gave (an Android package never)', async () => {
    const { deps } = evalToolDeps(CASE);
    const [found] = await deps.searchAppStore('Lumen Kettle', 'us');
    expect([found, await deps.lookupStoreApp('ios', found?.id ?? ''), await deps.lookupStoreApp('ios', '1234567890'),
      await deps.lookupStoreApp('android', 'com.example.kettle')]).toStrictEqual([
      { id: '6450000001', name: 'Lumen Kettle', developer: 'Example Apps', url: 'https://apps.apple.com/app/id6450000001' },
      { status: 'found', app: { name: 'Lumen Kettle', developer: 'Example Apps' } }, { status: 'missing' }, { status: 'missing' }]);
  });

  it('answers each metric with its own window and key, and an empty store search with nothing', async () => {
    const { deps } = evalToolDeps(CASE);
    const get = (path: string, query: Record<string, string>) => deps.invoke({ fn: 'metrics', method: 'GET', path, resource: path, query }, { sub: 's' });
    expect([await get('/metrics/github', { days: '7' }), await get('/metrics/dimensions', { key: 'product' }), await deps.searchAppStore('  ', 'us')])
      .toStrictEqual([{ period_days: 7, is_partial: false, window_days: 7, releases: [], thresholds: {} },
        { period_days: 30, is_partial: false, key: 'product', values: {}, unassigned: 0 }, []]);
  });

  it('lets a case\'s own route win over the account\'s', async () => {
    const own: EvalCase = { ...CASE, fixtures: { ...CASE.fixtures, routes: { 'GET /projects': { projects: [{ project_id: 'p1', name: 'Kettle' }] } } } };
    const { deps } = evalToolDeps(own);
    await expect(deps.invoke({ fn: 'projects', method: 'GET', path: '/projects', resource: '/projects' }, { sub: 's' }))
      .resolves.toStrictEqual({ projects: [{ project_id: 'p1', name: 'Kettle' }] });
  });
});

describe('a real-model run', () => {
  it('whose model calls every server tool the chat offers gets an answer from each (no lookup fails but on its input), with no AWS call', async () => {
    const aws = spyOnAws();
    const servers = new Set<string>(buildCatalogue(fakeDeps()).filter((tool) => tool.kind === 'server').map((tool) => tool.name));
    const offered: string[] = [];
    const calls = { count: 0 };
    const converse = (params: ConverseStreamParams) => {
      calls.count += 1;
      if (calls.count > 1) return streamOf(bedrockEvents({ text: 'done' }));
      const tools = (params.tools ?? []).filter((tool) => servers.has(tool.toolSpec?.name ?? ''));
      offered.push(...tools.map((tool) => tool.toolSpec?.name ?? ''));
      return streamOf(bedrockEvents({ toolUses: tools.map((tool, n) => {
        const name = tool.toolSpec?.name ?? '';
        return { id: `tu${String(n)}`, name, input: inputOf({ spec: tool }, name) };
      }) }));
    };
    const transcript = await runCase(CASE, { source: { kind: 'real', converse }, model: HAIKU });
    // On origin's fake every lookup behind the scope read answered a ServiceError here; now only what the account
    // does not hold fails, as the backend would say it (not found).
    const failed = transcript.toolCalls.filter((call) => call.error).map((call) => `${call.name}: ${(call.result ?? '').slice(0, 30)}`);
    expect({ offered: offered.length > 10, calls: transcript.toolCalls.length, runErrors: transcript.runErrors,
      failed: failed.filter((line) => !line.includes('Not found')), aws: aws.map((spy) => spy.mock.calls.length) })
      .toStrictEqual({ offered: true, calls: offered.length, runErrors: [], failed: [], aws: aws.map(() => 0) });
    expect(offered).toStrictEqual(expect.arrayContaining(['search_feedback', 'get_metrics', 'list_categories', 'list_projects', 'search_memory', 'list_dimensions', 'plan_lookup']));
  });
});

describe('the page window', () => {
  it('is the one the browser sends a new person (14 days): the model is told the window its tools read', async () => {
    const seen: string[] = [];
    const converse = (params: ConverseStreamParams) => {
      seen.push(`${params.systemSuffix ?? ''}\n${JSON.stringify(params.messages)}`);
      return streamOf(bedrockEvents(seen.length === 1
        ? { toolUses: [{ id: 'tu1', name: 'get_metrics', input: { metric: 'summary' } }] } : { text: 'done' }));
    };
    await runCase(CASE, { source: { kind: 'real', converse }, model: HAIKU });
    expect([seen[0]?.includes('Feedback time window: the last 14 days'), seen[1]?.includes(String.raw`\"period_days\":14`)])
      .toStrictEqual([true, true]);
  });
});

describe('the harness-error guard', () => {
  it('records a route neither the case nor the account fakes, and a tool\'s own model call', async () => {
    const { deps, harnessErrors } = evalToolDeps(CASE);
    await deps.invoke({ fn: 'projects', method: 'DELETE', path: '/nowhere', resource: '/nowhere' }, { sub: 's' }).catch(settled);
    await Promise.resolve(deps.converse({ modelId: 'm', messages: [] } as never)).catch(settled);
    expect(harnessErrors).toStrictEqual(['DELETE /nowhere', 'converse (a tool\'s own model call)']);
  });

  it('stops the case as a harness error, with no more model calls, and the same case runs cleanly on the account', async () => {
    const calls = { count: 0 };
    const converse = () => {
      calls.count += 1;
      return streamOf(bedrockEvents(calls.count === 1 ? { toolUses: [{ id: 'tu1', name: 'list_projects', input: {} }] } : { text: 'None yet.' }));
    };
    await expect(runCase(CASE, { source: { kind: 'real', converse }, model: HAIKU, account: [] }))
      .rejects.toStrictEqual(new EvalError('harness error: a tool reached GET /projects, which neither the case nor the account fakes '
        + '(the case spent 0.0000 USD)'));
    expect(calls.count).toBe(1);
    calls.count = 0;
    const clean = await runCase(CASE, { source: { kind: 'real', converse }, model: HAIKU });
    expect({ calls: calls.count, texts: clean.texts, errors: clean.toolCalls.map((call) => call.error), runErrors: clean.runErrors })
      .toStrictEqual({ calls: 2, texts: ['None yet.'], errors: [false], runErrors: [] });
  });

  it('stops a comparison naming the case and the model, and what it spent before', async () => {
    const run = () => Promise.reject(new EvalError('harness error: a tool reached GET /x, which neither the case nor the account fakes'));
    await expect(compare([CASE], { surface: 'chat', models: [HAIKU], capUsd: 1, run, runOptions: (model) => ({ source: { kind: 'recorded' }, model }) }))
      .rejects.toStrictEqual(new EvalError(`account@${HAIKU}: harness error: a tool reached GET /x, which neither the case nor the `
        + 'account fakes (the comparison spent 0.0000 USD on 0 scored run(s) before it)'));
  });

  it('passes any other error of a run on as it is (a bug keeps its type and stack)', async () => {
    const bug = new TypeError('x is not a function');
    const run = () => Promise.reject(bug);
    await expect(compare([CASE], { surface: 'chat', models: [HAIKU], capUsd: 1, run, runOptions: (model) => ({ source: { kind: 'recorded' }, model }) }))
      .rejects.toBe(bug);
  });

  it('leaves a case\'s own error route to the model: a tool error, not a harness error', async () => {
    const down: EvalCase = { ...CASE, fixtures: { ...CASE.fixtures, routes: { 'GET /projects': new Error('the backend is down') } } };
    const { deps, harnessErrors } = evalToolDeps(down);
    await expect(deps.invoke({ fn: 'projects', method: 'GET', path: '/projects', resource: '/projects' }, { sub: 's' }))
      .rejects.toThrow('the backend is down');
    expect(harnessErrors).toStrictEqual([]);
  });
});
