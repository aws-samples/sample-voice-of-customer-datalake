/**
 * 7.339.00, Radar's brand claims in a workspace (R3a; lambda/shared/workspace_request.py `check_radar_brand`): inside
 * a workspace a source may name a Radar brand only from that workspace's own brand list (its `GET /radar/brands`; the
 * deployment's list and profile brands never count there). Any other key is a 400 saying what to do; deployment-wide
 * (no `X-Workspace-Id`) nothing changes.
 *
 * 1. Acme's own list is set to one brand, Rival Co. (`PUT /radar/brands` with acme's `X-Workspace-Id`). In
 *    `/workspace/acme/scrapers`, a CSS-selector scraper with the Radar source option ticked offers Rival Co. and never
 *    the deployment's Globex; its save is one `POST /scrapers` naming acme and `radar_brand: 'rival-co'`, answered 200,
 *    and the list shows it.
 * 2. Through the API in acme: a scraper, an app connector and a CSV upload naming the deployment's `globex` get the 400
 *    with the server's exact text; the same scraper without the header is saved (deployment-wide, as before).
 * 3. 7.348.00 (api/radar_handler.py `_refuse_dropping_named_brands`): in acme's Administration → Sources → Radar,
 *    removing Rival Co. while a saved scraper names it and pressing Save brands sends acme's `PUT /radar/brands`, gets
 *    the 409, and the page says why, naming the scraper; the list keeps Rival Co. Once no source names it, the same
 *    steps remove it.
 *
 * MOCK ONLY: it needs the mock's fictional workspaces (`PUT /__mock/workspaces`, on for the spec and off again
 * afterwards, as workspaces.spec.ts does); mock-radar-brands.js keeps each workspace's list by its header. It deletes
 * the scrapers it saved and empties acme's list afterwards.
 *
 *   E2E_MOCK=1 E2E_SITE=http://127.0.0.1:<VP> E2E_API=http://127.0.0.1:<MP> E2E_OUT=/tmp/e2e-mock \
 *     npx playwright test -c playwright.config.ts --project=admin --reporter=line tests/radar-workspace-brands.spec.ts
 */
import { expect } from '@playwright/test'
import { test } from '../lib/test'
import { apiCall } from '../lib/api'
import { MOCK, RUN_ID } from '../lib/env'
import { dialogNamed } from '../lib/dialogs'
import { expectRefusal } from '../lib/expectedRefusal'
import { isApi, roleOf, site } from '../lib/fixtures'
import { isRecord } from '../lib/guards'
import { SCRAPER_EDITOR, openSourceMenu, sourceTile } from '../lib/sources'

/** shared/workspace_request.py RADAR_BRAND_NOT_IN_WORKSPACE, word for word. */
const NOT_IN_WORKSPACE = "This workspace's Radar has no brand with this key. Add the brand to this workspace's Radar brand list "
  + 'first, or save this without radar_brand.'
/** Acme's one Radar brand (made up) and its key (shared/radar_brands.brand_key). */
const RIVAL = { label: 'Rival Co.', key: 'rival-co', domains: ['rival.example'] } as const
/** A brand of the deployment's list (mock-radar-brands.js), never one of acme's. */
const DEPLOYMENT_BRAND = { label: 'Globex', key: 'globex' } as const
/** scrapers.json radarSource.label and editor.*, radar.json setup.* and brands.* (English). */
const TEXT = {
  radarSource: 'Radar source: reviews of another brand', brand: 'Radar brand', save: 'Save Scraper',
  brandsTracked: 'Brands tracked', saveBrands: 'Save brands', brandsNotSaved: 'The brands could not be saved.',
  noBrands: 'No brand is tracked yet.',
} as const

const SAVED_IN_UI = `e2e-${RUN_ID}-rival-scraper`
const API_IDS = {
  refused: `e2e-${RUN_ID}-ws-globex`, deployment: `e2e-${RUN_ID}-deployment-globex`, naming: `e2e-${RUN_ID}-ws-rival`,
} as const

