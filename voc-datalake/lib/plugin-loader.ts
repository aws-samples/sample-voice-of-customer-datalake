/**
 * Plugin Loader - Discovers and validates plugin manifests.
 * 
 * This module scans the plugins/ directory, validates manifests using Zod,
 * and provides helper functions for CDK stacks to create plugin resources.
 */

import * as fs from 'fs';
import * as path from 'path';
import * as crypto from 'crypto';
import { z } from 'zod';
import { byCodeUnit } from './utils/compare';
import { appVersion } from './utils/connector-version';

// ============================================
// Zod Schema for Manifest Validation
// ============================================

// Strict ID pattern - only lowercase alphanumeric and underscores
const PluginIdSchema = z.string()
  .min(1)
  .max(32)
  .regex(/^[a-z][a-z0-9_]*$/, 'ID must start with letter, contain only lowercase alphanumeric and underscores');

// Safe path pattern - no traversal
const SafePathSchema = z.string()
  .max(128)
  .regex(/^\/[a-z0-9\-_\/]*$/, 'Path must start with / and contain only safe characters')
  .refine(p => !p.includes('..'), 'Path traversal not allowed')
  .refine(p => !p.includes('//'), 'Double slashes not allowed');

// Safe string - no control characters or dangerous patterns
const SafeStringSchema = z.string()
  .max(256)
  .refine(s => !/[\x00-\x1f\x7f]/.test(s), 'Control characters not allowed')
  .refine(s => !/<script|javascript:|data:/i.test(s), 'Potentially dangerous content');

// Icon - only emoji or safe SVG path
const IconSchema = z.string()
  .max(64);

// Schedule expression - only safe EventBridge patterns
const ScheduleSchema = z.string()
  .regex(
    /^rate\(\d+\s+(minute|minutes|hour|hours|day|days)\)$|^cron\([0-9,\-\*\/\s]+\)$/,
    'Invalid schedule expression'
  );

// Config key - safe identifier
const ConfigKeySchema = z.string()
  .min(1)
  .max(64)
  .regex(/^[a-z][a-z0-9_]*$/, 'Config key must be safe identifier');

const ConfigFieldSchema = z.object({
  key: ConfigKeySchema,
  label: SafeStringSchema,
  type: z.enum(['text', 'password', 'textarea', 'select']),
  required: z.boolean().optional().default(false),
  placeholder: SafeStringSchema.optional(),
  secret: z.boolean().optional().default(false),
  options: z.array(z.object({
    value: z.string(),
    label: z.string(),
  })).optional(),
});

const WebhookInfoSchema = z.object({
  name: SafeStringSchema,
  events: z.array(SafeStringSchema).max(10),
  docUrl: z.url().max(256).optional(),
});

const SetupSchema = z.object({
  title: SafeStringSchema,
  color: z.enum(['blue', 'orange', 'green', 'gray']).optional().default('blue'),
  steps: z.array(SafeStringSchema).max(15),
});

const IngestorInfraSchema = z.object({
  enabled: z.boolean(),
  schedule: ScheduleSchema.optional(),
  timeout: z.number().int().min(1).max(900).default(120), // 900s = AWS Lambda hard max
  memory: z.number().int().min(128).max(1024).default(256),
  // Opt-in capability: when true, the plugin's Lambda gets a dedicated IAM role
  // with a scoped bedrock:InvokeModel grant (Claude models only) instead of the
  // shared ingestion role. Keeps least-privilege: only plugins that declare this
  // can call Bedrock. See ingestion-stack.ts createIngestorLambda().
  bedrock: z.boolean().optional().default(false),
  // Opt-in capability: when true, the dedicated role may start, drive and stop
  // sessions of the deployment's AgentCore browser (its Web Bot Auth browser, or
  // aws.browser.v1 with -c webReviewsBotAuth=false) and save its profile — the
  // web_reviews plugin. See ingestion-browser.ts and ingestion-roles.ts.
  browser: z.boolean().optional().default(false),
  // Opt-in capability: when true, the dedicated role may call the Responses API on bedrock-mantle with the
  // allowlisted OpenAI GPT models (lib/utils/web-search-models.ts) and Amazon Bedrock web search's search and
  // cached fetch (never ExternalWebAccess), in the deployment's region, and AgentCore Web Search on the region's
  // AWS-managed tool — a web_reviews target whose method is `bedrock_web_search` or `auto`. See ingestion-roles.ts.
  webSearch: z.boolean().optional().default(false),
  // Opt-in capability: when true, a run the API started tells its starter when it ends (shared/job_notices.py,
  // docs/realtime.md), so the plugin's role (its own, as every plugin's since 8.00.00) carries VocCoreStack's `jobs`
  // publish policy and its function the Event API's host in its environment.
  jobNotices: z.boolean().optional().default(false),
  // Opt-in capability (8.00.00): the ingestor signs in with a GitHub App, so its role may invoke the engineering
  // agents' token function (the function's name in its environment) and its webhook's deliveries are checked with an
  // App's secret. One plugin at most may declare it (lib/plugin-capabilities.ts). See ingestion-roles.ts.
  githubAppSignIn: z.boolean().optional().default(false),
  // Gone (docs/multi-workspace.md): every scheduled role may invoke its own function (the tick's fan-out, the
  // continuation parts) and an unscheduled one may not, so the opt-in decides nothing any more. Refused rather
  // than ignored, so a manifest still relying on it fails its load instead of silently losing the grant.
  selfInvoke: z.never({ error: 'infrastructure.ingestor.selfInvoke is gone: a scheduled ingestor may invoke itself' })
    .optional(),
});

