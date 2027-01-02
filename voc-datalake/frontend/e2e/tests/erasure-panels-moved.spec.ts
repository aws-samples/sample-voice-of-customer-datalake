/**
 * 7.606.00 — Administration's erasure panels once the deployment has moved into default ((e4)'s follow-up; TENETS D5;
 * components/SourcesManager/erasureScope.ts), against the dev mock (`PUT /__mock/workspaces {moved: true, withDefault:
 * true}`: acme, juniper and default, the caller default's admin; mock-dimensions.js answers as the server does once moved:
 * the deployment takes an erasure by email only, 409 `moved_into_default` for any other, and default takes a whole
 * source):
 *
 * 1. From default's Source policies, "Delete all data from a source" says it erases in the default workspace, lists
 *    default's sources, and sends the erasure naming default (`X-Workspace-Id` default's id, never none): 202, and its
 *    progress shows.
 * 2. From acme's "Erase one person's feedback", an erasure by email goes as the deployment's (no `X-Workspace-Id`):
 *    202, its row in the list of the deployment-wide erasures by email; one by author still names acme.
 * 3. From acme's Source policies (7.615.00, the owner's "yes only in the workspace not in default"), a whole source
 *    is acme's own: the panel says it erases from Acme Outfitters only, and sends it naming acme: 202. Last: its live
 *    job holds acme's one-live-erasure lock, which step 2's erasure by author in acme would meet.
 *
 * Each step is red on a break of its rule: a whole source sent as the deployment's is the mock's 409; one sent from
 * acme naming default carries default's id; an email sent naming acme carries acme's id.
 *
 * MOCK ONLY: on a deployment the erasure deletes data for good.
 *
 *   E2E_MOCK=1 E2E_SITE=http://127.0.0.1:<VP> E2E_API=http://127.0.0.1:<MP> E2E_OUT=/tmp/e2e-mock \
 *     npx playwright test -c playwright.config.ts --project=admin --reporter=line tests/erasure-panels-moved.spec.ts
 */
import { createHash } from 'node:crypto'
import { expect, type Page, type Request } from '@playwright/test'
import { test } from '../lib/test'
import { apiCall } from '../lib/api'
import { MOCK } from '../lib/env'
import { assertStep, isApi, roleOf, settle, site } from '../lib/fixtures'
import { dialogNamed } from '../lib/dialogs'
import { isRecord } from '../lib/guards'

const POLICIES = '/workspace/acme/admin/access/policies'
/** Default's Source policies, where its whole-source erasure is started (7.615.00: from acme, acme's own). */
const DEFAULT_POLICIES = '/workspace/default/admin/access/policies'
/** The mock's workspaces (mock-workspaces.js ACME_ID, DEFAULT_ID). */
const ACME_ID = 'ws_01JCACME0000000000000000A1'
const DEFAULT_ID = 'ws_01JCDEFA0000000000000000D1'
/** A source of the mock's profiles (mock-dimensions.js); its erasure deletes nothing of the mock's feedback. */
const SOURCE = 'sales_csv'
const BASIS = 'Erasure request under Art. 17 (e2e)'
const PERSON = 'morgan.moved@example.com'

/** The `X-Workspace-Id` a request carried, or `(none)`. */
const workspaceOf = (request: Request): string => request.headers()['x-workspace-id'] ?? '(none)'

/** The next `POST /settings/erasure`: its status and the workspace it named. */
async function nextErasure(page: Page, start: () => Promise<void>): Promise<[number, string]> {
  const sent = page.waitForResponse((r) => isApi(r, 'POST', /\/settings\/erasure$/))
  await start()
  const response = await sent
  return [response.status(), workspaceOf(response.request())]
}

async function openPolicies(page: Page, path: string = POLICIES): Promise<void> {
  await page.goto(site(path), { waitUntil: 'domcontentloaded' })
  await settle(page, 600)
}

/** In the whole-source panel: pick SOURCE, confirm with BASIS; the next POST's status and workspace. */
async function eraseWholeSource(page: Page): Promise<[number, string]> {
  const region = page.getByRole('region', { name: 'Delete all data from a source' })
  await region.getByLabel('Source').selectOption(SOURCE)
  await region.getByRole('button', { name: 'Delete all data from this source' }).click()
  const dialog = dialogNamed(page, `Delete all data from ${SOURCE}?`)
  await expect(dialog).toBeVisible()
  await dialog.getByLabel(`Type ${SOURCE} to confirm`).fill(SOURCE)
  await dialog.getByLabel('Legal basis').fill(BASIS)
  return nextErasure(page, () => dialog.getByRole('button', { name: 'Delete all data' }).click())
}

