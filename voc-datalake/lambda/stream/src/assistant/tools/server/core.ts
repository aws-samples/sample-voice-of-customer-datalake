/**
 * `core` pack server tools — available on every page.
 */
import { EventType, type CustomEvent } from '@ag-ui/core';
import { z } from 'zod';
import { ISSUE_ANALYTICS_PLUGIN } from '../../../plugin-capabilities.js';
import { CUSTOM_EVENTS, DEFAULT_WINDOW_DAYS } from '../../contract.js';
import type { AssistantRunContext, ServerToolDefinition } from '../../types.js';
import type { ToolDeps } from '../deps.js';
import { AssistantToolError } from '../errors.js';
import { isRecord } from '../../../lib/is-record.js';
import { jsonResult, pick, withinBudget } from '../format.js';
import { idProperty, idSchema, parseToolInput, resolveId, toolSpec } from '../spec.js';
import { searchFeedbackSpec, webSearchSpec } from './search-specs.js';
import { recordsAt, summarizeFeedback, toFeedbackSource, toFeedbackSources } from './feedback-shape.js';
import { getProjectRoute, getSettingsRoute, seg, serverTool, syncServerTool, windowDaysProperty, windowDaysSchema, windowQuery } from './common.js';
import { summarizeProject } from './project-shape.js';
import { readCategoryScope, readVisibleCategories } from './category-access.js';
import { readWorkspaceOf } from '../read-scope.js';
import { breakdownLabels, labelResult, readCategoryLabeller } from './category-labels.js';
import { ITEM_FILTER_PROPERTIES, itemFilterShape } from './item-filters.js';
import { DIMENSION_KEY_PATTERN } from '../dimension-patterns.js';
import { floorForRun, isEmptyFloor, readLimitForRun, type FeedbackFloor } from './feedback-floor.js';
import { floorQuery, type FloorQuery, type RouteFloorField } from './floor-args.js';

const METRICS = ['summary', 'sentiment', 'categories', 'sources', 'personas', 'github', 'dimensions'] as const;
/** Every metric route takes channel / tags / dims; all but github (always github_issues) take `source`. */
const UNSOURCED_METRICS = new Set<string>(['github']);

const metricsInput = z.object({
  metric: z.enum(METRICS),
  days: windowDaysSchema.optional(),
  source: z.string().trim().min(1).max(100).optional(),
  key: z.string().trim().regex(DIMENSION_KEY_PATTERN).optional(),
  ...itemFilterShape,
}).strict().refine((args) => args.metric !== 'dimensions' || args.key !== undefined, {
  error: 'the dimensions metric needs `key` (a dimension key from list_dimensions)',
  path: ['key'],
});

type MetricsArgs = z.infer<typeof metricsInput>;

/** What every metric route filters on besides the window; `sentiment` also takes one category. */
const METRIC_FLOOR_FIELDS: ReadonlySet<RouteFloorField> = new Set(['source', 'usefulness', 'channel', 'tag', 'dims', 'rating', 'urgent']);
const SENTIMENT_FLOOR_FIELDS: ReadonlySet<RouteFloorField> = new Set([...METRIC_FLOOR_FIELDS, 'category']);
/** The issue-analytics source (its manifest's `capabilities.issueAnalytics`, never a spelled id: TENETS.md tenet 5);
 *  '' without one, which a floor never admits. */
const GITHUB_SOURCE = ISSUE_ANALYTICS_PLUGIN ?? '';

/**
 * The metric's filters under the user's floor (floor-args.ts). github reads the issue-analytics source only, so it
 * is checked as `source=<that plugin>` (a floor without that source matches nothing) and sends none.
 */
function metricsFloor(ctx: AssistantRunContext, args: MetricsArgs) {
  const unsourced = UNSOURCED_METRICS.has(args.metric);
  const outcome = floorQuery(
    floorForRun(ctx.page, ctx.props),
    { source: unsourced ? GITHUB_SOURCE : args.source, channel: args.channel, tag: args.tag, dims: args.dims },
    'get_metrics',
    args.metric === 'sentiment' ? SENTIMENT_FLOOR_FIELDS : METRIC_FLOOR_FIELDS,
  );
  if (outcome.kind === 'query' && unsourced) return { kind: 'query' as const, query: { ...outcome.query, source: undefined } };
  return outcome;
}

function metricsQuery(ctx: AssistantRunContext, args: MetricsArgs, floored: FloorQuery) {
  return {
    ...windowQuery(ctx, args.days),
    source: floored.source,
    ...floored,
    key: args.metric === 'dimensions' ? args.key : undefined,
  };
}

