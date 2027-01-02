// Simple mock server for local development
// Run with: node mock-server.js

import http from 'http';
import { readFileSync } from 'node:fs';
import { randomBytes } from 'node:crypto';
import { handleConnectRoutes } from './mock-connect.js';
import { handleOAuthRoutes } from './mock-oauth.js';
import {
  GITHUB_REFERENCE, WEBSITE_REFERENCE, draftedLogoUrl, duplicateMockReference, publicDesignSystem, routeDesignExtract, serveMockLogo,
} from './mock-design-extract.js';
import { INITIAL_COMPONENTS, componentsProblem } from './mock-design-components.js';
import {
  activeAxisIds, axesPayload, ballotComposite, handlePrioritizationConfigRoutes, publicAxes, unknownAxisField,
} from './mock-prioritization-axes.js';
import { handleSourceRoutes } from './mock-sources.js';
import { handleImportHistoryRoutes, importRunsOf } from './mock-import-history.js';
import { handleWebReviewMethodRoutes } from './mock-web-review-methods.js';
import { planRunEvents } from './mock-assistant-plans.js';
import { appReviewNameError, appSourcePlatform, pyStrip } from './mock-app-names.js';
import { handleFormRoutes } from './mock-forms.js';
import { SEED_FORMS as FORMS_V2_SEEDS, seedStats as formsV2SeedStats } from './mock-forms-seeds.js';
import { brandFormTheme, listedForm, listedStats } from './mock-forms-v2.js';
import { handleOnboardingRoutes } from './mock-onboarding.js';
import { handleDecisionEmailRoutes } from './mock-decision-email.js';
import { handleAppFeedbackRoutes } from './mock-app-feedback.js';
import { handleAdoptionRoutes } from './mock-adoption.js';
import { handleAggregatesRebuildRoutes } from './mock-aggregates-rebuild.js';
import { handleAppearanceRoutes } from './mock-appearance.js';
import { handleBriefingRoutes } from './mock-briefing.js';
import { handleAlertRoutes } from './mock-alerts.js';
import { handleEmailInboxRoutes } from './mock-email-inbox.js';
import { handlePlanRoutes } from './mock-plans.js';
import { SAMPLE_FLOW_ID, SAMPLE_RUN_ID, handleEngineeringRunRoutes, isStoredConnection, sampleEngineeringFlow } from './mock-engineering-runs.js';
import { handleEngineeringSkillRoutes } from './mock-engineering-skills.js';
import { handleEngineeringBenchCaseRoutes } from './mock-engineering-bench-cases.js';
import { handleFlowSetupRoutes } from './mock-flow-setup.js';
import { handleEngineeringRegistryRoutes } from './mock-engineering-registry.js';
import { handleEngineeringKnowledgeRoutes } from './mock-engineering-knowledge.js';
import { handleEngineeringCurationRoutes } from './mock-engineering-curation.js';
import { handleEngineeringRunRequestRoutes } from './mock-engineering-run-requests.js';
import { bindSetupAgents, handleEngineeringSetupRoutes, readinessRefusal } from './mock-engineering-setup.js';
import { handleDecisionRoutes } from './mock-decisions.js';
import { handleRadarRoutes } from './mock-radar.js';
import { handleParticipantsRoutes } from './mock-participants.js';
import { handleFeatureRequestRoutes } from './mock-feature-requests.js';
import {
  NOT_WORKSPACE_ADMIN, handleWorkspaceRoutes, isDeploymentMoved, named, ownDataWorkspace, resolve as resolveWorkspace,
  resolving,
} from './mock-workspaces.js';
import { handleWorkspaceSettingsRoutes } from './mock-workspace-settings.js';
import { handleWorkspaceExportRoutes } from './mock-workspace-export.js';
import { handleWorkspaceDeleteRoutes } from './mock-workspace-delete.js';
import { handleDataQualityRoutes, stampBands } from './mock-data-quality.js';
import { handleFeedbackCatalogueRoutes } from './mock-feedback-catalogue.js';
import { handlePersonaRoutes } from './mock-personas.js';
import { focusGroupEvents, handleFocusGroupRoutes } from './mock-focus-groups.js';
import { handleValidationRoutes } from './mock-validation.js';
import { handleVoiceRoutes, handleVoiceUpgrade } from './mock-voice.js';
import {
  advanceProductDocs, handleProductSourceRoutes, isTwinRead, markPersonFields, productDocRow,
} from './mock-product-sources.js';
import { noteSourceScope, radarBrandRefusal } from './mock-radar-brands.js';
import {
  attributeFilterOf, dimensionsConfig, entityExtras, erasableSources, handleDimensionRoutes, seedDimensionFixtures,
  sourceProfiles,
} from './mock-dimensions.js';
import { cursorPage } from './mock-feedback-cursor.js';
import { REASON_CATEGORY_EDIT, stampManualEdit } from './mock-edit-stamp.js';
import { corpusFeedback } from './mock-feedback-corpus.js';
import { problemTree } from './mock-problems.js';
import { countedMetric, facetedMetric, seedUsefulness, withoutParams } from './mock-facets.js';
import { everyOwnStore, ownStore, readsOwnData } from './mock-own-data.js';
import { callerAccess, handleScopeRoutes, scopeAdmits, scopedCategoriesConfig, scopedMetric } from './mock-scope.js';
import { handleProjectActionRoutes, pinFormView, startMockProjectJob, startProjectAssistJob } from './mock-project-actions.js';
import { humanMethodology, projectMethodology, workflowMethodologyWarnings } from './mock-methodology.js';
import { companyLibraryPersonas, handleCompanyPersonaRoutes } from './mock-company-personas.js';
import { handleDocumentReviewRoutes } from './mock-document-review.js';
import { handleDocumentLineageRoutes } from './mock-document-lineage.js';
import { handleLibraryRoutes } from './mock-library.js';
import { handleAssistJobRoutes, startOwnerAssistJob } from './mock-assist-jobs.js';

// Helper: answer with a status and a JSON body (headers set earlier still apply).
function sendJson(res, status, body) {
  res.writeHead(status);
  res.end(JSON.stringify(body));
}

// Helper: ISO timestamp n days in the past.
const daysAgo = (n) => new Date(Date.now() - n * 86400000).toISOString();

const mockFeedback = [
  {
    feedback_id: '1',
    source_platform: 'webscraper',
    source_channel: 'review',
    source_url: 'https://example.com/review/123',
    original_text: 'Really disappointed with the delivery time. Ordered 2 weeks ago and still waiting!',
    rating: null,
    category: 'delivery',
    subcategory: 'late_delivery',
    journey_stage: 'delivery',
    sentiment_label: 'negative',
    sentiment_score: -0.75,
    urgency: 'high',
    impact_area: 'operations',
    problem_summary: 'Customer experiencing significant delivery delay',
    direct_customer_quote: 'Ordered 2 weeks ago and still waiting',
    // Both persona fields, as the real processor writes them. The persona METRICS
    // axis buckets by `persona_type` — a closed enum — because `persona_name` is
    // legitimately null for the anonymous feedback that is most of a real corpus;
    // see the note beside PERSONA_FIELD in lambda/shared/feedback.py.
    persona_name: 'Impatient Shopper',
    persona_type: 'churn_risk',
    // Written today, imported today
    source_created_at: new Date().toISOString(),
    processed_at: new Date().toISOString(),
  },
  {
    feedback_id: '2',
    source_platform: 'manual_import',
    source_channel: 'review',
    original_text: 'Amazing customer service! They resolved my issue within minutes. Highly recommend!',
    rating: 5,
    category: 'customer_support',
    subcategory: 'helpful_agent',
    journey_stage: 'support',
    sentiment_label: 'positive',
    sentiment_score: 0.92,
    urgency: 'low',
    impact_area: 'cx',
    // Real API strips null fields (processor removes None values), so
    // optional fields are omitted rather than null.
    direct_customer_quote: 'resolved my issue within minutes',
    persona_name: 'Satisfied Customer',
    persona_type: 'advocate',
    // Written 3 days ago, imported today
    source_created_at: daysAgo(3),
    processed_at: new Date().toISOString(),
  },
  {
    feedback_id: '3',
    source_platform: 's3_import',
    source_channel: 'post',
    original_text: 'The product quality has really gone downhill. My last 3 orders had defects.',
    rating: null,
    category: 'product_quality',
    subcategory: 'defective',
    journey_stage: 'usage',
    sentiment_label: 'negative',
    sentiment_score: -0.68,
    urgency: 'medium',
    impact_area: 'product',
    problem_summary: 'Multiple defective products received',
    direct_customer_quote: 'last 3 orders had defects',
    persona_name: 'Repeat Customer',
    persona_type: 'existing_customer',
    // Old backfilled review: written ~400 days ago, imported today.
    // Visible under the imported basis, filtered out under the review basis.
    source_created_at: daysAgo(400),
    processed_at: new Date().toISOString(),
  },
];

/**
 * The source / category / sentiment / usefulness lists (mock-facets.js) + `channel` / `dims` /
 * `tag` / stars on top of the date window, as every list / urgent / entities route applies
 * them; `{error}` for a malformed filter.
 */
function filterFeedbackRequest(items, searchParams) {
  const filter = attributeFilterOf(searchParams);
  if (filter.error) return { error: filter.error };
  // A restricted caller (mock-scope.js) never receives another category's items.
  return { items: filterByDateBasis(items, searchParams).filter((f) => scopeAdmits(f.category) && filter.admits(f)) };
}

const badDims = (error) => ({ __status: 400, body: { success: false, error } });

// Per-category sentiment for `GET /metrics/sentiment?category=` (counts sum to
// the category's count in the `/metrics/categories` fixture).
const MOCK_CATEGORY_SENTIMENT = {
  delivery: { positive: 31, neutral: 40, negative: 236, mixed: 5 },
  customer_support: { positive: 12, neutral: 8, negative: 225, mixed: 0 },
  product_quality: { positive: 92, neutral: 51, negative: 49, mixed: 6 },
  pricing: { positive: 40, neutral: 60, negative: 50, mixed: 6 },
  website: { positive: 70, neutral: 40, negative: 20, mixed: 4 },
  app: { positive: 30, neutral: 30, negative: 27, mixed: 2 },
  billing: { positive: 3, neutral: 4, negative: 18, mixed: 1 },
  returns: { positive: 20, neutral: 10, negative: 15, mixed: 1 },
  other: { positive: 8, neutral: 20, negative: 11, mixed: 2 },
};

// Per-source totals of `GET /metrics/sources`; they add up to the summary's 1,247 too.
const MOCK_SOURCE_COUNTS = { webscraper: 523, manual_import: 412, s3_import: 248, github_issues: 64 };
const MOCK_URGENT_COUNT = 23;
// The summary's total: every review the category fixture counts (the sources above add up to it too).
const MOCK_TOTAL_FEEDBACK = Object.values(MOCK_CATEGORY_SENTIMENT)
  .reduce((sum, split) => sum + Object.values(split).reduce((a, b) => a + b, 0), 0);

// The generated corpus (mock-feedback-corpus.js) brings the list up to the fixtures, so a page
// never shows "1,247 reviews" over a list of three. Seeded before the dimension, usefulness and
// type stamps so every review carries them.
mockFeedback.push(...corpusFeedback({
  categorySentiment: MOCK_CATEGORY_SENTIMENT, sourceCounts: MOCK_SOURCE_COUNTS,
  urgentTotal: MOCK_URGENT_COUNT, handWritten: [...mockFeedback],
}));
seedDimensionFixtures(mockFeedback);
seedUsefulness(mockFeedback);
stampBands(mockFeedback);

// (8.00.00, G177) A review stored while Bedrock was out (`enrichment: 'pending'`, lambda/shared/enrichment_pending.py):
// no category, sentiment, urgency or persona yet, so it counts in the summary's total and its source only (the
// aggregator's rule), never in a category. The list, detail and review modal show "Not analysed yet".
const MOCK_PENDING_FEEDBACK = [{
  feedback_id: 'p1',
  source_id: 'p1',
  source_platform: 'manual_import',
  source_channel: 'review',
  original_text: 'The checkout page froze twice before my order went through.',
  original_language: 'en',
  enrichment: 'pending',
  llm_metadata: { error: 'ThrottlingException' },
  source_created_at: new Date().toISOString(),
  processed_at: new Date().toISOString(),
}];
mockFeedback.push(...MOCK_PENDING_FEEDBACK);
/** Each source's count, a pending review's included (`GET /metrics/sources`). */
const sourceCountsWithPending = () => MOCK_PENDING_FEEDBACK.reduce(
  (counts, item) => ({ ...counts, [item.source_platform]: (counts[item.source_platform] ?? 0) + 1 }),
  { ...MOCK_SOURCE_COUNTS });

// Mirrors the real API's date_basis semantics (see metrics_handler.py):
// 'review' filters by source_created_at (when the customer wrote it),
// 'imported' (default) by processed_at (when it entered the data lake).
function filterByDateBasis(items, searchParams) {
  const daysRaw = Number(searchParams?.get('days'));
  const days = Number.isFinite(daysRaw) && daysRaw > 0 ? daysRaw : 7;
  const basis = searchParams?.get('date_basis') === 'review' ? 'review' : 'imported';
  // `until` (8.00.00, lambda/shared/window_end.py): the window ends at the end of that UTC day, imported basis only.
  const until = /^\d{4}-\d{2}-\d{2}$/.test(searchParams?.get('until') ?? '') ? searchParams.get('until') : null;
  const end = until === null ? Date.now() : Date.parse(`${until}T23:59:59Z`);
  const cutoff = end - days * 86400000;
  return items.filter((item) => {
    const dateStr = basis === 'review'
      ? (item.source_created_at ?? item.processed_at)
      : item.processed_at;
    const time = new Date(dateStr).getTime();
    return time >= cutoff && time <= end;
  });
}

/** An ISO timestamp `n` minutes before now (the source-status fixtures' run times). */
const minutesAgo = (n) => new Date(Date.now() - n * 60 * 1000).toISOString();

// Mock EventBridge schedule state per source — the record GET /sources/status
// answers (integrations_handler: {enabled, schedule, rule_name, exists, circuit}
// keyed by source; a source with no rule is {enabled:false, exists:false}).
// `circuit` is the plugin circuit breaker (shared/plugin_circuit.py).
// app_reviews_android is TRIPPED (paused after repeated failures; its schedule was turned off by hand);
// the other entries deliberately omit `circuit` (a pre-circuit backend's shape),
// so the lenient sourcesStatusSchema default stays exercised.
const mockSourcesStatus = {
  sources: {
    // `scheduled_run` (8.00.00): what the API answers inside a workspace only, each plugin's newest scheduled run there
    // (integrations_handler._scheduled_runs). The mock reads no header, so it answers it always; the source card shows
    // it in the workspace's scope only (useSourceSchedule.ts).
    webscraper: {
      enabled: true, schedule: 'rate(30 minutes)', rule_name: 'voc-ingest-webscraper-schedule', exists: true,
      scheduled_run: {
        status: 'completed', started_at: minutesAgo(12), completed_at: minutesAgo(11), items_found: 6, errors: [],
      },
    },
    app_reviews_ios: {
      enabled: true, schedule: 'rate(1 hour)', rule_name: 'voc-ingest-app_reviews_ios-schedule', exists: true,
      scheduled_run: {
        status: 'completed', started_at: minutesAgo(35), completed_at: minutesAgo(34), items_found: 2,
        errors: ['Example App: 3 storefronts failed (HTTP 403 x3)', 'Example App Lite: fetch failed (ConnectionError)'],
      },
    },
    app_reviews_android: {
      enabled: false, schedule: 'rate(3 hours)', rule_name: 'voc-ingest-app_reviews_android-schedule', exists: true,
      circuit: {
        tripped: true,
        tripped_at: new Date(Date.now() - 42 * 60 * 1000).toISOString(),
        failure_count: 5,
        last_error: 'HTTPError: 429 Too Many Requests from the Play Store reviews endpoint',
      },
      scheduled_run: {
        status: 'error', started_at: minutesAgo(42), completed_at: minutesAgo(42), items_found: 0, errors: ['HTTPError'],
      },
    },
    // web_reviews' rule is created disabled (docs/web-reviews.md); github_issues polls on its schedule too.
    web_reviews: { enabled: false, schedule: 'rate(15 minutes)', rule_name: 'voc-ingest-web_reviews-schedule', exists: true },
    github_issues: {
      enabled: true, schedule: 'rate(30 minutes)', rule_name: 'voc-ingest-github_issues-schedule', exists: true,
      scheduled_run: { status: 'never_run' },
    },
    manual_import: { enabled: false, exists: false },
    // No schedule in their manifests, so no rule: Administration shows "Runs on upload" / "Runs on demand" and
    // enable/disable answer 400 (integrations_handler require_schedule).
    s3_import: { enabled: false, exists: false },
    synthetic_reviews: { enabled: false, exists: false },
  },
};
// The backend's default list: the deployment's enabled plugins plus manual_import (#256).
const DEFAULT_STATUS_SOURCES = [
  'app_reviews_android', 'app_reviews_ios', 'github_issues', 's3_import', 'synthetic_reviews', 'web_reviews', 'webscraper', 'manual_import',
];

// Per-source persisted last-run records (?run_status=<source> variant of
// GET /sources/status — the aggregates-table SOURCE_RUN# shape). Used by the
// Synthetic Data source card (#146) and GeneratorConfigModal polling.
const mockSourceRunStatuses = {
  synthetic_reviews: {
    source: 'synthetic_reviews',
    execution_id: 'mock-exec-1',
    status: 'completed',
    started_at: '2026-07-15T09:00:00Z',
    completed_at: '2026-07-15T09:01:30Z',
    items_found: 5,
    errors: [],
  },
  web_reviews: {
    source: 'web_reviews',
    execution_id: 'mock-exec-web-1',
    status: 'completed',
    started_at: '2026-10-14T09:00:00Z',
    completed_at: '2026-10-14T09:02:40Z',
    items_found: 40,
    errors: ['Yelp - Acme: blocked by DataDome'],
  },
};

// Every run of ONE app (Run now on a card: its `app_id`), newest first: what
// `?run_status=<source>&app_id=<app>` and `&execution_id=<run>` answer. Seeded so the
// review page cards show their last result on load (a blocked site among them), and how each
// was read (`reads`, plugins/web_reviews/ingestor: an Automatic page's steps, the learned method).
const mockSourceRuns = [
  {
    source: 'web_reviews', app_id: 'https://www.yelp.com/biz/acme-example', execution_id: 'run_web_reviews_20261014090000_0a0b0c0d',
    status: 'completed', started_at: '2026-10-14T09:00:00Z', completed_at: '2026-10-14T09:01:10Z', items_found: 0,
    errors: ['Yelp - Acme: no method read it (browser: blocked by DataDome; Bedrock web index: could not open the page; AgentCore web search: no review in the snippets)'],
    reads: [{
      target: 'Yelp - Acme', target_id: 'web02def', method: 'auto', method_used: null, reviews: 0, plan: 'cascade',
      known_method: null, learned_at: null, excerpt: false,
      steps: [
        { method: 'browser', outcome: 'blocked', vendor: 'DataDome', reviews: 0 },
        { method: 'bedrock_web_search', outcome: 'error', reviews: 0, detail: 'could not open the page' },
        { method: 'agentcore_web_search', outcome: 'no_reviews', reviews: 0 },
      ],
    }],
  },
  {
    source: 'web_reviews', app_id: 'https://www.g2.com/products/acme-example/reviews', execution_id: 'run_web_reviews_20261014085800_0e0f0a0b',
    status: 'completed', started_at: '2026-10-14T08:58:00Z', completed_at: '2026-10-14T08:59:10Z', items_found: 11, errors: [],
    reads: [{
      target: 'G2 - Acme', target_id: 'web04jkl', method: 'bedrock_web_search', method_used: 'bedrock_web_search', reviews: 11,
      plan: null, known_method: null, learned_at: null, excerpt: false,
      steps: [{ method: 'bedrock_web_search', outcome: 'readable', reviews: 11 }],
    }],
  },
  {
    source: 'web_reviews', app_id: 'https://www.trustpilot.com/review/acme.example', execution_id: 'run_web_reviews_20261014085500_0d0c0b0a',
    status: 'completed', started_at: '2026-10-14T08:55:00Z', completed_at: '2026-10-14T08:57:40Z', items_found: 40, errors: [],
    reads: [{
      target: 'Trustpilot - Acme', target_id: 'web01abc', method: 'auto', method_used: 'browser', reviews: 40, plan: 'known',
      known_method: 'browser', learned_at: '2026-10-01T09:00:00Z', excerpt: false,
      steps: [{ method: 'browser', outcome: 'readable', reviews: 40 }],
    }],
  },
];

/** The run `?run_status=` names: one by its id (with `app_id`, only that app's), an app's newest, or the source's latest. */
function mockSourceRunStatus(source, query) {
  const appId = query.get('app_id') || null;
  const executionId = query.get('execution_id') || null;
  const neverRun = { source, status: 'never_run' };
  if (executionId !== null) {
    // A run started with no app (the assistant's run_source) is kept as the source's latest only: look there too.
    const latest = mockSourceRunStatuses[source];
    const run = mockSourceRuns.find((r) => r.source === source && r.execution_id === executionId)
      ?? (latest?.execution_id === executionId ? latest : undefined);
    return run && (appId === null || run.app_id === appId) ? run : neverRun;
  }
  if (appId !== null) return mockSourceRuns.find((r) => r.source === source && r.app_id === appId) ?? neverRun;
  return mockSourceRunStatuses[source] ?? neverRun;
}

// Mock categories config
// Problem resolution state (issue #66) — mutable so the toggle round-trips.
const mockResolvedProblems = {};

// Per-surface AI model picker state (issue #96) — mutable so selects round-trip.
// Mirrors lambda/shared/model_config.py (source of truth, lockstep-tested there).
const mockModelSurfaces = {};
const mockAvailableModels = [
  { key: 'opus55', id: 'global.anthropic.claude-opus-5-5', label: 'Claude Opus 5.5', description: 'Deepest reasoning — default for prototypes and the agent conductor and reviewer' },
  { key: 'sonnet55', id: 'global.anthropic.claude-sonnet-5-5', label: 'Claude Sonnet 5.5', description: 'Newest Sonnet with a 1M-token context — default for the AI assistant, documents and utilities' },
  { key: 'sonnet5', id: 'global.anthropic.claude-sonnet-5', label: 'Claude Sonnet 5', description: 'Previous-generation Sonnet — strong analysis and generation' },
  { key: 'sonnet46', id: 'global.anthropic.claude-sonnet-4-6', label: 'Claude Sonnet 4.6', description: 'Previous-generation Sonnet (4.6) — strong quality, accepts temperature tuning' },
  { key: 'opus5', id: 'global.anthropic.claude-opus-5', label: 'Claude Opus 5', description: 'Previous-generation Opus — also the automatic fallback when Opus 5.5 declines a request' },
  { key: 'opus48', id: 'global.anthropic.claude-opus-4-8', label: 'Claude Opus 4.8', description: 'Previous-generation Opus (4.8) — the automatic fallback when Opus 5 declines a request' },
  { key: 'haiku55', id: 'global.anthropic.claude-haiku-5-5', label: 'Claude Haiku 5.5', description: 'Fastest and cheapest — default for high-volume enrichment and memory' },
  { key: 'haiku45', id: 'global.anthropic.claude-haiku-4-5-20251001-v1:0', label: 'Claude Haiku 4.5', description: 'Previous-generation Haiku — fast and cheap, accepts temperature tuning' },
];
// Tokens-per-minute quotas per model key (live values seen 2026-10; Opus 4.8 = 0
// on purpose: subscribed but no capacity). The run counter varies the mock latency.
const mockModelQuotaByKey = {
  opus55: 30_000_000, sonnet55: 6_000_000, sonnet5: 6_000_000, sonnet46: 4_000_000,
  opus5: 10_000_000, opus48: 0, haiku55: 10_000_000, haiku45: 8_000_000,
};
let mockModelTestRuns = 0;
// The persona-avatar image model (shared/image_model_status.py image_model_info).
const mockImageModel = {
  id: 'stability.stable-image-core-v1:1', label: 'Stable Image Core 1.0', region: 'us-west-2', avatars_enabled: true,
};
function mockModelQuota(model) {
  return {
    name: `Global cross-region model inference tokens per minute for Anthropic ${model.label}`,
    tokens_per_minute: mockModelQuotaByKey[model.key] ?? 0,
  };
}
// The model whose agreement the mock deploy "failed" to create (GET /settings/model/capacity row
// access not_subscribed; its test answers no_access).
const MOCK_NO_AGREEMENT_MODEL = 'global.anthropic.claude-haiku-4-5-20251001-v1:0';
// GetFoundationModelAvailability as shared/image_model_status.py maps it.
function mockModelAccess(modelId) {
  const missing = modelId === MOCK_NO_AGREEMENT_MODEL;
  return {
    status: missing ? 'not_subscribed' : 'available', agreement: missing ? 'NOT_AVAILABLE' : 'AVAILABLE',
    authorization: 'AUTHORIZED', entitlement: 'AVAILABLE', region_availability: 'AVAILABLE',
    checked_at: new Date().toISOString(),
  };
}
const mockSurfaceDefaults = {
  chat: 'global.anthropic.claude-sonnet-5-5',
  documents: 'global.anthropic.claude-sonnet-5-5',
  product_extract: 'global.anthropic.claude-sonnet-5-5',
  prototype: 'global.anthropic.claude-opus-5-5',
  enrichment: 'global.anthropic.claude-haiku-5-5',
  utility: 'global.anthropic.claude-sonnet-5-5',
  memory: 'global.anthropic.claude-haiku-5-5',
  agent_orchestrator: 'global.anthropic.claude-opus-5-5',
  agent_worker: 'global.anthropic.claude-sonnet-5-5',
  agent_reviewer: 'global.anthropic.claude-opus-5-5',
  agent_persona: 'global.anthropic.claude-sonnet-5-5',
  web_reviews_search: 'openai.gpt-5.6-luna',
};
// The web search surface's own allowlist (shared/model_config.py WEB_SEARCH_MODELS, lockstep-tested there): OpenAI
// GPT models on bedrock-mantle, picked by web_reviews_search alone. The mock deploys web_reviews, so it is offered.
const WEB_SEARCH_SURFACE = 'web_reviews_search';
const mockWebSearchModels = [
  { key: 'gpt56luna', id: 'openai.gpt-5.6-luna', label: 'OpenAI GPT-5.6 Luna', description: 'Lowest price per token of the family — the default for review pages read from the Bedrock web search index' },
  { key: 'gpt56terra', id: 'openai.gpt-5.6-terra', label: 'OpenAI GPT-5.6 Terra', description: "GPT-5.6 at about ten times Luna's price per token" },
  { key: 'gpt56sol', id: 'openai.gpt-5.6-sol', label: 'OpenAI GPT-5.6 Sol', description: 'The highest-priced GPT-5.6' },
  { key: 'gpt55', id: 'openai.gpt-5.5', label: 'OpenAI GPT-5.5', description: 'Previous-generation GPT' },
  { key: 'gpt54', id: 'openai.gpt-5.4', label: 'OpenAI GPT-5.4', description: 'Older-generation GPT' },
];
// The GPT model the mock account "has no capacity for" (its test answers no_capacity, HTTP 429).
const MOCK_NO_CAPACITY_WEB_SEARCH_MODEL = 'openai.gpt-5.4';
/** The models `surface` may pick (shared/model_config.py surface_allowlist): the Claude list, or the web search
 *  surface's GPT models. */
function mockSurfaceModels(surface) {
  return surface === WEB_SEARCH_SURFACE ? mockWebSearchModels : mockAvailableModels;
}
const MOCK_PROBES = ['basic', 'json', 'tools'];

// Categories config — real contract shape (id + subcategories, issue #181).
// The last entry is a deliberately sparse legacy row ({name, display_name,
// color} only — what old DynamoDB rows carry) so local dev permanently
// exercises the normalizeCategories() boundary.
const mockCategoriesConfig = {
  categories: [
    {
      id: 'cat_delivery', name: 'delivery', description: 'Shipping and delivery issues',
      product: 'Fulfilment',
      owners: [{ sub: 'sub-viewer-demo', username: 'viewer-demo', email: 'viewer@example.com' }],
      subcategories: [
        { id: 'sub_late_delivery', name: 'late_delivery', description: 'Late deliveries' },
        { id: 'sub_tracking', name: 'tracking', description: 'Tracking visibility' },
      ],
    },
    {
      id: 'cat_customer_support', name: 'customer_support', description: 'Support interactions',
      subcategories: [
        { id: 'sub_response_time', name: 'response_time', description: 'Slow responses' },
      ],
    },
    {
      id: 'cat_product_quality', name: 'product_quality', description: 'Quality concerns',
      subcategories: [],
    },
    { id: 'cat_pricing', name: 'pricing', description: 'Price-related feedback', product: 'Checkout', subcategories: [] },
    { id: 'cat_website', name: 'website', description: 'Website experience', subcategories: [] },
    // Configured, no reviews in the fixtures: a viewer restricted to it sees the
    // "allowed categories, nothing arrived" state (mock-scope.js).
    { id: 'cat_technical_support', name: 'technical_support', description: 'Technical support', product: 'Help centre', subcategories: [] },
    // Sparse legacy row: no id, no subcategories.
    { name: 'app', display_name: 'Mobile App', description: 'App experience', color: '#EC4899' },
  ],
  updated_at: new Date().toISOString(),
};

// Mock feedback forms — real wire shape (form_id, full FeedbackFormFields).
// form_3 is deliberately sparse (no theme/title/etc.), mirroring records
// persisted before those fields existed, so local dev exercises the
// normalizeFeedbackForms() boundary from issue #171.
// Kiro Light palette only (src/theme/printPalette.ts KIRO_LIGHT_HEX), like the
// real default theme — the old Tailwind blues/greens showed as off-palette
// swatches in the design audit (E2E F7).
const mockFormTheme = (primary) => ({ primary_color: primary, background_color: '#ffffff', text_color: '#19161d', border_radius: '8px' });
const mockFeedbackForms = [
  {
    form_id: 'form_1', name: 'Website Feedback', enabled: true,
    title: 'Share Your Website Feedback', description: 'Tell us about your experience on our site.',
    question: 'How was your experience?', placeholder: 'Tell us about your experience...',
    rating_enabled: true, rating_type: 'stars', rating_max: 5,
    submit_button_text: 'Submit Feedback', success_message: 'Thank you for your feedback!',
    theme: mockFormTheme('#8e48ff'), collect_email: false, collect_name: false, custom_fields: [],
    category: 'website', subcategory: '', created_at: new Date().toISOString(), updated_at: new Date().toISOString(),
    // Validates nothing: a standalone website survey. Must stay off every
    // Prioritization row.
    project_id: '', document_id: '',
  },
  {
    form_id: 'form_2', name: 'Post-Purchase Survey', enabled: true,
    title: 'How was your purchase?', description: 'Rate your recent purchase experience.',
    question: 'What could we do better?', placeholder: 'Share any additional feedback...',
    rating_enabled: true, rating_type: 'emoji', rating_max: 5,
    submit_button_text: 'Submit', success_message: 'Thanks for rating your experience!',
    theme: mockFormTheme('#7337d6'), collect_email: true, collect_name: false, custom_fields: [],
    category: 'delivery', subcategory: '', created_at: new Date().toISOString(), updated_at: new Date().toISOString(),
    // Linked to proj_1's PR/FAQ: its stats appear on that document's row in
    // Prioritization once the row is expanded.
    project_id: 'proj_1', document_id: 'prfaq_1',
  },
  // Sparse legacy record: only identity fields on the wire — no link fields at
  // all, exercising the "persisted before the link existed" path.
  { form_id: 'form_3', name: 'Support Feedback', enabled: false, created_at: new Date().toISOString() },
  // Partial theme: exercises the deep-merge branch (set color survives,
  // missing theme keys default) rather than the fully-missing-theme branch.
  {
    form_id: 'form_4', name: 'Checkout Survey', enabled: true,
    title: 'How was checkout?', theme: { primary_color: '#723acc' },
    created_at: new Date().toISOString(),
    // Deliberately keeps its healthy 4.6 average below: it is the only 4.x card
    // in the /feedback-forms grid, so repurposing it as the null-average case
    // would have cost that grid its "healthy ratings" appearance.
    project_id: '', document_id: '',
  },
  // A second form validating the SAME document as form_2, with a null average in
  // mockFormStats below: one expanded Prioritization row therefore exercises
  // both the several-forms-per-document case and the ratings-disabled rendering.
  {
    form_id: 'form_5', name: 'PR/FAQ Concept Test', enabled: true,
    title: 'Would you use this?', theme: mockFormTheme('#8e48ff'),
    rating_enabled: false,
    created_at: new Date().toISOString(),
    project_id: 'proj_1', document_id: 'prfaq_1',
  },
  // Forms v2 (7.55.00, mock-forms-seeds.js): a Live Polish form with test responses, an Off NPS form, and a v1 form
  // whose language is '' (the builder migrates it). Copied, so the routes' edits never touch the seed module.
  ...JSON.parse(JSON.stringify(FORMS_V2_SEEDS)),
];
const mockFormStats = {
  ...formsV2SeedStats(),
  form_1: { total_submissions: 234, avg_rating: 4.2, rating_count: 180 },
  form_2: { total_submissions: 567, avg_rating: 3.8, rating_count: 512 },
  form_3: { total_submissions: 89, avg_rating: null, rating_count: 0 },
  form_4: { total_submissions: 41, avg_rating: 4.6, rating_count: 38 },
  form_5: { total_submissions: 27, avg_rating: null, rating_count: 0 },
};

// Mock Cognito users (issue #177) — stateful so create/enable/disable/delete
// reflect in the UI during a dev session. Shape mirrors CognitoUser.
const mockUsers = [
  {
    username: 'admin-demo', email: 'admin@example.com', name: 'Ada Admin',
    given_name: 'Ada', family_name: 'Admin', status: 'CONFIRMED', enabled: true,
    // The bootstrapped first admin is also a platform admin (docs/multi-workspace.md).
    groups: ['admins', 'platform-admins'], created_at: new Date(Date.now() - 30 * 86400000).toISOString(),
    last_modified: new Date().toISOString(),
  },
  {
    username: 'viewer-demo', email: 'viewer@example.com', name: 'Vic Viewer',
    given_name: 'Vic', family_name: 'Viewer', status: 'CONFIRMED', enabled: true,
    groups: ['users'], created_at: new Date(Date.now() - 10 * 86400000).toISOString(),
    last_modified: new Date().toISOString(),
  },
  {
    // Not a member of any project — the invitable candidate for the sharing dialog.
    username: 'editor-demo', email: 'editor@example.com', name: 'Eddie Editor',
    given_name: 'Eddie', family_name: 'Editor', status: 'CONFIRMED', enabled: true,
    groups: ['users'], created_at: new Date(Date.now() - 5 * 86400000).toISOString(),
    last_modified: new Date().toISOString(),
  },
  {
    username: 'disabled-demo', email: 'disabled@example.com', name: 'Dee Disabled',
    given_name: 'Dee', family_name: 'Disabled', status: 'CONFIRMED', enabled: false,
    groups: ['users'], created_at: new Date(Date.now() - 60 * 86400000).toISOString(),
    last_modified: new Date().toISOString(),
  },
];

