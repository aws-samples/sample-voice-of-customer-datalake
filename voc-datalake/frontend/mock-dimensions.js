// Dimensions, tags, source profiles and erasure mock, in the wire shapes of the
// KVD contract (shared/dimension_config.py, shared/source_profiles.py,
// settings_handler / metrics_handler / feedback_edit_handler):
//
//   GET|PUT /settings/dimensions        {dimensions, updated_at} / {success, dimensions}
//   GET|PUT /settings/sources           {sources, default_pii, default_pii_saved, feedback_form_pii} / {success,
//                                       sources, default_pii, default_pii_saved, feedback_form_pii}  (the mock caller
//                                       is an admin; a profile sets no retention window since 7.133.00: 400;
//                                       `default_pii` and `default_pii_read` optional on PUT, 7.122.00)
//   GET|PUT /settings/retention-windows {windows, state, updated_at} / {success, windows}  (the platform's
//                                       retention defaults; a window needs retention_legal_basis on PUT;
//                                       X-Workspace-Id: 400)
//   GET|POST /settings/erasure          {jobs, sources} / 202 {job}  (only the value's sha256 is kept;
//                                       field 'source' = a whole source, with `confirm` repeating it;
//                                       `legal_basis` required, mock-legal-basis.js; X-Workspace-Id: that
//                                       workspace's jobs only, and no whole-source erasure but in default; once
//                                       moved, the deployment takes an erasure by email only (409
//                                       moved_into_default, 7.606.00); an erasure by email
//                                       without a source walks the ballots phase, 7.170.00: BALLOT_ACCOUNTS)
//   POST /settings/erasure/{id}/resolve-participants  {success, job_id, participants_resolution} (8.00.00,
//                                       mock-erasure-resolution.js)
//   POST /settings/erasure/agent-memory-lift  {success, lift} (8.00.00, mock-agent-memory-lift.js)
//   GET /metrics/dimensions?key=…       {key, period_days, is_partial, values, unassigned}
//   PUT /feedback/{id}/dimensions       {success, feedback_id, dimensions, tags}
//
// Stateful for the life of the process. The fixtures: `product` with a child
// `module` (parent link + parent_value), `user_type`; profiles including a
// restricted `support_tickets` (pii redact, a platform window of 365 days, set before 6.00.00 so it has no
// retention_legal_basis: the Sources page flags it, and a save must add one). Fixture feedback is
// stamped by seedDimensionFixtures so filters and chips have data in dev.
// The `channel` / `dims` / `tag` filters and the entities additions are shared
// with mock-server.js through attributeFilterOf / entityExtras.
// Wired into mock-server.js by handleDomainModules.

import { createHash, randomBytes } from 'node:crypto';
import { REASON_DIMENSIONS_EDIT, stampManualEdit } from './mock-edit-stamp.js';
import { facetFilterOf } from './mock-facets.js';
import { LIFT_ROUTE, liftRefusal } from './mock-agent-memory-lift.js';
import { RESOLVABLE_JOB, RESOLVE_ROUTE, resolveParticipants } from './mock-erasure-resolution.js';
import { legalBasisError } from './mock-legal-basis.js';
import { feedbackTypeDimension, isBuiltinDimension, stampFeedbackTypes } from './mock-feedback-types.js';
import { isDeploymentMoved } from './mock-workspaces.js';

