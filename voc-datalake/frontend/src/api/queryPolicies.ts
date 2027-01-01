/**
 * @fileoverview The SPA's caching policy: how long each kind of query result is
 * reused before it is asked for again. One place, so a page never has to guess.
 *
 * Customer feedback only changes when new reviews are ingested (a scheduled
 * plugin run, an import, a form submission) or an admin reprocesses or erases
 * data. Re-asking for the same counts every 30 s, or every time the browser tab
 * regains focus, costs requests (and per-day DynamoDB walks) for answers that
 * have not changed. So every query key belongs to one of five families:
 *
 * | Family         | staleTime | gcTime | Refetch on focus | What                                        |
 * |----------------|-----------|--------|------------------|---------------------------------------------|
 * | `feedbackData` | 5 min     | 30 min | no               | metrics, feedback lists/detail, Radar data  |
 * | `config`       | 10 min    | 30 min | no               | categories, brand, sources, dimensions, AI models, Radar brands, company context |
 * | `live`         | 30 s      | 5 min  | yes              | per-user moving state: conversations, runs, plans, jobs, brief, logs |
 * | `polled`       | 30 s      | 5 min  | no               | live data a mounted poller already refreshes (the sidebar's agent list) |
 * | `standard`     | 60 s      | 5 min  | yes              | everything else (projects, agents config, users, forms, scrapers) |
 *
 * Writes keep the caches honest rather than short timers: every write that
 * moves feedback data calls `invalidateFeedbackData` (api/invalidateFeedbackData.ts),
 * and a finished reprocess / erasure / S3 import is noticed by the watcher in
 * api/feedbackDataWatch.ts. Pollers (`refetchInterval`) and a query's own
 * explicit `staleTime` still win: query options override these defaults.
 *
 * Retries: once, and never for a 4xx — a 401/403/404/409 is the server's settled
 * answer, so asking again only doubles the request (the "404 fetched twice"
 * finding). 408 and 429 (timeout, throttling) are the exceptions that can change.
 *
 * A 409 `workspace_required` (3h-S12a-2b: a projects request that names no workspace, the projects' switch on), from
 * any query or mutation, is handed to the workspace gate (workspace/workspacesRequired.ts), which then shows the
 * picker or the first run instead of the page that asked.
 *
 * Every query-key root in `src/` MUST be listed in {@link ROOT_FAMILIES};
 * `queryPolicies.test.ts` scans the source and fails on an unlisted (or stale)
 * root, so a new query cannot ship without a policy.
 *
 * @module api/queryPolicies
 */
import { MutationCache, QueryCache, QueryClient } from '@tanstack/react-query'
import type { QueryKey } from '@tanstack/react-query'
import { AuthError } from '../lib/errors'
import { noteWorkspaceRequired } from '../workspace/workspacesRequired'
import { apiErrorStatus } from './apiErrorStatus'

export type CacheFamily = 'feedbackData' | 'config' | 'live' | 'polled' | 'standard'

interface FamilyPolicy {
  readonly staleTime: number
  readonly gcTime: number
  readonly refetchOnWindowFocus: boolean
}

const SECOND = 1_000
const MINUTE = 60 * SECOND

/** Every family states all three options, so a sub-key default fully replaces its root's. */
export const FAMILY_POLICIES: Readonly<Record<CacheFamily, FamilyPolicy>> = {
  feedbackData: { staleTime: 5 * MINUTE, gcTime: 30 * MINUTE, refetchOnWindowFocus: false },
  config: { staleTime: 10 * MINUTE, gcTime: 30 * MINUTE, refetchOnWindowFocus: false },
  live: { staleTime: 30 * SECOND, gcTime: 5 * MINUTE, refetchOnWindowFocus: true },
  polled: { staleTime: 30 * SECOND, gcTime: 5 * MINUTE, refetchOnWindowFocus: false },
  standard: { staleTime: MINUTE, gcTime: 5 * MINUTE, refetchOnWindowFocus: true },
}

/**
 * The family of every query-key root (`queryKey[0]`) used in the app.
 * Kept alphabetical; the classification test names any root missing here.
 */
