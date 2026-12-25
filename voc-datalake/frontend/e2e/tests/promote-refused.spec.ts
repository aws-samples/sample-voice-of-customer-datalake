/**
 * A feature request's Promote from a workspace other than default before the flip (7.240.00's write refusals; the
 * follow-up the Mac could not try on b-): refused, saying why, and the request stays as it was. The dev mock refuses it
 * as the server does (mock-workspaces.js refuseDeploymentWrite; lambda/shared/project_request_scope.py).
 *
 * MOCK ONLY: it needs the mock's fictional workspaces, turned on through its dev switch (`PUT /__mock/workspaces`) and
 * off again afterwards, as workspaces.spec.ts does.
 *
 *   E2E_MOCK=1 E2E_SITE=http://127.0.0.1:<VP> E2E_API=http://127.0.0.1:<MP> E2E_OUT=/tmp/e2e-mock \
 *     npx playwright test -c playwright.config.ts --reporter=line tests/promote-refused.spec.ts
 */
import { expect } from '@playwright/test'
import { test } from '../lib/test'
import { apiCall } from '../lib/api'
import { MOCK } from '../lib/env'
import { site } from '../lib/fixtures'

/** common.json workspaces.sharedUntilSwitched (English), its start. */
const REFUSAL = /^Projects, people and agents are shared across the deployment until workspaces are switched on/
/** A seeded project (mock-server.js proj_1), chosen by name: never the panel's New project…, which would create one. */
const PROJECT = 'Q1 Product Improvements'
/** A seeded request on the Sales board (mock-feature-requests.js), under review. */
const SEEDED = { id: 'fr_0000000000000001', title: 'Single sign-on with SAML for customer admins' } as const

test.describe('Promote in a workspace that shares the deployment\'s data', () => {
  test.skip(!MOCK, 'needs the mock\'s fictional workspaces: dev mock only')

  test.beforeAll(async () => {
    expect((await apiCall('admin', 'PUT', '/__mock/workspaces', { enabled: true })).status).toBe(200)
  })

  test.afterAll(async () => {
    await apiCall('admin', 'PUT', '/__mock/workspaces', { enabled: false })
  })

  test('Promote from a workspace other than default is refused, saying why, and the request is not planned', async ({ page }) => {
    // Into Acme Outfitters through the picker, as workspaces.spec.ts enters it, then the request's page.
    await page.goto(site('/dashboard'), { waitUntil: 'domcontentloaded' })
    await page.getByRole('link', { name: /Acme Outfitters/ }).click()
    await page.waitForURL(/\/workspace\/acme\/dashboard$/)
    await page.goto(site(`/workspace/acme/feature-requests/sales-feature-requests/${SEEDED.id}`), { waitUntil: 'domcontentloaded' })
    const promote = page.getByRole('dialog', { name: SEEDED.title }).getByRole('region', { name: 'Promote to project' })
    await expect(promote).toBeVisible()
    const project = promote.getByLabel('Project')
    await expect(project.locator('option', { hasText: PROJECT })).toHaveCount(1)
    await project.selectOption({ label: PROJECT })
    await expect(project).not.toHaveValue('__new__')
    // (3h-S12a-1: refused up front, as a new project's dialog is: the panel says why and keeps Promote off)
    await expect(promote.getByRole('note')).toHaveText(REFUSAL)
    await expect(promote.getByRole('button', { name: 'Promote' })).toBeDisabled()
    // The request did not move: still under review, linked to no project.
    const answer = await apiCall('admin', 'GET', `/feature-requests/${SEEDED.id}`)
    const request: unknown = Reflect.get(Object(answer.body), 'request')
    expect([answer.status, Reflect.get(Object(request), 'status'), Reflect.get(Object(request), 'project_id')])
      .toStrictEqual([200, 'under_review', undefined])
  })
})