const feedbackItemInput = z.object({
  feedback_id: idSchema.optional(),
  include_similar: z.boolean().optional(),
}).strict();

const projectInput = z.object({ project_id: idSchema.optional() }).strict();

const navigationInput = z.object({
  path: z.string().trim().min(1).max(200),
  label: z.string().trim().min(1).max(80),
}).strict();

/** SPA routes a navigation chip may point at (`:id` = one plain id segment). */
const NAVIGATION_ROUTES: readonly RegExp[] = [
  /^\/$/,
  /^\/dashboard$/,
  /^\/feedback\/[\w.:-]{1,128}$/,
  /^\/categories$/,
  /^\/problems$/,
  /^\/projects$/,
  /^\/projects\/[\w.:-]{1,128}$/,
  /^\/prioritization$/,
  /^\/data-explorer$/,
  /^\/scrapers$/,
  /^\/feedback-forms$/,
  /^\/settings$/,
  /^\/memory$/,
  /^\/agents$/,
  /^\/agents\/[\w.:-]{1,128}$/,
  /^\/radar$/,
];

export function isAllowedNavigationPath(path: string): boolean {
  return NAVIGATION_ROUTES.some((route) => route.test(path));
}

/** The record entries of `projects`; any other body (or a non-array `projects`) reads as none. */
const projectsListSchema = z.object({
  projects: z.array(z.unknown()).transform((items) => items.filter(isRecord)),
}).catch({ projects: [] });

/** The floor and reading cap search_feedback runs under; nothing when the user set neither (today's call). */
function flooredSearch(ctx: AssistantRunContext): { floor?: FeedbackFloor; readLimit?: number } {
  const floor = floorForRun(ctx.page, ctx.props);
  const readLimit = readLimitForRun(ctx.props);
  return { ...(isEmptyFloor(floor) ? {} : { floor }), ...(readLimit === undefined ? {} : { readLimit }) };
}

function searchFeedbackTool(deps: ToolDeps): ServerToolDefinition {
  return serverTool('search_feedback', 'core', searchFeedbackSpec(), async (input, ctx) => {
    // Before any read: a named workspace nobody verified is refused (read-scope.ts), and a scope that cannot be read
    // fails the tool (closed).
    const workspace = await readWorkspaceOf(ctx);
    const scope = await readCategoryScope(deps, ctx);
    const labels = await readCategoryLabeller(deps, ctx);
    const result = await deps.searchFeedback(isRecord(input) ? input : {}, {
      scope,
      days: ctx.props.days ?? DEFAULT_WINDOW_DAYS,
      dateBasis: ctx.props.dateBasis,
      categoryLabel: (id) => labels.category(id),
      ...flooredSearch(ctx),
      ...(workspace === undefined ? {} : { workspace }),
    });
    return { content: withinBudget(result.formatted), sources: toFeedbackSources(result.items.slice(0, 5)) };
  });
}

function getMetricsTool(deps: ToolDeps): ServerToolDefinition {
  const spec = toolSpec(
    'get_metrics',
    'Pre-computed dashboard metrics over the whole dataset for a time window: summary (totals, average sentiment, '
      + 'urgent count, daily series), sentiment, categories, sources or personas breakdown, dimensions (counts and '
      + 'sentiment per value of one dimension, `key` from list_dimensions), or github (GitHub Issues per '
      + 'software release and per label: volume, sentiment, top complaints/errors, what is new in the latest release). '
      + 'Exact counts — prefer this '
      + 'over searching for "how many" / distribution questions. The window defaults to the page time range.',
    {
      metric: { type: 'string', enum: [...METRICS], description: 'Which breakdown to read.' },
      days: windowDaysProperty('Window in days (default: page time range).'),
      source: { type: 'string', description: 'Source platform filter (every metric except github, which is GitHub Issues only).' },
      key: { type: 'string', description: 'Dimension key; required for metric=dimensions.' },
      ...ITEM_FILTER_PROPERTIES,
    },
    ['metric'],
  );
  return serverTool('get_metrics', 'core', spec, async (input, ctx) => {
    const args = parseToolInput(metricsInput, input);
    const floored = metricsFloor(ctx, args);
    if (floored.kind === 'empty') return { content: floored.content };
    const body = await deps.invoke({
      fn: 'metrics',
      method: 'GET',
      path: `/metrics/${args.metric}`,
      resource: '/metrics/{proxy+}',
      pathParameters: { proxy: args.metric },
      query: metricsQuery(ctx, args, floored.query),
    }, ctx.claims);
    const partial = isRecord(body) && body.is_partial === true
      ? '\n⚠️ is_partial=true: the figures are a lower bound for this window — say so.'
      : '';
    return { content: jsonResult(await labelMetrics(deps, ctx, args.metric, body)) + partial };
  });
}

