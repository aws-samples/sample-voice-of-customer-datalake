/**
 * @fileoverview The plugin loader over a given `manifests.json`: the synthetic generators it offers
 * (enabled ones only), the disabled plugins it leaves out of the enabled list, and a manifest file
 * that fails validation (no plugin at all, and one console line saying why).
 */
import { afterEach, describe, expect, it, vi } from 'vitest'
import { WEBSCRAPER_MANIFEST_CORE } from './manifest-fixtures'
import type { PluginManifest } from './types'

const FLAGS = { hasIngestor: true, hasWebhook: false, hasS3Trigger: false }
/** The loader's own line when a non-empty manifest file fails validation. */
const INVALID_LINE = 'Plugin manifests failed validation. Check manifest format.'

const WEBSCRAPER: PluginManifest = { ...WEBSCRAPER_MANIFEST_CORE, config: [...WEBSCRAPER_MANIFEST_CORE.config], ...FLAGS, enabled: true }
const GENERATOR: PluginManifest = { id: 'synthetic_reviews', name: 'Synthetic Reviews', icon: 'Sparkles', category: 'synthetic', config: [], ...FLAGS, enabled: true }
const OFF_GENERATOR: PluginManifest = { ...GENERATOR, id: 'synthetic_off', name: 'Retired Generator', enabled: false }
const OFF_SCRAPER: PluginManifest = { ...WEBSCRAPER, id: 'webscraper_off', enabled: false }

/** A fresh loader that reads `manifests` as its generated file. */
async function loaderWith(manifests: unknown[]) {
  vi.resetModules()
  vi.doMock('./manifests.json', () => ({ default: manifests }))
  return import('./index')
}

afterEach(() => {
  vi.doUnmock('./manifests.json')
  vi.restoreAllMocks()
})

describe('getSyntheticPlugins', () => {
  it('offers only the enabled synthetic generators', async () => {
    const { getSyntheticPlugins } = await loaderWith([WEBSCRAPER, GENERATOR, OFF_GENERATOR])
    expect(getSyntheticPlugins().map((plugin) => plugin.id)).toStrictEqual(['synthetic_reviews'])
  })

  it('offers none when no generator is enabled', async () => {
    const { getSyntheticPlugins } = await loaderWith([WEBSCRAPER, OFF_GENERATOR])
    expect(getSyntheticPlugins()).toStrictEqual([])
  })
})

describe('getEnabledPlugins', () => {
  it('leaves the disabled plugins out, keeping their order', async () => {
    const { getEnabledPlugins, getPluginManifests } = await loaderWith([OFF_SCRAPER, WEBSCRAPER, OFF_GENERATOR, GENERATOR])
    expect(getEnabledPlugins().map((plugin) => plugin.id)).toStrictEqual(['webscraper', 'synthetic_reviews'])
    expect(getPluginManifests()).toHaveLength(4)
  })
})

describe('a manifest file that fails validation', () => {
  it('loads no plugin and says the format is wrong', async () => {
    const errors = vi.spyOn(console, 'error').mockImplementation(() => {})
    const { getPluginManifests, getEnabledPlugins } = await loaderWith([{ id: 'broken', enabled: 'yes' }])
    expect(getPluginManifests()).toStrictEqual([])
    expect(getEnabledPlugins()).toStrictEqual([])
    expect(errors).toHaveBeenCalledWith(INVALID_LINE)
  })

  it('stays quiet about an empty manifest file', async () => {
    const errors = vi.spyOn(console, 'error').mockImplementation(() => {})
    const { getPluginManifests } = await loaderWith([])
    expect(getPluginManifests()).toStrictEqual([])
    expect(errors).not.toHaveBeenCalledWith(INVALID_LINE)
  })
})
