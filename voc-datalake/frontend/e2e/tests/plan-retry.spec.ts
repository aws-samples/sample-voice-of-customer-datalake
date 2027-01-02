/**
 * A plan step that failed pauses on its one retry instead of ending the plan ((B) slice 3, docs/assistant-plan-mode.md
 * "Failure, cancel and delete"), against the dev mock (mock-plans.js: `pl_0a1b2c3d4e5f`, whose first step fails once):
 *
 * 1. The Agents page's plan list, the plan opened: its first step shows its error and the retry card ("This step
 *    failed. Run it again?", what it runs again, Retry step / Don't retry); the step after it is still pending.
 * 2. Retry step: the step runs again, the step after it runs, and the plan completes.
 *
 * MOCK ONLY (a deployment's plan runs a real step; plan mode on a deployment is COVERAGE.md's opt-in row). Serial:
 * step 2 retries what step 1 showed, and the mock keeps the plan's state for the life of its process, so a second run
 * needs a fresh mock (as every run of scripts/mock-e2e.sh starts one).
 */
import { expect, type Locator, type Page } from '@playwright/test'
import { test } from '../lib/test'
import { MOCK } from '../lib/env'
import { assertStep, roleOf, settle, site } from '../lib/fixtures'

const PLAN = 'pl_0a1b2c3d4e5f'
const ERROR = 'The projects service did not answer in time.'
// The progress view polls every 5 s and the mock moves the plan one step a poll.
const POLLS = { timeout: 45_000 }

async function openPlan(page: Page): Promise<Locator> {
  // (the plans sit under Runs for an administrator with the engineering agents on, else under Automations; a tab this
  // person does not have shows Automations, so /agents/runs lists them either way)
  await page.goto(site('/agents/runs'), { waitUntil: 'domcontentloaded' })
  await settle(page, 600)
  const row = page.getByTestId(`plan-row-${PLAN}`)
  await row.getByRole('button', { name: /Acme: open the loyalty research project/ }).click()
  return row
}

test.describe.serial('a failed plan step offers one retry', () => {
  // (no Playwright retry: the mock plan fails once per mock process, so a rerun needs a fresh mock, not a retry)
  test.describe.configure({ retries: 0 })
  test.skip(!MOCK, 'the mock plan fails on purpose: dev mock only')

  test('the failed step says why and offers its retry; the steps after it wait', async ({ page }, testInfo) => {
    const role = roleOf(testInfo)
    test.skip(role !== 'admin', 'the mock runs as the admin')
    const row = await openPlan(page)
    await assertStep(page, role, 'plan-retry-01-offered', async () => {
      const card = row.getByTestId('plan-step-approval')
      await expect(card.getByText('This step failed. Run it again?')).toBeVisible(POLLS)
      await expect(row.getByTestId('plan-progress-step-s1').getByText(ERROR)).toBeVisible()
      await expect(card.getByTestId('field-name')).toHaveText(/Acme loyalty/)
      await expect(card.getByRole('button', { name: 'Don’t retry' })).toBeEnabled()
      await expect(row.getByTestId('plan-progress-step-s2')).toHaveAttribute('data-status', 'pending')
    })
  })

  test('Retry runs the step again and the plan goes on to the end', async ({ page }, testInfo) => {
    const role = roleOf(testInfo)
    test.skip(role !== 'admin', 'the mock runs as the admin')
    const row = await openPlan(page)
    await assertStep(page, role, 'plan-retry-02-retried', async () => {
      await row.getByRole('button', { name: 'Retry step' }).click(POLLS)
      await expect(row.getByTestId('plan-progress-step-s1')).toHaveAttribute('data-status', 'done', POLLS)
      await expect(row.getByTestId('plan-progress-step-s2')).toHaveAttribute('data-status', 'done', POLLS)
      await expect(row.getByTestId('plan-progress-step-s1').getByText(ERROR)).toHaveCount(0)
    })
  })
})