const MAX_DIMENSIONS = 10;
const MAX_VALUES = 200;
const MAX_PROFILES = 50;
const MAX_TAGS = 20;
const KEY_RE = /^[a-z][a-z0-9_]{0,31}$/;
const VALUE_RE = /^[^\s#,:]{1,64}$/;
const TAG_RE = /^[^\s#,:][^#,:\p{Cc}]{0,63}$/u;
const SOURCE_ID_RE = /^[a-z0-9][a-z0-9_-]{0,47}$/;
const RESERVED = new Set(['category', 'subcategory', 'source', 'channel', 'tag', 'tags', 'sentiment', 'urgency', 'days', 'limit', 'offset', 'q']);
const PII = ['allow', 'redact', 'summary_only'];
const ERASURE_FIELDS = ['author', 'source_id', 'csv_row_id', 'email', 'ballot_id', 'source'];
/** A room vote's ballot id (8.00.00, shared/prioritization_keys.py `ROOM_BALLOT_ID_RE`): 32 lowercase hex. */
const ROOM_BALLOT_ID = /^[0-9a-f]{32}$/;
const SENTIMENTS = ['positive', 'negative', 'neutral', 'mixed'];
const CALLER = 'admin-demo';

const now = () => new Date().toISOString();

const state = {
  // The built-in feedback_type first (mock-feedback-types.js), then the admin-defined ones.
  dimensions: [
    feedbackTypeDimension(),
    {
      key: 'product', label: 'Product', description: 'Which product the feedback is about', infer: true,
      values: [
        { name: 'mobile_app', label: 'Mobile app' },
        { name: 'web_shop', label: 'Web shop' },
        { name: 'partner_portal', label: 'Partner portal' },
      ],
    },
    {
      key: 'module', label: 'Module', infer: true, parent: 'product',
      values: [
        { name: 'login', label: 'Login', parent_value: 'mobile_app' },
        { name: 'push_notifications', label: 'Push notifications', parent_value: 'mobile_app' },
        { name: 'checkout', label: 'Checkout', parent_value: 'web_shop' },
        { name: 'search', label: 'Search' },
        { name: 'invoicing', label: 'Invoicing', parent_value: 'partner_portal' },
      ],
    },
    {
      key: 'user_type', label: 'User type', description: 'Who wrote it', infer: false,
      values: [{ name: 'customer', label: 'Customer' }, { name: 'partner', label: 'Partner' }],
    },
  ],
  dimensionsUpdatedAt: now(),
  // No profile holds a retention window (7.133.00): the windows are the platform row's, `windows` below.
  sources: [
    { id: 'webscraper', label: 'Web scraper', pii: 'allow', restricted: false, dimension_defaults: {}, tags: [] },
    { id: 'manual_import', label: 'Manual import', pii: 'allow', restricted: false, dimension_defaults: {}, tags: [] },
    { id: 'feedback_form', label: 'Feedback forms', pii: 'allow', restricted: false, dimension_defaults: { user_type: 'customer' }, tags: [] },
    { id: 'sales_csv', label: 'Sales CSV', pii: 'allow', restricted: false, dimension_defaults: { user_type: 'partner' }, tags: ['sales'] },
    { id: 'support_tickets', label: 'Support tickets', pii: 'redact', restricted: true, dimension_defaults: {}, tags: ['support'] },
    // A Radar source (docs/radar.md): another brand's reviews, served by mock-radar.js.
    {
      id: 'rival_reviews', label: 'Rival reviews', pii: 'redact', restricted: false, dimension_defaults: {}, tags: [],
      radar_brand: 'Acme', radar_domains: ['acme.example'],
    },
  ],
  // The default PII policy of the sources without a profile (7.122.00): absent, as on a deployment made before it,
  // so the Sources page shows Keep as received with its legacy hint until a save names one.
  sourcesDefaultPii: undefined,
  // (8.00.00) The profiles row's version, answered as `etag`: each save moves it, and a save sent with another
  // `base_etag` is a 409 (settings_handler.py `_sources_etag`).
  sourcesRevision: 0,
  // The platform's retention defaults (`PLATFORM#retention`, shared/retention_defaults.py), as the upgrade step left
  // them (`stripped`): support_tickets' window, moved from a profile saved before 6.00.00 (no basis).
  windows: [{ id: 'support_tickets', retention_days: 365, retention_legal_basis: null }],
  windowsUpdatedAt: now(),
  // Newest first. One finished deployment erasure is seeded so the panel's preview shows a job that owes its lineage
  // marks (the registries not backfilled: the operator's) and kept an upload for review (7.97.00, 3g-ui).
  erasureJobs: [{
    job_id: 'er_mockowed0001', status: 'completed', field: 'author', value_hash: 'e'.repeat(64),
    legal_basis: 'Erasure request (preview)', deleted_items: 2, deleted_objects: 2, deleted_radar_items: 0,
    artifacts_marked: 0, started_by: 'admin@example.com', created_at: '2026-01-05T09:00:00Z',
    finished_at: '2026-01-05T09:02:00Z', phase: 'lineage', review_registries: 'not_backfilled', lineage_owed: true,
    incomplete_reason: "this run's lineage marks are owed, the review registries are not backfilled: ask the "
      + "deployment's operator to run scripts/projects/backfill_review_registries.py --apply; then the next erasure "
      + 'of the deployment, or the next daily retention window, makes them on its own',
    lineage_owed_reason: 'not_backfilled', lineage_owed_mode: 'erase',
    // An upload (it holds others' rows too) and a stored copy (7.178.00: under an item's raw root, not its own
    // archive; it may hold only the erased row): the panel lists each apart.
    files_needing_review: {
      count: 2, keys: ['raw/csv_upload/2026/01/05/survey.csv', 'raw/web_reviews/2026/01/05/r-17.json'], more: false,
    },
  }, { ...RESOLVABLE_JOB }],
};

// ── Fixtures on the shared feedback ──────────────────────────────────────────

const SEED = {
  1: { dimensions: { product: 'web_shop', module: 'checkout', user_type: 'customer' }, sources: { product: 'ai', module: 'ai', user_type: 'profile' }, tags: ['delivery_delay'], author: 'Jordan P.' },
  2: { dimensions: { product: 'mobile_app', module: 'login' }, sources: { product: 'source', module: 'manual' }, tags: ['vip', 'support'] },
  3: { dimensions: { product: 'partner_portal', user_type: 'partner' }, sources: { product: 'category', user_type: 'profile' }, tags: ['sales'], pii_policy: 'redact' },
  4: { dimensions: { product: 'mobile_app' }, sources: { product: 'ai' }, pii_policy: 'summary_only' },
};

/** Stamp the first fixture items with dimensions / tags / a policy (once, at startup). */
export function seedDimensionFixtures(feedback) {
  for (const item of feedback) {
    const seed = SEED[item.feedback_id];
    if (!seed) continue;
    item.dimensions = { ...seed.dimensions };
    item.dimension_sources = { ...seed.sources };
    if (seed.tags) item.tags = [...seed.tags];
    if (seed.author) item.author = seed.author;
    if (seed.pii_policy) item.pii_policy = seed.pii_policy;
  }
  stampFeedbackTypes(feedback);
}

export const sourceProfiles = () => state.sources;
export const dimensionsConfig = () => state.dimensions;

// ── Validation (the client-safe messages of the real validators) ─────────────

function validateValue(value, dimension, parent) {
  if (!value || typeof value.name !== 'string' || !VALUE_RE.test(value.name)) return `Invalid value name in "${dimension.key}"`;
  if (value.parent_value !== undefined && !(parent?.values || []).some((v) => v.name === value.parent_value)) {
    return `Value "${value.name}" names a parent_value that is not in "${dimension.parent}"`;
  }
  return null;
}

function validateDimension(dimension, byKey) {
  if (!dimension || typeof dimension.key !== 'string' || !KEY_RE.test(dimension.key)) return 'Dimension keys must be lowercase snake_case';
  if (RESERVED.has(dimension.key)) return `"${dimension.key}" is a reserved name`;
  if (!Array.isArray(dimension.values) || dimension.values.length > MAX_VALUES) return `At most ${MAX_VALUES} values per dimension`;
  const parent = dimension.parent === undefined ? undefined : byKey.get(dimension.parent);
  if (dimension.parent !== undefined && (!parent || parent.parent !== undefined || parent.key === dimension.key)) {
    return `"${dimension.key}" must name another top-level dimension as its parent`;
  }
  const names = new Set();
  for (const value of dimension.values) {
    const error = validateValue(value, dimension, parent);
    if (error) return error;
    if (names.has(value.name)) return `Duplicate value "${value.name}" in "${dimension.key}"`;
    names.add(value.name);
  }
  return null;
}

function validateDimensions(dimensions) {
  if (!Array.isArray(dimensions) || dimensions.length > MAX_DIMENSIONS) return `At most ${MAX_DIMENSIONS} dimensions`;
  const byKey = new Map(dimensions.filter((d) => d && typeof d.key === 'string').map((d) => [d.key, d]));
  if (byKey.size !== dimensions.length) return 'Dimension keys must be unique';
  for (const dimension of dimensions) {
    const error = validateDimension(dimension, byKey);
    if (error) return error;
  }
  return null;
}

function validTags(tags) {
  return Array.isArray(tags) && tags.length <= MAX_TAGS && tags.every((t) => typeof t === 'string' && TAG_RE.test(t.trim()));
}

function resolves(key, value) {
  const dimension = state.dimensions.find((d) => d.key === key);
  return Boolean(dimension && dimension.values.some((v) => v.name === value));
}

function validateProfile(profile, ids) {
  if (!profile || typeof profile.id !== 'string' || !SOURCE_ID_RE.test(profile.id)) return 'Source ids must be lowercase letters, digits, "_" or "-"';
  if (ids.has(profile.id)) return `Duplicate source id "${profile.id}"`;
  ids.add(profile.id);
  if (!PII.includes(profile.pii ?? 'allow')) return 'pii must be allow, redact or summary_only';
  // A profile sets no window (shared/source_profiles.py `window_fields_problem`): PUT /settings/retention-windows does.
  const windowField = ['retention_days', 'retention_legal_basis'].find((field) => isSet(profile[field]));
  if (windowField) return `Source "${profile.id}": retention windows are the platform's retention defaults, set through PUT /settings/retention-windows, so a source profile cannot set ${windowField}`;
  const defaults = profile.dimension_defaults ?? {};
  if (Object.entries(defaults).some(([key, value]) => !resolves(key, value))) return `Unknown dimension default on "${profile.id}"`;
  if (!validTags(profile.tags ?? [])) return `Invalid tags on "${profile.id}"`;
  // (8.00.00) The model's name and address pass: a real boolean or absent (shared/dimension_config.py strict_bool).
  if (profile.pii_llm !== undefined && profile.pii_llm !== null && typeof profile.pii_llm !== 'boolean') {
    return `Source "${profile.id}" pii_llm must be true or false`;
  }
  return null;
}

/** Whether a field as sent names something (null, a blank string and an empty list name nothing). */
function isSet(value) {
  if (value === null || value === undefined) return false;
  if (typeof value === 'string') return value.trim() !== '';
  return !(Array.isArray(value) && value.length === 0);
}

/** One window as sent, or an error: whole days 30-3650 and a legal basis (shared/retention_defaults.py). */
function windowError(window, ids) {
  if (!window || typeof window.id !== 'string' || !SOURCE_ID_RE.test(window.id)) return 'A retention window names a source id of 1-48 characters of a-z, 0-9, "_" or "-"';
  if (ids.has(window.id)) return 'Each source has at most one retention window';
  ids.add(window.id);
  const days = window.retention_days ?? null;
  if (days === null) return null;
  if (!Number.isInteger(days) || days < 30 || days > 3650) return 'retention_days must be null or 30-3650';
  const what = `Source "${window.id}" retention_legal_basis`;
  const basis = window.retention_legal_basis;
  if (typeof basis !== 'string' || !basis.trim()) return `${what} is required when retention_days is set`;
  return legalBasisError(basis, what);
}

/** The platform's windows (`PUT /settings/retention-windows`): the deployment's admins only, never in a workspace. */
function putWindows(req, body) {
  if (erasureWorkspace(req) !== null) return [400, { success: false, error: "The retention windows are the platform's and apply to every workspace's items: set them in Administration, not in a workspace" }];
  const windows = body?.windows;
  if (!Array.isArray(windows) || windows.length > MAX_PROFILES) return [400, { success: false, error: `At most ${MAX_PROFILES} retention windows` }];
  const ids = new Set();
  for (const window of windows) {
    const error = windowError(window, ids);
    if (error) return [400, { success: false, error }];
  }
  state.windows = windows.filter((w) => (w.retention_days ?? null) !== null)
    .map((w) => ({ id: w.id, retention_days: w.retention_days, retention_legal_basis: w.retention_legal_basis.trim() }))
    .sort((a, b) => a.id.localeCompare(b.id));
  state.windowsUpdatedAt = now();
  return [200, { success: true, windows: state.windows }];
}

function getWindows(req) {
  if (erasureWorkspace(req) !== null) return [400, { success: false, error: "The retention windows are the platform's and apply to every workspace's items: set them in Administration, not in a workspace" }];
  return [200, { windows: state.windows, state: 'stripped', updated_at: state.windowsUpdatedAt }];
}

function normalizedProfile(p) {
  const brand = typeof p.radar_brand === 'string' ? p.radar_brand.trim() : '';
  return {
    id: p.id, label: typeof p.label === 'string' && p.label.trim() ? p.label.trim() : p.id,
    pii: p.pii ?? 'allow',
    restricted: p.restricted === true,
    dimension_defaults: { ...(p.dimension_defaults ?? {}) }, tags: [...(p.tags ?? [])],
    // (8.00.00) Stored only when on, like shared/source_profiles.py.
    ...(p.pii_llm === true ? { pii_llm: true } : {}),
    // Radar fields only on a Radar source, like shared/radar_brands.radar_profile_fields.
    ...(brand ? { radar_brand: brand, radar_domains: [...(p.radar_domains ?? [])] } : {}),
  };
}

// ── Filters shared with mock-server.js (/feedback, /urgent, /search, /entities, /metrics/*) ──

/** A `rating_min` / `rating_max` bound: null when absent, `{error}` unless 1-5 whole stars (the real 400). */
function starsParam(searchParams, name) {
  const raw = (searchParams?.get(name) || '').trim();
  if (!raw) return { value: null };
  return /^[1-5]$/.test(raw) ? { value: Number(raw) } : { error: `${name} must be a whole number of stars from 1 to 5` };
}

/** True when `item.rating` is within the bounds; an unrated item is refused once a bound is set. */
function ratingAdmits(item, min, max) {
  if (min === null && max === null) return true;
  const rating = Number(item.rating);
  if (!Number.isFinite(rating) || rating <= 0) return false;
  return (min === null || rating >= min) && (max === null || rating <= max);
}

/**
 * The `channel` / `dims` / `tag` / `rating_min` / `rating_max` filter of a request
 * as a predicate, or `{error}` for a malformed `dims` or rating (the real routes answer 400).
 */
// `key:a|b` accepts either value; the choice `~unset` accepts an item with no value for
// the key (shared/item_filters.py: the Problems page keeps reviews not typed yet in view).
const UNSET_CHOICE = '~unset';
function dimensionAdmits(actual, wanted) {
  const choices = [wanted, ...wanted.split('|').filter(Boolean)];
  if (typeof actual !== 'string' || actual === '') return choices.includes(UNSET_CHOICE);
  return choices.includes(actual);
}

// The most choices one `dims` list holds: every configured value plus `~unset` (dimension_config._MAX_DIMS_CHOICES).
const MAX_DIMS_CHOICES = MAX_VALUES + 1;

/**
 * One `dims` pair's value: a dimension value, or a `|` list of them, each well-formed, exactly like
 * `dimension_config._is_dims_value`: empty choices (`a||b`) are skipped, and a list holds at most
 * MAX_DIMS_CHOICES choices.
 */
function isDimsValue(value) {
  if (VALUE_RE.test(value)) return true;
  const choices = value.split('|').filter(Boolean);
  return choices.length > 0 && choices.length <= MAX_DIMS_CHOICES && choices.every((choice) => VALUE_RE.test(choice));
}

export function attributeFilterOf(searchParams) {
  // source / category / subcategory / sentiment / usefulness lists (mock-facets.js).
  const facets = facetFilterOf(searchParams);
  if (facets.error) return { error: facets.error };
  const channel = searchParams?.get('channel') || '';
  const tag = (searchParams?.get('tag') || '').toLowerCase();
  const rawDims = searchParams?.get('dims') || '';
  const pairs = rawDims ? rawDims.split(',').map((pair) => pair.split(':')) : [];
  if (pairs.length > MAX_DIMENSIONS || pairs.some((p) => p.length !== 2 || !KEY_RE.test(p[0]) || !isDimsValue(p[1]))) {
    return { error: 'dims must be key:value pairs separated by commas' };
  }
  const min = starsParam(searchParams, 'rating_min');
  const max = starsParam(searchParams, 'rating_max');
  const ratingError = min.error ?? max.error;
  if (ratingError) return { error: ratingError };
  return {
    admits: (item) => facets.admits(item) && (!channel || item.source_channel === channel)
      && (!tag || (item.tags || []).some((t) => t.toLowerCase() === tag))
      && pairs.every(([key, value]) => dimensionAdmits((item.dimensions || {})[key], value))
      && ratingAdmits(item, min.value, max.value),
  };
}

const countBy = (items, values) => items.reduce((acc, item) => {
  for (const value of values(item)) if (value) acc[value] = (acc[value] || 0) + 1;
  return acc;
}, {});

/** The contract's entities additions: channels, top-50 tags, dimensions. */
export function entityExtras(items) {
  const tags = Object.entries(countBy(items, (i) => i.tags || []))
    .sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0])).slice(0, 50);
  const dimensions = Object.fromEntries(state.dimensions.map((d) => [d.key, countBy(items, (i) => [(i.dimensions || {})[d.key]])]));
  return { channels: countBy(items, (i) => [i.source_channel]), tags: Object.fromEntries(tags), dimensions };
}