// PUT /users/{username}/platform-admin {platform_admin} (users_handler.put_user_platform_admin): platform admins
// only (403), a grant only to a member of `admins` (400), never a revoke of the last enabled platform admin (409,
// shared/user_admin_guard.py), and asking for what already holds changes nothing.
const PLATFORM_ADMINS = 'platform-admins';
function platformAdminChange(user, body) {
  const refuse = (status, error) => ({ status, payload: { success: false, error } });
  if (typeof body?.platform_admin !== 'boolean') return refuse(400, 'platform_admin must be true or false');
  const caller = mockUsers.find((u) => u.username === MOCK_CALLER.username);
  if (!caller?.enabled || !caller.groups.includes(PLATFORM_ADMINS)) return refuse(403, 'Platform admin access required');
  const grant = body.platform_admin;
  const answer = { success: true, username: user.username, platform_admin: grant };
  if (grant === user.groups.includes(PLATFORM_ADMINS)) return { status: 200, payload: { ...answer, message: 'Platform admin membership unchanged' } };
  if (grant && !user.groups.includes('admins')) {
    return refuse(400, 'Only an administrator can be a platform admin: make the user an administrator first');
  }
  const others = mockUsers.filter((u) => u !== user && u.enabled && u.groups.includes(PLATFORM_ADMINS));
  if (!grant && others.length === 0) {
    return refuse(409, 'This is the last enabled platform admin: make another administrator a platform admin first.');
  }
  user.groups = grant ? [...user.groups, PLATFORM_ADMINS] : user.groups.filter((g) => g !== PLATFORM_ADMINS);
  user.last_modified = new Date().toISOString();
  return { status: 200, payload: { ...answer, message: grant ? 'Platform admin granted' : 'Platform admin revoked' } };
}

// Apply a user-admin mutation (issue #177). Returns { status, payload };
// keeps the dispatch block small and the mutations in one auditable place.
// Error payloads use the `error` key, matching the real API's shape
// ({'success': False, 'error': ...} from lambda/shared/api.py).
function handleUserAction(method, user, action, body) {
  const touch = () => { user.last_modified = new Date().toISOString(); };
  if (method === 'PUT' && action === 'platform-admin') return platformAdminChange(user, body);
  if (method === 'PUT' && action === 'group') {
    const group = body?.group === 'admins' ? 'admins' : 'users';
    // Like users_handler: the role groups are replaced, other groups kept, and a demotion also revokes platform-admins.
    const kept = user.groups.filter((g) => g !== 'admins' && g !== 'users' && !(group === 'users' && g === 'platform-admins'));
    user.groups = [...kept, group];
    touch();
    return { status: 200, payload: { success: true, message: `Moved ${user.username} to ${group}` } };
  }
  if (method === 'POST' && action === 'reset-password') {
    return { status: 200, payload: { success: true, message: 'Password reset initiated' } };
  }
  if (method === 'PUT' && (action === 'enable' || action === 'disable')) {
    user.enabled = action === 'enable';
    touch();
    const confirmation = { enable: 'User enabled', disable: 'User disabled' };
    return { status: 200, payload: { success: true, message: confirmation[action] } };
  }
  if (method === 'PUT' && !action) {
    const given = typeof body?.given_name === 'string' ? body.given_name : user.given_name;
    const family = typeof body?.family_name === 'string' ? body.family_name : user.family_name;
    user.given_name = given;
    user.family_name = family;
    user.name = [given, family].filter(Boolean).join(' ') || user.username;
    touch();
    return { status: 200, payload: { success: true, message: 'User updated', given_name: given, family_name: family, name: user.name } };
  }
  if (method === 'DELETE' && !action) {
    mockUsers.splice(mockUsers.indexOf(user), 1);
    return { status: 200, payload: { success: true, message: 'User deleted' } };
  }
  return { status: 405, payload: { success: false, error: 'Method not allowed' } };
}

// Mock scrapers — real ScraperConfig shape (issue #169). scraper_2 is
// deliberately sparse (identity fields only), mirroring records persisted
// before newer fields existed, so local dev exercises the normalizeScrapers()
// boundary: base_url '' renders Not configured, frequency 0 renders
// 'Manual only' (never 'undefinedm').
// The write rules' `mode` (shared/config_write_guard.py), required on POST /scrapers and POST
// /integrations/{source}/apps since 8.00.00, and its 400 (the API's words).
const WRITE_MODES = ['create', 'update'];
const MODE_REQUIRED = "mode is required: 'create' or 'update'";

const mockScrapers = [
  {
    id: 'scraper_1', name: 'Product Reviews', enabled: true,
    base_url: 'https://example.com/reviews', urls: ['https://example.com/reviews?sort=recent'],
    frequency_minutes: 30, extraction_method: 'css',
    container_selector: '.review', text_selector: '.review-text',
    rating_selector: '.review-stars@data-rating', author_selector: '.review-author',
    date_selector: '.review-date',
    pagination: { enabled: true, param: 'page', max_pages: 3, start: 1 },
    last_run: new Date().toISOString(), items_found: 42,
  },
  // Sparse legacy record: identity fields only.
  { id: 'scraper_2', name: 'Forum Posts', enabled: false },
  // A Radar source: its reviews go to the Radar brand `globex` (mock-radar-brands.js), not our feedback.
  {
    id: 'scraper_3', name: 'Globex reviews', enabled: true, base_url: 'https://reviews.example.com/globex', urls: [],
    frequency_minutes: 1440, extraction_method: 'jsonld', container_selector: '', text_selector: '',
    pagination: { enabled: false, param: 'page', max_pages: 1, start: 1 }, radar_brand: 'globex',
  },
];
const mockScraperRuns = {
  scraper_1: {
    scraper_id: 'scraper_1', status: 'completed',
    started_at: new Date(Date.now() - 3600000).toISOString(),
    completed_at: new Date(Date.now() - 3590000).toISOString(),
    pages_scraped: 3, items_found: 42, errors: [],
  },
};

// ── A workspace's own data (mock-own-data.js: the switch's `ownData`) ──────
// Each store below is the deployment's, or, for a request naming a workspace while `ownData` is on, that
// workspace's own (empty until something is made there). Read through these, never the deployment's directly.
const feedbackOf = (req) => ownStore(req, 'feedback', () => []) ?? mockFeedback;
const scrapersOf = (req) => ownStore(req, 'scrapers', () => []) ?? mockScrapers;
const appConfigsOf = (req) => ownStore(req, 'appConfigs', () => ({ app_reviews_ios: [], app_reviews_android: [], web_reviews: [] }))
  ?? mockAppConfigs;
const resolvedProblemsOf = (req) => ownStore(req, 'resolvedProblems', () => ({})) ?? mockResolvedProblems;
/** The form widget's public routes, which name no workspace: they find a form in any workspace by its id. */
const PUBLIC_FORM_ROUTE = /^\/feedback-forms\/[^/]+\/(config|submit|events|iframe)$/;
function formsOf(req, pathname = '') {
  const own = ownStore(req, 'forms', () => []);
  if (own !== null) return own;
  return PUBLIC_FORM_ROUTE.test(pathname) ? [mockFeedbackForms, ...everyOwnStore('forms')].flat() : mockFeedbackForms;
}
/** A metric over the request's feedback: a workspace's own is always counted (it has no static totals). */
function metricOf(metric, searchParams, req, options) {
  const items = filterByDateBasis(feedbackOf(req), searchParams);
  return readsOwnData(req) ? countedMetric(metric, searchParams, items) : facetedMetric(metric, searchParams, items, options);
}

const handlers = {
  // Feedback Forms list
  // `?include=stats` adds every form's card stats (handler list_forms, E2E F11).
  // A v2 form is listed as the handler's item_to_form lists it (never its test token: mock-forms-v2.js listedForm).
  'GET /feedback-forms': (body, query, req) => {
    const own = formsOf(req);
    const forms = own.map(listedForm);
    if (!(query instanceof URLSearchParams) || query.get('include') !== 'stats') return { forms };
    const zero = { total_submissions: 0, avg_rating: null, rating_count: 0 };
    const stats = Object.fromEntries(own.map((form) => [form.form_id, listedStats(form, mockFormStats[form.form_id] ?? zero)]));
    return { success: true, forms, stats };
  },

  // Sources status. With ?run_status=<source> returns the persisted last-run
  // record for that source (backend _get_source_run_status shape) — used by
  // GeneratorConfigModal polling and SyntheticSourceCard (#146) — or, with
  // &app_id= / &execution_id=, one app's newest run / one run (the app cards).
  'GET /sources/status': (body, query) => {
    const source = query instanceof URLSearchParams ? query.get('run_status') : null;
    if (typeof source === 'string' && source !== '') return mockSourceRunStatus(source, query);
    if (query instanceof URLSearchParams && (query.get('app_id') || query.get('execution_id'))) {
      return { __status: 400, body: { success: false, error: "app_id and execution_id filter one source's runs: name it with run_status." } };
    }
    // ?sources=a,b (de-duplicated, order kept) or the backend's three defaults.
    const requested = query instanceof URLSearchParams ? query.get('sources') : null;
    const names = requested
      ? [...new Set(requested.split(',').map((s) => s.trim()).filter(Boolean))]
      : DEFAULT_STATUS_SOURCES;
    return {
      sources: Object.fromEntries(names.map((name) => [name, mockSourcesStatus.sources[name] ?? { enabled: false, exists: false }])),
    };
  },

  // User administration (issue #177) — stateful list; mutations live in the
  // parameterized /users/:username dispatch block.
  // `sub` is what category ownership and access grants are keyed by.
  // `platform_admin` mirrors users_handler._user_row: membership of the platform-admins group.
  'GET /users': () => ({ success: true, users: mockUsers.map((u) => ({
    ...u, sub: mockSub(u.username), platform_admin: u.groups.includes('platform-admins'),
  })) }),
  'POST /users': (body) => {
    if (!body || typeof body.username !== 'string' || body.username.trim() === '') {
      return { __status: 400, body: { success: false, error: 'username is required' } };
    }
    if (mockUsers.some(u => u.username === body.username)) {
      return { __status: 409, body: { success: false, error: 'User already exists' } };
    }
    const given = typeof body.given_name === 'string' ? body.given_name : '';
    const family = typeof body.family_name === 'string' ? body.family_name : '';
    const user = {
      username: body.username,
      email: typeof body.email === 'string' ? body.email : '',
      name: [given, family].filter(Boolean).join(' ') || body.username,
      given_name: given, family_name: family,
      status: 'FORCE_CHANGE_PASSWORD', enabled: true,
      groups: [body.group === 'admins' ? 'admins' : 'users'],
      created_at: new Date().toISOString(), last_modified: new Date().toISOString(),
    };
    mockUsers.push(user);
    return { success: true, user };
  },

  // Settings - Categories
  // GET/PUT /settings/categories are stateful — see handleCategoryRoutes.

  // Settings - Per-surface AI model picker (issue #96)
  'GET /settings/model': () => ({
    available_models: mockAvailableModels,
    web_search_models: mockWebSearchModels,
    surfaces: Object.entries(mockSurfaceDefaults).map(([key, defaultId]) => ({
      key,
      default_id: defaultId,
      // The model tuned for the surface (the page's "Recommended"); the mock deploys no pin, so it is default_id too.
      built_in_default: defaultId,
      selected: mockModelSurfaces[key] ?? null,
      allowlist: key === WEB_SEARCH_SURFACE ? 'web_search' : 'claude',
      // shared/model_config.py keeps_own_default: the product extract and the web search surface keep their own default.
      own_default: key === WEB_SEARCH_SURFACE || key === 'product_extract',
    })),
    model_id: null,
    // The model pinned at deploy (SETTINGS#model_default, 7.01.00): none, as a deployment without -c defaultModelId.
    deployment_default: null,
    image_model: mockImageModel,
  }),
  'PUT /settings/model': (body) => {
    const surface = body?.surface;
    const modelId = body?.model_id ?? null;
    if (!surface || !(surface in mockSurfaceDefaults)) {
      return { __status: 400, body: { success: false, error: 'surface must be a known picker surface' } };
    }
    if (modelId !== null && !mockSurfaceModels(surface).some((m) => m.id === modelId)) {
      return { __status: 400, body: { success: false, error: "model_id must be null or one of the surface's models" } };
    }
    if (modelId === null) {
      delete mockModelSurfaces[surface];
    } else {
      mockModelSurfaces[surface] = modelId;
    }
    return { success: true, surface, model_id: modelId };
  },
  // Check again (settings_handler.py start_model_check): the dev mock starts nothing and says it did.
  'POST /settings/model/check': () => ({ status: 'started' }),
  // Model test + capacity (shared/model_capacity.py). Opus 4.8 is the deliberate
  // zero-quota model so local dev always shows the "No capacity — wait" state.
  'POST /settings/model/test': (body) => {
    // 7.65.00: `probe` (basic | json | tools); the image and web search models take the basic test only.
    const probe = body?.probe ?? 'basic';
    const basicOnly = body?.model_id === mockImageModel.id || mockWebSearchModels.some((m) => m.id === body?.model_id);
    if (!MOCK_PROBES.includes(probe) || (probe !== 'basic' && basicOnly)) {
      return { __status: 400, body: { success: false, message: 'probe must be basic, json or tools (basic only for this model)' } };
    }
    if (body?.model_id === mockImageModel.id) {
      // shared/image_model_status.py probe_image_model: one image call, no token quota.
      mockModelTestRuns += 1;
      return {
        model_id: mockImageModel.id, invoked_id: mockImageModel.id, status: 'available', ok: true,
        latency_ms: 2400 + (mockModelTestRuns % 5) * 200, message: 'The model answered.', quota: null,
        checked_at: new Date().toISOString(),
      };
    }
    const webSearchModel = mockWebSearchModels.find((m) => m.id === body?.model_id);
    if (webSearchModel) {
      // shared/web_search_model_probe.py: one tiny Responses request on bedrock-mantle, no tool, no quota.
      mockModelTestRuns += 1;
      const noCapacity = webSearchModel.id === MOCK_NO_CAPACITY_WEB_SEARCH_MODEL;
      return {
        model_id: webSearchModel.id, invoked_id: webSearchModel.id, status: noCapacity ? 'no_capacity' : 'available',
        ok: !noCapacity, latency_ms: noCapacity ? null : 900 + (mockModelTestRuns % 5) * 120,
        message: noCapacity
          ? 'The token quota for this model is 0 in this account; nothing to do but wait. (HTTP 429)'
          : 'The model answered.',
        quota: null, checked_at: new Date().toISOString(),
      };
    }
    const model = mockAvailableModels.find((m) => m.id === body?.model_id);
    if (!model) {
      return { __status: 400, body: { success: false, message: 'model_id must be one of the allowlisted models' } };
    }
    const quota = mockModelQuota(model);
    mockModelTestRuns += 1;
    if (model.id === MOCK_NO_AGREEMENT_MODEL) {
      return {
        model_id: model.id, invoked_id: model.id, status: 'no_access', ok: false, probe, latency_ms: null,
        message: 'This account has no access to the model (model access, use case or agreement). (AccessDeniedException)',
        quota, checked_at: new Date().toISOString(),
      };
    }
    const noCapacity = quota.tokens_per_minute === 0;
    return {
      model_id: model.id,
      invoked_id: model.id,
      status: noCapacity ? 'no_capacity' : 'available',
      ok: !noCapacity,
      probe,
      latency_ms: noCapacity ? null : 300 + (mockModelTestRuns % 7) * 90,
      message: noCapacity
        ? 'The token quota for this model is 0 in this account; nothing to do but wait. (ThrottlingException)'
        : 'The model answered.',
      quota,
      checked_at: new Date().toISOString(),
    };
  },
  'GET /settings/model/capacity': () => ({
    // Each row's agreement access (shared/model_agreements.py); MOCK_NO_AGREEMENT_MODEL has none.
    models: mockAvailableModels.map((m) => ({
      model_id: m.id, label: m.label, quota: mockModelQuota(m), access: mockModelAccess(m.id),
    })),
    image: {
      ...mockImageModel,
      access: mockModelAccess(mockImageModel.id),
      quota: { name: 'On-demand model inference requests per minute for Stability.ai Stable Image Core', value: 90, unit: 'requests_per_minute' },
      quota_state: 'fresh',
    },
  }),

  'GET /settings/resolved-problems': (_body, _query, req) => ({ resolved: resolvedProblemsOf(req) }),
  'PUT /settings/resolved-problems': (body, _query, req) => {
    const resolved = resolvedProblemsOf(req);
    if (!body || typeof body.key !== 'string' || body.key.trim() === '' || typeof body.resolved !== 'boolean') {
      // Mirror the real handler's 400 contract so local dev doesn't mask
      // client bugs behind a 200.
      return { __status: 400, body: { success: false, message: 'key and resolved are required' } };
    }
    if (body.resolved) {
      resolved[body.key] = { resolved_at: new Date().toISOString() };
    } else {
      delete resolved[body.key];
    }
    return { success: true, key: body.key, resolved: body.resolved };
  },

  // Scrapers
  'GET /scrapers': (_body, _query, req) => ({ scrapers: scrapersOf(req) }),
  // Stateful save by id (scrapers_handler.save_scraper: `{scraper, mode}` body, id 1-64 [A-Za-z0-9_-],
  // stored as sent); the Scrapers page and the assistant's create/update cards read it back. `mode` is required
  // since 8.00.00 (shared/config_write_guard.py `write_mode`: a 400 naming it, before the body is read further).
  // In a workspace (X-Workspace-Id) `radar_brand` names a key of its own Radar brand list only (7.339.00).
  'POST /scrapers': (body, _searchParams, req) => {
    if (!WRITE_MODES.includes(body?.mode)) return { __status: 400, body: { success: false, error: MODE_REQUIRED } };
    const scraper = body && typeof body.scraper === 'object' && body.scraper && !Array.isArray(body.scraper) ? body.scraper : null;
    if (!scraper) return { __status: 400, body: { success: false, error: 'No scraper config provided' } };
    if (typeof scraper.id !== 'string' || !/^[A-Za-z0-9_-]{1,64}$/.test(scraper.id)) {
      return { __status: 400, body: { success: false, error: 'id must be 1-64 letters, digits, "_" or "-"' } };
    }
    const radarError = radarBrandRefusal(scraper.radar_brand, req);
    if (radarError) return { __status: 400, body: { success: false, error: radarError } };
    const scrapers = scrapersOf(req);
    const index = scrapers.findIndex((s) => s.id === scraper.id);
    // The write rules (shared/config_write_guard.py); the mock does not compute etags, so base_etag is not checked.
    if (body.mode === 'create' && index >= 0) {
      return { __status: 409, body: { success: false, error: `A scraper with id "${scraper.id}" already exists; nothing was saved. A create never overwrites.` } };
    }
    if (body.mode === 'update' && index < 0) {
      return { __status: 404, body: { success: false, error: `A scraper with id "${scraper.id}" does not exist; nothing was saved.` } };
    }
    if (index >= 0) scrapers[index] = scraper;
    else scrapers.push(scraper);
    noteSourceScope('webscraper', scraper.id, req);
    return { success: true, scraper };
  },

  'GET /feedback': (_body, searchParams, req) => {
    const { items, error } = filterFeedbackRequest(feedbackOf(req), searchParams);
    if (error) return badDims(error);
    // offset/limit paging like metrics_handler.list_feedback, newest import first as its walk of
    // gsi1-by-date reads it (days newest first, each day's `processed_at#id` descending); a stable
    // sort, so reviews imported in the same instant keep their stored order.
    const limit = Math.min(Math.max(Number(searchParams.get('limit')) || 50, 1), 100);
    const offset = Math.max(Number(searchParams.get('offset')) || 0, 0);
    const newestFirst = [...items].sort((a, b) => String(b.processed_at ?? '').localeCompare(String(a.processed_at ?? '')));
    const page = newestFirst.slice(offset, offset + limit);
    return { count: page.length, total: items.length, offset, limit, is_partial_window: false, items: page };
  },
  'GET /feedback/problems': (_body, searchParams, req) => {
    // The tree shapes its own category / subcategory (`uncategorized`, `general`).
    const { items, error } = filterFeedbackRequest(feedbackOf(req), withoutParams(searchParams, ['category', 'subcategory']));
    return error ? badDims(error) : problemTree(items, searchParams);
  },
  'GET /feedback/urgent': (_body, searchParams, req) => {
    const { items: candidates, error } = filterFeedbackRequest(feedbackOf(req), searchParams);
    if (error) return badDims(error);
    // Newest first, cursor-paged like metrics_handler.get_urgent_feedback.
    const urgent = candidates.filter(f => f.urgency === 'high')
      .sort((a, b) => String(b.processed_at).localeCompare(String(a.processed_at)));
    const page = cursorPage(urgent, searchParams, { fallbackLimit: 50, totalOnLaterPages: false });
    return page.error ? badDims(page.error) : page;
  },
  'GET /feedback/entities': (_body, searchParams, req) => {
    const { items, error } = filterFeedbackRequest(feedbackOf(req), searchParams);
    if (error) return badDims(error);
    const countBy = (getKey) => items.reduce((acc, item) => {
      const key = getKey(item);
      if (key) acc[key] = (acc[key] || 0) + 1;
      return acc;
    }, {});
    return {
      period_days: Number(searchParams?.get('days')) || 7,
      feedback_count: items.length,
      entities: {
        keywords: {},
        categories: countBy(i => i.category),
        issues: countBy(i => i.problem_summary),
        // The ARCHETYPE, matching `shared/feedback.py::persona_bucket`: both of the
        // real route's branches bucket by `persona_type`, and an item with none
        // counts as `unknown` rather than being dropped, so the persona map sums to
        // `feedback_count`.
        //
        // 🔑 THIS COPY IS DELIBERATELY NOT PINNED, and may be edited freely. The
        // Python side declares the field, the empty value and the archetype enum once
        // in `shared/feedback.py` and forbids either Lambda from spelling them inline,
        // because a drift there is a WRONG NUMBER served to a caller. A Node dev stub
        // serves no production traffic, so a drift here costs a confusing afternoon —
        // not a wrong answer — and it cannot import from `lambda/shared/`. The trade
        // is that this file has to be followed by hand when the axis moves, which is
        // what happened to it: it bucketed on `persona_name` for one round, so local
        // dev was written against a value space production had stopped producing.
        //
        // The one thing it does NOT reproduce is the enum closure — an out-of-contract
        // `persona_type` gets its own bucket here and would be counted as `unknown` by
        // the real route. Every fixture above uses a declared archetype, so the two
        // agree in practice; if a fixture ever needs an out-of-contract value, add the
        // membership test rather than leaving the stub disagreeing.
        personas: countBy(i => i.persona_type || 'unknown'),
        sources: countBy(i => i.source_platform),
      },
      // channels, top-50 tags, {dimension: {value: n}} (the KVD contract additions).
      ...entityExtras(items),
    };
  },
  'GET /metrics/summary': (_body, searchParams, req) => metricOf('summary', searchParams, req) ?? ({
    period_days: 7,
    // (a pending review counts in the day's total, not in a category: 8.00.00)
    total_feedback: MOCK_TOTAL_FEEDBACK + MOCK_PENDING_FEEDBACK.length,
    avg_sentiment: 0.12,
    urgent_count: MOCK_URGENT_COUNT,
    daily_totals: Array.from({ length: 7 }, (_, i) => ({
      date: new Date(Date.now() - i * 86400000).toISOString().split('T')[0],
      count: Math.floor(Math.random() * 200) + 100,
    })).reverse(),
    daily_sentiment: Array.from({ length: 7 }, (_, i) => ({
      date: new Date(Date.now() - i * 86400000).toISOString().split('T')[0],
      avg_sentiment: (Math.random() - 0.3) * 0.5,
      count: Math.floor(Math.random() * 200) + 100,
    })).reverse(),
  }),
  'GET /metrics/sentiment': (_body, searchParams, req) => {
    const faceted = metricOf('sentiment', searchParams, req, { keepSingleCategory: true });
    if (faceted) return faceted;
    const category = searchParams?.get('category');
    // `?category=` scopes the breakdown (metrics_handler: item path after the
    // caller's category filter); an unknown / hidden category answers zeros.
    const breakdown = category
      ? (MOCK_CATEGORY_SENTIMENT[category] ?? { positive: 0, neutral: 0, negative: 0, mixed: 0 })
      : { positive: 523, neutral: 387, negative: 298, mixed: 39 };
    const total = Object.values(breakdown).reduce((sum, n) => sum + n, 0);
    const percentages = Object.fromEntries(Object.entries(breakdown)
      .map(([k, v]) => [k, Math.round((v / Math.max(total, 1)) * 1000) / 10]));
    return { period_days: Number(searchParams?.get('days')) || 7, total, is_partial: false, breakdown, percentages };
  },
  'GET /metrics/categories': (_body, searchParams, req) => metricOf('categories', searchParams, req) ?? ({
    period_days: 7,
    categories: {
      delivery: 312,
      customer_support: 245,
      product_quality: 198,
      pricing: 156,
      website: 134,
      app: 89,
      billing: 26,
      returns: 46,
      // Every review outside the configured categories (the real route's "Other"
      // row, shared/other_category.py); the rows still sum to the summary's 1,247.
      other: 41,
    },
  }),
  'GET /metrics/sources': (_body, searchParams, req) => metricOf('sources', searchParams, req) ?? ({
    period_days: 7,
    sources: sourceCountsWithPending(),
  }),
  // GitHub Issues per release / label (lambda/shared/github_metrics.py). One row is
  // deliberately sparse (no sentiment, no lists) so the Zod normalizer in
  // api/githubMetricsSchema.ts stays exercised in dev.
  'GET /metrics/github': (_body, searchParams) => {
    const repo = searchParams?.get('repo') || ''
    const all = !repo
    return {
      period_days: 7,
      is_partial: false,
      total: all ? 64 : 9,
      repos: ['kirodotdev/Kiro', 'kirodotdev/KiroCrew'],
      versions: [
        { version: '0.4.1', count: 18, weight: 41, avg_sentiment: -0.21, negative: 9, issues: 11, comments: 7,
          top_complaints: [{ name: 'performance', count: 5 }], top_errors: [{ name: 'typeerror: cannot read properties of undefined (reading <str>)', count: 4 }] },
        { version: '0.4.2', count: 25, weight: 60, avg_sentiment: -0.34, negative: 14, issues: 13, comments: 12,
          top_complaints: [{ name: 'reliability', count: 8 }, { name: 'performance', count: 3 }],
          top_errors: [{ name: 'error: econnreset while streaming chat response', count: 6 }] },
        { version: '0.5.0', count: all ? 12 : 9, weight: 15, negative: 3, issues: 8, comments: 4 },
      ],
      unversioned: { count: 9, weight: 12, avg_sentiment: 0.05, negative: 2 },
      labels: [
        { label: 'bug', count: 38, weight: 92, avg_sentiment: -0.41, negative: 22, open: 27 },
        { label: 'area: chat', count: 21, weight: 50, avg_sentiment: -0.3, negative: 11, open: 15 },
        { label: 'feature-request', count: 12, weight: 31, avg_sentiment: 0.22, negative: 1, open: 10 },
        { label: 'regression' },
      ],
      latest_version: '0.5.0',
      previous_version: '0.4.2',
      new_in_latest: {
        errors: [{ name: 'panic: spec runner exited with code <n>', count: 3 }],
        categories: [],
        components: [{ name: 'spec runner', count: 4 }],
      },
    }
  },
  'GET /projects': (_body, params, req) => (params?.has('ids') ? mockProjectDetailBatch(params.get('ids'), req) : {
    // Derived from the detail fixtures — one source of truth, so list and
    // detail can't drift when someone edits a project. Filtered and decorated
    // like the real API: only projects the caller can view, with the computed
    // sharing fields (legacy fixtures pass through bare — see mockProjectSharing).
    projects: Object.values(mockProjectDetails)
      .filter((detail) => projectAccess(detail.project.project_id).can_view && projectVisible(detail.project.project_id, req))
      .map((detail) => decorateProject(detail.project)),
  }),
  'POST /projects': (body, _query, req) => {
    const name = typeof body?.name === 'string' ? body.name.trim() : '';
    if (!name) return { __status: 400, body: { success: false, error: 'name is required' } };
    const visibility = body.visibility === undefined ? 'private' : body.visibility;
    if (!MOCK_VISIBILITIES.has(visibility)) {
      return { __status: 400, body: { success: false, error: "visibility must be 'public' or 'private'" } };
    }
    // The real shape (shared/ids.py): a UTC second stamp and 8 random hex, so two
    // creates in the same instant get different ids here too.
    const id = `proj_${new Date().toISOString().replace(/\D/g, '').slice(0, 14)}_${randomBytes(4).toString('hex')}`;
    const now = new Date().toISOString();
    mockProjectDetails[id] = {
      project: {
        project_id: id, name, description: typeof body.description === 'string' ? body.description : '',
        status: 'active', created_at: now, updated_at: now, persona_count: 0, document_count: 0,
        ...(body.filters ? { filters: body.filters } : {}),
      },
      personas: [],
      documents: [],
    };
    mockProjectSharing[id] = {
      owner_sub: MOCK_CALLER.sub, owner_username: MOCK_CALLER.username, owner_email: MOCK_CALLER.email,
      visibility, members: {},
    };
    noteProjectHome(id, req);
    return { success: true, project: decorateProject(mockProjectDetails[id].project) };
  },
  // Prioritization (rows / caller's ballots / team aggregates) — stateful, see
  // the "Prioritization + voting sessions" block below for the fixtures.
  'GET /projects/prioritization': (_body, _query, req) => prioritizationRead(req),
  'PATCH /projects/prioritization': (body) => patchCallerBallots(body),
  'POST /projects/prioritization/rows': (body, _query, req) => ensureDefaultRows(body, req),
  'POST /projects/prioritization/rows/compose': (body) => composeRow(body),

  // Brand settings (settings_handler.py) — stateful so Settings round-trips. This is the deployment's brand, the
  // request without X-Workspace-Id: one that names a workspace is that workspace's (mock-workspace-settings.js).
  // PUT is admin-only on the real API (#242); the mock caller is always admin-demo, so it never 403s here.
  // `form_theme` is the form brand (the forms builder's "Your brand"): a PUT of only it sets only it, a full brand
  // PUT keeps it unless it names one.
  'GET /settings/brand': () => ({ ...mockBrandSettings }),
  'PUT /settings/brand': (body) => {
    const named = brandFormTheme(body);
    if (named?.error) return { __status: 400, body: { success: false, error: named.error } };
    if (named !== undefined) mockBrandSettings.form_theme = named.theme;
    if (named !== undefined && Object.keys(body).length === 1) {
      return { success: true, message: 'Brand settings saved', settings: { form_theme: named.theme } };
    }
    const strings = (value) => (Array.isArray(value) ? value.filter((v) => typeof v === 'string') : []);
    mockBrandSettings.brand_name = typeof body?.brand_name === 'string' ? body.brand_name : '';
    mockBrandSettings.brand_handles = strings(body?.brand_handles);
    mockBrandSettings.hashtags = strings(body?.hashtags);
    mockBrandSettings.urls_to_track = strings(body?.urls_to_track);
    return { success: true, message: 'Brand settings saved', settings: { ...mockBrandSettings } };
  },

  // Voting sessions — facilitator create (Cognito on the real API).
  'POST /voting-sessions': (body) => createVotingSession(body),
  // The row's open vote (`?row_id=`), so a reloaded Prioritization page finds it.
  'GET /voting-sessions': (body, query) => findOpenVotingSession(query),
};

// ── Brand settings ─────────────────────────────────────────────────────────
const mockBrandSettings = {
  brand_name: 'Acme Outfitters',
  brand_handles: ['@acmeoutfitters', '@acme_help'],
  hashtags: ['#acmeoutfitters'],
  urls_to_track: ['https://example.com/reviews'],
  form_theme: null,
};

// ── App-review configs (integrations_handler.py, APP_CONFIG_PLUGINS) ──────
// Values are strings on the wire (the configs live as JSON in a secret and the
// frontend types them Record<string, string>). One app per platform plus one
// disabled Android app, so the Scrapers app cards show both states.
const APP_CONFIG_PLUGINS = new Set(['app_reviews_ios', 'app_reviews_android', 'web_reviews']);
const mockAppConfigs = {
  app_reviews_ios: [
    { id: 'ios01abc', app_name: 'Acme Shop', app_id: '123456789', sort_by: 'most_recent', max_reviews_per_run: '500', frequency_minutes: '60', enabled: 'true' },
  ],
  app_reviews_android: [
    { id: 'and01abc', app_name: 'Acme Shop', package_name: 'com.example.acmeshop', sort_by: 'most_recent', max_reviews_per_run: '500', frequency_minutes: '180', enabled: 'true' },
    { id: 'and02def', app_name: 'Acme Rewards', package_name: 'com.example.acmerewards', sort_by: 'newest', max_reviews_per_run: '200', frequency_minutes: '0', enabled: 'false' },
  ],
  // web_reviews targets (lambda/shared/web_review_targets.py: url, max_pages, max_reviews, frequency, enabled,
  // and the source label the route minted on create, `source_id`).
  web_reviews: [
    { id: 'web01abc', app_name: 'Trustpilot - Acme', url: 'https://www.trustpilot.com/review/acme.example', max_pages: '10', max_reviews: '0', frequency_minutes: '0', enabled: 'true', source_id: 'web_trustpilot_trustpilot_acme' },
    { id: 'web02def', app_name: 'Yelp - Acme', url: 'https://www.yelp.com/biz/acme-example', max_pages: '0', max_reviews: '200', frequency_minutes: '1440', enabled: 'true', source_id: 'web_yelp_yelp_acme' },
    // A Radar source (docs/radar.md): `radar_brand` names a brand of the Radar brand list (mock-radar-brands.js).
    { id: 'web03ghi', app_name: 'Trustpilot - Globex', url: 'https://www.trustpilot.com/review/globex.example', max_pages: '5', max_reviews: '0', frequency_minutes: '0', enabled: 'true', source_id: 'web_trustpilot_trustpilot_globex', radar_brand: 'globex' },
    // A page read from Amazon Bedrock's web search index alone (`method`; absent = auto, Automatic).
    { id: 'web04jkl', app_name: 'G2 - Acme', url: 'https://www.g2.com/products/acme-example/reviews', max_reviews: '50', frequency_minutes: '0', enabled: 'true', source_id: 'web_g2_g2_acme', method: 'bedrock_web_search' },
  ],
};

/**
 * web_review_targets.web_review_source_id for the mock (no hash: mock names stay short):
 * `web_<site>_<app_name>`, the site being the host without www./m., its TLD and a second-level label.
 */
function mockWebSourceId(url, appName) {
  let host = '';
  try { host = new URL(url).hostname.toLowerCase().replace(/\.$/, '').replace(/^(www|m)\./, ''); } catch { host = ''; }
  let labels = host.split('.');
  if (labels.length > 1) labels = labels.slice(0, -1);
  if (labels.length >= 2 && ['co', 'com', 'org', 'net', 'ac', 'gov', 'edu'].includes(labels.at(-1))) labels = labels.slice(0, -1);
  const name = String(appName).toLowerCase().replace(/[^a-z0-9]+/g, '_').replace(/^_+|_+$/g, '') || 'reviews';
  return `web_${labels.at(-1)}_${name}`.replace(/[^a-z0-9_-]/g, '_').slice(0, 48);
}

/** A stored string bound as a number; `fallback` when omitted (NaN for garbage). */
const storedNumber = (value, fallback) => (value === undefined || value === '' ? fallback : Number(value));
const inRange = (n, min, max) => Number.isInteger(n) && n >= min && n <= max;

/** How a review page is read: Automatic (the default), the managed browser only, or Amazon Bedrock's web index only. */
const WEB_REVIEW_METHODS = new Set(['auto', 'browser', 'bedrock_web_search']);

/** web_review_targets.validated_target, the checks the SPA can trip: https only, 0-100 pages, 0-5000 reviews, the method. */
function webTargetError(app) {
  if (typeof app.url !== 'string' || !app.url.startsWith('https://')) return 'Only https URLs are allowed';
  if (!inRange(storedNumber(app.max_pages, 10), 0, 100)) return 'max_pages must be between 0 and 100';
  const reviews = storedNumber(app.max_reviews, 0);
  if (!Number.isInteger(reviews)) return 'max_reviews must be a whole number';
  if (!inRange(reviews, 0, 5000)) return 'max_reviews must be between 0 and 5000';
  if (app.method !== undefined && !WEB_REVIEW_METHODS.has(app.method)) return 'method must be one of auto, browser, bedrock_web_search';
  return null;
}