/** A webhook receiver's MemorySize when its manifest names none. */
export const DEFAULT_WEBHOOK_MEMORY_MB = 256;

const WebhookInfraSchema = z.object({
  enabled: z.boolean(),
  path: SafePathSchema,
  methods: z.array(z.enum(['GET', 'POST', 'PUT', 'DELETE'])).max(4).default(['POST']),
  // Informational, by design (8.00.00): CDK never acts on them, the receiver's handler verifies every request
  // (docs/plugin-architecture.md "Writing a webhook"). Still accepted, so a manifest that names them keeps loading.
  signatureHeader: z.string().max(64).regex(/^[A-Za-z0-9\-]+$/).optional(),
  signatureMethod: z.string().max(32).regex(/^[a-z_]+$/).optional(),
  // The receiver's MemorySize (lib/sizing/policy.ts pins each one against its capacity evidence).
  memory: z.number().int().min(128).max(1024).default(DEFAULT_WEBHOOK_MEMORY_MB),
});

const S3TriggerSchema = z.object({
  enabled: z.boolean(),
  suffixes: z.array(z.string().regex(/^\.[a-z0-9]+$/).max(10)).max(5),
});

const InfrastructureSchema = z.object({
  ingestor: IngestorInfraSchema.optional(),
  webhook: WebhookInfraSchema.optional(),
  s3Trigger: S3TriggerSchema.optional(),
});

/**
 * What the PLATFORM does differently for this source's records, declared by the plugin instead of
 * the platform naming plugin ids (TENETS.md tenet 5). Strict: a misspelt capability fails the load.
 */
/** A multi-instance plugin's connectors (`<id>_configs`, `/integrations/{source}/apps`): what names one, and how. */
const ConnectorsSchema = z.strictObject({
  // The config field that names the same app or page twice (a create refuses a second one).
  identityField: ConfigKeySchema,
  // What one connector reads: an App Store app, a Google Play app, or a review web page (a target the route checks
  // and mints a source id for, lambda/shared/web_review_targets.py).
  kind: z.enum(['app_store', 'google_play', 'review_page']),
  // An app connector's reviews are stored under `<app_name><sourceSuffix>` (lambda/shared/source_platforms.py); a
  // review page's under the source id the route mints, so it names none.
  sourceSuffix: z.string().regex(/^_[A-Za-z]{1,16}$/).optional(),
});

const CapabilitiesSchema = z.strictObject({
  // The source sends an item again whenever it changes (an issue tracker), and the processor
  // refreshes the stored item in place instead of skipping it as a duplicate
  // (lambda/shared/source_updates.py; the records must carry `issue_attributes`).
  updatesItems: z.boolean().optional().default(false),
  // (8.00.00) Its records are issues with releases and labels (`issue_attributes`): the issue analytics read them
  // (`GET /metrics/github`, the release watch, the dashboard's issues panel, the assistant's issue metrics, the
  // engineering agents' issue triggers).
  issueAnalytics: z.boolean().optional().default(false),
  // (8.00.00) Its settings are a list of scrapers (`configs`, saved through `/scrapers`, each checked by the scraper
  // rules and the URL policy), and each scraper's reviews carry the scraper's own name, never the plugin's id.
  scraperConfigs: z.boolean().optional().default(false),
  // (8.00.00) A multi-instance plugin: its connectors, one per app or page.
  connectors: ConnectorsSchema.optional(),
});

