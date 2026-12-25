/**
 * 7.488.00, a workspace's own Radar Exa key (lambda/shared/radar_exa_routes.py; docs/radar.md "Exa"): inside a
 * workspace its admins store and remove that workspace's key in Administration → Sources → Radar, the card says the
 * key is the workspace's own, and the deployment's key is another one, never changed from inside.
 *
 * 1. In acme's Administration → Sources → Radar the Exa card says "Not configured" and that the key is the
 *    workspace's own. Save key sends one `PUT /radar/settings/exa-key` with acme's `X-Workspace-Id`, answered 200; the
 *    box is cleared and the card says "Configured". Acme's `GET /radar` says `exa_configured: true`; deployment-wide it
 *    stays false.
 * 2. Remove key, confirmed, sends acme's `DELETE`, and the card says "Not configured" again.
 * 3. Deployment-wide (the mock's workspaces off for it) the card says nothing of a workspace.
 *
 * MOCK ONLY: it needs the mock's fictional workspaces (`PUT /__mock/workspaces`, on for the spec and off again
 * afterwards); mock-radar.js keeps each scope's key by its header. It removes acme's key afterwards.
 *
 *   E2E_MOCK=1 E2E_SITE=http://127.0.0.1:<VP> E2E_API=http://127.0.0.1:<MP> E2E_OUT=/tmp/e2e-mock \
 *     npx playwright test -c playwright.config.ts --project=admin --reporter=line tests/radar-workspace-exa.spec.ts
 */
import { expect } from '@playwright/test'
import type { Page } from '@playwright/test'
import { test } from '../lib/test'
import { apiCall } from '../lib/api'
import { MOCK } from '../lib/env'
import { dialogNamed } from '../lib/dialogs'
import { isApi, roleOf, site } from '../lib/fixtures'
import { isRecord } from '../lib/guards'

/** radar.json exa.* (English), word for word. */
const TEXT = {
  title: 'Exa (second search index)', configured: 'Configured', notConfigured: 'Not configured',
  keyLabel: 'Exa API key', save: 'Save key', remove: 'Remove key', removeTitle: 'Remove the Exa key?',
  scope: "This key is this workspace's own: only its Radar scans use it, and Remove removes it here only.",
} as const
/** A made-up key in the route's shape (8-200 of A-Za-z0-9_-). */
const KEY = 'e2e_workspace_exa_key_0001'
const EXA_KEY_PATH = /\/radar\/settings\/exa-key$/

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

/** `settings.exa_configured` of `GET /radar`, in `workspace`'s scope when given. */
async function exaConfigured(workspace?: string): Promise<unknown> {
  const { status, body } = await apiCall('admin', 'GET', '/radar', undefined, workspace === undefined ? undefined : { workspace })
  expect(status).toBe(200)
  const settings = isRecord(body) ? body['settings'] : undefined
  return isRecord(settings) ? settings['exa_configured'] : undefined
}

/** Into Acme Outfitters through the picker, then its Administration → Sources → Radar; the Exa card. */
async function acmeExaCard(page: Page) {
  await page.goto(site('/dashboard'), { waitUntil: 'domcontentloaded' })
  await page.getByRole('link', { name: /Acme Outfitters/ }).click()
  await page.waitForURL(/\/workspace\/acme\/dashboard$/)
  await page.goto(site('/workspace/acme/admin/sources/radar'), { waitUntil: 'domcontentloaded' })
  return page.getByRole('region', { name: TEXT.title })
}

test.describe("A workspace's own Radar Exa key", () => {
  test.skip(!MOCK, "needs the mock's fictional workspaces: dev mock only")
  test.describe.configure({ mode: 'serial' })

  let workspace = ''

  test.beforeAll(async () => {
    expect((await apiCall('admin', 'PUT', '/__mock/workspaces', { enabled: true })).status).toBe(200)
    workspace = await acmeId()
    // A key a crashed earlier run left in acme is removed first.
    expect((await apiCall('admin', 'DELETE', '/radar/settings/exa-key', undefined, { workspace })).status).toBe(200)
  })

  test.afterAll(async () => {
    if (workspace !== '') await apiCall('admin', 'DELETE', '/radar/settings/exa-key', undefined, { workspace })
    await apiCall('admin', 'PUT', '/__mock/workspaces', { enabled: false })
  })

  test("acme's admin saves acme's own key, and the deployment's is untouched", async ({ page }, testInfo) => {
    test.skip(roleOf(testInfo) !== 'admin', 'the Exa key is admin-only')
    const deploymentBefore = await exaConfigured()
    const card = await acmeExaCard(page)
    await expect(card.getByText(TEXT.notConfigured, { exact: true })).toBeVisible()
    await expect(card.getByText(TEXT.scope, { exact: true })).toBeVisible()

    const box = card.getByLabel(TEXT.keyLabel)
    await box.fill(KEY)
    const request = page.waitForRequest((req) => isApi(req, 'PUT', EXA_KEY_PATH))
    const response = page.waitForResponse((res) => isApi(res, 'PUT', EXA_KEY_PATH))
    await card.getByRole('button', { name: TEXT.save, exact: true }).click()
    expect((await request).headers()['x-workspace-id']).toBe(workspace)
    expect((await response).status()).toBe(200)
    await expect(card.getByText(TEXT.configured, { exact: true })).toBeVisible()
    await expect(box).toHaveValue('')

    expect(await exaConfigured(workspace)).toBe(true)
    expect(await exaConfigured()).toBe(deploymentBefore)
  })

  test("acme's admin removes it, confirmed, and acme has no key again", async ({ page }, testInfo) => {
    test.skip(roleOf(testInfo) !== 'admin', 'the Exa key is admin-only')
    // Its own key first, so it runs alone (the gate judges each test by itself), not only after the save above.
    expect((await apiCall('admin', 'PUT', '/radar/settings/exa-key', { api_key: KEY }, { workspace })).status).toBe(200)
    const card = await acmeExaCard(page)
    await expect(card.getByText(TEXT.configured, { exact: true })).toBeVisible()
    await card.getByRole('button', { name: TEXT.remove, exact: true }).click()
    const confirm = dialogNamed(page, TEXT.removeTitle)
    const request = page.waitForRequest((req) => isApi(req, 'DELETE', EXA_KEY_PATH))
    await confirm.getByRole('button', { name: TEXT.remove, exact: true }).click()
    expect((await request).headers()['x-workspace-id']).toBe(workspace)
    await expect(card.getByText(TEXT.notConfigured, { exact: true })).toBeVisible()
    expect(await exaConfigured(workspace)).toBe(false)
  })

  test('deployment-wide the card says nothing of a workspace', async ({ page }, testInfo) => {
    test.skip(roleOf(testInfo) !== 'admin', 'the Exa key is admin-only')
    // With the mock's workspaces on, a deployment-wide page asks which workspace to open: off for this check.
    expect((await apiCall('admin', 'PUT', '/__mock/workspaces', { enabled: false })).status).toBe(200)
    try {
      await page.goto(site('/admin/sources/radar'), { waitUntil: 'domcontentloaded' })
      const card = page.getByRole('region', { name: TEXT.title })
      await expect(card.getByLabel(TEXT.keyLabel)).toBeVisible()
      await expect(card.getByText(TEXT.scope, { exact: true })).toHaveCount(0)
    } finally {
      expect((await apiCall('admin', 'PUT', '/__mock/workspaces', { enabled: true })).status).toBe(200)
    }
  })
})