export const ROOT_FAMILIES: Readonly<Record<string, CacheFamily>> = {
  'agents': 'live', // runs, run events, assistant plans; the list is `polled` (below)
  'aggregates-rebuild': 'live', // (8.00.00) Taxonomy → the counters' rebuild job, polled while it runs
  'all-app-configs': 'config',
  'all-project-details': 'standard',
  'app-configs': 'config',
  'assistant': 'live', // conversation list; approval previews set staleTime 0 themselves
  'ballot-session': 'live',
  'brand-settings': 'config',
  'categories': 'feedbackData',
  'categories-config': 'config',
  'categories-feedback': 'feedbackData',
  'categories-feedback-search': 'feedbackData',
  'categories-feedback-urgent': 'feedbackData',
  'category-reprocess-job': 'live',
  'category-reprocess-changes': 'live', // (8.00.00) a reprocess job's changed reviews, which grow while it runs
  'category-reprocess-sources': 'config', // (8.00.00) the reprocess slice's sources: the scope's profiles and counted ones
  'chat-scope-count': 'feedbackData', // the /chat panel's live review count (pages/Chat/useScopeCount)
  'chat-scope-options': 'feedbackData', // the /chat panel's source and category choices
  'company-context': 'config',
  'company-persona-jobs': 'live', // the library's generate / import jobs, polled while one runs (like project-jobs)
  'company-personas': 'standard', // Knowledge → Company → Personas (the shared persona library)
  'connect': 'standard',
  'data-explorer-buckets': 'standard',
  'data-explorer-feedback': 'feedbackData',
  'data-explorer-s3': 'standard',
  'data-quality': 'feedbackData', // Data Explorer usefulness distribution (/metrics/data-quality)
  'decision-review-search': 'feedbackData', // ProjectDetail decision evidence picker (/feedback/search)
  // Its logo and assets are signed links (a workspace's last 15 min): an unused answer leaves the cache before they
  // expire, and an open view signs new ones on focus (7.615.00; workspaceDeleteApi.lockstep.test.ts), where `config`
  // kept them 30 min with no refetch on focus.
  'design-system': 'standard',
  // The GitHub Issues card's stored App id (Administration → Sources → Source settings: changes only when an administrator saves it).
  'integration-credentials': 'config',
  'dimension-metrics': 'feedbackData',
  'dimensions-config': 'config',
  'document-comments': 'live', // margin comment threads of a PR/FAQ / PRD series (reviewers comment meanwhile)
  'document-lineage': 'standard', // (8.00.00) the reviews a document's sentences cite (an erasure or a new version moves them)
  'engineering-benchmark-cases': 'config', // (8.00.00) Agents → Skills → a connection's own benchmark cases (change only when an administrator saves or retires one)
  'engineering-gates': 'config', // (7.52.00) Registry → Quality gates: the packs, steps and briefs (a release changes them)
  'engineering-knowledge': 'live', // (7.52.00) the setup guide's Knowledge and Tenets reviews: versions a run drafts and a person decides
  'engineering-registry': 'config', // (7.52.00) the Registry's cards (a release, or an administrator making a card, changes them)
  'engineering-kiro': 'config', // (7.615.00) the Kiro key's state and listing (an administrator storing or removing it changes it)
  'engineering-learn': 'live', // (8.00.00) a flow's cross-run learning of a week, which each ended run adds to
  'engineering-judgement-fable': 'config', // (7.616.00) "Use Fable for the judgement seats" (an administrator's switch)
  'engineering-memory': 'live', // (8.00.00) a connection's agent memory, which runs write and administrators curate
  'engineering-templates': 'config', // (7.52.00) a template's source text from the bundle (a release changes it)
  'engineering-github-apps': 'config', // Agents → Connections → Connect GitHub: the deployment's GitHub Apps (change only when an administrator changes them)
  'engineering-public-repositories': 'standard', // (7.57.00) Add a public repository: GitHub's answer to the picker's search (stars and pushes move meanwhile)
  'engineering-skill-library': 'config', // (7.56.00) the engineering agents' skills library from the bundle (a release changes it)
  'engineering-issues-source': 'config', // Agents → Connections: the deployment's GitHub Issues source as its connections configure it (changes only on an administrator's switch, install, check or removal)
  'engineering-connections': 'config', // Agents → Connections: the repository connections (change only when an administrator changes them)
  'engineering-readiness': 'live', // an engineering automation's readiness checks before Enable (each set-up step moves them)
  'engineering-runs': 'live', // an engineering run's monitor: overview, board, conversation (polled while it runs)
  'engineering-scorecards': 'live', // Agents → Skills: a role's scorecards, which each ended run adds a row to
  'engineering-skills': 'live', // Agents → Skills: the skills' versions, which the coach proposes after a run
  'engineering-settings': 'config', // Agents → Spend: the administrators' hard cap (changes only when they change it)
  'engineering-setup': 'config', // Agents → Setup guide: what the administrators chose (changes only when one of them saves)
  'engineering-spend': 'live', // Agents → Spend: a month of the spend ledger, which grows while runs work
  'entities': 'feedbackData',
  'entities-all-sources': 'feedbackData',
  'erasure-jobs': 'live', // GET /settings/erasure → {jobs, sources}: polled while a job runs
  'feedback-catalogue': 'config', // GET /feedback/catalogue: field meanings, change only with a release (Data Explorer → Fields)
  // A platform admin's direct link: the console's entry for a slug, looked up once (workspace/platformDirectEntry.ts).
  'platform-direct-entry': 'standard',
  'feature-requests': 'standard', // feedback boards, their requests and a request's detail (api/featureRequestsApi)
  'feedback': 'feedbackData',
  'feedback-access': 'config', // the caller's category/source scope
  'feedback-forms': 'standard',
  // One form as the builder edits it (GET /feedback-forms/{id}): read once per page, its draft is the page's own.
  'feedback-form-v2': 'standard',
  'feedback-preview': 'feedbackData', // the persona / research wizards' live match count
  'feedback-problems': 'feedbackData',
  'feedback-similar': 'feedbackData',
  'flow-setup': 'config', // (7.52.00) the flow canvas's Registry cards, gate packs, briefs and assertions vocabulary (a release or an administrator changes them)
  'form-stats': 'standard',
  'generator-config': 'config',
  'githubMetrics': 'feedbackData',
  'import-history': 'standard', // import runs (Data sources → Import history); a finished upload invalidates it
  'inline-image': 'config', // a presigned image read as a data: URL (hooks/useInlineImage)
  'integration-status': 'standard',
  'library': 'live', // (7.62.00) the Documents Library: items, their text and `#` suggestions (an upload's status moves while its text is extracted; the list polls only then)
  'logs': 'config', // ['logs', 'alerts']: the alerting switch and recipients
  'logs-summary': 'live',
  'memory': 'standard',
  'metrics': 'feedbackData', // (7.70.00) Leadership's adoption views (GET /metrics/adoption): daily rollups; a saved baseline invalidates them
  'model-capacity': 'config',
  'model-settings': 'config',
  'my-ai-mode': 'config', // the caller's way of working with AI (GET /users/me/ai-mode, admin-set)
  'my-context': 'config',
  'my-workspaces': 'config', // the caller's workspaces and the current one (GET /me/workspaces[/current]); a switch is a page load
  'participants': 'standard', // lists, people, asks (an ask's detail polls itself while sending)
  'passkey': 'config', // whether the signed-in person has a passkey (Cognito, read once for the sign-in offer)
  'persona-copy-sources': 'standard', // a project's "Copy from…" sources (library + the caller's projects)
  'persona-evidence': 'feedbackData', // (7.64.00) a persona's new matching reviews: they arrive with ingestion
  'platform-costs': 'standard', // the platform console's cost per workspace (GET /platform/costs), by range
  'platform-workspaces': 'standard', // the platform console's list of every workspace (GET /platform/workspaces)
  'prioritization-config': 'config', // the workspace scoring setup (metrics, weights)
  'prioritization-scores': 'standard',
  'processing-logs': 'live',
  'product-context': 'standard',
  'product-docs': 'standard',
  'product-proposal': 'standard', // (7.104.00) a project's latest product proposal; read again after an accept, a dismiss or a finished extract
  'project': 'standard',
  'project-jobs': 'live',
  'projects': 'standard',
  'prototype-card': 'feedbackData', // (7.68.00) a framed prototype's validation card, per form for five minutes (components/PrototypePins/usePinBridge: the public submit route's throttle is every form's); the Validate tab's save removes it
  'prototype-pins': 'live',
  'radar': 'feedbackData', // overview, detail, releases, compare, reviews; brands are config (below)
  'release-watch': 'feedbackData',
  'resolved-problems': 'live',
  'retention-windows': 'config', // the platform's retention windows (7.133.00), beside the source profiles
  's3-import-files': 'live',
  's3-import-reprocess': 'live', // one reprocess run (GET /s3-import/reprocess/{run_id}), polled while running
  's3-import-sources': 'standard',
  'scraper-logs': 'live',
  'scraper-templates': 'config',
  'scrapers': 'standard',
  'sentiment': 'feedbackData',
  'settings': 'config', // changelog, e-mail inbox; the per-user brief/onboarding are live (below)
  'source-profiles': 'config',
  'source-run-status': 'live',
  'sources': 'feedbackData', // /metrics/sources
  'sources-status': 'live',
  'summary': 'feedbackData',
  'system-log-environment': 'standard', // GET /logs/system/environment: changes only with a deploy or a setting
  'system-log-queues': 'live', // GET /logs/system/queues: failure-queue depth moves with every failed message
  'system-log-request': 'polled', // GET /logs/system/request: one invocation's lines, polled while running
  'system-logs': 'polled', // GET /logs/system: a CloudWatch search, polled while running
  'urgent': 'feedbackData',
  'user-category-access': 'standard',
  'users': 'standard',
  'validation': 'standard', // (7.68.00) a project's Validate step: its plan and report (its AI jobs are awaited in validationApi, not polled through this key)
  'validation-logs': 'live',
  'voice-offer': 'live', // (7.69.00) a persona's voice offer: the month's minutes and today's sessions left move with use
  'voice-session': 'polled', // (7.69.00) a voice session's status, polled until its transcript is filed
  'voice-usage': 'standard', // (7.69.00) Administration → AI: this month's voice minutes
  'voting-session': 'live',
  'voting-session-open': 'live',
  'web-review-methods': 'live', // what each review site's runs learned (pages/Scrapers, api/webReviewMethodsApi.ts)
  'workflows': 'standard',
}

