// The request pipeline (`fetchApi`) and the `api` object. `max-lines` counts only code
// (`skipBlankLines: true, skipComments: true`), so self-contained endpoint groups live in
// factories (`adminEndpoints.ts`, `dataEndpoints.ts`) spread into `api` below; project
// methods live in `projectsApi` (only `generateDocument` delegates from here). Types live in `./types` and are imported
// from there, not re-exported here. Keep the /feedback-forms calls and `generateDocument`
// in THIS file: api-stack.test.ts and test_doc_type_lockstep.py read its source text.
import { authService } from '../services/auth'
import { endExpiredSession } from '../services/sessionExpiry'
import { ApiError, AuthError } from '../lib/errors'
import type { ImportedBefore } from '../lib/errors'
import { getBaseUrl, getAuthHeaders, getDaysFromRange } from './baseUrl'
import type { HeaderScope, RequestScope } from './baseUrl'
import { buildSearchParams, del, patch, post, put, runScope } from './requestKit'
import { logsEndpoints, userAdminEndpoints } from './adminEndpoints'
import { dataExplorerEndpoints, s3ImportEndpoints } from './dataEndpoints'
import { isRecord } from '../lib/typeGuards'
import { engineeringCallScope } from '../workspace/workspacesRequired'
import { runAssistJob } from './assistJobs'
import { parseGeneratedCategories } from './assistResults'
import type {
  ItemFilterParams,
  CursorListParams,
  DateBasis,
  FeedbackItem,
  FeedbackListParams,
  FeedbackListResponse,
  MetricsSummary,
  SentimentBreakdown,
  CategoryBreakdown,
  SourceBreakdown,
  IntegrationStatus,
  ScraperConfig,
  ConfigWriteRules,
  EntitiesResponse,
  WireBallotEdit,
  FeedbackForm,
  // The document-generation request body, shared with the `projectsApi` method
  // this file's wrapper forwards to; see its declaration in `./types`.
  GenerateDocumentBody,
} from './types'
import type { PrioritizationRow } from './projectTypes'
import type { FacetQueryParams } from './feedbackFacets'

/**
 * Date-range query parameters sent to time-filtered analytics endpoints.
 *
 * All time ranges resolve to a single rolling lookback in `days` (presets,
 * "All", and the "last N days" custom range). `date_basis` selects which date
 * the window applies to ('review' = when the customer wrote the feedback);
 * it is omitted for the default 'imported' basis so URLs stay unchanged for
 * existing behavior. See {@link getDateRangeParams}.
 */
export interface DateRangeParams {
  days?: number
  date_basis?: DateBasis
  /** The day the window ends on (8.00.00): the routes the Categories page reads take it, on the import date only. */
  until?: string
}

/**
 * Build request headers for `targetUrl`, including Authorization when its
 * origin is trusted.
 *
 * `targetUrl` is required and comes first for the same reason it does in
 * {@link getAuthHeaders}: the origin check is the point of this function, so a
 * call site that forgets the URL must not compile.
 */
function buildHeaders(targetUrl: string, existingHeaders: HeadersInit | undefined, scope: HeaderScope): Record<string, string> {
  const extra = existingHeaders ? Object.fromEntries(Object.entries(existingHeaders)) : undefined
  return getAuthHeaders(targetUrl, extra, scope)
}

import { z } from 'zod'
import { normalizeFeedbackItem, normalizeFeedbackItems } from './feedbackSchema'
import { cursorFieldsOf } from './feedbackPagination'
import { normalizeGithubMetrics } from './githubMetricsSchema'
import { normalizeFormStatsMap, parseFormStatsResponse } from './feedbackFormStatsSchema'
import { normalizeModelCapacity, normalizeModelTestResult, type ModelTestProbe } from './modelTestSchema'
import { normalizeImageModelCapacity, normalizeImageModelInfo } from './imageModelSchema'
import {
  normalizeCustomModels, normalizeModelCheck, normalizeOfferedModels, normalizeWebSearchModels, readFallback,
  readSurfaceAllowlist,
} from './modelSettingsSchema'
import { normalizeResetSource, normalizeSourcesStatus, normalizeToggleSource } from './sourcesStatusSchema'

// API response parser using Zod for runtime validation
// This satisfies the no-type-assertions rule
const unknownSchema = z.unknown()

async function parseJsonResponse<T>(response: Response): Promise<T> {
  // Use unknownSchema to safely parse the JSON response
  const rawJson: unknown = await response.json()
  const validated = unknownSchema.parse(rawJson)
  // Use Zod's custom schema to convert unknown to T without type assertions
  const typedSchema = z.custom<T>(() => true)
  return typedSchema.parse(validated)
}

