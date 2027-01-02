/**
 * The retention windows' platform home (7.133.00, docs/multi-workspace.md "The retention windows' platform home"),
 * against the dev mock (mock-dimensions.js: the platform's row as the upgrade step leaves it, support_tickets' 365
 * days with no basis, set before 6.00.00):
 *
 * 1. Administration → Privacy & access → Source policies shows support_tickets' window from the platform row (its
 *    days, and the "no legal basis" warning), though no profile holds one.
 * 2. Setting a window on Sales CSV (400 days, with its basis) and giving support_tickets its basis saves the windows
 *    through `PUT /settings/retention-windows`, before `PUT /settings/sources`, whose profiles carry none; the
 *    platform's row then holds both windows, no profile holds one, and a reload shows Sales CSV's 400 days.
 * 3. `PUT /settings/sources` refuses a profile that sets a window (400, naming the windows' route).
 * 4. The windows' route refuses a request that names a workspace (400): a workspace's profile holds no window.
 *
 * MOCK ONLY: on a deployment step 2 would change a real retention window, which deletes customer data on its next
 * daily run. The mock keeps its state for its process: the spec removes Sales CSV's window again at its end;
 * support_tickets keeps the basis step 2 gave it.
 *
 *   E2E_MOCK=1 E2E_SITE=http://127.0.0.1:<VP> E2E_API=http://127.0.0.1:<MP> E2E_OUT=/tmp/e2e-mock \
 *     npx playwright test -c playwright.config.ts --reporter=line tests/retention-windows.spec.ts
 */
import { expect, type Page } from '@playwright/test'
import { test } from '../lib/test'
import { apiCall } from '../lib/api'
import { MOCK } from '../lib/env'
import { assertStep, isApi, roleOf, settle, site } from '../lib/fixtures'
import { isRecord } from '../lib/guards'

const POLICIES = '/admin/access/policies'
const SALES_BASIS = 'Sales partner contract, 13 months'
const SUPPORT_BASIS = 'Support terms, ticket retention'

/** A source's profile card on the Sources page (its `aria-label` is the source's label). */
const card = (page: Page, label: string) => page.getByRole('region', { name: label, exact: true })

/** The `windows` (or `sources`) list of an API answer. */
function listIn(body: unknown, field: string): Record<string, unknown>[] {
  const list = isRecord(body) ? body[field] : undefined
  return Array.isArray(list) ? list.filter(isRecord) : []
}

async function openPolicies(page: Page): Promise<void> {
  await page.goto(site(POLICIES), { waitUntil: 'domcontentloaded' })
  await settle(page, 600)
  await expect(page.getByRole('heading', { name: 'Source policies', level: 2 }).first()).toBeVisible()
}

