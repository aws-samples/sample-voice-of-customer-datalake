/**
 * Members → Category access (7.458.00, the owner's (i)), against the dev mock's workspaces (mock-workspaces.js: the
 * caller is an admin of Acme Outfitters, whose members include Vic Viewer, viewer@example.com):
 *
 * 1. On `/workspace/acme/members`, Vic's row offers Category access. The dialog says the access applies in Acme
 *    only; limiting Vic to one category and saving says so on the page, and the request named Acme in
 *    `X-Workspace-Id` and Vic by sub.
 * 2. Opening the dialog again reads the saved row back (only the one category ticked), while the deployment's row
 *    for Vic (Administration's, no header) still reads every category: the two rows are separate.
 *
 * MOCK ONLY: it needs the mock's fictional workspaces. It turns them on through the dev switch
 * (`PUT /__mock/workspaces`) and off again afterwards, so the other mock specs keep the app without workspaces.
 *
 *   E2E_MOCK=1 E2E_SITE=http://127.0.0.1:<VP> E2E_API=http://127.0.0.1:<MP> E2E_OUT=/tmp/e2e-mock \
 *     npx playwright test -c playwright.config.ts --reporter=line tests/workspace-category-access.spec.ts
 */
import { expect, type Page, type Request } from '@playwright/test'
import { test } from '../lib/test'
import { apiCall } from '../lib/api'
import { MOCK } from '../lib/env'
import { assertStep, roleOf, site } from '../lib/fixtures'
import { isRecord } from '../lib/guards'

/** The English strings the spec reads (common.json workspaces.members.*, components.json userAdmin.categoryAccess.*). */
const TEXT = {
  open: 'Category access for Vic Viewer',
  note: 'This access applies in Acme Outfitters only. What this person sees on the deployment and in other workspaces is set there.',
  selected: 'Only selected categories',
  save: 'Save Changes',
  saved: 'Category access saved for Vic Viewer.',
  dialog: 'Category access',
} as const

const VIC_ACCESS = '/users/sub-viewer-demo/category-access'

/** Acme's id, read from `GET /me/workspaces` (so the spec never copies one). */
async function acmeId(): Promise<string> {
  const { status, body } = await apiCall('admin', 'GET', '/me/workspaces')
  expect(status).toBe(200)
  const rows = isRecord(body) && Array.isArray(body['workspaces']) ? body['workspaces'] : []
  const acme = rows.find((row: unknown) => isRecord(row) && row['slug'] === 'acme')
  return isRecord(acme) && typeof acme['id'] === 'string' ? acme['id'] : ''
}

/** Opens Vic's Category access dialog on Acme's Members page. */
async function openVic(page: Page) {
  await page.goto(site('/workspace/acme/members'), { waitUntil: 'domcontentloaded' })
  await page.getByRole('button', { name: TEXT.open }).click()
  const dialog = page.getByRole('dialog', { name: TEXT.dialog })
  await expect(dialog.getByText(TEXT.note)).toBeVisible()
  return dialog
}

test.describe('Members → Category access', () => {
  test.skip(!MOCK, "needs the mock's fictional workspaces: dev mock only")
  test.describe.configure({ mode: 'serial' })

  test.beforeEach(({}, testInfo) => {
    test.skip(roleOf(testInfo) !== 'admin', "a workspace admin's flow: one role is enough")
  })

  test.beforeAll(async () => {
    expect((await apiCall('admin', 'PUT', '/__mock/workspaces', { enabled: true })).status).toBe(200)
  })

  test.afterAll(async () => {
    await apiCall('admin', 'PUT', '/__mock/workspaces', { enabled: false })
  })

  test("a workspace admin limits a member to one category in the workspace", async ({ page }, testInfo) => {
    const acme = await acmeId()
    await assertStep(page, roleOf(testInfo), 'workspace-category-access-01-save', async () => {
      const dialog = await openVic(page)
      await dialog.getByRole('radio', { name: TEXT.selected }).check()
      await dialog.getByRole('list').getByRole('checkbox').first().check()
      const put = page.waitForRequest((request: Request) => request.method() === 'PUT' && new URL(request.url()).pathname === VIC_ACCESS)
      await dialog.getByRole('button', { name: TEXT.save }).click()
      expect((await put).headers()['x-workspace-id']).toBe(acme)
      await expect(page.getByRole('status').filter({ hasText: TEXT.saved })).toBeVisible()
      await expect(page.getByRole('dialog', { name: TEXT.dialog })).toHaveCount(0)
    })
  })

  test("the workspace's row reads back, and the deployment's row is untouched", async ({ page }, testInfo) => {
    // Its own row first, so it runs alone (voc-eval's 13:21): Vic limited to acme's first category, through the API in
    // acme, as the dialog saves it.
    const acme = await acmeId()
    const config = await apiCall('admin', 'GET', '/settings/categories', undefined, { workspace: acme })
    const categories = isRecord(config.body) && Array.isArray(config.body['categories']) ? config.body['categories'] : []
    const first: unknown = categories[0]
    const name = isRecord(first) && typeof first['name'] === 'string' ? first['name'] : ''
    expect(name).not.toBe('')
    const saved = await apiCall('admin', 'PUT', VIC_ACCESS, { categories: [name], sources: null }, { workspace: acme })
    expect(saved.status).toBe(200)
    await assertStep(page, roleOf(testInfo), 'workspace-category-access-02-read-back', async () => {
      const dialog = await openVic(page)
      await expect(dialog.getByRole('radio', { name: TEXT.selected })).toBeChecked()
      await expect(dialog.getByRole('list').getByRole('checkbox').first()).toBeChecked()
    })
    const { status, body } = await apiCall('admin', 'GET', '/users/viewer-demo/category-access')
    expect(status).toBe(200)
    expect(isRecord(body) && body['all']).toBe(true)
  })
})
