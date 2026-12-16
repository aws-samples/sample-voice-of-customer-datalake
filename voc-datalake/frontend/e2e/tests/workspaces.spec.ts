/**
 * Workspaces in the web app (docs/multi-workspace.md, Request flow), against the dev mock's two workspaces
 * (mock-workspaces.js: the caller is an admin of Acme Outfitters, slug acme, and an editor of Juniper Trail Co.,
 * slug juniper):
 *
 * 1. From `/` the picker lists both, with their roles, each linking into its own `/workspace/{slug}/`.
 * 2. Choosing Acme Outfitters from `/dashboard` lands on `/workspace/acme/dashboard`, the header names it, and every
 *    API call of the page carries acme's id in `X-Workspace-Id`.
 * 3. The header's workspace menu switches to Juniper Trail Co.: a full page load to `/workspace/juniper/dashboard`,
 *    whose calls carry juniper's id and never acme's.
 * 4. An unknown slug shows "Workspace not found" with the caller's own workspaces, and the app does not render.
 * 4a. (3g3-c slice 3) Inside acme before any move, the engineering family's calls go with no workspace (their scope the
 *    deployment's, as before M3's step 7 deploy), settings and setup with acme's.
 * 5. A deployment moved into default (the mock's `moved: true`): from `/agents` the picker, never the app; inside acme
 *    the engineering family's calls with no workspace still, every other agents call naming acme; Data sources offers no Deployment scope; Source policies keeps the retention
 *    windows, with their own Save, and the erasure panels, its profiles default's; Users sends people to the
 *    workspace's Members, with no Invite.
 *
 * MOCK ONLY: it needs the mock's two fictional workspaces (a deployment's are made by its platform admins in the
 * platform console, workspace-admin.spec.ts). The spec turns the mock's workspaces on through its dev
 * switch (`PUT /__mock/workspaces`) and off again afterwards, so the other mock specs keep the app without
 * workspaces.
 *
 *   E2E_MOCK=1 E2E_SITE=http://127.0.0.1:<VP> E2E_API=http://127.0.0.1:<MP> E2E_OUT=/tmp/e2e-mock \
 *     npx playwright test -c playwright.config.ts --reporter=line tests/workspaces.spec.ts
 */
import { expect, type Page, type Request } from '@playwright/test'
import { test } from '../lib/test'
import { apiCall } from '../lib/api'
import { apiUrl, MOCK } from '../lib/env'
import { assertStep, roleOf, settle, site } from '../lib/fixtures'
import { isRecord } from '../lib/guards'

/** common.json workspaces.* strings (English). */
const TEXT = {
  picker: 'Choose a workspace',
  notFound: 'Workspace not found',
  acme: 'Acme Outfitters',
  juniper: 'Juniper Trail Co.',
} as const

/** The issues source's path (api/issuesSourceApi.ts ISSUES_SOURCE_PATH), one of the engineering family's calls. */
const ISSUES_SOURCE_PATH = '/agents/engineering/issues-source'
/** The engineering family (3g3-c slice 3; LOCKSTEP: src/api/client.ts `ENGINEERING_PATH`): its calls go with the
 *  engineering agents' workspace, none while their scope is the deployment's (the mock's), but the per-workspace
 *  settings and setup (`PER_WORKSPACE_PATH`), which keep the page's workspace. */
const ENGINEERING_PATH =
  /^\/agents\/engineering(?:[/?]|$)|^\/workflows\/templates(?:[/?]|$)|^\/workflows\/[^/?]+\/expanded(?:\?|$)/
const PER_WORKSPACE_PATH = /^\/agents\/engineering\/(?:settings|setup)(?:[/?]|$)/

/** `requests` split by slice 3's rule: the engineering family's (but settings and setup), and every other one. */
function byFamily(requests: readonly Request[]): { engineering: Request[]; others: Request[] } {
  const engineering = requests.filter((request) => {
    const path = new URL(request.url()).pathname
    return ENGINEERING_PATH.test(path) && !PER_WORKSPACE_PATH.test(path)
  })
  return { engineering, others: requests.filter((request) => !engineering.includes(request)) }
}

/** Each of `requests` as `path: workspace id` (a failed step's message says which call went with which). */
function headersOf(requests: readonly Request[]): string {
  return requests.map((request) => `${new URL(request.url()).pathname}: ${
    request.headers()['x-workspace-id'] ?? '(none)'}`).join(', ')
}

