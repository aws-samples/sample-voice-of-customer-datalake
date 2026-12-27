/**
 * Plugin capabilities (TENETS.md tenet 5): what the platform does differently for a source is
 * declared in that plugin's manifest.json, never keyed on its id in platform code.
 *
 *   - `capabilities.updatesItems` → the processor's UPDATE_CAPABLE_SOURCES (lambda/shared/source_updates.py)
 *   - `infrastructure.webhook.memory` → the webhook receiver's MemorySize (api-stack.ts)
 *   - (8.00.00) every capability → the generated tables the Lambdas, the assistant and the web app read
 *     (lib/plugin-capabilities.ts `pluginCapabilityTable`), held equal to the manifests here
 */
import { readFileSync } from 'fs';
import * as path from 'path';
import { describe, expect, it } from 'vitest';

import {
  CAPABILITY_TABLE_FILES, browserPlugin, githubAppSignInPlugin, pluginCapabilityTable, s3ImportPlugin,
} from './plugin-capabilities';

import {
  DEFAULT_WEBHOOK_MEMORY_MB, ManifestSchema, loadPlugins, pluginIdsWithCapability, type PluginManifest,
} from './plugin-loader';
import { synthProcessingTemplate } from './test-support/processing-stack-fixture';
import { SYNTH_TIMEOUT_MS } from './test-support/synth-app';

/** The env var the processor reads (lambda/shared/source_updates.py `update_capable_sources`). */
const UPDATE_CAPABLE_SOURCES_ENV = 'UPDATE_CAPABLE_SOURCES';

const PLUGINS = loadPlugins(path.join(__dirname, '../plugins'));
const BASE = { id: 'example_source', name: 'Example', icon: 'x', infrastructure: {} };

const manifest = (extra: Record<string, unknown>): PluginManifest => ManifestSchema.parse({ ...BASE, ...extra });

describe('manifest capabilities schema', () => {
  it('defaults every capability to off', () => {
    const parsed = manifest({
      capabilities: {},
      infrastructure: { ingestor: { enabled: true }, webhook: { enabled: true, path: '/webhooks/example_source' } },
    });
    expect(parsed.capabilities?.updatesItems).toBe(false);
    expect(parsed.infrastructure.ingestor?.jobNotices).toBe(false);
    expect(parsed.infrastructure.webhook?.memory).toBe(DEFAULT_WEBHOOK_MEMORY_MB);
  });

  it('refuses a misspelt capability instead of ignoring it', () => {
    expect(ManifestSchema.safeParse({ ...BASE, capabilities: { updateItems: true } }).success).toBe(false);
  });

  it.each([true, false])('refuses the removed ingestor selfInvoke (%s) instead of ignoring it', (selfInvoke) => {
    const parsed = ManifestSchema.safeParse({ ...BASE, infrastructure: { ingestor: { enabled: true, selfInvoke } } });
    expect(parsed.success).toBe(false);
    expect(parsed.error?.issues.map((issue) => issue.path.join('.'))).toStrictEqual(['infrastructure.ingestor.selfInvoke']);
  });

  it.each([127, 1025, 300.5])('refuses webhook memory %s', (memory) => {
    const parsed = ManifestSchema.safeParse({
      ...BASE, infrastructure: { webhook: { enabled: true, path: '/webhooks/example_source', memory } },
    });
    expect(parsed.success).toBe(false);
  });

  it('lists the declaring plugins sorted, whatever their order on disk', () => {
    const plugins = [
      manifest({ id: 'zeta', capabilities: { updatesItems: true } }),
      manifest({ id: 'alpha', capabilities: { updatesItems: true } }),
      manifest({ id: 'mid' }),
      manifest({ id: 'off', capabilities: { updatesItems: false } }),
    ];
    expect(pluginIdsWithCapability(plugins, 'updatesItems')).toStrictEqual(['alpha', 'zeta']);
  });
});

describe('the committed manifests keep what each plugin did before 6.04.00', () => {
  it('only github_issues refreshes stored items in place', () => {
    expect(pluginIdsWithCapability(PLUGINS, 'updatesItems')).toStrictEqual(['github_issues']);
  });

  it('only the s3_import ingestor sends job-end notices (its API-started reprocess runs, docs/realtime.md)', () => {
    expect(PLUGINS.filter((p) => p.infrastructure.ingestor?.jobNotices).map((p) => p.id)).toStrictEqual(['s3_import']);
  });

  it('the github_issues webhook keeps 512 MB, every other webhook the default', () => {
    const memory = Object.fromEntries(PLUGINS.filter((p) => p.infrastructure.webhook?.enabled)
      .map((p) => [p.id, p.infrastructure.webhook?.memory]));
    expect(memory).toStrictEqual({ github_issues: 512 });
  });
});