// ── Routes ──────────────────────────────────────────────────────────────────

function putDimensions(body) {
  // Built-in entries in the body are ignored, never stored (shared/dimension_config.validate_dimensions).
  const custom = Array.isArray(body?.dimensions) ? body.dimensions.filter((d) => !isBuiltinDimension(d)) : body?.dimensions;
  const error = validateDimensions(custom);
  if (error) return [400, { success: false, error }];
  state.dimensions = [
    feedbackTypeDimension(),
    ...custom.map((d) => ({ ...d, infer: d.infer !== false, values: d.values.map((v) => ({ ...v })) })),
  ];
  state.dimensionsUpdatedAt = now();
  return [200, { success: true, dimensions: state.dimensions }];
}

/** `{default_pii, default_pii_saved, feedback_form_pii}` (settings_handler.py `_default_view` and the forms
 *  source's policy): the stored default, else the legacy one (the mock's sources are the deployment's: `allow`, a
 *  deployment made before 7.122.00); the forms' own profile, else that default. */
function defaultView() {
  const defaultPii = state.sourcesDefaultPii ?? 'allow';
  const forms = state.sources.find((p) => p.id === 'feedback_form');
  return { default_pii: defaultPii, default_pii_saved: state.sourcesDefaultPii !== undefined, feedback_form_pii: forms?.pii ?? defaultPii,
    etag: `sources-${state.sourcesRevision}` };
}

