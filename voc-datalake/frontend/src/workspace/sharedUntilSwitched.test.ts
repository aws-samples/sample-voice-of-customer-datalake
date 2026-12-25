/**
 * What a workspace still shares (sharedUntilSwitched.ts). Since 8.00.00 the shared stores are split per workspace:
 * a write to them (a Promote, a new list) is never refused in a workspace and no sentence says
 * they are shared, whatever an older server's answer says. The projects keep their own switch: a new project is
 * refused only while the server says the workspace still shows the deployment's projects (`projects_shared`), in the
 * projects' sentence (before the move, after it, or asking an administrator).
 */
import { createElement, type ReactNode } from 'react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { renderHook, waitFor } from '@testing-library/react'
import { QueryClientProvider } from '@tanstack/react-query'
import { createTestQueryClient } from '../test/query-client'

vi.mock('../api/client', () => import('@test/fetchApiRoutes').then((m) => m.fetchApiClientModule()))

import { resetFetchApi, routeFetchApi } from '@test/fetchApiRoutes'
import { ApiError } from '../lib/errors'
import { ACME } from '../test/workspaceFixtures'
import { setCurrentWorkspace } from './currentWorkspace'
import {
  sharedUntilSwitchedMessage, sharedUntilSwitchedText, useDeploymentShared, useProjectWriteRefused, useProjectsShared,
  useSharedStoreWriteRefused,
} from './sharedUntilSwitched'
import { setDeploymentMoved } from './workspacesRequired'

const BEFORE = 'Projects, people and agents are shared across the deployment until workspaces are switched on: do this '
  + 'outside a workspace or in the default workspace.'
const MOVED = 'Projects, people and agents are shared across the deployment until workspaces are switched on: do this '
  + 'in the default workspace.'
const ASK = "People and agents can't be changed in this workspace until the deployment's move into the default "
  + 'workspace is finished: ask your administrator.'

/** The hooks' answers in ACME once the server has answered `answer` about it. */
function answersIn(answer: Record<string, unknown>) {
  routeFetchApi({ 'GET /me/workspaces/current': () => ({ workspace: { platform_admin: false, trial: null, playbook: null, ...ACME, ...answer } }) })
  const client = createTestQueryClient()
  const wrapper = ({ children }: { children: ReactNode }) => createElement(QueryClientProvider, { client }, children)
  const { result } = renderHook(() => ({
    shared: useDeploymentShared(), store: useSharedStoreWriteRefused(),
    projectsShared: useProjectsShared(), project: useProjectWriteRefused(),
  }), { wrapper })
  return result
}

beforeEach(() => { resetFetchApi(); setCurrentWorkspace(ACME) })
afterEach(() => { setCurrentWorkspace(null); setDeploymentMoved(false) })

describe('a write to the shared stores in a workspace', () => {
  it.each([
    ['a server that says the workspace is its own', { deployment_shared: false, projects_shared: false }],
    ['an older server that still says it shares', { deployment_shared: true, projects_shared: false }],
  ])('is never refused, for %s, before or after the answer', async (_case, answer) => {
    const result = answersIn(answer)
    expect(result.current).toMatchObject({ shared: false, store: false })
    await waitFor(() => { expect(result.current.project).toBe(false) })
    expect(result.current).toMatchObject({ shared: false, store: false })
  })

  it.each(['shared_until_switched_on', 'shared_in_every_workspace'])('has no sentence for the old code %s', (code) => {
    expect(sharedUntilSwitchedMessage(new ApiError(400, BEFORE, code))).toBeNull()
  })
})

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

  it('asks an administrator in a workspace slugged default once moved, and is the plain one before', () => {
    expect([sharedUntilSwitchedText(true, 'default'), sharedUntilSwitchedText(false, 'default')]).toStrictEqual([ASK, BEFORE])
  })
})