/** The categories breakdown gains `category_labels` (`{id: label}`); other metrics pass as they are. */
async function labelMetrics(deps: ToolDeps, ctx: AssistantRunContext, metric: string, body: unknown): Promise<unknown> {
  if (metric !== 'categories' || !isRecord(body) || !isRecord(body.categories)) return body;
  if (Object.keys(body.categories).length === 0) return body;
  const labels = breakdownLabels(body.categories, await readCategoryLabeller(deps, ctx));
  return labels === undefined ? body : { ...body, category_labels: labels };
}

async function readSimilar(deps: ToolDeps, feedbackId: string, ctx: AssistantRunContext) {
  const body = await deps.invoke({
    fn: 'metrics',
    method: 'GET',
    path: `/feedback/${seg(feedbackId)}/similar`,
    resource: '/feedback/{id}/similar',
    pathParameters: { id: feedbackId },
    query: { limit: 5 },
  }, ctx.claims);
  return recordsAt(body, 'items');
}

function getFeedbackItemTool(deps: ToolDeps): ServerToolDefinition {
  const spec = toolSpec(
    'get_feedback_item',
    'Read one feedback item in full (defaults to the item open on the current page), optionally with similar items '
      + 'from the same category.',
    {
      feedback_id: idProperty('Feedback id; omit to use the item on screen.'),
      include_similar: { type: 'boolean', description: 'Also return up to 5 similar items.' },
    },
  );
  return serverTool('get_feedback_item', 'core', spec, async (input, ctx) => {
    const args = parseToolInput(feedbackItemInput, input);
    const feedbackId = resolveId(args.feedback_id, ctx.page.feedbackId, 'feedback_id');
    const item = await deps.invoke({
      fn: 'metrics',
      method: 'GET',
      path: `/feedback/${seg(feedbackId)}`,
      resource: '/feedback/{id}',
      pathParameters: { id: feedbackId },
    }, ctx.claims);
    if (!isRecord(item)) throw new AssistantToolError('unavailable', 'The feedback item could not be read.');
    const similar = args.include_similar === true ? await readSimilar(deps, feedbackId, ctx) : undefined;
    const source = toFeedbackSource(item);
    return {
      content: jsonResult(await labelResult(deps, ctx, {
        item: summarizeFeedback(item, 4000),
        ...(similar === undefined ? {} : { similar: similar.map((s) => summarizeFeedback(s, 300)) }),
      })),
      sources: [...(source ? [source] : []), ...(similar === undefined ? [] : toFeedbackSources(similar))],
    };
  });
}

/**
 * An unrestricted caller who sees no category: none is configured (a failed read throws instead), so new reviews
 * get the processor's generic defaults (shared/categorization.py DEFAULT_CATEGORIES). Told to the model with the
 * categories-first rule (guidance.ts) so it sets categories up before it proposes a data source; nothing is refused.
 */
const NO_CATEGORIES_NOTE = 'No categories are configured yet: new reviews are classified into generic default '
  + 'categories until an administrator saves some. Before proposing a new data source, ask the user what they are '
  + 'reviewing and propose categories (Categories first).';

function categoriesNote(restricted: boolean, count: number): string | undefined {
  if (restricted) return 'Only the categories this user may see are listed.';
  return count === 0 ? NO_CATEGORIES_NOTE : undefined;
}

function listCategoriesTool(deps: ToolDeps): ServerToolDefinition {
  const spec = toolSpec(
    'list_categories',
    'The feedback categories the signed-in user can see: name (the id used in filters and in '
      + 'set_feedback_category), description, the product it belongs to, and its subcategories. Read this before '
      + 'proposing a category change, filtering by category or proposing a new data source.',
    {},
  );
  return serverTool('list_categories', 'core', spec, async (input, ctx) => {
    parseToolInput(z.object({}).strict(), input);
    const { restricted, categories } = await readVisibleCategories(deps, ctx);
    const note = categoriesNote(restricted, categories.length);
    return {
      content: jsonResult({ count: categories.length, ...(note === undefined ? {} : { note }), categories }),
    };
  });
}