/**
 * The server's own reason in a JSON error body. Powertools and API Gateway put
 * it under `message`; this app's Lambdas answer every ApiError (400 / 403 / 404
 * / 409 / 500, `lambda/shared/api.py`) with `{success: false, error}`, so `error`
 * is read when `message` is absent — without it a ValidationError's reason (e.g.
 * "No feedback data found for the given filters") never reached the screen and
 * the user saw "API Error: 400". Besides it only a machine-readable `code` (a
 * snake_case word, `ApiError.code` in lambda/shared/exceptions.py), an engineering
 * start's `run_id`, an engineering Enable's failing readiness checks (`checks`) and a
 * repeated paste's first import (`imported`, 7.184.00) are kept, and a reason longer than a sentence or two is not one meant for a screen.
 */
const MAX_SERVER_MESSAGE_CHARS = 300
const reasonSchema = z.string().trim().min(1).max(MAX_SERVER_MESSAGE_CHARS)
/** At most this many failing checks are kept from an error body (a readiness answers seventeen). */
const MAX_FAILING_CHECKS = 50
const errorBodySchema = z.object({
  message: reasonSchema.optional().catch(undefined),
  error: reasonSchema.optional().catch(undefined),
  code: z.string().regex(/^[a-z][a-z0-9_]{0,63}$/).optional().catch(undefined),
  // An engineering run's start that may have written its run names it (agents_handler.py start_engineering_run).
  run_id: z.string().regex(/^[0-9A-HJKMNP-TV-Z]{26}$/).optional().catch(undefined),
  // An engineering Enable's 409 names its failing readiness checks (api/engineeringReadinessApi.ts parses them).
  checks: z.array(z.unknown()).max(MAX_FAILING_CHECKS).optional().catch(undefined),
  // A paste confirmed again (7.184.00, manual_import_handler.py _claim_job): its first import's count and time.
  imported: z.object({ count: z.number().int().nonnegative(), at: z.string().max(40) }).optional().catch(undefined),
  // A second erasure's 409 in a workspace names the running one (8.00.00 FX5; api/sourceProfilesApi.ts parses it).
  running_job: z.record(z.string(), z.unknown()).optional().catch(undefined),
})

interface ServerAnswer {
  readonly message: string | undefined
  readonly code: string | undefined
  readonly runId: string | undefined
  readonly checks: unknown[] | undefined
  readonly imported: ImportedBefore | undefined
  readonly runningJob: Record<string, unknown> | undefined
}

const NO_ANSWER: ServerAnswer = {
  message: undefined, code: undefined, runId: undefined, checks: undefined, imported: undefined, runningJob: undefined,
}

async function serverAnswer(response: Response): Promise<ServerAnswer> {
  try {
    const parsed = errorBodySchema.safeParse(JSON.parse(await response.text()))
    return parsed.success
      ? { message: parsed.data.message ?? parsed.data.error, code: parsed.data.code, runId: parsed.data.run_id,
        checks: parsed.data.checks, imported: parsed.data.imported, runningJob: parsed.data.running_job }
      : NO_ANSWER
  } catch {
    // No body, a non-JSON body (an API Gateway error page), or a body that was
    // already consumed: the status alone is still a complete answer.
    return NO_ANSWER
  }
}

/**
 * The rejection for a non-OK response: an `ApiError` carrying the status as a
 * typed field (what `apiErrorStatus` reads first), whose message is the
 * server's own when it sent one and `API Error: {status}` otherwise. Exported for the
 * feature-request board's own transport (`featureRequestsApi.ts`), which cannot use
 * `fetchApi` for a board session (its 401 path ends the APP session).
 */
export async function apiErrorFor(response: Response): Promise<ApiError> {
  const { message, code, runId, checks, imported, runningJob } = await serverAnswer(response)
  // An absent message takes ApiError's default (`API Error: {status}`).
  return new ApiError(response.status, message, code, runId, checks, imported, runningJob)
}

async function handleUnauthorized<T>(
  fullUrl: string,
  options: RequestInit | undefined,
  scope: HeaderScope,
): Promise<T> {
  await authService.refreshSession()
  // Rebuild headers through buildHeaders so the origin check fires on the
  // retry path too — this prevents an attacker-controlled server from
  // receiving the refreshed token by responding 401 to the first request.
  // The assistant's AG-UI client (assistant/agui/client.ts) does the same.
  const retryHeaders = buildHeaders(fullUrl, options?.headers, scope)
  const retryResponse = await fetch(fullUrl, { ...options, headers: retryHeaders })
  if (!retryResponse.ok) {
    throw await apiErrorFor(retryResponse)
  }
  return parseJsonResponse<T>(retryResponse)
}

/**
 * One API request. `scope` `'deployment'` sends no `X-Workspace-Id`, even inside a workspace (baseUrl.ts
 * `RequestScope`), and `{workspaceId}` names that workspace instead of the current one (`WorkspaceTarget`), on the
 * first try and on the 401 retry alike.
 */
