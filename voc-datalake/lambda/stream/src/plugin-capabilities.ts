/**
 * What the platform does for each bundled plugin, as its manifest declares it (TENETS.md tenet 5, 8.00.00): the
 * assistant and the web app's assistant cards (through `@stream/plugin-capabilities`) never name a plugin id, they ask
 * here which plugin has a capability (the web app's own pages read the same flags from its manifests.json,
 * frontend/src/plugins/capabilities.ts, validated by this module's `pluginSchema`). The table is `plugin-capabilities.json` beside this file, written by the manifest generator
 * (scripts/generate-manifests.ts, lib/plugin-capabilities.ts) from `plugins/*\/manifest.json` and held equal to them
 * by lib/plugin-capabilities.test.ts; `lambda/shared/plugin_capabilities.py` reads its twin. It lists every bundled
 * plugin, deployed or not. Browser-safe: no imports but zod and the JSON.
 */
import { z } from 'zod';
import table from './plugin-capabilities.json';

/** What one connector reads (a manifest's `capabilities.connectors.kind`), in the order the lists show them. */
const CONNECTOR_KINDS = ['app_store', 'google_play', 'review_page'] as const;
export type ConnectorKind = (typeof CONNECTOR_KINDS)[number];

const connectorsSchema = z.object({
  identityField: z.string().min(1),
  kind: z.enum(CONNECTOR_KINDS),
  sourceSuffix: z.string().optional(),
});
type Connectors = z.infer<typeof connectorsSchema>;

/** One plugin's capabilities, as the table and each manifest's `capabilities` carry them. Shared with the web app,
 *  which reads its manifests.json through it (frontend/src/plugins/types.ts, a `.pick` of the flags its pages read). */
export const pluginSchema = z.object({
  ingestor: z.boolean(),
  scheduled: z.boolean(),
  s3Trigger: z.boolean(),
  updatesItems: z.boolean(),
  issueAnalytics: z.boolean(),
  scraperConfigs: z.boolean(),
  githubAppSignIn: z.boolean(),
  browser: z.boolean(),
  webSearch: z.boolean(),
  connectors: connectorsSchema.optional(),
});
type Plugin = z.infer<typeof pluginSchema>;

/** The table as generated; a malformed one fails the module's load (a build fault, never "no plugin"). */
const PLUGINS: ReadonlyArray<readonly [string, Plugin]> = Object.entries(
  z.object({ plugins: z.record(z.string(), pluginSchema) }).parse(table).plugins,
).sort(([a], [b]) => (a < b ? -1 : Number(a > b)));

function idsWhere(test: (plugin: Plugin) => boolean): string[] {
  return PLUGINS.filter(([, plugin]) => test(plugin)).map(([id]) => id);
}

/** The multi-instance plugins (`capabilities.connectors`): App Store apps, Google Play apps, review pages. */
export const CONNECTOR_PLUGINS: readonly string[] = CONNECTOR_KINDS.flatMap((kind) => idsWhere((plugin) => plugin.connectors?.kind === kind));

/** `plugin`'s connectors, or undefined for a plugin that has none. */
export function connectorsOf(plugin: string): Connectors | undefined {
  return PLUGINS.find(([id]) => id === plugin)?.[1].connectors;
}

/** The plugin whose connectors are `kind`'s (the first in id order), or undefined. */
export function connectorPluginOf(kind: ConnectorKind): string | undefined {
  return CONNECTOR_PLUGINS.find((plugin) => connectorsOf(plugin)?.kind === kind);
}

/** The plugins `POST /sources/{source}/run` starts by hand: every ingestor but the scraper list's, whose runs are per
 *  scraper (`run_scraper`). */
export const RUN_SOURCE_IDS: readonly string[] = idsWhere((plugin) => plugin.ingestor && !plugin.scraperConfigs);

/** The plugins with a schedule rule `PUT /sources/{source}/enable|disable` turns on or off. */
export const SCHEDULED_SOURCE_IDS: readonly string[] = idsWhere((plugin) => plugin.scheduled);

/** The plugin whose records are issues with releases and labels (`capabilities.issueAnalytics`), or undefined. */
export const ISSUE_ANALYTICS_PLUGIN: string | undefined = idsWhere((plugin) => plugin.issueAnalytics)[0];
