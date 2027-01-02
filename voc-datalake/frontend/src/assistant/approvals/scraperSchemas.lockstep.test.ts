/**
 * LOCKSTEP: the connector tools' schemas, which the stream Lambda declares and the SPA's approval cards parse with
 * (`@stream/assistant/tools/client/scraper-schemas`, one declaration) ⇄ the routes that store the configs
 * (`lambda/api/scrapers_handler.py`, its id rule in `lambda/shared/row_ids.py`, `integrations_handler.py`) and the
 * app-review manifests. The stream's constants are read as TEXT (so un-exported ones count too). A bound the tool
 * accepts and the route does not would be a save the route rejects after the user approved it.
 */
import { describe, it, expect } from 'vitest'
import { readFileSync } from 'node:fs'
import { join } from 'node:path'
import { z } from 'zod'
import {
  APP_CONNECTOR_LIMITS, APP_FREQUENCY_MINUTES, SCRAPER_LIMITS, SCRAPER_SELECTOR_FIELDS, SORT_ORDERS_BY_KIND,
  WEB_REVIEW_PAGES, WEB_REVIEW_REVIEWS, createAppConnectorArgsSchema, updateScraperArgsSchema,
} from '@stream/assistant/tools/client/scraper-schemas'
import { CONNECTOR_PLUGINS } from '@stream/plugin-capabilities'
import { at } from '@test/defined'
import { constStringList } from '@test/sourceLiterals'

const ROOT = join(__dirname, '../../../..')
const read = (path: string) => readFileSync(join(ROOT, path), 'utf8')
const stream = read('lambda/stream/src/assistant/tools/client/scraper-schemas.ts')
const handler = read('lambda/api/scrapers_handler.py')
// The list bounds both scraper routes share (POST /scrapers, PUT /integrations/webscraper/credentials).
const scraperLimits = read('lambda/shared/scraper_limits.py')
const rowIds = read('lambda/shared/row_ids.py')
const integrations = read('lambda/api/integrations_handler.py')

const streamList = (name: string) => constStringList(stream, name)

/**
 * `NAME = <int expression>` (or `NAME: Final = …`) in scrapers_handler.py or shared/scraper_limits.py,
 * evaluated (`8 * 1024`, `30 * 24 * 60`, `10_000`).
 */
function pythonInt(name: string): number {
  const pattern = new RegExp(`^${name}(?:: Final)? = ([\\d_ *]+)$`, 'm')
  const match = pattern.exec(handler) ?? pattern.exec(scraperLimits)
  if (match === null) throw new Error(`${name} not found in scrapers_handler.py or shared/scraper_limits.py`)
  return at(match, 1).split('*').map((part) => Number(part.trim().replaceAll('_', ''))).reduce((a, b) => a * b, 1)
}

const manifestSchema = z.object({
  config: z.array(z.object({ key: z.string(), options: z.array(z.object({ value: z.string() })).optional() })),
})
const manifest = (id: string) => manifestSchema.parse(JSON.parse(read(`plugins/${id}/manifest.json`)))
const options = (id: string, key: string) => manifest(id).config.find((field) => field.key === key)?.options?.map((o) => o.value) ?? []
const sorted = (values: readonly string[]) => [...values].sort((a, b) => a.localeCompare(b))

describe('scraper bounds: the tools ⇄ scrapers_handler.py', () => {
  it('the limits are the route\u2019s', () => {
    expect({ ...SCRAPER_LIMITS }).toStrictEqual({
      maxUrls: pythonInt('MAX_URLS_PER_SCRAPER'),
      maxUrlLength: pythonInt('MAX_URL_LENGTH'),
      maxTextField: pythonInt('MAX_TEXT_FIELD_LENGTH'),
      maxPaginationParam: pythonInt('MAX_PAGINATION_PARAM_LENGTH'),
      maxPages: pythonInt('MAX_PAGINATION_PAGES'),
      maxPaginationStart: pythonInt('MAX_PAGINATION_START'),
      maxFrequencyMinutes: pythonInt('MAX_FREQUENCY_MINUTES'),
      maxScraperBytes: pythonInt('MAX_SCRAPER_BYTES'),
    })
  })

  it('the same id pattern as the route', () => {
    // JavaScript's `$` is Python's `\Z` (end of input); Python's `$` would also accept a trailing newline.
    // The route validates ids with shared.row_ids.OPAQUE_ID_RE.
    expect(handler).toContain('from shared.row_ids import OPAQUE_ID_RE')
    expect(handler).toContain('OPAQUE_ID_RE.fullmatch(scraper_id)')
    const python = /OPAQUE_ID_RE: Final = re\.compile\(r'([^']+)'\)/.exec(rowIds)
    const tool = /SCRAPER_ID_PATTERN = \/(.+)\/;/.exec(stream)
    expect(at(python ?? [], 1)).toBe(at(tool ?? [], 1).replace(/\$$/, String.raw`\Z`))
  })

  it('the same methods and selector fields (the route\u2019s TEXT_FIELDS minus name and template)', () => {
    expect(streamList('EXTRACTION_METHODS')).toStrictEqual(['css', 'jsonld'])
    expect(/EXTRACTION_METHODS = \('css', 'jsonld'\)/.test(handler)).toBe(true)
    const textFields = [.../TEXT_FIELDS = \(([^)]*)\)/.exec(handler)?.[1]?.matchAll(/'([^']+)'/g) ?? []].map((m) => at(m, 1))
    expect(sorted(textFields.filter((f) => f !== 'name' && f !== 'template'))).toStrictEqual(sorted(SCRAPER_SELECTOR_FIELDS))
  })

  it('an update never changes a scraper\u2019s id', () => {
    expect(updateScraperArgsSchema.safeParse({ scraper_id: 's', updates: { id: 'x' } }).success).toBe(false)
  })

  it('ignore_robots_txt: a true/false field for the tools and the route (its BOOLEAN_FIELDS)', () => {
    expect(handler).toContain("BOOLEAN_FIELDS = ('enabled', 'ignore_robots_txt')")
    for (const value of [true, false, 'true', 1, null]) {
      const args = { scraper_id: 's', updates: { ignore_robots_txt: value } }
      expect(updateScraperArgsSchema.safeParse(args).success).toBe(typeof value === 'boolean')
    }
  })
})