/** Acme's id, read from `GET /me/workspaces` (never copied from the mock). */
async function acmeId(): Promise<string> {
  const { status, body } = await apiCall('admin', 'GET', '/me/workspaces')
  expect(status).toBe(200)
  const rows: unknown[] = isRecord(body) && Array.isArray(body['workspaces']) ? body['workspaces'] : []
  const acme = rows.find((row) => isRecord(row) && row['slug'] === 'acme')
  const id = isRecord(acme) ? acme['id'] : undefined
  if (typeof id !== 'string') throw new Error('the mock has no acme workspace')
  return id
}

/** The ids of the stored scrapers named `name` (the editor mints the id of a UI save), in `workspace`'s scope if given. */
async function scraperIdsNamed(name: string, workspace?: string): Promise<string[]> {
  const { body } = await apiCall('admin', 'GET', '/scrapers', undefined, workspace === undefined ? undefined : { workspace })
  const rows: unknown[] = isRecord(body) && Array.isArray(body['scrapers']) ? body['scrapers'] : []
  return rows.flatMap((row) => (isRecord(row) && row['name'] === name && typeof row['id'] === 'string' ? [row['id']] : []))
}

/** The ids of the stored scrapers of `workspace`'s scope naming Radar brand `key` (a crashed earlier run's included). */
async function scraperIdsNamingBrand(key: string, workspace: string): Promise<string[]> {
  const { body } = await apiCall('admin', 'GET', '/scrapers', undefined, { workspace })
  const rows: unknown[] = isRecord(body) && Array.isArray(body['scrapers']) ? body['scrapers'] : []
  return rows.flatMap((row) => (isRecord(row) && row['radar_brand'] === key && typeof row['id'] === 'string' ? [row['id']] : []))
}

const errorOf = (body: unknown): unknown => (isRecord(body) ? body['error'] : undefined)

