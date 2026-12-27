/**
 * Sources without a profile (7.122.00): the scope's default PII policy above the profiles, saved by the page's one
 * Save; the legacy hint while none is saved; Add starts a profile at the new-profile default.
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import type { UserEvent } from '@testing-library/user-event'
import { createTestQueryClient, renderWithQueryClient } from '@test/query-client'
import { dimensionsWire, sourcesWire } from '@test/dimensionFixtures'

vi.mock('../../api/client', () => import('@test/fetchApiRoutes').then((m) => m.fetchApiClientModule()))
import { fetchApi, resetFetchApi, routeFetchApi } from '@test/fetchApiRoutes'
import { sourcesPageRoutes } from '@test/sourcesPageRoutes'
import { addWebscraperKeepSupportAndSave, keepSupportForeverAndSave, savedSourcesBody } from '@test/sourcesManagerSteps'
import SourcesManager from './SourcesManager'
import { ConfigScopeContext } from '../../workspace/configScope'
import { setCurrentWorkspace } from '../../workspace/currentWorkspace'
import { isRecord } from '../../lib/typeGuards'
vi.mock('../../api/invalidateFeedbackData', () => ({ useInvalidateFeedbackData: () => vi.fn() }))

const LEGACY_DEPLOYMENT = /created before privacy by default.*New deployments redact by default; switch this deployment's default/s
const WORKSPACE_DEFAULT = /Workspaces redact by default/

/** The settings routes, the stored default as given; a save answers like the server (the default saved once sent). */
function routeSources(defaultPii: string, saved: boolean): void {
  routeFetchApi({
    'GET /settings/sources': () => ({ ...sourcesWire, default_pii: defaultPii, default_pii_saved: saved }),
    'PUT /settings/sources': (body) => {
      const sent = isRecord(body) ? body : {}
      const chosen = typeof sent['default_pii'] === 'string' ? sent['default_pii'] : undefined
      // (the forms' policy as the server answers it: no forms profile here, so the default)
      return { success: true, sources: sent['sources'], default_pii: chosen ?? defaultPii, default_pii_saved: saved || chosen !== undefined, feedback_form_pii: chosen ?? defaultPii }
    },
    ...sourcesPageRoutes(), // the platform's windows (7.133.00), the dimensions, no job, no scraper
  })
}

const renderDeployment = () => renderWithQueryClient(
  <ConfigScopeContext.Provider value="deployment"><SourcesManager /></ConfigScopeContext.Provider>,
)

const field = () => screen.getByRole('group', { name: 'Sources without a profile' })

/** Once the page shows the profiles, picks each of `labels` in the default field, in turn. */
async function pickDefaults(user: UserEvent, ...labels: string[]): Promise<void> {
  await screen.findByRole('region', { name: 'Support tickets' })
  for (const label of labels) await user.click(within(field()).getByRole('radio', { name: label }))
}

/** A profile-only save (a profile added, Support tickets kept forever) on a page read with `stored` (saved or not):
 *  the body it sent. */
async function profileOnlySave(stored: string, saved: boolean): Promise<unknown> {
  routeSources(stored, saved)
  const user = userEvent.setup()
  renderDeployment()
  await addWebscraperKeepSupportAndSave(user)
  await putSent()
  return savedSourcesBody()
}

/** Waits for the deployment's `PUT /settings/sources`. */
const putSent = () => waitFor(() => expect(fetchApi).toHaveBeenCalledWith('/settings/sources', expect.objectContaining({ method: 'PUT' }), 'deployment'))

beforeEach(() => {
  resetFetchApi()
})

afterEach(() => {
  setCurrentWorkspace(null)
})