const IntegritySchema = z.object({
  ingestor: z.string().regex(/^sha256-[a-f0-9]+$/).optional(),
  webhook: z.string().regex(/^sha256-[a-f0-9]+$/).optional(),
});

const SecretsSchema = z.record(ConfigKeySchema, z.string());

/** Exported so tests can assert against the canonical manifest contract instead
 *  of re-declaring a partial shape. A local re-declaration would keep passing if
 *  a field here were renamed or moved, which silently disables such a guard. */
export const ManifestSchema = z.object({
  id: PluginIdSchema,
  name: SafeStringSchema,
  icon: IconSchema,
  description: SafeStringSchema.optional(),
  category: z.enum(['reviews', 'social', 'import', 'search', 'scraper', 'synthetic']).optional(),
  infrastructure: InfrastructureSchema,
  config: z.array(ConfigFieldSchema).max(20).default([]),
  webhooks: z.array(WebhookInfoSchema).max(5).optional(),
  setup: SetupSchema.optional(),
  secrets: SecretsSchema.optional(),
  version: z.string().regex(/^\d+\.\d+\.\d+$/, 'Version must be semver').optional(),
  minPlatformVersion: z.string().regex(/^\d+\.\d+\.\d+$/).optional(),
  integrity: IntegritySchema.optional(),
  capabilities: CapabilitiesSchema.optional(),
});

// ============================================
// TypeScript Types
// ============================================

export type PluginManifest = z.infer<typeof ManifestSchema>;

// ============================================
// Plugin Discovery
// ============================================

export interface LoadPluginsOptions {
  /** The platform release a manifest's `minPlatformVersion` is held to; the repo-root package.json's by default. */
  platformVersion?: string;
}

/** `X.Y.Z` as its three numbers (`8.00.00` and `8.0.0` are one release). */
function releaseParts(version: string): number[] {
  return version.split('.').map((part) => Number.parseInt(part, 10));
}

/** Whether release `a` comes after release `b` (both `X.Y.Z`). */
function releaseIsAfter(a: string, b: string): boolean {
  const [left, right] = [releaseParts(a), releaseParts(b)];
  const differs = left.findIndex((part, index) => part !== right[index]);
  return differs !== -1 && (left[differs] ?? 0) > (right[differs] ?? 0);
}

/** The refusal of a manifest that needs a later platform than this one, or undefined when it fits. The platform's
 *  release is read only for a manifest that names one. */
function platformVersionError(plugin: PluginManifest, platformVersion: () => string): string | undefined {
  const needed = plugin.minPlatformVersion;
  if (needed === undefined) return undefined;
  const platform = platformVersion();
  if (!releaseIsAfter(needed, platform)) return undefined;
  return `Plugin ${plugin.id} needs platform ${needed} or later; this platform is ${platform}`;
}

/**
 * The plugin folders under `pluginsDir` that carry a manifest.json, as
 * `{ id, manifestPath }`. Files and `_`-prefixed folders (the template and the
 * shared helpers) are skipped silently; a plugin folder with no manifest is
 * skipped with a warning. `onlyPluginId` narrows the walk to one folder.
 */
export function* pluginManifestEntries(
  pluginsDir: string,
  onlyPluginId?: string,
): Generator<{ id: string; manifestPath: string }> {
  for (const entry of fs.readdirSync(pluginsDir, { withFileTypes: true })) {
    if (!entry.isDirectory()) continue;
    if (entry.name.startsWith('_')) continue;
    if (onlyPluginId && entry.name !== onlyPluginId) continue;

    const manifestPath = path.join(pluginsDir, entry.name, 'manifest.json');
    if (!fs.existsSync(manifestPath)) {
      console.warn(`No manifest.json found in plugins/${entry.name}, skipping`);
      continue;
    }
    yield { id: entry.name, manifestPath };
  }
}