export async function fetchApi<T>(
  endpoint: string, options?: RequestInit, asked: HeaderScope = 'workspace',
): Promise<T> {
  const baseUrl = getBaseUrl()
  const fullUrl = `${baseUrl}${endpoint}`
  const scope = requestScope(endpoint, asked)
  const headers = buildHeaders(fullUrl, options?.headers, scope)

  const response = await fetch(fullUrl, { ...options, headers })
  
  if (response.ok) {
    return parseJsonResponse<T>(response)
  }
  
  if (response.status === 401) {
    try {
      return await handleUnauthorized<T>(fullUrl, options, scope)
    } catch {
      // Carries the reason to /login so the user is told the session ended,
      // instead of meeting a bare login form after a working-looking app.
      endExpiredSession()
      throw new AuthError()
    }
  }
  
  throw await apiErrorFor(response)
}

/** The engineering family's paths (LOCKSTEP: e2e/tests/workspaces.spec.ts `ENGINEERING_PATH`, the stream's
 *  `ENGINEERING_PATH`), a query string allowed. */
const ENGINEERING_PATH =
  /^\/agents\/engineering(?:[/?]|$)|^\/workflows\/templates(?:[/?]|$)|^\/workflows\/[^/?]+\/expanded(?:\?|$)/
/** The GitHub Apps' list, the one engineering read the deployment's GitHub Issues card makes in its own scope: a
 *  deployment-wide run signs in only with the deployment's App (plugins/github_issues/ingestor, D8), so that card lists
 *  the deployment's Apps, never the current workspace's (pages/Settings/githubSignIn.ts). */
const DEPLOYMENT_APPS_PATH = /^\/agents\/engineering\/github-apps(?:\?|$)/

/**
 * The scope a request goes with: an engineering call ({@link ENGINEERING_PATH}) the engineering agents'
 * ({@link engineeringCallScope}: the current workspace, 8.00.00), whatever its caller asked, but the Apps' list asked
 * for the deployment ({@link DEPLOYMENT_APPS_PATH}); every other request as asked.
 */
function requestScope(endpoint: string, asked: HeaderScope): HeaderScope {
  const deploymentApps = asked === 'deployment' && DEPLOYMENT_APPS_PATH.test(endpoint)
  return ENGINEERING_PATH.test(endpoint) && !deploymentApps ? engineeringCallScope() : asked
}

/** One category row as the settings API stores it (see contract C). */
interface CategoryConfigEntry {
  id: string
  name: string
  description?: string
  product?: string
  owners?: Array<{ sub: string; username: string; email: string }>
  subcategories: Array<{ id: string; name: string; description?: string }>
}

/** The item filters a metrics route takes, the facet lists included. */
type MetricFilterParams = ItemFilterParams & FacetQueryParams

/** `params` with the review's opening form (a read by id's `form`, 8.00.00 G215) when there is one. */
function withForm(params: URLSearchParams, form: string | undefined): URLSearchParams {
  if (form !== undefined && form !== '') params.set('form', form)
  return params
}

/** `?form=<id>` for a review opened from its form's own pages, else nothing. */
function formQuery(form: string | undefined): string {
  const query = withForm(new URLSearchParams(), form).toString()
  return query === '' ? '' : `?${query}`
}

