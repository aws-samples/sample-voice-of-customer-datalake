/**
 * 7.232.00: an app connector's name its reviews could never be imported under (lambda/api/integrations_handler.py
 * _check_app_review_name, and the shared app_source_platform): on /scrapers, New source → iPhone app (App Store) →
 * Add App, the name "Example #1" is refused by the save (400): the form says why above its button, in the server's
 * own words, stays open, and nothing is saved. The same app under a plain name then saves: the form closes, the list
 * shows it, and the save answers the source its reviews will be stored under (`<name>_iOS`).
 *
 * Under the dev mock (`E2E_MOCK=1`; mock-app-names.js copies the API's rule, scripts/mock-app-names.test.mjs pins it).
 * MOCK ONLY: the plain save creates a connector that imports reviews on its schedule, which a production run must not
 * leave on a live deployment. It deletes what it saved, before and after (a failed run too); it runs once, as the admin.
 *
 * Mock run (from voc-datalake/frontend/e2e, mock + vite on your own ports):
 *   E2E_MOCK=1 E2E_SITE=http://127.0.0.1:<VP> E2E_API=http://127.0.0.1:<MP> E2E_OUT=/tmp/e2e-mock \
 *     npx playwright test -c playwright.config.ts --project=admin --reporter=line tests/connector-app-names.spec.ts
 */
import { expect, type Locator, type Page } from '@playwright/test'
import { test } from '../lib/test'
import { MOCK } from '../lib/env'
import { apiCall } from '../lib/api'
import { dialogNamed } from '../lib/dialogs'
import { expectRefusal } from '../lib/expectedRefusal'
import { assertStep, isApi, roleOf, settle, site } from '../lib/fixtures'
import { openSourceMenu, sourceTile } from '../lib/sources'

const SOURCE = 'app_reviews_ios'
const APPS_PATH = /\/integrations\/app_reviews_ios\/apps$/
const REFUSED_NAME = 'Example #1'
const PLAIN_NAME = 'Example One'
const APP_STORE_ID = '555000999'
const REFUSAL = 'Reviews cannot be imported under that app_name: use visible text with no "#", at most 252 characters once normalised.'

interface StoredApp { readonly id?: string; readonly app_name?: string }

async function storedApps(): Promise<readonly StoredApp[]> {
  const { body } = await apiCall('admin', 'GET', `/integrations/${SOURCE}/apps`)
  const apps = (body as { apps?: unknown }).apps
  return Array.isArray(apps) ? (apps as StoredApp[]) : []
}

/** The open add form: the block its "Add New App" heading opens (AppEditorForm.tsx). */
const addForm = (dialog: Locator): Locator => dialog.getByRole('heading', { name: 'Add New App', exact: true }).locator('..')

/** Deletes every app the spec may have saved under `name` (a failed or retried run leaves none behind). */
async function removeApps(name: string): Promise<void> {
  const ids = (await storedApps()).filter((stored) => stored.app_name === name).map((stored) => stored.id)
  for (const id of ids.filter((value): value is string => typeof value === 'string')) {
    await apiCall('admin', 'DELETE', `/integrations/${SOURCE}/apps/${encodeURIComponent(id)}`)
  }
}

async function openAddApp(page: Page): Promise<Locator> {
  await page.goto(site('/scrapers'), { waitUntil: 'domcontentloaded' })
  await settle(page, 500)
  const menu = await openSourceMenu(page)
  await sourceTile(menu, 'iPhone app (App Store)').click()
  const dialog = dialogNamed(page, 'iOS App Reviews')
  await expect(dialog).toBeVisible()
  await dialog.getByRole('button', { name: 'Add App', exact: true }).click()
  const form = addForm(dialog)
  await expect(form).toBeVisible()
  return form
}

/** Clicks the form's Add App and waits for the save's response; its status and body. */
async function save(page: Page, form: Locator): Promise<{ status: number; body: unknown }> {
  const answered = page.waitForResponse((r) => isApi(r, 'POST', APPS_PATH))
  await form.getByRole('button', { name: 'Add App', exact: true }).click()
  const response = await answered
  return { status: response.status(), body: await response.json() as unknown }
}

test.describe('an app connector name its reviews could not be imported under', () => {
  test('mock: "Example #1" is refused above Add App and nothing is saved; a plain name saves', async ({ page }, testInfo) => {
    test.skip(!MOCK, 'mock only: the plain save creates a connector that imports reviews on its schedule')
    test.skip(roleOf(testInfo) !== 'admin', 'an admin adds app connectors (once: the save changes the mock for the run)')
    await removeApps(PLAIN_NAME)
    try {
      await assertStep(page, 'admin', 'connector-app-names', async () => {
        const before = await storedApps()
        const form = await openAddApp(page)
        await form.getByRole('textbox', { name: 'App Name', exact: true }).fill(REFUSED_NAME)
        await form.getByRole('textbox', { name: 'App Store ID', exact: true }).fill(APP_STORE_ID)

        // The save is MEANT to be refused: declared, so the log sweep counts the 400 as expected.
        const refused = await expectRefusal(page, { method: 'POST', path: APPS_PATH }, [400], () => save(page, form))
        expect(refused.status, 'the save of "Example #1"').toBe(400)
        await expect(form.getByRole('alert')).toHaveText(REFUSAL)
        await expect(form.getByRole('textbox', { name: 'App Name', exact: true }), 'the form stays open with what was typed').toHaveValue(REFUSED_NAME)
        expect(await storedApps(), 'nothing was saved').toStrictEqual(before)

        await form.getByRole('textbox', { name: 'App Name', exact: true }).fill(PLAIN_NAME)
        const saved = await save(page, form)
        expect(saved.status, 'the save of a plain name').toBe(200)
        expect(saved.body, 'the source its reviews are stored under').toMatchObject({ source_platform: `${PLAIN_NAME}_iOS` })
        await expect(form).toHaveCount(0)
        const dialog = dialogNamed(page, 'iOS App Reviews')
        await expect(dialog.getByText(PLAIN_NAME, { exact: true })).toBeVisible()
        await expect(dialog.getByText(REFUSAL)).toHaveCount(0)

        const added = (await storedApps()).filter((app) => app.app_name === PLAIN_NAME)
        expect(added, 'one app saved under the plain name').toHaveLength(1)
      })
    } finally {
      await removeApps(PLAIN_NAME)
    }
  })
})
