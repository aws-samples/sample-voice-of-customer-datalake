/**
 * 3h-S9: a token made inside a workspace may pin only a project of that workspace (shared/mcp_workspace_pin.py
 * `require_pin`), against the dev mock's two workspaces (mock-workspaces.js, `PUT /__mock/workspaces`), whose
 * Connect mint keeps the server's outcomes (mock-connect.js; held to the four of them by
 * lambda/shared/test/fixtures/mcp-pin-outcomes.json, scripts/mock-connect-pin.test.mjs):
 *
 * - inside Acme Outfitters, the picker lists Acme's own project and a token pinned to it is made (the one-time
 *   banner);
 * - a link carrying a deployment project (`/connect?project=…`, as from that project's page) is refused by name: the
 *   page says the project is not in this workspace and where to make the token, and no token is shown;
 * - a link carrying a project that does not exist says it was not found, never that it lives elsewhere.
 *
 * The rule takes effect with the projects API's flip (3h-S12, shared/project_request_scope.py `RESOLVE`): until then
 * no workspace project exists and a pin is the deployment's, as before. The spec models the flip
 * (`PUT /__mock/workspaces {"resolve": true}`); the mock's own test checks the state before it.
 *
 * MOCK ONLY: a deployment's workspaces and their projects are made by its people; the server's side of the same rule
 * is lambda/shared/test/test_mcp_credential_pin.py and test_mcp_credential_pin_routes.py. The switch is set for this
 * spec only and off again afterwards, so the other mock specs keep the app without workspaces.
 *
 *   E2E_MOCK=1 E2E_SITE=http://127.0.0.1:<VP> E2E_API=http://127.0.0.1:<MP> E2E_OUT=/tmp/e2e-mock \
 *     npx playwright test -c playwright.config.ts --reporter=line tests/connect-pin-workspace.spec.ts
 */
import { expect, type Locator, type Page } from '@playwright/test'
import { test } from '../lib/test'
import { apiCall } from '../lib/api'
import { MOCK } from '../lib/env'
import { assertStep, roleOf, settle, site } from '../lib/fixtures'

/** common.json connect.* strings (English) and the mock's fixtures (mock-workspaces.js, mock-server.js). */
const TEXT = {
  inAcme: 'The new token will act in the Acme Outfitters workspace only.',
  newToken: 'Copy your token now — it will not be shown again',
  elsewhere: /That project is not in this workspace, so a token made here cannot be scoped to it\. Open the project's own workspace/,
  notFound: 'That project was not found. Pick a project from the list, or create the token without one.',
  acmeProject: 'Trail gear roadmap',
  deploymentProject: 'Q1 Product Improvements',
} as const
const DEPLOYMENT_PROJECT_ID = 'proj_1'
const MISSING_PROJECT_ID = 'proj_does_not_exist'

/** The Create a token form on acme's Connect page, opened at `query` (a project link's `?project=`), named `name`. */
async function openForm(page: Page, query: string, name: string): Promise<Locator> {
  await page.goto(site(`/workspace/acme/connect${query}`), { waitUntil: 'domcontentloaded' })
  await settle(page, 300)
  const form = page.getByRole('region', { name: 'Create a token' })
  await expect(form.getByText(TEXT.inAcme)).toBeVisible()
  await form.getByLabel('Name', { exact: true }).fill(name)
  return form
}

test.describe('connect: a token pinned inside a workspace', () => {
  test.skip(!MOCK, 'needs the mock\'s two fictional workspaces: dev mock only')
  test.describe.configure({ mode: 'serial' })

  test.beforeAll(async () => {
    // The rule takes effect with the projects API's flip (3h-S12): the mock models it here (`resolve`).
    expect((await apiCall('admin', 'PUT', '/__mock/workspaces', { enabled: true, resolve: true })).status).toBe(200)
  })

  test.afterAll(async () => {
    await apiCall('admin', 'PUT', '/__mock/workspaces', { enabled: false })
  })

  test('a project of the workspace is listed and pins the token', async ({ page }, testInfo) => {
    await assertStep(page, roleOf(testInfo), 'connect-pin-01-own-project', async () => {
      const form = await openForm(page, '', 'Laptop, Acme roadmap')
      // (exact: the scope hints and the workspace line also name a project)
      const picker = form.getByLabel('Project', { exact: true })
      await expect(picker.getByRole('option', { name: TEXT.acmeProject })).toHaveCount(1)
      await expect(picker.getByRole('option', { name: TEXT.deploymentProject })).toHaveCount(0)
      await picker.selectOption({ label: TEXT.acmeProject })
      await form.getByRole('button', { name: 'Create token' }).click()
      await expect(form.getByRole('status').filter({ hasText: TEXT.newToken })).toBeVisible()
      await expect(form.getByRole('alert')).toHaveCount(0)
    })
  })

  test('a deployment project from a link is refused by name, with no token', async ({ page }, testInfo) => {
    await assertStep(page, roleOf(testInfo), 'connect-pin-02-elsewhere', async () => {
      const form = await openForm(page, `?project=${DEPLOYMENT_PROJECT_ID}`, 'Laptop, deployment project')
      await form.getByRole('button', { name: 'Create token' }).click()
      await expect(form.getByRole('alert')).toHaveText(TEXT.elsewhere)
      await expect(page.getByTestId('connect-new-token')).toHaveCount(0)
    })
  })

  test('a project that does not exist says not found, never elsewhere', async ({ page }, testInfo) => {
    await assertStep(page, roleOf(testInfo), 'connect-pin-03-not-found', async () => {
      const form = await openForm(page, `?project=${MISSING_PROJECT_ID}`, 'Laptop, missing project')
      await form.getByRole('button', { name: 'Create token' }).click()
      await expect(form.getByRole('alert')).toHaveText(TEXT.notFound)
      await expect(page.getByTestId('connect-new-token')).toHaveCount(0)
    })
  })
})