/** (8.00.00) A save's `base_etag` as put_sources_route reads it: absent, nothing to check; not a short string, 400;
 *  another version than the stored one, 409. Null when the save may go on. */
function staleSourcesBase(base) {
  if (base === undefined) return null;
  if (typeof base !== 'string' || base.length > 64) return [400, { success: false, error: 'base_etag must be a string of at most 64 characters' }];
  if (base !== `sources-${state.sourcesRevision}`) return [409, { success: false, error: 'The source settings were changed by someone else meanwhile; reload and save again' }];
  return null;
}

/** A save's `default_pii` and `default_pii_read` as put_sources_route checks them: an answer to refuse with, or null. */
function refusedDefaultPii(body, requested) {
  if (requested === undefined) return null;
  if (!PII.includes(requested)) return [400, { success: false, error: `default_pii must be one of ${PII.join(', ')}` }];
  if (!Object.hasOwn(body, 'default_pii_read')) return null;
  const read = body.default_pii_read;
  if (read !== null && !PII.includes(read)) return [400, { success: false, error: `default_pii_read must be null or one of ${PII.join(', ')}` }];
  if (read !== (state.sourcesDefaultPii ?? null)) return [409, { success: false, error: 'The default PII policy was changed by someone else meanwhile; reload and save again' }];
  return null;
}