interface MockWorkspace { id: string; slug: string; name: string }

/** The mock's workspaces by slug, read from `GET /me/workspaces` (so the spec never copies an id). */
async function mockWorkspaces(): Promise<Record<string, MockWorkspace>> {
  const { status, body } = await apiCall('admin', 'GET', '/me/workspaces')
  expect(status).toBe(200)
  const rows = isRecord(body) && Array.isArray(body['workspaces']) ? body['workspaces'] : []
  return Object.fromEntries(rows.flatMap((row: unknown) => isRecord(row) && typeof row['id'] === 'string' && typeof row['slug'] === 'string'
    ? [[row['slug'], { id: row['id'], slug: row['slug'], name: String(row['name']) }]] : []))
}

/**
 * Every API request a document under `documentPath` (`/workspace/acme/`) sends from now on, the workspace list itself
 * left out (it names no workspace). Preflights are not page requests.
 */
function apiRequests(page: Page, documentPath: string): Request[] {
  const seen: Request[] = []
  const origin = new URL(apiUrl()).origin
  page.on('request', (request) => {
    const url = new URL(request.url())
    if (url.origin !== origin || url.pathname === '/me/workspaces') return
    if (new URL(request.frame().url()).pathname.startsWith(documentPath)) seen.push(request)
  })
  return seen
}

/** The distinct X-Workspace-Id values of `requests` (`(none)` for a request without one). */
function workspaceIds(requests: readonly Request[]): string[] {
  return [...new Set(requests.map((request) => request.headers()['x-workspace-id'] ?? '(none)'))]
}

