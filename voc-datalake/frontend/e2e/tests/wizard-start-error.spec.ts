/**
 * A refused PRD / PR-FAQ start says why, and the retry asks only for what was refused.
 *
 * The wizard used to stop its spinner and say nothing when the API refused a start. With both
 * types asked for and the PRD refused (a 400 with a reason, answered in the browser by this
 * spec, so the mock starts the PR/FAQ as usual), the dialog names the PRD with the server's
 * reason, says the PR/FAQ is running, and stays open on its final step. Generate again then
 * asks for the PRD only, and the wizard closes.
 *
 * Mock only: it starts generation jobs on the mock's project (production stays read-only).
 */
import { expect, type Page, type Request, type Route } from '@playwright/test'
import { test } from '../lib/test'
import { MOCK } from '../lib/env'
import { roleOf, runStep, settle, site } from '../lib/fixtures'
import { withoutInjected, type InjectionSpec } from '../lib/inject'

const PROJECT = 'proj_1'
const REASON = 'The project has no feedback in this window'
/** Wizards.tsx's DocWizard renames its dialog as types are toggled. */
const DOC_DIALOG = /^Generate (PRD \+ PR\/FAQ|PR\/FAQ|PRD)$/
/** The wizard's steps before its final one, with a margin: the walk to it never clicks Next more than this. */
const MAX_STEPS = 5
/** The document start's path, for the refusal; REFUSED keeps it out of the step's problems should judge() ever
 *  count a 4xx (today it reports 5xx and failed requests only). */
const START_PATH = new RegExp(`/projects/${PROJECT}/document$`)
const REFUSED: InjectionSpec = { method: 'POST', path: START_PATH, failure: { status: 400 } }

/** The doc_type of a document start (undefined for any other request). */
function startedType(request: Request): string | undefined {
  if (request.method() !== 'POST' || !START_PATH.test(new URL(request.url()).pathname)) return undefined
  const body: unknown = request.postDataJSON()
  return typeof body === 'object' && body !== null && 'doc_type' in body ? String(body.doc_type) : undefined
}

/** Refuses the PRD's start with REASON; every other request goes on to the mock. */
async function refusePrd(route: Route): Promise<void> {
  if (startedType(route.request()) !== 'prd') {
    await route.fallback()
    return
  }
  // The API's refusal body (lambda/shared/exceptions.py ApiError): `error` holds the reason.
  await route.fulfill({ status: 400, contentType: 'application/json', body: JSON.stringify({ success: false, error: REASON }) })
}

/** The overview's PRD / PR-FAQ card opened, both types ticked and the brief typed, at the final step. */
async function openWizardForBoth(page: Page) {
  await page.goto(site(`/projects/${PROJECT}`), { waitUntil: 'domcontentloaded' })
  await settle(page, 800)
  // The overview's card titled "Generate PRD / PR/FAQ" (the innermost element holding it and its button).
  const generate = page.getByRole('button', { name: /configure & generate/i })
  const card = page.locator('div').filter({ has: page.getByText(/Generate PRD \/ PR\/FAQ/) }).filter({ has: generate }).last()
  await card.getByRole('button', { name: /configure & generate/i }).click()
  const dialog = page.getByRole('dialog', { name: DOC_DIALOG })
  await expect(dialog).toBeVisible()
  for (let step = 0; step < MAX_STEPS && await dialog.getByText(/document type/i).count() === 0; step += 1) {
    await dialog.getByRole('button', { name: /next/i }).click()
  }
  await expect(dialog.getByText(/document type/i).first()).toBeVisible()
  // The PR/FAQ is ticked by default; the PRD is added, so both are asked for.
  await dialog.getByRole('button', { name: /^PRD/ }).click()
  await expect(dialog.getByRole('button', { name: /^PRD/ })).toHaveAttribute('aria-pressed', 'true')
  await expect(dialog.getByRole('button', { name: /^PR\/FAQ/ })).toHaveAttribute('aria-pressed', 'true')
  await dialog.getByRole('textbox', { name: /feature\/product title/i }).fill(`Start error e2e ${String(Date.now())}`)
  await dialog.getByRole('textbox', { name: /feature description/i }).fill('Pay in one tap')
  return dialog
}

test.describe('the PRD / PR-FAQ wizard on a refused start', () => {
  test.skip(!MOCK, 'starts generation jobs on the mock project: mock only')

  test('names the refused type with its reason, stays open, and retries only that type', async ({ page }, testInfo) => {
    test.skip(roleOf(testInfo) !== 'admin', 'the starts run as the admin editor')
    const starts: string[] = []
    page.on('request', (request) => {
      const type = startedType(request)
      if (type !== undefined) starts.push(type)
    })
    await page.route(START_PATH, refusePrd)

    const { record, problems } = await runStep({
      page, role: 'admin', theme: 'dark', step: 'wizard-start-error', action: async () => {
        const dialog = await openWizardForBoth(page)
        await dialog.getByRole('button', { name: /^generate prd \+ pr\/faq/i }).click()

        const alert = dialog.getByRole('alert')
        await expect(alert).toContainText(`PRD wasn't started: ${REASON}`)
        await expect(alert).toContainText('PR/FAQ started and is running.')
        await expect(dialog).toBeVisible()
        expect([...starts].sort()).toStrictEqual(['prd', 'prfaq'])

        await page.unroute(START_PATH, refusePrd)
        starts.length = 0
        await dialog.getByRole('button', { name: /^generate prd \+ pr\/faq/i }).click()
        await expect(dialog).toBeHidden()
        expect(starts).toStrictEqual(['prd'])
      },
    })
    expect(withoutInjected(problems, REFUSED), `wizard-start-error: ${record.screenshot ?? ''}`).toStrictEqual([])
  })
})