test.describe('retention windows: the platform row', () => {
  test.skip(!MOCK, 'changes a retention window, which deletes customer data on a deployment: dev mock only')
  test.describe.configure({ mode: 'serial' })

  test.afterAll(async () => {
    await apiCall('admin', 'PUT', '/settings/retention-windows', {
      windows: [{ id: 'support_tickets', retention_days: 365, retention_legal_basis: SUPPORT_BASIS }],
    })
  })

  test("the Sources page shows a source's window from the platform row", async ({ page }, testInfo) => {
    const role = roleOf(testInfo)
    test.skip(role !== 'admin', 'Administration is the admin\'s')
    await assertStep(page, role, 'retention-windows-01-shown', async () => {
      const profiles = listIn((await apiCall(role, 'GET', '/settings/sources')).body, 'sources')
      expect(profiles.find((p) => p.id === 'support_tickets')?.retention_days ?? null, 'no profile holds a window').toBeNull()
      await openPolicies(page)
      const support = card(page, 'Support tickets')
      await expect(support.getByLabel('Keep reviews forever')).not.toBeChecked()
      await expect(support.getByLabel('Delete reviews older than (days)')).toHaveValue('365')
      await expect(support.getByRole('alert')).toContainText('No legal basis is recorded for this retention period')
    })
  })

  test('saving a window writes the platform row first, then profiles without windows', async ({ page }, testInfo) => {
    const role = roleOf(testInfo)
    test.skip(role !== 'admin', 'Administration is the admin\'s')
    await assertStep(page, role, 'retention-windows-02-save', async () => {
      await openPolicies(page)
      const sales = card(page, 'Sales CSV')
      await sales.getByLabel('Keep reviews forever').uncheck()
      await sales.getByLabel('Delete reviews older than (days)').fill('400')
      await sales.getByLabel('Legal basis').fill(SALES_BASIS)
      await card(page, 'Support tickets').getByLabel('Legal basis').fill(SUPPORT_BASIS)
      const order: string[] = []
      page.on('request', (request) => {
        if (isApi(request, 'PUT', /^\/settings\/(retention-windows|sources)$/)) order.push(new URL(request.url()).pathname)
      })
      const sourcesSaved = page.waitForResponse((response) => isApi(response, 'PUT', /^\/settings\/sources$/))
      await page.getByRole('button', { name: 'Save', exact: true }).click()
      const sourcesResponse = await sourcesSaved
      expect(sourcesResponse.status()).toBe(200)
      expect(order, 'the windows first, then the profiles').toEqual(['/settings/retention-windows', '/settings/sources'])
      const sent = listIn(sourcesResponse.request().postDataJSON(), 'sources')
      expect(sent.filter((p) => (p.retention_days ?? null) !== null || (p.retention_legal_basis ?? null) !== null),
        'the profiles sent carry no window').toEqual([])

      const windows = listIn((await apiCall(role, 'GET', '/settings/retention-windows')).body, 'windows')
      expect(windows).toEqual([
        { id: 'sales_csv', retention_days: 400, retention_legal_basis: SALES_BASIS },
        { id: 'support_tickets', retention_days: 365, retention_legal_basis: SUPPORT_BASIS },
      ])
      const profiles = listIn((await apiCall(role, 'GET', '/settings/sources')).body, 'sources')
      expect(profiles.filter((p) => (p.retention_days ?? null) !== null), 'no profile holds a window').toEqual([])

      await openPolicies(page)
      await expect(card(page, 'Sales CSV').getByLabel('Delete reviews older than (days)')).toHaveValue('400')
    })
  })

  test('a source profile that sets a window is refused', async ({ page }, testInfo) => {
    const role = roleOf(testInfo)
    test.skip(role !== 'admin', 'Administration is the admin\'s')
    await assertStep(page, role, 'retention-windows-03-profile-refused', async () => {
      const profiles = listIn((await apiCall(role, 'GET', '/settings/sources')).body, 'sources')
      const withWindow = profiles.map((p) => (p.id === 'sales_csv' ? { ...p, retention_days: 90, retention_legal_basis: SALES_BASIS } : p))
      const refused = await apiCall(role, 'PUT', '/settings/sources', { sources: withWindow }, { expect: [400] })
      expect(refused.status).toBe(400)
      expect(JSON.stringify(refused.body)).toContain('PUT /settings/retention-windows')
    })
  })

  test('the windows route refuses a request that names a workspace', async ({ page }, testInfo) => {
    const role = roleOf(testInfo)
    test.skip(role !== 'admin', 'Administration is the admin\'s')
    await assertStep(page, role, 'retention-windows-04-workspace-refused', async () => {
      const refused = await apiCall(role, 'GET', '/settings/retention-windows', undefined,
        { workspace: 'ws_01HZZZZZZZZZZZZZZZZZZZZZZZ', expect: [400] })
      expect(refused.status).toBe(400)
    })
  })

  test('removing the window leaves the platform row without it', async ({ page }, testInfo) => {
    const role = roleOf(testInfo)
    test.skip(role !== 'admin', 'Administration is the admin\'s')
    await assertStep(page, role, 'retention-windows-05-removed', async () => {
      await openPolicies(page)
      await card(page, 'Sales CSV').getByLabel('Keep reviews forever').check()
      const saved = page.waitForResponse((response) => isApi(response, 'PUT', /^\/settings\/sources$/))
      await page.getByRole('button', { name: 'Save', exact: true }).click()
      expect((await saved).status()).toBe(200)
      const windows = listIn((await apiCall(role, 'GET', '/settings/retention-windows')).body, 'windows')
      expect(windows.map((w) => w.id)).toEqual(['support_tickets'])
    })
  })
})