export function loadPlugins(pluginsDir: string, options: LoadPluginsOptions = {}): PluginManifest[] {
  const plugins: PluginManifest[] = [];
  const errors: string[] = [];
  const platformVersion = (): string => options.platformVersion ?? appVersion();

  if (!fs.existsSync(pluginsDir)) {
    console.warn(`Plugins directory not found: ${pluginsDir}`);
    return plugins;
  }

  for (const entry of pluginManifestEntries(pluginsDir)) {
    try {
      const raw = JSON.parse(fs.readFileSync(entry.manifestPath, 'utf-8'));
      const parsed = ManifestSchema.parse(raw);

      // Validate folder name matches manifest ID
      if (parsed.id !== entry.id) {
        errors.push(`Plugin folder '${entry.id}' does not match manifest id '${parsed.id}'`);
        continue;
      }

      // Validate infrastructure limits
      validateManifestLimits(parsed);

      // A manifest that needs a later platform fails the synth, and so does code that no longer matches a hash its
      // manifest records (a manifest that records none is not checked).
      const tooNew = platformVersionError(parsed, platformVersion);
      if (tooNew !== undefined) {
        errors.push(tooNew);
        continue;
      }
      verifyPluginIntegrity(parsed, pluginsDir);

      plugins.push(parsed);
    } catch (err) {
      if (err instanceof z.ZodError) {
        const zodErrors = err.issues.map(e => `${e.path.join('.')}: ${e.message}`);
        errors.push(`Invalid manifest in plugins/${entry.id}: ${zodErrors.join(', ')}`);
      } else {
        errors.push(`Failed to load plugins/${entry.id}: ${err}`);
      }
    }
  }

  // Cross-plugin checks, after the per-manifest ones: this is the only place that
  // sees the whole id set at once.
  errors.push(...namespaceCollisionErrors(plugins));

  if (errors.length > 0) {
    console.error('Plugin loading errors:');
    errors.forEach(e => console.error(`  - ${e}`));
    throw new Error(`Failed to load ${errors.length} plugin(s)`);
  }

  console.log(`Loaded ${plugins.length} plugins: ${plugins.map(p => p.id).join(', ')}`);
  return plugins;
}

/**
 * Reject an id that is a PREFIX of another id.
 *
 * The shared API-credentials secret namespaces every key `<plugin_id>_<key>`, and
 * both readers of it match that namespace by plain string prefix — the runtime one
 * in `plugins/_shared/plugin_secrets.py`, which is the entire isolation boundary
 * between plugins (all ingestion Lambdas share one IAM role), and the status one in
 * `integrations_handler.get_credentials`. So `app_reviews` alongside the existing
 * `app_reviews_ios` would hand the shorter plugin every key of the longer one, under
 * mangled names (`app_reviews_ios_app_id` arriving as `ios_app_id`).
 *
 * Enforced HERE and not at runtime because this is the only vantage point with the
 * whole id set: a plugin Lambda knows its own id and, by design since issue #251,
 * nothing about the others — a hand-maintained list of sibling prefixes is exactly
 * the hole that change closed. Ids are a synth-time input, so synth is also the last
 * moment at which refusing one is free.
 *
 * SCOPE: this constrains MANIFEST IDS, which is not the whole collision class. A
 * colliding key can also be STORED without any colliding manifest existing:
 * `PUT /integrations/app_reviews/credentials` with key `ios_app_id` writes
 * `app_reviews_ios_app_id`, which `app_reviews_ios` then reads as its own `app_id`.
 * That entrance is a request parameter this function never sees, and is closed in
 * `integrations_handler._validate_source_parameter` — applied on EVERY route taking a
 * `<source>`, not only the credentials ones — by restricting the namespace a request
 * may address to the ids below. Both guards are needed.
 *
 * Neither is retroactive: a key stored before either existed survives, and the plugin
 * whose namespace it landed in still reads it.
 */
function namespaceCollisionErrors(plugins: PluginManifest[]): string[] {
  const ids = plugins.map(p => p.id);
  const errors: string[] = [];

  for (const id of ids) {
    for (const other of ids) {
      if (other !== id && other.startsWith(`${id}_`)) {
        errors.push(
          `Plugin id '${id}' is a namespace prefix of '${other}': the shared secret ` +
          `keys both plugins' credentials as <plugin_id>_<key>, so '${id}' would also ` +
          `receive every '${other}' key. Rename one of them.`
        );
      }
    }
  }

  return errors;
}

