/**
 * A persona whose avatar couldn't be made says so and offers Regenerate (7.627.00, the owner's item 1).
 *
 * The generation stores `avatar_failed` on a persona it left without an avatar (lambda/api/projects.py
 * `_record_avatar`); the persona's header then says "The avatar couldn't be made." and, for an editor, offers a
 * Regenerate button that asks first, as the header's icon does. The dev mock draws no avatars at generation, so
 * this spec answers the mock project's `GET /projects/proj_1` in the browser with one persona so marked (and, for
 * the viewer, with a viewer's access: the mock's caller is always the admin). The Regenerate itself is the mock's
 * own regenerate-avatar job; once it has made an avatar the mark is no longer added, as a regenerate that succeeds
 * removes it.
 *
 * Mock only: it regenerates an avatar on the mock's project (production stays read-only).
 */
import { expect, type Page, type Route } from '@playwright/test'
import { test } from '../lib/test'
import { MOCK } from '../lib/env'
import { dialogNamed } from '../lib/dialogs'
import { isApi, roleOf, runStep, settle, site } from '../lib/fixtures'
import { isRecord } from '../lib/guards'

const PROJECT = 'proj_1'
/** The mock project's persona no other spec reads. */
const PERSONA = { id: 'persona_2', name: 'Value-Hunter Victor' }
const PROJECT_PATH = new RegExp(`^/projects/${PROJECT}$`)
const NOTE = "The avatar couldn't be made."
const VIEWER_ACCESS = { role: 'viewer', can_view: true, can_edit: false, can_manage: false }

/** Answers the project's reads with PERSONA marked not made, until `made()`; as a viewer when `viewer`. */
async function markNotMade(page: Page, { viewer, made }: { viewer: boolean; made: () => boolean }): Promise<void> {
  await page.route((url) => PROJECT_PATH.test(url.pathname), async (route: Route) => {
    if (!isApi(route.request(), 'GET', PROJECT_PATH)) {
      await route.fallback()
      return
    }
    const response = await route.fetch()
    const body: unknown = await response.json()
    if (isRecord(body)) {
      const personas = Array.isArray(body['personas']) ? body['personas'] : []
      const persona: unknown = personas.find((p: unknown) => isRecord(p) && p['persona_id'] === PERSONA.id)
      if (isRecord(persona) && !made()) {
        delete persona['avatar_url']
        persona['avatar_failed'] = true
      }
      const project: unknown = body['project']
      if (viewer && isRecord(project)) project['access'] = VIEWER_ACCESS
    }
    await route.fulfill({ response, json: body })
  })
}

/** The persona header's note (its text, then an editor's Regenerate button). */
const noteOf = (page: Page) => page.getByRole('status').filter({ hasText: NOTE })

/** The project's Personas tab with PERSONA's detail open. */
async function openPersona(page: Page): Promise<void> {
  await page.goto(site(`/projects/${PROJECT}/personas`), { waitUntil: 'domcontentloaded' })
  await settle(page, 500)
  await page.getByRole('button', { name: PERSONA.name, exact: true })
    .filter({ has: page.getByTestId('persona-list-name') }).click()
  await expect(page.getByRole('heading', { name: PERSONA.name }).first()).toBeVisible()
}

test.describe('a persona whose avatar could not be made', () => {
  test.skip(!MOCK, 'regenerates an avatar on the mock project: mock only')

  test('a viewer reads the note without the Regenerate button', async ({ page }, testInfo) => {
    test.skip(roleOf(testInfo) !== 'admin', 'the mock runs as the admin; the viewer is its access answered here')
    await markNotMade(page, { viewer: true, made: () => false })
    const { record, problems } = await runStep({
      page, role: 'admin', theme: 'dark', step: 'persona-avatar-not-made-viewer', action: async () => {
        await openPersona(page)
        await expect(noteOf(page)).toBeVisible()
        await expect(page.getByRole('button', { name: 'Regenerate', exact: true })).toHaveCount(0)
        // The header's Regenerate avatar is an item of the ⋯ menu, which a viewer is not offered (rule 10).
        await expect(page.getByRole('button', { name: /^More actions for / })).toHaveCount(0)
      },
    })
    expect(problems, `persona-avatar-not-made-viewer: ${record.screenshot ?? ''}`).toStrictEqual([])
  })

  test('an editor is offered Regenerate, which asks first, and the note goes once the avatar is made', async ({ page }, testInfo) => {
    test.skip(roleOf(testInfo) !== 'admin', 'regenerating an avatar is the admin editor\'s write')
    let regenerated = false
    page.on('requestfinished', (request) => {
      if (isApi(request, 'POST', new RegExp(`/personas/${PERSONA.id}/regenerate-avatar$`))) regenerated = true
    })
    await markNotMade(page, { viewer: false, made: () => regenerated })
    const { record, problems } = await runStep({
      page, role: 'admin', theme: 'dark', step: 'persona-avatar-not-made-regenerate', action: async () => {
        await openPersona(page)
        await expect(noteOf(page)).toBeVisible()
        await page.getByRole('button', { name: 'Regenerate', exact: true }).click()
        const confirm = dialogNamed(page, 'Create a new avatar?')
        await expect(confirm).toBeVisible()
        expect(regenerated, 'nothing is generated before the confirm').toBe(false)
        await confirm.getByRole('button', { name: 'Regenerate avatar', exact: true }).click()
        await expect(page.getByTestId('persona-avatar').first()).toBeVisible({ timeout: 30_000 })
        await expect(noteOf(page)).toHaveCount(0)
        expect(regenerated, 'the mock\'s regenerate-avatar ran').toBe(true)
      },
    })
    expect(problems, `persona-avatar-not-made-regenerate: ${record.screenshot ?? ''}`).toStrictEqual([])
  })
})
