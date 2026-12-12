/**
 * The platform's retention windows with a Save of their own (the route split's Sources item, (e4)): once the deployment
 * has moved into default its source profiles are default's, while the windows stay the platform's
 * (`PUT /settings/retention-windows`, shared after the move). This editor writes only the windows, so no Save can
 * write them and then be refused on the profiles.
 */
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { renderWithQueryClient } from '@test/query-client'

vi.mock('../../api/client', () => import('@test/fetchApiRoutes').then((m) => m.fetchApiClientModule()))
import { fetchApi, resetFetchApi, routeFetchApi } from '@test/fetchApiRoutes'
import { sourcesPageRoutes } from '@test/sourcesPageRoutes'
import { parsedJson } from '@test/jsonText'
import RetentionWindowsEditor from './RetentionWindowsEditor'

const sales = { id: 'sales_csv', label: 'Sales CSV', pii: 'allow', restricted: false, dimension_defaults: {}, tags: [] }
const support = { id: 'support_tickets', label: 'Support tickets', pii: 'redact', restricted: true, dimension_defaults: {}, tags: [] }
const supportWindow = { id: 'support_tickets', retention_days: 365, retention_legal_basis: 'Support terms' }
/** A window of a source with no deployment profile (set through the route, or one only workspaces ingest). */
const orphanWindow = { id: 'workspace_only', retention_days: 90, retention_legal_basis: 'Workspace terms' }
/** Its row's name: the source's label, its id humanised, as the profile cards name a source without a label. */
const ORPHAN = /^workspace only$/i

function route(windows: () => unknown = () => ({ windows: [supportWindow, orphanWindow], state: 'stripped' })): void {
  routeFetchApi({
    'GET /settings/sources': () => ({ sources: [sales, support] }),
    'PUT /settings/sources': (body) => body,
    ...sourcesPageRoutes(windows),
  })
}

/** The bodies of every `PUT endpoint` sent. */
const puts = (endpoint: string): unknown[] => fetchApi.mock.calls
  .filter(([path, options]) => path === endpoint && options?.method === 'PUT').map(([, options]) => parsedJson(options?.body))

beforeEach(() => {
  resetFetchApi()
  route()
})

type User = ReturnType<typeof userEvent.setup>

/** The editor with Sales CSV's region, once loaded. */
async function salesRegion(): Promise<{ user: User; region: HTMLElement }> {
  const user = userEvent.setup()
  renderWithQueryClient(<RetentionWindowsEditor />)
  return { user, region: await screen.findByRole('region', { name: 'Sales CSV' }) }
}