// ── Prioritization + voting sessions (projects_handler.py, ballots_handler.py)
// Rows are keyed by ROW id; a project's default row id is derived
// (`row_<project>_default`). Ballots: the caller's own (`callerBallots`) plus
// anonymous/other reviewers (`otherBallots`), both feeding the team aggregate.
// The scored axes are the stored scoring setup's ACTIVE ones (mock-prioritization-axes.js).
const SCORABLE_DOC_TYPES = new Set(['prd', 'prfaq']);
const defaultRowId = (projectId) => `row_${projectId}_default`;
const mockPrioritizationRows = {
  row_proj_1_default: {
    row_id: 'row_proj_1_default', project_id: 'proj_1', document_ids: ['prfaq_1'],
    prototype_id: '', is_default: true, created_at: daysAgo(6),
  },
};
const callerBallots = {}; // rowId -> partial ballot
// Two teammates already scored proj_1's row, so the team columns have data
// (and the row is frozen, as a balloted row is on the real API).
const otherBallots = {
  row_proj_1_default: [
    // `reach` / `effort` are stored too, so a RICE setup (Scoring setup → template) has team data.
    { impact: 5, time_to_market: 3, confidence: 4, strategic_fit: 4, reach: 4, effort: 2, notes: 'Top churn driver in Q1.' },
    { impact: 4, time_to_market: 2, confidence: 3, strategic_fit: 5, reach: 5, effort: 3, notes: '' },
  ],
};

const isVote = (b) => activeAxisIds().some((axis) => typeof b?.[axis] === 'number');
const isFullyScored = (b) => activeAxisIds().every((axis) => typeof b?.[axis] === 'number');
const round2 = (n) => Math.round(n * 100) / 100;

function rowBallots(rowId) {
  const own = callerBallots[rowId];
  return [...(otherBallots[rowId] ?? []), ...(own ? [own] : [])];
}

function rowPayload(row) {
  const ack = row.lineage_ack ? { document_ids: row.lineage_ack.document_ids, acknowledged_at: row.lineage_ack.acknowledged_at } : null;
  return { ...row, is_frozen: rowBallots(row.row_id).some(isVote), lineage_ack: ack };
}

function aggregateFor(rowId) {
  const votes = rowBallots(rowId).filter(isVote);
  if (votes.length === 0) return null;
  const means = Object.fromEntries(activeAxisIds().map((axis) => {
    const scored = votes.filter((v) => typeof v[axis] === 'number').map((v) => v[axis]);
    return [axis, scored.length ? round2(scored.reduce((a, b) => a + b, 0) / scored.length) : 0];
  }));
  // THE CONTRACT: the row's composite is the mean of its FULLY-scored ballots' composites
  // (null when there are none — the client then composites the means itself).
  const comparable = votes.filter(isFullyScored).map(ballotComposite);
  return {
    ...means,
    reviewer_count: votes.length,
    score_spread: comparable.length > 1 ? round2(Math.max(...comparable) - Math.min(...comparable)) : 0,
    composite: comparable.length ? round2(comparable.reduce((a, b) => a + b, 0) / comparable.length) : null,
  };
}

function prioritizationRead(req) {
  // A row is its project's: the request's place sees the rows of its own projects only (rowInPlace).
  const shown = Object.values(mockPrioritizationRows).filter((row) => rowInPlace(row, req));
  const ids = new Set(shown.map((row) => row.row_id));
  const rows = Object.fromEntries(shown.map((row) => [row.row_id, rowPayload(row)]));
  const scores = Object.fromEntries(Object.entries(callerBallots).filter(([rowId]) => ids.has(rowId)).map(([rowId, b]) => [rowId, {
    row_id: rowId,
    ...Object.fromEntries(activeAxisIds().map((axis) => [axis, b[axis] ?? 0])),
    notes: b.notes ?? '',
  }]));
  const aggregates = Object.fromEntries([...ids]
    .map((rowId) => [rowId, aggregateFor(rowId)])
    .filter(([, agg]) => agg !== null));
  // `board_admin`: the board's own gate (projects_handler.py is_board_admin), the mock caller's admin flag.
  return { rows, scores, aggregates, ...axesPayload(), board_admin: MOCK_CALLER.isAdmin };
}

/** Validate one ballot's axes/notes like ballots_handler: ints 0..5, notes ≤ 2000. */
/** A ballot entry's own non-axis fields (everything else must be an ACTIVE axis id). */
const BALLOT_RECORD_FIELDS = new Set(['row_id', 'notes', 'display_name', 'ballot_id']);

function readBallotFields(entry) {
  const out = {};
  const stray = unknownAxisField(entry, BALLOT_RECORD_FIELDS);
  if (stray) return { error: `${stray} is not an active scoring metric` };
  for (const axis of activeAxisIds()) {
    if (entry?.[axis] === undefined || entry[axis] === null) continue;
    const v = entry[axis];
    if (typeof v !== 'number' || !Number.isFinite(v) || v < 0 || v > 5) return { error: `${axis} must be a number from 0 to 5` };
    // Like the API's `_sets_axis`: 0 is "unscored" (sliders run 1 … 5), so a save
    // carrying it leaves the stored axis unchanged rather than wiping it.
    if (v < 1) continue;
    out[axis] = v;
  }
  if (entry?.notes !== undefined) {
    if (typeof entry.notes !== 'string' || entry.notes.length > 2000) return { error: 'notes must be a string of at most 2000 characters' };
    out.notes = entry.notes;
  }
  return { fields: out };
}

function patchCallerBallots(body) {
  const scores = body?.scores;
  if (!scores || typeof scores !== 'object' || Array.isArray(scores)) {
    return { __status: 400, body: { success: false, error: 'scores must be an object keyed by row id' } };
  }
  let updated = 0;
  for (const [rowId, entry] of Object.entries(scores)) {
    if (!mockPrioritizationRows[rowId]) {
      return { __status: 404, body: { success: false, error: `Row ${rowId} not found` } };
    }
    const parsed = readBallotFields(entry);
    if (parsed.error) return { __status: 400, body: { success: false, error: parsed.error } };
    if (Object.keys(parsed.fields).length === 0) continue; // legal no-op, not counted
    callerBallots[rowId] = { ...(callerBallots[rowId] ?? {}), ...parsed.fields };
    updated += 1;
  }
  return { success: true, updated_count: updated };
}

/** Latest PRD and latest PR/FAQ of a project — `_default_row_composition`. */
function scorableDocuments(projectId) {
  return (mockProjectDetails[projectId]?.documents ?? []).filter((d) => SCORABLE_DOC_TYPES.has(d.document_type));
}

function ensureDefaultRow(body, req) {
  const projectId = body?.project_id;
  if (typeof projectId !== 'string' || projectId === '' || projectId.includes('#')) {
    return { __status: 400, body: { success: false, error: 'project_id is required' } };
  }
  if (!mockProjectDetails[projectId] || !projectVisible(projectId, req)) {
    return { __status: 404, body: { success: false, error: `Project ${projectId} not found` } };
  }
  const rowId = defaultRowId(projectId);
  if (mockPrioritizationRows[rowId]) {
    return { success: true, created: false, row: rowPayload(mockPrioritizationRows[rowId]) };
  }
  const newest = {};
  for (const doc of scorableDocuments(projectId)) {
    const incumbent = newest[doc.document_type];
    if (!incumbent || String(doc.created_at) > String(incumbent.created_at)) newest[doc.document_type] = doc;
  }
  const documentIds = Object.values(newest).map((d) => d.document_id);
  if (documentIds.length === 0) {
    return { __status: 400, body: { success: false, error: 'This project has no PRD or PR/FAQ to score, so it has no prioritization row' } };
  }
  return storeNewRow({ rowId, projectId, documentIds, isDefault: true });
}

/** Mirrors MAX_ROW_ENSURE_BATCH in lambda/shared/prioritization_row_batch.py. */
const MAX_ROW_ENSURE_BATCH = 25;

/** Mirrors MAX_ROW_DOCUMENT_IDS in lambda/api/projects_handler.py (a row's own composition bound). */
const MAX_ROW_DOCUMENT_IDS = 25;

const rowBatchRefusal = (error) => ({ __status: 400, body: { success: false, error } });

/**
 * `POST /projects/prioritization/rows`, both shapes: `{project_id}` answers one row,
 * `{project_ids: [...]}` answers `{success, rows: [{project_id, created, row}],
 * errors: [{project_id, status, error}]}` — one entry per distinct id, as the API does.
 */
function ensureDefaultRows(body, req) {
  if (!body || !('project_ids' in body)) return ensureDefaultRow(body, req);
  const ids = body.project_ids;
  if ('project_id' in body) return rowBatchRefusal('Send either project_id or project_ids, not both');
  if (!Array.isArray(ids) || ids.length === 0) return rowBatchRefusal('project_ids must be a non-empty list');
  if (ids.length > MAX_ROW_ENSURE_BATCH) {
    return rowBatchRefusal(`project_ids must name at most ${MAX_ROW_ENSURE_BATCH} projects`);
  }
  if (ids.some((id) => typeof id !== 'string' || id.trim() === '' || id.includes('#'))) {
    return rowBatchRefusal('project_ids is required');
  }
  const rows = [];
  const errors = [];
  for (const projectId of new Set(ids.map((id) => id.trim()))) {
    const answer = ensureDefaultRow({ project_id: projectId }, req);
    if (answer.__status) errors.push({ project_id: projectId, status: answer.__status, error: answer.body.error });
    else rows.push({ project_id: projectId, created: answer.created === true, row: answer.row });
  }
  return { success: true, rows, errors };
}

/** Store a freshly composed prioritization row and answer as the create routes do. */
function storeNewRow({ rowId, projectId, documentIds, isDefault }) {
  const row = { row_id: rowId, project_id: projectId, document_ids: documentIds, prototype_id: '', is_default: isDefault, created_at: new Date().toISOString() };
  mockPrioritizationRows[rowId] = row;
  return { success: true, created: true, row: rowPayload(row) };
}

/** Validate a {project_id, document_ids} composition against the project's scorable docs. */
function readComposition(body) {
  const projectId = body?.project_id;
  const ids = body?.document_ids;
  if (typeof projectId !== 'string' || !mockProjectDetails[projectId]) {
    return { status: 404, error: 'Project not found' };
  }
  if (!Array.isArray(ids) || ids.length === 0 || ids.some((id) => typeof id !== 'string')) {
    return { status: 400, error: 'document_ids must be a non-empty list of document ids' };
  }
  const scorable = new Set(scorableDocuments(projectId).map((d) => d.document_id));
  if (ids.some((id) => !scorable.has(id))) {
    return { status: 404, error: 'A document id is not a scorable document of this project' };
  }
  return { projectId, documentIds: [...new Set(ids)] };
}

function composeRow(body) {
  const parsed = readComposition(body);
  if (parsed.error) return { __status: parsed.status, body: { success: false, error: parsed.error } };
  const projectRows = Object.values(mockPrioritizationRows).filter((r) => r.project_id === parsed.projectId);
  if (projectRows.length >= 10) {
    return { __status: 409, body: { success: false, error: 'This project already has the maximum number of rows' } };
  }
  return storeNewRow({ rowId: nextMockId('row'), projectId: parsed.projectId, documentIds: parsed.documentIds, isDefault: false });
}

function recomposeRow(rowId, body) {
  const row = mockPrioritizationRows[rowId];
  const parsed = readComposition(body);
  if (parsed.error) return { status: parsed.status, payload: { success: false, error: parsed.error } };
  if (!row || row.project_id !== parsed.projectId || rowPayload(row).is_frozen) {
    return { status: 409, payload: { success: false, error: 'This row has ballots or no longer exists; reload to see the current rows' } };
  }
  row.document_ids = parsed.documentIds;
  return { status: 200, payload: { success: true, created: false, row: rowPayload(row) } };
}

/**
 * `PUT /projects/prioritization/rows/{id}/lineage-ack` (#399, shared/row_lineage_ack.py):
 * `{project_id, acknowledged, document_ids}`. A mark needs the row's own document set
 * (409 otherwise) and is stored sorted; frozen rows may be marked.
 *
 * Checked in the handler's order: the project first (404 for one that does not exist),
 * then the body (400), then the row (404).
 */
function setRowLineageAck(rowId, body) {
  const refuse = (status, error) => ({ status, payload: { success: false, error } });
  if (typeof body?.project_id !== 'string' || !mockProjectDetails[body.project_id]) {
    return refuse(404, 'Project not found');
  }
  if (typeof body.acknowledged !== 'boolean') return refuse(400, 'acknowledged must be true or false');
  const raw = body.document_ids;
  if (!Array.isArray(raw) || raw.length === 0 || raw.length > MAX_ROW_DOCUMENT_IDS
      || raw.some((id) => typeof id !== 'string' || id.trim() === '')) {
    return refuse(400, 'document_ids must be a non-empty list of document id strings');
  }
  const ids = raw.map((id) => id.trim());
  if (new Set(ids).size !== ids.length) return refuse(400, 'document_ids must name distinct documents');
  const row = mockPrioritizationRows[rowId];
  if (!row || row.project_id !== body.project_id) return refuse(404, 'Prioritization row not found');
  if (body.acknowledged) {
    const held = new Set(row.document_ids);
    if (held.size !== ids.length || ids.some((id) => !held.has(id))) {
      return refuse(409, "This row's documents changed since the page was loaded; reload the page and try again");
    }
    row.lineage_ack = { document_ids: [...ids].sort(), acknowledged_at: new Date().toISOString() };
  } else {
    delete row.lineage_ack;
  }
  return { status: 200, payload: { success: true, row: rowPayload(row) } };
}

function deleteRow(rowId) {
  if (!mockPrioritizationRows[rowId]) {
    return { status: 404, payload: { success: false, error: 'Row not found' } };
  }
  const ballotsDeleted = rowBallots(rowId).length;
  delete mockPrioritizationRows[rowId];
  delete callerBallots[rowId];
  delete otherBallots[rowId];
  // Its room votes end with it, as on the real API (shared/voting_session_close.py).
  for (const session of Object.values(mockVotingSessions)) {
    if (session.row_id === rowId && session.status === 'open') {
      session.status = 'closed';
      session.closed_at = new Date().toISOString();
    }
  }
  return { status: 200, payload: { success: true, ballots_deleted: ballotsDeleted } };
}

// Voting sessions. 'demo' is an open room on proj_1's row (the URL the crawl
// and validation tracks open at /vote/demo); 'closed-demo' is a closed one so
// the ballot page's "this session is closed" state is reachable locally.
const DEFAULT_BALLOT_CAP = 40;
const MAX_BALLOT_CAP = 200;
const mockVotingSessions = {
  demo: {
    session_id: 'demo', row_id: 'row_proj_1_default', row_title: 'Proactive Delivery Updates',
    status: 'open', ballot_cap: DEFAULT_BALLOT_CAP, ballot_count: 0, ballot_ids: [],
    created_at: daysAgo(0), expires_at: new Date(Date.now() + 8 * 3600000).toISOString(), closed_at: '',
  },
  'closed-demo': {
    session_id: 'closed-demo', row_id: 'row_proj_1_default', row_title: 'Proactive Delivery Updates',
    status: 'closed', ballot_cap: DEFAULT_BALLOT_CAP, ballot_count: 12, ballot_ids: [],
    created_at: daysAgo(2), expires_at: daysAgo(1), closed_at: daysAgo(2),
  },
};
const anonymousBallots = {}; // ballot_id -> { sessionId, ballot }

function sessionState(session) {
  if (session.status !== 'open') return 'closed';
  return new Date(session.expires_at).getTime() <= Date.now() ? 'expired' : 'open';
}

function sessionPayload(session) {
  const { ballot_ids: _ids, ...rest } = session;
  return { ...rest, state: sessionState(session) };
}

function openSessionOfRow(rowId) {
  return Object.values(mockVotingSessions)
    .filter((session) => session.row_id === rowId && sessionState(session) === 'open')
    .sort((a, b) => b.created_at.localeCompare(a.created_at))[0] ?? null;
}

function findOpenVotingSession(query) {
  const rowId = query instanceof URLSearchParams ? query.get('row_id') : null;
  if (!rowId || rowId.includes('#')) return { __status: 400, body: { success: false, error: 'row_id is required' } };
  if (!mockPrioritizationRows[rowId]) return { __status: 404, body: { success: false, error: 'Row not found' } };
  const session = openSessionOfRow(rowId);
  return { success: true, session: session ? sessionPayload(session) : null };
}

function createVotingSession(body) {
  const rowId = body?.row_id;
  if (typeof rowId !== 'string' || !mockPrioritizationRows[rowId]) {
    return { __status: 404, body: { success: false, error: 'Row not found' } };
  }
  // One open vote per row, like the real handler: a second open returns it.
  const running = openSessionOfRow(rowId);
  if (running) return { success: true, session: sessionPayload(running), existing: true };
  const minutes = 240;
  const cap = Number.isInteger(body?.ballot_cap) ? Math.min(Math.max(body.ballot_cap, 1), MAX_BALLOT_CAP) : DEFAULT_BALLOT_CAP;
  const sessionId = nextMockId('vs');
  const session = {
    session_id: sessionId, row_id: rowId,
    row_title: typeof body?.row_title === 'string' ? body.row_title.slice(0, 200) : '',
    status: 'open', ballot_cap: cap, ballot_count: 0, ballot_ids: [],
    created_at: new Date().toISOString(),
    expires_at: new Date(Date.now() + minutes * 60000).toISOString(), closed_at: '',
  };
  mockVotingSessions[sessionId] = session;
  return { success: true, session: sessionPayload(session) };
}

const BALLOT_REFUSAL_STATUS = { not_found: 404, closed: 409, expired: 409, cap_reached: 429, invalid: 400, gone: 410 };
// A session whose row was deleted: the ballot routes refuse it as `gone` (410).
const sessionRowGone = (session) => !mockPrioritizationRows[session.row_id];
const ballotRefusal = (reason, error) => ({
  status: BALLOT_REFUSAL_STATUS[reason],
  payload: { success: false, reason, error },
});

function submitAnonymousBallot(session, body) {
  if (!session) return ballotRefusal('not_found', 'This voting session does not exist');
  const state = sessionState(session);
  if (state !== 'open') return ballotRefusal(state, `This voting session is ${state}`);
  if (sessionRowGone(session)) return ballotRefusal('gone', 'The proposal this vote was about has been deleted');
  const parsed = readBallotFields(body);
  if (parsed.error) return ballotRefusal('invalid', parsed.error);
  if (!isVote(parsed.fields)) return ballotRefusal('invalid', 'Score at least one axis');
  const displayName = typeof body?.display_name === 'string' ? body.display_name.trim().slice(0, 60) : '';
  const ballot = { ...parsed.fields, ...(displayName ? { display_name: displayName } : {}) };
  // A device correcting its own vote on THIS session: overwrite, no cap slot.
  const priorId = typeof body?.ballot_id === 'string' ? body.ballot_id : '';
  const prior = anonymousBallots[priorId];
  const rowList = otherBallots[session.row_id] ?? (otherBallots[session.row_id] = []);
  if (prior && prior.sessionId === session.session_id) {
    rowList[rowList.indexOf(prior.ballot)] = ballot;
    prior.ballot = ballot;
    return { status: 200, payload: { success: true, ballot_id: priorId, corrected: true, row_title: session.row_title } };
  }
  if (session.ballot_count >= session.ballot_cap) {
    return ballotRefusal('cap_reached', 'This voting session has reached its ballot limit');
  }
  const ballotId = nextMockId('ballot');
  anonymousBallots[ballotId] = { sessionId: session.session_id, ballot };
  rowList.push(ballot);
  session.ballot_count += 1;
  return { status: 200, payload: { success: true, ballot_id: ballotId, corrected: false, row_title: session.row_title } };
}

/** Parameterized prioritization-row, voting-session and app-config routes.
 * Returns true when it handled (or is handling) the request. */
// Routes that live in their own modules. Each handler claims ONLY the routes it
// owns (returns false otherwise) and gets the shared fixtures it needs passed
// in, so the modules never import from this file (it has no exports).
function handleDomainModules(req, res, url) {
  const send = (status, payload) => sendJson(res, status, payload);
  // The request's own stores (mock-own-data.js): a workspace's own feedback, scrapers, app connectors and forms.
  const shared = {
    collectJson, nextMockId, mockFeedback: feedbackOf(req), mockSourcesStatus, mockSourceRunStatuses, mockSourceRuns,
    mockScrapers: scrapersOf(req), mockScraperRuns, mockCategoriesConfig, mockAppConfigs: appConfigsOf(req),
    mockFeedbackForms: formsOf(req, url.pathname), mockFormStats, mockProjectDetails, mockProductJobs,
    importRuns: importRunsOf(req),
    attributeFilterOf, sourceProfiles, dimensionsConfig, startOwnerAssistJob, startProjectAssistJob,
    mockProjectSharing, mockCaller: MOCK_CALLER, mockUsers, mockSub,
    // (7.104.00: the Product tab's sources, extract and proposals, mock-product-sources.js)
    mockProductDocs, getProductContext, startMockProjectJob,
    // (7.104.00: a persona review of a project without personas asks the company library's, mock-document-review.js)
    companyLibraryPersonas,
    // (8.00.00: the counters' rebuild shares the reprocess jobs' one-at-a-time lock, mock-aggregates-rebuild.js)
    mockReprocessJobs,
  };
  // (the Documents Library first: `/projects/library…` and its upload target `/mock-upload/library/…` are its own,
  // never a project's id or a product doc's upload)
  return handleLibraryRoutes(req, res, url, send, shared)
    || handlePrioritizationConfigRoutes(req, res, url, send, shared)
    || handleDimensionRoutes(req, res, url, send, shared)
    || handleDataQualityRoutes(req, res, url, send, shared)
    || handleFeedbackCatalogueRoutes(req, res, url, send)
    || handleScopeRoutes(req, res, url, send, shared)
    || handleAssistJobRoutes(req, res, url, send)
    || handleImportHistoryRoutes(req, res, url, send)
    || handleWebReviewMethodRoutes(req, res, url, send)
    || handleSourceRoutes(req, res, url, send, shared)
    || handleFormRoutes(req, res, url, send, shared)
    || handleDocumentReviewRoutes(req, res, url, send, shared)
    // (8.00.00: a document's lineage, docs/project-workspace.md → Lineage)
    || handleDocumentLineageRoutes(req, res, url, send, shared)
    || handleCompanyPersonaRoutes(req, res, url, send, shared)
    // (7.69.00: voice sessions and `/projects/voice/usage`, before the persona routes and any project-id route)
    || handleVoiceRoutes(req, res, url, send, shared)
    // (7.104.00: the Product tab's links, answers, extract and proposals, before any project-id route)
    || handleProductSourceRoutes(req, res, url, send, shared)
    || handlePersonaRoutes(req, res, url, send, shared)
    || handleFocusGroupRoutes(req, res, url, send, shared)
    || handleValidationRoutes(req, res, url, send, shared)
    || handleProjectActionRoutes(req, res, url, send, shared)
    || handleOnboardingRoutes(req, res, url, send, shared)
    || handleDecisionEmailRoutes(req, res, url, send, shared)
    || handleAppFeedbackRoutes(req, res, url, send, shared)
    || handleAdoptionRoutes(req, res, url, send, shared)
    // (8.00.00: the reprocess comparison and the counters' rebuild, before the categories' reprocess routes)
    || handleAggregatesRebuildRoutes(req, res, url, send, shared)
    || handleAppearanceRoutes(req, res, url, send, shared)
    || handleBriefingRoutes(req, res, url, send, shared)
    || handleAlertRoutes(req, res, url, send, shared)
    || handleEmailInboxRoutes(req, res, url, send, shared)
    || handlePlanRoutes(req, res, url, send, shared)
    || handleEngineeringCurationRoutes(req, res, url, send, shared)
    || handleEngineeringSkillRoutes(req, res, url, send, shared)
    // (8.00.00, G251: a connection's own benchmark cases, before the connections' and the runs' routes)
    || handleEngineeringBenchCaseRoutes(req, res, url, send, shared)
    // (7.52.00: the Registry, the quality gates and the templates' sources; the knowledge, tenets and docs — before
    // the runs' routes too, which would read `registry`, `gates`, `knowledge` … as a run id)
    || handleEngineeringRegistryRoutes(req, res, url, send, shared)
    || handleEngineeringKnowledgeRoutes(req, res, url, send, shared)
    // (7.52.00 C2: the assertions' vocabulary)
    || handleFlowSetupRoutes(req, res, url, send)
    // (before the runs' routes, which would read `setup` and `readiness` as a run id)
    || handleEngineeringSetupRoutes(req, res, url, send, shared)
    // (7.53.00: the run requests, before the runs' routes too)
    || handleEngineeringRunRequestRoutes(req, res, url, send, shared)
    || handleEngineeringRunRoutes(req, res, url, send, shared)
    || handleDecisionRoutes(req, res, url, send, shared)
    || handleRadarRoutes(req, res, url, send, shared)
    || handleParticipantsRoutes(req, res, url, send, shared)
    || handleFeatureRequestRoutes(req, res, url, send, shared)
    || handleWorkspaceRoutes(req, res, url, send, shared)
    || handleWorkspaceSettingsRoutes(req, res, url, send, shared)
    || handleWorkspaceExportRoutes(req, res, url, send, shared)
    || handleWorkspaceDeleteRoutes(req, res, url, send, shared);
}

function handleParameterizedExtras(req, res, url) {
  const send = (status, payload) => sendJson(res, status, payload);
  return handleRowRoutes(req, res, url, send)
    || handleVotingSessionRoutes(req, res, url, send)
    || handleAppConfigRoutes(req, res, url, send)
    || handleCategoryRoutes(req, res, url, send)
    || handleMemoryContextRoutes(req, res, url, send)
    || handleAgentsWorkflowsRoutes(req, res, url, send)
    // (3h-S9: a mint inside a workspace checks its pin there, so it reads the projects, the caller and the users)
    || handleConnectRoutes(req, res, url, send, collectJson, { mockProjectDetails, mockCaller: MOCK_CALLER, mockUsers })
    || handleOAuthRoutes(req, res, url, send, collectJson);
}

// ── Categories: config (with product/owners), access grants, reprocess jobs,
//    per-review category changes. Stateful for the life of the process. ──────
//
// The mock caller is an admin, so GET /feedback/access answers "all" unless the
// scope is narrowed (MOCK_RESTRICT_CATEGORIES / PUT /__mock/scope: mock-scope.js).
// A restricted caller's filters hide the rest; changes outside it answer 404.
const mockCategoryAccess = new Map(); // username → {categories: ['*'] | [names], updated_at}; absent = all
const mockReprocessJobs = [];         // newest last
const MOCK_REPROCESS_TOTAL = 120;     // reviews the fake job "scans"
const MOCK_REPROCESS_STEP = 30;       // advanced per poll
// The real per-job ceiling is 50 000 scanned reviews (MAX_REPROCESS_ITEMS in
// shared/reprocess_jobs.py). Start the mock with MOCK_REPROCESS_CEILING=60 to
// see a job end 'partial' with stopped_at_ceiling, and resume it ({resume: <job_id>}).
const MOCK_REPROCESS_CEILING = Number(process.env.MOCK_REPROCESS_CEILING) || 50000;

const callerAdmits = scopeAdmits;
const configuredCategory = (name) => mockCategoriesConfig.categories.find((c) => c.name === name);

function validateCategoriesConfig(categories) {
  if (!Array.isArray(categories) || categories.length > 50) return 'At most 50 categories';
  const names = new Set();
  for (const c of categories) {
    if (!c || typeof c.name !== 'string' || c.name === '' || c.name.length > 64) return 'Invalid category name';
    if (names.has(c.name)) return `Duplicate category name: ${c.name}`;
    names.add(c.name);
    if (c.product !== undefined && (typeof c.product !== 'string' || c.product.length > 120)) return 'Invalid product';
    if (c.owners !== undefined && (!Array.isArray(c.owners) || c.owners.length > 20)) return 'At most 20 owners';
  }
  return null;
}

/** One poll advances a live job: queued → running → … → completed. */
function advanceReprocessJob(job) {
  if (job.status === 'queued') job.status = 'running';
  else if (job.status === 'running') {
    job.scanned = Math.min(MOCK_REPROCESS_TOTAL, MOCK_REPROCESS_CEILING, job.scanned + MOCK_REPROCESS_STEP);
    job.updated = Math.round(job.scanned * 0.4);
    job.skipped_manual = job.include_manual ? 0 : 1;
    job.unchanged = job.scanned - job.updated - job.skipped_manual;
    if (job.mode === 'raw') {
      job.raw_fallback = Math.round(job.scanned * 0.25);
      job.raw_fallback_sources = job.raw_fallback > 0 ? ['csv_upload'] : [];
    }
    job.config = { config_version: 3, categories_sha16: '0a1b2c3d4e5f6a7b', model_id: 'global.anthropic.claude-haiku-5-5', prompt_version: '2.0.0' };
    const remaining = MOCK_REPROCESS_TOTAL - (job.resume_offset ?? 0);
    if (job.scanned >= remaining || job.scanned >= MOCK_REPROCESS_CEILING) {
      job.stopped_at_ceiling = job.scanned < remaining;
      job.status = job.stopped_at_ceiling ? 'partial' : 'completed';
      job.resumable = job.stopped_at_ceiling;
      job.finished_at = new Date().toISOString();
    }
  }
  job.updated_at = new Date().toISOString();
  return job;
}

const ISO_DAY = /^\d{4}-\d{2}-\d{2}$/;
const sliceList = (value) => (Array.isArray(value) && value.length <= 50 && value.every((v) => typeof v === 'string') ? value : null);

/** The slice of a new job (shared/reprocess_slices.py): days XOR a date range, ≤ 50 sources / categories. */
function reprocessSlice(body) {
  const ranged = body.date_from !== undefined || body.date_to !== undefined;
  if (ranged && body.days !== undefined) return [null, 'days and date_from/date_to are mutually exclusive'];
  const sources = body.sources === undefined ? [] : sliceList(body.sources);
  const categories = body.categories === undefined ? [] : sliceList(body.categories);
  if (sources === null || categories === null) return [null, 'sources and categories must be lists of at most 50 strings'];
  const basis = body.date_basis ?? 'processed';
  if (!['processed', 'review'].includes(basis)) return [null, 'date_basis must be one of: processed, review'];
  if (ranged) {
    const days = [body.date_from, body.date_to].filter((d) => d !== undefined);
    if (days.some((d) => typeof d !== 'string' || !ISO_DAY.test(d))) return [null, 'dates must be YYYY-MM-DD'];
    if (days.length === 2 && body.date_from > body.date_to) return [null, 'date_from must not be after date_to'];
  } else if (!Number.isInteger(body.days) || body.days < 0 || body.days > 9999) {
    return [null, 'days must be an integer (0 = all time)'];
  }
  const slice = { days: ranged ? 0 : body.days, date_basis: basis };
  if (sources.length > 0) slice.sources = sources;
  if (categories.length > 0) slice.categories = categories;
  if (body.date_from !== undefined) slice.date_from = body.date_from;
  if (body.date_to !== undefined) slice.date_to = body.date_to;
  return [slice, null];
}

function newReprocessJob(fields) {
  const now = new Date().toISOString();
  return {
    job_id: `rp_${Math.random().toString(16).slice(2, 14).padEnd(12, '0')}`,
    status: 'queued', scanned: 0, updated: 0, unchanged: 0, skipped_manual: 0, failed: 0,
    raw_fallback: 0, raw_fallback_sources: [], stopped_at_ceiling: false, resumable: false, config: null,
    started_by: MOCK_CALLER.username, created_at: now, updated_at: now, ...fields,
  };
}

/** Like the route (`ReprocessSlice.pinned_at`): a resumed `days` window becomes the dates it covered when its
 * job started, so the resumed job reads the same days. */
function pinnedWindow({ days, date_from, date_to, created_at }) {
  if (!(days > 0)) return { days, date_from, date_to };
  const started = new Date(created_at ?? Date.now());
  const first = new Date(started.getTime() - (days - 1) * 86_400_000);
  const day = (d) => d.toISOString().slice(0, 10);
  return { days: 0, date_from: day(first), date_to: day(started) };
}

/** A resumer that ends cancelled or failed hands its partial job back, resumable again (reprocess_jobs.py). */
function handBack(job) {
  const parent = mockReprocessJobs.find((j) => j.job_id === job.resumed_from);
  if (parent && parent.resumed_by === job.job_id) {
    parent.resumable = true;
    delete parent.resumed_by;
  }
}

const REPROCESS_ACTIVE = [409, { success: false, error: 'A reprocess job is already queued or running' }];
const reprocessActive = () => mockReprocessJobs.some((j) => j.status === 'queued' || j.status === 'running');

/** `{resume: <job_id>}`: a new job continuing a partial one (same mode and slice), once at a time. Checked in the
 * route's order (settings_handler `_resume_reprocess`): the body, the job, its state, then another active job. */
function resumeReprocessJob(body) {
  if (Object.keys(body).length !== 1) {
    return [400, { success: false, error: 'resume takes no other fields: the resumed job keeps its mode and slice' }];
  }
  if (typeof body.resume !== 'string' || !/^rp_[0-9a-f]{12}$/.test(body.resume)) {
    return [400, { success: false, error: 'resume must be a reprocess job id' }];
  }
  const previous = mockReprocessJobs.find((j) => j.job_id === body.resume);
  if (!previous) return [404, { success: false, error: 'Reprocess job not found' }];
  if (previous.status !== 'partial' || !previous.resumable) {
    return [409, { success: false, error: 'Only a partial job that has not been resumed yet can be resumed' }];
  }
  if (reprocessActive()) return REPROCESS_ACTIVE;
  previous.resumable = false;
  const { mode, days, include_manual, date_basis, sources, categories, date_from, date_to } = previous;
  const job = newReprocessJob({
    mode, include_manual, date_basis, sources, categories, ...pinnedWindow({ days, date_from, date_to, created_at: previous.created_at }),
    resumed_from: previous.job_id, resume_offset: (previous.resume_offset ?? 0) + previous.scanned,
  });
  previous.resumed_by = job.job_id;
  mockReprocessJobs.push(job);
  return [202, { job }];
}

function startReprocessJob(body) {
  if (body && typeof body === 'object' && 'resume' in body) return resumeReprocessJob(body);
  const mode = body?.mode;
  if (!['processed', 'raw', 'dimensions'].includes(mode)) {
    return [400, { success: false, error: 'mode must be one of: processed, raw, dimensions' }];
  }
  const [slice, error] = reprocessSlice(body);
  if (error !== null) return [400, { success: false, error }];
  if (reprocessActive()) return REPROCESS_ACTIVE;
  const job = newReprocessJob({ mode, include_manual: body.include_manual === true, ...slice });
  mockReprocessJobs.push(job);
  return [202, { job }];
}

