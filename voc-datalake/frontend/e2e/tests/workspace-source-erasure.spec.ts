/**
 * 7.615.00: a workspace other than default clears one of its own sources (the owner's "yes only in the workspace not
 * in default"; lambda/shared/erasure_scope.py `whole_source_in`; components/SourcesManager/erasureScope.ts), against
 * the dev mock's two workspaces before any move (`PUT /__mock/workspaces {enabled: true}`: the caller is acme's admin,
 * juniper's editor, and one of the deployment's administrators):
 *
 * 1. From acme's Source policies, "Delete all data from a source" offers "Acme Outfitters only", picked, beside the
 *    deployment's own data (the caller is a deployment admin, before the move); it says it erases from Acme Outfitters
 *    only (default's, the deployment's and other workspaces' reviews of it stay), and sends the erasure naming acme
 *    (`X-Workspace-Id` acme's id, never none): 202, and its progress shows. The job is in acme's list, not the
 *    deployment's.
 * 2. In juniper, where the caller is only an editor, it offers no erasure of juniper's: no choice, no "Juniper Trail
 *    Co. only", the deployment's own data alone.
 *
 * Red on a break of its rule: a whole source sent as the deployment's carries no workspace id, so step 1's check
 * fails; an editor offered juniper's fails step 2.
 *
 * MOCK ONLY: on a deployment the erasure deletes data for good.
 *
 *   E2E_MOCK=1 E2E_SITE=http://127.0.0.1:<VP> E2E_API=http://127.0.0.1:<MP> E2E_OUT=/tmp/e2e-mock \
 *     npx playwright test -c playwright.config.ts --project=admin --reporter=line \
 *       tests/workspace-source-erasure.spec.ts
 */
import { expect } from '@playwright/test'
import { test } from '../lib/test'
import { apiCall } from '../lib/api'
import { MOCK } from '../lib/env'
import { assertStep, isApi, roleOf, settle, site } from '../lib/fixtures'
import { dialogNamed } from '../lib/dialogs'
import { isRecord } from '../lib/guards'

/** The mock's workspaces (mock-workspaces.js ACME_ID). */
const ACME_ID = 'ws_01JCACME0000000000000000A1'
/** A source of the mock's profiles (mock-dimensions.js) no other spec erases; no mock review is of it. */
const SOURCE = 'rival_reviews'
const BASIS = 'Contract with the reseller ended (e2e)'
const PANEL = 'Delete all data from a source'

/** The job ids `GET /settings/erasure` lists in `workspace` (the deployment's for none). */
async function listedJobs(workspace?: string): Promise<string[]> {
  const { body } = await apiCall('admin', 'GET', '/settings/erasure', undefined,
    workspace === undefined ? {} : { workspace })
  const jobs = isRecord(body) && Array.isArray(body['jobs']) ? body['jobs'] : []
  return jobs.map((job: unknown) => (isRecord(job) ? String(job['job_id']) : ''))
}

test.describe("a workspace's own whole-source erasure", () => {
  test.skip(!MOCK, 'starts an erasure job, which deletes data on a deployment: dev mock only')
  test.describe.configure({ mode: 'serial' })

  test.beforeAll(async () => {
    expect((await apiCall('admin', 'PUT', '/__mock/workspaces', { enabled: true })).status).toBe(200)
  })

  test.afterAll(async () => {
    await apiCall('admin', 'PUT', '/__mock/workspaces', { enabled: false })
  })

  test("acme's admin erases one of acme's sources there, acme's alone", async ({ page }, testInfo) => {
    const role = roleOf(testInfo)
    test.skip(role !== 'admin', "Administration's Source policies are an administrator's")
    await assertStep(page, role, 'workspace-source-erasure-01-own', async () => {
      await page.goto(site('/workspace/acme/admin/access/policies'), { waitUntil: 'domcontentloaded' })
      await settle(page, 600)
      const region = page.getByRole('region', { name: PANEL })
      await expect(region.getByRole('radio', { name: 'Acme Outfitters only' })).toBeChecked()
      await expect(region.getByRole('radio', { name: "The deployment's own data (no workspace's)" })).not.toBeChecked()
      await expect(region.getByText("This erases the source from Acme Outfitters only: the default workspace's, the "
        + "deployment's and other workspaces' reviews of it stay.")).toBeVisible()
      await region.getByLabel('Source').selectOption(SOURCE)
      await region.getByRole('button', { name: 'Delete all data from this source' }).click()
      const dialog = dialogNamed(page, `Delete all data from ${SOURCE}?`)
      await dialog.getByLabel(`Type ${SOURCE} to confirm`).fill(SOURCE)
      await dialog.getByLabel('Legal basis').fill(BASIS)
      const sent = page.waitForResponse((r) => isApi(r, 'POST', /\/settings\/erasure$/))
      await dialog.getByRole('button', { name: 'Delete all data' }).click()
      const response = await sent
      expect([response.status(), response.request().headers()['x-workspace-id'] ?? '(none)'],
        'POST /settings/erasure: status, X-Workspace-Id').toStrictEqual([202, ACME_ID])
      await expect(region.getByRole('status').filter({ hasText: SOURCE })).toBeVisible()
      const body: unknown = await response.json()
      const jobId = isRecord(body) && isRecord(body['job']) ? String(body['job']['job_id']) : ''
      const [inAcme, inDeployment] = [await listedJobs(ACME_ID), await listedJobs()]
      expect([inAcme.includes(jobId), inDeployment.includes(jobId)]).toStrictEqual([true, false])
    })
  })

  test("in juniper, where the caller is only an editor, it offers no erasure of juniper's",
    async ({ page }, testInfo) => {
    const role = roleOf(testInfo)
    test.skip(role !== 'admin', "Administration's Source policies are an administrator's")
    await assertStep(page, role, 'workspace-source-erasure-02-editor', async () => {
      await page.goto(site('/workspace/juniper/admin/access/policies'), { waitUntil: 'domcontentloaded' })
      await settle(page, 600)
      const region = page.getByRole('region', { name: PANEL })
      // The deployment's own data alone (a deployment admin, before the move): its form, no choice, nothing of juniper.
      await expect(region.getByLabel('Source')).toBeVisible()
      await expect(region.getByRole('radio')).toHaveCount(0)
      await expect(region.getByText(/Juniper Trail Co\. only/)).toHaveCount(0)
    })
  })
})
