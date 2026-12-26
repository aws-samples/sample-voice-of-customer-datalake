/**
 * Sources editor and erasure: profiles render with their policy, edits save as
 * one list, a bad retention blocks the save, and an erasure asks first, sends
 * the value once, clears it, and lists the job by its hash.
 */
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { renderWithQueryClient } from '@test/query-client'
import { dimensionsWire, sourcesWire, supportProfile } from '@test/dimensionFixtures'

vi.mock('../../api/client', () => import('@test/fetchApiRoutes').then((m) => m.fetchApiClientModule()))
import { fetchApi, resetFetchApi, routeFetchApi, sentFetchApiBody } from '@test/fetchApiRoutes'
import { sourcesPageRoutes } from '@test/sourcesPageRoutes'
import { addWebscraperKeepSupportAndSave, savedSourcesBody } from '@test/sourcesManagerSteps'
import SourcesManager from './SourcesManager'
const mockAfterIngest = vi.fn()
vi.mock('../../api/invalidateFeedbackData', () => ({ useInvalidateFeedbackData: () => mockAfterIngest }))

const job = { job_id: 'er_0123456789ab', status: 'completed', field: 'email', value_hash: 'a1b2c3d4e5f6a7b8', deleted_items: 3, deleted_objects: 3, started_by: 'admin', created_at: '2026-01-01' }

/** The settings routes, with `jobs` as the stored erasure jobs. */
function routeSettings(jobs: unknown[] = []): void {
  routeFetchApi({
    'GET /settings/sources': () => sourcesWire,
    'PUT /settings/sources': (body) => body,
    ...sourcesPageRoutes(), // the platform's windows (7.133.00); the routes below override the rest
    'GET /settings/dimensions': () => dimensionsWire,
    'GET /settings/erasure': () => ({ jobs }),
    'POST /settings/erasure': () => ({ job }),
    'GET /scrapers': () => ({ scrapers: [{ id: 's1', name: 'trustpilot_reviews' }, { id: 's2', name: 'Shop Reviews' }] }),
  })
}

beforeEach(() => {
  resetFetchApi()
  mockAfterIngest.mockReset()
  routeSettings()
})

