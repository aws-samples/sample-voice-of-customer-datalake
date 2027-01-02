/**
 * Administration's Source policies once the deployment has moved into default (SourcesManager.tsx
 * `MovedSourcePolicies`, the route split's Sources item): the platform's retention windows with their own Save, and
 * the erasure panels, never the profiles editor whose Save would write the windows and then be refused on the
 * profiles (the move's 409).
 */
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { renderWithQueryClient } from '@test/query-client'

vi.mock('../../api/client', () => import('@test/fetchApiRoutes').then((m) => m.fetchApiClientModule()))
import { fetchApi, resetFetchApi, routeFetchApi } from '@test/fetchApiRoutes'
import { sourcesPageRoutes } from '@test/sourcesPageRoutes'
import { MovedSourcePolicies } from './SourcesManager'

const support = { id: 'support_tickets', label: 'Support tickets', pii: 'redact', restricted: true, dimension_defaults: {}, tags: [] }

beforeEach(() => {
  resetFetchApi()
  routeFetchApi({ 'GET /settings/sources': () => ({ sources: [support] }), ...sourcesPageRoutes() })
})

describe('MovedSourcePolicies', () => {
  it('shows the retention windows under their own heading, and no profiles editor', async () => {
    renderWithQueryClient(<MovedSourcePolicies />)
    expect(await screen.findByRole('heading', { name: 'Retention windows' })).toBeInTheDocument()
    expect(screen.queryByRole('group', { name: 'Sources without a profile' })).toBeNull()
  })

  it('keeps both erasure panels, in the target a link focuses', async () => {
    renderWithQueryClient(<MovedSourcePolicies erasureId="admin-card-erasure" />)
    await screen.findByRole('heading', { name: 'Retention windows' })
    const target = document.getElementById('admin-card-erasure')
    expect(target === null ? [] : [
      within(target).getByRole('region', { name: "Erase one person's feedback" }).tagName,
      within(target).getByRole('region', { name: 'Delete all data from a source' }).tagName,
    ]).toStrictEqual(['SECTION', 'SECTION'])
  })

  it("saves a window without touching the profiles, which are default's", async () => {
    const user = userEvent.setup()
    renderWithQueryClient(<MovedSourcePolicies />)
    const region = await screen.findByRole('region', { name: 'Support tickets' })
    await user.type(within(region).getByLabelText('Legal basis'), 'Support terms')
    await user.click(screen.getByRole('button', { name: 'Save' }))
    await waitFor(() => expect(fetchApi.mock.calls.some(([path, o]) => path === '/settings/retention-windows' && o?.method === 'PUT')).toBe(true))
    expect(fetchApi.mock.calls.filter(([path, o]) => path === '/settings/sources' && o?.method !== 'GET')).toStrictEqual([])
  })
})