function handleReprocessRoutes(req, url, body) {
  const match = url.pathname.match(/^\/settings\/categories\/reprocess(?:\/([^/]+)(\/cancel)?)?$/);
  if (!match) return null;
  const [, jobId, cancel] = match;
  if (!jobId && req.method === 'POST') return startReprocessJob(body);
  if (!jobId && req.method === 'GET') {
    // (8.00.00) beside the job, the sources its slice may name (the mock keeps one set of sources)
    const sources = erasableSources({ mockFeedback });
    const latest = mockReprocessJobs.at(-1);
    if (!latest) return [200, { job: null, sources }];
    const view = advanceReprocessJob(latest);
    // Like the route: a cancelled or failed resumer names the partial job it handed back.
    const parent = mockReprocessJobs.find((j) => j.job_id === view.resumed_from);
    const handedBack = ['cancelled', 'failed'].includes(view.status) && parent?.resumable === true;
    return [200, { job: handedBack ? { ...view, resumable_job_id: parent.job_id } : view, sources }];
  }
  const job = mockReprocessJobs.find((j) => j.job_id === jobId);
  if (!job) return [404, { success: false, error: 'Job not found' }];
  if (cancel && req.method === 'POST') {
    if (job.status === 'queued' || job.status === 'running') {
      job.status = 'cancelled';
      job.finished_at = job.updated_at = new Date().toISOString();
      handBack(job);
    }
    return [200, { job }];
  }
  return [405, { success: false, error: 'Method not allowed' }];
}

function changeFeedbackCategory(id, body) {
  const item = mockFeedback.find((f) => f.feedback_id === id);
  if (!item || !callerAdmits(item.category)) return [404, { success: false, error: 'Not found' }];
  const target = typeof body?.category === 'string' ? configuredCategory(body.category) : undefined;
  if (!target || !callerAdmits(target.name)) return [400, { success: false, error: 'Unknown category' }];
  const subcategory = typeof body.subcategory === 'string' && body.subcategory !== '' ? body.subcategory : undefined;
  if (subcategory && !(target.subcategories || []).some((s) => s.name === subcategory)) {
    return [400, { success: false, error: 'Unknown subcategory' }];
  }
  // No `by_sub`: the real API stores it but never returns it (shared/category_override.py).
  item.category_override = {
    previous_category: item.category, previous_subcategory: item.subcategory,
    by_username: MOCK_CALLER.username, at: new Date().toISOString(),
  };
  item.category = target.name;
  if (subcategory) item.subcategory = subcategory; else delete item.subcategory;
  item.category_source = 'manual';
  stampManualEdit(item, REASON_CATEGORY_EDIT);
  const { feedback_id, category, category_source, category_override } = item;
  return [200, { success: true, feedback: { feedback_id, category, subcategory: item.subcategory, category_source, category_override } }];
}

/**
 * Whose row a category-access route acts on: the deployment's (no X-Workspace-Id: `mockCategoryAccess`, by username),
 * or, inside a workspace (7.456.00), that workspace's own: its admins only (403), one of its members only (the one
 * 404), the person named by a member's sub (the Members page's, 7.458.00) or else by username or email (an alias the
 * user pool resolves), kept on the workspace (a switch resets it).
 */
function accessRows(req, name) {
  const notFound = { refusal: [404, { success: false, error: 'User not found' }] };
  if (!named(req)) return mockUsers.some((u) => u.username === name) ? { rows: mockCategoryAccess, username: name } : notFound;
  const entry = resolveWorkspace(req, { mockUsers, mockCaller: MOCK_CALLER, mockSub });
  if (entry.refusal) return { refusal: [entry.refusal[0], { success: false, error: entry.refusal[1] }] };
  if (entry.role !== 'admin') return { refusal: [403, { success: false, error: NOT_WORKSPACE_ADMIN }] };
  const user = mockUsers.find((u) => mockSub(u.username) === name || u.username === name || u.email === name);
  if (!user || !entry.workspace.members.some((member) => member.sub === mockSub(user.username))) return notFound;
  entry.workspace.categoryAccess ??= new Map();
  return { rows: entry.workspace.categoryAccess, username: user.username };
}

function handleUserAccessRoutes(req, url, body) {
  const match = url.pathname.match(/^\/users\/([^/]+)\/category-access$/);
  if (!match) return null;
  const place = accessRows(req, decodeURIComponent(match[1]));
  if (place.refusal) return place.refusal;
  const { rows, username } = place;
  if (req.method === 'GET') return [200, userAccessResponse(username, rows.get(username))];
  if (req.method !== 'PUT') return [405, { success: false, error: 'Method not allowed' }];
  const categories = body?.categories;
  const valid = Array.isArray(categories) && categories.length > 0
    && (categories.length === 1 && categories[0] === '*' || categories.every((c) => configuredCategory(c)));
  if (!valid) return [400, { success: false, error: "categories must be ['*'] or configured names" }];
  const sources = body.sources;
  const profileIds = new Set(sourceProfiles().map((p) => p.id));
  const validSources = sources === undefined || sources === null || (Array.isArray(sources)
    && (sources.length === 1 && sources[0] === '*' || sources.every((id) => profileIds.has(id))));
  if (!validSources) return [400, { success: false, error: "sources must be ['*'] or configured source profile ids" }];
  // Omitted sources = unchanged (the contract), so the stored list survives a categories-only PUT;
  // null clears it back to the default rule.
  const previous = rows.get(username)?.sources;
  const kept = sources === undefined ? previous : sources ?? undefined;
  const grant = { categories, ...(kept === undefined ? {} : { sources: kept }), updated_at: new Date().toISOString() };
  rows.set(username, grant);
  return [200, userAccessResponse(username, grant)];
}

/** Mirrors users_handler._access_response: no row (or '*') reads as every category. */
function userAccessResponse(username, grant) {
  const stored = grant?.categories;
  const sub = mockSub(username);
  return {
    success: true,
    username,
    all: stored === undefined || stored.includes('*'),
    categories: stored ?? ['*'],
    // null = the default rule (every source that is not restricted), like users_handler.
    sources: grant?.sources ?? null,
    owned_categories: mockCategoriesConfig.categories
      .filter((c) => (c.owners || []).some((o) => o.sub === sub)).map((c) => c.name).sort(),
    updated_at: grant?.updated_at ?? null,
  };
}

/** Synchronous routes of this block; null when the path is not one of them. */
function routeCategoryRequest(req, url, body) {
  const key = `${req.method} ${url.pathname}`;
  if (key === 'GET /feedback/access') return [200, callerAccess()];
  if (key === 'GET /settings/categories') return [200, scopedCategoriesConfig(mockCategoriesConfig)];
  if (key === 'PUT /settings/categories') {
    const error = validateCategoriesConfig(body?.categories);
    if (error) return [400, { success: false, error }];
    mockCategoriesConfig.categories = body.categories;
    mockCategoriesConfig.updated_at = new Date().toISOString();
    return [200, { success: true, message: `Saved ${body.categories.length} categories` }];
  }
  const changeMatch = url.pathname.match(/^\/feedback\/([^/]+)\/category$/);
  if (changeMatch && req.method === 'PUT') return changeFeedbackCategory(decodeURIComponent(changeMatch[1]), body);
  return handleReprocessRoutes(req, url, body) ?? handleUserAccessRoutes(req, url, body);
}

const CATEGORY_ROUTE = /^\/(feedback\/access|feedback\/[^/]+\/category|settings\/categories(\/reprocess.*)?|users\/[^/]+\/category-access)$/;

function handleCategoryRoutes(req, res, url, send) {
  if (!CATEGORY_ROUTE.test(url.pathname)) return false;
  collectJson(req, res, (body) => {
    const result = routeCategoryRequest(req, url, body) ?? [405, { success: false, error: 'Method not allowed' }];
    send(result[0], result[1]);
  });
  return true;
}

function handleRowRoutes(req, res, url, send) {
  const ackMatch = url.pathname.match(/^\/projects\/prioritization\/rows\/([^/]+)\/lineage-ack$/);
  if (ackMatch && req.method === 'PUT') {
    collectJson(req, res, (body) => {
      const result = setRowLineageAck(decodeURIComponent(ackMatch[1]), body);
      send(result.status, result.payload);
    });
    return true;
  }
  const rowMatch = url.pathname.match(/^\/projects\/prioritization\/rows\/([^/]+)$/);
  if (rowMatch && rowMatch[1] !== 'compose' && (req.method === 'PATCH' || req.method === 'DELETE')) {
    const rowId = decodeURIComponent(rowMatch[1]);
    if (req.method === 'DELETE') {
      const result = deleteRow(rowId);
      send(result.status, result.payload);
    } else {
      collectJson(req, res, (body) => {
        const result = recomposeRow(rowId, body);
        send(result.status, result.payload);
      });
    }
    return true;
  }
  return false;
}

function handleVotingSessionRoutes(req, res, url, send) {
  const sessionMatch = url.pathname.match(/^\/voting-sessions\/([^/]+)(?:\/(config|submit|close))?$/);
  if (sessionMatch) {
    const session = mockVotingSessions[decodeURIComponent(sessionMatch[1])];
    const action = sessionMatch[2];
    if (req.method === 'GET' && action === 'config' && session && sessionRowGone(session)) {
      const refusal = ballotRefusal('gone', 'The proposal this vote was about has been deleted');
      send(refusal.status, refusal.payload);
    } else if (req.method === 'GET' && action === 'config') {
      // PUBLIC projection: no cap, no count, no creator. Unknown → open:false.
      send(200, {
        success: true,
        session: session
          ? { open: sessionState(session) === 'open', reason: sessionState(session) === 'open' ? null : sessionState(session), row_title: session.row_title, axes: publicAxes() }
          : { open: false, reason: 'not_found', row_title: '', axes: publicAxes() },
      });
    } else if (req.method === 'POST' && action === 'submit') {
      collectJson(req, res, (body) => {
        const result = submitAnonymousBallot(session, body);
        send(result.status, result.payload);
      });
    } else if (req.method === 'POST' && action === 'close') {
      if (!session) {
        send(404, { success: false, error: 'Voting session not found' });
      } else {
        if (session.status === 'open') {
          session.status = 'closed';
          session.closed_at = new Date().toISOString();
        }
        send(200, { success: true, session: sessionPayload(session) });
      }
    } else if (req.method === 'GET' && !action) {
      if (session && !sessionRowGone(session)) send(200, { success: true, session: sessionPayload(session) });
      else send(404, { success: false, error: 'Voting session not found' });
    } else {
      send(405, { success: false, error: 'Method not allowed' });
    }
    return true;
  }
  return false;
}

/** The stored app or page a create of `app` would repeat: its id, its name, or its app / page (case and spaces aside). */
function mockAppTwin(source, apps, app, index) {
  if (index >= 0) return apps[index];
  const field = { app_reviews_ios: 'app_id', app_reviews_android: 'package_name', web_reviews: 'url' }[source];
  const same = (a, b) => typeof a === 'string' && typeof b === 'string' && a.trim() !== '' && a.trim().toLowerCase() === b.trim().toLowerCase();
  return apps.find((stored) => same(stored.app_name, app.app_name) || (field !== undefined && same(stored[field], app[field]))) ?? null;
}

function handleAppConfigRoutes(req, res, url, send) {
  const appsMatch = url.pathname.match(/^\/integrations\/([^/]+)\/apps(?:\/([^/]+))?$/);
  if (appsMatch) {
    const source = appsMatch[1];
    const appId = appsMatch[2] ? decodeURIComponent(appsMatch[2]) : null;
    if (!APP_CONFIG_PLUGINS.has(source)) {
      send(400, { success: false, error: `Source ${source} does not support multiple app configs` });
      return true;
    }
    const configs = appConfigsOf(req);
    const apps = configs[source];
    if (req.method === 'GET' && !appId) {
      send(200, { apps });
    } else if (req.method === 'POST' && !appId) {
      collectJson(req, res, (body) => {
        // `mode` is required since 8.00.00, checked first (integrations_handler.save_app_config).
        if (!WRITE_MODES.includes(body?.mode)) {
          send(400, { success: false, error: MODE_REQUIRED });
          return;
        }
        const app = body?.app;
        if (!app || typeof app !== 'object' || Array.isArray(app)) {
          send(400, { success: false, error: 'No app config provided' });
          return;
        }
        if (typeof app.app_name !== 'string' || pyStrip(app.app_name) === '') {
          send(400, { success: false, error: 'app_name is required' });
          return;
        }
        const nameError = appReviewNameError(source, app);
        if (nameError) {
          send(400, { success: false, error: nameError });
          return;
        }
        const targetError = (source === 'web_reviews' ? webTargetError(app) : null) ?? radarBrandRefusal(app.radar_brand, req);
        if (targetError) {
          send(400, { success: false, error: targetError });
          return;
        }
        // String values only, matching the wire type.
        const clean = Object.fromEntries(Object.entries(app).filter(([, v]) => typeof v === 'string'));
        if (!clean.id) clean.id = nextMockId('app').slice(-8);
        const index = apps.findIndex((a) => a.id === clean.id);
        // mode 'create' never overwrites, nor stores the same app or page twice (integrations_handler._check_app_write).
        const twin = body.mode === 'create' ? mockAppTwin(source, apps, clean, index) : null;
        if (twin) {
          const kind = source === 'web_reviews' ? 'The review page' : 'The app connector';
          send(409, { success: false, error: `${kind} "${twin.app_name}" already exists; nothing was saved. A create never overwrites.` });
          return;
        }
        if (source === 'web_reviews') {
          // Minted on create, the stored label kept on update; a client's source_id is ignored.
          const stored = index >= 0 ? apps[index] : null;
          clean.source_id = stored?.source_id || mockWebSourceId((stored ?? clean).url, (stored ?? clean).app_name);
        } else {
          delete clean.source_id;
        }
        if (index >= 0) apps[index] = clean;
        else apps.push(clean);
        noteSourceScope(source, clean.id, req);
        // `source_platform`: the source its reviews are stored under (a web target's minted source_id).
        const sourcePlatform = source === 'web_reviews' ? clean.source_id : appSourcePlatform(source, clean);
        send(200, { success: true, app: clean, source_platform: sourcePlatform });
      });
    } else if (req.method === 'DELETE' && appId) {
      configs[source] = apps.filter((a) => a.id !== appId);
      send(200, { success: true });
    } else {
      send(405, { success: false, error: 'Method not allowed' });
    }
    return true;
  }

  return false;
}

// ── proj_1's PRD and PR/FAQ series (the document canvas's demo) ────────────
// Each is three stored versions (v1, v2 and the head v3: every save is a new row,
// shared/document_history.py), and the heads use every block the canvas has:
// headings h1-h3, bullet / numbered / to-do lists, a quote, NOTE and WARNING callouts,
// a fenced code block, a GFM table, a divider, an image, links and [FR:<id>] citations
// to the feature-request fixtures (mock-feature-requests.js). Their comment threads
// are seeded in mock-document-review.js on quotes found in the head's text.
const PRD_DELIVERY_V1 = `# PRD: Proactive Delivery Updates

## Problem

Customers find out about late parcels from a tracking page that stopped moving.

## Requirements

- Notify the customer when the estimate changes
- Show the new estimate
`;

const PRD_DELIVERY_V2 = `# PRD: Proactive Delivery Updates

## 1. Executive summary

A late parcel is annoying; not knowing is what makes customers leave. This PRD covers proactive delivery updates for every order [FR:fr_0000000000000004].

## 2. Goals

- [ ] Tell the customer about a delay within 5 minutes of the carrier event
- [ ] Show a new, honest estimate with the reason

## 3. Requirements

| Priority | Requirement |
|:---|:---|
| P0 | Notify on every estimate change |
| P1 | Show the reason for the delay |
`;

const PRD_DELIVERY_V3 = `# PRD: Proactive Delivery Updates

## 1. Executive summary

Our customers tell us the same thing in different words: a late parcel is annoying, but **not knowing** is what makes them leave. This PRD covers the first release of proactive delivery updates for every order shipped from our two distribution centres [FR:fr_0000000000000004].

> [!NOTE]
> This version folds in the design walkthrough: the message copy and the quiet-hours rule changed (section 4.2).

## 2. Problem

### 2.1 What customers say

Delivery is the largest negative theme of the quarter: 236 negative delivery reviews against 31 positive ones. The words customers use are about silence, not speed:

> "Really disappointed with the delivery time. Ordered 2 weeks ago and still waiting!"

- Tracking pages that stop updating for days
- Deliveries rescheduled with no message
- Support contacts that start with *where is my order?*

### 2.2 Who feels it most

1. **Deadline-Driven Dana** orders gear a few days before a trip and needs to know early when it will not arrive.
2. **Value-Hunter Victor** picks the cheapest shipping and accepts a slower parcel, but not a surprise.

## 3. Goals and non-goals

### 3.1 Goals

- [x] Tell the customer about a delay within minutes of the carrier event
- [x] Show a new, honest estimate with the reason
- [ ] Offer a pickup point when the parcel is still at the hub
- [ ] Cut delivery contacts to support by 30% in the first quarter

### 3.2 Non-goals

- Changing carriers or the shipping options at checkout
- Same-day delivery

## 4. Requirements

### 4.1 Functional requirements

| Priority | Requirement | Evidence |
|:---|:---|:---|
| P0 | Notify on every estimate change of more than 12 hours | [FR:fr_0000000000000004] |
| P0 | Show the reason: weather, hub delay or address problem | Reviews 1 and 3 |
| P1 | Offer a pickup point when the parcel is at the hub | [FR:fr_0000000000000003] |
| P2 | At most one message a day, unless the estimate moves again | Persona review |

### 4.2 Message rules

Messages go out by email and, for app users, as a push notification. Quiet hours are 21:00 to 08:00 in the customer's time zone; a delay found during quiet hours is sent at 08:00.

The estimate service publishes one event per change:

\`\`\`json
{
  "order_id": "ord_1042",
  "previous_estimate": "2027-03-04",
  "new_estimate": "2027-03-06",
  "reason_code": "hub_delay"
}
\`\`\`

### 4.3 What the update looks like

![Delivery update card placeholder: the new date, the reason and one action](/kiro-ghost.svg)

The card leads with the new date, then the reason in one sentence, then a single action. The wording follows the [delivery message guidelines](https://example.com/guidelines/delivery-messages).

> [!WARNING]
> Carrier events arrive late for about 4% of parcels (p95 4 minutes, p99 40 minutes). For those parcels the message says "about" instead of an exact time.

## 5. Rollout

1. Internal pilot on staff orders for two weeks.
2. Ten percent of the orders from the north distribution centre.
3. Every order, once delivery contacts per 1,000 orders fall.

---

## 6. Open questions

- Should a delay of less than 12 hours ever be sent?
- Do we name the carrier in the message, or only ourselves?
`;

const PRFAQ_DELIVERY_V1 = '# PR/FAQ: Proactive Delivery Updates\n\n## Press Release\nToday we announced proactive delivery updates: customers are notified the moment a delay is detected, with an honest new estimate.\n\n## Customer FAQ\n**Q: Will I be spammed with notifications?**\nA: No — you are only notified when the estimate actually changes.\n\n## Internal FAQ\n**Q: What is the hardest technical dependency?**\nA: Carrier webhook latency and estimate recalculation.';

const PRFAQ_DELIVERY_V2 = `# PR/FAQ: Proactive Delivery Updates

## Press Release

Today we launched proactive delivery updates: when a parcel is held up, customers get a message with a new estimate and the reason.

## Frequently Asked Questions

**Q: Will I be spammed with notifications?**

No. You hear from us only when the estimate changes.

**Q: What is the hardest technical dependency?**

Carrier webhook latency and recalculating the estimate.
`;

const PRFAQ_DELIVERY_V3 = `# PR/FAQ: Proactive Delivery Updates

## Press Release

### We tell you about a delay before you have to ask

*Every order now comes with honest delivery updates: a new date and the reason, the moment we know.*

**PORTLAND, 2027-03-01.** Acme Outfitters today launched proactive delivery updates. When a parcel is held up, customers get a message within minutes with a new estimate and the reason, instead of finding out from a tracking page that stopped moving [FR:fr_0000000000000004].

> "We read thousands of reviews, and the message was clear: people forgive a late tent, not a silent one," said the head of fulfilment.

**How it works:**

1. You place an order as usual.
2. We watch every carrier event for your parcel.
3. When the estimate moves, you get one message with the new date and why.

> [!NOTE]
> Available on every order shipped within the country from launch day, by email and in the app.

---

## Frequently Asked Questions

### Customer FAQ

**Q: Will I be spammed with notifications?**

No. You hear from us only when the estimate changes, and at most once a day unless it moves again.

**Q: Can I collect the parcel instead?**

Yes. While it is still at the hub you can choose a pickup point from the message; see [pickup points](https://example.com/help/pickup-points).

### Internal FAQ

**Q: What is the hardest technical dependency?**

Carrier webhook latency (p95 4 minutes) and recalculating the estimate. The event we consume:

\`\`\`text
order_id, previous_estimate, new_estimate, reason_code
\`\`\`

**Q: How will we know it works?**

| Metric | Today | Target |
|:---|---:|---:|
| Delivery contacts per 1,000 orders | 42 | 29 |
| Negative delivery reviews per week | 34 | 24 |

> [!WARNING]
> About 4% of parcels have late carrier events; their messages say "about" instead of an exact time.

- [x] Estimate model v2 shipped
- [ ] Message copy approved by the support team
`;

// The reviews and requests the series were written from: the delivery reviews of the corpus
// (mock-feedback-corpus.js numbers them from 4, delivery first) and the hand-written 1 and 3.
const DELIVERY_FEEDBACK_IDS = ['1', '3', '5', '36', '76', '77', '80'];
const DELIVERY_REQUEST_IDS = ['fr_0000000000000004', 'fr_0000000000000003'];

/** One stored version of a managed series (persist_versioned_document's row). */
const seriesVersion = (fields) => ({
  ...fields, title: `${fields.base_title} (v${fields.version})`,
  updated_at: fields.created_at, ...(fields.version > 1 ? { edit_kind: 'edit' } : {}),
});

/** The read's `section` of a document type (docs/prototype-builder.md "Part 4"); unknown types are Documents. */
const MOCK_SECTION_OF_TYPE = { prd: 'prd', prfaq: 'prfaq', prototype: 'prototypes' };
// focus_group (7.64.00) and every other type are Documents.
const mockDocumentSection = (documentType) => (Object.hasOwn(MOCK_SECTION_OF_TYPE, documentType)
  ? MOCK_SECTION_OF_TYPE[documentType] : 'documents');

// Project detail fixtures for /projects/:id — shape mirrors ProjectDetail
// ({ project, personas, documents }) so the Project Detail page works
// against the mock in local dev. Timestamps are frozen at server start on
// purpose: stable fixtures beat fake freshness for a mock.
const mockProjectDetails = {
  proj_1: {
    project: { project_id: 'proj_1', name: 'Q1 Product Improvements', description: 'Customer-driven improvements', status: 'active', created_at: new Date().toISOString(), updated_at: new Date().toISOString(), persona_count: 2, document_count: 7 },
    personas: [
      {
        persona_id: 'persona_1',
        name: 'Deadline-Driven Dana',
        tagline: 'Orders late, expects miracles',
        created_at: new Date().toISOString(),
        confidence: 'high',
        feedback_count: 14,
        // The corpus (#236): ids only. 'fb_erased' has no review, so the list shows it unavailable.
        input_feedback_ids: ['1', '3', '2', 'fb_erased'],
        // An erasure removed one cited review (lambda/jobs/retention/lineage.py): the header says so, count only.
        erased_evidence: { count: 1, job_id: 'er_fixture', mode: 'erase', at: '2026-01-05T00:00:00Z' },
        // The reviews its supporting evidence cites (#429): the persona menu's "Cited" view.
        supporting_evidence: ['Review #2', 'Review #1', 'Mostly weekday orders'],
        evidence_feedback_ids: ['3', '1'],
        goals: ['Get orders delivered before the promised date', 'Track packages without contacting support'],
        frustrations: ['Late deliveries with no proactive updates', 'Support wait times'],
        quote: 'If the app just told me the truth about delivery dates, I would stop refreshing it every hour.',
      },
      {
        persona_id: 'persona_2',
        name: 'Value-Hunter Victor',
        tagline: 'Compares every price twice',
        created_at: new Date().toISOString(),
        confidence: 'medium',
        feedback_count: 9,
        goals: ['Find the best price without coupons breaking at checkout'],
        frustrations: ['Prices changing between cart and checkout'],
        quote: 'I do not mind paying, I mind being surprised.',
      },
    ],
    documents: [
      {
        document_id: 'research_1',
        document_type: 'research',
        title: 'Delivery Pain Points Analysis',
        question: 'What are the main delivery-related pain points?',
        content: '# Research Report: Delivery Pain Points\n\n## Executive Summary\nCustomers consistently report late deliveries and poor tracking visibility as their top frustrations.\n\n## Key Findings\n1. **Late deliveries** dominate negative feedback (62% of delivery mentions).\n2. **Tracking opacity** amplifies frustration more than lateness itself.\n\n## Recommendations\n- Proactive delay notifications\n- Honest delivery estimates at checkout',
        feedback_count: 23,
        input_feedback_ids: ['3', '1'],
        created_at: new Date().toISOString(),
      },
      seriesVersion({
        document_id: 'prfaq_1_v1', document_type: 'prfaq', base_title: 'Proactive Delivery Updates', version: 1,
        feature_idea: 'Proactive delivery delay notifications', content: PRFAQ_DELIVERY_V1,
        input_feedback_ids: ['1', '3'], created_at: daysAgo(9),
      }),
      seriesVersion({
        document_id: 'prfaq_1_v2', document_type: 'prfaq', base_title: 'Proactive Delivery Updates', version: 2,
        feature_idea: 'Proactive delivery delay notifications', content: PRFAQ_DELIVERY_V2, edited_from_id: 'prfaq_1_v1',
        input_feedback_ids: ['1', '3'], created_at: daysAgo(5),
      }),
      seriesVersion({
        // The head keeps the id every probe and test names.
        document_id: 'prfaq_1', document_type: 'prfaq', base_title: 'Proactive Delivery Updates', version: 3,
        feature_idea: 'Proactive delivery delay notifications', content: PRFAQ_DELIVERY_V3, edited_from_id: 'prfaq_1_v2',
        input_feedback_ids: DELIVERY_FEEDBACK_IDS, feedback_count: DELIVERY_FEEDBACK_IDS.length,
        // Written from a persona deleted since (lambda/shared/deleted_sources.py): the page shows the notice.
        derivation: { sources: [], selected_document_count: 0, feedback_count: DELIVERY_FEEDBACK_IDS.length,
          persona_ids: ['persona_gone'], visual_document_ids: [], product_context_included: false,
          input_feature_request_ids: DELIVERY_REQUEST_IDS },
        deleted_sources: [{ kind: 'persona', id: 'persona_gone', name: 'Weekend Walt', deleted_at: new Date().toISOString() }],
        created_at: daysAgo(2),
      }),
      seriesVersion({
        document_id: 'prd_1_v1', document_type: 'prd', base_title: 'Proactive Delivery Updates', version: 1,
        feature_idea: 'Proactive delivery delay notifications', content: PRD_DELIVERY_V1,
        input_feedback_ids: ['1', '3'], created_at: daysAgo(8),
      }),
      seriesVersion({
        document_id: 'prd_1_v2', document_type: 'prd', base_title: 'Proactive Delivery Updates', version: 2,
        feature_idea: 'Proactive delivery delay notifications', content: PRD_DELIVERY_V2, edited_from_id: 'prd_1_v1',
        input_feedback_ids: ['1', '3', '76'], created_at: daysAgo(4),
      }),
      seriesVersion({
        document_id: 'prd_1', document_type: 'prd', base_title: 'Proactive Delivery Updates', version: 3,
        feature_idea: 'Proactive delivery delay notifications', content: PRD_DELIVERY_V3, edited_from_id: 'prd_1_v2',
        input_feedback_ids: DELIVERY_FEEDBACK_IDS, feedback_count: DELIVERY_FEEDBACK_IDS.length,
        derivation: {
          sources: [{ document_id: 'research_1', role: 'reference' }, { document_id: 'prfaq_1', role: 'reference' }],
          selected_document_count: 2, feedback_count: DELIVERY_FEEDBACK_IDS.length, persona_ids: ['persona_1', 'persona_2'],
          visual_document_ids: [], product_context_included: true, input_feature_request_ids: DELIVERY_REQUEST_IDS,
        },
        created_at: daysAgo(1),
      }),
    ],
  },
  proj_2: {
    project: { project_id: 'proj_2', name: 'Mobile App Redesign', description: 'UX improvements based on feedback', status: 'active', created_at: new Date().toISOString(), updated_at: new Date().toISOString(), persona_count: 1, document_count: 1 },
    personas: [
      {
        persona_id: 'persona_3',
        name: 'On-the-Go Grace',
        tagline: 'Thumb-first, patience-last',
        created_at: new Date().toISOString(),
        confidence: 'medium',
        feedback_count: 7,
        goals: ['Reorder in under 30 seconds'],
        frustrations: ['App logs her out weekly', 'Checkout buttons below the fold'],
        quote: 'Every extra tap is a reason to use the website of your competitor.',
      },
    ],
    documents: [
      {
        document_id: 'research_2',
        document_type: 'research',
        title: 'Mobile Checkout Friction',
        question: 'Where do mobile users abandon checkout?',
        content: '# Research Report: Mobile Checkout Friction\n\n## Executive Summary\nSession-loss on login and below-the-fold CTAs drive most abandonment mentions.',
        feedback_count: 11,
        created_at: new Date().toISOString(),
      },
    ],
  },
  proj_3: {
    project: { project_id: 'proj_3', name: 'Pricing Experiments', description: 'Shared with the whole workspace', status: 'active', created_at: new Date().toISOString(), updated_at: new Date().toISOString(), persona_count: 1, document_count: 0 },
    // One persona so proj_1's "Copy from…" lists a project the caller is a member of (company personas, 5.60).
    personas: [
      {
        persona_id: 'persona_4',
        name: 'Fare-Watching Fern',
        tagline: 'Waits for the price to drop',
        created_at: new Date().toISOString(),
        confidence: 'medium',
        feedback_count: 5,
        goals: ['Pay the price she saw first'],
        frustrations: ['Fees that appear at the last step'],
        quote: 'Show me the full price up front and I will book today.',
      },
    ],
    documents: [],
  },
};

// ── Per-project permissions (mirrors lambda/shared/project_access.py) ──────
// The mock caller is always admin-demo (an `admins` group member). Stored
// sharing META lives beside the fixtures rather than inside them, because the
// real API never returns these attributes — it returns COMPUTED fields
// (visibility, owner, access, member_count, members[]). proj_2 has NO entry on
// purpose: it is the legacy-shaped record (written before permissions existed)
// that keeps the frontend's lenient normalizers exercised — it renders as
// public with the fail-closed default access (no delete, read-only banner).
const mockSub = (username) => `sub-${username}`;
const MOCK_CALLER = { sub: mockSub('admin-demo'), username: 'admin-demo', email: 'admin@example.com', isAdmin: true };
const MOCK_VISIBILITIES = new Set(['public', 'private']);
const MOCK_MEMBER_ROLES = new Set(['viewer', 'editor']);
const MOCK_MAX_PROJECT_MEMBERS = 100;
const ROLE_LEVEL = { viewer: 1, editor: 2, owner: 3, admin: 3 };

const mockProjectSharing = {
  // Private, owned by the caller, with viewer-demo invited as a viewer.
  proj_1: {
    owner_sub: MOCK_CALLER.sub, owner_username: 'admin-demo', owner_email: 'admin@example.com',
    visibility: 'private',
    members: {
      [mockSub('viewer-demo')]: {
        role: 'viewer', username: 'viewer-demo', email: 'viewer@example.com',
        added_by: MOCK_CALLER.sub, added_at: new Date(Date.now() - 2 * 86400000).toISOString(),
      },
    },
  },
  // Public, owned by someone else — the caller reaches it as workspace admin, and is also an
  // invited editor (so it is a "Copy from…" source of proj_1: owner or member, any role).
  proj_3: {
    owner_sub: mockSub('viewer-demo'), owner_username: 'viewer-demo', owner_email: 'viewer@example.com',
    visibility: 'public',
    members: {
      [mockSub('admin-demo')]: {
        role: 'editor', username: 'admin-demo', email: 'admin@example.com',
        added_by: mockSub('viewer-demo'), added_at: new Date(Date.now() - 86400000).toISOString(),
      },
    },
  },
};

/** The stored META for a project, materialising a legacy record on first write. */
function sharingMeta(projectId, { create = false } = {}) {
  if (!mockProjectSharing[projectId] && create) {
    mockProjectSharing[projectId] = { visibility: 'public', members: {} };
  }
  return mockProjectSharing[projectId];
}

/** Effective role of MOCK_CALLER — same precedence as project_access._base_role. */
function callerRole(meta) {
  if (!meta) return MOCK_CALLER.isAdmin ? 'admin' : 'editor'; // legacy = public
  if (meta.owner_sub && meta.owner_sub === MOCK_CALLER.sub) return 'owner';
  if (MOCK_CALLER.isAdmin) return 'admin';
  if ((meta.visibility || 'public') === 'public') return 'editor';
  return meta.members?.[MOCK_CALLER.sub]?.role ?? null;
}

function projectAccess(projectId) {
  const role = callerRole(mockProjectSharing[projectId]);
  const level = role ? ROLE_LEVEL[role] : 0;
  return { role, can_view: level >= 1, can_edit: level >= 2, can_manage: level >= 3 };
}

function publicOwner(meta) {
  return meta?.owner_sub ? { sub: meta.owner_sub, username: meta.owner_username || '', email: meta.owner_email || '' } : null;
}

function publicMembers(meta) {
  return Object.entries(meta?.members ?? {}).map(([sub, entry]) => ({ sub, ...entry }));
}

/** A project as list/get/create return it. Legacy fixtures pass through bare. */
function decorateProject(project, { withMembers = false } = {}) {
  const meta = mockProjectSharing[project.project_id];
  if (!meta) return project;
  return {
    ...project,
    visibility: meta.visibility,
    owner: publicOwner(meta),
    access: projectAccess(project.project_id),
    member_count: Object.keys(meta.members).length,
    ...(withMembers ? { members: publicMembers(meta) } : {}),
  };
}

/** Enabled mock users as the candidates/resolution endpoints see them. */
function mockDirectory() {
  return mockUsers.filter((u) => u.enabled).map((u) => ({
    sub: mockSub(u.username), username: u.username, email: u.email, name: u.name,
  }));
}

const reply = (status, payload) => ({ status, payload });
const notFound = () => reply(404, { success: false, error: 'Project not found' });
const forbidden = (what) => reply(403, { success: false, error: `You do not have permission to ${what} this project` });
const invalidRole = () => reply(400, { success: false, error: "role must be 'viewer' or 'editor'" });

/** The reply a project write gets before its body runs: 404 without view, 403 without edit, null when allowed. */
/** GET /projects?ids=… (projects.get_project_details): the viewable ones, no personas.
 *  Missing and unviewable ids are simply absent, like the real API; same 400s. */
const MOCK_MAX_PROJECT_DETAIL_BATCH = 200;
function mockProjectDetailBatch(rawIds, req) {
  const ids = [...new Set(String(rawIds ?? '').split(',').map((id) => id.trim()).filter(Boolean))];
  if (ids.length === 0 || ids.length > MOCK_MAX_PROJECT_DETAIL_BATCH) {
    return { __status: 400, body: { success: false, error: `ids must list between 1 and ${MOCK_MAX_PROJECT_DETAIL_BATCH} project ids` } };
  }
  if (!ids.every((id) => /^[A-Za-z0-9_-]{1,128}$/.test(id))) {
    return { __status: 400, body: { success: false, error: 'ids contains an invalid project id' } };
  }
  const details = ids
    .filter((id) => mockProjectDetails[id] && projectAccess(id).can_view && projectVisible(id, req))
    // The batch read goes through get_project, so its documents carry `section` as the single read's do.
    .map((id) => ({
      project: decorateProject(mockProjectDetails[id].project),
      documents: mockProjectDetails[id].documents.map((document) => ({ ...document, section: mockDocumentSection(document.document_type), ...pinFormView(document) })),
    }));
  return { details };
}

