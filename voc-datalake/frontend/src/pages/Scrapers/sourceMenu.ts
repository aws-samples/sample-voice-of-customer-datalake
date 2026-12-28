/**
 * @fileoverview The "New source" menu, grouped by what the person HAS rather
 * than by how the platform reads it: a website link, an app, a file, some
 * pasted text, a tool. The technical options (CSS-selector scrapers, sample
 * data for demos, any unrecognised plugin) sit in a collapsed "Advanced" group.
 *
 * Pure: `buildSourceMenu` turns the deployed plugins and the scraper templates
 * into groups of entries; the selector renders them.
 *
 * @module pages/Scrapers/sourceMenu
 */
import type { ScraperTemplate } from '../../api/types'
import type { PluginManifest } from '../../plugins/types'
import { BEDROCK_PRESET, offersBedrockWebSearch } from './webReviewMethod'
import { connectorsOf, type ConnectorKind } from '@stream/plugin-capabilities'
import { ISSUE_ANALYTICS_PLUGIN, S3_TRIGGER_PLUGINS } from '../../plugins/capabilities'

export type SourceGroupId = 'website' | 'app' | 'file' | 'paste' | 'tool' | 'advanced'

/** What choosing an entry does. */
type SourceAction =
  /** `preset`: the values a new app of the plugin starts with (the Bedrock web search page's `method`). */
  | { readonly kind: 'plugin'; readonly plugin: PluginManifest; readonly preset?: Readonly<Record<string, string>> }
  | { readonly kind: 'template'; readonly template: ScraperTemplate }
  | { readonly kind: 'generator'; readonly plugin: PluginManifest }
  | { readonly kind: 'manual' | 'json' | 'csv' }

/** The catalogue keys of an entry's one-line title and description. */
interface EntryKeys {
  readonly title: string
  readonly description: string
}

export interface SourceEntry {
  readonly id: string
  /** Its own words in `scrapers:sourceMenu.items` when the id is known; else the manifest's. */
  readonly keys: EntryKeys | undefined
  readonly fallbackTitle: string
  readonly fallbackDescription: string
  readonly action: SourceAction
  /** Creating it is admin-only (scrapers, every import). */
  readonly adminOnly: boolean
}

export interface SourceGroup {
  readonly id: SourceGroupId
  readonly entries: readonly SourceEntry[]
}

const GROUP_ORDER: readonly SourceGroupId[] = ['website', 'app', 'file', 'paste', 'tool', 'advanced']

/** What a plugin is to the menu, from its manifest's capabilities (`@stream/plugin-capabilities`: never its id,
 *  TENETS.md tenet 5). */
type PluginRole = 'reviewPage' | 'ios' | 'android' | 's3' | 'github' | 'synthetic'

const KIND_ROLES: Readonly<Record<ConnectorKind, PluginRole>> = { review_page: 'reviewPage', app_store: 'ios', google_play: 'android' }

function pluginRoleOf(plugin: PluginManifest): PluginRole | undefined {
  const kind = connectorsOf(plugin.id)?.kind
  if (kind !== undefined) return KIND_ROLES[kind]
  if (S3_TRIGGER_PLUGINS.includes(plugin.id)) return 's3'
  if (plugin.id === ISSUE_ANALYTICS_PLUGIN) return 'github'
  return plugin.category === 'synthetic' ? 'synthetic' : undefined
}

/** Each role's group; any other plugin is Advanced. */
const ROLE_GROUPS: Readonly<Partial<Record<PluginRole, SourceGroupId>>> = {
  reviewPage: 'website', ios: 'app', android: 'app', s3: 'file', github: 'tool',
}

/** Plugins whose configuration is a data import (the S3 import bucket): admin-only like every import. */
const ADMIN_ONLY_ROLES: ReadonlySet<PluginRole | undefined> = new Set<PluginRole | undefined>(['s3'])

/** A review page read from Amazon Bedrock's web search index: the web_reviews plugin with its `method` preset. */
export const BEDROCK_ENTRY_ID = 'web_reviews_bedrock'

/** Entry ids with their own title + description (literal keys, so the i18n audit sees them). */
const ENTRY_KEYS: Readonly<Record<string, EntryKeys>> = {
  [BEDROCK_ENTRY_ID]: { title: 'sourceMenu.items.webReviewsBedrock.title', description: 'sourceMenu.items.webReviewsBedrock.description' },
  template_review_jsonld: { title: 'sourceMenu.items.customScraper.title', description: 'sourceMenu.items.customScraper.description' },
  template_custom_css: { title: 'sourceMenu.items.cssScraper.title', description: 'sourceMenu.items.cssScraper.description' },
  csv: { title: 'sourceMenu.items.csv.title', description: 'sourceMenu.items.csv.description' },
  json: { title: 'sourceMenu.items.json.title', description: 'sourceMenu.items.json.description' },
  manual: { title: 'sourceMenu.items.paste.title', description: 'sourceMenu.items.paste.description' },
}