describe('RetentionWindowsEditor', () => {
  it('shows a source of each deployment profile and of each stored window, a window with no profile by its id\'s name', async () => {
    renderWithQueryClient(<RetentionWindowsEditor />)
    expect(await screen.findByRole('region', { name: 'Sales CSV' })).toBeInTheDocument()
    expect(screen.getByRole('region', { name: 'Support tickets' })).toBeInTheDocument()
    expect(screen.getByRole('region', { name: ORPHAN })).toBeInTheDocument()
  })

  it("shows each source's window from the platform row", async () => {
    renderWithQueryClient(<RetentionWindowsEditor />)
    const region = await screen.findByRole('region', { name: ORPHAN })
    expect(within(region).getByLabelText('Delete reviews older than (days)')).toHaveValue(90)
  })

  it('saves every window, and only the windows', async () => {
    const { user, region } = await salesRegion()
    await user.click(within(region).getByRole('checkbox', { name: 'Keep reviews forever' }))
    await user.type(within(region).getByLabelText('Legal basis'), 'Partner contract')
    await user.click(screen.getByRole('button', { name: 'Save' }))
    await waitFor(() => expect(puts('/settings/retention-windows')).toHaveLength(1))
    expect([puts('/settings/retention-windows')[0], puts('/settings/sources')]).toStrictEqual([{ windows: [
      { id: 'sales_csv', retention_days: 365, retention_legal_basis: 'Partner contract' },
      supportWindow,
      orphanWindow,
    ] }, []])
  })

  it('ends a window when its source is set to keep reviews forever', async () => {
    const user = userEvent.setup()
    renderWithQueryClient(<RetentionWindowsEditor />)
    const region = await screen.findByRole('region', { name: ORPHAN })
    await user.click(within(region).getByRole('checkbox', { name: 'Keep reviews forever' }))
    await user.click(screen.getByRole('button', { name: 'Save' }))
    await waitFor(() => expect(puts('/settings/retention-windows')).toStrictEqual([{ windows: [supportWindow] }]))
  })

  it('sends nothing while a window has no legal basis, and says which', async () => {
    const { user, region } = await salesRegion()
    await user.click(within(region).getByRole('checkbox', { name: 'Keep reviews forever' }))
    await user.click(screen.getByRole('button', { name: 'Save' }))
    expect(screen.getByText('Sales CSV: give the legal basis of the retention period.')).toBeInTheDocument()
    expect(puts('/settings/retention-windows')).toStrictEqual([])
  })

  it('adds a window for a source with neither a profile nor a window', async () => {
    const user = userEvent.setup()
    renderWithQueryClient(<RetentionWindowsEditor />)
    await user.type(await screen.findByLabelText('Add a retention window for a source'), 'returns_csv')
    await user.click(screen.getByRole('button', { name: 'Add' }))
    const region = screen.getByRole('region', { name: /^returns csv$/i })
    await user.click(within(region).getByRole('checkbox', { name: 'Keep reviews forever' }))
    await user.type(within(region).getByLabelText('Legal basis'), 'Returns policy')
    await user.click(screen.getByRole('button', { name: 'Save' }))
    await waitFor(() => expect(puts('/settings/retention-windows')).toHaveLength(1))
    expect(puts('/settings/retention-windows')[0]).toStrictEqual({ windows: [
      supportWindow, orphanWindow, { id: 'returns_csv', retention_days: 365, retention_legal_basis: 'Returns policy' },
    ] })
  })

  // Round 1: the platform caps windows (50), not rows; most rows are profiles kept forever, sending none.
  it('saves a window beside 50 profiles kept forever, as only windows count towards the cap', async () => {
    const many = Array.from({ length: 50 }, (_, i) => ({ ...sales, id: `source_${String(i)}`, label: `Source ${String(i)}` }))
    routeFetchApi({ ...sourcesPageRoutes(() => ({ windows: [orphanWindow], state: 'stripped' })),
      'GET /settings/sources': () => ({ sources: many }) })
    const user = userEvent.setup()
    renderWithQueryClient(<RetentionWindowsEditor />)
    const region = await screen.findByRole('region', { name: ORPHAN })
    await user.clear(within(region).getByLabelText('Delete reviews older than (days)'))
    await user.type(within(region).getByLabelText('Delete reviews older than (days)'), '120')
    await user.click(screen.getByRole('button', { name: 'Save' }))
    await waitFor(() => expect(puts('/settings/retention-windows')).toStrictEqual([{ windows: [{ ...orphanWindow, retention_days: 120 }] }]))
  })

  it('refuses more windows than the platform takes, and says so', async () => {
    const windows = Array.from({ length: 51 }, (_, i) => ({ id: `source_${String(i)}`, retention_days: 90, retention_legal_basis: 'Terms' }))
    route(() => ({ windows, state: 'stripped' }))
    const user = userEvent.setup()
    renderWithQueryClient(<RetentionWindowsEditor />)
    const region = await screen.findByRole('region', { name: 'Sales CSV' })
    await user.click(within(region).getByRole('checkbox', { name: 'Keep reviews forever' }))
    await user.type(within(region).getByLabelText('Legal basis'), 'Partner contract')
    await user.click(screen.getByRole('button', { name: 'Save' }))
    expect([screen.getByText('At most 50 retention windows.').tagName, puts('/settings/retention-windows')]).toStrictEqual(['P', []])
  })

  it("names an added source's problem as its heading does", async () => {
    const user = userEvent.setup()
    renderWithQueryClient(<RetentionWindowsEditor />)
    await user.type(await screen.findByLabelText('Add a retention window for a source'), 'returns_csv')
    await user.click(screen.getByRole('button', { name: 'Add' }))
    const region = screen.getByRole('region', { name: /^returns csv$/i })
    await user.click(within(region).getByRole('checkbox', { name: 'Keep reviews forever' }))
    await user.click(screen.getByRole('button', { name: 'Save' }))
    const heading = within(region).getByRole('heading').textContent
    expect(screen.getByText(`${heading}: give the legal basis of the retention period.`).tagName).toBe('P')
  })

  it("words the add field for a window, not a profile", async () => {
    const user = userEvent.setup()
    renderWithQueryClient(<RetentionWindowsEditor />)
    await user.type(await screen.findByLabelText('Add a retention window for a source'), 'sales_csv')
    expect([screen.getByText('That source already has a row here.').tagName,
      screen.queryByText(/can have a profile/)]).toStrictEqual(['P', null])
  })

  it('says the windows could not be loaded, with nothing to save, when their route fails', async () => {
    route(() => { throw new Error('503') })
    renderWithQueryClient(<RetentionWindowsEditor />)
    expect(await screen.findByRole('alert')).toHaveTextContent('The retention windows could not be loaded')
    expect(screen.queryByRole('button', { name: 'Save' })).toBeNull()
  })

  it('shows the windows of sources with no profile when the profiles cannot be read', async () => {
    routeFetchApi({ ...sourcesPageRoutes(() => ({ windows: [orphanWindow], state: 'stripped' })),
      'GET /settings/sources': () => { throw new Error('500') } })
    renderWithQueryClient(<RetentionWindowsEditor />)
    expect(await screen.findByRole('region', { name: ORPHAN })).toBeInTheDocument()
  })
})
