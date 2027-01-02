/**
 * @fileoverview ScopeAdminRoute (8.00.00) per role: outside a workspace the deployment's `admins` open the page and
 * anyone else is sent Home; inside one its admins (the role `GET /me/workspaces/current` answers) open it, whether or
 * not they are in `admins`, and anyone else is sent Home, a deployment admin who is the workspace's editor included.
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { screen } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { renderWithQueryClient } from '@test/query-client'
import { resetFetchApi, routeFetchApi } from '@test/fetchApiRoutes'
import { setCurrentWorkspace } from '../../workspace/currentWorkspace'

const auth = vi.hoisted(() => ({ isAdmin: false }))
vi.mock('../../store/authStore', async () => ({
  useAuthStore: (await import('@test/authStoreFake')).fakeAuthStore(() => ({ isAuthenticated: true, user: null })),
  useIsAdmin: () => auth.isAdmin,
}))
vi.mock('../../services/auth', () => ({ authService: { isConfigured: () => true } }))
vi.mock('../../api/client', () => import('@test/fetchApiRoutes').then((m) => m.fetchApiClientModule()))

const { default: ScopeAdminRoute } = await import('./ScopeAdminRoute')

const ACME = { id: 'ws_01JCACME0000000000000000A1', slug: 'acme', name: 'Acme' } as const

/** Mount the guard at /data-explorer beside Home, inside `role`'s workspace (null: outside every workspace). */
function renderAt(role: 'admin' | 'editor' | null) {
  if (role !== null) {
    setCurrentWorkspace({ ...ACME, role })
    routeFetchApi({ 'GET /me/workspaces/current': () => ({ workspace: { ...ACME, role } }) })
  }
  renderWithQueryClient(
    <MemoryRouter initialEntries={['/data-explorer']}>
      <Routes>
        <Route path="/" element={<p>Home page</p>} />
        <Route path="/data-explorer" element={<ScopeAdminRoute><p>Explorer</p></ScopeAdminRoute>} />
      </Routes>
    </MemoryRouter>,
  )
}

beforeEach(() => {
  resetFetchApi()
  setCurrentWorkspace(null)
  auth.isAdmin = false
})
afterEach(() => { setCurrentWorkspace(null) })

describe('outside a workspace', () => {
  it('opens the page for the deployment\'s admins', () => {
    auth.isAdmin = true
    renderAt(null)
    expect(screen.getByText('Explorer')).toBeInTheDocument()
  })

  it('sends anyone else Home', () => {
    renderAt(null)
    expect(screen.getByText('Home page')).toBeInTheDocument()
    expect(screen.queryByText('Explorer')).toBeNull()
  })
})

describe('inside a workspace', () => {
  it('opens the page for its admin, who is in no deployment group', async () => {
    renderAt('admin')
    expect(await screen.findByText('Explorer')).toBeInTheDocument()
  })

  it('sends a deployment admin who is its editor Home: the deployment\'s group grants nothing there', async () => {
    auth.isAdmin = true
    renderAt('editor')
    expect(await screen.findByText('Home page')).toBeInTheDocument()
    expect(screen.queryByText('Explorer')).toBeNull()
  })
})