test.describe('Radar brands in a workspace: a source names only its own list', () => {
  test.skip(!MOCK, 'needs the mock\'s fictional workspaces: dev mock only')
  test.describe.configure({ mode: 'serial' })

  let workspace = ''

  test.beforeAll(async () => {
    expect((await apiCall('admin', 'PUT', '/__mock/workspaces', { enabled: true })).status).toBe(200)
    workspace = await acmeId()
    const put = await apiCall('admin', 'PUT', '/radar/brands', { brands: [{ label: RIVAL.label, domains: RIVAL.domains }] }, { workspace })
    expect(put.status).toBe(200)
  })

  test.afterAll(async () => {
    // Each scraper is deleted in the scope it was saved in: acme's (the UI save, the naming ones) with acme's
    // X-Workspace-Id, the deployment's one without it. The refused id is never saved; it is deleted in case a broken
    // refusal saved it.
    if (workspace !== '') {
      const inAcme = [...await scraperIdsNamed(SAVED_IN_UI, workspace), ...await scraperIdsNamingBrand(RIVAL.key, workspace), API_IDS.naming,
        API_IDS.refused]
      for (const id of new Set(inAcme)) await apiCall('admin', 'DELETE', `/scrapers/${encodeURIComponent(id)}`, undefined, { workspace })
    }
    await apiCall('admin', 'DELETE', `/scrapers/${encodeURIComponent(API_IDS.deployment)}`)
    if (workspace !== '') await apiCall('admin', 'PUT', '/radar/brands', { brands: [] }, { workspace })
    await apiCall('admin', 'PUT', '/__mock/workspaces', { enabled: false })
  })

  test('the workspace\'s list is its own: Rival Co. only, never the deployment\'s brands', async () => {
    const inside = await apiCall('admin', 'GET', '/radar/brands', undefined, { workspace })
    expect(inside.status).toBe(200)
    const brands: unknown[] = isRecord(inside.body) && Array.isArray(inside.body['brands']) ? inside.body['brands'] : []
    expect(brands.map((b) => (isRecord(b) ? [b['key'], b['origin']] : null))).toStrictEqual([[RIVAL.key, 'list']])
    // Deployment-wide the list is unchanged (Globex and the rest; never acme's brand).
    const outside = await apiCall('admin', 'GET', '/radar/brands')
    const keys = (isRecord(outside.body) && Array.isArray(outside.body['brands']) ? outside.body['brands'] : [])
      .map((b: unknown) => (isRecord(b) ? b['key'] : null))
    expect(keys).toContain(DEPLOYMENT_BRAND.key)
    expect(keys).not.toContain(RIVAL.key)
    // A workspace id the caller cannot enter gets the resolver's 404, as the API's middleware answers, and no list.
    const unknown = 'ws_00000000000000000000000000'
    const putUnknown = { brands: [{ label: RIVAL.label, domains: [] }] }
    expect((await apiCall('admin', 'PUT', '/radar/brands', putUnknown, { workspace: unknown, expect: [404] })).status).toBe(404)
    expect((await apiCall('admin', 'GET', '/radar/brands', undefined, { workspace: unknown, expect: [404] })).status).toBe(404)
  })

  test('a CSS-selector scraper saved in acme names Rival Co. from acme\'s own list', async ({ page }, testInfo) => {
    test.skip(roleOf(testInfo) !== 'admin', 'saving a scraper is admin-only')
    // Into Acme Outfitters through the picker, as workspaces.spec.ts enters it, then its Scrapers page.
    await page.goto(site('/dashboard'), { waitUntil: 'domcontentloaded' })
    await page.getByRole('link', { name: /Acme Outfitters/ }).click()
    await page.waitForURL(/\/workspace\/acme\/dashboard$/)
    await page.goto(site('/workspace/acme/scrapers'), { waitUntil: 'domcontentloaded' })

    await sourceTile(await openSourceMenu(page), 'Scraper with CSS selectors').click()
    const editor = dialogNamed(page, SCRAPER_EDITOR)
    await expect(editor).toBeVisible()
    await editor.getByLabel('Scraper Name').fill(SAVED_IN_UI)
    await editor.getByLabel('Frequency').selectOption('0')
    await editor.getByLabel('Website URL').fill('https://rival.example/reviews')
    await editor.getByRole('checkbox', { name: TEXT.radarSource }).check()
    const brand = editor.getByLabel(TEXT.brand, { exact: true })
    // Acme's list alone: Rival Co., never the deployment's Globex.
    await expect(brand.locator('option', { hasText: RIVAL.label })).toHaveCount(1)
    await expect(brand.locator('option', { hasText: DEPLOYMENT_BRAND.label })).toHaveCount(0)
    await brand.selectOption({ label: RIVAL.label })
    await expect(brand).toHaveValue(RIVAL.key)

    const request = page.waitForRequest((req) => isApi(req, 'POST', /\/scrapers$/))
    const response = page.waitForResponse((res) => isApi(res, 'POST', /\/scrapers$/))
    await editor.getByRole('button', { name: TEXT.save, exact: true }).click()
    const sent = await request
    const answered = await response
    expect(sent.headers()['x-workspace-id']).toBe(workspace)
    const body: unknown = sent.postDataJSON()
    const scraper = isRecord(body) ? body['scraper'] : undefined
    expect(isRecord(scraper) ? [scraper['name'], scraper['radar_brand']] : null).toStrictEqual([SAVED_IN_UI, RIVAL.key])
    expect(answered.status()).toBe(200)
    await expect(editor).toBeHidden()
    await expect(page.getByText(SAVED_IN_UI, { exact: true }).first()).toBeVisible()
  })

  test('in acme another key is refused with the server\'s words; deployment-wide it is saved as before', async () => {
    const scraper = (id: string) => ({ mode: 'create', scraper: { id, name: id, base_url: 'https://rival.example/reviews', frequency_minutes: 0, radar_brand: DEPLOYMENT_BRAND.key } })
    const refused = await apiCall('admin', 'POST', '/scrapers', scraper(API_IDS.refused), { workspace })
    expect([refused.status, errorOf(refused.body)]).toStrictEqual([400, NOT_IN_WORKSPACE])
    expect(await scraperIdsNamed(API_IDS.refused)).toStrictEqual([])

    // An app connector and a CSV upload in acme: the same rule, nothing saved.
    const app = { mode: 'create', app: { app_name: 'Rival Co App', app_id: '555000123', radar_brand: DEPLOYMENT_BRAND.key } }
    const connector = await apiCall('admin', 'POST', '/integrations/app_reviews_ios/apps', app, { workspace })
    expect([connector.status, errorOf(connector.body)]).toStrictEqual([400, NOT_IN_WORKSPACE])
    const csv = { csv_text: 'text\nGreat service\n', radar_brand: DEPLOYMENT_BRAND.key }
    const upload = await apiCall('admin', 'POST', '/scrapers/manual/csv-upload', csv, { workspace })
    expect([upload.status, errorOf(upload.body)]).toStrictEqual([400, NOT_IN_WORKSPACE])

    // Deployment-wide (no header) nothing changed: the key's format only, so the scraper is saved.
    const deployment = await apiCall('admin', 'POST', '/scrapers', scraper(API_IDS.deployment))
    expect(deployment.status).toBe(200)
    expect(await scraperIdsNamed(API_IDS.deployment)).toStrictEqual([API_IDS.deployment])
  })

  test('in acme, removing a brand a saved scraper names is refused with the server\'s words; once no source names it, it goes', async ({ page }, testInfo) => {
    test.skip(roleOf(testInfo) !== 'admin', 'the Radar brand list is admin-only')
    const naming = { mode: 'create', scraper: { id: API_IDS.naming, name: API_IDS.naming, base_url: 'https://rival.example/reviews', frequency_minutes: 0, radar_brand: RIVAL.key } }
    // A create (mode required since 8.00.00): one a crashed earlier run left goes first (a delete of none is a 200).
    await apiCall('admin', 'DELETE', `/scrapers/${encodeURIComponent(API_IDS.naming)}`, undefined, { workspace })
    expect((await apiCall('admin', 'POST', '/scrapers', naming, { workspace })).status).toBe(200)
    // Only this test's scraper names Rival Co. (the UI test's, and any a crashed earlier run left, removed).
    const others = (await scraperIdsNamingBrand(RIVAL.key, workspace)).filter((id) => id !== API_IDS.naming)
    for (const id of others) await apiCall('admin', 'DELETE', `/scrapers/${encodeURIComponent(id)}`, undefined, { workspace })

    // Acme's Administration → Sources → Radar, "Brands tracked": remove Rival Co., confirm, Save brands.
    await page.goto(site('/dashboard'), { waitUntil: 'domcontentloaded' })
    await page.getByRole('link', { name: /Acme Outfitters/ }).click()
    await page.waitForURL(/\/workspace\/acme\/dashboard$/)
    const brandsPut = /\/radar\/brands$/
    const removeAndSave = async () => {
      await page.goto(site('/workspace/acme/admin/sources/radar'), { waitUntil: 'domcontentloaded' })
      const tracked = page.getByRole('region', { name: TEXT.brandsTracked })
      await tracked.getByRole('button', { name: `Remove ${RIVAL.label}` }).click()
      const confirm = dialogNamed(page, `Remove ${RIVAL.label} from Radar?`)
      // The workspace's own words: the save is refused while a source names the brand.
      await expect(confirm).toContainText('the save is refused and names them')
      await confirm.getByRole('button', { name: 'Remove', exact: true }).click()
      const request = page.waitForRequest((req) => isApi(req, 'PUT', brandsPut))
      const response = page.waitForResponse((res) => isApi(res, 'PUT', brandsPut))
      await page.getByRole('button', { name: TEXT.saveBrands, exact: true }).click()
      expect((await request).headers()['x-workspace-id']).toBe(workspace)
      return { tracked, status: (await response).status() }
    }

    const refused = await expectRefusal(page, { method: 'PUT', path: brandsPut }, [409], removeAndSave)
    expect(refused.status).toBe(409)
    // The person reads why and what to do: the server's sentence, naming the scraper.
    const alert = page.getByRole('alert').filter({ hasText: TEXT.brandsNotSaved })
    await expect(alert).toContainText(`does not hold (${RIVAL.key}): `)
    await expect(alert).toContainText(`${API_IDS.naming} (webscraper)`)
    await expect(alert).toContainText('Remove the Radar brand from each of them first')
    // Acme's list still holds Rival Co. once the page is read again.
    await page.reload({ waitUntil: 'domcontentloaded' })
    await expect(refused.tracked.getByText(RIVAL.label, { exact: true })).toBeVisible()

    await apiCall('admin', 'DELETE', `/scrapers/${encodeURIComponent(API_IDS.naming)}`, undefined, { workspace })
    const removed = await removeAndSave()
    expect(removed.status).toBe(200)
    await expect(removed.tracked.getByText(TEXT.noBrands)).toBeVisible()
  })
})
