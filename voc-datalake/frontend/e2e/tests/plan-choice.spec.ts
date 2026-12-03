/**
 * A choosing step's result says which approved option it picked, that option's text as approved, and why ((B) slice 4
 * part 3, docs/assistant-plan-mode.md), against the dev mock (mock-plans.js: `pl_c0ffee0c4a1d`, whose one step picks
 * between two approved feature ideas and takes the first):
 *
 * 1. The Agents page's plan list, the plan opened: once its step is done, its result labels the pick ("Picked option":
 *    tracking), the approved text ("Feature idea": the tracking idea, word for word) and the reason ("Why"), each as
 *    written; the option not picked is not shown.
 *
 * The plan card's list of the approved options (before approval, in the chat) is pinned by PlanChoiceCard.test.tsx:
 * the dev mock's chat proposes no plan. MOCK ONLY (a deployment's choosing step makes a real model call).
 */
import { expect } from '@playwright/test'
import { test } from '../lib/test'
import { MOCK } from '../lib/env'
import { assertStep, roleOf, settle, site } from '../lib/fixtures'

const PLAN = 'pl_c0ffee0c4a1d'
const PICKED_TEXT = 'Live order tracking from the warehouse to the door.'
const REASON = 'Most reviews ask where their order is; none ask for points.'
// The progress view polls every 5 s and the mock moves the plan one step a poll.
const POLLS = { timeout: 45_000 }

test.describe('a choosing plan step', () => {
  test.skip(!MOCK, 'the mock plan picks without a model: dev mock only')

  test('its result names the approved option it picked, its text as approved, and why', async ({ page }, testInfo) => {
    const role = roleOf(testInfo)
    test.skip(role !== 'admin', 'the mock runs as the admin')
    // (the plans sit under Runs for an administrator with the engineering agents on, else under Automations; /agents/runs
    // lists them either way)
    await page.goto(site('/agents/runs'), { waitUntil: 'domcontentloaded' })
    await settle(page, 600)
    const row = page.getByTestId(`plan-row-${PLAN}`)
    await row.getByRole('button', { name: /Acme: pick the feature idea the reviews back/ }).click()
    await assertStep(page, role, 'plan-choice-01-picked', async () => {
      const step = row.getByTestId('plan-progress-step-s1')
      await expect(step).toHaveAttribute('data-status', 'done', POLLS)
      const result = step.getByTestId('plan-step-result')
      await expect(result.getByTestId('plan-step-result-label')).toHaveText(['Picked option', 'Feature idea', 'Why'])
      await expect(result.getByText('tracking', { exact: true })).toBeVisible()
      await expect(result.getByText(PICKED_TEXT, { exact: true })).toBeVisible()
      await expect(result.getByText(REASON, { exact: true })).toBeVisible()
      await expect(result.getByText('A points scheme for repeat orders.')).toHaveCount(0)
    })
  })
})