function validateManifestLimits(manifest: PluginManifest): void {
  const infra = manifest.infrastructure;

  if (infra.ingestor) {
    if (infra.ingestor.timeout > 900) {
      throw new Error(`Plugin ${manifest.id}: timeout cannot exceed 900 seconds`);
    }
    if (infra.ingestor.memory > 1024) {
      throw new Error(`Plugin ${manifest.id}: memory cannot exceed 1024 MB`);
    }
    if (infra.ingestor.schedule) {
      const schedule = infra.ingestor.schedule;
      if (schedule.includes('rate(') && schedule.includes('second')) {
        throw new Error(`Plugin ${manifest.id}: schedule cannot be more frequent than 1 minute`);
      }
    }
  }
}

// ============================================
// Code Integrity Verification
// ============================================

function computeDirectoryHash(dirPath: string): string {
  const files: string[] = [];

  function collectFiles(dir: string) {
    if (!fs.existsSync(dir)) return;
    
    for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
      const fullPath = path.join(dir, entry.name);
      if (entry.isDirectory() && !entry.name.startsWith('__')) {
        collectFiles(fullPath);
      } else if (entry.isFile() && entry.name.endsWith('.py')) {
        files.push(fullPath);
      }
    }
  }

  collectFiles(dirPath);
  files.sort(byCodeUnit);

  const hash = crypto.createHash('sha256');
  for (const file of files) {
    const content = fs.readFileSync(file);
    hash.update(content);
  }

  return 'sha256-' + hash.digest('hex');
}

/** True for the error `fs` raises when a path does not exist. */
function isMissingPath(error: unknown): boolean {
  return error instanceof Error && 'code' in error && error.code === 'ENOENT';
}

/**
 * `computeDirectoryHash(dirPath)` when `dirPath` is a directory, else undefined.
 * One `stat` answers both questions, so there is no exists-then-read gap, and a
 * component a plugin does not ship (no `webhook/`) gets no integrity entry.
 */
function directoryHashIfPresent(dirPath: string): string | undefined {
  try {
    if (!fs.statSync(dirPath).isDirectory()) return undefined;
  } catch (error: unknown) {
    if (isMissingPath(error)) return undefined;
    throw error;
  }
  return computeDirectoryHash(dirPath);
}

/** The file's text; a missing file raises `missingMessage` (one read, no exists-then-read gap). */
function readRequiredFile(filePath: string, missingMessage: string): string {
  try {
    return fs.readFileSync(filePath, 'utf-8');
  } catch (error: unknown) {
    if (isMissingPath(error)) throw new Error(missingMessage);
    throw error;
  }
}

/**
 * Throws when the code under `plugins/<id>/<component>` no longer hashes to the
 * value recorded in the manifest. A component that is disabled, absent on disk,
 * or carries no recorded hash is not checked.
 */
function verifyComponentIntegrity(
  plugin: PluginManifest,
  pluginDir: string,
  component: 'ingestor' | 'webhook',
): void {
  const expectedHash = plugin.integrity?.[component];
  if (!expectedHash || plugin.infrastructure[component]?.enabled !== true) return;
  const componentDir = path.join(pluginDir, component);
  if (!fs.existsSync(componentDir)) return;

  const actualHash = computeDirectoryHash(componentDir);
  if (actualHash !== expectedHash) {
    throw new Error(
      `Plugin ${plugin.id}: ${component} code integrity check failed.\n` +
      `Expected: ${expectedHash}\n` +
      `Actual: ${actualHash}`
    );
  }
}

function verifyPluginIntegrity(plugin: PluginManifest, pluginsDir: string): void {
  const pluginDir = path.join(pluginsDir, plugin.id);
  verifyComponentIntegrity(plugin, pluginDir, 'ingestor');
  verifyComponentIntegrity(plugin, pluginDir, 'webhook');
}

// ============================================
// Helper Functions
// ============================================

export function getEnabledPlugins(
  plugins: PluginManifest[],
  enabledSources: string[]
): PluginManifest[] {
  return plugins.filter(p => enabledSources.includes(p.id));
}

export function aggregateSecrets(plugins: PluginManifest[]): Record<string, string> {
  const secrets: Record<string, string> = {};
  for (const plugin of plugins) {
    if (plugin.secrets) {
      // Prefix secrets with plugin ID for isolation
      for (const [key, value] of Object.entries(plugin.secrets)) {
        secrets[`${plugin.id}_${key}`] = value;
      }
    }
  }
  return secrets;
}