test.describe('workspaces', () => {
  test.skip(!MOCK, 'needs the mock\'s two fictional workspaces: dev mock only')
  test.describe.configure({ mode: 'serial' })

  let workspaces: Record<string, MockWorkspace> = {}

  test.beforeAll(async () => {
    expect((await apiCall('admin', 'PUT', '/__mock/workspaces', { enabled: true })).status).toBe(200)
    workspaces = await mockWorkspaces()
    expect(Object.keys(workspaces).sort()).toStrictEqual(['acme', 'juniper'])
  })

  test.afterAll(async () => {
    await apiCall('admin', 'PUT', '/__mock/workspaces', { enabled: false })
  })

  test('the picker lists both workspaces from /', async ({ page }, testInfo) => {
    await assertStep(page, roleOf(testInfo), 'workspaces-01-picker', async () => {
      await page.goto(site('/'), { waitUntil: 'domcontentloaded' })
      await expect(page.getByRole('heading', { name: TEXT.picker })).toBeVisible()
      const links = page.getByRole('navigation', { name: 'Your workspaces' }).getByRole('link')
      await expect(links).toHaveCount(2)
      expect(await links.evaluateAll((items) => items.map((item) => [item.textContent, item.getAttribute('href')])))
        .toStrictEqual([[`${TEXT.acme}Admin`, '/workspace/acme/'], [`${TEXT.juniper}Editor`, '/workspace/juniper/']])
    })
  })

  test('choosing acme lands on /workspace/acme/dashboard, every call naming acme', async ({ page }, testInfo) => {
    await assertStep(page, roleOf(testInfo), 'workspaces-02-enter-acme', async () => {
      await page.goto(site('/dashboard'), { waitUntil: 'domcontentloaded' })
      const requests = apiRequests(page, '/workspace/acme/')
      await page.getByRole('link', { name: new RegExp(TEXT.acme) }).click()
      await page.waitForURL(/\/workspace\/acme\/dashboard$/)
      await expect(page.getByRole('button', { name: `Workspace: ${TEXT.acme}, Admin. Switch workspace` })).toBeVisible()
      await settle(page, 500)
      expect(requests.length).toBeGreaterThan(0)
      // One value, acme's: no call of the page went out without the header or with another workspace's.
      expect(workspaceIds(requests)).toStrictEqual([workspaces['acme']?.id])
    })
  })

  test('the header menu switches to juniper with a full page load', async ({ page }, testInfo) => {
    await assertStep(page, roleOf(testInfo), 'workspaces-03-switch', async () => {
      await page.goto(site('/workspace/acme/dashboard'), { waitUntil: 'domcontentloaded' })
      const trigger = page.getByRole('button', { name: `Workspace: ${TEXT.acme}, Admin. Switch workspace` })
      await trigger.click()
      const item = page.getByRole('menuitem', { name: new RegExp(TEXT.juniper) })
      await expect(item).toBeFocused()
      const requests = apiRequests(page, '/workspace/juniper/')
      // A full page load (a new document), not an in-app navigation: nothing cached for acme survives it.
      await Promise.all([page.waitForEvent('load'), item.press('Enter')])
      await page.waitForURL(/\/workspace\/juniper\/dashboard$/)
      await expect(page.getByRole('button', { name: `Workspace: ${TEXT.juniper}, Editor. Switch workspace` })).toBeVisible()
      await settle(page, 500)
      expect(requests.length).toBeGreaterThan(0)
      expect(workspaceIds(requests)).toStrictEqual([workspaces['juniper']?.id])
    })
  })

  test('inside acme before any move, the engineering calls go with no workspace, setup with acme', async ({ page }, testInfo) => {
    await assertStep(page, roleOf(testInfo), 'workspaces-09-engineering-calls', async () => {
      // 3g3-c slice 3 (voc-eval's 04:36): the web app names the engineering agents' workspace on their calls
      // (requestScope), none while their scope is the deployment's, as it is before any move, whatever page asks;
      // the per-workspace settings and setup keep the page's workspace. (The other agents calls name the workspace
      // only once the deployment has moved, slice E's rule: the step after the move holds them.)
      const requests = apiRequests(page, '/workspace/acme/')
      await page.goto(site('/workspace/acme/agents'), { waitUntil: 'domcontentloaded' })
      await settle(page, 500)
      const engineeringCalls = requests.filter((request) => ENGINEERING_PATH.test(new URL(request.url()).pathname))
      const { engineering, others: perWorkspace } = byFamily(engineeringCalls)
      expect([engineering.length > 0, perWorkspace.length > 0]).toStrictEqual([true, true])
      expect(workspaceIds(engineering), headersOf(engineering)).toStrictEqual(['(none)'])
      expect(workspaceIds(perWorkspace), headersOf(perWorkspace)).toStrictEqual([workspaces['acme']?.id])
      expect(engineering.map((request) => new URL(request.url()).pathname)).toContain(ISSUES_SOURCE_PATH)
    })
  })

  test('an unknown slug shows the not-found page with the caller\'s own workspaces', async ({ page }, testInfo) => {
    await assertStep(page, roleOf(testInfo), 'workspaces-04-not-found', async () => {
      await page.goto(site('/workspace/globex/dashboard'), { waitUntil: 'domcontentloaded' })
      await expect(page.getByRole('heading', { name: TEXT.notFound })).toBeVisible()
      await expect(page.getByRole('link', { name: new RegExp(TEXT.acme) })).toHaveAttribute('href', '/workspace/acme/')
      await expect(page.getByRole('navigation', { name: 'Main' })).toHaveCount(0)
    })
  })

  // 5. Once the deployment has moved into default (the route split, slice E; the mock's `moved: true`:
  // `GET /me/workspaces` says `deployment_moved` with `workspaces_required`): no page opens outside a workspace, the
  // agents' calls name the workspace but the engineering family's (their scope the deployment's until M3's step 7
  // deploy; a headerless agents write elsewhere is the move's 409), and Data sources offers no
  // Deployment scope.
  test.describe('a deployment moved into default', () => {
    test.beforeAll(async () => {
      expect((await apiCall('admin', 'PUT', '/__mock/workspaces', { enabled: true, moved: true })).status).toBe(200)
      const { body } = await apiCall('admin', 'GET', '/me/workspaces')
      expect(isRecord(body) ? [body['workspaces_required'], body['deployment_moved']] : []).toStrictEqual([true, true])
    })

    test.afterAll(async () => {
      await apiCall('admin', 'PUT', '/__mock/workspaces', { enabled: true })
    })

    test('from /agents the picker shows, never the app; inside acme the engineering calls go with no workspace, every other agents call names acme', async ({ page }, testInfo) => {
      await assertStep(page, roleOf(testInfo), 'workspaces-05-moved-agents', async () => {
        await page.goto(site('/agents'), { waitUntil: 'domcontentloaded' })
        await expect(page.getByRole('heading', { name: TEXT.picker })).toBeVisible()
        await expect(page.getByRole('navigation', { name: 'Main' })).toHaveCount(0)
        const requests = apiRequests(page, '/workspace/acme/')
        await page.getByRole('link', { name: new RegExp(TEXT.acme) }).click()
        await page.waitForURL(/\/workspace\/acme\/agents$/)
        await settle(page, 500)
        // 3g3-c slice 3: the engineering family's calls go with the engineering agents' workspace, none while their
        // scope is the deployment's (the mock's, as before M3's step 7 deploy), whatever page asks; every other agents
        // call names acme.
        const agents = requests.filter((request) => new URL(request.url()).pathname.startsWith('/agents'))
        const { engineering, others } = byFamily(agents)
        expect([engineering.length > 0, others.length > 0]).toStrictEqual([true, true])
        expect(workspaceIds(engineering), headersOf(engineering)).toStrictEqual(['(none)'])
        expect(workspaceIds(others), headersOf(others)).toStrictEqual([workspaces['acme']?.id])
      })
    })

    test("Data sources offers no Deployment scope, ?scope=deployment showing acme's own", async ({ page }, testInfo) => {
      test.skip(roleOf(testInfo) !== 'admin', "the Deployment scope is a platform administrator's")
      await assertStep(page, roleOf(testInfo), 'workspaces-06-moved-sources', async () => {
        await page.goto(site('/workspace/acme/admin/sources/plugins?scope=deployment'), { waitUntil: 'domcontentloaded' })
        // It says where the deployment's sources went, linking to default's page.
        await expect(page.getByTestId('moved-to-default')).toBeVisible()
        await expect(page.getByRole('link', { name: 'Open them in the default workspace' }))
          .toHaveAttribute('href', '/workspace/default/admin/sources/plugins')
        await expect(page.getByRole('radio', { name: 'Deployment' })).toHaveCount(0)
      })
    })

    test("Source policies keeps the retention windows with their own Save, the profiles default's", async ({ page }, testInfo) => {
      test.skip(roleOf(testInfo) !== 'admin', "Administration's Source policies are a platform administrator's")
      await assertStep(page, roleOf(testInfo), 'workspaces-07-moved-source-policies', async () => {
        await page.goto(site('/workspace/acme/admin/access/policies'), { waitUntil: 'domcontentloaded' })
        await expect(page.getByRole('heading', { name: 'Retention windows' })).toBeVisible()
        // Loaded (the windows' own add field sits behind their load gate) before what is absent is checked.
        await expect(page.getByLabel('Add a retention window for a source')).toBeVisible()
        // The profiles are default's: the line and its link to default's settings, and no profiles editor.
        await expect(page.getByRole('link', { name: 'Open them in the default workspace' }))
          .toHaveAttribute('href', '/workspace/default/workspace-settings')
        await expect(page.getByRole('group', { name: 'Sources without a profile' })).toHaveCount(0)
        // The erasure panels stay (since 7.606.00 a whole source's goes to default: erasure-panels-moved.spec.ts).
        await expect(page.getByRole('region', { name: 'Delete all data from a source' })).toBeVisible()
      })
    })

    test("Users sends people to the workspace's Members, with no Invite", async ({ page }, testInfo) => {
      test.skip(roleOf(testInfo) !== 'admin', "Administration's Users are an administrator's")
      await assertStep(page, roleOf(testInfo), 'workspaces-08-moved-users', async () => {
        await page.goto(site('/workspace/acme/admin/access/users'), { waitUntil: 'domcontentloaded' })
        await expect(page.getByRole('link', { name: 'Open Members' })).toHaveAttribute('href', '/workspace/acme/admin/workspaces/members')
        await expect(page.getByRole('button', { name: /Invite/ })).toHaveCount(0)
        // The link leads to the page that does what moved (acme's Members, its admin here), not a dead end.
        await page.getByRole('link', { name: 'Open Members' }).click()
        await page.waitForURL(/\/workspace\/acme\/admin\/workspaces\/members$/)
        await expect(page.getByRole('heading', { name: 'Members' })).toBeVisible()
        await expect(page.getByText('People in this workspace')).toBeVisible()
      })
    })
  })
})
