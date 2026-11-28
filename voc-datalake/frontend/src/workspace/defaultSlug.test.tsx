/**
 * The slug `default` reserved (7.110.00, docs/multi-workspace.md "The migration into `default`", slice M0b): the
 * create form (the platform console's and the picker's) and the trial dialog refuse it before sending, with the same
 * words as the other reserved slugs; a workspace that already holds it (made before this release) is still an
 * address, still listed and still a base path. One case per test.
 */
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { QueryClientProvider } from '@tanstack/react-query'
import { createTestQueryClient } from '../test/query-client'
import { submitCreateWorkspace } from '../test/createWorkspaceForm'

vi.mock('../api/client', () => import('@test/fetchApiRoutes').then((m) => m.fetchApiClientModule()))

import { fetchApi, resetFetchApi } from '@test/fetchApiRoutes'
import { readMyWorkspaces } from '../api/workspacesApi'
import CreateWorkspaceForm from '../pages/Settings/CreateWorkspaceForm'
import CreateTrialDialog from '../pages/Settings/trial/CreateTrialDialog'
import { workspaceDraftProblems } from '../pages/Settings/workspaceDraft'
import { parseWorkspacePath } from './workspacePath'

const DEFAULT_WS = { id: 'ws_01JCDFLT0000000000000000D1', name: 'Default', slug: 'default', role: 'editor' }
const SLUG_RULE = 'Use 3 to 40 lowercase letters, digits and hyphens, not starting or ending with a hyphen, and not admin, api, app, default, platform or www.'

function sentCreate(): boolean {
  return fetchApi.mock.calls.some(([path, init]) => path === '/platform/workspaces' && init?.method === 'POST')
}

beforeEach(() => { resetFetchApi() })

describe('the slug default, reserved for new workspaces', () => {
  it('is a slug problem in the create check', () => {
    expect(workspaceDraftProblems('Default', 'default')).toStrictEqual(['slug'])
  })

  it('is refused by the create form with the reserved slugs\' words, and nothing is sent', async () => {
    render(<QueryClientProvider client={createTestQueryClient()}><CreateWorkspaceForm onCreated={vi.fn()} /></QueryClientProvider>)
    await submitCreateWorkspace('Default', 'default')
    // The field is described by its error first, then its hint.
    expect(screen.getByLabelText('Address (slug)')).toHaveAccessibleDescription(expect.stringMatching(new RegExp(`^${SLUG_RULE.replaceAll('.', '\\.')} `)))
    expect(sentCreate()).toBe(false)
  })

  it('is refused by the trial dialog before anything is sent', async () => {
    render(<QueryClientProvider client={createTestQueryClient()}><CreateTrialDialog onClose={vi.fn()} onOpenImport={vi.fn()} /></QueryClientProvider>)
    await userEvent.type(screen.getByLabelText('Name'), 'Default')
    await userEvent.type(screen.getByLabelText('Address (slug)'), 'default')
    await userEvent.click(screen.getByRole('button', { name: 'Create the trial' }))
    expect([screen.getByLabelText('Address (slug)').getAttribute('aria-invalid'), sentCreate()]).toStrictEqual(['true', false])
  })
})

describe('an existing workspace with the slug default', () => {
  it('is still the base path of /workspace/default', () => {
    expect(parseWorkspacePath('/workspace/default/dashboard')).toStrictEqual({ kind: 'slug', slug: 'default' })
  })

  it('is still in the caller\'s list of workspaces', () => {
    expect(readMyWorkspaces({ workspaces: [DEFAULT_WS] })).toStrictEqual([DEFAULT_WS])
  })
})
