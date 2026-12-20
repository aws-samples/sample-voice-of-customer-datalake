/**
 * 7.622.00: Remix Documents says the merge it will run. A merge reads only the personas and documents ticked
 * (lambda/jobs/document_merger), so its persona step reads "Only the personas you select are used" and, with no
 * document ticked, its summary reads "Documents: None selected" beside the two-document rule. The research wizard's
 * persona step, where none ticked means every persona, still reads "Leave empty to use all personas".
 *
 * Mock only: it reads the mock project's personas and documents; nothing is started or saved.
 */
import { expect, type Locator, type Page } from '@playwright/test'
import { test } from '../lib/test'
import { MOCK } from '../lib/env'
import { roleOf, runStep, settle, site } from '../lib/fixtures'
import { dialogNamed } from '../lib/dialogs'

const PROJECT = 'proj_1'
/** More Next presses than any wizard has steps: the walk to a step never clicks Next more than this. */
const MAX_STEPS = 5

/** The project's Overview, its card's `button` pressed; the wizard's dialog, by its title. */
async function openFromOverview(page: Page, button: RegExp, title: string): Promise<Locator> {
  await page.goto(site(`/projects/${PROJECT}`), { waitUntil: 'domcontentloaded' })
  await settle(page, 800)
  await page.getByRole('button', { name: button }).click()
  const dialog = dialogNamed(page, title)
  await expect(dialog).toBeVisible()
  return dialog
}

/** Next until `marker` is on screen (at most MAX_STEPS presses), then `marker` is expected visible. */
async function nextUntil(dialog: Locator, marker: Locator): Promise<void> {
  for (let step = 0; step < MAX_STEPS && await marker.count() === 0; step += 1) {
    await dialog.getByRole('button', { name: /^next$/i }).click()
  }
  await expect(marker.first()).toBeVisible()
}

test.describe('Remix Documents says the merge it runs', () => {
  test.skip(!MOCK, "reads the mock project's personas and documents: mock only")

  test('the persona step and the summary list only what is ticked; research keeps none = all', async ({ page }, testInfo) => {
    test.skip(roleOf(testInfo) !== 'admin', 'the wizards open for the admin editor')

    const { record, problems } = await runStep({
      page, role: 'admin', theme: 'dark', step: 'merge-wizard-states', action: async () => {
        const merge = await openFromOverview(page, /select & remix/i, 'Remix Documents')
        await merge.getByRole('checkbox', { name: /include user personas/i }).check()
        await nextUntil(merge, merge.getByText('Select Personas'))
        await expect(merge.getByText('Only the personas you select are used')).toBeVisible()
        await expect(merge.getByText('Leave empty to use all personas')).toHaveCount(0)

        await nextUntil(merge, merge.getByText(/remix instructions/i))
        await expect(merge.getByText('Documents:').locator('xpath=..')).toHaveText(/^Documents:\s*None selected$/)
        await expect(merge.getByText('Select at least 2 documents to remix.')).toBeVisible()
        await merge.getByRole('button', { name: 'Close wizard', exact: true }).click()
        await expect(merge).toBeHidden()

        const research = await openFromOverview(page, /run research/i, 'Run Research')
        await nextUntil(research, research.getByText('Select Personas'))
        await expect(research.getByText('Leave empty to use all personas')).toBeVisible()
      },
    })
    expect(problems, `merge-wizard-states: ${record.screenshot ?? ''}`).toStrictEqual([])
  })
})
