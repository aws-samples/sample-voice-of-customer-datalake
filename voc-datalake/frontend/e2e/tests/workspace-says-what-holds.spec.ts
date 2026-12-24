/**
 * 7.614.00's bug flow (the Mac VoC's b- pass at 7.613.00): what a workspace's pages say is what the server holds.
 *
 * 1. `@switched` (the mock run's second pass: VITE_PROJECTS_PER_WORKSPACE=true, and the mock's projects' switch on,
 *    `PUT /__mock/workspaces {"enabled": true, "resolve": true}`): in Acme Outfitters, a workspace other than default,
 *    the shared-data note on Company says people, agents, company settings and the home brief are the deployment's,
 *    and names no projects (`GET /me/workspaces/current` answers `projects_shared: false`, its projects its own:
 *    workspaces_handler.py projects_shared; workspace/DeploymentDataNotice.tsx); Projects carries no such note at all
 *    (counted once the page has that answer). Before 7.614.00 both named projects (bug 2).
 * 2. The workspace delete dialog's last word says when nobody can open the workspace (within the API's membership
 *    window, 30 s), never that it is gone "now": a workspace the spec creates for it (acme-kiosk), deleted from
 *    Workspace settings (bug 3; its full flow is workspace-admin.spec.ts step 8).
 *
 * MOCK ONLY: it needs the mock's fictional workspaces, turned on through its dev switch and off again afterwards
 * (which also drops the workspace it creates and deletes), as deployment-data-notice.spec.ts does. Step 2 needs the
 * dev server started with VITE_ENABLE_WORKSPACE_DELETE=true (scripts/mock-e2e.sh starts both of its servers so).
 *
 *   E2E_MOCK=1 E2E_SITE=http://127.0.0.1:<VP> E2E_API=http://127.0.0.1:<MP> E2E_OUT=/tmp/e2e-mock \
 *     npx playwright test -c playwright.config.ts --reporter=line tests/workspace-says-what-holds.spec.ts
 *   (step 1 against a Vite started with VITE_PROJECTS_PER_WORKSPACE=true, with --grep @switched)
 */
import { expect, type Page } from '@playwright/test'
import { test } from '../lib/test'
import { apiCall } from '../lib/api'
import { dialogNamed } from '../lib/dialogs'
import { MOCK } from '../lib/env'
import { settle, site } from '../lib/fixtures'
import { signInAsMockCaller } from '../lib/mockCaller'

/** common.json workspaces.deploymentShared and deploymentSharedNoProjects (English): either sentence. */
const SHARED_NOTE = /shared across the deployment until workspaces are switched on/
/** workspaces.deploymentSharedNoProjects's start: the stores still the deployment's, without the projects. */
const NO_PROJECTS = /^People, agents, company settings and the home brief are shared across the deployment/
/** The workspace step 2 creates and deletes (mock-workspaces.js: a platform admin creates one, as its admin). */
const KIOSK = { name: 'Acme Outfitters Kiosk', slug: 'acme-kiosk' } as const
const REASON = 'Kiosk lease ended, ticket #3108'
/** The workspace's answer the note reads (`deployment_shared`, `projects_shared`). */
const CURRENT = '/me/workspaces/current'

/** The mock's fictional workspaces on or off, with the projects' switch as asked (its dev switch). */
async function mockWorkspaces(body: Record<string, boolean>): Promise<number> {
  return (await apiCall('admin', 'PUT', '/__mock/workspaces', body)).status
}

/** Into Acme Outfitters through the picker (workspaces.spec.ts's way in). */
async function enterAcme(page: Page): Promise<void> {
  await page.goto(site('/dashboard'), { waitUntil: 'domcontentloaded' })
  await page.getByRole('link', { name: /Acme Outfitters/ }).click()
  await page.waitForURL(/\/workspace\/acme\/dashboard$/)
}

test.describe('a workspace says what the server holds (7.614.00)', () => {
  test.skip(!MOCK, 'needs the mock\'s fictional workspaces: dev mock only')
  // Not serial: each test sets the mock's switch itself (the mock project runs one worker), and a red skips none after.

  test.afterAll(async () => {
    await mockWorkspaces({ enabled: false })
  })

  test.beforeEach(async ({ page }) => {
    await signInAsMockCaller(page)
  })

  test('with the projects\' switch on, the shared-data note names no projects @switched', async ({ page }) => {
    expect(await mockWorkspaces({ enabled: true, resolve: true })).toBe(200)
    await enterAcme(page)
    await page.goto(site('/workspace/acme/company'), { waitUntil: 'domcontentloaded' })
    const note = page.getByRole('note').filter({ hasText: SHARED_NOTE })
    await expect(note).toHaveText(NO_PROJECTS)
    await expect(note).not.toContainText(/projects/i)
  })

  test('with the projects\' switch on, Projects shows no shared-data note @switched', async ({ page }) => {
    expect(await mockWorkspaces({ enabled: true, resolve: true })).toBe(200)
    await enterAcme(page)
    // The note follows the workspace's answer: counted only once the page has it, so a late note is not missed.
    const answered = page.waitForResponse((response) => new URL(response.url()).pathname === CURRENT
      && response.request().method() === 'GET')
    await page.goto(site('/workspace/acme/projects'), { waitUntil: 'domcontentloaded' })
    expect((await answered).status()).toBe(200)
    await expect(page.getByRole('heading', { level: 1, name: 'Projects' })).toBeVisible()
    await settle(page, 500)
    await expect(page.getByRole('note').filter({ hasText: SHARED_NOTE })).toHaveCount(0)
  })

  test('the workspace delete dialog says when nobody can open it, not "now"', async ({ page }) => {
    expect(await mockWorkspaces({ enabled: true })).toBe(200)
    expect((await apiCall('admin', 'POST', '/platform/workspaces', KIOSK)).status).toBe(201)
    await page.goto(site(`/workspace/${KIOSK.slug}/workspace-settings`), { waitUntil: 'domcontentloaded' })
    const card = page.getByRole('region', { name: 'Delete workspace' })
    await expect(card, 'no delete card: start the dev server with VITE_ENABLE_WORKSPACE_DELETE=true').toBeVisible()
    await card.getByRole('button', { name: 'Delete workspace\u2026' }).click()
    const dialog = dialogNamed(page, `Delete ${KIOSK.name}?`)
    await dialog.getByLabel(`Type the workspace's slug, ${KIOSK.slug}, to confirm`).fill(KIOSK.slug)
    await dialog.getByLabel('Reason for deleting').fill(REASON)
    await dialog.getByLabel('I understand that deleting this workspace cannot be undone.').check()
    await dialog.getByRole('button', { name: 'Delete workspace', exact: true }).click()

    const done = dialogNamed(page, `${KIOSK.name} is being deleted`).getByRole('status')
    await expect(done).toContainText('Within 30 seconds nobody can open it any more')
    await expect(done).not.toContainText('gone for every member now')
  })
})
