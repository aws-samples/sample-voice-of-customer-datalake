/**
 * The participants' email settings saved from a workspace other than default before the flip (7.448.00, working): the
 * save writes the deployment's row, so it is refused, saying why, and the deployment's settings stay as they were. The
 * dev mock refuses it as the server does (mock-participants.js through mock-workspaces.js refuseDeploymentWrite;
 * lambda/shared/participants_routes.py put_settings, refuse_deployment_write_in_workspace).
 *
 * MOCK ONLY: it needs the mock's fictional workspaces, turned on through its dev switch (`PUT /__mock/workspaces`) and
 * off again afterwards, as workspaces.spec.ts does.
 *
 *   E2E_MOCK=1 E2E_SITE=http://127.0.0.1:<VP> E2E_API=http://127.0.0.1:<MP> E2E_OUT=/tmp/e2e-mock \
 *     npx playwright test -c playwright.config.ts --reporter=line tests/participant-settings-refused.spec.ts
 */
import { expect } from '@playwright/test'
import { test } from '../lib/test'
import { apiCall } from '../lib/api'
import { MOCK } from '../lib/env'
import { site } from '../lib/fixtures'

/** common.json workspaces.sharedUntilSwitched (English), its start. */
const REFUSAL = /^Projects, people and agents are shared across the deployment until workspaces are switched on/
/** The sender name this test types: never the mock's seeded one, so a save that went through would show. */
const TYPED = 'Acme research desk'

function senderName(body: unknown): unknown {
  return Reflect.get(Object(Reflect.get(Object(body), 'settings')), 'sender_name')
}

/** The mock's fictional workspaces on or off (its dev switch), as workspaces.spec.ts turns them. */
async function mockWorkspaces(enabled: boolean): Promise<number> {
  return (await apiCall('admin', 'PUT', '/__mock/workspaces', { enabled })).status
}

test.describe('The participants\' email settings in a workspace that shares the deployment\'s data', () => {
  test.skip(!MOCK, 'needs the mock\'s fictional workspaces: dev mock only')
  test.beforeAll(async () => { expect(await mockWorkspaces(true)).toBe(200) })
  test.afterAll(async () => { await mockWorkspaces(false) })

  test('a save from a workspace other than default is refused, saying why, and the settings stay', async ({ page }) => {
    const before = senderName((await apiCall('admin', 'GET', '/participants/settings')).body)
    expect(before).not.toBe(TYPED)
    // Into Acme Outfitters through the picker (workspaces.spec.ts's way in), then the boards' access section.
    await page.goto(site('/dashboard'), { waitUntil: 'domcontentloaded' })
    await page.getByRole('link', { name: /Acme Outfitters/ }).click()
    await expect(page).toHaveURL(/\/workspace\/acme\/dashboard$/)
    await page.goto(site('/workspace/acme/admin/access/boards#participants'), { waitUntil: 'domcontentloaded' })
    const card = page.getByRole('region', { name: 'Participant email' })
    const sender = card.getByLabel('Sender name')
    await expect(sender).toBeVisible()
    await sender.fill(TYPED)
    await card.getByRole('button', { name: 'Save' }).click()

    await expect(card.getByRole('alert')).toHaveText(REFUSAL)
    // The deployment's settings did not change.
    const after = await apiCall('admin', 'GET', '/participants/settings')
    expect([after.status, senderName(after.body)]).toStrictEqual([200, before])
  })
})
