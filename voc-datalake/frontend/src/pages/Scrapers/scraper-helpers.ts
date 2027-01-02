/**
 * @fileoverview Shared utilities for Scrapers page components.
 * @module pages/Scrapers/scraper-helpers
 */
import type { TFunction } from 'i18next'
import { CONNECTOR_PLUGINS, connectorPluginOf, connectorsOf } from '@stream/plugin-capabilities'

/** The generic web-review plugin: its "apps" are review pages, named by their URL. The plugin whose manifest's
 *  `capabilities.connectors.kind` is `review_page` (`@stream/plugin-capabilities`: never a spelled id, TENETS.md
 *  tenet 5); '' without one. */
export const WEB_REVIEWS_PLUGIN_ID = connectorPluginOf('review_page') ?? ''

/**
 * Plugins served by `/integrations/{source}/apps`: the manifests' `capabilities.connectors`, as APP_CONFIG_PLUGINS in
 * lambda/api/integrations_handler.py (and mock-server.js): any other source answers 400 there, so nothing may ask it
 * for app configs.
 */
const APP_CONFIG_PLUGIN_IDS: ReadonlySet<string> = new Set(CONNECTOR_PLUGINS)

/** Whether a plugin keeps a list of app configs (and so has the app editor). */
export function supportsAppConfigs(pluginId: string): boolean {
  return APP_CONFIG_PLUGIN_IDS.has(pluginId)
}

/** One configured app of a multi-instance plugin (iOS/Android app reviews), as the API returns it. */
export type AppConfig = Record<string, string>

/**
 * The record's own value for `key`, or `undefined`. The index signature promises a value for
 * every key, but a wire record holds only the keys that were sent — and `Object.hasOwn` keeps an
 * inherited name (`'constructor'`) from answering for a missing one.
 */
export function ownValue<V>(record: Readonly<Record<string, V>>, key: string): V | undefined {
  return Object.hasOwn(record, key) ? record[key] : undefined
}

/** A field of an app config, `''` when the record does not carry it. */
export function appField(app: AppConfig, key: string): string {
  return ownValue(app, key) ?? ''
}

/** The connector's own app or page (its manifest's `connectors.identityField`), '' for any other plugin. */
export function getAppIdentifier(app: AppConfig, pluginId: string): string {
  const field = connectorsOf(pluginId)?.identityField
  return field === undefined ? '' : appField(app, field)
}

/** What the card says a scraper is doing: running on a schedule, waiting for a manual run, or paused. */
export type ScheduleState = 'scheduled' | 'manual' | 'paused'

export function scheduleState(scraper: Readonly<{ enabled: boolean; frequency_minutes: number }>): ScheduleState {
  if (!scraper.enabled) return 'paused'
  return scraper.frequency_minutes > 0 ? 'scheduled' : 'manual'
}

const MINUTES_PER_HOUR = 60
const MINUTES_PER_DAY = 1440

/**
 * How often a source runs, in the reader's language ("Manual only", "Every 15 minutes",
 * "Every hour", "Every 3 hours", "Daily", "Every 2 days"); "—" for a runtime-sparse record
 * (issue #169: it used to render 'undefinedm'). `t` is any `t` (keys are namespaced).
 */
export function getFrequencyLabel(minutes: number, t: TFunction): string {
  if (!Number.isFinite(minutes) || minutes < 0) return '—'
  if (minutes === 0) return t('scrapers:frequency.manual')
  if (minutes === MINUTES_PER_HOUR) return t('scrapers:frequency.hourly')
  if (minutes === MINUTES_PER_DAY) return t('scrapers:frequency.daily')
  if (minutes % MINUTES_PER_DAY === 0) return t('scrapers:frequency.everyDays', { count: minutes / MINUTES_PER_DAY })
  if (minutes % MINUTES_PER_HOUR === 0) return t('scrapers:frequency.everyHours', { count: minutes / MINUTES_PER_HOUR })
  return t('scrapers:frequency.everyMinutes', { count: minutes })
}

/**
 * Reviews that will be imported (non-empty text) but carry no date. The manual
 * import confirm route refuses the whole batch (400) when this is not zero.
 */
export function countMissingDates(reviews: ReadonlyArray<{ text: string; date: string | null }>): number {
  return reviews.filter((r) => r.text.trim() !== '' && (r.date == null || r.date === '')).length
}

/** Reviews that will be imported whose date is the import-date default (no date in the text). */
export function countDefaultedDates(reviews: ReadonlyArray<{ text: string; date: string | null; date_defaulted?: boolean }>): number {
  return reviews.filter((r) => r.text.trim() !== '' && r.date_defaulted === true && r.date != null && r.date !== '').length
}

/** How much of a left-out review's text its name quotes. */
const OPENING_CHARS = 60

/**
 * Each review a confirmed paste left out for its redaction (`redaction_unavailable.rows`, 7.71.04) as its notice names
 * it: its number in the list confirmed and its opening words, since that list is gone once imported. `rows` count the
 * reviews sent, those with text, as the server does.
 */
export function leftOutNames(t: TFunction<'scrapers'>, reviews: ReadonlyArray<{ text: string }>, rows: readonly number[]): string[] {
  const sent = reviews.flatMap((review, index) => (review.text.trim() === '' ? [] : [{ position: index + 1, text: review.text.trim() }]))
  return rows.map((row) => {
    const review = sent[row - 1]
    if (review === undefined) return String(row)
    const text = review.text.length > OPENING_CHARS ? `${review.text.slice(0, OPENING_CHARS).trimEnd()}…` : review.text
    return t('unredacted.quoted', { position: review.position, text })
  })
}