function editGate(projectId) {
  if (!mockProjectDetails[projectId]) return notFound();
  const access = projectAccess(projectId);
  if (!access.can_view) return notFound();
  return access.can_edit ? null : forbidden('edit');
}

// ── Projects made in a workspace (the projects' switch on: mock-workspaces.js `resolve`) ──
// A project created inside a workspace is that workspace's: listed there (its `projects`), and every
// `/projects/{id}…` route answers its one 404 anywhere else, the deployment included (the projects seam keeps it in
// the workspace's own partition). The deployment's projects keep answering as before.
const projectHomes = new Map(); // project id → the id of the workspace it was made in
const placeOfRequest = (req) => (req !== undefined && named(req) ? req.headers['x-workspace-id'] : '');

/** Records a project made by `req` in the workspace it names (a member's create, the switch on). */
function noteProjectHome(projectId, req) {
  if (!resolving() || req === undefined || !named(req)) return;
  const entry = resolveWorkspace(req, { mockCaller: MOCK_CALLER, mockUsers });
  if (entry.refusal) return;
  projectHomes.set(projectId, entry.workspace.id);
  // The same object as the detail's, so the workspace's list shows a rename too.
  (entry.workspace.projects ??= []).push(mockProjectDetails[projectId].project);
}

/** Whether `req` may reach the project: one made in a workspace only from that workspace. */
const projectVisible = (projectId, req) => !resolving() || !projectHomes.has(projectId)
  || projectHomes.get(projectId) === placeOfRequest(req);

/** A Prioritization row is its project's: with the switch on, a place sees the rows of its own projects only. */
const rowInPlace = (row, req) => !resolving() || (projectHomes.get(row.project_id) ?? '') === placeOfRequest(req);

/** projects._validated_name / _validated_description: the PUT /projects/{id} 400s. */
function projectUpdateError(body) {
  if (body && 'name' in body && (typeof body.name !== 'string' || body.name.trim() === '')) {
    return 'Project name must be a non-empty string';
  }
  if (body && 'description' in body && typeof body.description !== 'string') {
    return 'Project description must be a string';
  }
  return null;
}

/**
 * PUT/DELETE /projects/{id} and every sharing route. Returns { status, payload }
 * or null when the path is not one of these. A caller without view gets 404,
 * like the real API (no existence leak).
 */
