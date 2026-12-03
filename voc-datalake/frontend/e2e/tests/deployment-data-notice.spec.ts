/**
 * The note on the pages that show or write the deployment's data while another workspace is picked (before the flip):
 * Projects inside the mock's Acme Outfitters says that projects, people, agents, feedback boards, company settings and
 * the home brief are shared across the deployment and that what is made there does not belong to Acme Outfitters
 * alone; Projects outside any workspace says nothing. The server decides (`GET /me/workspaces/current`
 * `deployment_shared`; the mock answers it for every workspace but default, having no flip).
 *
 * MOCK ONLY: it needs the mock's fictional workspaces, turned on through its dev switch (`PUT /__mock/workspaces`) and
 * off again afterwards, as workspaces.spec.ts does.
 *
 *   E2E_MOCK=1 E2E_SITE=http://127.0.0.1:<VP> E2E_API=http://127.0.0.1:<MP> E2E_OUT=/tmp/e2e-mock \
 *     npx playwright test -c playwright.config.ts --reporter=line tests/deployment-data-notice.spec.ts
 */
import { expect } from '@playwright/test'
import { test } from '../lib/test'
import { apiCall } from '../lib/api'
import { MOCK } from '../lib/env'
import { settle, site } from '../lib/fixtures'

/** common.json workspaces.deploymentShared (English), its start and its end with the workspace's name. */
const NOTE = /^Projects, people, agents, feedback boards, company settings and the home brief are shared across the deployment until workspaces are switched on/
const ACME_END = 'does not belong to Acme Outfitters alone.'

test.describe('the deployment data note', () => {
  test.skip(!MOCK, 'needs the mock\'s fictional workspaces: dev mock only')
  test.describe.configure({ mode: 'serial' })

  test.afterAll(async () => {
    await apiCall('admin', 'PUT', '/__mock/workspaces', { enabled: false })
  })

  // First, with the mock's workspaces still off: with them on and none picked, a direct load of /projects asks the
  // person to choose a workspace instead of showing Projects (the picker, as the app has always worked).
  test('Projects outside any workspace has no such note', async ({ page }) => {
    await page.goto(site('/projects'), { waitUntil: 'domcontentloaded' })
    await settle(page, 500)
    await expect(page.getByRole('heading', { level: 1, name: 'Projects' })).toBeVisible()
    await expect(page.getByRole('note').filter({ hasText: NOTE })).toHaveCount(0)
  })

  test('Projects in a workspace other than default says its data is the deployment’s', async ({ page }) => {
    expect((await apiCall('admin', 'PUT', '/__mock/workspaces', { enabled: true })).status).toBe(200)
    // Into Acme Outfitters as workspaces.spec.ts enters it (the picker), then to Projects from the sidebar.
    await page.goto(site('/dashboard'), { waitUntil: 'domcontentloaded' })
    await page.getByRole('link', { name: /Acme Outfitters/ }).click()
    await page.waitForURL(/\/workspace\/acme\/dashboard$/)
    await expect(page.getByRole('button', { name: 'Workspace: Acme Outfitters, Admin. Switch workspace' })).toBeVisible()
    await page.getByRole('navigation', { name: 'Main', exact: true }).getByRole('link', { name: 'Projects', exact: true }).click()
    await page.waitForURL(/\/workspace\/acme\/projects$/)
    await settle(page, 500)
    await expect(page.getByRole('heading', { level: 1, name: 'Projects' })).toBeVisible()
    const note = page.getByRole('note').filter({ hasText: NOTE })
    await expect(note).toBeVisible()
    await expect(note).toContainText(ACME_END)
  })
})
