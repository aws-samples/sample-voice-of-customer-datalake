/**
 * 7.272.00: the owner's request (import reviews, make a project for the top issue) asked from a workspace that still
 * shares the deployment's data gets the server's sentence as the stream's own notice, always, and no card with a
 * write the workspace refuses; outside a workspace it gets its plan card.
 * The stream refuses such a plan before its card (lambda/stream/src/assistant/plan/workspace-plan-rules.ts, by the
 * server's rule read from the workspace's own META); the dev mock's scripted assistant copies that answer
 * (mock-assistant-plans.js, pinned by scripts/mock-assistant-plans.test.mjs).
 *
 * MOCK ONLY: it needs the mock's fictional workspaces, turned on through its dev switch (`PUT /__mock/workspaces`) and
 * off again afterwards, as deployment-data-notice.spec.ts does, and the scripted assistant.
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
/** The server's sentence (lambda/shared/project_request_scope.py SHARED_UNTIL_SWITCHED). */
const SHARED = 'Projects, people and agents are shared across the deployment until workspaces are switched on: do this '
  + 'outside a workspace or in the default workspace.'

const planCard = (page: Page) => page.getByTestId('plan-card')

test.describe('the owner\'s request in a workspace that shares the deployment\'s data', () => {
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

  test('in Acme Outfitters the notice is always shown, and no card holds a refused write', async ({ page }) => {
    expect((await apiCall('admin', 'PUT', '/__mock/workspaces', { enabled: true })).status).toBe(200)
    await page.goto(site('/dashboard'), { waitUntil: 'domcontentloaded' })
    await page.getByRole('link', { name: /Acme Outfitters/ }).click()
    await page.waitForURL(/\/workspace\/acme\/dashboard$/)
    await settle(page, 500)
    await openFloating(page)
    await ask(page, REQUEST)
    await expect(conversationLog(page)).toContainText(SHARED)
    // A reduced plan's card follows, never with a write the workspace refuses.
    await expect(planCard(page)).toBeVisible()
    await expect(planCard(page)).not.toContainText('Create the project')
  })
})