/**
 * PUT /settings/sources as put_sources_route: `default_pii` optional, one of the three (400 otherwise), kept as
 * stored when absent (absent stays absent); with it, `default_pii_read` (null or one of the three, 400 otherwise),
 * a 409 when the stored default is not the one read; a profile sent without `pii` keeps its stored policy, or, new,
 * starts at the default once saved, else `redact`.
 */
function putSources(body) {
  const sources = body?.sources;
  if (!Array.isArray(sources) || sources.length > MAX_PROFILES) return [400, { success: false, error: `At most ${MAX_PROFILES} source profiles` }];
  const requested = body && Object.hasOwn(body, 'default_pii') ? body.default_pii : undefined;
  const refused = refusedDefaultPii(body, requested);
  if (refused) return refused;
  const stale = staleSourcesBase(body?.base_etag);
  if (stale) return stale;
  const ids = new Set();
  for (const profile of sources) {
    const error = validateProfile(profile, ids);
    if (error) return [400, { success: false, error }];
  }
  const storedPii = new Map(state.sources.map((p) => [p.id, p.pii]));
  const saved = requested ?? state.sourcesDefaultPii;
  const newPii = saved ?? 'redact';
  state.sources = sources.map((p) => normalizedProfile({ ...p, pii: p.pii ?? storedPii.get(p.id) ?? newPii }));
  state.sourcesDefaultPii = saved;
  state.sourcesRevision += 1;
  return [200, { success: true, sources: state.sources, ...defaultView() }];
}

/**
 * The worker's phases, in order (lambda/jobs/retention/handler.py `_phases`): the items, the Radar
 * reviews, the feedback boards (an erasure by email not limited to another source; the worker's boards
 * phase, 6.02.00), the raw sweep (a whole-source erasure only), then the lineage pass, which runs only once
 * something was deleted or de-identified. One poll walks one phase; the job keeps its last phase when it completes.
 */
function erasurePhases(job) {
  const touched = job.deleted_items + job.deleted_radar_items + (job.board_items_deidentified ?? 0) > 0;
  const boards = job.field === 'email' && (job.source === undefined || job.source === 'feature_requests');
  // 7.170.00: an erasure by email without a source, the deployment's or a workspace's, walks the prioritization
  // boards' ballots (jobs/retention/board_ballots.py).
  const ballots = job.field === 'email' && job.source === undefined;
  return ['items', 'radar', ...(boards ? ['boards'] : []), ...(ballots ? ['board_ballots'] : []),
    ...(job.field === 'source' ? ['raw'] : []), ...(touched ? ['lineage'] : [])];
}

/** (7.591.00) The live child run that holds the held account's run back (a run id, as the job's row names it). */
const HOLDING_RUN = '01JE00000000000000000000C0';

/**
 * (7.588.00) Reviews by address whose erasure deletes them and reaches the voice sessions whose evidence cited them
 * (jobs/retention/voice_scratch.py, in the lineage pass): counted, as the mock counts its phases, not stored as
 * feedback (the shared fixtures name no author, and the other pages read them).
 */
const VOICE_REVIEWERS = new Map([
  ['rowan.reviewer@example.com', { reviews: 2, voiceSessions: 1 }],
].map(([address, reviewer]) => [createHash('sha256').update(address).digest('hex'), reviewer]));

/**
 * The mock's user directory for the ballots phase (7.170.00), by the sha256 of the address as typed: a verified
 * account whose two ballots the erasure erases, an account that holds its address unverified (nothing is erased;
 * the deployment's job counts it), and (7.582.00) a verified account that started an ended engineering run, whose
 * files' twelve versions the deployment's job deletes in the same phase (jobs/retention/engineering_objects.py). Any
 * other address names nobody: the phase walks and finds nothing.
 */
const BALLOT_ACCOUNTS = new Map([
  ['avery.reviewer@example.com', { verified: true, ballots: 2 }],
  ['unverified.reviewer@example.com', { verified: false, ballots: 1 }],
  ['devon.engineer@example.com', { verified: true, ballots: 0, engineeringObjects: 12 }],
  // 7.591.00: a verified account whose ended engineering run is held back by a child run it restarted, still under way
  // (it reads the run's seeds): the first erasure leaves the run, counted apart and the child named; a later one finds
  // the child ended and reaches the run's files.
  ['harper.engineer@example.com', { verified: true, ballots: 0, heldBy: HOLDING_RUN, engineeringObjects: 6 }],
].map(([address, account]) => [createHash('sha256').update(address).digest('hex'), account]));

/** The address hashes whose held run's child has ended since a first erasure (the mock process's own state). */
const childEnded = new Set();
/** The jobs the ballots phase left a run held in: their row says `engineering_runs_complete: false`. */
const heldJobs = new Set();

