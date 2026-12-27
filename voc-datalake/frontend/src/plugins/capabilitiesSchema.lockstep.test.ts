/**
 * The web app reads its manifests' `capabilities` through the stream Lambda's schema (`@stream/plugin-capabilities`
 * `pluginSchema`, the source of truth), picked to the flags its pages read (plugins/types.ts). These cases hold the
 * generated manifests.json to that shared schema and the pick to what it drops.
 */
import { describe, expect, it } from 'vitest'
import { pluginSchema } from '@stream/plugin-capabilities'
import { z } from 'zod'
import { WEBSCRAPER_MANIFEST_CORE } from './manifest-fixtures'
import rawManifests from './manifests.json'
import { PluginManifestSchema, safeValidateManifests } from './types'

const PAGE_FLAGS = ['githubAppSignIn', 'issueAnalytics', 's3Trigger', 'scraperConfigs'] as const

const rawCapabilities = z.array(z.object({ id: z.string(), capabilities: z.unknown() })).parse(rawManifests)

/** Every boolean flag of the shared schema, off (derived from it, so a new flag needs no edit here). */
const ALL_FLAGS_OFF: Record<string, boolean> = Object.fromEntries(
  Object.keys(pluginSchema.shape).filter((key) => key !== 'connectors').map((key) => [key, false]),
)

function withoutFlag(flag: string): Record<string, boolean> {
  return Object.fromEntries(Object.entries(ALL_FLAGS_OFF).filter(([key]) => key !== flag))
}

function manifestWith(capabilities: unknown): unknown {
  return { ...WEBSCRAPER_MANIFEST_CORE, config: [], hasIngestor: true, hasWebhook: false, hasS3Trigger: false, enabled: true, capabilities }
}

describe('the manifests read through the shared capabilities schema', () => {
  it.each(rawCapabilities.map((manifest) => [manifest.id, manifest.capabilities]))(
    "%s's capabilities pass the stream's own schema",
    (_id, capabilities) => {
      expect(pluginSchema.safeParse(capabilities).success).toBe(true)
    },
  )

  it('parses every bundled manifest, each keeping only the flags the pages read', () => {
    const parsed = safeValidateManifests(rawManifests)

    expect(parsed).toHaveLength(rawCapabilities.length)
    for (const manifest of parsed ?? []) {
      expect(Object.keys(manifest.capabilities ?? {}).sort((a, b) => a.localeCompare(b))).toStrictEqual([...PAGE_FLAGS])
    }
  })

  it('drops the assistant-only fields (the connectors, the run and schedule flags)', () => {
    const result = PluginManifestSchema.parse(
      manifestWith({ ...ALL_FLAGS_OFF, scheduled: true, connectors: { identityField: 'app_id', kind: 'app_store' } }),
    )

    expect(result.capabilities).toStrictEqual(Object.fromEntries(PAGE_FLAGS.map((flag) => [flag, false])))
  })

  it.each(PAGE_FLAGS)('refuses capabilities without %s', (flag) => {
    expect(PluginManifestSchema.safeParse(manifestWith(withoutFlag(flag))).success).toBe(false)
  })

  it('refuses a flag of the wrong type, as the shared schema does', () => {
    expect(PluginManifestSchema.safeParse(manifestWith({ ...ALL_FLAGS_OFF, issueAnalytics: 'yes' })).success).toBe(false)
  })
})