/**
 * The same declared secret defaults as {@link aggregateSecrets}, keyed by plugin
 * rather than flattened into `<plugin_id>_<key>`.
 *
 * Both shapes are needed and neither derives from the other at runtime. The flat
 * form is what Secrets Manager stores, so that is what seeds the secret. The
 * nested form is what a consumer needs to answer "which plugin owns this key, and
 * what did it default to" — you cannot split `app_reviews_ios_app_id` back into
 * plugin and key without already knowing the plugin ids, which is precisely the
 * thing the consumer is missing.
 *
 * Plugins that declare no secrets still get an (empty) entry: the key set doubles
 * as the list of sources that exist, and a plugin with nothing to configure is
 * still a source.
 */
export function aggregateSecretsByPlugin(
  plugins: PluginManifest[]
): Record<string, Record<string, string>> {
  const byPlugin: Record<string, Record<string, string>> = {};
  for (const plugin of plugins) {
    byPlugin[plugin.id] = { ...plugin.secrets };
  }
  return byPlugin;
}

/**
 * The config keys each plugin's manifest marks `secret` (`{plugin_id: [key, ...]}`, plugins with none
 * omitted). `GET /integrations/{source}/credentials` never returns their values (BE-5): a token or a
 * webhook HMAC secret is write-only once saved.
 */
export function secretConfigKeysByPlugin(plugins: PluginManifest[]): Record<string, string[]> {
  return Object.fromEntries(plugins
    .map((plugin) => [plugin.id, plugin.config.filter((field) => field.secret).map((field) => field.key)] as const)
    .filter(([, keys]) => keys.length > 0));
}

/** A capability a plugin declares in its manifest's `capabilities` block. */
export type PluginCapability = keyof z.infer<typeof CapabilitiesSchema>;

/** The ids of the plugins declaring the boolean `capability`, sorted (an env value must not churn with disk order). */
export function pluginIdsWithCapability(plugins: readonly PluginManifest[],
  capability: Exclude<PluginCapability, 'connectors'>): string[] {
  return plugins.filter((plugin) => plugin.capabilities?.[capability] === true).map((plugin) => plugin.id).sort(byCodeUnit);
}

export function getPluginsWithIngestor(plugins: PluginManifest[]): PluginManifest[] {
  return plugins.filter(p => p.infrastructure.ingestor?.enabled);
}

export function getPluginsWithWebhook(plugins: PluginManifest[]): PluginManifest[] {
  return plugins.filter(p => p.infrastructure.webhook?.enabled);
}

export function getPluginsWithS3Trigger(plugins: PluginManifest[]): PluginManifest[] {
  return plugins.filter(p => p.infrastructure.s3Trigger?.enabled);
}

/**
 * Every plugin DIRECTORY on disk (not `_`-prefixed), manifest or not — the set a
 * root-staged plugin bundle excludes its siblings by (`rootPluginAssetExcludes`).
 * From disk rather than the loader on purpose: a directory the loader skips (a
 * fresh scaffold, a malformed manifest) must still be excluded from every other
 * bundle's hash, or editing it churns them all.
 */
export function pluginDirectoryIds(pluginsDir: string): string[] {
  return fs.readdirSync(pluginsDir, { withFileTypes: true })
    .filter((entry) => entry.isDirectory() && !entry.name.startsWith('_'))
    .map((entry) => entry.name);
}

export function capitalize(str: string): string {
  return str.charAt(0).toUpperCase() + str.slice(1).replace(/_([a-z])/g, (_, c) => c.toUpperCase());
}

// ============================================
// Integrity Hash Generation (for scripts)
// ============================================

export function generateIntegrityHashes(pluginId: string, pluginsDir: string): void {
  const pluginDir = path.join(pluginsDir, pluginId);
  const manifestPath = path.join(pluginDir, 'manifest.json');

  const manifest = JSON.parse(readRequiredFile(manifestPath, `Manifest not found: ${manifestPath}`));

  manifest.integrity = manifest.integrity ?? {};

  // One `stat` decides presence and the hash follows it, so there is no
  // check-then-read gap and a component that is absent writes no entry.
  const ingestorHash = directoryHashIfPresent(path.join(pluginDir, 'ingestor'));
  if (ingestorHash !== undefined) manifest.integrity.ingestor = ingestorHash;

  const webhookHash = directoryHashIfPresent(path.join(pluginDir, 'webhook'));
  if (webhookHash !== undefined) manifest.integrity.webhook = webhookHash;

  fs.writeFileSync(manifestPath, JSON.stringify(manifest, null, 2));
  console.log(`Updated integrity hashes for ${pluginId}`);
}