/** The ballots phase's counts: on the job row only once above 0, as the worker writes its optional counters. */
function runBallotsPhase(job) {
  const account = BALLOT_ACCOUNTS.get(job.value_hash);
  if (account === undefined) return;
  if (account.verified) job.board_ballots_erased = account.ballots;
  // A workspace's own job reads a deployment account held unverified as no account (no count, complete).
  else if (!job.workspace_id) job.board_ballots_accounts_not_erased = 1;
  if (!account.verified || job.workspace_id) return;
  // The engineering runs are the deployment's: its job alone reaches their files.
  if (account.heldBy !== undefined && !childEnded.has(job.value_hash)) {
    // (7.591.00) Held: the run is left as it was, counted apart and its holding child named; the next erasure of the
    // address finds the child ended.
    job.engineering_runs_held_by_child = 1;
    job.engineering_runs_holding = { count: 1, keys: [account.heldBy], more: false };
    heldJobs.add(job.job_id);
    childEnded.add(job.value_hash);
    return;
  }
  if (account.engineeringObjects) job.engineering_objects_erased = account.engineeringObjects;
}

/** Whether the ballots phase left an account holding the address unverified (the worker's `board_ballots_complete`):
 *  the deployment's job only. */
function ballotsHeld(job) {
  const account = BALLOT_ACCOUNTS.get(job.value_hash);
  return !job.workspace_id && account !== undefined && !account.verified;
}

function erasedIds(job, shared) {
  const matches = job.field === 'source'
    ? (f) => f.source_platform === job.source
    : (f) => f.author && job.value_hash === sha256(f.author);
  return new Set(shared.mockFeedback.filter(matches).map((f) => f.feedback_id));
}

/** Personas and documents whose id lists name an erased item (the real pass marks them `erased_evidence`). */
function citingArtifacts(ids, shared) {
  const artifacts = Object.values(shared.mockProjectDetails).flatMap((d) => [...(d.personas || []), ...(d.documents || [])]);
  return artifacts.filter((a) => [...(a.input_feedback_ids || []), ...(a.evidence_feedback_ids || [])].some((id) => ids.has(id))).length;
}

/** One phase's counts. Counted, not deleted: the shared fixtures stay intact for the other pages. */
function runErasurePhase(job, phase, shared) {
  const ids = erasedIds(job, shared);
  if (phase === 'items') {
    // (7.588.00) A voice reviewer's reviews, counted (VOICE_REVIEWERS).
    job.deleted_items = ids.size + (VOICE_REVIEWERS.get(job.value_hash)?.reviews ?? 0);
    // An item's raw archive goes with it; a whole source's raw folder is swept in its own phase.
    if (job.field !== 'source') job.deleted_objects = job.deleted_items;
  } else if (phase === 'radar') {
    job.deleted_radar_items = 0; // the mock holds no Radar review written by a person
  } else if (phase === 'boards') {
    // The boards' fixtures live in mock-feature-requests.js, outside `shared`: the mock de-identifies none, and,
    // like the worker (jobs/retention/runs.py), writes `board_items_deidentified` only once it is above 0.
  } else if (phase === 'board_ballots') {
    runBallotsPhase(job);
  } else if (phase === 'raw') {
    job.deleted_objects = ids.size;
  } else {
    job.artifacts_marked = citingArtifacts(ids, shared);
    // (7.588.00) The voice sessions whose evidence cited an erased review: on the row only once above 0.
    const voiceSessions = VOICE_REVIEWERS.get(job.value_hash)?.voiceSessions ?? 0;
    if (voiceSessions > 0) job.voice_sessions_erased = voiceSessions;
  }
}

/**
 * What a finished job's row says of its walks (lambda/jobs/retention/runs.py `_job_fields`): an erasure by email
 * without a source walked the participants (and, the deployment's, its own projects) and erased everyone it found;
 * a run that names no workspace read complete review registries (registries.py `fields`). The mock owes no lineage.
 */
function outcomeFields(job) {
  const fields = job.workspace_id ? {} : { review_registries: 'complete' };
  if (job.field !== 'email' || job.source) return fields;
  // 7.170.00: the ballots phase walked; complete unless an account held the address unverified (runs.py
  // `board_ballots_fields`).
  return { ...fields, participants_walked: true, participants_complete: true,
    ...(job.workspace_id ? {} : { deployment_projects_walked: true, pins_walked: true }),
    board_ballots_walked: true, board_ballots_complete: !ballotsHeld(job),
    // 7.591.00: the held account's runs (runs.py `board_ballots_fields`): false while a run is held, true once reached.
    ...(BALLOT_ACCOUNTS.get(job.value_hash)?.heldBy === undefined ? {}
      : { engineering_runs_complete: !heldJobs.has(job.job_id) }) };
}

/** A poll moves a live job one phase: queued → running (items) → … → completed. */
function advanceErasure(job, shared) {
  if (job.status !== 'queued' && job.status !== 'running') return;
  const phases = erasurePhases(job);
  const next = job.status === 'queued' ? phases[0] : phases[phases.indexOf(job.phase) + 1];
  if (next === undefined) {
    job.status = 'completed';
    job.finished_at = now();
    Object.assign(job, outcomeFields(job));
    return;
  }
  job.status = 'running';
  job.phase = next;
  runErasurePhase(job, next, shared);
}

/** Profiles plus every source the fixtures hold data for (the real route reads METRIC#daily_source# rows). */
/** The scope's known sources: its profiles and every source a review names (the real `known_sources`); also the
 *  reprocess slice's (`GET /settings/categories/reprocess` → `sources`, 8.00.00). */
export function erasableSources(shared) {
  const ids = new Set(state.sources.map((p) => p.id));
  for (const item of shared.mockFeedback) if (SOURCE_ID_RE.test(item.source_platform || '')) ids.add(item.source_platform);
  return [...ids].sort();
}

