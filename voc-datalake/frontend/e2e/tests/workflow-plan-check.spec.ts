/**
 * The workflow editor draws a flow's plan check (train 61: the feature and bug-hunt-and-fix flows' `check` step, a
 * reviewer judging the planner's plan before any build) as a gate (nodeKinds.ts `KIND_OF_TYPE`), with the plan
 * check's glyph (`ClipboardCheck`: nodeTypeIcons.ts, nodeGlyphs.ts) and its own label in the node, in English and in
 * German; and the server's check of the flow finds it valid (on the dev mock, a step type it did not know was
 * "unknown step type 'plan_check'", which the editor marks on the step).
 *
 * Against the dev mock: its seeded Feature builder workflow (`wf_fe4b1d2c3a5e`) is the shipped bundle's feature flow
 * (templates/orchestration/bundle.json), whose `check` step is a `plan_check`. Reads only (the editor's
 * `POST /workflows/validate` stores nothing).
 */
import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { expect } from '@playwright/test'
import { test } from '../lib/test'
import { MOCK } from '../lib/env'
import { isRecord } from '../lib/guards'
import { assertStep, isApi, jsonOf, roleOf, site } from '../lib/fixtures'

const FEATURE_FLOW_ID = 'wf_fe4b1d2c3a5e'
const HERE = path.dirname(fileURLToPath(import.meta.url))

/** `agents.json` of `locale` at a dotted key (throws when missing, so a renamed key fails loudly). */
function agentsText(locale: string, key: string): string {
  const catalogue: unknown = JSON.parse(fs.readFileSync(path.resolve(HERE, `../../public/locales/${locale}/agents.json`), 'utf8'))
  const value = key.split('.').reduce<unknown>((node, part) => (isRecord(node) ? node[part] : undefined), catalogue)
  if (typeof value !== 'string') throw new Error(`${locale}/agents.json has no string at ${key}`)
  return value
}

test.describe('the workflow editor: a plan check is drawn as a gate', () => {
  test.skip(!MOCK, "the dev mock's seeded Feature builder workflow: mock only")

  test("the feature flow's plan check: a gate with its glyph and label (en)", async ({ page }, testInfo) => {
    const locale = 'en'
    const role = roleOf(testInfo)
    test.skip(role !== 'admin', "the workflow editor is an administrator's")
    await page.addInitScript((lng: string) => window.localStorage.setItem('voc-language', lng), locale)
    await assertStep(page, role, 'workflow-plan-check-01-en', async () => {
      // The editor asks the server only once its own rules pass (useWorkflowEditor.ts): no request means they did not.
      const checked = page.waitForResponse((res) => isApi(res, 'POST', /\/workflows\/validate$/), { timeout: 20_000 })
      await page.goto(site(`/agents/workflows/${FEATURE_FLOW_ID}`), { waitUntil: 'domcontentloaded' })
      const step = page.getByTestId('step-check')
      const [answer] = await Promise.all([checked, expect(step, "the feature flow's check step on the canvas").toBeVisible()])
      expect(answer.status()).toBe(200)
      expect(await jsonOf(answer), "the server's check of the feature flow").toMatchObject({ valid: true, errors: [] })
      await expect(step).toHaveAttribute('data-kind', 'gate')
      await expect(step.locator('svg.lucide-clipboard-check')).toHaveCount(1)
      // In the node itself, not only in its description for assistive tech (beside it in the frame).
      await expect(step.locator('.voc-node-gate')).toContainText(agentsText(locale, 'nodeTypes.plan_check.label'))
    })
  })

  test("the feature flow's plan check: a gate with its glyph and label (de)", async ({ page }, testInfo) => {
    const locale = 'de'
    const role = roleOf(testInfo)
    test.skip(role !== 'admin', "the workflow editor is an administrator's")
    await page.addInitScript((lng: string) => window.localStorage.setItem('voc-language', lng), locale)
    await assertStep(page, role, 'workflow-plan-check-01-de', async () => {
      // The editor asks the server only once its own rules pass (useWorkflowEditor.ts): no request means they did not.
      const checked = page.waitForResponse((res) => isApi(res, 'POST', /\/workflows\/validate$/), { timeout: 20_000 })
      await page.goto(site(`/agents/workflows/${FEATURE_FLOW_ID}`), { waitUntil: 'domcontentloaded' })
      const step = page.getByTestId('step-check')
      const [answer] = await Promise.all([checked, expect(step, "the feature flow's check step on the canvas").toBeVisible()])
      expect(answer.status()).toBe(200)
      expect(await jsonOf(answer), "the server's check of the feature flow").toMatchObject({ valid: true, errors: [] })
      await expect(step).toHaveAttribute('data-kind', 'gate')
      await expect(step.locator('svg.lucide-clipboard-check')).toHaveCount(1)
      // In the node itself, not only in its description for assistive tech (beside it in the frame).
      await expect(step.locator('.voc-node-gate')).toContainText(agentsText(locale, 'nodeTypes.plan_check.label'))
    })
  })
})
