/**
 * @fileoverview The SPA side of the connector write tools — `create_scraper`, `update_scraper`,
 * `create_app_connector` — and the pure record builders their cards and executors share, so the card shows exactly
 * the record that is saved.
 *
 * The argument schemas and bounds are the stream Lambda's own (`@stream/assistant/tools/client/scraper-schemas`;
 * the registry parses each card with them), held to `lambda/api/scrapers_handler.py` (`_scraper_shape_error`), the
 * integrations route and the app-review manifests by `scraperSchemas.lockstep.test.ts`. A create's card adds one
 * rule of its own: the record it saves (omitted fields at their defaults) must be complete and within the size
 * budget. The routes re-validate everything (URL policy with DNS resolution included).
 *
 * @module assistant/approvals/scraperSchemas
 */
import {
  APP_CONNECTOR_DEFAULTS, SCRAPER_LIMITS, SORT_ORDERS_BY_KIND, WEB_REVIEW_PAGES, WEB_REVIEW_REVIEWS, connectorIdField,
  connectorKind, createScraperArgsSchema,
} from '@stream/assistant/tools/client/scraper-schemas'
import type { z } from 'zod'
import type { createAppConnectorArgsSchema, updateScraperArgsSchema } from '@stream/assistant/tools/client/scraper-schemas'
import type { ScraperConfig } from '../../api/types'

/** The tool's create, and the card's own rule: the record it saves is complete and within the size budget. */
export const createScraperArgs = createScraperArgsSchema
  .refine((a) => scraperRecordProblem(createdScraperRecord(a)) === null, { error: 'the scraper config is incomplete or too large' })

export type CreateScraperArgs = z.infer<typeof createScraperArgsSchema>
export type UpdateScraperArgs = z.infer<typeof updateScraperArgsSchema>
export type ScraperUpdates = UpdateScraperArgs['updates']

// ── Records (what the card shows = what is saved) ───────────────────────────

const DEFAULT_PAGINATION: ScraperConfig['pagination'] = { enabled: false, param: 'page', max_pages: 1, start: 1 }

/** The complete record a create saves: omitted fields take their OFF defaults (disabled, manual runs only). */
export function createdScraperRecord(args: CreateScraperArgs): ScraperConfig {
  const { pagination, ...rest } = args
  return {
    ...rest,
    enabled: args.enabled ?? false,
    base_url: args.base_url ?? '',
    urls: args.urls ?? [],
    frequency_minutes: args.frequency_minutes ?? 0,
    container_selector: args.container_selector ?? '',
    text_selector: args.text_selector ?? '',
    pagination: { ...DEFAULT_PAGINATION, ...pagination },
  }
}

/** The stored scraper with the proposed fields replacing theirs (pagination merged key by key). */
export function mergedScraperRecord(base: ScraperConfig, updates: ScraperUpdates): ScraperConfig {
  const { pagination, ...rest } = updates
  return { ...base, ...rest, pagination: { ...base.pagination, ...pagination } }
}

const byteLength = (value: unknown) => new TextEncoder().encode(JSON.stringify(value)).length

/** Why `record` must not be saved (css without selectors, over the size budget), else null. */
export function scraperRecordProblem(record: ScraperConfig): string | null {
  const css = record.extraction_method === 'css'
  if (css && (record.container_selector.trim() === '' || record.text_selector.trim() === '')) {
    return 'A css scraper needs container_selector and text_selector.'
  }
  if (byteLength(record) > SCRAPER_LIMITS.maxScraperBytes) {
    return `A scraper config may be at most ${SCRAPER_LIMITS.maxScraperBytes} bytes.`
  }
  return null
}

/** Order-independent JSON of a record: equal fingerprints = the same stored scraper. */
export function scraperFingerprint(record: unknown): string {
  return JSON.stringify(record, (_key, value: unknown) => {
    if (value === null || typeof value !== 'object' || Array.isArray(value)) return value
    return Object.fromEntries(Object.entries(value).sort(([a], [b]) => a.localeCompare(b)))
  })
}

// ── App-review connectors ───────────────────────────────────────────────────

export type CreateAppConnectorArgs = z.infer<typeof createAppConnectorArgsSchema>

/** The config a create saves (string values, as the route stores them; the server mints the id). */
export function appConnectorRecord(args: CreateAppConnectorArgs): Record<string, string> {
  const frequency = String(args.frequency_minutes ?? APP_CONNECTOR_DEFAULTS.frequencyMinutes)
  // Absent = an ordinary source; the card's "Radar source" row reads it from here.
  const radar: Record<string, string> = args.radar_brand === undefined ? {} : { radar_brand: args.radar_brand }
  const kind = connectorKind(args.source)
  if (kind === 'review_page') {
    return {
      app_name: args.app_name,
      url: args.url ?? '',
      max_pages: String(args.max_pages ?? WEB_REVIEW_PAGES.default),
      max_reviews: String(args.max_reviews ?? WEB_REVIEW_REVIEWS.default),
      frequency_minutes: frequency,
      ...radar,
    }
  }
  const idField = connectorIdField(args.source)
  const orders: readonly string[] = SORT_ORDERS_BY_KIND[kind]
  return {
    app_name: args.app_name,
    [idField]: args[idField] ?? '',
    sort_by: args.sort_by ?? orders[0] ?? '',
    max_reviews_per_run: String(args.max_reviews_per_run ?? APP_CONNECTOR_DEFAULTS.maxReviewsPerRun),
    frequency_minutes: frequency,
    ...radar,
  }
}