function handleProjectSharing(method, projectId, rest, body, params) {
  if (!mockProjectDetails[projectId]) return notFound();
  const access = projectAccess(projectId);
  if (!access.can_view) return notFound();
  const route = `${method} ${rest.join('/')}`;

  if (route === 'PUT ') {
    if (!access.can_edit) return forbidden('edit');
    const invalid = projectUpdateError(body);
    if (invalid) return reply(400, { success: false, error: invalid });
    const project = mockProjectDetails[projectId].project;
    for (const field of ['name', 'description', 'filters', 'status']) {
      if (body && field in body) project[field] = field === 'name' ? body.name.trim() : body[field];
    }
    project.updated_at = new Date().toISOString();
    return reply(200, { success: true });
  }
  if (route === 'DELETE ') {
    if (!access.can_manage) return forbidden('manage');
    delete mockProjectDetails[projectId];
    delete mockProjectSharing[projectId];
    return reply(200, { success: true });
  }
  if (route === 'GET members') {
    const meta = mockProjectSharing[projectId];
    return reply(200, {
      visibility: meta?.visibility ?? 'public', owner: publicOwner(meta), members: publicMembers(meta), access,
    });
  }

  // Leaving is the one write a non-manager may make: removing themselves.
  const isSelfLeave = method === 'DELETE' && rest[0] === 'members' && decodeURIComponent(rest[1] ?? '') === MOCK_CALLER.sub;
  if (!access.can_manage && !isSelfLeave) return forbidden('manage');
  const meta = sharingMeta(projectId, { create: true });

  if (route === 'PUT visibility') {
    if (!MOCK_VISIBILITIES.has(body?.visibility)) return reply(400, { success: false, error: "visibility must be 'public' or 'private'" });
    meta.visibility = body.visibility;
    return reply(200, { success: true, visibility: meta.visibility });
  }
  if (route === 'GET members/candidates') {
    const q = (params.get('q') ?? '').trim().toLowerCase();
    if (!q || q.length > 64 || /["\\]/.test(q)) return reply(400, { success: false, error: 'Invalid query' });
    const matches = mockDirectory()
      .filter((u) => u.username.toLowerCase().startsWith(q) || u.email.toLowerCase().startsWith(q))
      .filter((u) => u.sub !== meta.owner_sub && !meta.members[u.sub]);
    return reply(200, { users: matches.slice(0, 20), more: matches.length > 20 });
  }
  if (route === 'POST members') {
    if (!MOCK_MEMBER_ROLES.has(body?.role)) return invalidRole();
    const user = mockDirectory().find((u) => u.sub === body?.sub);
    if (!user) return reply(404, { success: false, error: 'User not found' });
    if (user.sub === meta.owner_sub || meta.members[user.sub]) return reply(409, { success: false, error: 'User already has access' });
    if (Object.keys(meta.members).length >= MOCK_MAX_PROJECT_MEMBERS) return reply(400, { success: false, error: 'Member limit reached' });
    meta.members[user.sub] = {
      role: body.role, username: user.username, email: user.email, added_by: MOCK_CALLER.sub, added_at: new Date().toISOString(),
    };
    return reply(200, { success: true, member: { sub: user.sub, ...meta.members[user.sub] } });
  }
  if (rest[0] === 'members' && rest.length === 2) {
    const sub = decodeURIComponent(rest[1]);
    const member = meta.members[sub];
    if (!member) return reply(404, { success: false, error: 'Member not found' });
    if (method === 'PUT') {
      if (!MOCK_MEMBER_ROLES.has(body?.role)) return invalidRole();
      member.role = body.role;
      return reply(200, { success: true, member: { sub, ...member } });
    }
    if (method === 'DELETE') {
      delete meta.members[sub];
      return reply(200, { success: true });
    }
  }
  if (route === 'POST owner') {
    const user = meta.members[body?.sub]
      ? { sub: body.sub, ...meta.members[body.sub] }
      : mockDirectory().find((u) => u.sub === body?.sub);
    if (!user) return reply(404, { success: false, error: 'User not found' });
    const previous = publicOwner(meta);
    delete meta.members[user.sub];
    if (previous && previous.sub !== user.sub) {
      meta.members[previous.sub] = {
        role: 'editor', username: previous.username, email: previous.email, added_by: MOCK_CALLER.sub, added_at: new Date().toISOString(),
      };
    }
    Object.assign(meta, { owner_sub: user.sub, owner_username: user.username, owner_email: user.email });
    return reply(200, { success: true, owner: publicOwner(meta) });
  }
  return null;
}

// ── Product tab state (issue #179) ─────────────────────────────────────────
// Stateful per-project product context, docs, and report jobs so the whole
// Product tab (form persistence, uploads, report generation) is
// exercisable against the mock.

const emptyProductContext = () => ({
  product_name: '', one_liner: '', product_summary: '', target_users: '', problem_solved: '',
  current_state: '', key_features: '', differentiators: '',
  known_limitations: '', non_goals: '', success_metrics: '', free_form_notes: '',
});
const mockProductContexts = {}; // projectId -> ProductContext
const mockProductDocs = {};     // projectId -> ProductDoc[]
const mockProductJobs = {};     // jobId -> { projectId, job, polls, documentAppended }
// Monotonic suffix so ids can't collide within one millisecond.
let mockIdCounter = 0;
const nextMockId = (prefix) => `${prefix}_${Date.now()}_${++mockIdCounter}`;

function getProductContext(projectId) {
  if (!mockProductContexts[projectId]) {
    mockProductContexts[projectId] = emptyProductContext();
  }
  return mockProductContexts[projectId];
}

function buildProductReportDocument(projectId) {
  const context = getProductContext(projectId);
  const name = context.product_name || 'Unnamed product';
  return {
    document_id: nextMockId('product_report'),
    document_type: 'product_report',
    title: `Product / Service Report: ${name}`,
    content: `# Product / Service Report\n\n## ${name}\n\n${context.one_liner || '_No one-liner captured._'}\n\n## Target users\n${context.target_users || '_Not captured._'}\n\n## Problem solved\n${context.problem_solved || '_Not captured._'}\n\n## Key features\n${context.key_features || '_Not captured._'}\n\n## Differentiators\n${context.differentiators || '_Not captured._'}`,
    created_at: new Date().toISOString(),
  };
}

// Advance a mock product-report job on each poll: running on the first
// poll, completed afterwards — completion appends the generated document
// to the project detail fixtures exactly once, so it shows up in the
// Documents tab like the real flow.
function pollProductJob(entry) {
  entry.polls += 1;
  if (entry.polls === 1) {
    entry.job.status = 'running';
    entry.job.progress = 50;
    entry.job.current_step = 'Synthesizing report';
  } else {
    entry.job.status = 'completed';
    entry.job.progress = 100;
    entry.job.completed_at = entry.job.completed_at || new Date().toISOString();
    if (!entry.documentAppended) {
      const doc = buildProductReportDocument(entry.projectId);
      mockProjectDetails[entry.projectId].documents.push(doc);
      mockProjectDetails[entry.projectId].project.document_count += 1;
      entry.job.result = { document_id: doc.document_id, title: doc.title };
      entry.documentAppended = true;
    }
  }
  entry.job.updated_at = new Date().toISOString();
  return entry.job;
}

/** Collect and JSON-parse a request body, replying 400 on malformed JSON.
 * An aborted request ends the response instead of leaving it hanging. */
function collectJson(req, res, onBody) {
  let raw = '';
  req.on('data', chunk => raw += chunk);
  req.on('error', () => {
    sendJson(res, 400, { success: false, error: 'Request aborted' });
  });
  req.on('end', () => {
    if (!raw) {
      onBody(null);
      return;
    }
    try {
      onBody(JSON.parse(raw));
    } catch {
      sendJson(res, 400, { success: false, error: 'Invalid JSON body' });
    }
  });
}

// ── Unified AI assistant ─────────────────────────────────────────────────────
// `POST /chat/stream` speaks AG-UI 1.0 over SSE (one `data: <json>\n\n` frame
// per event), scripted but in the order the stream Lambda emits them: run start,
// assistant.context, a server tool round with its TOOL_CALL_RESULT, a streamed
// answer, sources, run end. On a project page a message asking to
// edit/update/create/rename something proposes a CLIENT tool and ends the run
// with an approval interrupt; the resume run (tool outcomes + `resume`) answers
// by acknowledging what the SPA reported. Never claims a write it was not told
// was executed — same rule the real system prompt imposes.

const ASSISTANT_PACKS = {
  project: ['core', 'project'], prioritization: ['core', 'prioritization'], scrapers: ['core', 'scrapers'],
  'feedback-forms': ['core', 'forms'], settings: ['core', 'settings'],
};
const ASSISTANT_MODEL = mockSurfaceDefaults.chat;
const WRITE_INTENT = /\b(edit|update|create|rename|change|write|draft)\b/i;
const SSE_FRAME_DELAY_MS = 25;

function textOfContent(content) {
  if (typeof content === 'string') return content;
  if (!Array.isArray(content)) return '';
  return content.map((part) => (part && part.type === 'text' && typeof part.text === 'string' ? part.text : '')).join('\n');
}

function lastUserText(messages) {
  const user = [...messages].reverse().find((m) => m && m.role === 'user');
  return user ? textOfContent(user.content) : '';
}

/** The tool messages after the newest user message — the outcomes of a resume run. */
const TOOL_OUTCOME_STATUSES = new Set(['executed', 'failed', 'declined']);

/** Approval outcomes in the resumed tail — only `tool` messages whose JSON is a contract outcome (read results can carry their own `status`). */
function resumeOutcomes(messages) {
  const lastUser = messages.reduce((found, m, i) => (m && m.role === 'user' ? i : found), -1);
  return messages.slice(lastUser + 1).filter((m) => m && m.role === 'tool').flatMap((m) => {
    try {
      const parsed = JSON.parse(textOfContent(m.content));
      return parsed && TOOL_OUTCOME_STATUSES.has(parsed.status) ? [parsed] : [];
    } catch {
      return [];
    }
  });
}

function chunkText(text, size = 18) {
  const chunks = [];
  for (let i = 0; i < text.length; i += size) chunks.push(text.slice(i, i + size));
  return chunks;
}

function textEvents(messageId, text) {
  return [
    { type: 'TEXT_MESSAGE_START', messageId, role: 'assistant' },
    ...chunkText(text).map((delta) => ({ type: 'TEXT_MESSAGE_CONTENT', messageId, delta })),
    { type: 'TEXT_MESSAGE_END', messageId },
  ];
}

function toolCallEvents(toolCallId, toolCallName, parentMessageId, args) {
  return [
    { type: 'TOOL_CALL_START', toolCallId, toolCallName, parentMessageId },
    { type: 'TOOL_CALL_ARGS', toolCallId, delta: JSON.stringify(args) },
    { type: 'TOOL_CALL_END', toolCallId },
  ];
}

/** The draft_prototype_revision bound on the instruction (the drafts route's 1–2,000 characters). */
const MOCK_DRAFT_INSTRUCTION_CHARS = 2000;

/**
 * The write a project-page request proposes. With a prototype open (`page.documentId`, docs/prototype-builder.md
 * part 2): draft_prototype_revision with the request as the instruction. Else create_document for
 * "create/write/draft", else update_project.
 */
function proposedWrite(projectId, message, page) {
  if (typeof page.documentId === 'string' && page.documentId !== '') {
    const instruction = message.trim().slice(0, MOCK_DRAFT_INSTRUCTION_CHARS);
    const args = { project_id: projectId, document_id: page.documentId, instruction };
    // The stream's default interrupt message (tools/client/prototype-draft.ts `summarize`); the card names the title.
    const quoted = `'${instruction.replace(/\s+/g, ' ').trim().slice(0, 300)}'`;
    return {
      name: 'draft_prototype_revision', args,
      summary: `Draft a revision of prototype ${page.documentId} in project ${projectId} (a preview to apply on its page): ${quoted}`,
    };
  }
  if (/\b(create|write|draft)\b/i.test(message)) {
    const args = { project_id: projectId, title: 'Assistant summary', content: '# Summary\n\nDelivery delays dominate negative feedback this week.' };
    return { name: 'create_document', args, summary: `Create document 'Assistant summary' in project ${projectId}.` };
  }
  const name = `${mockProjectDetails[projectId]?.project.name ?? 'Project'} (updated)`;
  return { name: 'update_project', args: { project_id: projectId, name }, summary: `Update project ${projectId}: name → '${name}'.` };
}

/** On the Scrapers page, "create/add … scraper" proposes create_scraper after list_scrapers (the real guidance's order). */
function scraperProposalEvents(message, ids) {
  if (!/\b(create|add)\b/i.test(message)) return null;
  const taken = new Set(mockScrapers.map((s) => s.id));
  const id = ['acme_reviews', 'acme_reviews_2', 'acme_reviews_3'].find((candidate) => !taken.has(candidate)) ?? nextMockId('scraper');
  const args = { id, name: 'Acme reviews', extraction_method: 'jsonld', base_url: 'https://www.acme.example/reviews' };
  const list = JSON.stringify({ count: mockScrapers.length, scrapers: mockScrapers.map(({ id: sid, name, enabled }) => ({ id: sid, name, enabled })) });
  return {
    events: [
      ...toolCallEvents(ids.lookupCall, 'list_scrapers', ids.turn1, {}),
      { type: 'TOOL_CALL_RESULT', messageId: ids.lookupResult, toolCallId: ids.lookupCall, content: list, role: 'tool' },
      ...textEvents(ids.turn2, 'Here is the scraper I would create. Nothing is saved until you approve it.'),
      ...toolCallEvents(ids.writeCall, 'create_scraper', ids.turn2, args),
    ],
    outcome: {
      type: 'interrupt',
      interrupts: [{
        id: `approval:${ids.writeCall}`, reason: 'tool_approval', toolCallId: ids.writeCall,
        message: `Create web scraper 'Acme reviews' (${id}).`,
        expiresAt: new Date(Date.now() + 30 * 60_000).toISOString(),
        metadata: { toolName: 'create_scraper', risk: 'write' },
      }],
    },
  };
}

function firstRunEvents(page, message, ids) {
  const scraperProposal = page.kind === 'scrapers' ? scraperProposalEvents(message, ids) : null;
  if (scraperProposal) return scraperProposal;
  const projectId = page.kind === 'project' && typeof page.projectId === 'string' ? page.projectId : undefined;
  // Like the real `get_project` tool: the project as GET /projects/{id}
  // returns it, including `access{role, can_view, can_edit, can_manage}`.
  const lookup = projectId
    ? { name: 'get_project', args: { project_id: projectId }, result: JSON.stringify(mockProjectDetails[projectId] ? decorateProject(mockProjectDetails[projectId].project) : { error: 'not found' }) }
    : { name: 'search_feedback', args: { query: message.slice(0, 80) }, result: `Found ${mockFeedback.length} matching feedback items (mock).` };
  const events = [
    ...toolCallEvents(ids.lookupCall, lookup.name, ids.turn1, lookup.args),
    { type: 'TOOL_CALL_RESULT', messageId: ids.lookupResult, toolCallId: ids.lookupCall, content: lookup.result, role: 'tool' },
  ];
  if (projectId && WRITE_INTENT.test(message)) {
    const write = proposedWrite(projectId, message, page);
    return {
      events: [
        ...events,
        ...textEvents(ids.turn2, 'I can make that change once you approve it.'),
        // Opaque signed-thinking stand-in; the SPA must send it back unchanged.
        { type: 'REASONING_ENCRYPTED_VALUE', subtype: 'message', entityId: ids.turn2, encryptedValue: Buffer.from('mock-thinking').toString('base64') },
        ...toolCallEvents(ids.writeCall, write.name, ids.turn2, write.args),
      ],
      outcome: {
        type: 'interrupt',
        interrupts: [{
          id: `approval:${ids.writeCall}`, reason: 'tool_approval', toolCallId: ids.writeCall, message: write.summary,
          expiresAt: new Date(Date.now() + 30 * 60_000).toISOString(),
          metadata: { toolName: write.name, risk: 'write', projectId },
        }],
      },
    };
  }
  const answer = projectId
    ? `Here is the project "${mockProjectDetails[projectId]?.project.name ?? projectId}". It has 2 personas and 2 documents; delivery speed is the recurring theme.`
    : 'Delivery delays are the most common complaint (mock data), followed by product quality. Customer support is praised.';
  return {
    events: [
      ...events,
      ...textEvents(ids.turn2, answer),
      { type: 'CUSTOM', name: 'assistant.sources', value: { feedback: mockFeedback.slice(0, 2).map((f) => ({ feedback_id: f.feedback_id, text: f.original_text, source_platform: f.source_platform, sentiment_label: f.sentiment_label })), web: [] } },
    ],
    outcome: { type: 'success' },
  };
}

function resumeRunEvents(outcomes, ids) {
  const lines = outcomes.map((o) => {
    if (o.status === 'executed') return `Done — ${(o.summary ?? 'the change was applied').replace(/\.+$/, '')}.`;
    if (o.status === 'failed') return `That did not go through: ${o.error ?? 'unknown error'}. Nothing was changed.`;
    return 'Understood — I left it unchanged.';
  });
  return { events: textEvents(ids.turn1, lines.join('\n')), outcome: { type: 'success' } };
}

function writeSseEvents(res, events) {
  res.writeHead(200, { 'Content-Type': 'text/event-stream', 'Cache-Control': 'no-cache', Connection: 'keep-alive' });
  const queue = [...events];
  let closed = false;
  res.on('close', () => { closed = true; }); // the SPA aborted (Stop button / unmount)
  const next = () => {
    const event = queue.shift();
    if (closed) return;
    if (!event) {
      res.end();
      return;
    }
    res.write(`data: ${JSON.stringify(event)}\n\n`);
    setTimeout(next, SSE_FRAME_DELAY_MS);
  };
  next();
}

// @persona / @all / #document (forwardedProps.mentions, project pages): like the stream Lambda's
// persona round (runtime/persona-round.ts), one consult_personas call per persona on one assistant
// message, ids prefixed `mention_`, each answered as `{responses:[one]}`; @all = the first 6.
const MOCK_MENTION_MAX_PERSONAS = 6;
function mentionRoundEvents(page, mentions, question) {
  const detail = page.kind === 'project' ? mockProjectDetails[page.projectId] : undefined;
  if (!detail || !mentions || mentions.personas === undefined) return [];
  const wanted = mentions.personas === 'all'
    ? detail.personas.slice(0, MOCK_MENTION_MAX_PERSONAS)
    : detail.personas.filter((p) => Array.isArray(mentions.personas) && mentions.personas.includes(p.persona_id));
  const docIds = Array.isArray(mentions.documents) ? mentions.documents.map((d) => d.document_id) : [];
  const docTitles = detail.documents.filter((d) => docIds.includes(d.document_id)).map((d) => d.title);
  const parent = nextMockId('msg');
  const calls = wanted.map((p) => ({ persona: p, id: `mention_${nextMockId('call').replace(/[^\w-]/g, '')}` }));
  const starts = calls.flatMap(({ persona, id }) => [
    { type: 'TOOL_CALL_START', toolCallId: id, toolCallName: 'consult_personas', parentMessageId: parent },
    { type: 'TOOL_CALL_ARGS', toolCallId: id, delta: JSON.stringify({ question, ...(docIds.length > 0 ? { document_ids: docIds } : {}), persona_ids: [persona.persona_id] }) },
    { type: 'TOOL_CALL_END', toolCallId: id },
  ]);
  const results = calls.map(({ persona, id }) => ({
    type: 'TOOL_CALL_RESULT', messageId: nextMockId('msg'), toolCallId: id, role: 'tool',
    content: JSON.stringify({ responses: [{ persona_id: persona.persona_id, name: persona.name, answer: `As ${persona.name} (mock): ${docTitles.length > 0 ? `I read ${docTitles.join(', ')}. ` : ''}${persona.quote ?? 'This matters to me.'}` }] }),
  }));
  return [...starts, ...results];
}

function handleAssistantStream(body, res, req) {
  const input = body && typeof body === 'object' ? body : {};
  const threadId = typeof input.threadId === 'string' ? input.threadId : nextMockId('thread');
  const runId = typeof input.runId === 'string' ? input.runId : nextMockId('run');
  const messages = Array.isArray(input.messages) ? input.messages : [];
  const page = input.forwardedProps && typeof input.forwardedProps.page === 'object' && input.forwardedProps.page
    ? input.forwardedProps.page
    : { kind: 'other', path: '/' };
  const ids = {
    turn1: nextMockId('msg'), turn2: nextMockId('msg'), lookupCall: nextMockId('tooluse'),
    lookupResult: nextMockId('msg'), writeCall: nextMockId('tooluse'),
  };
  const head = [
    { type: 'RUN_STARTED', threadId, runId, protocolVersion: '1.0' },
    { type: 'CUSTOM', name: 'assistant.context', value: { page, packs: ASSISTANT_PACKS[page.kind] ?? ['core', 'insights'], model: ASSISTANT_MODEL, webSearch: false } },
  ];
  if (!messages.some((m) => m && m.role === 'user')) {
    writeSseEvents(res, [...head, { type: 'RUN_ERROR', message: 'The run must contain a user message', code: 'VALIDATION_ERROR' }]);
    return;
  }
  const outcomes = Array.isArray(input.resume) && input.resume.length > 0 ? resumeOutcomes(messages) : [];
  // The owner's request as one plan: a card, or from a workspace that shares the deployment's data the server's
  // sentence and no card (mock-assistant-plans.js).
  const planned = outcomes.length > 0 ? null : planRunEvents(req, { mockCaller: MOCK_CALLER, mockUsers, mockSub },
    lastUserText(messages), ids, { textEvents, toolCallEvents });
  const { events, outcome } = outcomes.length > 0
    ? resumeRunEvents(outcomes, ids)
    : planned ?? firstRunEvents(page, lastUserText(messages), ids);
  const round = outcomes.length > 0 ? [] : mentionRoundEvents(page, input.forwardedProps && input.forwardedProps.mentions, lastUserText(messages));
  const usage = [{ provider: 'anthropic', model: ASSISTANT_MODEL, inputTokens: 1200, outputTokens: 80, totalTokens: 1280, cachedInputTokens: 900, cacheWriteInputTokens: 0 }];
  // A persona focus group replaces the model's own turn (runtime/focus-group.ts), on its project's page only.
  const focusGroup = input.forwardedProps && input.forwardedProps.focusGroup;
  if (focusGroup && outcomes.length === 0 && page.kind === 'project') {
    const group = focusGroupEvents(mockProjectDetails[page.projectId], focusGroup, lastUserText(messages), { mockFeedback, nextMockId });
    writeSseEvents(res, [...head, ...group, { type: 'RUN_FINISHED', threadId, runId, outcome: { type: 'success' }, usage }]);
    return;
  }
  writeSseEvents(res, [...head, ...round, ...events, { type: 'RUN_FINISHED', threadId, runId, outcome, usage }]);
}

// Assistant sessions (`/chat/conversations/{_list|id}`), in memory, per the
// ChatApi contract in lambda/api/chat_handler.py. The seed is deliberately
// sparse/legacy-shaped (no messageCount/createdAt, one malformed message, one
// legacy `chat` record the SPA must filter out) so the Zod session boundary
// stays exercised — don't "fix" it.
const MOCK_SESSION_ID = /^[A-Za-z0-9_-]{1,64}$/;
const MOCK_SESSION_MAX_BYTES = 350_000;
const mockAssistantSessions = {
  seed_sparse: {
    id: 'seed_sparse', kind: 'assistant', title: 'Why are deliveries late?',
    messages: [
      { id: 'u1', role: 'user', content: 'Why are deliveries late?' },
      { id: 'a1', role: 'assistant', content: 'Most late-delivery complaints mention the last-mile carrier (mock).' },
      { role: 'assistant' },
    ],
    page: null, updatedAt: daysAgo(1),
  },
  legacy_chat: { id: 'legacy_chat', kind: 'chat', title: 'Old chat page conversation', messages: [], updatedAt: daysAgo(2) },
};

/** The request's conversations: a workspace's own (mock-own-data.js), else the deployment's. */
const sessionsOf = (req) => ownStore(req, 'chat', () => ({})) ?? mockAssistantSessions;

function sessionSummary(record) {
  const summary = { id: record.id, title: record.title, kind: record.kind, updatedAt: record.updatedAt };
  // Records saved through the API carry the full summary; seeded rows stay sparse on purpose.
  if (record.createdAt) Object.assign(summary, { createdAt: record.createdAt, messageCount: record.messages.length });
  if (record.kind === 'assistant') summary.customTitle = record.customTitle ?? null;
  return summary;
}

// PUT /chat/conversations/{id}/title (chat_handler.rename_conversation): title-only, kept by later saves.
const MOCK_MAX_TITLE_CHARS = 120;
function renameAssistantSession(id, body, sessions) {
  const raw = body && typeof body === 'object' ? body.title : undefined;
  const title = typeof raw === 'string' ? raw.split(/\s+/).filter(Boolean).join(' ') : '';
  if (!title || title.length > MOCK_MAX_TITLE_CHARS) {
    return { status: 400, payload: { success: false, message: `title must be a non-empty string of at most ${MOCK_MAX_TITLE_CHARS} characters` } };
  }
  const record = sessions[id];
  if (!record || record.kind !== 'assistant') return { status: 404, payload: { success: false, message: 'Conversation not found' } };
  if (record.runStatus === 'running') {
    return { status: 409, payload: { success: false, message: 'A reply is still being generated for this conversation' } };
  }
  Object.assign(record, { title, customTitle: title });
  return { status: 200, payload: { success: true, id, title } };
}

// POST /chat/conversations/{id}/cancel (chat_handler.cancel_run): the Stop marker; the mock never
// streams server-side, so it is only validated and remembered.
const MOCK_RUN_ID = /^[A-Za-z0-9_-]{1,128}$/;
const mockRunCancels = {};
function cancelAssistantRun(id, body) {
  if (!MOCK_SESSION_ID.test(id)) return { status: 404, payload: { success: false, message: 'Conversation not found' } };
  const runId = body && typeof body === 'object' ? body.runId : undefined;
  if (typeof runId !== 'string' || !MOCK_RUN_ID.test(runId)) return { status: 400, payload: { success: false, message: 'runId must be a run id' } };
  mockRunCancels[id] = runId;
  return { status: 200, payload: { success: true, id, runId } };
}

function sessionDetail(record) {
  return {
    id: record.id, title: record.title, customTitle: record.customTitle ?? null, kind: record.kind, messages: record.messages,
    page: record.page ?? null, pendingInterrupts: record.pendingInterrupts ?? [],
    createdAt: record.createdAt ?? null, updatedAt: record.updatedAt,
    // Server-side run state (the stream Lambda's save); the mock never streams server-side.
    runStatus: record.runStatus ?? null, runId: record.runId ?? null, revision: record.revision ?? 0,
  };
}

function saveAssistantSession(proxy, body, sessions) {
  if (!body || typeof body !== 'object') return { status: 400, payload: { success: false, message: 'Request body must be a JSON object' } };
  if (body.kind !== 'assistant') return { status: 400, payload: { success: false, message: "kind must be 'assistant'" } };
  if (typeof body.id !== 'string' || !MOCK_SESSION_ID.test(body.id) || body.id !== proxy) {
    return { status: 400, payload: { success: false, message: 'id must match the path and ^[A-Za-z0-9_-]{1,64}$' } };
  }
  if (JSON.stringify(body).length > MOCK_SESSION_MAX_BYTES) {
    return { status: 413, payload: { success: false, message: 'Conversation is too large to save; start a new conversation' } };
  }
  const now = new Date().toISOString();
  const existing = sessions[body.id];
  // chat_handler: a save never overwrites a newer server revision.
  if ((existing?.revision ?? 0) > (Number.isInteger(body.baseRevision) ? body.baseRevision : 0)) {
    return { status: 409, payload: { success: false, message: 'The conversation has a newer saved revision; reload it first' } };
  }
  sessions[body.id] = {
    id: body.id, kind: 'assistant',
    // A renamed conversation keeps its name (chat_handler carries custom_title over).
    title: existing?.customTitle ?? (typeof body.title === 'string' && body.title.trim() ? body.title.trim() : 'New conversation'),
    customTitle: existing?.customTitle ?? null,
    messages: Array.isArray(body.messages) ? body.messages : [],
    page: body.page && typeof body.page === 'object' ? body.page : null,
    pendingInterrupts: Array.isArray(body.pendingInterrupts) ? body.pendingInterrupts : [],
    createdAt: existing?.createdAt ?? (typeof body.createdAt === 'string' ? body.createdAt : now),
    updatedAt: now,
    revision: existing?.revision ?? 0,
  };
  return { status: 200, payload: { success: true, id: body.id, updatedAt: now, revision: existing?.revision ?? 0 } };
}

function handleAssistantSessions(req, res, proxy, searchParams) {
  const sessions = sessionsOf(req);
  if (req.method === 'GET' && proxy === '_list') {
    const kind = searchParams.get('kind');
    const records = Object.values(sessions).filter((r) => !kind || r.kind === kind);
    records.sort((a, b) => (b.updatedAt ?? '').localeCompare(a.updatedAt ?? ''));
    sendJson(res, 200, { conversations: records.map(sessionSummary) });
    return;
  }
  if (req.method === 'GET') {
    const record = sessions[proxy];
    res.writeHead(record ? 200 : 404);
    res.end(JSON.stringify(record ? sessionDetail(record) : { success: false, message: `Conversation ${proxy} not found` }));
    return;
  }
  if (req.method === 'POST') {
    collectJson(req, res, (body) => {
      const result = saveAssistantSession(proxy, body, sessions);
      res.writeHead(result.status);
      res.end(JSON.stringify(result.payload));
    });
    return;
  }
  if (req.method === 'DELETE') {
    delete sessions[proxy];
    sendJson(res, 200, { success: true });
    return;
  }
  sendJson(res, 405, { success: false, error: 'Method not allowed' });
}

// --- memory & company context mocks ---
// Company context, my context, design system, user flags and memory. Stateful
// for the life of the process, in the real wire shapes. The mock caller is
// `admin-demo` (an admin AND memory reviewer). A deliberately sparse legacy
// memory row (no supporters/sources/retention) keeps the Zod normalizers
// exercised. Start with MOCK_MEMORY_NON_CURATOR=1 to see the non-curator UI
// (GET /memory/review answers 403, company adds land as `proposed`).
const MOCK_MEMORY_CALLER = 'admin-demo';
const MOCK_MEMORY_CURATOR = process.env.MOCK_MEMORY_NON_CURATOR !== '1';
const mockUserFlags = new Map([['admin-demo', { fallback_owner: true, memory_reviewer: true }]]);
const userFlagsOf = (username) => ({ fallback_owner: false, memory_reviewer: false, ...mockUserFlags.get(username) });
// Ways of working with AI (users_handler / shared/ai_mode.py). No entry = AI-driven, the default.
// viewer-demo starts Human-driven with PRD unlocked so the admin panel shows every control.
const AI_MODE_NAMES = ['human_driven', 'ai_assisted', 'ai_driven'];
const mockAiModes = new Map([['viewer-demo', { mode: 'human_driven', ai_writing_prfaq: false, ai_writing_prd: true }]]);
const aiModeOf = (username) => ({ mode: 'ai_driven', ai_writing_prfaq: false, ai_writing_prd: false, ...mockAiModes.get(username) });

const deploymentCompanyContext = {
  vision: '## Where we are going\n\nBe the **most trusted** place to buy everyday essentials — fast delivery, fair prices, zero surprises.',
  objectives: [
    { id: 'obj_delivery', title: 'Cut late deliveries in half', description: 'Late deliveries are the top complaint category.', horizon: 'quarter' },
    { id: 'obj_nps', title: 'NPS above 50', description: '', horizon: 'date', due: '2027-06-30' },
    { id: 'obj_trust', title: 'Be the most trusted brand in the category', description: 'Long-term.', horizon: 'long' },
  ],
  updated_at: daysAgo(2),
  updated_by_username: 'admin-demo',
};
let mockMyContext = {
  objectives: [
    { id: 'pobj_1', title: 'Ship the returns redesign', description: 'Returns friction shows up in reviews weekly.', due: '2026-12-15', kpis: [{ name: 'Return-related complaints', target: '-30', unit: '%' }] },
  ],
};
const deploymentDesignSystem = {
  tokens: {
    colors: [{ name: 'primary', value: '#8e48ff' }, { name: 'surface', value: '#19161d' }, { name: 'not-a-color', value: 'brand purple' }],
    typography: [{ role: 'body', family: 'Space Grotesk', size: '14px', weight: 400 }, { role: 'heading', family: 'Space Grotesk', size: '24px', weight: '700' }],
    spacing: [{ name: 'md', value: '16px' }],
    radius: [{ name: 'card', value: '12px' }],
  },
  guidelines: '- One primary action per screen\n- Never use red for anything but errors',
  components: INITIAL_COMPONENTS,
  references: [
    // Read references with an `extracted_design` (mock-design-extract.js): a live website and a GitHub repo.
    WEBSITE_REFERENCE,
    GITHUB_REFERENCE,
    { id: 'ref_figma', kind: 'figma', title: 'Checkout redesign', url: 'https://www.figma.com/file/example', status: 'ready', extracted_summary: 'Purple primary, generous whitespace, 12px radius cards, Space Grotesk throughout.' },
    { id: 'ref_shot', kind: 'screenshot', title: 'Current home page', s3_key: 'company-context/design/ref_shot.png', status: 'pending' },
    // Wire shape of a failed fetch (design_references.record_outcome): status 'error' + a user-safe reason.
    { id: 'ref_github', kind: 'github', title: 'Design tokens repo', url: 'https://github.com/example/design-tokens', status: 'error', error: 'GitHub could not find it (or the token cannot see it)' },
  ],
  integrations: { figma: false, github: true },
  updated_at: daysAgo(5),
};

const deploymentMemories = [
  { memory_id: 'mem_c1', scope: 'company', status: 'active', kind: 'customer', statement: 'Customers compare delivery promises across retailers before checkout.', categories: ['delivery'], confidence: 0.9, source_kind: 'extracted', supporters: 4, sources: [{ type: 'session', ref: 'sess_1', at: daysAgo(3) }], created_at: daysAgo(20), last_reinforced_at: daysAgo(3), retention: 'decay', conflicts_with: [], tombstoned: false },
  { memory_id: 'mem_c2', scope: 'company', status: 'active', kind: 'product', statement: 'Express shipping is available in all regions.', categories: [], confidence: 1, source_kind: 'user_explicit', supporters: 6, sources: [], created_at: daysAgo(60), retention: 'long_term', conflicts_with: ['mem_c3'], tombstoned: false },
  { memory_id: 'mem_c3', scope: 'company', status: 'conflict', kind: 'product', statement: 'Express shipping is not offered in the northern region any more.', categories: ['delivery'], confidence: 0.85, source_kind: 'extracted', supporters: 2, sources: [{ type: 'session', ref: 'sess_9', at: daysAgo(1) }], created_at: daysAgo(1), retention: 'decay', conflicts_with: ['mem_c2'], tombstoned: false },
  { memory_id: 'mem_c4', scope: 'company', status: 'proposed', kind: 'strategy', statement: 'Prioritise fixes that reduce support contacts.', categories: [], confidence: 0.82, source_kind: 'agent', supporters: 1, sources: [{ type: 'agent_run', ref: 'ar_1', at: daysAgo(2) }], created_at: daysAgo(2), retention: 'decay', conflicts_with: [], tombstoned: false },
  // Sparse legacy row: only identity + statement.
  { memory_id: 'mem_c5', scope: 'company', statement: 'Packaging feedback spikes after holidays.' },
  { memory_id: 'mem_p1', scope: 'personal', owner: MOCK_MEMORY_CALLER, status: 'active', kind: 'working_style', statement: 'Prefers short answers with a bullet summary.', categories: [], confidence: 1, source_kind: 'user_explicit', supporters: 1, sources: [], created_at: daysAgo(10), retention: 'long_term', conflicts_with: [], tombstoned: false },
  { memory_id: 'mem_p2', scope: 'personal', owner: MOCK_MEMORY_CALLER, status: 'archived', kind: 'objective', statement: 'Focus on the Q3 returns project.', categories: [], confidence: 0.9, source_kind: 'extracted', supporters: 1, sources: [], created_at: daysAgo(120), retention: 'dated', expires_at: daysAgo(5), conflicts_with: [], tombstoned: true },
];

/**
 * A place's memories (with the ids the caller already +1'd and its imports), company context and design system:
 * the deployment's, or a workspace's own once its data is its own (mock-own-data.js), which starts empty. `place` is
 * the workspace's id ('' the deployment's): a design upload's URL names it, the browser's PUT carrying no header.
 */
function freshContext(place) {
  return {
    place, memories: [], confirmed: new Set(), imports: new Map(), companyContext: { vision: '', objectives: [] },
    designSystem: {
      tokens: { colors: [], typography: [], spacing: [], radius: [] }, guidelines: '', components: [], references: [],
      integrations: { figma: false, github: false }, updated_at: null,
    },
  };
}
const deploymentContext = {
  place: '', memories: deploymentMemories, confirmed: new Set(), imports: new Map(),
  companyContext: deploymentCompanyContext, designSystem: deploymentDesignSystem,
};
/** The request's place, swapped in by handleMemoryContextRoutes for its routes' synchronous call. */
let context = deploymentContext;
const contextOf = (req) => ownStore(req, 'context', () => freshContext(placeOfRequest(req))) ?? deploymentContext;
/** The place a design upload's URL names (`current`: the deployment's). */
const contextAt = (place) => [deploymentContext, ...everyOwnStore('context')].find((c) => (c.place || 'current') === place);

function publicMemory({ owner, ...memory }) {
  return memory;
}

function visibleMemories(scope) {
  return context.memories.filter((m) => m.scope === scope && (scope === 'company' || m.owner === MOCK_MEMORY_CALLER));
}

const MEMORY_PAGE_SIZE = 5;

function listMockMemories(params) {
  const scope = params.get('scope') === 'personal' ? 'personal' : 'company';
  const q = (params.get('q') || '').toLowerCase();
  const status = params.get('status');
  const kind = params.get('kind');
  const matches = visibleMemories(scope).filter((m) =>
    (!q || m.statement.toLowerCase().includes(q))
    && (!status || (m.status ?? 'active') === status)
    && (!kind || (m.kind ?? 'other') === kind));
  const start = Number(params.get('cursor') || 0);
  const page = matches.slice(start, start + MEMORY_PAGE_SIZE);
  const next = start + MEMORY_PAGE_SIZE < matches.length ? String(start + MEMORY_PAGE_SIZE) : undefined;
  return [200, { items: page.map(publicMemory), ...(next ? { next_cursor: next } : {}) }];
}

function canWriteMemory(memory) {
  return memory.scope === 'personal' ? memory.owner === MOCK_MEMORY_CALLER : MOCK_MEMORY_CURATOR;
}

function addMockMemory(body) {
  const statement = typeof body?.statement === 'string' ? body.statement.trim() : '';
  if (!statement || statement.length > 500) return [400, { success: false, error: 'statement must be 1–500 characters' }];
  const scope = body.scope === 'company' ? 'company' : 'personal';
  const memory = {
    memory_id: nextMockId('mem'), scope, owner: scope === 'personal' ? MOCK_MEMORY_CALLER : undefined,
    status: scope === 'company' && !MOCK_MEMORY_CURATOR ? 'proposed' : 'active',
    kind: body.kind || 'other', statement, categories: [], confidence: 1, source_kind: 'user_explicit',
    supporters: 1, sources: [], created_at: new Date().toISOString(), retention: body.retention || 'decay',
    ...(body.expires_at ? { expires_at: body.expires_at } : {}), conflicts_with: [], tombstoned: false,
  };
  context.memories.unshift(memory);
  return [201, { memory: publicMemory(memory) }];
}

function mockMemoryAction(memory, action) {
  if (action === 'confirm') {
    // Like memory_handler.confirm_memory: `counted` is false when the caller already backs it.
    const counted = !context.confirmed.has(memory.memory_id);
    if (counted) {
      context.confirmed.add(memory.memory_id);
      memory.supporters = (memory.supporters ?? 0) + 1;
    }
    memory.last_reinforced_at = new Date().toISOString();
    return [200, { memory: publicMemory(memory), counted }];
  }
  if (!canWriteMemory(memory)) return [403, { success: false, error: 'Not allowed' }];
  if (action === 'forget') Object.assign(memory, { status: 'archived', tombstoned: true });
  if (action === 'restore') Object.assign(memory, { status: 'active', tombstoned: false });
  return [200, { memory: publicMemory(memory) }];
}

function mergeMockMemories(body) {
  const ids = Array.isArray(body?.ids) ? body.ids : [];
  const items = context.memories.filter((m) => ids.includes(m.memory_id));
  if (items.length < 2 || !body.statement) return [400, { success: false, error: 'ids (2+) and statement required' }];
  if (!items.every(canWriteMemory)) return [403, { success: false, error: 'Not allowed' }];
  items.forEach((m) => Object.assign(m, { status: 'archived' }));
  const merged = { ...items[0], memory_id: nextMockId('mem'), statement: body.statement, status: 'active', supporters: items.reduce((n, m) => n + (m.supporters ?? 1), 0), source_kind: 'user_explicit', conflicts_with: [], created_at: new Date().toISOString() };
  context.memories.unshift(merged);
  return [200, { memory: publicMemory(merged) }];
}

function mockReviewEntries() {
  const byId = new Map(context.memories.map((m) => [m.memory_id, m]));
  return context.memories
    .filter((m) => m.scope === 'company' && (m.status === 'proposed' || m.status === 'conflict'))
    .map((m) => {
      const conflicts = (m.conflicts_with || []).map((id) => byId.get(id)).filter(Boolean).map(publicMemory);
      const supportedMore = conflicts[0] && (conflicts[0].supporters ?? 0) > (m.supporters ?? 0);
      // memory_handler._review_entry's wire shape: {memory, linked, suggestion}, the
      // suggestion naming its winner (memory_policy.suggest_resolution).
      return {
        memory: publicMemory(m),
        linked: conflicts,
        suggestion: conflicts.length
          ? (supportedMore
            ? { action: 'keep', winner_id: conflicts[0].memory_id, reason: 'More people support the existing memory; the new claim may be regional.' }
            : { action: 'keep', winner_id: m.memory_id, reason: 'The new claim is better supported.' })
          : { action: 'keep', winner_id: m.memory_id, reason: 'No conflicting memory; accepting makes it live.' },
      };
    });
}

function resolveMockMemory(memory, body) {
  const action = body?.action;
  const other = context.memories.find((m) => (memory.conflicts_with || []).includes(m.memory_id));
  const settle = (m) => Object.assign(m, { status: 'active', conflicts_with: [] });
  // As memory_handler.resolve_review: keep → winner_id wins (default: this one);
  // replace → THIS one wins (optionally reworded); the losers are archived.
  const keep = (winner) => {
    const loser = winner === memory ? other : memory;
    settle(winner);
    if (loser) loser.status = 'archived';
  };
  if (action === 'keep_both') { settle(memory); if (other) settle(other); }
  else if (action === 'keep') {
    const winner = !body.winner_id || body.winner_id === memory.memory_id ? memory : (other?.memory_id === body.winner_id ? other : null);
    if (!winner) return [400, { success: false, error: 'winner_id must be this memory or one it conflicts with' }];
    keep(winner);
  }
  else if (action === 'replace') { if (body.statement) memory.statement = body.statement; keep(memory); }
  else if (action === 'merge' && body.statement) { settle(memory); memory.statement = body.statement; if (other) other.status = 'archived'; }
  else return [400, { success: false, error: 'Unknown resolution' }];
  return [200, { success: true }];
}

function createMockMemoryImport(body) {
  const content = typeof body?.content === 'string' ? body.content : '';
  if (!body?.title || !content.trim() || content.length > 200000) return [400, { success: false, error: 'title and content (≤ 200k chars) required' }];
  const importId = nextMockId('imp');
  context.imports.set(importId, { polls: 0, record: { import_id: importId, title: body.title, ...(body.url ? { url: body.url } : {}), status: 'queued', created_at: new Date().toISOString(), memories_created: 0 } });
  return [202, { import_id: importId }];
}

function pollMockMemoryImport(importId) {
  const entry = context.imports.get(importId);
  if (!entry) return [404, { success: false, error: 'Import not found' }];
  entry.polls += 1;
  if (entry.polls === 1) entry.record.status = 'processing';
  if (entry.polls >= 3 && entry.record.status === 'processing') {
    Object.assign(entry.record, { status: 'completed', memories_created: 2 });
    context.memories.unshift({ memory_id: nextMockId('mem'), scope: 'company', status: 'active', kind: 'customer', statement: `Learned from "${entry.record.title}": shoppers want clearer delivery dates.`, categories: [], confidence: 0.86, source_kind: 'import', supporters: 1, sources: [{ type: 'import', ref: importId, at: new Date().toISOString() }], created_at: new Date().toISOString(), retention: 'decay', conflicts_with: [], tombstoned: false });
  }
  return [200, entry.record];
}

function routeMemoryItem(req, url, body) {
  const match = url.pathname.match(/^\/memory\/([^/]+)(?:\/(confirm|forget|restore))?$/);
  if (!match) return null;
  const memory = context.memories.find((m) => m.memory_id === decodeURIComponent(match[1]));
  if (!memory || (memory.scope === 'personal' && memory.owner !== MOCK_MEMORY_CALLER)) return [404, { success: false, error: 'Memory not found' }];
  if (req.method === 'POST' && match[2]) return mockMemoryAction(memory, match[2]);
  if (req.method === 'PUT' && !match[2]) {
    if (!canWriteMemory(memory)) return [403, { success: false, error: 'Not allowed' }];
    if (typeof body?.statement === 'string' && body.statement.trim()) memory.statement = body.statement.trim();
    if (body?.kind) memory.kind = body.kind;
    return [200, { memory: publicMemory(memory) }];
  }
  return [405, { success: false, error: 'Method not allowed' }];
}

function routeMemory(req, url, body) {
  const key = `${req.method} ${url.pathname}`;
  if (key === 'GET /memory') return listMockMemories(url.searchParams);
  if (key === 'POST /memory') return addMockMemory(body);
  if (key === 'POST /memory/merge') return mergeMockMemories(body);
  const curatorOnly = url.pathname.startsWith('/memory/review') || url.pathname.startsWith('/memory/imports');
  if (curatorOnly && !MOCK_MEMORY_CURATOR) return [403, { success: false, error: 'Admins and memory reviewers only' }];
  if (key === 'GET /memory/review') return [200, { items: mockReviewEntries() }];
  const resolveMatch = url.pathname.match(/^\/memory\/review\/([^/]+)\/resolve$/);
  if (resolveMatch && req.method === 'POST') {
    const memory = context.memories.find((m) => m.memory_id === decodeURIComponent(resolveMatch[1]));
    return memory ? resolveMockMemory(memory, body) : [404, { success: false, error: 'Memory not found' }];
  }
  if (key === 'POST /memory/imports') return createMockMemoryImport(body);
  const importMatch = url.pathname.match(/^\/memory\/imports\/([^/]+)$/);
  if (importMatch && req.method === 'GET') return pollMockMemoryImport(decodeURIComponent(importMatch[1]));
  return routeMemoryItem(req, url, body);
}

function saveCompanyContext(body) {
  const vision = typeof body?.vision === 'string' ? body.vision : '';
  const objectives = Array.isArray(body?.objectives) ? body.objectives : null;
  if (vision.length > 20000 || !objectives || objectives.length > 50) return [400, { success: false, error: 'vision ≤ 20k chars, ≤ 50 objectives' }];
  context.companyContext = { vision, objectives, updated_at: new Date().toISOString(), updated_by_username: MOCK_MEMORY_CALLER };
  return [200, context.companyContext];
}

function addDesignReference(req, body) {
  const kind = body?.kind;
  if (!['website', 'screenshot', 'html', 'figma', 'github'].includes(kind) || !body.title) return [400, { success: false, error: 'kind and title required' }];
  const isUpload = kind === 'screenshot' || kind === 'html';
  if (!isUpload && !/^https:\/\//.test(body.url || '')) return [400, { success: false, error: 'https url required' }];
  const duplicate = isUpload ? null : duplicateMockReference(context.designSystem.references, body.url);
  if (duplicate) return [409, { success: false, error: `This address is already a design reference: "${duplicate.title}". Use Fetch again on it instead of adding it twice` }];
  // The API writes 'pending' until the worker records ready / error (there is no 'processing').
  const reference = { id: nextMockId('ref'), kind, title: body.title, ...(isUpload ? { s3_key: `company-context/design/${kind}` } : { url: body.url }), status: 'pending' };
  context.designSystem.references.push(reference);
  return [201, { reference, ...(isUpload ? { upload: { url: `http://${req.headers.host}/mock-design-upload/ref/${reference.id}?place=${context.place || 'current'}`, headers: { 'Content-Type': body.content_type || 'application/octet-stream' } } } : {}) }];
}

function routeDesignReference(req, url) {
  const match = url.pathname.match(/^\/settings\/design-system\/references\/([^/]+)(\/refresh)?$/);
  if (!match) return null;
  const reference = context.designSystem.references.find((r) => r.id === decodeURIComponent(match[1]));
  if (!reference) return [404, { success: false, error: 'Reference not found' }];
  if (req.method === 'DELETE' && !match[2]) { reference.status = 'archived'; return [200, { reference }]; }
  if (req.method === 'POST' && match[2]) {
    // An upload's refresh is its upload-complete call (settings_handler.py `_require_uploaded`): no file, a 409 and
    // the reference failed with the reason; nothing is read.
    const isUpload = reference.kind === 'screenshot' || reference.kind === 'html';
    if (isUpload && !reference.uploaded) {
      const error = 'The file did not arrive; add the reference again';
      Object.assign(reference, { status: 'error', error });
      return [409, { success: false, error, code: 'not_uploaded' }];
    }
    // Re-read: back to pending until the worker records the outcome (the next GETs, mock-design-extract.js).
    Object.assign(reference, { status: 'pending', error: undefined, reading: true });
    return [202, { reference }];
  }
  return [405, { success: false, error: 'Method not allowed' }];
}

function routeDesignSystem(req, url, body) {
  const key = `${req.method} ${url.pathname}`;
  if (key === 'GET /settings/design-system') return [200, publicDesignSystem(context.designSystem, req.headers.host)];
  const extract = routeDesignExtract(req, url, context.designSystem);
  if (extract) return extract;
  if (key === 'PUT /settings/design-system') {
    const problem = body?.components === undefined ? null : componentsProblem(body.components);
    if (problem) return [400, { success: false, error: problem }];
    if (body?.components) context.designSystem.components = body.components;
    if (body?.tokens) context.designSystem.tokens = body.tokens;
    if (typeof body?.guidelines === 'string') context.designSystem.guidelines = body.guidelines;
    const logoUrl = draftedLogoUrl(body?.logo_id);
    if (logoUrl === null) return [400, { success: false, error: 'logo_id: that logo file was not found; use the logo again' }];
    if (logoUrl) context.designSystem.logo_url = logoUrl;
    context.designSystem.updated_at = new Date().toISOString();
    return [200, publicDesignSystem(context.designSystem, req.headers.host)];
  }
  if (key === 'POST /settings/design-system/references') return addDesignReference(req, body);
  if (key === 'POST /settings/design-system/logo') {
    return [200, { upload: { url: `http://${req.headers.host}/mock-design-upload/logo/${context.place || 'current'}`, headers: { 'Content-Type': body?.content_type || 'image/png' } } }];
  }
  if (key === 'PUT /settings/design-system/integrations') {
    // Write-only: tokens are dropped on the floor; only "configured" is kept.
    if (body?.figma_token) context.designSystem.integrations.figma = true;
    if (body?.github_token) context.designSystem.integrations.github = true;
    return [200, { integrations: context.designSystem.integrations }];
  }
  return routeDesignReference(req, url);
}

function routeContextAndFlags(req, url, body) {
  const key = `${req.method} ${url.pathname}`;
  if (key === 'GET /settings/company-context') return [200, context.companyContext];
  if (key === 'PUT /settings/company-context') return saveCompanyContext(body);
  if (key === 'GET /settings/my-context') return [200, mockMyContext];
  if (key === 'PUT /settings/my-context') {
    if (!Array.isArray(body?.objectives)) return [400, { success: false, error: 'objectives required' }];
    mockMyContext = { objectives: body.objectives };
    return [200, mockMyContext];
  }
  if (key === 'GET /users') {
    const listed = handlers['GET /users']();
    return [200, { ...listed, users: listed.users.map((u) => ({ ...u, flags: userFlagsOf(u.username), ai_mode: aiModeOf(u.username) })) }];
  }
  if (key === 'GET /users/me/ai-mode') return [200, { success: true, ai_mode: aiModeOf(MOCK_MEMORY_CALLER) }];
  if (key === 'PUT /users/me/ai-mode') return setMyMockAiMode(body);
  const flagsMatch = url.pathname.match(/^\/users\/([^/]+)\/flags$/);
  if (flagsMatch && req.method === 'PUT') return setMockUserFlags(decodeURIComponent(flagsMatch[1]), body);
  if (url.pathname.startsWith('/settings/design-system')) return routeDesignSystem(req, url, body);
  return url.pathname.startsWith('/memory') ? routeMemory(req, url, body) : null;
}

/** The way-of-working half of PUT /users/{username}/flags: [error] or the new mode (null when untouched). */
function setMockAiMode(username, body) {
  const fields = ['ai_mode', 'ai_writing_prfaq', 'ai_writing_prd'].filter((f) => body && f in body);
  if (fields.length === 0) return [null, null];
  if ('ai_mode' in body && !AI_MODE_NAMES.includes(body.ai_mode)) {
    return [[400, { success: false, error: `ai_mode must be one of: ${AI_MODE_NAMES.join(', ')}` }], null];
  }
  for (const f of ['ai_writing_prfaq', 'ai_writing_prd']) {
    if (f in body && typeof body[f] !== 'boolean') return [[400, { success: false, error: `${f} must be a boolean` }], null];
  }
  const current = aiModeOf(username);
  const next = {
    mode: body.ai_mode ?? current.mode,
    ai_writing_prfaq: body.ai_writing_prfaq ?? current.ai_writing_prfaq,
    ai_writing_prd: body.ai_writing_prd ?? current.ai_writing_prd,
  };
  mockAiModes.set(username, next);
  return [null, next];
}

/** PUT /users/me/ai-mode (7.50.02): `{ai_mode}`, the caller's own way of working, never another person's. */
function setMyMockAiMode(body) {
  if (!body || Object.keys(body).join() !== 'ai_mode') return [400, { success: false, error: 'the body is {ai_mode}' }];
  const [modeError, aiMode] = setMockAiMode(MOCK_MEMORY_CALLER, body);
  if (modeError) return modeError;
  return [200, { success: true, ai_mode: { ...aiMode, saved: true } }];
}

function setMockUserFlags(username, body) {
  const user = mockUsers.find((u) => u.username === username);
  if (!user) return [404, { success: false, error: 'User not found' }];
  const [modeError, aiMode] = setMockAiMode(username, body);
  if (modeError) return modeError;
  if (aiMode && typeof body?.memory_reviewer !== 'boolean' && typeof body?.fallback_owner !== 'boolean') {
    return [200, { success: true, username, ai_mode: aiMode }];
  }
  const next = userFlagsOf(username);
  if (typeof body?.memory_reviewer === 'boolean') next.memory_reviewer = body.memory_reviewer;
  if (typeof body?.fallback_owner === 'boolean') {
    if (body.fallback_owner && !user.groups.includes('admins')) return [400, { success: false, error: 'Only admins may be the fallback owner' }];
    // At most one fallback owner: setting it clears whoever had it.
    if (body.fallback_owner) for (const [name, flags] of mockUserFlags) mockUserFlags.set(name, { ...flags, fallback_owner: false });
    next.fallback_owner = body.fallback_owner;
  }
  mockUserFlags.set(username, next);
  return [200, { success: true, username, flags: next, ...(aiMode ? { ai_mode: aiMode } : {}) }];
}

const MEMORY_CONTEXT_ROUTE = /^\/(settings\/(company-context|my-context|design-system(\/.*)?)|memory(\/.*)?|users|users\/me\/ai-mode|users\/[^/]+\/flags)$/;

function handleMemoryContextRoutes(req, res, url, send) {
  if (serveMockLogo(req, res, url)) return true;
  const uploadMatch = url.pathname.match(/^\/mock-design-upload\/(ref|logo)\/([^/]+)$/);
  if (uploadMatch && req.method === 'PUT') {
    req.on('data', () => {});
    req.on('end', () => {
      const place = contextAt(uploadMatch[1] === 'logo' ? uploadMatch[2] : url.searchParams.get('place') ?? 'current') ?? deploymentContext;
      if (uploadMatch[1] === 'logo') place.designSystem.logo_url = '/kiro-ghost.svg';
      const reference = place.designSystem.references.find((r) => r.id === uploadMatch[2]);
      // The file landed; the read starts only with the upload-complete call (POST …/refresh), as on the API.
      if (reference) reference.uploaded = true;
      send(200, { success: true });
    });
    return true;
  }
  if (!MEMORY_CONTEXT_ROUTE.test(url.pathname)) return false;
  if (url.pathname === '/users' && req.method !== 'GET') return false;
  collectJson(req, res, (body) => {
    context = contextOf(req);
    const result = routeContextAndFlags(req, url, body) ?? [405, { success: false, error: 'Method not allowed' }];
    send(result[0], result[1]);
  });
  return true;
}
// --- end memory & company context mocks ---

// --- agents & workflows mocks ---
// Autonomous agents, the workflow library (with revisions) and agent runs, in
// the agents_handler.py wire shapes. Stateful for the life of the process. The
// caller is `admin-demo` (MOCK_CALLER); start with MOCK_AGENTS_NON_ADMIN=1 to
// see the read-only UI (every write answers 403). The sparse legacy agent
// (no stats/budget/models/personas/output) keeps the Zod normalizers exercised
// — don't "fix" it. A run advances ONE workflow step per events poll and
// completes after its last step, so the run timeline can be watched live.
const MOCK_AGENTS_ADMIN = process.env.MOCK_AGENTS_NON_ADMIN !== '1';
const AGENTS_FORBIDDEN = [403, { success: false, error: 'Admin access required' }];
// The default engineering flows: the orchestration bundle's, as the agents API lists them
// (lambda/shared/engineering_templates.py reads its Lambda copy).
const ENGINEERING_TEMPLATES = JSON.parse(
  readFileSync(new URL('../templates/orchestration/bundle.json', import.meta.url), 'utf8'),
).flows.map(({ template_id, name, description, definition }) => ({ template_id, name, description, definition }));
const AGENT_NOT_FOUND = [404, { success: false, error: 'Agent not found' }];
const RUN_NOT_FOUND = [404, { success: false, error: 'Run not found' }];
const WORKFLOW_NOT_FOUND = [404, { success: false, error: 'Workflow not found' }];
const AGENT_EDITABLE_FIELDS = ['name', 'description', 'enabled', 'owner_sub', 'scope', 'instructions', 'personas', 'triggers', 'models', 'output', 'workflow_id', 'budget', 'engineering', 'gate_decider'];
// (8.00.00) Who decides at a run's gate (shared/gate_decider.py): a workflow's and an agent's (null = its workflow's).
const GATE_DECIDERS = ['human', 'ai', 'ai_then_human'];
// The engineering agents' seeded flows (lambda/shared/agent_seed.py): each with a $50 monthly budget.
const BUG_FIXER_FLOW_ID = 'wf_b0f1e2d3c4a5';
const ISSUE_TRIAGE_FLOW_ID = 'wf_17a9e5c3b2d0';
const FEATURE_BUILDER_FLOW_ID = 'wf_fe4b1d2c3a5e';
// (8.00.00) A saved PR review flow, from its template: an automation's Run another flow lists it, and refuses it.
const PR_REVIEW_FLOW_ID = 'wf_9c1d2e3f4a5b';
const SEEDED_MONTHLY_BUDGET_USD = 50;
const NOT_SET_UP = "set the agent up first: its repository connection, its language and its flow's monthly budget (Agents → Connections adds a connection)";
const WORKFLOW_NODE_TYPES = new Set([
  'start', 'aggregate_reviews', 'select_or_create_project', 'select_personas', 'generate_personas',
  'deep_research', 'write_prfaq', 'write_prd', 'persona_review', 'revise_document', 'build_prototype',
  'collect_prototype_feedback', 'revise_prototype', 'final_review', 'duplicate_document', 'handoff', 'custom_llm', 'end',
]);
// An engineering flow (voc-workflow/2): start, end and these steps (lambda/shared/workflow_engineering.py).
const ENGINEERING_NODE_TYPES = new Set([
  'start', 'agent', 'map', 'reduce', 'board', 'quality_gate', 'plan_check', 'learning_loop', 'self_improvement', 'memory',
  'call_flow', 'stop_at_pr', 'end',
]);
const WORKFLOW_SCHEMAS = new Set(['voc-workflow/1', 'voc-workflow/2']);
const WORKFLOW_ELEMENT_ID = /^[A-Za-z0-9_-]{1,64}$/;
const WORKFLOW_MAX_NODES = 60;
const ACTIVE_RUN_STATUSES = new Set(['queued', 'running']);

const mockHex = (n) => Array.from({ length: n }, () => Math.floor(Math.random() * 16).toString(16)).join('');
const mockRunId = (at = Date.now()) => `ar_${at.toString(16).padStart(12, '0')}${mockHex(4)}`;
const isPlainObject = (value) => typeof value === 'object' && value !== null && !Array.isArray(value);
const slugifyWorkflow = (name) => String(name).toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '').slice(0, 60) || 'workflow';

// ── Workflow definitions ──
const wfNode = (id, type, title, [column, row], data = {}) => ({ id, type, position: { x: column * 280, y: row * 140 }, data: { title, params: {}, ...data } });
const wfEdge = (source, target, label) => ({ id: `e_${source}__${target}`, source, target, ...(label ? { label } : {}) });

function defaultWorkflowDefinition() {
  return {
    schema: 'voc-workflow/1',
    name: 'Reviews → Prototype',
    description: 'Aggregate the reviews in scope, choose or create the project, pick personas, write a PR/FAQ until the personas agree, build a prototype, review it with the personas, then a final review and hand-off.',
    // (8.00.00) the built-in lets the AI judge decide at its gates (shared/workflow_schema.py default_template)
    gate_decider: 'ai',
    nodes: [
      wfNode('start', 'start', 'Start', [1, 0]),
      wfNode('aggregate', 'aggregate_reviews', 'Aggregate reviews in scope', [1, 1], { role: 'worker', instructions: 'Group the reviews since the last run into the top problems. Cite review ids.' }),
      wfNode('project', 'select_or_create_project', 'Choose or create the project', [1, 2], { role: 'orchestrator' }),
      wfNode('personas', 'select_personas', 'Select personas', [1, 3], { role: 'orchestrator' }),
      wfNode('prfaq', 'write_prfaq', 'Write the PR/FAQ', [1, 4], { role: 'worker' }),
      wfNode('prfaq_review', 'persona_review', 'Persona review of the PR/FAQ', [1, 5], { role: 'persona', params: { target: 'prfaq' } }),
      wfNode('prfaq_revise', 'revise_document', 'Revise the PR/FAQ', [2, 5], { role: 'worker', params: { target: 'prfaq' } }),
      wfNode('prototype', 'build_prototype', 'Build the prototype', [1, 6], { role: 'worker', instructions: "Follow the company design system's tokens and guidelines." }),
      wfNode('prototype_review', 'persona_review', 'Persona review of the prototype', [1, 7], { role: 'persona', params: { target: 'prototype' } }),
      wfNode('final_review', 'final_review', 'Final review', [1, 8], { role: 'reviewer' }),
      wfNode('handoff', 'handoff', 'Hand off to the owner', [1, 9], { role: 'orchestrator' }),
      wfNode('end', 'end', 'Done', [1, 10], { params: { status: 'completed' } }),
    ],
    edges: [
      wfEdge('start', 'aggregate'), wfEdge('aggregate', 'project'), wfEdge('project', 'personas'),
      wfEdge('personas', 'prfaq'), wfEdge('prfaq', 'prfaq_review'),
      wfEdge('prfaq_review', 'prfaq_revise', 'not_agreed'), wfEdge('prfaq_revise', 'prfaq_review'),
      wfEdge('prfaq_review', 'prototype', 'agreed'), wfEdge('prototype', 'prototype_review'),
      wfEdge('prototype_review', 'final_review', 'agreed'), wfEdge('final_review', 'handoff', 'pass'),
      wfEdge('handoff', 'end'),
    ],
    loops: [{ node_ids: ['prfaq_review', 'prfaq_revise'], until: 'persona_agreement', max_rounds: 3 }],
  };
}

/** A library workflow derived from the template: PR/FAQ only, no prototype. */
function fastWorkflowDefinition(maxRounds) {
  const base = defaultWorkflowDefinition();
  const dropped = new Set(['prototype', 'prototype_review']);
  return {
    ...base,
    name: 'Reviews → PR/FAQ (fast)',
    description: 'The template without the prototype: PR/FAQ until the personas agree, then hand-off.',
    nodes: base.nodes.filter((n) => !dropped.has(n.id)),
    edges: [
      ...base.edges.filter((e) => !dropped.has(e.source) && !dropped.has(e.target)),
      wfEdge('prfaq_review', 'final_review', 'agreed'),
    ],
    loops: [{ ...base.loops[0], max_rounds: maxRounds }],
  };
}

function checkWorkflowShape(def, add) {
  if (!WORKFLOW_SCHEMAS.has(def.schema)) {
    add("schema must be 'voc-workflow/1' (an agents workflow) or 'voc-workflow/2' (an engineering flow)");
  }
  const stepTypes = def.schema === 'voc-workflow/2' ? ENGINEERING_NODE_TYPES : WORKFLOW_NODE_TYPES;
  if (typeof def.name !== 'string' || !def.name.trim() || def.name.length > 120) add('name must be 1–120 characters');
  if (!Array.isArray(def.nodes) || def.nodes.length === 0) { add('nodes must be a non-empty list'); return null; }
  if (def.nodes.length > WORKFLOW_MAX_NODES) add(`a workflow can have at most ${WORKFLOW_MAX_NODES} steps`);
  if (!Array.isArray(def.edges)) add('edges must be a list');
  if (def.loops !== undefined && !Array.isArray(def.loops)) add('loops must be a list');
  // An engineering flow's monthly budget (workflow_engineering.py budget_of): dollars and cents, 0.01 to 100,000.
  if (def.budget !== undefined && def.budget !== null) {
    const amount = isPlainObject(def.budget) && Object.keys(def.budget).length === 1 ? def.budget.monthly_usd : undefined;
    const cents = typeof amount === 'number' && Number.isFinite(amount) && Math.round(amount * 100) / 100 === amount;
    if (!cents || amount < 0.01 || amount > 100_000) add('budget is {monthly_usd}: what its runs may spend in a month, in dollars and cents from 0.01 to 100,000');
    else if (def.schema !== 'voc-workflow/2') add('only an engineering flow has a budget');
  }
  const types = new Map();
  for (const node of def.nodes) {
    if (!isPlainObject(node) || typeof node.id !== 'string' || !WORKFLOW_ELEMENT_ID.test(node.id)) { add('every step needs an id of 1-64 letters, digits, "_" or "-"'); continue; }
    if (types.has(node.id)) add('two steps share this id', node.id);
    if (!stepTypes.has(node.type)) add(`unknown step type '${String(node.type)}'`, node.id);
    if (!isPlainObject(node.data) || typeof node.data.title !== 'string' || !node.data.title.trim()) add('every step needs a title', node.id);
    types.set(node.id, node.type);
  }
  return types;
}

function reachFrom(startIds, adjacency) {
  const seen = new Set(startIds);
  const queue = [...startIds];
  while (queue.length) for (const next of adjacency.get(queue.shift()) ?? []) if (!seen.has(next)) { seen.add(next); queue.push(next); }
  return seen;
}

function checkWorkflowGraph(def, types, add) {
  const forward = new Map([...types.keys()].map((id) => [id, []]));
  const backward = new Map([...types.keys()].map((id) => [id, []]));
  for (const edge of def.edges) {
    if (!isPlainObject(edge) || !types.has(edge.source) || !types.has(edge.target)) { add('edge connects a step that does not exist', types.has(edge?.source) ? edge.source : undefined); continue; }
    if (types.get(edge.source) === 'end') add('an end step cannot have outgoing arrows', edge.source);
    if (types.get(edge.source) === 'stop_at_pr') add('a stop at PR ends the flow: no arrow leaves it', edge.source);
    if (types.get(edge.target) === 'start') add('the start step cannot have incoming arrows', edge.target);
    if ((edge.label === 'pass' || edge.label === 'fail') && types.get(edge.source) === 'custom_llm') {
      add(`a custom step reports no pass/fail verdict, so its arrows cannot be '${edge.label}' — use a plain arrow`, edge.source);
    }
    forward.get(edge.source).push(edge.target);
    backward.get(edge.target).push(edge.source);
  }
  const starts = [...types].filter(([, type]) => type === 'start').map(([id]) => id);
  // A stop at PR ends an engineering flow too.
  const ends = [...types].filter(([, type]) => type === 'end' || type === 'stop_at_pr').map(([id]) => id);
  if (starts.length !== 1) add('a workflow needs exactly one start step');
  if (ends.length === 0) add('a workflow needs at least one end step');
  if (starts.length !== 1 || ends.length === 0) return;
  const reachable = reachFrom(starts, forward);
  const reachesEnd = reachFrom(ends, backward);
  for (const id of types.keys()) {
    if (!reachable.has(id)) add('this step is not connected to the start', id);
    else if (!reachesEnd.has(id)) add('this step has no path to an end step', id);
  }
}

function checkWorkflowLoops(def, types, add) {
  (def.loops ?? []).forEach((loop, index) => {
    if (!isPlainObject(loop)) { add(`loop ${index + 1} must be an object`); return; }
    if (!Number.isInteger(loop.max_rounds) || loop.max_rounds < 1 || loop.max_rounds > 5) add(`loop ${index + 1}: max_rounds must be a whole number from 1 to 5`);
    if (!['persona_agreement', 'review_pass'].includes(loop.until)) add(`loop ${index + 1}: until must be persona_agreement or review_pass`);
    const members = Array.isArray(loop.node_ids) ? loop.node_ids : [];
    if (members.length === 0) add(`loop ${index + 1} lists no steps`);
    for (const id of members) if (!types.has(id)) add(`loop ${index + 1} lists a step that does not exist`);
  });
}

/** The basic `POST /workflows/validate` rules → [{message, node_id?}]. */
function validateWorkflowDefinition(def) {
  const errors = [];
  const add = (message, nodeId) => errors.push({ message, ...(nodeId ? { node_id: nodeId } : {}) });
  if (!isPlainObject(def)) return [{ message: 'definition must be a JSON object' }];
  const types = checkWorkflowShape(def, add);
  if (!types || errors.length) return errors;
  checkWorkflowGraph(def, types, add);
  checkWorkflowLoops(def, types, add);
  return errors;
}

// ── Workflow library: id → {meta, revisions: [{revision, saved_at, saved_by_username, definition}]} ──
const mockWorkflows = new Map();

function storeMockWorkflow(workflowId, definition, { derivedFrom = null, builtin = false, at = new Date().toISOString() } = {}) {
  const entry = { workflow_id: workflowId, slug: slugifyWorkflow(definition.name), derived_from: derivedFrom, builtin, created_at: builtin ? null : at, revisions: [] };
  entry.revisions.push({ revision: 1, saved_at: builtin ? null : at, saved_by_username: builtin ? null : MOCK_CALLER.username, definition: structuredClone(definition) });
  mockWorkflows.set(workflowId, entry);
  return entry;
}

const currentRevision = (entry) => entry.revisions.at(-1);

/** (7.52.00) Who uses a workflow: the automations that run it and the saved flows whose current revision calls it. */
function mockUsedBy(workflowId) {
  const automations = [...mockAgents.values()]
    .filter((agent) => agent.workflow_id === workflowId && agent.status !== 'archived')
    .map((agent) => ({
      agent_id: agent.agent_id, name: agent.name, kind: agent.engineering ? 'engineering' : 'agents',
      connection: agent.engineering?.connection ?? null, language: agent.engineering?.language ?? null,
    }))
    .sort((a, b) => a.name.toLowerCase().localeCompare(b.name.toLowerCase()));
  const flows = [...mockWorkflows.values()].filter((other) => !other.archived).flatMap((other) => {
    const pins = currentRevision(other).definition.nodes
      .filter((node) => node.type === 'call_flow' && String(node.data?.params?.flow ?? '').startsWith(`${workflowId}@`));
    return pins.map((node) => ({
      workflow_id: other.workflow_id, name: currentRevision(other).definition.name, revision: Number(String(node.data.params.flow).split('@')[1]),
    }));
  });
  return { automations, flows };
}

function workflowView(entry, { withDefinition = true } = {}) {
  const current = currentRevision(entry);
  return {
    used_by: mockUsedBy(entry.workflow_id),
    workflow_id: entry.workflow_id, slug: entry.slug, name: current.definition.name,
    description: current.definition.description ?? '', revision: current.revision,
    derived_from: entry.derived_from, builtin: entry.builtin, created_at: entry.created_at,
    updated_at: current.saved_at, updated_by_username: current.saved_by_username,
    status: entry.archived ? 'archived' : 'active',
    kind: current.definition.schema === 'voc-workflow/2' ? 'engineering' : 'agents',
    monthly_budget_usd: current.definition.budget?.monthly_usd ?? null,
    ...(withDefinition ? { definition: structuredClone(current.definition) } : {}),
  };
}

storeMockWorkflow('wf_default', defaultWorkflowDefinition(), { builtin: true });
// The sample engineering run's flow (mock-engineering-runs.js), so its run monitor draws its graph.
storeMockWorkflow(SAMPLE_FLOW_ID, sampleEngineeringFlow(), { at: daysAgo(3) });
{
  const fast = storeMockWorkflow('wf_3b9e1c0d7a42', fastWorkflowDefinition(2), { derivedFrom: 'wf_default', at: daysAgo(9) });
  fast.revisions.push({ revision: 2, saved_at: daysAgo(2), saved_by_username: 'admin-demo', definition: fastWorkflowDefinition(3) });
}
// The seeded engineering agents' flows, from the default engineering flow templates (agent_seed.py: each its
// automation's flow, named for the agent, with its monthly budget).
for (const [workflowId, templateId, name] of [[BUG_FIXER_FLOW_ID, 'bug-hunt-and-fix', 'Bug fixer workflow'],
  [FEATURE_BUILDER_FLOW_ID, 'feature', 'Feature builder workflow'], [ISSUE_TRIAGE_FLOW_ID, 'issue-triage', 'Issue triage workflow'],
  [PR_REVIEW_FLOW_ID, 'pr-review', 'PR review']]) {
  const template = ENGINEERING_TEMPLATES.find((entry) => entry.template_id === templateId);
  storeMockWorkflow(workflowId, { ...structuredClone(template.definition), name, budget: { monthly_usd: SEEDED_MONTHLY_BUDGET_USD } },
    { at: daysAgo(1) });
}

// ── Agents ──
const emptyAgentStats = () => ({
  runs_total: 0, runs_completed: 0, runs_failed: 0, runs_cancelled: 0, runs_needs_human: 0,
  last_run_at: null, last_run_id: null, last_run_status: null, active_run_id: null,
  scheduled_runs_today: 0, model_calls_this_month: 0, last_skip_reason: null,
});
const defaultAgentFields = () => ({
  description: '', enabled: false, owner_sub: null, scope: { all: true, categories: [], subcategories: [] },
  instructions: '', personas: { fixed: [], allow_generate: true }, triggers: [],
  models: { orchestrator: null, worker: null, reviewer: null, persona: null }, output: { visibility: 'private' },
  workflow_id: 'wf_default', budget: { max_scheduled_runs_per_day: 2, max_model_calls_per_run: 150, monthly_call_cap: 5000 },
  engineering: null, owner_username: null, gate_decider: null,
});
/** A seeded engineering agent (agent_seed.py): disabled, no connection or language yet. */
// (the seeds' issue triggers, 7.50.00: Issue triage's at its triage stage; Bug fixer's and Feature builder's acting on
// an issue once its triage says their kind; Issue triage has no reviews trigger)
// `seed`: the automation it was made from, as GET /agents answers it (8.00.00, shared/agents_store.py agent_view).
const seededEngineeringAgent = (agentId, name, description, feedbackType, workflowId, minNew, issue, seed) => ({
  ...defaultAgentFields(), agent_id: agentId, name, description, workflow_id: workflowId, seed,
  triggers: [{ kind: 'github_issue', label: 'voc-agent', trusted_authors: false, lookback_days: 7, ...issue },
    ...(minNew === null ? [] : [{ kind: 'new_reviews', min_new: minNew, cooldown_hours: 24 }])],
  budget: { max_scheduled_runs_per_day: 1, max_model_calls_per_run: 150, monthly_call_cap: 5000 },
  engineering: { connection: null, language: null, feedback_type: feedbackType },
  status: 'active', created_by: MOCK_CALLER.sub, created_at: daysAgo(1), updated_at: daysAgo(1), stats: emptyAgentStats(),
});

const mockAgents = new Map([
  {
    ...defaultAgentFields(), agent_id: 'ag_5d1e0c9a7b3f', name: 'Delivery pain → prototype',
    description: 'Turns new late-delivery complaints into a PR/FAQ and a clickable prototype.', enabled: true,
    owner_sub: MOCK_CALLER.sub, scope: { all: false, categories: ['delivery'], subcategories: [{ category: 'delivery', name: 'late_delivery' }] },
    instructions: 'Focus on the delivery promise shown at checkout. Prefer small, shippable fixes.',
    personas: { fixed: [{ project_id: 'proj_1', persona_id: 'persona_1' }], allow_generate: true },
    triggers: [{ kind: 'new_reviews', min_new: 25, cooldown_hours: 12 }, { kind: 'schedule', every: '24h', timezone: 'Europe/Berlin' }],
    output: { visibility: 'public' }, status: 'active', created_by: MOCK_CALLER.sub, created_at: daysAgo(14), updated_at: daysAgo(3),
    stats: { ...emptyAgentStats(), runs_total: 2, runs_completed: 1, runs_failed: 1, last_run_at: daysAgo(1), last_run_status: 'completed', scheduled_runs_today: 1, model_calls_this_month: 212 },
  },
  {
    ...defaultAgentFields(), agent_id: 'ag_8a2f4b6c1d0e', name: 'Pricing threshold watch',
    description: 'Writes a PR/FAQ when pricing complaints pile up in a subcategory.',
    scope: { all: false, categories: ['pricing'], subcategories: [] },
    triggers: [{ kind: 'threshold', count: 10, per: 'subcategory', window_days: 7 }],
    workflow_id: 'wf_3b9e1c0d7a42', budget: { max_scheduled_runs_per_day: 1, max_model_calls_per_run: 80, monthly_call_cap: null },
    status: 'active', created_by: MOCK_CALLER.sub, created_at: daysAgo(30), updated_at: daysAgo(30),
    stats: { ...emptyAgentStats(), last_skip_reason: 'disabled' },
  },
  // Sparse legacy row: no stats, budget, models, personas, output or timestamps.
  { agent_id: 'ag_c0ffee123456', name: 'Legacy packaging agent', enabled: false, scope: { all: true }, triggers: [{ kind: 'schedule', every: '12h' }], workflow_id: 'wf_default' },
  // The engineering agents the seed adds with the engineering module on (7.47.00): "Set up" on their page.
  seededEngineeringAgent('ag_b0f1e2d3c4a5', 'Bug fixer', 'Fixes the bugs customers report: a labelled GitHub issue, or a run of bug reports, becomes a draft pull request that says "Fixes #N"', 'bug', BUG_FIXER_FLOW_ID, 5, { requires_triage: 'bug' }, 'bug-fixer'),
  seededEngineeringAgent('ag_fe4b1d2c3a5e', 'Feature builder', "Builds what customers ask for: a labelled GitHub feature issue, a run of feature requests or a project's PRD becomes a draft pull request", 'feature_request', FEATURE_BUILDER_FLOW_ID, 10, { requires_triage: 'feature' }, 'feature-builder'),
  // The Issue triage automation 7.50.00 seeds (the setup guide's step 3): it classifies a labelled issue first.
  seededEngineeringAgent('ag_17a9e5c3b2d0', 'Issue triage', 'Reads each labelled GitHub issue, classifies it (bug, feature, investigation), rates its severity and comments the triage on the issue', 'bug', ISSUE_TRIAGE_FLOW_ID, null, { stage: 'triage' }, 'issue-triage'),
].map((agent) => [agent.agent_id, agent]));

// The setup guide's readiness fixture (mock-engineering-setup.js) reads the agents and their flows' budgets here.
bindSetupAgents({
  agent: (agentId) => mockAgents.get(agentId),
  connectionStored: isStoredConnection,
  budgetOf: (agent) => {
    const flow = mockWorkflows.get(agent.workflow_id);
    return flow ? currentRevision(flow).definition.budget?.monthly_usd ?? null : null;
  },
});

// The agent view answers its exact Paused state (7.52.00, agents_store.agent_view): paused, paused_at, paused_by.
const agentView = (agent) => ({ paused: false, paused_at: null, paused_by: null, ...structuredClone(agent) });

/**
 * POST /agents/<id>/pause|resume (7.52.00, agents_engineering_registry_routes._pause): only an automation that is on is
 * paused (409 otherwise); pausing a paused one, or resuming one that is not, answers it as it is; turning it off ends
 * its pause (routeAgentItem's disable).
 */
function pauseMockAgent(agent, paused) {
  if ((agent.paused === true) === paused) return [200, { agent: agentView(agent) }];
  if (paused && agent.enabled !== true) return [409, { success: false, error: 'only an automation that is on is paused: this one is off' }];
  const stamp = new Date().toISOString();
  Object.assign(agent, paused
    ? { paused: true, paused_at: stamp, paused_by: MOCK_CALLER.username, updated_at: stamp }
    : { paused: false, paused_at: null, paused_by: null, updated_at: stamp });
  return [200, { agent: agentView(agent) }];
}

/** agents_handler.py's checks of an engineering agent's settings: a stored connection, a language with an image. */
function engineeringSettingsError(engineering) {
  if (engineering === null || engineering === undefined) return null;
  if (!isPlainObject(engineering)) return 'engineering must be an object';
  if (engineering.connection != null && !['storefront', 'docs-site'].includes(engineering.connection)) {
    return 'engineering.connection names no stored repository connection: add it under Agents → Connections';
  }
  if (engineering.language != null && !['java', 'node', 'python', 'rust'].includes(engineering.language)) {
    return 'engineering.language is one of java, node, python, rust';
  }
  return null;
}

function agentFieldsError(body, agent = null) {
  if (!isPlainObject(body)) return 'Request body must be a JSON object';
  const unknown = Object.keys(body).filter((key) => !AGENT_EDITABLE_FIELDS.includes(key));
  if (unknown.length) return `Unknown fields: ${unknown.join(', ')}`;
  if ('name' in body && (typeof body.name !== 'string' || !body.name.trim() || body.name.length > 80)) return 'name must be 1–80 characters';
  if ('workflow_id' in body && body.workflow_id !== null && !mockWorkflows.has(body.workflow_id)) return 'workflow_id does not name a workflow';
  const engineering = ('engineering' in body ? body.engineering : agent?.engineering) != null;
  if ('workflow_id' in body && body.workflow_id !== null) {
    const v2 = currentRevision(mockWorkflows.get(body.workflow_id)).definition.schema === 'voc-workflow/2';
    if (v2 && !engineering) return 'an engineering flow is not run by an agent without engineering settings: pick an agents workflow, or give the agent its engineering settings';
    if (!v2 && engineering) return 'an engineering agent runs an engineering flow: pick one';
  }
  if (engineering && 'owner_sub' in body) return 'an engineering agent runs as the administrator who enabled it: owner_sub is not set by hand';
  if ('gate_decider' in body && body.gate_decider !== null && !GATE_DECIDERS.includes(body.gate_decider)) return `gate_decider must be one of ${GATE_DECIDERS.join(', ')}`;
  if (engineering && body.gate_decider != null) return 'an engineering agent has no gate decider: its board decides';
  return engineeringSettingsError(body.engineering);
}

// (8.00.00) An engineering automation on a flow that reviews a pull request (its inputs take a pull_request_ref, as
// shared/engineering_agent_runs.py reviews_pull_request reads them) is refused at a save that picks the flow or turns it
// on (400) and at an Enable (409), with the code the web app reads (agents_handler.py _refuse_review_flow).
const REVIEW_FLOW_REFUSAL = { success: false, code: 'review_flow_needs_a_person', error: "this flow reviews a pull request: only an administrator starts it, with Start a run and the pull request's number, and an automation never runs it: choose another flow" };
function mockFlowReviews(workflowId) {
  const entry = mockWorkflows.get(workflowId);
  const inputs = entry ? currentRevision(entry).definition.inputs : null;
  return isPlainObject(inputs) && Object.values(inputs).some((spec) => isPlainObject(spec) && spec.type === 'pull_request_ref');
}
function reviewFlowSave(agent, body) {
  const engineering = ('engineering' in body ? body.engineering : agent.engineering) != null;
  const workflowId = body.workflow_id ?? agent.workflow_id;
  const moved = 'workflow_id' in body && body.workflow_id !== agent.workflow_id;
  return engineering && (moved || (body.enabled === true && !agent.enabled)) && mockFlowReviews(workflowId);
}

/** An engineering agent is enabled only once it is set up (agents_handler.py _check_engineering). */
function engineeringSetUp(agent) {
  const settings = agent.engineering;
  const flow = mockWorkflows.get(agent.workflow_id);
  return Boolean(settings?.connection && settings?.language && flow && currentRevision(flow).definition.budget?.monthly_usd);
}

/** Run now of an engineering agent: an engineering run (the engineering runs mock's sample) and the agent's run. */
function startMockEngineeringRun(agent, body) {
  if (!engineeringSetUp(agent)) return [409, { success: false, error: NOT_SET_UP }];
  if (activeRunOf(agent.agent_id)) return [409, { success: false, error: 'This agent already has a run in progress' }];
  const issue = Number.isInteger(body?.issue) && body.issue > 0 ? body.issue : null;
  // (7.58.00: the run's model for every role, as the API checks its shape; left out, each role runs its own)
  if (body?.model !== undefined && (typeof body.model !== 'string' || !/^[A-Za-z0-9][A-Za-z0-9._:/-]{0,127}$/.test(body.model) || body.model.includes('//'))) {
    return [400, { success: false, error: 'model is auto, opus, sonnet, haiku or a model id (a letter or digit, then letters, digits and ._:/-, at most 128)' }];
  }
  const prd = isPlainObject(body?.prd) ? { project_id: String(body.prd.project_id), document_id: String(body.prd.document_id) } : null;
  if (prd && agent.engineering.feedback_type !== 'feature_request') {
    return [400, { success: false, error: 'a PRD is built by a feature agent (engineering.feedback_type feature_request)' }];
  }
  if (!issue && !prd && agent.engineering.feedback_type !== 'bug') {
    return [400, { success: false, error: 'a feature agent runs on an issue or a PRD: give its issue number or the PRD' }];
  }
  const repository = agent.engineering.connection === 'docs-site' ? 'example-group/web/docs-site' : 'example-org/storefront';
  const run = newMockRun(agent, mockWorkflows.get(agent.workflow_id));
  Object.assign(run, {
    status: 'running', kind: 'engineering', engineering_run_id: SAMPLE_RUN_ID, _steps: [],
    issue: issue === null ? null : { repository, number: issue }, prd, feedback_count: null,
  });
  appendRunEvent(run, { kind: 'decision', role: 'system', summary: `Engineering run ${SAMPLE_RUN_ID} started (manual)` });
  if (agent.stats) Object.assign(agent.stats, { runs_total: agent.stats.runs_total + 1, last_run_at: run.started_at });
  noteRunOnAgent(run);
  return [202, { run: runView(run) }];
}

/**
 * The agents a request reads: a workspace's own once the switch's `ownData` is on and the request names it (7.617.00,
 * agents_store's `WS#{ws}#AGENT#…`: acme holds one, any other none, kept on the workspace until the next switch),
 * else the deployment's. Workflows and runs stay the deployment's in the mock.
 */
function agentsOf(req) {
  const workspace = ownDataWorkspace(req);
  if (workspace === null) return mockAgents;
  workspace.agents ??= new Map(workspace.slug === 'acme' ? [['ag_acme7d2e9f01', {
    ...defaultAgentFields(), agent_id: 'ag_acme7d2e9f01', name: 'Trail gear returns watch', enabled: true,
    description: 'Writes a PR/FAQ when returns of trail gear pile up.', owner_sub: MOCK_CALLER.sub, status: 'active',
    created_by: MOCK_CALLER.sub, created_at: daysAgo(5), updated_at: daysAgo(5), stats: emptyAgentStats(),
  }]] : []);
  return workspace.agents;
}

function createMockAgent(agents, body) {
  if (!MOCK_AGENTS_ADMIN) return AGENTS_FORBIDDEN;
  const error = agentFieldsError(body) ?? (typeof body?.name === 'string' ? null : 'name is required');
  if (error) return [400, { success: false, error }];
  if (body.engineering != null && mockFlowReviews(body.workflow_id)) return [400, REVIEW_FLOW_REFUSAL];
  const stamp = new Date().toISOString();
  const agent = {
    ...defaultAgentFields(), ...body, enabled: false, workflow_id: body.workflow_id ?? 'wf_default',
    agent_id: `ag_${mockHex(12)}`, name: body.name.trim(), status: 'active',
    // (as agents_store.create_agent: the owner named, else its creator)
    owner_sub: body.owner_sub ?? MOCK_CALLER.sub,
    created_by: MOCK_CALLER.sub, created_at: stamp, updated_at: stamp, stats: emptyAgentStats(),
  };
  agents.set(agent.agent_id, agent);
  return [201, { agent: agentView(agent) }];
}

// GET /agents' order (agent_seed.list_order, 7.50.01): the agents that are not engineering ones by name, then the
// engineering ones, the seeded automations first in the loop's order, then any other by name.
const LOOP_NAMES = ['issue triage', 'bug fixer', 'feature builder'];
function listRank(agent) {
  if (!agent.engineering) return 0;
  const seeded = LOOP_NAMES.indexOf(String(agent.name).trim().toLowerCase());
  return 1 + (seeded === -1 ? LOOP_NAMES.length : seeded);
}

function listMockAgents(agents, params) {
  const includeArchived = params.get('include_archived') === 'true';
  if (includeArchived && !MOCK_AGENTS_ADMIN) return AGENTS_FORBIDDEN;
  const items = [...agents.values()]
    .filter((agent) => includeArchived || agent.status !== 'archived')
    .sort((a, b) => listRank(a) - listRank(b) || String(a.name).toLowerCase().localeCompare(String(b.name).toLowerCase()))
    .map(agentView);
  return [200, { items, count: items.length }];
}

function routeAgentItem(req, agent, action, body) {
  if (req.method === 'GET' && !action) return [200, { agent: agentView(agent) }];
  if (!MOCK_AGENTS_ADMIN) return AGENTS_FORBIDDEN;
  const stamp = new Date().toISOString();
  if (req.method === 'DELETE' && !action) {
    Object.assign(agent, { status: 'archived', enabled: false, updated_at: stamp });
    return [200, { agent: agentView(agent) }];
  }
  if (agent.status === 'archived') return AGENT_NOT_FOUND;
  if (req.method === 'PUT' && !action) {
    const error = agentFieldsError(body, agent);
    if (error) return [400, { success: false, error }];
    if (reviewFlowSave(agent, body)) return [400, REVIEW_FLOW_REFUSAL];
    Object.assign(agent, body, { updated_at: stamp });
    return [200, { agent: agentView(agent) }];
  }
  if (req.method === 'POST' && (action === 'enable' || action === 'disable')) {
    const enabling = action === 'enable';
    if (enabling && agent.engineering && mockFlowReviews(agent.workflow_id)) return [409, REVIEW_FLOW_REFUSAL];
    if (enabling && agent.engineering && !engineeringSetUp(agent)) return [400, { success: false, error: NOT_SET_UP }];
    // (7.50.00: an engineering agent's Enable waits for the readiness checks a run needs: 409 with the failing ones)
    const refused = enabling && agent.engineering && !agent.enabled ? readinessRefusal(agent) : null;
    if (refused) return refused;
    // An engineering agent runs as the administrator who enabled it (or who enables it while it has no owner); any
    // other agent with no owner takes them too (agents_handler.py _owner_when_turned_on, 7.462.00).
    const engineeringRunsAs = enabling && agent.engineering && (!agent.enabled || !agent.owner_sub)
      ? { owner_sub: MOCK_CALLER.sub, owner_username: 'admin-demo' } : {};
    const adopted = enabling && !agent.engineering && !agent.owner_sub ? { owner_sub: MOCK_CALLER.sub } : {};
    const runsAs = { ...engineeringRunsAs, ...adopted };
    // (turning it off ends a pause)
    const unpaused = enabling ? {} : { paused: false, paused_at: null, paused_by: null };
    Object.assign(agent, { enabled: enabling, updated_at: stamp, ...runsAs, ...unpaused });
    return [200, { agent: agentView(agent) }];
  }
  if (req.method === 'POST' && (action === 'pause' || action === 'resume')) return pauseMockAgent(agent, action === 'pause');
  if (req.method === 'POST' && action === 'run') {
    return agent.engineering ? startMockEngineeringRun(agent, body) : startMockRun(agent);
  }
  return [405, { success: false, error: 'Method not allowed' }];
}

// ── Runs: a scripted journal, released one workflow step per events poll ──
const mockAgentRuns = new Map(); // run_id → run (+ internal _events, _steps, _cursor)
const RUN_VIEW_KEYS = ['run_id', 'agent_id', 'status', 'trigger', 'trigger_detail', 'started_at', 'finished_at', 'project_id', 'current_node_id', 'model_calls', 'error', 'workflow_id', 'workflow_revision', 'kind', 'engineering_run_id', 'issue', 'prd', 'feedback_count', 'needs_human', 'decision', 'judge'];
const RUN_DECISIONS = ['accept', 'another_round', 'stop'];
// `actions`: what an admin may still decide — only on an undecided needs_human run.
const runView = (run) => ({
  ...Object.fromEntries(RUN_VIEW_KEYS.map((key) => [key, run[key] ?? null])),
  actions: run.status === 'needs_human' && !run.decision ? [...RUN_DECISIONS] : [],
  judge_decisions: run.judge_decisions ?? 0,
});
const STEP_CALLS = { orchestrator: 1, worker: 3, reviewer: 2, persona: 4 };
const ARTIFACT_DOCS = { write_prfaq: 'prfaq_1', revise_document: 'prfaq_1', write_prd: 'prd_agent_1', build_prototype: 'prototype_agent_1', revise_prototype: 'prototype_agent_1' };

/** The events one node contributes: started, its verdict/artifact/decision, finished. */
function scriptStep(node, verdict) {
  const role = node.data?.role ?? 'system';
  const base = { node_id: node.id, role };
  const title = node.data?.title || node.type;
  const middle = [];
  if (node.type === 'persona_review') {
    middle.push({ ...base, kind: 'verdict', summary: verdict === 'agreed' ? 'Personas agree: mean 4.3/5, no blocking objections' : 'Personas not agreed yet: mean 3.1/5, 1 blocking objection (delivery date still unclear)' });
  } else if (ARTIFACT_DOCS[node.type]) {
    middle.push({ ...base, kind: 'artifact', summary: `${title}: saved to "Q1 Product Improvements"`, ref: { project_id: 'proj_1', document_id: ARTIFACT_DOCS[node.type] } });
  } else if (node.type === 'select_or_create_project') {
    middle.push({ ...base, kind: 'decision', summary: 'Reusing "Q1 Product Improvements": its purpose covers delivery promises', ref: { project_id: 'proj_1' } });
  } else if (node.type === 'aggregate_reviews') {
    middle.push({ ...base, kind: 'message', summary: '38 new reviews in scope; top problem: late deliveries without notice (17 reviews)' });
  }
  return {
    node_id: node.id, calls: STEP_CALLS[node.data?.role] ?? 0,
    events: [{ ...base, kind: 'node_started', summary: `Started: ${title}` }, ...middle, { ...base, kind: 'node_finished', summary: `Finished: ${title}` }],
  };
}

/** Walk start → end along pass/agreed/unlabelled arrows; a persona review with a
 * not_agreed arrow disagrees once, runs the revision, then agrees. */
function buildRunScript(definition) {
  const nodes = new Map(definition.nodes.map((n) => [n.id, n]));
  const steps = [];
  const visited = new Set();
  let node = definition.nodes.find((n) => n.type === 'start');
  while (node && steps.length < 120) {
    const outgoing = definition.edges.filter((e) => e.source === node.id);
    const retry = outgoing.find((e) => e.label === 'not_agreed' && nodes.has(e.target));
    if (node.type === 'persona_review' && retry) {
      steps.push(scriptStep(node, 'not_agreed'), scriptStep(nodes.get(retry.target)));
    }
    steps.push(scriptStep(node, 'agreed'));
    visited.add(node.id);
    const next = outgoing.find((e) => e.label !== 'not_agreed' && e.label !== 'fail' && !visited.has(e.target));
    node = next ? nodes.get(next.target) : null;
  }
  return steps;
}

const activeRunOf = (agentId) => [...mockAgentRuns.values()].find((r) => r.agent_id === agentId && ACTIVE_RUN_STATUSES.has(r.status));

function noteRunOnAgent(run) {
  const agent = mockAgents.get(run.agent_id);
  if (!agent?.stats) return; // the sparse legacy row stays sparse
  const stats = agent.stats;
  const active = ACTIVE_RUN_STATUSES.has(run.status);
  Object.assign(stats, { last_run_id: run.run_id, last_run_status: run.status, active_run_id: active ? run.run_id : null });
  if (!active && run.status !== 'needs_human') stats[`runs_${run.status}`] = (stats[`runs_${run.status}`] ?? 0) + 1;
}

function newMockRun(agent, workflow, { trigger = 'manual', at = new Date().toISOString() } = {}) {
  const run = {
    run_id: mockRunId(Date.parse(at)), agent_id: agent.agent_id, status: 'queued', trigger, trigger_detail: {},
    started_at: at, finished_at: null, project_id: null, current_node_id: null, model_calls: 0, error: null,
    workflow_id: workflow.workflow_id, workflow_revision: currentRevision(workflow).revision,
    _events: [], _steps: buildRunScript(currentRevision(workflow).definition), _cursor: 0,
  };
  mockAgentRuns.set(run.run_id, run);
  return run;
}

function appendRunEvent(run, event) {
  run._events.push({ seq: run._events.length + 1, at: new Date().toISOString(), ...event });
}

function finishMockRun(run, status, error) {
  Object.assign(run, { status, finished_at: new Date().toISOString(), ...(error ? { error } : {}) });
  noteRunOnAgent(run);
}

/** Release the next scripted step; the run completes after its last one. */
function advanceMockRun(run) {
  if (!ACTIVE_RUN_STATUSES.has(run.status)) return;
  run.status = 'running';
  const step = run._steps[run._cursor];
  if (step) {
    run._cursor += 1;
    step.events.forEach((event) => appendRunEvent(run, event));
    run.current_node_id = step.node_id;
    run.model_calls += step.calls;
    if (step.events.some((e) => e.ref?.project_id)) run.project_id = 'proj_1';
  }
  if (run._cursor >= run._steps.length) finishMockRun(run, 'completed');
  else noteRunOnAgent(run);
}

function startMockRun(agent) {
  const workflow = mockWorkflows.get(agent.workflow_id || 'wf_default');
  if (!workflow) return [409, { success: false, error: "The agent's workflow no longer exists; choose another workflow" }];
  if (activeRunOf(agent.agent_id)) return [409, { success: false, error: 'This agent already has a run in progress' }];
  const run = newMockRun(agent, workflow);
  if (agent.stats) Object.assign(agent.stats, { runs_total: agent.stats.runs_total + 1, last_run_at: run.started_at });
  noteRunOnAgent(run);
  return [202, { run: runView(run) }];
}

// History for ag_5d1e0c9a7b3f: one completed run (yesterday), one failed (3 days ago).
{
  const agent = mockAgents.get('ag_5d1e0c9a7b3f');
  const failed = newMockRun(agent, mockWorkflows.get('wf_default'), { trigger: 'new_reviews', at: daysAgo(3) });
  for (let i = 0; i < 8; i += 1) advanceMockRun(failed);
  appendRunEvent(failed, { kind: 'node_failed', node_id: 'prototype', role: 'worker', summary: 'Build the prototype: model call budget exhausted (150 calls)', detail: 'BudgetExceeded: model_calls=150 max_model_calls=150' });
  Object.assign(failed, { status: 'failed', finished_at: daysAgo(3), error: 'Model call budget exhausted (150 calls)', model_calls: 150 });
  const completed = newMockRun(agent, mockWorkflows.get('wf_default'), { trigger: 'schedule', at: daysAgo(1) });
  while (completed.status !== 'completed') advanceMockRun(completed);
  completed.finished_at = daysAgo(0.95);
  Object.assign(agent.stats, { active_run_id: null, last_run_id: completed.run_id, last_run_status: 'completed', runs_total: 2, runs_completed: 1, runs_failed: 1 });
}

// ag_8a2f4b6c1d0e's last run stopped for a person: the personas did not agree
// on the PR/FAQ within the loop's rounds (decide it on /agents/ag_8a2f4b6c1d0e/runs).
{
  const agent = mockAgents.get('ag_8a2f4b6c1d0e');
  const workflow = mockWorkflows.get('wf_3b9e1c0d7a42');
  const waiting = newMockRun(agent, workflow, { trigger: 'threshold', at: daysAgo(0.2) });
  for (let i = 0; i < 6; i += 1) advanceMockRun(waiting);
  appendRunEvent(waiting, { kind: 'verdict', node_id: 'prfaq_review', role: 'persona', summary: 'Personas not agreed after 3 rounds: mean 3.2/5, 1 blocking objection' });
  // (8.00.00) The AI judge recommends; the agent's owner works AI-assisted, so a person decides (gate_decider.py).
  const judge = {
    by: 'ai_judge', status: 'recommended', requested: 'ai', applied: 'ai_then_human', owner_mode: 'ai_assisted',
    decision: 'another_round', rationale: 'The refund timeline is a blocking objection one more revision can fix; the other objection is minor.',
    objections_addressed: ['Mention lounge access in the FAQ.'], confidence: 0.72,
    model_id: 'global.anthropic.claude-opus-4-5-20251101-v1:0', input_tokens: 18400, output_tokens: 420,
    artifacts: [{ type: 'prfaq', document_id: 'prfaq_1', read: true, sha256: '3f9a1c0d7e2b4a65', chars: 9120 }], at: daysAgo(0.15),
  };
  appendRunEvent(waiting, { kind: 'node_started', node_id: 'prfaq_review', role: 'reviewer', summary: 'AI judge at Persona review of the PR/FAQ' });
  appendRunEvent(waiting, { kind: 'decision', node_id: 'prfaq_review', role: 'reviewer', judge,
    summary: `The AI judge recommends: one more round — ${judge.rationale} A person decides.` });
  Object.assign(waiting, {
    status: 'needs_human', finished_at: daysAgo(0.15), current_node_id: 'prfaq_review', project_id: 'proj_1', model_calls: 64,
    error: 'The personas did not agree within 3 rounds',
    judge,
    needs_human: {
      judge,
      reason: 'loop_exhausted', node_id: 'prfaq_review', node_title: 'Persona review of the PR/FAQ', loop_index: 0, max_rounds: 3,
      verdicts: [
        { name: 'Budget-minded Traveller', score: 2, blocking: true, objections: ['The refund timeline is still vague.', 'Fees are not shown before checkout.'] },
        { name: 'Frequent Flyer', score: 4, blocking: false, objections: ['Mention lounge access in the FAQ.'] },
      ],
    },
    decision: null,
  });
  Object.assign(agent.stats, { runs_total: 1, runs_needs_human: 1, last_run_at: waiting.started_at, last_run_id: waiting.run_id, last_run_status: 'needs_human', active_run_id: null });
}

/** POST …/runs/{run_id}/decision: accept / another_round re-queue the SAME run; stop completes it. */
function decideMockRun(run, body) {
  if (!MOCK_AGENTS_ADMIN) return AGENTS_FORBIDDEN;
  const decision = body?.decision;
  if (!RUN_DECISIONS.includes(decision)) return [400, { success: false, error: `decision must be one of ${RUN_DECISIONS.join(', ')}` }];
  if (body.note !== undefined && (typeof body.note !== 'string' || body.note.length > 6000)) return [400, { success: false, error: 'note must be text of at most 6000 characters' }];
  if (run.status !== 'needs_human') return [409, { success: false, error: 'This run is not waiting for a decision' }];
  if (run.decision) return [409, { success: false, error: 'This run was already decided' }];
  if (activeRunOf(run.agent_id)) return [409, { success: false, error: 'Another run of this agent is in progress' }];
  run.decision = { decision, ...(body.note ? { note: body.note } : {}), by_username: MOCK_CALLER.username, at: new Date().toISOString() };
  appendRunEvent(run, { kind: 'decision', role: 'system', summary: `${MOCK_CALLER.username} chose ${decision.replace('_', ' ')}` });
  if (decision === 'stop') {
    finishMockRun(run, 'completed');
  } else {
    // Resume where it stopped: the remaining scripted steps run on the next events polls.
    Object.assign(run, { status: 'queued', error: null });
    noteRunOnAgent(run);
  }
  return [200, { run: runView(run) }];
}

function routeAgentRuns(req, url, agent, rest, body) {
  const [runId, sub] = rest;
  if (!runId) {
    if (req.method !== 'GET') return [405, { success: false, error: 'Method not allowed' }];
    const limit = Math.min(Math.max(Number(url.searchParams.get('limit')) || 20, 1), 50);
    const start = Number(url.searchParams.get('cursor') || 0);
    const runs = [...mockAgentRuns.values()].filter((r) => r.agent_id === agent.agent_id).sort((a, b) => b.started_at.localeCompare(a.started_at));
    const next = start + limit < runs.length ? String(start + limit) : null;
    return [200, { items: runs.slice(start, start + limit).map(runView), next_cursor: next }];
  }
  const run = mockAgentRuns.get(runId);
  if (!run || run.agent_id !== agent.agent_id) return RUN_NOT_FOUND;
  if (req.method === 'GET' && !sub) return [200, { run: runView(run) }];
  if (req.method === 'GET' && sub === 'events') {
    if (run.kind !== 'engineering') advanceMockRun(run);   // (an engineering run moves on its run monitor)
    const after = Math.max(Number(url.searchParams.get('after')) || 0, 0);
    const items = run._events.filter((e) => e.seq > after).slice(0, 200);
    return [200, { items, next_after: items.length ? items.at(-1).seq : after }];
  }
  if (req.method === 'POST' && sub === 'cancel') {
    if (!MOCK_AGENTS_ADMIN) return AGENTS_FORBIDDEN;
    if (run.kind === 'engineering') return [409, { success: false, error: 'This is an engineering run: stop it from its run monitor' }];
    if (!ACTIVE_RUN_STATUSES.has(run.status)) return [409, { success: false, error: 'This run has already finished' }];
    finishMockRun(run, 'cancelled');
    appendRunEvent(run, { kind: 'decision', role: 'system', summary: 'Run cancelled by an admin' });
    return [200, { run: runView(run) }];
  }
  if (req.method === 'POST' && sub === 'decision') return decideMockRun(run, body);
  return [405, { success: false, error: 'Method not allowed' }];
}

function routeAgents(req, url, body) {
  const [, agentId, action, ...rest] = url.pathname.split('/').filter(Boolean).map(decodeURIComponent);
  const agents = agentsOf(req);
  if (!agentId) {
    if (req.method === 'GET') return listMockAgents(agents, url.searchParams);
    if (req.method === 'POST') return createMockAgent(agents, body);
    return [405, { success: false, error: 'Method not allowed' }];
  }
  const agent = agents.get(agentId);
  const hidden = !agent || (agent.status === 'archived' && !MOCK_AGENTS_ADMIN);
  if (hidden) return AGENT_NOT_FOUND;
  if (action === 'runs') return routeAgentRuns(req, url, agent, rest, body);
  if (rest.length || (action && !['enable', 'disable', 'pause', 'resume', 'run'].includes(action))) return [404, { success: false, error: 'Not found' }];
  return routeAgentItem(req, agent, action, body);
}

// ── Workflow routes ──
function createMockWorkflowFrom(definition, derivedFrom) {
  if (!MOCK_AGENTS_ADMIN) return AGENTS_FORBIDDEN;
  const errors = validateWorkflowDefinition(definition);
  if (errors.length) return [400, { success: false, error: 'The workflow is not valid', valid: false, errors }];
  const entry = storeMockWorkflow(`wf_${mockHex(12)}`, definition, { derivedFrom });
  return [201, { workflow: workflowView(entry) }];
}

function saveMockWorkflow(entry, body) {
  if (!MOCK_AGENTS_ADMIN) return AGENTS_FORBIDDEN;
  const expected = body?.expected_revision;
  if (!Number.isInteger(expected) || expected < 1) return [400, { success: false, error: 'expected_revision must be the revision you edited (a whole number ≥ 1)' }];
  const errors = validateWorkflowDefinition(body.definition);
  if (errors.length) return [400, { success: false, error: 'The workflow is not valid', valid: false, errors }];
  if (entry.builtin) return [409, { success: false, error: 'The built-in workflow is read-only; duplicate it to edit' }];
  if (expected !== currentRevision(entry).revision) return [409, { success: false, error: 'The workflow was changed by someone else; reload and retry' }];
  if (body.definition.schema !== currentRevision(entry).definition.schema) {
    return [400, { success: false, error: 'a workflow keeps its kind: save an engineering flow as a new workflow, not over an agents one (or the other way round)' }];
  }
  // (7.52.00) A flow other automations run is saved only with confirm_shared (agents_handler save_workflow).
  const usedBy = mockUsedBy(entry.workflow_id);
  if (body.confirm_shared !== true && usedBy.automations.some((user) => user.agent_id !== body.agent_id)) {
    return [409, { success: false, error: 'other automations run this flow: saving changes each of them from its next run. Save again with confirm_shared: true to change them all', code: 'shared_flow', used_by: usedBy }];
  }
  entry.revisions.push({ revision: expected + 1, saved_at: new Date().toISOString(), saved_by_username: MOCK_CALLER.username, definition: structuredClone(body.definition) });
  entry.slug = slugifyWorkflow(body.definition.name);
  return [200, { workflow: workflowView(entry) }];
}

/** rename_workflow: a new revision with only the name changed; 400 bad name, 409 built-in, no-op on the same name. */
function renameMockWorkflow(entry, body) {
  if (!MOCK_AGENTS_ADMIN) return AGENTS_FORBIDDEN;
  const name = typeof body?.name === 'string' ? body.name.trim() : '';
  if (!name || name.length > 120) return [400, { success: false, error: 'name must be 1-120 characters' }];
  if (entry.builtin) return [409, { success: false, error: 'The built-in workflow cannot be renamed; duplicate it to get your own copy' }];
  const current = currentRevision(entry);
  if (current.definition.name === name) return [200, { workflow: workflowView(entry) }];
  entry.revisions.push({ revision: current.revision + 1, saved_at: new Date().toISOString(), saved_by_username: MOCK_CALLER.username,
    definition: { ...structuredClone(current.definition), name } });
  entry.slug = slugifyWorkflow(name);
  return [200, { workflow: workflowView(entry) }];
}

/** archive_workflow: soft, admin-only, idempotent; refused for the built-in and while an active agent runs it. */
function archiveMockWorkflow(entry) {
  if (!MOCK_AGENTS_ADMIN) return AGENTS_FORBIDDEN;
  if (entry.builtin) return [409, { success: false, error: 'The built-in workflow cannot be archived' }];
  const users = [...mockAgents.values()]
    .filter((agent) => agent.workflow_id === entry.workflow_id && agent.status !== 'archived')
    .map((agent) => agent.name).sort();
  if (users.length) return [409, { success: false, error: `The workflow is used by ${users.join(', ')}; archive those agents or change their workflow first` }];
  entry.archived = true;
  return [200, { workflow: workflowView(entry, { withDefinition: false }) }];
}

function routeWorkflowItem(req, entry, action, body) {
  const key = `${req.method} ${action ?? ''}`;
  if (key === 'DELETE ') return archiveMockWorkflow(entry);
  // An archived workflow is read-only, and readable only by an admin.
  if (entry.archived && (req.method !== 'GET' || !MOCK_AGENTS_ADMIN)) return WORKFLOW_NOT_FOUND;
  if (key === 'GET ') {
    const revisions = [...entry.revisions].reverse().map(({ revision, saved_at, saved_by_username }) => ({ revision, saved_at, saved_by_username }));
    return [200, { workflow: workflowView(entry), revisions }];
  }
  if (key === 'PUT ') return saveMockWorkflow(entry, body);
  if (key === 'POST rename') return renameMockWorkflow(entry, body);
  if (key === 'POST duplicate') {
    const definition = structuredClone(currentRevision(entry).definition);
    definition.name = typeof body?.name === 'string' ? body.name : `${definition.name} (copy)`.slice(0, 120);
    return createMockWorkflowFrom(definition, entry.workflow_id);
  }
  if (key === 'GET expanded') return expandMockWorkflow(entry);
  if (key === 'GET export') {
    const current = currentRevision(entry);
    return [200, { ...structuredClone(current.definition), exported_from: { workflow_id: entry.workflow_id, revision: current.revision, slug: entry.slug } }];
  }
  return [405, { success: false, error: 'Method not allowed' }];
}

/** `GET /workflows/{id}/expanded` (7.52.00): the current revision with each call's steps as `<call>.<child>` steps. */
function expandMockWorkflow(entry) {
  const definition = structuredClone(currentRevision(entry).definition);
  if (definition.schema !== 'voc-workflow/2') return [400, { success: false, error: 'an agents workflow calls no flow: only an engineering flow is expanded' }];
  const expansion = [];
  const nodes = definition.nodes.flatMap((node) => {
    if (node.type !== 'call_flow') return [node];
    const [childId, revision] = String(node.data?.params?.flow ?? '').split('@');
    const child = mockWorkflows.get(childId);
    if (!child) return [node];
    expansion.push({ step: node.id, flow: childId, revision: Number(revision) });
    return currentRevision(child).definition.nodes.filter((each) => each.type !== 'start' && each.type !== 'end')
      .map((each) => ({ ...each, id: `${node.id}.${each.id}` }));
  });
  return [200, { workflow_id: entry.workflow_id, revision: currentRevision(entry).revision, definition: { ...definition, nodes }, expansion, calls: expansion.length, steps: nodes.length }];
}

/** `GET /workflows/{id}/revisions/{revision}`: one saved revision (agents_handler.get_workflow_revision). */
function getMockWorkflowRevision(req, entry, rawRevision) {
  if (req.method !== 'GET') return [405, { success: false, error: 'Method not allowed' }];
  if (!/^[1-9]\d{0,5}$/.test(rawRevision)) return [400, { success: false, error: 'revision must be a whole number from 1 to 999999' }];
  if (entry.archived && !MOCK_AGENTS_ADMIN) return WORKFLOW_NOT_FOUND;
  const found = entry.revisions.find((rev) => rev.revision === Number(rawRevision));
  if (!found) return [404, { success: false, error: 'Workflow revision not found' }];
  return [200, {
    workflow_id: entry.workflow_id, revision: found.revision, name: found.definition.name,
    definition: structuredClone(found.definition), saved_at: found.saved_at, saved_by_username: found.saved_by_username,
  }];
}

function routeWorkflows(req, url, body) {
  const [, workflowId, action, ...rest] = url.pathname.split('/').filter(Boolean).map(decodeURIComponent);
  if (!workflowId) {
    if (req.method === 'POST') return createMockWorkflowFrom(body?.definition, null);
    if (req.method !== 'GET') return [405, { success: false, error: 'Method not allowed' }];
    const includeArchived = url.searchParams.get('include_archived') === 'true';
    if (includeArchived && !MOCK_AGENTS_ADMIN) return AGENTS_FORBIDDEN;
    const [builtin, ...stored] = [...mockWorkflows.values()].filter((entry) => includeArchived || !entry.archived);
    stored.sort((a, b) => currentRevision(a).definition.name.toLowerCase().localeCompare(currentRevision(b).definition.name.toLowerCase()));
    const items = [builtin, ...stored].map((entry) => workflowView(entry, { withDefinition: false }));
    return [200, { items, count: items.length }];
  }
  if (req.method === 'GET' && workflowId === 'templates' && !action) {
    // GET /workflows/templates (agents_handler.list_workflow_templates): administrators only.
    if (!MOCK_AGENTS_ADMIN) return AGENTS_FORBIDDEN;
    return [200, { items: ENGINEERING_TEMPLATES, count: ENGINEERING_TEMPLATES.length }];
  }
  if (req.method === 'POST' && workflowId === 'validate' && !action) {
    const errors = validateWorkflowDefinition(body?.definition);
    // Methodology warnings only for a valid graph (agents_handler validate, shared/workflow_methodology.py).
    const warnings = errors.length === 0 ? workflowMethodologyWarnings(body.definition) : [];
    return [200, { valid: errors.length === 0, errors, warnings }];
  }
  const entry = mockWorkflows.get(workflowId);
  if (!entry) return WORKFLOW_NOT_FOUND;
  if (action === 'revisions' && rest.length === 1) return getMockWorkflowRevision(req, entry, rest[0]);
  if (rest.length) return [404, { success: false, error: 'Not found' }];
  return routeWorkflowItem(req, entry, action, body);
}

const AGENTS_WORKFLOWS_ROUTE = /^\/(agents|workflows)(\/.*)?$/;

/** The move's 409 for a call naming no workspace (lambda/shared/deployment_freeze.py `workspace_required`). */
const MOVED_WORKSPACE_REQUIRED = 'This deployment has moved into its default workspace: open a workspace first.';

/** Once the mock deployment has moved into default (mock-workspaces.js), an agents or workflows write naming no
 *  workspace is refused, as slice A's middleware refuses it; a cancel stays shared there (`SHARED_AFTER_THE_MOVE`). */
function refusedAfterTheMove(req, url) {
  return isDeploymentMoved() && req.method !== 'GET' && !named(req) && !url.pathname.endsWith('/cancel');
}

function handleAgentsWorkflowsRoutes(req, res, url, send) {
  const match = url.pathname.match(AGENTS_WORKFLOWS_ROUTE);
  if (!match) return false;
  if (refusedAfterTheMove(req, url)) {
    send(409, { success: false, error: MOVED_WORKSPACE_REQUIRED, code: 'workspace_required' });
    return true;
  }
  collectJson(req, res, (body) => {
    const result = match[1] === 'agents' ? routeAgents(req, url, body) : routeWorkflows(req, url, body);
    send(result[0], result[1]);
  });
  return true;
}
// --- end agents & workflows mocks ---

const server = http.createServer((req, res) => {
  res.setHeader('Access-Control-Allow-Origin', '*');
  // PATCH is used by prioritization ballots and row edits; without it the
  // browser's preflight rejects them before they reach this server.
  res.setHeader('Access-Control-Allow-Methods', 'GET, POST, PUT, PATCH, DELETE, OPTIONS');
  // X-Workspace-Id: the current workspace, sent on every call inside one (mock-workspaces.js). If-None-Match: the
  // Documents Library's presigned PUT (written once, mock-library.js). x-amz-checksum-sha256: a product source's
  // PDF, DOCX or PPTX PUT (its signed checksum, 7.104.00). X-Board-Workspace: a workspace's public board page
  // (mock-boards.js, 7.514.00).
  res.setHeader('Access-Control-Allow-Headers', 'Content-Type, Authorization, X-Workspace-Id, X-Board-Workspace, If-None-Match, x-amz-checksum-sha256');
  res.setHeader('Content-Type', 'application/json');

  if (req.method === 'OPTIONS') {
    res.writeHead(200);
    res.end();
    return;
  }

  const url = new URL(req.url, `http://${req.headers.host}`);
  const key = `${req.method} ${url.pathname}`;

  // A project made in a workspace answers in that workspace only (see projectVisible), on every route under it.
  const projectPath = url.pathname.match(/^\/projects\/([^/]+)(?:\/|$)/);
  if (projectPath && !projectVisible(decodeURIComponent(projectPath[1]), req)) {
    sendJson(res, 404, { success: false, error: 'Project not found' });
    return;
  }

  // Domain modules (mock-sources.js, mock-forms.js, mock-project-actions.js, mock-onboarding.js)
  // run first and claim ONLY the routes they own, so nothing below changes.
  if (handleDomainModules(req, res, url)) return;

  // Similar feedback — same envelope as metrics_handler's /feedback/{id}/similar,
  // and roughly its rule (shared/feedback_similarity.py): same category, ranked by
  // shared words, same sentiment first; no overlap = not similar (no padding).
  const similarMatch = url.pathname.match(/^\/feedback\/([^/]+)\/similar$/);
  if (req.method === 'GET' && similarMatch) {
    const limit = Number(url.searchParams.get('limit')) || 8;
    const feedback = feedbackOf(req);
    const source = feedback.find(f => f.feedback_id === similarMatch[1]);
    const words = (f) => new Set(`${f.original_text ?? ''} ${f.problem_summary ?? ''}`.toLowerCase().match(/[a-z]{4,}/g) ?? []);
    const sourceWords = source ? words(source) : new Set();
    const items = feedback
      .filter(f => source && f.feedback_id !== source.feedback_id && f.category === source.category && scopeAdmits(f.category))
      .map(f => ({ f, score: [...words(f)].filter(w => sourceWords.has(w)).length + (f.sentiment_label === source.sentiment_label ? 0.5 : 0) }))
      .filter(({ score }) => score >= 1)
      .sort((a, b) => b.score - a.score)
      .slice(0, limit)
      .map(({ f }) => f);
    sendJson(res, 200, { source_feedback_id: similarMatch[1], count: items.length, items });
    return;
  }

  // Unified AI assistant: AG-UI SSE stream and per-user sessions.
  if (key === 'POST /chat/stream') {
    collectJson(req, res, (body) => handleAssistantStream(body, res, req));
    return;
  }
  const sessionMatch = url.pathname.match(/^\/chat\/conversations\/([^/]+)$/);
  if (sessionMatch) {
    handleAssistantSessions(req, res, decodeURIComponent(sessionMatch[1]), url.searchParams);
    return;
  }
  const cancelMatch = url.pathname.match(/^\/chat\/conversations\/([^/]+)\/cancel$/);
  if (cancelMatch && req.method === 'POST') {
    collectJson(req, res, (body) => {
      const result = cancelAssistantRun(decodeURIComponent(cancelMatch[1]), body);
      sendJson(res, result.status, result.payload);
    });
    return;
  }
  const renameMatch = url.pathname.match(/^\/chat\/conversations\/([^/]+)\/title$/);
  if (renameMatch && req.method === 'PUT') {
    collectJson(req, res, (body) => {
      const result = renameAssistantSession(decodeURIComponent(renameMatch[1]), body, sessionsOf(req));
      sendJson(res, result.status, result.payload);
    });
    return;
  }

  // Handle feedback by ID
  if (req.method === 'GET' && url.pathname.startsWith('/feedback/') && url.pathname !== '/feedback/urgent' && url.pathname !== '/feedback/problems' && url.pathname !== '/feedback/entities' && url.pathname !== '/feedback/access') {
    const id = url.pathname.split('/')[2];
    const item = feedbackOf(req).find(f => f.feedback_id === id && scopeAdmits(f.category));
    // 8.00.00 (G215, lambda/shared/app_feedback_tag.py readable_by_id): an in-app micro-feedback answer only from its
    // own form's pages (?form=<form id>, its source_channel form_<id>); else the 404 of an item the caller cannot see.
    const form = url.searchParams.get('form') ?? '';
    const microFeedback = (item?.tags ?? []).some((tag) => String(tag).trim().toLowerCase() === 'voc_app');
    if (item && (!microFeedback || item.source_platform !== 'feedback_form'
      || (form !== '' && item.source_channel === `form_${form}`))) {
      sendJson(res, 200, item);
    } else {
      sendJson(res, 404, { error: 'Not found' });
    }
    return;
  }

  // Handle scraper status by ID — real RunStatus shape (issue #169):
  // pages_scraped/items_found/errors, 'never_run' for scrapers without runs.
  if (req.method === 'GET' && url.pathname.match(/^\/scrapers\/[^/]+\/status$/)) {
    const id = url.pathname.split('/')[2];
    const foreign = readsOwnData(req) && !scrapersOf(req).some((scraper) => scraper.id === id);
    const run = foreign ? undefined : mockScraperRuns[id];
    res.writeHead(200);
    res.end(JSON.stringify(run ?? {
      scraper_id: id, status: 'never_run', pages_scraped: 0, items_found: 0, errors: [],
    }));
    return;
  }

  // Handle project detail by ID. Exact-key routes win: anything present in
  // the handlers table (e.g. 'GET /projects/prioritization', or any future
  // /projects/... exact route) must never be shadowed by the id pattern.
  const projectDetailMatch = url.pathname.match(/^\/projects\/([^/]+)$/);
  // `create_document`, one of the writes the scripted assistant proposes,
  // mutates the in-memory project so an approved action shows up on the page,
  // as it would against the real API — and goes through the same per-project
  // gate (no view → 404, no edit → 403). `update_project` is the gated
  // `PUT /projects/{id}` of handleProjectSharing below.
  const withEditableProject = (projectId, onFound) => collectJson(req, res, (rawBody) => {
    const detail = mockProjectDetails[projectId];
    const gate = editGate(projectId);
    if (gate) {
      res.writeHead(gate.status);
      res.end(JSON.stringify(gate.payload));
      return;
    }
    sendJson(res, 200, onFound(detail, rawBody ?? {}));
  });
  const MOCK_BLANK_TEMPLATES = {
    prfaq: '# Press release\n\n## Headline\n\n_One sentence a customer would understand._\n\n# FAQ\n\n**Q:** \n\n**A:** \n',
    prd: '# Overview\n\n_What we are building and why now._\n\n# Requirements\n\n| # | Requirement | Priority |\n|---|---|---|\n| 1 | | |\n',
  };
  const projectDocumentsMatch = url.pathname.match(/^\/projects\/([^/]+)\/documents$/);
  if (req.method === 'POST' && projectDocumentsMatch && !(key in handlers)) {
    withEditableProject(projectDocumentsMatch[1], (detail, body) => {
      // prfaq / prd = written by hand from the blank template (shared/human_documents.py).
      const handWritten = body.document_type === 'prfaq' || body.document_type === 'prd';
      // A saved persona focus group (shared/focus_group_documents.py): always synthetic, its cited reviews its lineage.
      const focusGroup = body.document_type === 'focus_group';
      const derivation = focusGroup && body.derivation && typeof body.derivation === 'object' ? body.derivation : null;
      const document = {
        document_id: `doc_${Date.now()}`,
        document_type: handWritten || focusGroup ? body.document_type : 'custom',
        ...(focusGroup ? {
          synthetic: true, derivation: { kind: 'focus_group', ...derivation },
          input_feedback_ids: Array.isArray(derivation?.feedback_ids) ? derivation.feedback_ids : [],
        } : {}),
        title: typeof body.title === 'string' ? body.title : 'Untitled',
        content: typeof body.content === 'string' && body.content !== ''
          ? body.content
          : (handWritten ? MOCK_BLANK_TEMPLATES[body.document_type] : ''),
        created_at: new Date().toISOString(),
        ...(handWritten ? {
          origin: 'human', created_by_sub: MOCK_CALLER.sub, version: 1, methodology: humanMethodology(body.document_type),
        } : {}),
      };
      detail.documents.push(document);
      detail.project.document_count = detail.documents.length;
      return { success: true, document_id: document.document_id, document };
    });
    return;
  }
  if (req.method === 'GET' && projectDetailMatch && !(key in handlers)) {
    const projectId = projectDetailMatch[1];
    const detail = mockProjectDetails[projectId];
    if (detail && projectAccess(projectId).can_view) {
      sendJson(res, 200, {
        ...detail, project: decorateProject(detail.project, { withMembers: true }), methodology: projectMethodology(detail),
        // Each document's list section and a prototype's pin form, computed on read and never stored
        // (lambda/shared/document_sections.py, prototype_pins.py pin_form_view).
        documents: detail.documents.map((document) => ({ ...document, section: mockDocumentSection(document.document_type), ...pinFormView(document) })),
      });
    } else {
      sendJson(res, 404, { error: 'Project not found' });
    }
    return;
  }

  // PUT/DELETE /projects/{id} and the sharing routes (visibility, members,
  // owner). Same exact-key precedence: an exact route key (`handlers`) is never
  // read as an update of a project called "prioritization".
  const sharingMatch = url.pathname.match(/^\/projects\/([^/]+)(?:\/((?:visibility|members|owner)(?:\/.*)?))?$/);
  const isProjectWrite = sharingMatch && !sharingMatch[2] && (req.method === 'PUT' || req.method === 'DELETE');
  if (sharingMatch && (isProjectWrite || sharingMatch[2]) && !(key in handlers)) {
    collectJson(req, res, (body) => {
      const rest = sharingMatch[2] ? sharingMatch[2].split('/') : [];
      const result = handleProjectSharing(req.method, sharingMatch[1], rest, body, url.searchParams)
        ?? reply(404, { error: 'Not found' });
      res.writeHead(result.status);
      res.end(JSON.stringify(result.payload));
    });
    return;
  }

  // Project jobs polling (research/persona generation) — none running
  // locally. Same exact-key precedence rule as above, and unknown project
  // ids 404 like the real API instead of masking bad-id bugs with an
  // empty list.
  // Single-job polling for product-report jobs (issue #179). Every other job
  // flow (personas, documents, research, prototypes) is owned by
  // mock-project-actions.js, which claims its own job ids before this runs.
  const jobStatusMatch = url.pathname.match(/^\/projects\/([^/]+)\/jobs\/([^/]+)$/);
  if (req.method === 'GET' && jobStatusMatch) {
    const entry = mockProductJobs[jobStatusMatch[2]];
    if (!entry || entry.projectId !== jobStatusMatch[1]) {
      sendJson(res, 404, { success: false, error: 'Job not found' });
      return;
    }
    sendJson(res, 200, pollProductJob(entry));
    return;
  }

  // Product context: load / per-field persist (issue #179).
  const productContextMatch = url.pathname.match(/^\/projects\/([^/]+)\/product-context$/);
  if (productContextMatch) {
    const projectId = productContextMatch[1];
    if (!mockProjectDetails[projectId]) {
      sendJson(res, 404, { success: false, error: 'Project not found' });
      return;
    }
    if (req.method === 'GET') {
      sendJson(res, 200, { context: getProductContext(projectId) });
      return;
    }
    if (req.method === 'PUT') {
      collectJson(req, res, (body) => {
        const context = getProductContext(projectId);
        // Allowlist assignment: only known context fields, string values —
        // keeps the mock contract-faithful and immune to __proto__ keys.
        for (const field of Object.keys(emptyProductContext())) {
          if (body && typeof body[field] === 'string') {
            context[field] = body[field];
          }
        }
        // field_meta: the form's saves are a person's (7.104.00; GET …/product-proposals/latest answers it).
        markPersonFields(projectId, body, MOCK_CALLER.sub);
        sendJson(res, 200, { context });
      });
      return;
    }
    sendJson(res, 405, { success: false, error: 'Method not allowed' });
    return;
  }

  // Product docs: list / presigned upload / delete (issue #179). The
  // "presigned URL" points back at this mock (/mock-upload/...), where the
  // PUT flips the doc from pending to ready. The 7.104.00 source routes (links,
  // answers, …/uploaded, …/refresh) are mock-product-sources.js's.
  const productDocsMatch = url.pathname.match(/^\/projects\/([^/]+)\/product-docs(?:\/([^/]+))?$/);
  if (productDocsMatch) {
    const projectId = productDocsMatch[1];
    const docSegment = productDocsMatch[2];
    if (!mockProjectDetails[projectId]) {
      sendJson(res, 404, { success: false, error: 'Project not found' });
      return;
    }
    const docs = mockProductDocs[projectId] ?? (mockProductDocs[projectId] = []);
    if (req.method === 'GET' && !docSegment) {
      advanceProductDocs(docs);
      sendJson(res, 200, { docs });
      return;
    }
    if (req.method === 'POST' && docSegment === 'upload-url') {
      collectJson(req, res, (body) => {
        if (!body || typeof body.filename !== 'string' || body.filename === '') {
          sendJson(res, 400, { success: false, error: 'filename is required' });
          return;
        }
        const contentType = typeof body.content_type === 'string' ? body.content_type : 'application/octet-stream';
        // A PDF, DOCX or PPTX declares its SHA-256 (hex), which the server signs into the PUT as S3's checksum header
        // (api/product_context.py create_upload_url); without one it is refused.
        const sha256 = typeof body.sha256 === 'string' && /^[0-9a-fA-F]{64}$/.test(body.sha256) ? body.sha256.toLowerCase() : null;
        if (isTwinRead(contentType) && sha256 === null) {
          sendJson(res, 400, { success: false, error: 'sha256 must be 64 hexadecimal characters' });
          return;
        }
        const docId = nextMockId('doc');
        // Every source carries the nine 7.104.00 fields (mock-product-sources.js productDocRow).
        docs.push(productDocRow({
          doc_id: docId, filename: body.filename,
          content_type: contentType,
          size_bytes: Number.isFinite(body.size_bytes) ? body.size_bytes : 0,
          status: 'pending',
        }));
        const checksum = isTwinRead(contentType) && sha256 !== null
          ? { 'x-amz-checksum-sha256': Buffer.from(sha256, 'hex').toString('base64') }
          : {};
        res.writeHead(200);
        res.end(JSON.stringify({
          doc_id: docId,
          presigned_url: `http://${req.headers.host}/mock-upload/${projectId}/${docId}`,
          headers: { 'Content-Type': contentType, ...checksum },
        }));
      });
      return;
    }
    if (req.method === 'DELETE' && docSegment) {
      const index = docs.findIndex(d => d.doc_id === docSegment);
      if (index === -1) {
        sendJson(res, 404, { success: false, error: 'Document not found' });
        return;
      }
      docs.splice(index, 1);
      sendJson(res, 200, { success: true });
      return;
    }
    sendJson(res, 405, { success: false, error: 'Method not allowed' });
    return;
  }

  // Mock "S3" upload target for the presigned PUT: drain the bytes and flip
  // the doc to ready, mimicking the extract pipeline.
  const mockUploadMatch = url.pathname.match(/^\/mock-upload\/([^/]+)\/([^/]+)$/);
  if (req.method === 'PUT' && mockUploadMatch) {
    const doc = (mockProductDocs[mockUploadMatch[1]] ?? []).find(d => d.doc_id === mockUploadMatch[2]);
    let bytes = 0;
    req.on('data', chunk => { bytes += chunk.length; });
    req.on('end', () => {
      if (!doc) {
        sendJson(res, 404, { success: false, error: 'Upload target not found' });
        return;
      }
      // A PDF, DOCX or PPTX waits for its POST …/uploaded (the twin reads it, mock-product-sources.js); MD, TXT
      // and images are read by the S3 extractor, which the PUT stands for here.
      if (!isTwinRead(doc.content_type)) {
        doc.status = 'ready';
        doc.extracted_chars = bytes; // bytes ≈ chars is close enough for a mock
        doc.method = doc.content_type.startsWith('image/') ? 'model' : 'text';
      }
      sendJson(res, 200, { success: true });
    });
    return;
  }

  // Kick off a product report job (issue #179); completion is driven by the
  // single-job poll route above.
  const productReportMatch = url.pathname.match(/^\/projects\/([^/]+)\/product-report$/);
  if (req.method === 'POST' && productReportMatch) {
    const projectId = productReportMatch[1];
    if (!mockProjectDetails[projectId]) {
      sendJson(res, 404, { success: false, error: 'Project not found' });
      return;
    }
    const jobId = nextMockId('job');
    mockProductJobs[jobId] = {
      projectId,
      polls: 0,
      documentAppended: false,
      job: {
        success: true, job_id: jobId, job_type: 'generate_product_report',
        status: 'pending', progress: 0, created_at: new Date().toISOString(),
      },
    };
    res.writeHead(200);
    // status mirrors the stored job so poll traces read consistently.
    res.end(JSON.stringify({ success: true, job_id: jobId, status: 'pending', message: 'Report generation started' }));
    return;
  }

  // Handle feedback form stats by ID
  if (req.method === 'GET' && url.pathname.match(/^\/feedback-forms\/[^/]+\/stats$/)) {
    const formId = url.pathname.split('/')[2];
    const form = formsOf(req).find((item) => item.form_id === formId);
    const stats = form === undefined && readsOwnData(req) ? undefined : mockFormStats[formId];
    if (stats) {
      sendJson(res, 200, { success: true, form_id: formId, stats: form === undefined ? stats : listedStats(form, stats) });
    } else {
      // Honest 404 for unknown forms so dev doesn't mask client bugs.
      sendJson(res, 404, { success: false, error: 'Form not found' });
    }
    return;
  }

  // User admin by username (issue #177). Exact-key routes ('GET /users',
  // 'POST /users') win; unknown usernames 404 like the real API.
  const userMatch = url.pathname.match(/^\/users\/([^/]+)(?:\/(group|reset-password|enable|disable|platform-admin))?$/);
  if (userMatch && !(key in handlers)) {
    const username = decodeURIComponent(userMatch[1]);
    const action = userMatch[2];
    let rawBody = '';
    req.on('data', chunk => rawBody += chunk);
    req.on('end', () => {
      const user = mockUsers.find(u => u.username === username);
      if (!user) {
        sendJson(res, 404, { success: false, error: 'User not found' });
        return;
      }
      let parsedBody = null;
      if (rawBody) {
        try {
          parsedBody = JSON.parse(rawBody);
        } catch {
          sendJson(res, 400, { success: false, error: 'Invalid JSON body' });
          return;
        }
      }
      const result = handleUserAction(req.method, user, action, parsedBody);
      res.writeHead(result.status);
      res.end(JSON.stringify(result.payload));
    });
    return;
  }

  if (handleParameterizedExtras(req, res, url)) return;

  const handler = handlers[key];
  if (handler) {
    let body = '';
    req.on('data', chunk => body += chunk);
    req.on('end', () => {
      // Guard against malformed JSON bodies so a bad request can't crash
      // the dev server (an uncaught throw here kills the process).
      let parsedBody = null;
      if (body) {
        try {
          parsedBody = JSON.parse(body);
        } catch {
          sendJson(res, 400, { success: false, error: 'Invalid JSON body' });
          return;
        }
      }
      const result = scopedMetric(key, handler(parsedBody, url.searchParams, req), {
        categoryCounts: handlers['GET /metrics/categories']().categories,
        searchParams: url.searchParams,
      });
      // Handlers may signal a non-200 status (matching the real API's error
      // contract) by returning { __status, body }.
      if (result && typeof result.__status === 'number') {
        res.writeHead(result.__status);
        res.end(JSON.stringify(result.body));
        return;
      }
      sendJson(res, 200, result);
    });
  } else {
    sendJson(res, 404, { error: 'Not found' });
  }
});

// The fake voice session's WebSocket (mock-voice.js, 7.69.00); any other upgrade is refused.
server.on('upgrade', (req, socket) => {
  if (!handleVoiceUpgrade(req, socket)) socket.destroy();
});

// PORT unset, empty or not a number: 3001. PORT=0: any free port, which the ready line below names (the mock tests use it, so no port is
// chosen first and bound later, the gap another process could take it in).
const PORT = process.env.PORT === '0' ? 0 : Number(process.env.PORT) || 3001;
// Loopback only: this dev mock has no authentication (every caller is an admin),
// so it must never be reachable from other machines on the network.
const HOST = '127.0.0.1';
server.listen(PORT, HOST, () => {
  const { port } = server.address();
  console.log(`Mock API server running at http://localhost:${port} (bound to ${HOST})`);
  console.log('Use this URL in the frontend Settings page');
});