function listDimensionsTool(deps: ToolDeps): ServerToolDefinition {
  const spec = toolSpec(
    'list_dimensions',
    'The feedback dimensions an admin configured (e.g. product, module, user type): key, label, description, '
      + 'parent dimension and allowed values. Read this before filtering with `dims` or reading '
      + 'get_metrics(metric="dimensions").',
    {},
  );
  return serverTool('list_dimensions', 'core', spec, async (input, ctx) => {
    parseToolInput(z.object({}).strict(), input);
    return { content: jsonResult(await getSettingsRoute(deps, ctx, 'dimensions')) };
  });
}

function listProjectsTool(deps: ToolDeps): ServerToolDefinition {
  const spec = toolSpec(
    'list_projects',
    'List the research projects the user can see (id, name, description, status, persona/document counts).',
    {},
  );
  return serverTool('list_projects', 'core', spec, async (input, ctx) => {
    parseToolInput(z.object({}).strict(), input);
    const body = await deps.invoke({ fn: 'projects', method: 'GET', path: '/projects', resource: '/projects' }, ctx.claims);
    const projects = projectsListSchema.parse(body).projects.map((project) => pick(project, [
      'project_id', 'name', 'description', 'status', 'persona_count', 'document_count', 'updated_at', 'access',
    ], 300));
    return { content: jsonResult({ count: projects.length, projects }) };
  });
}

function getProjectTool(deps: ToolDeps): ServerToolDefinition {
  const spec = toolSpec(
    'get_project',
    'Overview of one project (defaults to the project open on the current page): the signed-in user\u2019s access '
      + '(role, can_edit, can_manage), metadata, its personas (id, name, tagline) and its documents (id, title, type, '
      + 'size) in document_sections, in order: prd, prfaq, prototypes, documents (everything else). Does not return '
      + 'document text — use get_documents for that.',
    { project_id: idProperty('Project id; omit to use the project on screen.') },
  );
  return serverTool('get_project', 'core', spec, async (input, ctx) => {
    const args = parseToolInput(projectInput, input);
    const projectId = resolveId(args.project_id, ctx.page.projectId, 'project_id');
    const body = await getProjectRoute(deps, ctx, projectId);
    const summary = summarizeProject(body);
    ctx.projectAccess.record(projectId, summary.access);
    return { content: jsonResult(summary) };
  });
}

function suggestNavigationTool(): ServerToolDefinition {
  const spec = toolSpec(
    'suggest_navigation',
    'Offer the user a link chip to another page of the app (e.g. "/projects/<id>", "/feedback/<id>", "/problems"). '
      + 'Only app routes are accepted. The user decides whether to follow it.',
    {
      path: { type: 'string', description: 'App route, e.g. /projects/proj_123 or /categories.' },
      label: { type: 'string', maxLength: 80, description: 'Short link text.' },
    },
    ['path', 'label'],
  );
  return syncServerTool('suggest_navigation', 'core', spec, (input, ctx) => {
    const args = parseToolInput(navigationInput, input);
    if (!isAllowedNavigationPath(args.path)) {
      throw new AssistantToolError('invalid_input', `"${args.path.slice(0, 80)}" is not an app route that can be linked.`);
    }
    const event: CustomEvent = {
      type: EventType.CUSTOM,
      name: CUSTOM_EVENTS.navigation,
      value: { path: args.path, label: args.label },
    };
    ctx.emit(event);
    // The chip sits under the answer by itself; a turn that only offered it ends there (runtime/loop.ts).
    return { content: `A link to "${args.label}" (${args.path}) is shown to the user under your answer. `
      + 'If you have not answered the question yet, answer it now in full; if you already have, write nothing '
      + 'more (do not restate or summarise it).' };
  });
}

function webSearchTool(deps: ToolDeps): ServerToolDefinition {
  return serverTool('web_search', 'core', webSearchSpec(), async (input) => {
    const result = await deps.webSearch(input);
    return {
      content: withinBudget(result.content),
      webSources: result.webSources
        .filter((source) => source.url !== '')
        .map((source) => ({ title: source.title || source.url, url: source.url })),
    };
  });
}

export function createCoreServerTools(deps: ToolDeps): ServerToolDefinition[] {
  return [
    searchFeedbackTool(deps),
    getMetricsTool(deps),
    getFeedbackItemTool(deps),
    listProjectsTool(deps),
    getProjectTool(deps),
    suggestNavigationTool(),
    webSearchTool(deps),
    listCategoriesTool(deps),
    listDimensionsTool(deps),
  ];
}