describe('the processor reads the update-capable sources from the manifests', () => {
  it(`renders ${UPDATE_CAPABLE_SOURCES_ENV} on the feedback processor`, () => {
    const functions = synthProcessingTemplate().findResources('AWS::Lambda::Function', {
      Properties: { Environment: { Variables: { POWERTOOLS_SERVICE_NAME: 'voc-processor' } } },
    });
    const variables = Object.values(functions).map((fn: unknown) => JSON.stringify(fn));
    expect(variables).toHaveLength(1);
    expect(variables[0]).toContain(`"${UPDATE_CAPABLE_SOURCES_ENV}":"[\\"github_issues\\"]"`);
  }, SYNTH_TIMEOUT_MS);
});

describe('the generated capability tables (8.00.00)', () => {
  const generated = JSON.stringify(pluginCapabilityTable(PLUGINS), null, 2);

  it.each(CAPABILITY_TABLE_FILES)('%s is what the generator writes from the manifests (npm run generate:manifests)', (file) => {
    expect(readFileSync(path.join(__dirname, '..', file), 'utf8')).toBe(generated);
  });

  const declaring = (flag: 'issueAnalytics' | 'scraperConfigs' | 'githubAppSignIn' | 's3Trigger' | 'browser') =>
    Object.entries(pluginCapabilityTable(PLUGINS).plugins).filter(([, entry]) => entry[flag]).map(([id]) => id);

  it.each([
    ['issueAnalytics', ['github_issues']],
    ['githubAppSignIn', ['github_issues']],
    ['scraperConfigs', ['webscraper']],
    ['s3Trigger', ['s3_import']],
    ['browser', ['web_reviews']],
  ] as const)('names %s where the plugins declare it', (flag, ids) => {
    expect(declaring(flag)).toStrictEqual(ids);
  });

  it('names the connectors where the plugins declare them', () => {
    const { plugins } = pluginCapabilityTable(PLUGINS);
    const connectors = Object.entries(plugins)
      .flatMap(([id, entry]): Array<[string, unknown]> => (entry.connectors ? [[id, entry.connectors]] : []));
    expect(Object.fromEntries(connectors))
      .toStrictEqual({
        app_reviews_android: { identityField: 'package_name', kind: 'google_play', sourceSuffix: '_Android' },
        app_reviews_ios: { identityField: 'app_id', kind: 'app_store', sourceSuffix: '_iOS' },
        web_reviews: { identityField: 'url', kind: 'review_page' },
      });
  });

  it('lists the plugins in code-unit order, whatever their order on disk', () => {
    const plugins = [manifest({ id: 'zeta' }), manifest({ id: 'alpha' })];
    expect(Object.keys(pluginCapabilityTable(plugins).plugins)).toStrictEqual(['alpha', 'zeta']);
  });
});

describe('the one-plugin capabilities', () => {
  const signingIn = (id: string) => manifest({ id, infrastructure: { ingestor: { enabled: true, githubAppSignIn: true } } });

  it('finds the bundled plugins by what they declare, never by their ids', () => {
    expect([githubAppSignInPlugin(PLUGINS), s3ImportPlugin(PLUGINS), browserPlugin(PLUGINS)])
      .toStrictEqual(['github_issues', 's3_import', 'web_reviews']);
  });

  it('refuses a second plugin signing in with a GitHub App, and answers none without one', () => {
    expect(() => githubAppSignInPlugin([signingIn('one'), signingIn('two')])).toThrow(/one plugin at most/);
    expect(githubAppSignInPlugin([manifest({ id: 'other' })])).toBeUndefined();
  });

  it('refuses no S3 import, or two', () => {
    const s3 = (id: string) => manifest({ id, infrastructure: { s3Trigger: { enabled: true, suffixes: ['.csv'] } } });
    expect(() => s3ImportPlugin([])).toThrow(/infrastructure.s3Trigger/);
    expect(() => s3ImportPlugin([s3('one'), s3('two')])).toThrow(/not 2/);
  });

  it.each([
    [{ connectors: { identityField: 'url', kind: 'forum' } }],
    [{ connectors: { identityField: 'url', kind: 'review_page', extra: true } }],
    [{ connectors: { kind: 'app_store' } }],
    [{ connectors: { identityField: 'app_id', kind: 'app_store', sourceSuffix: 'iOS' } }],
  ])('refuses a malformed connectors capability (%j)', (capabilities) => {
    expect(ManifestSchema.safeParse({ ...BASE, capabilities }).success).toBe(false);
  });
});
