/**
 * The Documents Library and the projects' switch (docs/documents-library.md, docs/multi-workspace.md "3h, the switch"),
 * through the page, against the dev mock's workspaces (mock-workspaces.js: the caller is an admin of Acme Outfitters,
 * slug acme, whose own project is proj_acme_roadmap, "Trail gear roadmap"; juniper's is another):
 *
 * 1. Outside a workspace the Library page offers its project filter; inside acme it offers none (before the switch,
 *    a workspace's library takes no project link: frontend/src/workspace/projectLinks.ts `projectsLinkable`).
 * 2. Before the switch, an item edited in acme offers no project field, and the edit saves.
 * 3. After the switch (`@switched`: the mock e2e's second pass, the SPA built with VITE_PROJECTS_PER_WORKSPACE=true,
 *    scripts/mock-e2e.sh; the mock's own switch `PUT /__mock/workspaces {"resolve": true}`), acme's item offers acme's
 *    own project only and the link saves; outside a workspace no project is offered.
 *
 * MOCK ONLY: the mock's fictional workspaces and its switch, set back afterwards. The seeded "Pricing FAQ" keeps the
 * edits (the mock's library lives for its process).
 *
 *   E2E_MOCK=1 E2E_SITE=http://127.0.0.1:<VP> E2E_API=http://127.0.0.1:<MP> E2E_OUT=/tmp/e2e-mock \
 *     npx playwright test -c playwright.config.ts --reporter=line --grep-invert '@switched( |$)' tests/library.spec.ts
 *
 * Case 3 by hand: the same, against a Vite started with VITE_PROJECTS_PER_WORKSPACE=true, with
 * `--grep '@switched( |$)'` (the e2e README's mock section; scripts/mock-e2e.sh runs both passes).
 */
import { expect, type Locator, type Page } from '@playwright/test'
import { test } from '../lib/test'
import { apiCall } from '../lib/api'
import { MOCK } from '../lib/env'
import { assertStep, roleOf, site } from '../lib/fixtures'
import { isRecord } from '../lib/guards'

/** Acme's own project (mock-workspaces.js ACME_PROJECT_ID) and its name. */
const ACME_PROJECT = 'proj_acme_roadmap'
const ACME_PROJECT_NAME = 'Trail gear roadmap'
/** A seeded library item (mock-library.js) the cases edit. */
const SEEDED = 'Pricing FAQ'

test.describe('library', () => {
  test.skip(!MOCK, 'needs the mock\'s fictional workspaces and its switch: dev mock only')
  test.describe.configure({ mode: 'serial' })

  let acme = ''

  test.beforeAll(async () => {
    expect((await apiCall('admin', 'PUT', '/__mock/workspaces', { enabled: true })).status).toBe(200)
    const { body } = await apiCall('admin', 'GET', '/me/workspaces')
    const rows = isRecord(body) && Array.isArray(body['workspaces']) ? body['workspaces'] : []
    const found = rows.find((row: unknown) => isRecord(row) && row['slug'] === 'acme')
    acme = isRecord(found) && typeof found['id'] === 'string' ? found['id'] : ''
    expect(acme).not.toBe('')
  })

  test.afterAll(async () => {
    // The seeded item unlinked again (the mock's library lives for its process): a later run starts from it as seeded.
    const item = await itemInAcme(SEEDED)
    if (typeof item['item_id'] === 'string' && typeof item['project_id'] === 'string') {
      await apiCall('admin', 'PUT', `/projects/library/${item['item_id']}`,
        { expected_version: item['version'], project_id: '' }, { workspace: acme })
    }
    await apiCall('admin', 'PUT', '/__mock/workspaces', { enabled: false })
  })

  /** The library item titled ``title`` as the library API answers it, asked with acme's id (the mock keeps one
   *  library for every scope, so this reads the item back, not where it lives). */
  async function itemInAcme(title: string): Promise<Record<string, unknown>> {
    const { body } = await apiCall('admin', 'GET', `/projects/library?q=${encodeURIComponent(title)}`, undefined,
      { workspace: acme })
    const items = isRecord(body) && Array.isArray(body['items']) ? body['items'] : []
    const found = items.find((item: unknown) => isRecord(item) && item['title'] === title)
    return isRecord(found) ? found : {}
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

  test('before the switch, an item edited in acme offers no project and saves', async ({ page }, testInfo) => {
    await assertStep(page, roleOf(testInfo), 'library-02-edit-before-switch', async () => {
      const editor = await openEditor(page, SEEDED)
      await expect(editor.getByRole('combobox', { name: 'Project' })).toHaveCount(0)
      // (a value of this run's own: a mock that lives on keeps an earlier run's edit, which must not pass for this one)
      const source = `Edited in acme before the switch, run ${String(Date.now())}`
      await editor.getByRole('textbox', { name: 'Source' }).fill(source)
      await editor.getByRole('button', { name: 'Save' }).click()
      await expect.poll(async () => (await itemInAcme(SEEDED))['source']).toBe(source)
    })
  })

  test('after the switch, acme links an item to its own project only, and outside a workspace none is offered', {
    tag: '@switched',
  }, async ({ page }, testInfo) => {
    await assertStep(page, roleOf(testInfo), 'library-03-link-after-switch', async () => {
      expect((await apiCall('admin', 'PUT', '/__mock/workspaces', { enabled: true, resolve: true })).status).toBe(200)
      // Unlinked first (a mock that lives on keeps an earlier run's link, which must not pass for this one's).
      const first = await openEditor(page, SEEDED)
      const field = first.getByRole('combobox', { name: 'Project' })
      await expect(field.getByRole('option')).toHaveText(['No project', ACME_PROJECT_NAME])
      await field.selectOption({ label: 'No project' })
      await first.getByRole('button', { name: 'Save' }).click()
      await expect.poll(async () => (await itemInAcme(SEEDED))['project_id'] ?? null).toBeNull()
      const editor = await openEditor(page, SEEDED)
      await editor.getByRole('combobox', { name: 'Project' }).selectOption({ label: ACME_PROJECT_NAME })
      await editor.getByRole('button', { name: 'Save' }).click()
      await expect.poll(async () => (await itemInAcme(SEEDED))['project_id']).toBe(ACME_PROJECT)
      // Outside a workspace (the mock's workspaces off): no project is offered, in the filter or the item's editor.
      expect((await apiCall('admin', 'PUT', '/__mock/workspaces', { enabled: false })).status).toBe(200)
      const outside = await openEditor(page, SEEDED, '/library')
      await expect(outside).toBeVisible()
      await expect(page.getByRole('combobox', { name: 'Project' })).toHaveCount(0)
    })
  })
})

/** The drawer's editor of the seeded item ``title`` on a Library page (acme's by default). */
async function openEditor(page: Page, title: string, path = '/workspace/acme/library'): Promise<Locator> {
  await page.goto(site(path), { waitUntil: 'domcontentloaded' })
  await page.getByRole('button', { name: new RegExp(title) }).click()
  const drawer = page.getByRole('dialog', { name: title })
  await drawer.getByRole('button', { name: 'Edit details' }).click()
  return drawer.getByRole('form', { name: "Edit the item's details" })
}
