/**
 * The Documents Library and the projects' switch (docs/documents-library.md, docs/multi-workspace.md "3h, the switch"),
 * against the dev mock's workspaces (mock-workspaces.js: the caller is an admin of Acme Outfitters, slug acme, whose
 * own project is proj_acme_roadmap, and an editor of Juniper Trail Co., whose own is proj_juniper_maps):
 *
 * 1. Outside a workspace the Library page offers its project filter; inside acme it offers none (before the switch,
 *    a workspace's library takes no project link: workspace/projectLinks.ts).
 * 2. The library's answers to a project link, as lambda/shared/library_routes.py `_check_project` gives them with
 *    voc-mp-g's Library release's base, voc-mp-c's P5 (the mock's mock-library.js `linkRefusal`): before the switch,
 *    a link inside acme is the 400 that names it, an item without one is saved there, and a link outside a workspace
 *    is saved; after it (the mock's one switch, `PUT /__mock/workspaces {"resolve": true}`), acme's own project is
 *    linked inside acme, juniper's is the one 404 there, and a link outside a workspace is the 409
 *    `workspace_required`.
 *
 * The page with the switch on needs the SPA built with it (VITE_PROJECTS_PER_WORKSPACE=true, fixed for a Vite run),
 * so its offer of a workspace's own projects is held by the page's unit tests (Library.test.tsx), not here.
 *
 * MOCK ONLY: the mock's fictional workspaces and its switch, set back afterwards.
 *
 *   E2E_MOCK=1 E2E_SITE=http://127.0.0.1:<VP> E2E_API=http://127.0.0.1:<MP> E2E_OUT=/tmp/e2e-mock \
 *     npx playwright test -c playwright.config.ts --reporter=line tests/library.spec.ts
 */
import { expect } from '@playwright/test'
import { test } from '../lib/test'
import { apiCall } from '../lib/api'
import { MOCK } from '../lib/env'
import { assertStep, roleOf, site } from '../lib/fixtures'
import { isRecord } from '../lib/guards'

/** = lambda/shared/library_routes.py NOT_IN_A_WORKSPACE. */
const NOT_IN_A_WORKSPACE = 'Linking a library item to a project is not available in a workspace yet.'
/** The mock workspaces' own projects (mock-workspaces.js ACME_PROJECT_ID, JUNIPER_PROJECT_ID). */
const ACME_PROJECT = 'proj_acme_roadmap'
const JUNIPER_PROJECT = 'proj_juniper_maps'

/** A small text item's create body, linked to `projectId` when one is given. */
const itemBody = (title: string, projectId?: string) => ({
  filename: `${title.toLowerCase().replace(/\W+/g, '-')}.md`, content_type: 'text/markdown', bytes: 12, title,
  ...(projectId === undefined ? {} : { project_id: projectId }),
})

/** The created item's id, so the spec deletes what it made. */
function itemIdOf(body: unknown): string | null {
  const item = isRecord(body) ? body['item'] : undefined
  return isRecord(item) && typeof item['item_id'] === 'string' ? item['item_id'] : null
}

test.describe('library', () => {
  test.skip(!MOCK, 'needs the mock\'s fictional workspaces and its switch: dev mock only')
  test.describe.configure({ mode: 'serial' })

  let acme = ''
  const made: Array<{ id: string; workspace?: string }> = []

  test.beforeAll(async () => {
    expect((await apiCall('admin', 'PUT', '/__mock/workspaces', { enabled: true })).status).toBe(200)
    const { body } = await apiCall('admin', 'GET', '/me/workspaces')
    const rows = isRecord(body) && Array.isArray(body['workspaces']) ? body['workspaces'] : []
    const found = rows.find((row: unknown) => isRecord(row) && row['slug'] === 'acme')
    acme = isRecord(found) && typeof found['id'] === 'string' ? found['id'] : ''
    expect(acme).not.toBe('')
  })

  test.afterAll(async () => {
    for (const { id, workspace } of made) {
      await apiCall('admin', 'DELETE', `/projects/library/${id}`, undefined, workspace === undefined ? {} : { workspace })
    }
    await apiCall('admin', 'PUT', '/__mock/workspaces', { enabled: false })
  })

  /** POST /projects/library as the admin (in `workspace` when given), expecting `status`; the item kept for cleanup. */
  async function create(title: string, status: number, options: { projectId?: string; workspace?: string } = {}): Promise<unknown> {
    const answer = await apiCall('admin', 'POST', '/projects/library', itemBody(title, options.projectId), {
      ...(options.workspace === undefined ? {} : { workspace: options.workspace }),
      // A refusal the case means is tagged as expected (trafficTag.ts takes 4xx only).
      ...(status >= 400 ? { expect: [status] } : {}),
    })
    expect(answer.status).toBe(status)
    const id = itemIdOf(answer.body)
    if (id !== null) made.push({ id, ...(options.workspace === undefined ? {} : { workspace: options.workspace }) })
    return answer.body
  }

  test('the page offers its project filter outside a workspace and none inside acme', async ({ page }, testInfo) => {
    await assertStep(page, roleOf(testInfo), 'library-01-project-filter', async () => {
      // Outside a workspace: the mock's workspaces off (with them on, a member of two is asked to choose one first).
      expect((await apiCall('admin', 'PUT', '/__mock/workspaces', { enabled: false })).status).toBe(200)
      await page.goto(site('/library'), { waitUntil: 'domcontentloaded' })
      await expect(page.getByRole('heading', { name: 'Documents library' })).toBeVisible()
      await expect(page.getByRole('combobox', { name: 'Project' })).toBeVisible()
      expect((await apiCall('admin', 'PUT', '/__mock/workspaces', { enabled: true })).status).toBe(200)
      await page.goto(site('/workspace/acme/library'), { waitUntil: 'domcontentloaded' })
      await expect(page.getByRole('heading', { name: 'Documents library' })).toBeVisible()
      await expect(page.getByRole('combobox', { name: 'Tag' })).toBeVisible()
      await expect(page.getByRole('combobox', { name: 'Project' })).toHaveCount(0)
    })
  })

  test('before the switch, a link inside acme is refused by name and an item without one is saved', async () => {
    const refused = await create('Linked in acme', 400, { projectId: ACME_PROJECT, workspace: acme })
    expect(isRecord(refused) ? refused['error'] : undefined).toBe(NOT_IN_A_WORKSPACE)
    await create('Unlinked in acme', 201, { workspace: acme })
    await create('Linked outside', 201, { projectId: ACME_PROJECT })
  })

  test('after the switch, acme links its own project only, and a link outside a workspace is the 409', async () => {
    expect((await apiCall('admin', 'PUT', '/__mock/workspaces', { enabled: true, resolve: true })).status).toBe(200)
    await create('Linked in acme, switched', 201, { projectId: ACME_PROJECT, workspace: acme })
    await create('Juniper\'s project in acme', 404, { projectId: JUNIPER_PROJECT, workspace: acme })
    const outside = await create('Linked outside, switched', 409, { projectId: ACME_PROJECT })
    expect(isRecord(outside) ? outside['code'] : undefined).toBe('workspace_required')
  })
})
