/**
 * The workspace helpers of tests/workspace-lifecycle.spec.ts and the shared teardown (lib/workspaces.ts), offline:
 * the run's slug and the lenient reads of the workspace routes' answers. The ledger's `workspace` field is checked
 * with the other ledger kinds in helpers.spec.ts (one file writes the unit run's created.json at a time).
 */
import { expect, test } from '@playwright/test'
import { inWorkspace, outsideWorkspace, runWorkspaceSlug } from '../lib/env'
import { WORKSPACE_SLUG, answeredWorkspace, errorText, listedWorkspaces, slugFor, workspacePlugins } from '../lib/workspaces'

test('E2E_WORKSPACE: a slug or nothing; anything else stops the run before a call is made', () => {
  expect(runWorkspaceSlug({})).toBeNull()
  expect(runWorkspaceSlug({ E2E_WORKSPACE: '  ' })).toBeNull()
  expect(runWorkspaceSlug({ E2E_WORKSPACE: ' e2e ' })).toBe('e2e')
  for (const bad of ['E2E', 'e2e/x', 'a', '-e2e', 'e2e-', 'e2e;rm']) {
    expect(() => runWorkspaceSlug({ E2E_WORKSPACE: bad }), bad).toThrow(/must be a workspace slug/)
  }
})

test('an app page opens inside the run\'s workspace; sign-in, public pages and files stay where they are', () => {
  expect(inWorkspace('/projects', 'e2e')).toBe('/workspace/e2e/projects')
  expect(inWorkspace('/projects/p_1/documents?tab=prd#top', 'e2e')).toBe('/workspace/e2e/projects/p_1/documents?tab=prd#top')
  // The router's address of its basename's root has no trailing slash.
  expect(inWorkspace('/', 'e2e')).toBe('/workspace/e2e')
  expect(inWorkspace('/?welcome=1', 'e2e')).toBe('/workspace/e2e?welcome=1')
  expect(inWorkspace('/admin?tab=system', 'e2e')).toBe('/workspace/e2e/admin?tab=system')
  // A route that only starts like a public one is still an app page.
  expect(inWorkspace('/boards', 'e2e')).toBe('/workspace/e2e/boards')
  expect(inWorkspace('/reviews', 'e2e')).toBe('/workspace/e2e/reviews')
  for (const outside of ['/login', '/login/expired', '/vote/v_1', '/board', '/board/login', '/review/s_1', '/unsubscribe?t=x',
    '/workspace/acme/dashboard', '/config.json', '/voc-mcp-skill.md', '/assets/main-1.js', 'https://elsewhere.example/x']) {
    expect(inWorkspace(outside, 'e2e'), outside).toBe(outside)
  }
  expect(inWorkspace('/projects', null)).toBe('/projects')
})

test('a run\'s workspace slug: e2e-<run id>, lowercase, at most 40 characters, a valid slug', () => {
  expect(slugFor('1763200000000')).toBe('e2e-1763200000000')
  expect(slugFor('s1-1763200000000')).toBe('e2e-s1-1763200000000')
  expect(slugFor('Run_ID.7')).toBe('e2e-run-id-7')
  const long = slugFor(`${'a'.repeat(35)}-${'b'.repeat(20)}`)
  expect(long.length).toBeLessThanOrEqual(40)
  expect(long).toMatch(WORKSPACE_SLUG)
  // Cut at a hyphen: the trailing one goes (a slug cannot end with "-").
  expect(slugFor(`${'a'.repeat(35)}-x`)).toBe(`e2e-${'a'.repeat(35)}`)
  for (const id of ['1763200000000', 's1-1763200000000', 'unit-1']) expect(slugFor(id)).toMatch(WORKSPACE_SLUG)
})

test('the workspace routes\' answers are read leniently', () => {
  expect(answeredWorkspace({ workspace: { id: 'ws_1', name: 'e2e-x', slug: 'e2e-x', role: 'admin', platform_admin: true } }))
    .toStrictEqual({ id: 'ws_1', name: 'e2e-x', slug: 'e2e-x', role: 'admin' })
  expect(answeredWorkspace({ workspace: { id: 'ws_1', slug: 'e2e-x' } })).toBeNull()
  expect(answeredWorkspace({ success: false, error: 'Workspace not found' })).toBeNull()
  expect(listedWorkspaces({ workspaces: [{ id: 'ws_1', name: 'A', slug: 'a-1', status: 'deleting' }, { id: 7 }, 'x'] }))
    .toStrictEqual([{ id: 'ws_1', name: 'A', slug: 'a-1', status: 'deleting' }])
  expect(listedWorkspaces(null)).toStrictEqual([])
  expect(workspacePlugins({ plugins: [{ id: 'web_reviews', enabled: true }, { id: 'webscraper' }, { enabled: true }] }))
    .toStrictEqual([{ id: 'web_reviews', enabled: true }, { id: 'webscraper', enabled: false }])
  expect(errorText({ success: false, error: 'Enable this plugin for the workspace first' })).toBe('Enable this plugin for the workspace first')
  expect(errorText('<html>')).toBe('')
})

test('the browser\'s path as the router sees it: the run\'s workspace prefix goes, anything else stays', () => {
  expect(outsideWorkspace('/workspace/e2e/projects', 'e2e')).toBe('/projects')
  expect(outsideWorkspace('/workspace/e2e/admin/general', 'e2e')).toBe('/admin/general')
  expect(outsideWorkspace('/workspace/e2e', 'e2e')).toBe('/')
  expect(outsideWorkspace('/workspace/e2e/', 'e2e')).toBe('/')
  expect(outsideWorkspace('/workspace/e2e-other/projects', 'e2e')).toBe('/workspace/e2e-other/projects')
  expect(outsideWorkspace('/workspace/acme/projects', 'e2e')).toBe('/workspace/acme/projects')
  expect(outsideWorkspace('/login', 'e2e')).toBe('/login')
  expect(outsideWorkspace('/workspace/e2e/projects', null)).toBe('/workspace/e2e/projects')
  for (const path of ['/projects', '/', '/admin/system/logs']) expect(outsideWorkspace(inWorkspace(path, 'e2e'), 'e2e')).toBe(path)
})
