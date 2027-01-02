/**
 * @fileoverview The translated name and description of a data-source plugin.
 *
 * `manifests.json` is generated from each plugin's `manifest.json`, which is English
 * (5.35.03, e2e 5.35.02: in Spanish, Administration → Sources → Source settings still read "Android App
 * Reviews … Collect customer reviews from the Google Play Store"). The copy shown in the
 * app comes from the locale files instead, under a key derived from the plugin's id; the manifest's own text is
 * the fallback for a plugin added without keys (pluginCopy.test.tsx fails for one).
 *
 * @module plugins/pluginCopy
 */
import { useTranslation } from 'react-i18next'
import type { PluginManifest } from './types'

interface PluginCopyKeys {
  nameKey: string
  descriptionKey: string
}

/** A plugin id as its locale keys spell it (`app_reviews_ios` → `appReviewsIos`). */
function copyKeyOf(pluginId: string): string {
  return pluginId.replace(/_([a-z0-9])/g, (_match, letter: string) => letter.toUpperCase())
}

/** The locale keys of a plugin's copy, derived from its id (never a table of spelled ids, TENETS.md tenet 5): the
 *  template below is the one the i18n audit reads them through. pluginCopy.test.tsx holds every bundled plugin to
 *  have both in every locale. */
export function pluginCopyKeys(pluginId: string): PluginCopyKeys {
  const key = copyKeyOf(pluginId)
  return { nameKey: `settings:pluginCopy.${key}.name`, descriptionKey: `settings:pluginCopy.${key}.description` }
}

export interface PluginCopy {
  name: string
  description: string | undefined
}

type PluginCopyFields = Pick<PluginManifest, 'id' | 'name' | 'description'>

/** `(plugin) => { name, description }` in the UI language. */
export function usePluginCopy(): (plugin: PluginCopyFields) => PluginCopy {
  const { t, i18n } = useTranslation('settings')
  return (plugin) => {
    const keys = pluginCopyKeys(plugin.id)
    // (a plugin added without keys reads its manifest's own text)
    if (!i18n.exists(keys.nameKey)) return { name: plugin.name, description: plugin.description }
    return { name: t(keys.nameKey), description: t(keys.descriptionKey) }
  }
}
