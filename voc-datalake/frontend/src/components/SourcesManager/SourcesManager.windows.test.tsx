/**
 * The Sources editor on the platform's retention windows (7.133.00, projects 3h-M0c): the deployment's editor shows
 * each source's window from `GET /settings/retention-windows`, never from a profile, saves the windows first
 * (`PUT /settings/retention-windows`, only when they changed) and then the profiles without them; when the windows
 * cannot be loaded (the upgrade step has not run, or an answer that does not parse) it says so and keeps the
 * profiles editable and savable, with no retention field.
 */
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { act, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { createTestQueryClient, renderWithQueryClient } from '@test/query-client'

vi.mock('../../api/client', () => import('@test/fetchApiRoutes').then((m) => m.fetchApiClientModule()))
import { fetchApi, resetFetchApi, routeFetchApi } from '@test/fetchApiRoutes'
import { sourcesPageRoutes } from '@test/sourcesPageRoutes'
import SourcesManager from './SourcesManager'
import { parsedJson } from '@test/jsonText'
import { setPartnerWindow, setPartnerWindowAndSave } from '@test/retentionWindowEdits'
vi.mock('../../api/invalidateFeedbackData', () => ({ useInvalidateFeedbackData: () => vi.fn() }))

const sales = { id: 'sales_csv', label: 'Sales CSV', pii: 'allow', restricted: false, dimension_defaults: {}, tags: [] }
/** The profile still holds an older window of its own (before the upgrade step's strip): never shown. */
const support = { id: 'support_tickets', label: 'Support tickets', pii: 'redact', restricted: true, dimension_defaults: {}, tags: [], retention_days: 400 }
const windows = [{ id: 'support_tickets', retention_days: 365, retention_legal_basis: 'Support terms' }]

/** The body of the last `method endpoint` call; undefined when none was sent. */
function sent(endpoint: string, method = 'PUT'): unknown {
  const call = fetchApi.mock.calls.filter(([path, options]) => path === endpoint && options?.method === method).at(-1)
  return call === undefined ? undefined : parsedJson(call[1]?.body)
}

function route(windowsRoute: () => unknown = () => ({ windows, state: 'stripped' }),
  sourcesPut: (body: unknown) => unknown = (body) => body): void {
  routeFetchApi({
    'GET /settings/sources': () => ({ sources: [sales, support] }),
    'PUT /settings/sources': sourcesPut,
    ...sourcesPageRoutes(windowsRoute),
  })
}

beforeEach(() => {
  resetFetchApi()
  route()
})

type User = ReturnType<typeof userEvent.setup>

/** Edits the Sales CSV card with `change`, then saves, until the profiles' PUT has gone out. */
async function editSalesAndSave(change: (user: User, region: HTMLElement) => Promise<void>): Promise<void> {
  const user = userEvent.setup()
  renderWithQueryClient(<SourcesManager />)
  await change(user, await screen.findByRole('region', { name: 'Sales CSV' }))
  await user.click(screen.getByRole('button', { name: 'Save' }))
  await waitFor(() => expect(sent('/settings/sources')).toBeDefined())
}

/** Sets a window on Sales CSV (the default days, a basis) and saves. */
const saveAWindowOnSales = () => editSalesAndSave(setPartnerWindow)

/** Changes Sales CSV's label only and saves. */
const renameSales = () => editSalesAndSave(async (user, region) => {
  await user.type(within(region).getByLabelText('Label'), ' team')
})

/** The Support tickets card, with the windows route answering `windowsRoute`. */
async function supportWith(windowsRoute: () => unknown): Promise<HTMLElement> {
  route(windowsRoute)
  renderWithQueryClient(<SourcesManager />)
  return screen.findByRole('region', { name: 'Support tickets' })
}

describe('SourcesManager on the platform windows', () => {
  it("shows a source's window from the platform row, not the profile's", async () => {
    renderWithQueryClient(<SourcesManager />)
    const region = await screen.findByRole('region', { name: 'Support tickets' })
    expect(within(region).getByLabelText('Delete reviews older than (days)')).toHaveValue(365)
  })

  it('shows the legal basis the platform row holds', async () => {
    renderWithQueryClient(<SourcesManager />)
    const region = await screen.findByRole('region', { name: 'Support tickets' })
    expect(within(region).getByLabelText('Legal basis')).toHaveValue('Support terms')
  })

  it('saves the windows first, then the profiles', async () => {
    await saveAWindowOnSales()
    const order = fetchApi.mock.calls.filter(([, options]) => options?.method === 'PUT').map(([path]) => path)
    expect(order).toStrictEqual(['/settings/retention-windows', '/settings/sources'])
  })

  /** The windows the page sends once Sales CSV has its window: Sales CSV's, then Support tickets' as stored. */
  const SAVED_WINDOWS = [
    { id: 'sales_csv', retention_days: 365, retention_legal_basis: 'Partner contract' },
    { id: 'support_tickets', retention_days: 365, retention_legal_basis: 'Support terms' },
  ]

  it('sends every window with its basis to the windows route', async () => {
    await saveAWindowOnSales()
    expect(sent('/settings/retention-windows')).toStrictEqual({ windows: SAVED_WINDOWS })
  })

  // Review finding: the PUT replaces the whole row, and a window can name a source with no deployment profile (set
  // through the route, or a source only workspaces ingest), which the page never shows.
  it('keeps a window the page does not show, of a source with no deployment profile', async () => {
    const hidden = { id: 'workspace_only', retention_days: 90, retention_legal_basis: 'Workspace terms' }
    route(() => ({ windows: [...windows, hidden], state: 'stripped' }))
    await saveAWindowOnSales()
    expect(sent('/settings/retention-windows')).toStrictEqual({ windows: [
      ...SAVED_WINDOWS,
      hidden,
    ] })
  })

  /** Saves a window on Sales CSV while the profiles' PUT fails (a 409: another admin changed the default). */
  async function saveAWindowWhileTheProfilesFail(client = createTestQueryClient()): Promise<User> {
    route(undefined, () => { throw new Error('409 the default changed') })
    const user = userEvent.setup()
    renderWithQueryClient(<SourcesManager />, client)
    await setPartnerWindowAndSave(user, await screen.findByRole('region', { name: 'Sales CSV' }))
    await screen.findByText(/The retention windows were saved/)
    return user
  }

  // Review finding: the windows go first, so a failed profiles' save must not read as nothing saved.
  it('says the windows were saved when the profiles then fail', async () => {
    await saveAWindowWhileTheProfilesFail()
    expect(screen.getByText(/The retention windows were saved/)).toHaveTextContent('409 the default changed')
  })

  it('keeps the saved windows when the profiles are read again after the failure, never the older read (frontend-10)', async () => {
    const client = createTestQueryClient()
    await saveAWindowWhileTheProfilesFail(client)

    // The admin reloads the profiles (the editor remounts on their new read); the windows' cached read is the older one.
    await act(() => client.refetchQueries({ queryKey: ['source-profiles'] }))

    await waitFor(() => { expect(screen.queryByText(/The retention windows were saved/)).not.toBeInTheDocument() })
    const region = screen.getByRole('region', { name: 'Sales CSV' })
    expect(within(region).getByRole('checkbox', { name: 'Keep reviews forever' })).not.toBeChecked()
  })

  it('does not send the saved windows again when the save is retried', async () => {
    const user = await saveAWindowWhileTheProfilesFail()
    await user.click(screen.getByRole('button', { name: 'Save' }))
    await waitFor(() => expect(fetchApi.mock.calls.filter(([path]) => path === '/settings/sources')).toHaveLength(3))
    expect(fetchApi.mock.calls.filter(([path, o]) => path === '/settings/retention-windows' && o?.method === 'PUT')).toHaveLength(1)
  })

  it('sends the profiles with no window', async () => {
    const user = userEvent.setup()
    renderWithQueryClient(<SourcesManager />)
    const region = await screen.findByRole('region', { name: 'Sales CSV' })
    await user.clear(within(region).getByLabelText('Label'))
    await user.type(within(region).getByLabelText('Label'), 'Sales')
    await user.click(screen.getByRole('button', { name: 'Save' }))
    await waitFor(() => expect(sent('/settings/sources')).toBeDefined())
    expect(sent('/settings/sources')).toMatchObject({ sources: [
      { id: 'sales_csv', retention_days: null, retention_legal_basis: null },
      { id: 'support_tickets', retention_days: null, retention_legal_basis: null },
    ] })
  })

  it('says the windows could not be loaded when their route fails', async () => {
    route(() => { throw new Error('503') })
    renderWithQueryClient(<SourcesManager />)
    expect(await screen.findByRole('status')).toHaveTextContent('The retention windows could not be loaded')
  })

  it('keeps the profiles editable when the windows cannot be loaded', async () => {
    const region = await supportWith(() => { throw new Error('503') })
    expect(within(region).getByLabelText('Personal data')).toHaveValue('redact')
  })

  it('shows no retention field when the windows cannot be loaded', async () => {
    const region = await supportWith(() => { throw new Error('503') })
    expect(within(region).queryByLabelText('Keep reviews forever')).toBeNull()
  })

  it('saves the profiles alone when the windows cannot be loaded', async () => {
    route(() => { throw new Error('503') })
    await renameSales()
    expect(fetchApi.mock.calls.filter(([path]) => path === '/settings/retention-windows').map(([, o]) => o?.method)).toStrictEqual(['GET'])
  })

  it('sends no windows when only a profile changed, so a save works while the windows are moving', async () => {
    await renameSales()
    expect(sent('/settings/retention-windows')).toBeUndefined()
  })

  it('shows the windows as unavailable while the upgrade step moves them', async () => {
    const region = await supportWith(() => ({ windows, state: 'written' }))
    expect(within(region).queryByLabelText('Keep reviews forever')).toBeNull()
  })

  it('treats a windows answer that does not parse as unavailable, never as no window', async () => {
    route(() => ({ windows: [{ id: 'support_tickets', retention_days: 'a year' }] }))
    renderWithQueryClient(<SourcesManager />)
    expect(await screen.findByRole('status')).toHaveTextContent('The retention windows could not be loaded')
  })
})