/** Each plugin role's title + description (literal keys, so the i18n audit sees them). */
const ROLE_KEYS: Readonly<Record<PluginRole, EntryKeys>> = {
  reviewPage: { title: 'sourceMenu.items.webReviews.title', description: 'sourceMenu.items.webReviews.description' },
  ios: { title: 'sourceMenu.items.ios.title', description: 'sourceMenu.items.ios.description' },
  android: { title: 'sourceMenu.items.android.title', description: 'sourceMenu.items.android.description' },
  s3: { title: 'sourceMenu.items.s3.title', description: 'sourceMenu.items.s3.description' },
  github: { title: 'sourceMenu.items.github.title', description: 'sourceMenu.items.github.description' },
  synthetic: { title: 'sourceMenu.items.synthetic.title', description: 'sourceMenu.items.synthetic.description' },
}

function pluginKeys(plugin: PluginManifest): EntryKeys | undefined {
  const role = pluginRoleOf(plugin)
  return role === undefined ? undefined : ROLE_KEYS[role]
}

function keysOf(id: string): EntryKeys | undefined {
  return Object.hasOwn(ENTRY_KEYS, id) ? ENTRY_KEYS[id] : undefined
}

function pluginEntry(plugin: PluginManifest): SourceEntry {
  return {
    id: plugin.id, fallbackTitle: plugin.name, fallbackDescription: plugin.description ?? '', keys: pluginKeys(plugin),
    action: { kind: 'plugin', plugin }, adminOnly: ADMIN_ONLY_ROLES.has(pluginRoleOf(plugin)),
  }
}

/** The Bedrock web search tile, beside "Review page": only when the deployed plugin reads a page's `method` and the
 *  deployment offers the method (not under the EU inference scope). */
function bedrockEntries(plugin: PluginManifest): SourceEntry[] {
  if (!offersBedrockWebSearch(plugin)) return []
  return [{
    id: BEDROCK_ENTRY_ID, fallbackTitle: plugin.name, fallbackDescription: plugin.description ?? '',
    keys: keysOf(BEDROCK_ENTRY_ID), action: { kind: 'plugin', plugin, preset: BEDROCK_PRESET }, adminOnly: false,
  }]
}

function templateEntry(template: ScraperTemplate): SourceEntry {
  const id = `template_${template.id}`
  return {
    id, fallbackTitle: template.name, fallbackDescription: template.description, keys: keysOf(id),
    action: { kind: 'template', template }, adminOnly: true,
  }
}

function generatorEntry(plugin: PluginManifest): SourceEntry {
  return {
    id: plugin.id, fallbackTitle: plugin.name, fallbackDescription: plugin.description ?? '', keys: pluginKeys(plugin),
    action: { kind: 'generator', plugin }, adminOnly: false,
  }
}

function importEntry(kind: 'manual' | 'json' | 'csv'): SourceEntry {
  return { id: kind, fallbackTitle: kind, fallbackDescription: '', keys: keysOf(kind), action: { kind }, adminOnly: true }
}

/** The structured-data template is the plain "custom scraper"; any other template is technical. */
function templateGroup(template: ScraperTemplate): SourceGroupId {
  return template.extraction_method === 'jsonld' ? 'website' : 'advanced'
}

function groupOf(entry: SourceEntry): SourceGroupId {
  const { action } = entry
  if (action.kind === 'plugin') {
    const role = pluginRoleOf(action.plugin)
    return (role === undefined ? undefined : ROLE_GROUPS[role]) ?? 'advanced'
  }
  if (action.kind === 'template') return templateGroup(action.template)
  if (action.kind === 'generator') return 'advanced'
  return action.kind === 'manual' ? 'paste' : 'file'
}

/** Within a group, the entries in this order (a plugin's by its role; unlisted ones keep their input order, after
 *  these). */
const ENTRY_ORDER: readonly string[] = [
  'role:reviewPage', BEDROCK_ENTRY_ID, 'template_review_jsonld', 'role:ios', 'role:android', 'csv', 'json', 'role:s3',
]

/** Where an entry is placed: its plugin's role (the Bedrock tile has its own place), else its id. */
function orderKey(entry: SourceEntry): string {
  const { action } = entry
  if (action.kind !== 'plugin' || entry.id === BEDROCK_ENTRY_ID) return entry.id
  const role = pluginRoleOf(action.plugin)
  return role === undefined ? entry.id : `role:${role}`
}

/** `list` with the ENTRY_ORDER entries first, in that order, then the rest as given. */
function ordered(list: readonly SourceEntry[]): SourceEntry[] {
  const first = ENTRY_ORDER.flatMap((key) => list.filter((entry) => orderKey(entry) === key))
  return [...first, ...list.filter((entry) => !ENTRY_ORDER.includes(orderKey(entry)))]
}

export function buildSourceMenu(
  plugins: readonly PluginManifest[],
  templates: readonly ScraperTemplate[],
  generators: readonly PluginManifest[],
): SourceGroup[] {
  const entries = [
    ...plugins.flatMap((plugin) => [pluginEntry(plugin), ...bedrockEntries(plugin)]),
    ...templates.map(templateEntry),
    importEntry('csv'), importEntry('json'), importEntry('manual'),
    ...generators.map(generatorEntry),
  ]
  return GROUP_ORDER
    .map((id) => ({ id, entries: ordered(entries.filter((entry) => groupOf(entry) === id)) }))
    .filter((group) => group.entries.length > 0)
}