describe('SourcesManager', () => {
  it('shows the stored policy of each profile', async () => {
    renderWithQueryClient(<SourcesManager />)
    const support = await screen.findByRole('region', { name: 'Support tickets' })
    expect(within(support).getByLabelText('Personal data')).toHaveValue('redact')
    expect(within(support).getByLabelText('Delete reviews older than (days)')).toHaveValue(365)
    expect(within(support).getByRole('switch', { name: /Restricted/ })).toBeChecked()
  })

  it('saves a new profile with the contract defaults, and an edited one as changed', async () => {
    const user = userEvent.setup()
    renderWithQueryClient(<SourcesManager />)
    await addWebscraperKeepSupportAndSave(user)
    await waitFor(() => expect(fetchApi).toHaveBeenCalledWith('/settings/sources', expect.objectContaining({ method: 'PUT' })))
    expect(savedSourcesBody()).toStrictEqual({ sources: [
      { id: 'sales_csv', label: 'Sales CSV', pii: 'allow', retention_days: null, retention_legal_basis: null, restricted: false, dimension_defaults: { user_type: 'partner' }, tags: ['sales'] },
      { ...supportProfile, retention_days: null, retention_legal_basis: null },
      // (7.122.00: a new profile starts at redact while the scope saved no default)
      { id: 'webscraper', label: 'webscraper', pii: 'redact', retention_days: null, retention_legal_basis: null, restricted: false, dimension_defaults: {}, tags: [] },
    ] })
    // A profile change changes what the feedback reads return (restricted, PII): they refresh.
    await waitFor(() => { expect(mockAfterIngest).toHaveBeenCalledExactlyOnceWith() })
  })

  it('flags a retention period saved without a legal basis and blocks the save until one is given', async () => {
    const user = userEvent.setup()
    renderWithQueryClient(<SourcesManager />)
    const support = await screen.findByRole('region', { name: 'Support tickets' })
    expect(within(support).getByRole('alert')).toHaveTextContent('No legal basis is recorded for this retention period')
    const basis = within(support).getByLabelText('Legal basis')
    await user.type(basis, 'x')
    await user.clear(basis)
    await user.tab()
    expect(screen.getByText('Support tickets: give the legal basis of the retention period.')).toHaveAttribute('role', 'status')
    expect(screen.getByRole('button', { name: 'Save' })).toBeDisabled()
  })

  it('saves a retention period with the legal basis typed for it, trimmed', async () => {
    const user = userEvent.setup()
    renderWithQueryClient(<SourcesManager />)
    const support = await screen.findByRole('region', { name: 'Support tickets' })
    // Pasted, one input event (typing it re-rendered the whole editor per key, which load turned into a timeout).
    await user.click(within(support).getByLabelText('Legal basis'))
    await user.paste(' DPA with the ticketing vendor, 12 months ')
    await user.click(screen.getByRole('button', { name: 'Save' }))
    await waitFor(() => expect(fetchApi).toHaveBeenCalledWith('/settings/sources', expect.objectContaining({ method: 'PUT' })))
    // Since 7.133.00 the window goes to the platform's row, not into the profile.
    expect(sentFetchApiBody('/settings/retention-windows', 'PUT')).toStrictEqual({ windows: [
      { id: 'support_tickets', retention_days: 365, retention_legal_basis: 'DPA with the ticketing vendor, 12 months' },
    ] })
  })

  it('blocks a save while a retention is out of range', async () => {
    const user = userEvent.setup()
    renderWithQueryClient(<SourcesManager />)
    const days = within(await screen.findByRole('region', { name: 'Support tickets' })).getByLabelText('Delete reviews older than (days)')
    await user.clear(days)
    await user.type(days, '7')
    // Validated on blur / submit: leaving the field shows why.
    await user.tab()
    expect(screen.getByText(/Support tickets: retention must be 30-3,650 days/)).toHaveAttribute('role', 'status')
    expect(screen.getByRole('button', { name: 'Save' })).toBeDisabled()
  })

  it('suggests a scraper whose name is a valid source id, never the webscraper plugin id', async () => {
    const { container } = renderWithQueryClient(<SourcesManager />)
    await waitFor(() => expect(container.querySelector('datalist option[value="trustpilot_reviews"]')).not.toBeNull())
    expect(container.querySelector('datalist option[value="webscraper"]')).toBeNull()
    expect(container.querySelector('datalist option[value="Shop Reviews"]')).toBeNull()
  })

    it('refuses an id that already has a profile', async () => {
    const user = userEvent.setup()
    renderWithQueryClient(<SourcesManager />)
    await user.type(await screen.findByLabelText('Add a source profile'), 'sales_csv')
    expect(screen.getByText('That source already has a profile.')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Add' })).toBeDisabled()
  })

  // Live finding: a profile whose label is its id read "radar_example_air radar_example_air".
  it('names a profile without its own label by the readable source name, the id only as a tooltip', async () => {
    const user = userEvent.setup()
    renderWithQueryClient(<SourcesManager />)
    await user.type(await screen.findByLabelText('Add a source profile'), 'radar_example_air{Enter}')

    const region = screen.getByRole('region', { name: 'Radar · Example air' })
    expect(within(region).getByText('Radar · Example air')).toHaveAccessibleDescription('radar_example_air')
    expect(within(region).queryByText('radar_example_air')).not.toBeInTheDocument()
  })
})

describe('ErasurePanel', () => {
  /** Mount the sources manager and find its erasure panel. */
  const openErasurePanel = async () => {
    const user = userEvent.setup()
    renderWithQueryClient(<SourcesManager />)
    const panel = await screen.findByRole('region', { name: "Erase one person's feedback" })
    return { user, panel }
  }

  it('asks first, sends the value and the legal basis once, clears them and lists the job by hash', async () => {
    const { user, panel } = await openErasurePanel()
    await user.selectOptions(within(panel).getByLabelText('Match on'), 'email')
    await user.type(within(panel).getByLabelText('Value'), 'ana@example.com')
    await user.selectOptions(within(panel).getByLabelText('Within source'), 'support_tickets')
    await user.type(within(panel).getByLabelText('Legal basis'), 'GDPR art. 17 request #123')
    routeSettings([{ ...job, legal_basis: 'GDPR art. 17 request #123' }])
    await user.click(within(panel).getByRole('button', { name: 'Erase' }))
    await user.click(within(await screen.findByRole('dialog')).getByRole('button', { name: 'Erase' }))
    await waitFor(() => expect(fetchApi).toHaveBeenCalledWith('/settings/erasure', { method: 'POST', body: JSON.stringify({
      field: 'email', value: 'ana@example.com', legal_basis: 'GDPR art. 17 request #123', source: 'support_tickets',
    }) }, 'workspace'))
    expect([within(panel).getByLabelText('Value'), within(panel).getByLabelText('Legal basis')].map((input) => input.getAttribute('value')))
      .toStrictEqual(['', ''])
    expect(await within(panel).findByText('a1b2c3d4e5f6')).toBeInTheDocument()
    expect(within(panel).getByText('Legal basis: GDPR art. 17 request #123')).toBeInTheDocument()
  })

  it('keeps Erase off until a legal basis is given', async () => {
    const { user, panel } = await openErasurePanel()
    await user.type(within(panel).getByLabelText('Value'), 'Jordan P.')
    expect(within(panel).getByRole('button', { name: 'Erase' })).toBeDisabled()
    await user.type(within(panel).getByLabelText('Legal basis'), 'GDPR art. 17 request #9')
    expect(within(panel).getByRole('button', { name: 'Erase' })).toBeEnabled()
  })

  it('lists the uploaded files a job kept for review', async () => {
    const files = { count: 1, keys: ['raw/csv_upload/2026/01/01/job.csv'] }
    routeSettings([{ ...job, files_needing_review: files }])
    renderWithQueryClient(<SourcesManager />)
    const panel = await screen.findByRole('region', { name: "Erase one person's feedback" })
    expect(await within(panel).findByText(/^Uploaded files kept, because they also hold rows that were not erased \(nothing was deleted from them\)/)).toHaveTextContent(': 1. Review them:')
    expect(within(panel).getByText('raw/csv_upload/2026/01/01/job.csv')).toBeInTheDocument()
  })

  it.each(['source_id', 'csv_row_id'])('needs a source before a %s erasure can start', async (field) => {
    const { user, panel } = await openErasurePanel()
    await user.selectOptions(within(panel).getByLabelText('Match on'), field)
    await user.type(within(panel).getByLabelText('Value'), 'row-7')
    await user.type(within(panel).getByLabelText('Legal basis'), 'GDPR art. 17 request #7')
    expect(within(panel).getByRole('button', { name: 'Erase' })).toBeDisabled()
    expect(within(panel).getByLabelText('Within source')).toHaveAccessibleDescription('An id is unique only within its source: choose the source.')
    await user.selectOptions(within(panel).getByLabelText('Within source'), 'support_tickets')
    expect(within(panel).getByRole('button', { name: 'Erase' })).toBeEnabled()
  })
})