/** Sub-keys whose family differs from their root's. Registered after the roots, so they win. */
export const SUB_KEY_FAMILIES: readonly (readonly [QueryKey, CacheFamily])[] = [
  // The sidebar polls the agent list every 60 s (hooks/useAgentsNeedingDecision); a focus
  // refetch on top would only repeat it. Runs, run events and plans stay live.
  [['agents', 'list'], 'polled'],
  // A workspace's members change by other admins' hand: read like the users list, not like the caller's own list.
  [['my-workspaces', 'members'], 'standard'],
  // A workspace's plugins, the same: its other admins turn them on and off.
  [['my-workspaces', 'plugins'], 'standard'],
  [['radar', 'brands'], 'config'],
  [['settings', 'my-briefing'], 'live'],
  [['settings', 'my-onboarding'], 'live'],
  [['settings', 'my-decision-email'], 'live'],
]

function startsWith(queryKey: QueryKey, prefix: QueryKey): boolean {
  return prefix.every((part, index) => queryKey[index] === part)
}

function rootFamily(root: unknown): CacheFamily {
  return typeof root === 'string' ? (ROOT_FAMILIES[root] ?? 'standard') : 'standard'
}

/** The family a query key resolves to (unknown roots read as `standard`, the global default). */
export function cacheFamilyOf(queryKey: QueryKey): CacheFamily {
  const sub = SUB_KEY_FAMILIES.find(([prefix]) => startsWith(queryKey, prefix))
  return sub === undefined ? rootFamily(queryKey[0]) : sub[1]
}