/** The whole-source checks of the real route (shared/source_erasure.py): 400s and the deployment's live-job 409 for
 *  a live job of the source among its own (`workspace` null: its source lock ignores a workspace's jobs). A
 *  workspace's lock is `queueErasure`'s, for every field. */
function sourceErasureProblem(body, value, shared, workspace) {
  if (!SOURCE_ID_RE.test(value)) return [400, { success: false, error: 'value must be a source id when field is source' }];
  if (body.source !== undefined && body.source !== value) return [400, { success: false, error: 'source must equal value when field is source' }];
  if (body.confirm !== value) return [400, { success: false, error: 'confirm must repeat the source id' }];
  if (!erasableSources(shared).includes(value)) return [400, { success: false, error: 'Unknown source' }];
  const deploymentsLive = (j) => j.source === value && isLive(j) && j.workspace_id === undefined;
  if (workspace === null && state.erasureJobs.some(deploymentsLive)) {
    return [409, { success: false, error: 'An erasure of this source is already running' }];
  }
  return null;
}

const sha256 = (value) => createHash('sha256').update(value).digest('hex');

/** The workspace an erasure route acts in: the one X-Workspace-Id names (the mock does not model the membership
 *  checks of shared/erasure_scope.py), else null, the deployment. */
function erasureWorkspace(req) {
  const header = req.headers['x-workspace-id'];
  return typeof header === 'string' && header.trim() !== '' ? header.trim() : null;
}

function startErasure(body, shared, workspace) {
  const field = body?.field;
  const value = typeof body?.value === 'string' ? body.value.trim() : '';
  if (!ERASURE_FIELDS.includes(field) || !value || value.length > 512) {
    return [400, { success: false, error: 'field must be author, source_id, csv_row_id, email, ballot_id or source, with a value' }];
  }
  const basisError = legalBasisError(body?.legal_basis);
  if (basisError) return [400, { success: false, error: basisError }];
  const legalBasis = body.legal_basis.trim();
  const pastTheMove = pastTheMoveRefusal(field, workspace);
  if (pastTheMove) return pastTheMove;
  if (field === 'source') return startSourceErasure(body, value, shared, { legalBasis, workspace });
  const source = typeof body.source === 'string' && body.source !== '' ? body.source : undefined;
  // Any source id, as the real route's `_erasure_target` (SOURCE_ID_RE only): a person's erasure within a source names
  // any the scope has, a profile or not (7.613.00 `person_sources`).
  if (source && !SOURCE_ID_RE.test(source)) return [400, { success: false, error: 'source must be a source id' }];
  if (field === 'ballot_id' && (source || !ROOM_BALLOT_ID.test(value.toLowerCase()))) {
    return [400, { success: false, error: 'ballot_id must be the 32-character id the vote page shows, with no source' }];
  }
  if (!source && (field === 'source_id' || field === 'csv_row_id')) {
    return [400, { success: false, error: `source is required when field is ${field}` }];
  }
  return queueErasure({ field, value, source, legalBasis, workspace });
}

/** The real route's 409 while a workspace's erasure is live (shared/erasure_scope.py WORKSPACE_ERASURE_RUNNING). */
const WORKSPACE_ERASURE_RUNNING = 'An erasure is already running in this workspace; wait for it to finish';

/** A whole source's erasure: the deployment's, or a workspace's own inside it (default's, 7.475.00; acme's and
 *  juniper's, 7.615.00, as shared/erasure_scope.py `whole_source_in`). */
function startSourceErasure(body, value, shared, { legalBasis, workspace }) {
  const problem = sourceErasureProblem(body, value, shared, workspace);
  if (problem) return problem;
  return queueErasure({ field: 'source', value, source: value, legalBasis, workspace });
}

/** The deployment's refusal once moved (lambda/api/settings_handler.py `_refuse_a_deployment_erasure_past_the_move`):
 *  only an erasure by email runs without a workspace; its words shortened. */
function pastTheMoveRefusal(field, workspace) {
  if (workspace !== null || field === 'email' || !isDeploymentMoved()) return null;
  const error = field === 'source'
    ? 'This deployment has moved into its default workspace: erase a whole source from the default workspace.'
    : 'This deployment has moved into its default workspace: start an erasure by author, source id or row from the default workspace.';
  return [409, { success: false, error, code: 'moved_into_default' }];
}

/** Whether an erasure job is still live (the real locks' holders). */
const isLive = (job) => job.status === 'queued' || job.status === 'running';

/** Store a new job; in a workspace, first its one-live-erasure lock, every field alike (shared/erasure_scope.py
 *  `put_job_row`: 409 while another erasure of the workspace is live, naming it, 8.00.00 FX5: `running_job`, never
 *  what it erases). */
function queueErasure({ field, value, source, legalBasis, workspace }) {
  const running = workspace === null ? undefined : state.erasureJobs.find((j) => isLive(j) && j.workspace_id === workspace);
  if (running) {
    const { job_id, started_at = running.created_at, phase, waiting_until } = running;
    return [409, { success: false, error: WORKSPACE_ERASURE_RUNNING, running_job: { job_id, started_at, phase, waiting_until } }];
  }
  const job = {
    job_id: `er_${randomHex()}`, status: 'queued', field, source, value_hash: sha256(value), legal_basis: legalBasis,
    deleted_items: 0, deleted_objects: 0, deleted_radar_items: 0, artifacts_marked: 0, started_by: CALLER, created_at: now(),
    ...(workspace === null ? {} : { workspace_id: workspace }),
  };
  if (!source) delete job.source;
  state.erasureJobs.unshift(job);
  return [202, { job }];
}

const randomHex = () => randomBytes(6).toString('hex');