test.describe('the erasure panels once moved into default', () => {
  test.skip(!MOCK, 'starts erasure jobs, which delete data on a deployment: dev mock only')
  test.describe.configure({ mode: 'serial' })

  test.beforeAll(async () => {
    expect((await apiCall('admin', 'PUT', '/__mock/workspaces', { enabled: true, moved: true, withDefault: true })).status).toBe(200)
    const { body } = await apiCall('admin', 'GET', '/me/workspaces')
    const slugs = isRecord(body) && Array.isArray(body['workspaces'])
      ? body['workspaces'].map((row: unknown) => (isRecord(row) ? row['slug'] : null)) : []
    expect(isRecord(body) ? [body['deployment_moved'], slugs.includes('default')] : []).toStrictEqual([true, true])
  })

  test.afterAll(async () => {
    await apiCall('admin', 'PUT', '/__mock/workspaces', { enabled: false })
  })

  test("a whole source is erased in default, from default", async ({ page }, testInfo) => {
    const role = roleOf(testInfo)
    test.skip(role !== 'admin', "Administration's Source policies are a platform administrator's")
    await assertStep(page, role, 'erasure-panels-moved-01-whole-source', async () => {
      await openPolicies(page, DEFAULT_POLICIES)
      const region = page.getByRole('region', { name: 'Delete all data from a source' })
      await expect(region.getByText(/this erases the source from the default workspace/)).toBeVisible()
      expect(await eraseWholeSource(page), 'POST /settings/erasure: status, X-Workspace-Id')
        .toStrictEqual([202, DEFAULT_ID])
      await expect(region.getByRole('status').filter({ hasText: SOURCE })).toBeVisible()
    })
  })

  test("an email is the deployment's, an author acme's", async ({ page }, testInfo) => {
    const role = roleOf(testInfo)
    test.skip(role !== 'admin', "Administration's Source policies are a platform administrator's")
    await assertStep(page, role, 'erasure-panels-moved-02-person', async () => {
      await openPolicies(page)
      const region = page.getByRole('region', { name: "Erase one person's feedback" })
      /** Fill an erasure by `field` of `value` and confirm it: what was sent. */
      const erase = async (field: string, value: string) => {
        await region.getByLabel('Match on').selectOption(field)
        await region.getByLabel('Value').fill(value)
        await region.getByLabel('Legal basis').fill(BASIS)
        await region.getByRole('button', { name: 'Erase' }).click()
        const dialog = dialogNamed(page, "Erase this person's feedback?")
        await expect(dialog).toBeVisible()
        return nextErasure(page, () => dialog.getByRole('button', { name: 'Erase' }).click())
      }
      await region.getByLabel('Match on').selectOption('email')
      await expect(region.getByText(/also deletes this person's reviews in every workspace/)).toBeVisible()
      expect(await erase('email', PERSON), 'by email: status, X-Workspace-Id').toStrictEqual([202, '(none)'])
      const prefix = createHash('sha256').update(PERSON).digest('hex').slice(0, 12)
      const deploymentList = region.locator('div').filter({
        has: page.getByRole('heading', { name: /Deployment-wide erasures by email/ }),
      }).last()
      await expect(deploymentList.getByRole('listitem').filter({ hasText: prefix }).first()).toBeVisible()
      expect(await erase('author', 'Morgan M.'), 'by author: status, X-Workspace-Id').toStrictEqual([202, ACME_ID])
    })
  })

  test("a whole source in acme is acme's own (7.615.00)", async ({ page }, testInfo) => {
    const role = roleOf(testInfo)
    test.skip(role !== 'admin', "Administration's Source policies are a platform administrator's")
    await assertStep(page, role, 'erasure-panels-moved-03-workspace-source', async () => {
      await openPolicies(page)
      const region = page.getByRole('region', { name: 'Delete all data from a source' })
      await expect(region.getByText('This erases the source from Acme Outfitters only', { exact: false })).toBeVisible()
      expect(await eraseWholeSource(page), 'POST /settings/erasure: status, X-Workspace-Id')
        .toStrictEqual([202, ACME_ID])
    })
  })
})
