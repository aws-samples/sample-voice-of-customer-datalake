/**
 * 7.617.00 (W1c): a workspace switched to its own data runs its own product agents. Inside the mock's Acme Outfitters,
 * with the switch's `ownData` on (`GET /me/workspaces/current` says `deployment_shared: false`), the Agents page lists
 * acme's one agent and none of the deployment's, every agents call names acme (`X-Workspace-Id`), and Run now on its
 * agent sends that header too; Juniper Trail Co. lists none of either.
 *
 * MOCK ONLY: it needs the mock's fictional workspaces, turned on through its dev switch (`PUT /__mock/workspaces`) and
 * off again afterwards, as deployment-data-notice.spec.ts does.
 *
 *   E2E_MOCK=1 E2E_SITE=http://127.0.0.1:<VP> E2E_API=http://127.0.0.1:<MP> E2E_OUT=/tmp/e2e-mock \
 *     npx playwright test -c playwright.config.ts --reporter=line tests/agents-own-workspace.spec.ts
 */
import { expect, type Page, type Request } from '@playwright/test'
import { test } from '../lib/test'
import { apiCall } from '../lib/api'
import { dialogNamed } from '../lib/dialogs'
import { MOCK } from '../lib/env'
import { settle, site } from '../lib/fixtures'

const OWN_AGENT = 'Trail gear returns watch'
const OWN_AGENT_ID = 'ag_acme7d2e9f01'
const DEPLOYMENT_AGENT = 'Delivery pain → prototype'

/** The id of the mock workspace with this slug, as `GET /me/workspaces` lists it. */
async function workspaceId(slug: string): Promise<string> {
  const listed = await apiCall('admin', 'GET', '/me/workspaces')
  const rows = (listed.body as { workspaces?: { id: string; slug: string }[] }).workspaces ?? []
  const id = rows.find((row) => row.slug === slug)?.id
  expect(id, `the mock's ${slug} workspace`).toBeTruthy()
  return id ?? ''
}

/** Every agents list call the page makes from now on. */
function agentsListCalls(page: Page): Request[] {
  const seen: Request[] = []
  page.on('request', (request) => {
    if (request.method() === 'GET' && new URL(request.url()).pathname === '/agents') seen.push(request)
  })
  return seen
}

const headerOf = (request: Request) => request.headers()['x-workspace-id'] ?? '(none)'

test.describe('a workspace with its own data runs its own agents', () => {
  test.skip(!MOCK, 'needs the mock\'s fictional workspaces: dev mock only')

  test.beforeAll(async () => {
    expect((await apiCall('admin', 'PUT', '/__mock/workspaces', { enabled: true, ownData: true })).status).toBe(200)
  })

  test.afterAll(async () => {
    await apiCall('admin', 'PUT', '/__mock/workspaces', { enabled: false })
  })

  test('Agents in acme lists only acme\'s agent, every list call naming acme', async ({ page }) => {
    const acme = await workspaceId('acme')
    const calls = agentsListCalls(page)
    const answers: string[] = []
    page.on('request', (request) => {
      if (new URL(request.url()).pathname === '/me/workspaces/current') answers.push(request.method())
    })
    await page.goto(site('/workspace/acme/agents'), { waitUntil: 'domcontentloaded' })
    await settle(page, 600)
    await expect(page.getByText(OWN_AGENT).first()).toBeVisible()
    await expect(page.getByText(DEPLOYMENT_AGENT)).toHaveCount(0)
    expect(calls.length).toBeGreaterThan(0)
    expect([...new Set(calls.map(headerOf))]).toStrictEqual([acme])
    // (the scope reads the page's own answer: the server is asked once)
    expect(answers).toStrictEqual(['GET'])
  })

  test('Run now on acme\'s agent sends acme\'s X-Workspace-Id', async ({ page }) => {
    const acme = await workspaceId('acme')
    await page.goto(site(`/workspace/acme/agents/${OWN_AGENT_ID}`), { waitUntil: 'domcontentloaded' })
    await settle(page, 600)
    await expect(page.getByRole('heading', { name: OWN_AGENT })).toBeVisible()
    const run = page.waitForRequest((request) => request.method() === 'POST'
      && new URL(request.url()).pathname === `/agents/${OWN_AGENT_ID}/run`)
    await page.getByRole('button', { name: 'Run now' }).click()
    await dialogNamed(page, 'Start a run now?').getByRole('button', { name: 'Start run', exact: true }).click()
    const sent = await run
    expect(headerOf(sent)).toBe(acme)
    expect((await sent.response())?.status()).toBe(202)
  })

  test('Agents in juniper lists neither acme\'s agent nor the deployment\'s', async ({ page }) => {
    const juniper = await workspaceId('juniper')
    const calls = agentsListCalls(page)
    await page.goto(site('/workspace/juniper/agents'), { waitUntil: 'domcontentloaded' })
    await settle(page, 600)
    await expect.poll(() => calls.length).toBeGreaterThan(0)
    await expect(page.getByText(OWN_AGENT)).toHaveCount(0)
    await expect(page.getByText(DEPLOYMENT_AGENT)).toHaveCount(0)
    expect([...new Set(calls.map(headerOf))]).toStrictEqual([juniper])
  })
})
