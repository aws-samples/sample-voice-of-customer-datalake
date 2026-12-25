/**
 * 8.00.00 (every feature per workspace): the owner's request (import reviews, make a project for the top issue) is one
 * plan card with the project's create on it, asked outside a workspace and from one (Acme Outfitters) alike, and no
 * sentence says the workspace shares the deployment's data. The stream no longer refuses or reduces a plan for sharing;
 * the dev mock's scripted assistant copies its answer (mock-assistant-plans.js, pinned by
 * scripts/mock-assistant-plans.test.mjs).
 *
 * MOCK ONLY: it needs the mock's fictional workspaces, turned on through its dev switch (`PUT /__mock/workspaces`) and
 * off again afterwards, and the scripted assistant.
 *
 *   E2E_MOCK=1 E2E_SITE=http://127.0.0.1:<VP> E2E_API=http://127.0.0.1:<MP> E2E_OUT=/tmp/e2e-mock \
 *     npx playwright test -c playwright.config.ts --reporter=line tests/assistant-workspace-plan.spec.ts
 */
import { expect, type Page } from '@playwright/test'
import { test } from '../lib/test'
import { apiCall } from '../lib/api'
import { ask, conversationLog, openFloating } from '../lib/assistant'
import { MOCK } from '../lib/env'
import { installSseTap } from '../lib/sse'
import { settle, site } from '../lib/fixtures'

const REQUEST = 'Import the Example Air app reviews and make a project with personas, a PR/FAQ and a prototype.'
/** Any sentence about the deployment's data being shared (the refusal of before 8.00.00). */
const SHARED = /shared across the deployment/i

const planCard = (page: Page) => page.getByTestId('plan-card')

test.describe('the owner\'s request, outside a workspace and in one', () => {
  test.skip(!MOCK, 'needs the mock\'s fictional workspaces and its scripted assistant: dev mock only')
  test.describe.configure({ mode: 'serial' })

  test.afterAll(async () => {
    await apiCall('admin', 'PUT', '/__mock/workspaces', { enabled: false })
  })

  // First, with the mock's workspaces off: outside any workspace the request is one plan card.
  // `ask` reads each run's end from the SSE tap, which must be in the page before its first navigation (lib/assistant.ts).
  test.beforeEach(async ({ page }) => {
    await installSseTap(page)
  })

  test('outside a workspace it is one plan card', async ({ page }) => {
    await page.goto(site('/dashboard'), { waitUntil: 'domcontentloaded' })
    await settle(page, 500)
    await openFloating(page)
    await ask(page, REQUEST)
    await expect(planCard(page)).toBeVisible()
    await expect(planCard(page)).toContainText('Create the project')
    await expect(conversationLog(page)).not.toContainText(SHARED)
  })

  test('in Acme Outfitters it is the same plan card, with no sentence about sharing', async ({ page }) => {
    expect((await apiCall('admin', 'PUT', '/__mock/workspaces', { enabled: true })).status).toBe(200)
    await page.goto(site('/dashboard'), { waitUntil: 'domcontentloaded' })
    await page.getByRole('link', { name: /Acme Outfitters/ }).click()
    await page.waitForURL(/\/workspace\/acme\/dashboard$/)
    await settle(page, 500)
    await openFloating(page)
    await ask(page, REQUEST)
    await expect(planCard(page)).toBeVisible()
    await expect(planCard(page)).toContainText('Create the project')
    await expect(conversationLog(page)).not.toContainText(SHARED)
  })
})
