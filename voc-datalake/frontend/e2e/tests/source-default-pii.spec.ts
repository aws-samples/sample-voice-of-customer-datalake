/**
 * 7.122.00 — redact by default (docs/source-policies.md): Administration → Privacy & access → Source policies →
 * Sources without a profile, and the form builder's notice on a contact question while the forms source redacts.
 *
 * Under the dev mock (`E2E_MOCK=1`, mock-dimensions.js, which starts as a deployment made before 7.122.00: no stored
 * `default_pii`): the page shows Keep as received with the hint that new deployments redact by default; a profile
 * added there starts at Redact; the default is switched to Redact and the Feedback form source's own profile to Redact
 * too, Support tickets' retention gets its legal basis (the mock's profile was saved before 6.00.00 without one, which
 * blocks a save), and one Save sends them (the PUT carries `default_pii: "redact"`); after a reload the default reads
 * as saved, without the hint. Then the mock's NPS form (`fv2_nps`), whose last question asks for a name and an email,
 * shows the notice that contact answers will not be kept as typed, linking to Source policies.
 *
 * MOCK ONLY: the write changes a deployment's privacy setting for every source without a profile, which a production
 * run must never do to a live deployment (and could not undo exactly: the stored default stays saved). The spec
 * changes the mock's state for the rest of the run, so it runs once, as the admin.
 *
 * Mock run (from voc-datalake/frontend/e2e, mock + vite on your own ports):
 *   E2E_MOCK=1 E2E_SITE=http://127.0.0.1:<VP> E2E_API=http://127.0.0.1:<MP> E2E_OUT=/tmp/e2e-mock \
 *     npx playwright test -c playwright.config.ts --project=admin --reporter=line tests/source-default-pii.spec.ts
 */
import { expect, type Page } from '@playwright/test'
import { test } from '../lib/test'
import { MOCK, appPath } from '../lib/env'
import { assertStep, isApi, roleOf, settle, site } from '../lib/fixtures'

const POLICIES_PATH = '/admin/access/policies'
const NEW_SOURCE = 'e2e_default_pii'
const LEGACY_HINT = /created before privacy by default.*New deployments redact by default; switch this deployment's default/
const CONTACT_NOTICE = /Contact answers will not be kept as typed/

const defaultField = (page: Page) => page.getByRole('group', { name: 'Sources without a profile' })
const profile = (page: Page, name: string) => page.getByRole('region', { name, exact: true })

async function openPolicies(page: Page): Promise<void> {
  await page.goto(site(POLICIES_PATH), { waitUntil: 'domcontentloaded' })
  await settle(page, 500)
  await expect(defaultField(page)).toBeVisible()
}

test.describe('sources without a profile: redact by default', () => {
  test('mock: the legacy hint, Add at Redact, switch the default, save, reload; the contact notice', async ({ page }, testInfo) => {
    test.skip(!MOCK, "mock only: the save changes a deployment's privacy default, never done to a live deployment")
    test.skip(roleOf(testInfo) !== 'admin', 'the admin edits the source policies (once: the save changes the mock for the run)')
    await assertStep(page, 'admin', 'source-default-pii', async () => {
      await openPolicies(page)
      const field = defaultField(page)
      await expect(field.getByRole('radio', { name: 'Keep as received' })).toBeChecked()
      await expect(field.getByRole('note')).toHaveText(LEGACY_HINT)

      // A profile added now starts at Redact (the server's rule while no default is saved).
      await page.getByLabel('Add a source profile').fill(NEW_SOURCE)
      await page.getByLabel('Add a source profile').press('Enter')
      await expect(page.getByLabel('Personal data').last()).toHaveValue('redact')

      await field.getByRole('radio', { name: 'Redact' }).check()
      await profile(page, 'Feedback forms').getByLabel('Personal data').selectOption('redact')
      await profile(page, 'Support tickets').getByLabel('Legal basis').fill('Retention agreed with the ticketing vendor, 12 months (e2e)')

      const saved = page.waitForRequest((r) => isApi(r, 'PUT', /\/settings\/sources$/))
      const answered = page.waitForResponse((r) => isApi(r, 'PUT', /\/settings\/sources$/))
      await page.getByRole('button', { name: 'Save', exact: true }).click()
      const body: unknown = (await saved).postDataJSON()
      expect(body, 'PUT /settings/sources body').toMatchObject({ default_pii: 'redact' })
      expect(body, 'the new profile at Redact, the forms source at Redact').toMatchObject({
        sources: expect.arrayContaining([
          expect.objectContaining({ id: NEW_SOURCE, pii: 'redact' }),
          expect.objectContaining({ id: 'feedback_form', pii: 'redact' }),
        ]),
      })
      expect((await answered).status(), 'PUT /settings/sources').toBe(200)

      await page.reload({ waitUntil: 'domcontentloaded' })
      await settle(page, 500)
      await expect(defaultField(page).getByRole('radio', { name: 'Redact' })).toBeChecked()
      await expect(defaultField(page).getByRole('note')).toHaveCount(0)
      await expect(page.getByText(LEGACY_HINT)).toHaveCount(0)

      // The owner's step: a form asking a contact question, while the forms source redacts.
      await page.goto(site('/feedback-forms/fv2_nps/questions/q_contact'), { waitUntil: 'domcontentloaded' })
      await settle(page, 500)
      await expect(page.getByRole('switch', { name: 'Show Email' })).toBeVisible()
      const notice = page.getByRole('note').filter({ hasText: CONTACT_NOTICE })
      await expect(notice).toContainText('names are dropped and emails replaced')
      await expect(notice.getByRole('link', { name: "Change the forms' personal data policy" })).toHaveAttribute('href', appPath(POLICIES_PATH))
    })
  })
})
