/**
 * Shared pieces of the design-track specs: which viewport a project runs at,
 * how screen ids are resolved (prod API with the role's token, or the local
 * mock without auth), and the per-step deep evidence.
 */
import { test, type Page, type TestInfo } from '@playwright/test'
import { apiCall, listOf, stringField } from './api'
import { BUILTIN_WORKFLOW_ID, E2E_PREFIX, RUN_PREFIX, type Role } from './env'
import { pinAllTime, roleOf } from './fixtures'
import type { Screen } from './inventory'
import { ensureE2eProject } from './projects'
import type { StepRecorder } from './recorder'
import { deepAudit, keyboardAudit } from './deepAudit'

export type Viewport = 'desktop' | 'mobile'

export function viewportOf(testInfo: TestInfo): Viewport {
  return testInfo.project.metadata['viewport'] === 'mobile' ? 'mobile' : 'desktop'
}

export type Ids = Partial<Record<NonNullable<Screen['needs']>, string>>

/** A GET body (`apiCall` sends no token to the dev mock, see `MOCK` in lib/env.ts); null on a non-2xx. */
async function getJson(role: Role, path: string): Promise<unknown> {
  const result = await apiCall(role, 'GET', path)
  return result.status < 300 ? result.body : null
}

/**
 * The first listed project that no e2e run created, else undefined. A run's own `e2e-<run>-…` projects are deleted by
 * the spec that made them (sharing, projects-edit, …), often while a parallel shard is still on its pages: picking one
 * turned every later screen of the design track into a 404 (6.04.03 grouped run; again on 8.00.00 for e2e-viewer, who
 * sees only run projects in the `e2e` workspace: 28 project-screen 404s a run).
 */
export function stableProjectId(projects: ReadonlyArray<Record<string, unknown>>): string | undefined {
  const nameOf = (project: Record<string, unknown>): string => stringField(project, 'name') ?? ''
  return stringField(projects.find((project) => !nameOf(project).startsWith(E2E_PREFIX)), 'project_id', 'id')
}

/** The design track's own project, for a role that sees no stable one: public, so every role opens it; this run's,
 *  so only this run's cleanup (after its screens) deletes it. */
const SCREENS_PROJECT = `${RUN_PREFIX}screens`

export async function resolveIds(role: Role): Promise<Ids> {
  const [projects, agents, feedback] = await Promise.all([
    getJson(role, '/projects'), getJson(role, '/agents'), getJson(role, '/feedback?days=0&limit=1'),
  ])
  return {
    project: stableProjectId(listOf(projects, 'projects'))
      ?? await ensureE2eProject(SCREENS_PROJECT, 'public', 'Created by the e2e design track; deleted at the end of the run.'),
    agent: stringField(listOf(agents, 'items')[0] ?? listOf(agents, 'agents')[0], 'agent_id', 'id'),
    feedback: stringField(listOf(feedback, 'items')[0], 'feedback_id', 'id'),
    // The built-in: every deployment and the mock have it, every role may open it, and opening writes nothing.
    workflow: BUILTIN_WORKFLOW_ID,
  }
}

/**
 * Inside a `test.describe`: resolves the screen ids once for the project's
 * role and pins the All-time range before each test. Returns the ids object
 * (filled by the beforeAll).
 */
export function useDesignIds(): Ids {
  const ids: Ids = {}
  test.beforeAll(async ({}, testInfo) => { Object.assign(ids, await resolveIds(roleOf(testInfo))) })
  test.beforeEach(async ({ page }) => { await pinAllTime(page) })
  return ids
}

export function resolvePath(screen: Screen, ids: Ids): string | null {
  if (screen.needs === undefined) return screen.path
  const id = ids[screen.needs]
  return id === undefined ? null : screen.path.replace(`{${screen.needs}}`, encodeURIComponent(id))
}

/** Deep design audit, plus a keyboard walk when asked; attached to the step record. */
export async function attachDeep(page: Page, recorder: StepRecorder, options: { keyboard: boolean; scope?: string }): Promise<void> {
  await recorder.screenshotNow()
  recorder.attach('deep', await deepAudit(page))
  if (options.keyboard) {
    recorder.attach('keyboard', await keyboardAudit(page, { scope: options.scope }))
    await page.keyboard.press('Escape').catch(() => undefined)
  }
}