function dimensionMetrics(url, shared) {
  const key = url.searchParams.get('key') || '';
  const dimension = state.dimensions.find((d) => d.key === key);
  if (!dimension) return [400, { success: false, error: 'key must name a configured dimension' }];
  const filter = attributeFilterOf(url.searchParams);
  if (filter.error) return [400, { success: false, error: filter.error }];
  const source = url.searchParams.get('source') || '';
  const items = shared.mockFeedback.filter((f) => (!source || f.source_platform === source) && filter.admits(f));
  const values = {};
  let unassigned = 0;
  for (const item of items) {
    const value = (item.dimensions || {})[key];
    if (!value) { unassigned += 1; continue; }
    const bucket = values[value] ?? (values[value] = { count: 0, positive: 0, negative: 0, neutral: 0, mixed: 0 });
    bucket.count += 1;
    if (SENTIMENTS.includes(item.sentiment_label)) bucket[item.sentiment_label] += 1;
  }
  return [200, { key, period_days: Number(url.searchParams.get('days')) || 7, is_partial: false, values, unassigned }];
}

function editFeedbackDimensions(id, body, shared) {
  const item = shared.mockFeedback.find((f) => f.feedback_id === id);
  if (!item) return [404, { success: false, error: 'Not found' }];
  const changes = body?.dimensions ?? {};
  if (typeof changes !== 'object' || Array.isArray(changes)) return [400, { success: false, error: 'dimensions must be an object' }];
  for (const [key, value] of Object.entries(changes)) {
    if (value !== null && !resolves(key, value)) return [400, { success: false, error: `Unknown value for "${key}"` }];
  }
  if (body?.tags !== undefined && !validTags(body.tags)) return [400, { success: false, error: 'Invalid tags' }];
  const dimensions = { ...(item.dimensions || {}) };
  const sources = { ...(item.dimension_sources || {}) };
  for (const [key, value] of Object.entries(changes)) {
    if (value === null) { delete dimensions[key]; delete sources[key]; } else { dimensions[key] = value; sources[key] = 'manual'; }
  }
  item.dimensions = dimensions;
  item.dimension_sources = sources;
  if (body?.tags !== undefined) item.tags = [...new Set(body.tags.map((t) => t.trim()))];
  stampManualEdit(item, REASON_DIMENSIONS_EDIT);
  return [200, { success: true, feedback_id: id, dimensions, tags: item.tags || [] }];
}

function route(req, url, body, shared) {
  const key = `${req.method} ${url.pathname}`;
  switch (key) {
    case 'GET /settings/dimensions': return [200, { dimensions: state.dimensions, updated_at: state.dimensionsUpdatedAt }];
    case 'PUT /settings/dimensions': return putDimensions(body);
    case 'GET /settings/sources': return [200, { sources: state.sources, ...defaultView() }];
    case 'PUT /settings/sources': return putSources(body);
    case 'GET /settings/retention-windows': return getWindows(req);
    case 'PUT /settings/retention-windows': return putWindows(req, body);
    case 'POST /settings/erasure': return startErasure(body, shared, erasureWorkspace(req));
    case `POST ${LIFT_ROUTE}`: return liftRefusal(body, erasureWorkspace(req));
    case 'GET /settings/erasure': {
      // Each scope lists its own jobs (shared/erasure_scope.py `listed_jobs`): a workspace's, or the deployment's,
      // which name none; every scope names the sources a whole-source erasure (its own, 7.615.00) and a person's
      // erasure within a source (`person_sources`, 7.613.00) may name (the mock keeps one set of sources).
      const workspace = erasureWorkspace(req);
      state.erasureJobs.forEach((job) => advanceErasure(job, shared));
      const jobs = state.erasureJobs.filter((job) => (job.workspace_id ?? null) === workspace);
      const sources = erasableSources(shared);
      return [200, { ...erasurePage(jobs, url.searchParams.get('cursor')), sources, person_sources: sources }];
    }
    case 'GET /metrics/dimensions': return dimensionMetrics(url, shared);
    default: break;
  }
  const resolve = url.pathname.match(RESOLVE_ROUTE);
  if (resolve && req.method === 'POST') {
    return resolveParticipants(state.erasureJobs, decodeURIComponent(resolve[1]), body, erasureWorkspace(req));
  }
  const edit = url.pathname.match(/^\/feedback\/([^/]+)\/dimensions$/);
  if (edit && req.method === 'PUT') return editFeedbackDimensions(decodeURIComponent(edit[1]), body, shared);
  return [405, { success: false, error: 'Method not allowed' }];
}

/** One page of a scope's jobs, newest first, after `cursor` (a job id; settings_handler.py `MAX_LISTED_ERASURE_JOBS`
 *  a page, shared/erasure_listing.py): `next_cursor` is the page's last id while older jobs remain. An unknown cursor
 *  answers an empty last page. The mock sends no `report`: the panel's own rules answer for it (erasureServerReport.ts). */
const ERASURE_PAGE = 20;
function erasurePage(jobs, cursor) {
  const start = cursor ? jobs.findIndex((job) => job.job_id === cursor) + 1 : 0;
  if (cursor && start === 0) return { jobs: [], next_cursor: null, lineage: null };
  const page = jobs.slice(start, start + ERASURE_PAGE);
  const more = jobs.length > start + ERASURE_PAGE;
  return { jobs: page, next_cursor: more ? page[page.length - 1].job_id : null, lineage: null };
}

const ROUTE = /^\/(settings\/(dimensions|sources|erasure|retention-windows|erasure\/[^/]+\/resolve-participants|erasure\/agent-memory-lift)|metrics\/dimensions|feedback\/[^/]+\/dimensions)$/;

/** Handle this module's routes; returns true when the request was taken. */
export function handleDimensionRoutes(req, res, url, send, shared) {
  if (!ROUTE.test(url.pathname)) return false;
  shared.collectJson(req, res, (body) => {
    const [status, payload] = route(req, url, body, shared);
    send(status, payload);
  });
  return true;
}
