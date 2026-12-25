/**
 * Offline checks of the suite's own helpers (`unit/*.spec.ts`): no deployment,
 * no login, no credentials. The ledger writes to a throwaway E2E_OUT.
 *   npx playwright test -c playwright.unit.config.ts
 */
import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'
import { defineConfig } from '@playwright/test'
import { browserUserAgent, pinRunTag } from './lib/trafficTag'

// Always these, whatever the shell exported: an e2e session's real E2E_API or E2E_OUT must never reach the offline
// checks (validate.sh runs them in whichever shell calls it).
process.env['E2E_API'] = 'https://api.unit.example/v1'
const OUT = process.env['E2E_OUT'] = fs.mkdtempSync(path.join(os.tmpdir(), 'voc-e2e-unit-'))
process.env['E2E_RUN_ID'] ??= 'unit-1'
pinRunTag()

export default defineConfig({
  testDir: './unit',
  use: { userAgent: browserUserAgent() },
  timeout: 30_000,
  reporter: 'line',
  // Playwright's own run state goes with the throwaway output, not into the repo.
  outputDir: path.join(OUT, 'test-results'),
})
