import { existsSync, readdirSync, readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { describe, expect, it } from 'vitest';
import { z } from 'zod';
import {
  CONNECTOR_PLUGINS, ISSUE_ANALYTICS_PLUGIN, RUN_SOURCE_IDS, SCHEDULED_SOURCE_IDS, connectorPluginOf, connectorsOf,
} from './plugin-capabilities.js';

// The manifests themselves (read at run time: outside this package's rootDir). lambda/stream/src -> voc-datalake/plugins.
const PLUGINS = join(dirname(fileURLToPath(import.meta.url)), '../../../plugins');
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
const MANIFESTS = readdirSync(PLUGINS).filter((name) => !name.startsWith('_') && existsSync(join(PLUGINS, name, 'manifest.json')))
  .map((name) => manifestSchema.parse(JSON.parse(readFileSync(join(PLUGINS, name, 'manifest.json'), 'utf8'))));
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