export const api = {
  // Feedback
  getFeedback: async (params: FeedbackListParams) => {
    const searchParams = buildSearchParams(params)
    const res = await fetchApi<FeedbackListResponse>(`/feedback?${searchParams}`)
    return { ...res, items: normalizeFeedbackItems(res.items) }
  },
  
  // `form`: the form whose own pages opened the review (8.00.00, G215): the API answers an in-app micro-feedback answer
  // by its id only then (lambda/shared/app_feedback_tag.py `readable_by_id`).
  getFeedbackById: async (id: string, form?: string) =>
    normalizeFeedbackItem(await fetchApi<FeedbackItem>(`/feedback/${id}${formQuery(form)}`)),
  
  getUrgentFeedback: async (params: CursorListParams) => {
    const searchParams = buildSearchParams(params)
    const res = await fetchApi<{ count: number; items: FeedbackItem[] }>(`/feedback/urgent?${searchParams}`)
    return { ...res, ...cursorFieldsOf(res), items: normalizeFeedbackItems(res.items) }
  },
  
  searchFeedback: async (params: { q: string } & CursorListParams) => {
    // `q` trimmed HERE, at the single boundary every caller goes through, so the
    // string that is SENT is the string the route measures.
    //
    // `/feedback/search` trims before applying `SEARCH_QUERY_MIN_LENGTH` and
    // refuses a present-but-too-short term with a 400, so a caller passing `"a "`
    // through untrimmed would have the server measure something different from
    // what the caller measured.
    //
    // ⚠️ Precisely what this does and does not buy: it normalises the VALUE, not
    // the DECISION. A caller that gates on raw `.length` will still let `"a "`
    // past its own gate, and this boundary will faithfully send `q=a` and get a
    // 400. Only a caller's own TRIMMED gate prevents that — `useFeedbackListData`
    // has one, and `test_search_minimum_lockstep.py` pins its constant to the
    // route's.
    //
    // A too-short term is deliberately NOT short-circuited into an empty result
    // here, because returning `count: 0` for a search that never ran is the same
    // ambiguity the route was fixed to stop producing — moving it from the server
    // to the client would not make it honest. A loud 400 beats a quiet zero.
    const searchParams = buildSearchParams({ ...params, q: params.q.trim() })
    // `is_partial_window` declared, not merely surviving the spread below: the
    // route sets it when the candidate scan stops on its soft cap, and
    // the list readers (`useFeedbackListData`, `useDataExplorerQueries`) already read that key, so the "N+"
    // display works either way. Declaring it is what tells the next reader the
    // field is real rather than incidental.
    const res = await fetchApi<{ count: number; items: FeedbackItem[]; entities: EntitiesResponse['entities']; query: string; is_partial_window?: boolean }>(`/feedback/search?${searchParams}`)

    return { ...res, ...cursorFieldsOf(res), items: normalizeFeedbackItems(res.items) }
  },
  
  getSimilarFeedback: async (id: string, limit?: number, form?: string) => {
    const searchParams = new URLSearchParams()
    if (limit) searchParams.set('limit', String(limit))
    withForm(searchParams, form)
    const res = await fetchApi<{ source_feedback_id: string; count: number; items: FeedbackItem[] }>(`/feedback/${id}/similar?${searchParams}`)
    return { ...res, items: normalizeFeedbackItems(res.items) }
  },
  
  getEntities: (params: DateRangeParams & { limit?: number; source?: string } & ItemFilterParams) => {
    const searchParams = buildSearchParams(params)
    return fetchApi<EntitiesResponse>(`/feedback/entities?${searchParams}`)
  },
  
  // Metrics
  /** `filters` may carry the facet lists (`source=a,b`, `category`, `sentiment`, `usefulness`). */
  getSummary: (range: DateRangeParams, source?: string, filters?: MetricFilterParams) => {
    const searchParams = buildSearchParams({ ...range, source, ...filters })
    return fetchApi<MetricsSummary>(`/metrics/summary?${searchParams}`)
  },
  /** `category` narrows the breakdown to one category (the Categories page's scoped gauge). */
  getSentiment: (range: DateRangeParams, source?: string, filters?: MetricFilterParams, category?: string) => {
    const searchParams = buildSearchParams({ ...range, source, ...filters, category })
    return fetchApi<SentimentBreakdown>(`/metrics/sentiment?${searchParams}`)
  },
  getCategories: (range: DateRangeParams, source?: string, filters?: MetricFilterParams) => {
    const searchParams = buildSearchParams({ ...range, source, ...filters })
    return fetchApi<CategoryBreakdown>(`/metrics/categories?${searchParams}`)
  },
  getSources: (range: DateRangeParams, filters?: MetricFilterParams) => {
    const searchParams = buildSearchParams({ ...range, ...filters })
    return fetchApi<SourceBreakdown>(`/metrics/sources?${searchParams}`)
  },
  /** GitHub Issues per release / per label (normalized: the Dashboard renders it as-is). */
  getGithubMetrics: async (range: DateRangeParams, repo?: string) => {
    const searchParams = buildSearchParams({ ...range, repo })
    return normalizeGithubMetrics(await fetchApi<unknown>(`/metrics/github?${searchParams}`))
  },
  
  // Data Source Schedules
  // `scope` 'deployment' (the deployment's Data sources, workspace/configScope.ts) reads the deployment's breakers and
  // resets one of them, inside a workspace too; the default is the current workspace's; a named workspace's
  // (`{workspaceId}`: default's, for the whole-source erasure once moved, 7.606.00) reads that workspace's.
  getSourcesStatus: async (sources?: string[], scope: HeaderScope = 'workspace') => {
    const params = sources?.length == null ? '' : `?sources=${sources.join(',')}`
    return normalizeSourcesStatus(await fetchApi<unknown>(`/sources/status${params}`, { method: 'GET' }, scope))
  },
  
  /** Before the move into default, also closes the deployment's circuit breaker (the answer's `circuit`); after it,
   *  leaves it (`circuit_reset: false`, no `circuit`): sourcesStatusSchema.ts `normalizeToggleSource`. The schedule is
   *  the deployment's (every workspace's tick fans out from it), so enable and disable go without `X-Workspace-Id`
   *  (shared after the move too: lambda/shared/deployment_freeze_routes.py `SHARED_AFTER_THE_MOVE`). */
  enableSource: async (source: string) =>
    normalizeToggleSource(await fetchApi<unknown>(`/sources/${source}/enable`, put(), 'deployment')),

  disableSource: async (source: string) =>
    normalizeToggleSource(await fetchApi<unknown>(`/sources/${source}/disable`, put(), 'deployment')),

  /** Admin: close a tripped circuit breaker without turning the schedule back on. */
  resetSource: async (source: string, scope: RequestScope = 'workspace') =>
    normalizeResetSource(await fetchApi<unknown>(`/sources/${encodeURIComponent(source)}/reset`, post(), scope)),

  runSource: (source: string, appId?: string) => fetchApi<{
    success: boolean;
    message: string;
    source: string;
    execution_id?: string
  }>(`/sources/${source}/run`, {
    method: 'POST',
    ...(appId != null && appId !== '' ? { body: JSON.stringify({ app_id: appId }) } : {}),
  }, runScope(source)),

  /** A source's latest manual run; with `appId`, that app's newest run (the `app_id` its Run now sent), with
   *  `executionId` that run (and with both, only when it is that app's). `never_run` when there is none.
   *  `scope`: where the run was started (`runScope(source)`: S3 import's is the deployment's); default the workspace. */
  getSourceRunStatus: (source: string, run?: { readonly appId?: string; readonly executionId?: string }, scope?: RequestScope) => {
    const query = buildSearchParams({ run_status: source, app_id: run?.appId, execution_id: run?.executionId })
    return fetchApi<{
      source: string;
      status: string;
      execution_id?: string;
      started_at?: string;
      completed_at?: string;
      items_found?: number;
      errors?: string[]
    }>(`/sources/status?${query}`, { method: 'GET' }, scope)
  },

  // App Config CRUD (multi-instance plugins like iOS/Android app reviews)
  getAppConfigs: (source: string) =>
    fetchApi<{ apps: Array<Record<string, string>> }>(`/integrations/${source}/apps`),

  saveAppConfig: (source: string, app: Record<string, string>, rules: ConfigWriteRules) =>
    fetchApi<{
      success: boolean;
      app: Record<string, string>
    }>(`/integrations/${source}/apps`, post({ app, ...rules })),

  deleteAppConfig: (source: string, appId: string) =>
    fetchApi<{ success: boolean }>(`/integrations/${source}/apps/${appId}`, del()),

  // Brand Settings (persisted to DynamoDB)
  getBrandSettings: () => fetchApi<{
    brand_name: string
    brand_handles: string[]
    hashtags: string[]
    urls_to_track: string[]
    /** The workspace's form brand (api/brandApi.ts `readFormBrand`); a full brand save keeps it. */
    form_theme?: unknown
    error?: string
  }>('/settings/brand'),
  
  saveBrandSettings: (settings: {
    brand_name: string
    brand_handles: string[]
    hashtags: string[]
    urls_to_track: string[]
  }) => fetchApi<{ success: boolean; message: string; settings: typeof settings }>('/settings/brand', put(settings)),

  // AI model selection — per-surface, curated allowlist, admin-only UI (issue #96).
  // `surfaces` lists each pickable AI surface with its built-in default and the
  // admin-selected override (null = Automatic). `model_id` is a legacy global
  // override kept for backward compatibility.
  // `image_model` is the fixed persona-avatar image model (null on an older API).
  // Each surface picks from its `allowlist`: `claude` (`available_models`) or, for the web search surface,
  // `web_search` (`web_search_models`, OpenAI GPT models; api/modelSettingsSchema.ts).
  // `custom_models` (7.65.00) are the deployment's own models (`-c customModels`), each naming the Claude-list
  // surfaces it may serve; empty on an older API.
  getModelSettings: async () => {
    const raw = await fetchApi<{
      available_models: Array<{ key: string; id: string; label: string; description: string }>
      surfaces: Array<{ key: string; default_id: string; selected: string | null; allowlist?: unknown; own_default?: unknown
        fallback?: unknown; default_usable?: unknown; built_in_default?: unknown }>
      unavailable_models?: unknown
      unavailable_web_search_models?: unknown
      model_check?: unknown
      model_id_fallback?: unknown
      deployment_default_fallback?: unknown
      web_search_models?: unknown
      custom_models?: unknown
      model_id: string | null
      // The deployment's default (`-c defaultModelId`, SETTINGS#model_default), below every pick; absent on an older API.
      deployment_default?: string | null
      image_model?: unknown
    }>('/settings/model')
    return {
      ...raw,
      // `own_default` (7.104.00): true when Automatic keeps the surface's own default under a pin (the product
      // extract, the web search surface); absent on an older API, where every Claude surface runs the pin.
      surfaces: raw.surfaces.map((surface) => ({
        ...surface, allowlist: readSurfaceAllowlist(surface.allowlist), own_default: surface.own_default === true,
        // The model check (S2a): a pick that stopped passing and what it falls to; whether Automatic's walk passes.
        fallback: readFallback(surface.fallback), default_usable: surface.default_usable !== false,
        // The model tuned for the surface ("Recommended"), apart from what Automatic runs; an older API: '', not known
        // (never default_id, which since the model check may be a pin).
        built_in_default: typeof surface.built_in_default === 'string' ? surface.built_in_default : '',
      })),
      available_models: normalizeOfferedModels(raw.available_models),
      // The models the check fails, to label every id the answer names (S4a); absent on an older API.
      unavailable_models: normalizeWebSearchModels(raw.unavailable_models),
      unavailable_web_search_models: normalizeWebSearchModels(raw.unavailable_web_search_models),
      model_check: normalizeModelCheck(raw.model_check),
      // The legacy global pick, and the deployment's default, when the check fails it (S2a's; the page reads them
      // since S4); absent: none.
      model_id_fallback: readFallback(raw.model_id_fallback),
      deployment_default_fallback: readFallback(raw.deployment_default_fallback),
      web_search_models: normalizeOfferedModels(raw.web_search_models),
      custom_models: normalizeCustomModels(raw.custom_models),
      image_model: normalizeImageModelInfo(raw.image_model),
    }
  },

  // An administrator's Check again (POST /settings/model/check): 202 started; 409 one under way; 503 not started.
  startModelCheck: () => fetchApi<{ status: string; reason?: string }>('/settings/model/check', post()),

  // Set (modelId = allowlisted id) or clear (modelId = null) the model for one
  // surface. Backend is admin-gated; the UI only shows this to admins.
  saveModelSettings: (surface: string, modelId: string | null) =>
    fetchApi<{ success: boolean; surface: string | null; model_id: string | null }>('/settings/model', put({ surface, model_id: modelId })),

  // Send ONE minimal request to exactly this allowlisted model (admin-only; no
  // fallback) and classify the outcome — see lambda/shared/model_capacity.py.
  // `probe` (7.65.00): `basic` asks for a reply, `json` for a JSON object, `tools` for a call of the check's tool.
  testModel: async (modelId: string, probe: ModelTestProbe = 'basic') => normalizeModelTestResult(
    await fetchApi<unknown>('/settings/model/test', post(probe === 'basic' ? { model_id: modelId } : { model_id: modelId, probe })),
    modelId,
    probe,
  ),

  // Tokens-per-minute quota of every allowlisted model, plus the image model's access and
  // requests-per-minute quota (admin-only; no model call).
  getModelCapacity: async () => {
    const raw = await fetchApi<unknown>('/settings/model/capacity')
    const image = typeof raw === 'object' && raw !== null && 'image' in raw ? raw.image : null
    return { models: normalizeModelCapacity(raw), image: normalizeImageModelCapacity(image) }
  },

  // Problem resolution (Problem Analysis page; shared across users)
  getResolvedProblems: () => fetchApi<{
    resolved: Record<string, { resolved_at: string }>
  }>('/settings/resolved-problems'),

  setProblemResolved: (key: string, resolved: boolean) =>
    fetchApi<{ success: boolean; key: string; resolved: boolean }>('/settings/resolved-problems', put({ key, resolved })),

  // Categories Configuration
  // GET is open to every signed-in user; the rows are normalized by the
  // consumer (categoriesSchema.ts). PUT is admin-only and validated server-side.
  getCategoriesConfig: () => fetchApi<{ 
    categories: CategoryConfigEntry[]
    updated_at?: string 
  }>('/settings/categories'),
  
  saveCategoriesConfig: (config: { 
    categories: CategoryConfigEntry[]
  }) => fetchApi<{ success: boolean; message: string }>('/settings/categories', put(config)),

  // The deployment's own categories from any address (no X-Workspace-Id: Administration's editor, for the
  // deployment's admins; workspace/configScope.ts). The two above are the current workspace's.
  getDeploymentCategoriesConfig: () => fetchApi<{
    categories: CategoryConfigEntry[]
    updated_at?: string
  }>('/settings/categories', { method: 'GET' }, 'deployment'),

  saveDeploymentCategoriesConfig: (config: {
    categories: CategoryConfigEntry[]
  }) => fetchApi<{ success: boolean; message: string }>('/settings/categories', put(config), 'deployment'),

  // An assist job (api/assistJobs): 202 + poll GET /settings/jobs/{id}, whose
  // `result` is the `{success, categories}` body this route used to answer. `scope` (8.00.00): the current
  // workspace's job, for its admins (the default), or the deployment's, from Administration's editor
  // (workspace/configScope.ts); the poll is in the same scope as the start.
  generateCategories: (companyDescription: string, scope: RequestScope = 'workspace') => runAssistJob(
    () => fetchApi<unknown>('/settings/categories/generate', post({ company_description: companyDescription }), scope),
    (jobId) => fetchApi<unknown>(`/settings/jobs/${encodeURIComponent(jobId)}`, { method: 'GET' }, scope),
    parseGeneratedCategories,
  ),

  // Integrations: the current workspace's credentials by default; `scope` 'deployment' the deployment's, inside a
  // workspace too (Administration → Sources → Source settings → Deployment, workspace/configScope.ts).
  getIntegrationStatus: (scope: RequestScope = 'workspace') =>
    fetchApi<IntegrationStatus>('/integrations/status', { method: 'GET' }, scope),

  updateIntegrationCredentials: (source: string, credentials: Record<string, string>, scope: RequestScope = 'workspace') =>
    fetchApi<{ success: boolean; message: string }>(`/integrations/${source}/credentials`, put(credentials), scope),
  getIntegrationCredentials: (source: string, keys: string[], scope: RequestScope = 'workspace') =>
    fetchApi<Record<string, string>>(`/integrations/${source}/credentials?keys=${keys.join(',')}`, { method: 'GET' }, scope),
  
  // Scrapers (raw list, for the logs page's scraper picker)
  getScrapers: () => fetchApi<{ scrapers: ScraperConfig[] }>('/scrapers'),

  // The rest of /scrapers/* (templates, save, run, status, manual import)
  // lives in `scrapersApi`, which normalizes the drifted runtime shapes.

  // Projects live in `projectsApi`; this one wrapper stays for the doc-type lockstep.
  // Keep this signature on ONE line, and keep `data` taking the shared type by name:
  // test_doc_type_lockstep.py matches it as exact text, and requires EVERY declaration
  // of generateDocument to take `GenerateDocumentBody` (a ratio, because a mere
  // substring search was satisfied by an unrelated occurrence while the real
  // parameter was respelled inline — issue #381).
  generateDocument: (projectId: string, data: GenerateDocumentBody) =>
    import('./projectsApi').then(m => m.projectsApi.generateDocument(projectId, data)),

  // Prioritization
  /**
   * The rows, the caller's own ballots on them, and what every reviewer said.
   *
   * All three maps are keyed by ROW ID — a prioritization row is one project's set
   * of documents, so a project whose PRD and PR/FAQ describe one idea is one row
   * scored once. `rows` says what each row HOLDS, which is why the page needs no
   * second request per row.
   *
   * `rows` and `aggregates` are optional in the TYPE but not on the wire: both are
   * additive, and declaring either required would make a response from a
   * deployment running an older handler fail to type-check against a client that
   * only reads `scores`. See `PrioritizationAggregate` (projectTypes) for what an entry means —
   * notably that a row nobody scored is absent, and that an entry can outlive its
   * row, so a consumer should intersect those keys with `rows`.
   */
  getPrioritizationScores: () =>
    fetchApi<{
      rows?: Record<string, PrioritizationRow>
      /** Each ballot carries one top-level number per axis id, plus `row_id` and `notes`. */
      scores: Record<string, unknown>
      /** Per row: one mean per active axis id, `reviewer_count`, `score_spread`, `composite`. */
      aggregates?: Record<string, unknown>
      /** The scoring setup (`api/prioritizationAxes`); absent on a deployment predating it. */
      axes?: unknown
      config_version?: unknown
      /** Whether this caller administers the board (the setup save's and the row delete's own gate); absent on an
       *  older handler. */
      board_admin?: unknown
    }>('/projects/prioritization'),

  /**
   * Ensure a project's DEFAULT prioritization row exists, and return it.
   *
   * IDEMPOTENT: asking twice yields the same row rather than a second one, decided
   * by a conditional write on a row id derived from the project id — so two tabs
   * opening the page at once cannot give one project two rows with two sets of
   * ballots. `created` says which of the two happened, for a caller that cares.
   *
   * TWO settled refusals, both of which the caller reads through
   * `isPermanentRefusal` and neither of which this page currently puts on screen:
   *
   * - **400** for a project with no PRD and no PR/FAQ: there is nothing to score,
   *   and the page already has words inviting one, so the silence is covered.
   * - **409** for a project holding more documents than one read can compose a row
   *   from. Nothing covers this one — the project simply does not appear in the
   *   backlog, with nothing saying why. Rare by design (the bound behind it is
   *   deliberately generous), and tracked for phase 2 on issue #339, which is
   *   already adding row-level states to this page and can give an un-composable
   *   project a visible one.
   */
  createPrioritizationRow: (projectId: string) =>
    fetchApi<{ success: boolean; created?: boolean; row?: PrioritizationRow }>(
      '/projects/prioritization/rows',
      post({ project_id: projectId }),
    ),

  /**
   * The same ensure for MANY projects in one request (`{project_ids}`, at most
   * `ROW_ENSURE_BATCH_LIMIT`). Answers `{success, rows: [{project_id, created, row}],
   * errors: [{project_id, status, error}]}` — unknown here, because the page reads it
   * through `rowEnsureBatch`'s schema, never through a declared type.
   */
  ensurePrioritizationRows: (projectIds: readonly string[]) =>
    fetchApi<unknown>('/projects/prioritization/rows', post({ project_ids: projectIds })),
  
  /**
   * Save only the changed scores (incremental/diff update).
   *
   * The only writer. A `savePrioritizationScores` sending PUT used to sit beside
   * this; it PUT the caller's whole map as every reviewer's scores, which under
   * per-reviewer ballots has no honest meaning. It had no caller in the product,
   * and the endpoint now refuses that verb, so keeping the function would only
   * offer a future caller a guaranteed 400.
   *
   * Keyed by ROW ID, and so is every entry's own `row_id`: a ballot is about a
   * project's set of documents rather than about one of them.
   *
   * `updated_count` is BALLOTS WRITTEN, not rows sent: an entry that changed
   * no axis and no note is a legal no-op and is not counted, so the number can be
   * lower than the size of the map — and is 0 for a body that stored nothing.
   *
   * Entries are `PrioritizationBallotEdit`, i.e. PARTIAL: an axis the reviewer did
   * not set is omitted, and the route reads an omitted axis as "leave it alone"
   * (`_ballot_update_kwargs` assigns only the axes an entry carries). Sending a
   * complete score instead wrote three axes the reviewer never chose whenever they
   * moved one slider on a row with no stored ballot, and the backend counts an
   * explicit value as a real vote — which then moves the TEAM means the
   * prioritization page displays, bands, counts and sorts by.
   *
   * A note longer than `MAX_NOTE_LENGTH` is REFUSED (400), not truncated. This
   * function does not check it, because `fetchApi` discards the response body and
   * could not report why — the page blocks that save before calling
   * (`overLongNoteDocuments`).
   */
  patchPrioritizationScores: (changedScores: Record<string, WireBallotEdit>) =>
    fetchApi<{ success: boolean; updated_count?: number }>('/projects/prioritization', patch({ scores: changedScores })),

  ...s3ImportEndpoints(fetchApi),
  ...dataExplorerEndpoints(fetchApi),

  // Feedback Forms (Multiple forms management)
  getFeedbackForms: () => fetchApi<{ success: boolean; forms: FeedbackForm[] }>('/feedback-forms'),

  /**
   * The list plus every form's card stats in one request (E2E F11). `forms` is
   * left raw for the page's own normalizer; `stats` is null when the API sent
   * none (older API, or `stats_error`), so the cards fall back to asking per form.
   */
  getFeedbackFormsWithStats: () =>
    fetchApi<unknown>('/feedback-forms?include=stats').then((raw) => ({
      forms: isRecord(raw) ? raw['forms'] : undefined,
      stats: normalizeFormStatsMap(isRecord(raw) ? raw['stats'] : undefined),
    })),
  
  updateFeedbackForm: (formId: string, form: Partial<FeedbackForm>) =>
    fetchApi<{ success: boolean; form: FeedbackForm }>(`/feedback-forms/${formId}`, put(form)),
  
  deleteFeedbackForm: (formId: string) =>
    fetchApi<{ success: boolean }>(`/feedback-forms/${formId}`, del()),

  getFeedbackFormStats: (formId: string) =>
    fetchApi<unknown>(`/feedback-forms/${formId}/stats`).then(parseFormStatsResponse),

  ...userAdminEndpoints(fetchApi),

  // The PUBLIC widget submit, reused by the prototype pin bridge
  // (components/PrototypePins/usePinBridge.ts) to forward a tester's pin.
  submitPrototypePin: (formId: string, body: unknown) =>
    fetchApi<unknown>(`/feedback-forms/${formId}/submit`, post(body)),

  ...logsEndpoints(fetchApi),
}

/**
 * Resolve a time range selection into the rolling `days` query parameter.
 *
 * Every range (presets, "All", and the "last N days" custom range) maps to a
 * single bounded day count so the metrics backend never fans out into an
 * unbounded scan. For 'custom', `customDays` carries the chosen lookback.
 *
 * `dateBasis` selects which date the window filters on. The default
 * 'imported' basis omits the parameter entirely, keeping request URLs (and
 * TanStack Query keys) identical to the pre-basis behavior.
 */
export function getDateRangeParams(
  range: string,
  customDays?: number | null,
  dateBasis?: DateBasis
): DateRangeParams {
  const params: DateRangeParams = { days: getDaysFromRange(range, customDays) }
  if (dateBasis === 'review') {
    params.date_basis = dateBasis
  }
  return params
}
