/**
 * 7.616.00 (Use Fable for the judgement seats): in Agents → Registry a deployment administrator's switch, off by default.
 * The six judgement seats run Opus 5.5; turned on, each native seat's line says it runs Fable 5.2 where the account's
 * recorded data retention mode is aws_review, and that it keeps its model, with the held sentence and the mode, where it
 * is not (the dev mock records `inherit`; `PUT /__mock/fable-retention` records another).
 *
 * Changes the mock's setting and recorded mode, both put back after (off, `inherit`). The Registry needs the engineering
 * module: Vite runs with VITE_ENABLE_ENGINEERING=true (the e2e README's mock commands); without it the spec FAILS.
 */
import { expect, type Page } from '@playwright/test'
import { test } from '../lib/test'
import { MOCK } from '../lib/env'
import { apiCall } from '../lib/api'
import { assertStep, roleOf, settle, site } from '../lib/fixtures'

const SEATS = ['commit-reviewer', 'coordinator', 'final-go', 'hunter', 'plan-reviewer', 'pr-reviewer']
const NATIVE = 'runs Fable 5.2 on the native harness'
const held = (mode: string) => "keeps its model: Fable needs this account's Bedrock data retention set to aws_review "
  + '(Agent orchestration → Automations → Set up or Change setup… → Before it can run), or choose another model; '
  + `recorded as ${mode} at the last deploy.`

async function recordMode(mode: string): Promise<void> {
  expect((await apiCall('admin', 'PUT', '/__mock/fable-retention', { mode })).status).toBe(200)
}

/** The setting's section in the Registry, opened afresh. */
async function setting(page: Page) {
  await page.goto(site('/agents/registry'), { waitUntil: 'domcontentloaded' })
  await settle(page, 600)
  const section = page.getByRole('region', { name: 'Fable for the judgement seats' })
  const off = page.getByText('The Registry is for administrators, where the engineering agents are on.')
  await expect(section.or(off).first()).toBeVisible()
  expect(await off.isVisible(), 'engineering mock not enabled: start Vite with VITE_ENABLE_ENGINEERING=true').toBe(false)
  return section
}

/** Each judgement seat's line in the section. */
const seatLines = (section: ReturnType<Page['getByRole']>) =>
  SEATS.map((seat) => section.getByRole('list', { name: 'What it does for each seat' }).getByRole('listitem')
    .filter({ hasText: seat }))

test.describe('Fable for the judgement seats', () => {
  test.skip(!MOCK, "the dev mock's setting and recorded mode: mock only")
  test.describe.configure({ mode: 'serial' })
  test.afterEach(async () => {
    expect((await apiCall('admin', 'PUT', '/agents/engineering/judgement-fable', { on: false })).status).toBe(200)
    await recordMode('inherit')
  })

  test('off by default; on, a seat runs Fable 5.2 at aws_review and keeps Opus 5.5 with why elsewhere', async ({ page }, testInfo) => {
    const role = roleOf(testInfo)
    test.skip(role !== 'admin', "the Registry's settings are a deployment administrator's")
    await recordMode('inherit')
    const section = await setting(page)
    const toggle = section.getByRole('switch', { name: 'Use Fable for the judgement seats' })
    await assertStep(page, role, 'judgement-fable-01-off', async () => {
      await expect(toggle).not.toBeChecked()
      await expect(section.getByText(/run Opus 5\.5\. Turned on, they run Fable 5\.2 instead/)).toBeVisible()
      await expect(section.getByText(/^Turned on by/)).toHaveCount(0)
    })

    await toggle.press('Space')
    await assertStep(page, role, 'judgement-fable-02-on-inherit', async () => {
      await expect(toggle).toBeChecked()
      await expect(section.getByText(/^Turned on by admin-demo on /)).toBeVisible()
      for (const line of seatLines(section)) {
        await expect(line).toContainText(held('inherit'))
        await expect(line).not.toContainText(NATIVE)
      }
    })

    await recordMode('aws_review')
    const open = await setting(page)
    await assertStep(page, role, 'judgement-fable-03-on-aws-review', async () => {
      await expect(open.getByRole('switch', { name: 'Use Fable for the judgement seats' })).toBeChecked()
      for (const line of seatLines(open)) {
        await expect(line).toContainText(NATIVE)
        await expect(line).not.toContainText('keeps its model')
      }
    })
  })
})