describe("the deployment's sources without a profile", () => {
  it('shows the legacy default with the hint to switch it while none is saved', async () => {
    routeSources('allow', false)
    renderDeployment()
    await screen.findByRole('region', { name: 'Support tickets' })
    expect(within(field()).getByRole('radio', { name: 'Keep as received' })).toBeChecked()
    expect(within(field()).getByText(LEGACY_DEPLOYMENT)).toBeInTheDocument()
    // Each policy keeps its own hint.
    expect(within(field()).getByRole('radio', { name: 'Redact' })).toHaveAccessibleDescription(/Emails, phone numbers/)
  })

  it('shows a saved default without the hint', async () => {
    routeSources('redact', true)
    renderDeployment()
    await screen.findByRole('region', { name: 'Support tickets' })
    expect(within(field()).getByRole('radio', { name: 'Redact' })).toBeChecked()
    expect(screen.queryByText(LEGACY_DEPLOYMENT)).not.toBeInTheDocument()
  })

  /** With the default `pii` (saved or not), the "Personal data" field of a profile added now. */
  async function addedProfilePii(pii: string, saved: boolean): Promise<HTMLElement | undefined> {
    routeSources(pii, saved)
    const user = userEvent.setup()
    renderDeployment()
    await user.type(await screen.findByLabelText('Add a source profile'), 'webscraper{Enter}')
    return screen.getAllByLabelText('Personal data').at(-1)
  }

  it('starts a new profile at Redact while no default is saved', async () => {
    expect(await addedProfilePii('allow', false)).toHaveValue('redact')
  })

  it('starts a new profile at the saved default', async () => {
    expect(await addedProfilePii('summary_only', true)).toHaveValue('summary_only')
  })

  it('saves the profiles without a default while the page leaves the legacy one untouched', async () => {
    const body = await profileOnlySave('allow', false)
    expect(body).not.toHaveProperty('default_pii')
    expect(body).toMatchObject({ sources: [{ id: 'sales_csv' }, { id: 'support_tickets' }, { id: 'webscraper', pii: 'redact' }] })
  })

  it('never re-sends a saved default the admin did not touch (a stale page cannot put it back over a newer one)', async () => {
    const body = await profileOnlySave('allow', true)
    expect(body).not.toHaveProperty('default_pii')
    expect(body).not.toHaveProperty('default_pii_read')
  })

  it("sends back the row's version it read (8.00.00), so another admin's save since is a 409, never replaced", async () => {
    routeFetchApi({
      'GET /settings/sources': () => ({ ...sourcesWire, default_pii: 'redact', default_pii_saved: true, etag: 'read-1' }),
      'PUT /settings/sources': (body) => ({ success: true, sources: isRecord(body) ? body['sources'] : [],
        default_pii: 'redact', default_pii_saved: true, feedback_form_pii: 'redact', etag: 'saved-2' }),
      ...sourcesPageRoutes(),
    })
    const user = userEvent.setup()
    renderDeployment()
    await addWebscraperKeepSupportAndSave(user)
    await putSent()
    expect(savedSourcesBody()).toMatchObject({ base_etag: 'read-1' })
  })

  it.each([
    ['allow', false, 'Redact', 'redact', null],
    ['summary_only', true, 'Redact', 'redact', 'summary_only'],
  ] as const)('sends a default switched from %s (saved %s) with the default it read', async (stored, saved, label, sent, read) => {
    routeSources(stored, saved)
    const user = userEvent.setup()
    renderDeployment()
    await pickDefaults(user, label)
    await keepSupportForeverAndSave(user)
    await waitFor(() => expect(savedSourcesBody()).toMatchObject({ default_pii: sent }))
    expect(savedSourcesBody()).toHaveProperty('default_pii_read', read)
  })

  it("caches the saved answer for the form builder's reads too, outside a workspace", async () => {
    routeSources('allow', false)
    // (kept without an observer: the form builder's query is not mounted here)
    const client = createTestQueryClient({ gcTime: Infinity })
    const user = userEvent.setup()
    renderWithQueryClient(<ConfigScopeContext.Provider value="deployment"><SourcesManager /></ConfigScopeContext.Provider>, client)
    await pickDefaults(user, 'Redact')
    await keepSupportForeverAndSave(user)
    const saved = { defaultPii: 'redact', defaultPiiSaved: true, formsPii: 'redact' }
    // The page's own (deployment) key, and the workspace-scope key the form builder's notice reads.
    await waitFor(() => expect(client.getQueryData(['source-profiles', 'settings', 'deployment'])).toMatchObject(saved))
    expect(client.getQueryData(['source-profiles', 'settings'])).toMatchObject(saved)
  })

  it('saves Keep as received picked again on an old deployment: the admin chose it (audited, the hint goes)', async () => {
    routeSources('allow', false)
    const user = userEvent.setup()
    renderDeployment()
    await pickDefaults(user, 'Redact', 'Keep as received')
    await addWebscraperKeepSupportAndSave(user)
    await waitFor(() => expect(savedSourcesBody()).toMatchObject({ default_pii: 'allow' }))
    expect(savedSourcesBody()).toHaveProperty('default_pii_read', null)
  })

  it('sends no default when the admin switches it and back', async () => {
    routeSources('redact', true)
    const user = userEvent.setup()
    renderDeployment()
    await pickDefaults(user, 'Keep as received', 'Redact')
    await addWebscraperKeepSupportAndSave(user)
    await putSent()
    expect(savedSourcesBody()).not.toHaveProperty('default_pii')
  })

  it('saves a switched default with the profiles, then shows it saved without the hint', async () => {
    routeSources('allow', false)
    const user = userEvent.setup()
    renderDeployment()
    await pickDefaults(user, 'Redact')
    await keepSupportForeverAndSave(user)
    await waitFor(() => expect(savedSourcesBody()).toMatchObject({ default_pii: 'redact' }))
    expect(savedSourcesBody()).toMatchObject({ sources: [{ id: 'sales_csv' }, { id: 'support_tickets' }] })
    await waitFor(() => expect(screen.queryByText(LEGACY_DEPLOYMENT)).not.toBeInTheDocument())
    expect(within(field()).getByRole('radio', { name: 'Redact' })).toBeChecked()
  })

  it('no longer says every source keeps everything when there is no profile', async () => {
    routeFetchApi({
      'GET /settings/sources': () => ({ sources: [], default_pii: 'redact', default_pii_saved: true }),
      'GET /settings/dimensions': () => dimensionsWire,
      'GET /settings/erasure': () => ({ jobs: [] }),
      'GET /scrapers': () => ({ scrapers: [] }),
    })
    renderDeployment()
    expect(await screen.findByText(/No profiles yet/)).not.toHaveTextContent(/keeps everything/)
    expect(screen.getByText(/No profiles yet/)).toHaveTextContent('the policy above')
  })
})

describe("a workspace's sources without a profile", () => {
  it('says workspaces redact by default while none is saved', async () => {
    setCurrentWorkspace({ id: 'ws_1', slug: 'team', name: 'Team', role: 'admin' })
    routeSources('redact', false)
    renderWithQueryClient(<SourcesManager withErasure={false} />)
    await screen.findByRole('region', { name: 'Support tickets' })
    expect(within(field()).getByRole('radio', { name: 'Redact' })).toBeChecked()
    expect(within(field()).getByText(WORKSPACE_DEFAULT)).toBeInTheDocument()
    expect(screen.queryByText(LEGACY_DEPLOYMENT)).not.toBeInTheDocument()
  })
})