const MAX_RETRIES = 1
/** 4xx statuses that can answer differently when asked again: a timeout and throttling. */
const RETRYABLE_CLIENT_STATUSES: ReadonlySet<number> = new Set([408, 429])

/**
 * Retry once, but never a settled client error (401/403/404/409/…) nor an
 * ended session (fetchApi already sent the user to /login). A failure with no
 * status (network, aborted) and a 5xx are worth one more try.
 */
export function shouldRetryQuery(failureCount: number, error: unknown): boolean {
  if (failureCount >= MAX_RETRIES || error instanceof AuthError) return false
  const status = apiErrorStatus(error)
  return status === null || status < 400 || status >= 500 || RETRYABLE_CLIENT_STATUSES.has(status)
}

/** Register every non-default family on `queryClient` (roots first, then the sub-key refinements). */
function registerQueryPolicies(queryClient: QueryClient): void {
  for (const [root, family] of Object.entries(ROOT_FAMILIES)) {
    if (family !== 'standard') queryClient.setQueryDefaults([root], FAMILY_POLICIES[family])
  }
  for (const [prefix, family] of SUB_KEY_FAMILIES) queryClient.setQueryDefaults(prefix, FAMILY_POLICIES[family])
}

/** The app's QueryClient: the `standard` family as the global default, plus every family's defaults. */
export function createAppQueryClient(): QueryClient {
  const queryClient = new QueryClient({
    queryCache: new QueryCache({ onError: noteWorkspaceRequired }),
    mutationCache: new MutationCache({ onError: noteWorkspaceRequired }),
    defaultOptions: { queries: { ...FAMILY_POLICIES.standard, retry: shouldRetryQuery } },
  })
  registerQueryPolicies(queryClient)
  return queryClient
}
