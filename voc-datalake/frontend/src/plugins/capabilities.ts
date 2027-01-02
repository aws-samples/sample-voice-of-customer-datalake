/**
 * @fileoverview The plugins the web app treats in a way of their own, found by what their manifests declare
 * (`capabilities` in manifests.json, generated from each plugin's manifest by scripts/generate-manifests.ts), never
 * by their ids (TENETS.md tenet 5, 8.00.00). Every bundled plugin is listed, deployed or not: whether one is deployed
 * is its `enabled` flag. The connector plugins and the source run lists are the assistant's own
 * (`@stream/plugin-capabilities`), which reads the same manifests.
 *
 * Read from manifests.json itself, not through `./index`: a page's test that stands in for the plugin list
 * (`vi.mock('../../plugins')`) changes what is deployed, never what a plugin is.
 *
 * @module plugins/capabilities
 */
import rawManifests from './manifests.json'
import { safeValidateManifests, type PluginManifest } from './types'

const BUNDLED: readonly PluginManifest[] = safeValidateManifests(rawManifests) ?? []

function idsWhere(test: (capabilities: NonNullable<PluginManifest['capabilities']>) => boolean): string[] {
  return BUNDLED.flatMap((plugin) => (plugin.capabilities !== undefined && test(plugin.capabilities) ? [plugin.id] : []))
}

/** The bundled plugin of id `id` (its icon, category and capabilities), or undefined for any other source. */
export function bundledPlugin(id: string): PluginManifest | undefined {
  return BUNDLED.find((plugin) => plugin.id === id)
}

/** The plugin whose ingestor signs in with a GitHub App (`infrastructure.ingestor.githubAppSignIn`), or undefined. */
export const GITHUB_APP_SIGN_IN_PLUGIN: string | undefined = idsWhere((c) => c.githubAppSignIn)[0]

/** The plugin whose records are issues with releases and labels (`capabilities.issueAnalytics`), or undefined. */
export const ISSUE_ANALYTICS_PLUGIN: string | undefined = idsWhere((c) => c.issueAnalytics)[0]

/** The plugin whose settings are a list of scrapers (`capabilities.scraperConfigs`), or undefined. */
export const SCRAPER_CONFIGS_PLUGIN: string | undefined = idsWhere((c) => c.scraperConfigs)[0]

/** The plugins the S3 import bucket's object-created events run (`infrastructure.s3Trigger`). */
export const S3_TRIGGER_PLUGINS: readonly string[] = idsWhere((c) => c.s3Trigger)