describe('app connector bounds: the tools ⇄ integrations_handler.py ⇄ manifests', () => {
  // (8.00.00: the sources come from the manifests' `capabilities.connectors`, on every side: never spelled out)
  it('the sources are the manifests\u2019 connector plugins, and they are the route\u2019s APP_CONFIG_PLUGINS', () => {
    expect(stream).toContain('const APP_CONNECTOR_SOURCES = CONNECTOR_PLUGINS;')
    expect(integrations).toContain('APP_CONFIG_PLUGINS: Final = frozenset(connector_plugins())')
    const declaring = ['app_reviews_ios', 'app_reviews_android', 'web_reviews']
      .filter((id) => z.object({ capabilities: z.object({ connectors: z.object({}).loose() }).loose() }).loose()
        .safeParse(JSON.parse(read(`plugins/${id}/manifest.json`))).success)
    expect(sorted(CONNECTOR_PLUGINS)).toStrictEqual(sorted(declaring))
    expect(CONNECTOR_PLUGINS).toStrictEqual(['app_reviews_ios', 'app_reviews_android', 'web_reviews'])
  })

  it('the sort orders per store, as the manifests list them', () => {
    expect(options('app_reviews_ios', 'sort_by')).toStrictEqual([...SORT_ORDERS_BY_KIND.app_store])
    expect(options('app_reviews_android', 'sort_by')).toStrictEqual([...SORT_ORDERS_BY_KIND.google_play])
  })

  it('the frequencies, as both manifests offer them', () => {
    expect(options('app_reviews_ios', 'frequency_minutes').map(Number)).toStrictEqual([...APP_FREQUENCY_MINUTES])
    expect(options('app_reviews_android', 'frequency_minutes').map(Number)).toStrictEqual([...APP_FREQUENCY_MINUTES])
  })

  it('a review cap past the limit is refused', () => {
    expect(createAppConnectorArgsSchema.safeParse({ source: 'app_reviews_ios', app_name: 'A', app_id: '1', max_reviews_per_run: APP_CONNECTOR_LIMITS.maxReviewsPerRun + 1 }).success).toBe(false)
  })

  const targetsPy = read('lambda/shared/web_review_targets.py')
  const pythonTargets = (name: string) => Number(new RegExp(`^${name}: Final = (\\d+)$`, 'm').exec(targetsPy)?.[1])

  it('the web_reviews page bounds are web_review_targets.py\u2019s, and the manifest\u2019s frequencies', () => {
    expect({ min: pythonTargets('MIN_PAGES'), max: pythonTargets('MAX_PAGES'), default: pythonTargets('DEFAULT_PAGES') }).toStrictEqual({ ...WEB_REVIEW_PAGES })
    expect(options('web_reviews', 'frequency_minutes').map(Number)).toStrictEqual([...APP_FREQUENCY_MINUTES])
  })

  it('the web_reviews review-limit bounds are web_review_targets.py\u2019s', () => {
    expect({ min: pythonTargets('MIN_REVIEWS'), max: pythonTargets('MAX_REVIEWS'), default: pythonTargets('DEFAULT_REVIEWS') }).toStrictEqual({ ...WEB_REVIEW_REVIEWS })
  })

  const web = { source: 'web_reviews', app_name: 'Acme', url: 'https://www.trustpilot.com/review/acme.example' }

  it('a web_reviews target takes a url and pages, never an app field', () => {
    expect(createAppConnectorArgsSchema.safeParse({ ...web, max_pages: WEB_REVIEW_PAGES.max }).success).toBe(true)
    expect(createAppConnectorArgsSchema.safeParse({ ...web, max_pages: WEB_REVIEW_PAGES.max + 1 }).success).toBe(false)
    expect(createAppConnectorArgsSchema.safeParse({ ...web, app_id: '1' }).success).toBe(false)
  })

  it('a web_reviews target takes a review limit up to the bound; an app does not', () => {
    expect(createAppConnectorArgsSchema.safeParse({ ...web, max_pages: 0, max_reviews: WEB_REVIEW_REVIEWS.max }).success).toBe(true)
    expect(createAppConnectorArgsSchema.safeParse({ ...web, max_reviews: WEB_REVIEW_REVIEWS.max + 1 }).success).toBe(false)
    expect(createAppConnectorArgsSchema.safeParse({ source: 'app_reviews_ios', app_name: 'A', app_id: '1', max_reviews: 1 }).success).toBe(false)
  })
})
