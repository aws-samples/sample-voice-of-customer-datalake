/**
 * What a workspace still shares (sharedUntilSwitched.ts). Since 8.00.00 the shared stores are split per workspace,
 * so only the projects keep their own switch: a new project is
 * refused only while the server says the workspace still shows the deployment's projects (`projects_shared`), in the
 * projects' sentence (before the move or after it), the server's own refusal answered by its code.
 */
import { createElement, type ReactNode } from 'react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { renderHook, waitFor } from '@testing-library/react'
import { QueryClientProvider } from '@tanstack/react-query'
import { createTestQueryClient } from '../test/query-client'

vi.mock('../api/client', () => import('@test/fetchApiRoutes').then((m) => m.fetchApiClientModule()))

import { resetFetchApi, routeFetchApi } from '@test/fetchApiRoutes'
import { ACME } from '../test/workspaceFixtures'
import { setCurrentWorkspace } from './currentWorkspace'
import { ApiError } from '../lib/errors'
import { projectsRefusalMessage, sharedUntilSwitchedText, useProjectWriteRefused, useProjectsShared } from './sharedUntilSwitched'
import { setDeploymentMoved } from './workspacesRequired'

const BEFORE = "Projects are this deployment's until it moves into its default workspace: create this project outside a "
  + 'workspace or in the default workspace.'
const MOVED = "This deployment's projects are moving into its default workspace: new projects open once the move is "
  + 'finished. Ask your administrator.'

/** The hooks' answers in ACME once the server has answered `answer` about it. */
function answersIn(answer: Record<string, unknown>) {
  routeFetchApi({ 'GET /me/workspaces/current': () => ({ workspace: { platform_admin: false, trial: null, playbook: null, ...ACME, ...answer } }) })
  const client = createTestQueryClient()
  const wrapper = ({ children }: { children: ReactNode }) => createElement(QueryClientProvider, { client }, children)
  const { result } = renderHook(() => ({ projectsShared: useProjectsShared(), project: useProjectWriteRefused() }),
    { wrapper })
  return result
}

beforeEach(() => { resetFetchApi(); setCurrentWorkspace(ACME) })
afterEach(() => { setCurrentWorkspace(null); setDeploymentMoved(false) })

describe('a new project in a workspace (the projects\' switch)', () => {
  it('is refused while the server says the workspace still shows the deployment\'s projects', async () => {
    const result = answersIn({ deployment_shared: false, projects_shared: true })
    await waitFor(() => { expect(result.current.projectsShared).toBe(true) })
    expect(result.current.project).toBe(true)
  })

  it('is refused until the server answers, then goes on once the projects are the workspace\'s own', async () => {
    const result = answersIn({ deployment_shared: false, projects_shared: false })
    expect(result.current.project).toBe(true)
    await waitFor(() => { expect(result.current.project).toBe(false) })
  })

  it('is never refused outside a workspace', () => {
    setCurrentWorkspace(null)
    const result = answersIn({ projects_shared: true })
    expect(result.current).toMatchObject({ projectsShared: false, project: false })
  })
})

describe('the projects\' refusal sentence', () => {
  it.each([['before the move', false, BEFORE], ['after the move', true, MOVED]])('%s', (_case, moved, sentence) => {
    setDeploymentMoved(moved)
    expect(sharedUntilSwitchedText()).toBe(sentence)
  })

  it.each([['before the move', false, BEFORE], ['after the move', true, MOVED]])(
    "is the server's refusal of a create %s, by its code alone", (_case, moved, sentence) => {
      setDeploymentMoved(moved)
      expect(projectsRefusalMessage(new ApiError(400, 'server text', 'projects_in_deployment'))).toBe(sentence)
    })

  it.each(['shared_until_switched_on', 'shared_in_every_workspace', 'validation_error'])('is no answer to the code %s', (code) => {
    expect(projectsRefusalMessage(new ApiError(400, BEFORE, code))).toBeNull()
  })
})
