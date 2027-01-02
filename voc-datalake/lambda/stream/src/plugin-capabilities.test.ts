import { describe, expect, it } from 'vitest';
import { z } from 'zod';
import {
  CONNECTOR_PLUGINS, ISSUE_ANALYTICS_PLUGIN, RUN_SOURCE_IDS, SCHEDULED_SOURCE_IDS, connectorPluginOf, connectorsOf,
} from './plugin-capabilities.js';

// The manifests themselves (vitest resolves the glob at build time). lambda/stream/src -> voc-datalake/plugins.
const RAW_MANIFESTS = import.meta.glob<string>('../../../plugins/*/manifest.json', { eager: true, query: '?raw', import: 'default' });
const manifestSchema = z.object({
  id: z.string(),
  infrastructure: z.object({
    ingestor: z.object({ enabled: z.boolean(), schedule: z.string().optional() }).loose().optional(),
  }).loose(),
  capabilities: z.object({
    issueAnalytics: z.boolean().optional(),
    scraperConfigs: z.boolean().optional(),
    connectors: z.object({ identityField: z.string(), kind: z.string(), sourceSuffix: z.string().optional() }).optional(),
  }).loose().optional(),
}).loose();
// (the plugin folders, as the loader finds them: not `_`-prefixed, with a manifest; a malformed one fails here)
const MANIFESTS = Object.entries(RAW_MANIFESTS)
  .filter(([file]) => !(file.split('/').at(-2) ?? '_').startsWith('_'))
  .map(([, raw]) => manifestSchema.parse(JSON.parse(raw)));
const byId = (ids: Iterable<string>) => [...ids].sort((a, b) => (a < b ? -1 : Number(a > b)));

describe('the assistant finds each plugin by what its manifest declares (TENETS.md tenet 5)', () => {
  it('reads the bundled manifests (the test tests something)', () => {
    expect(MANIFESTS.length).toBeGreaterThan(0);
  });

  it('the connector plugins are the manifests\u2019 connectors, App Store, Google Play, then review pages', () => {
    expect(byId(CONNECTOR_PLUGINS)).toStrictEqual(byId(MANIFESTS.filter((m) => m.capabilities?.connectors).map((m) => m.id)));
    expect(CONNECTOR_PLUGINS.map((id) => connectorsOf(id)?.kind)).toStrictEqual(['app_store', 'google_play', 'review_page']);
    for (const manifest of MANIFESTS) expect(connectorsOf(manifest.id)).toStrictEqual(manifest.capabilities?.connectors);
    expect(connectorPluginOf('review_page')).toBe(CONNECTOR_PLUGINS.at(-1));
  });

  it('the run and schedule lists are the ingestors\u2019, the scraper list\u2019s plugin running per scraper', () => {
    const ingestors = MANIFESTS.filter((m) => m.infrastructure.ingestor?.enabled === true);
    expect(byId(RUN_SOURCE_IDS)).toStrictEqual(byId(ingestors.filter((m) => !m.capabilities?.scraperConfigs).map((m) => m.id)));
    expect(byId(SCHEDULED_SOURCE_IDS)).toStrictEqual(byId(ingestors.filter((m) => m.infrastructure.ingestor?.schedule).map((m) => m.id)));
  });

  it('the issue-analytics plugin is the one that declares it', () => {
    expect([ISSUE_ANALYTICS_PLUGIN]).toStrictEqual(MANIFESTS.filter((m) => m.capabilities?.issueAnalytics).map((m) => m.id));
  });
});
