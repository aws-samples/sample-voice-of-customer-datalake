/**
 * @fileoverview SourceCard's "Last scheduled run here" (8.00.00, G13): inside a workspace `GET /sources/status` names
 * each plugin's newest scheduled run there (`scheduled_run`), and the card shows its status, when it ran, the items it
 * found and its errors as the API gives them, since a workspace's admins read no system log. Nothing outside the
 * workspace's scope: outside a workspace, or in the deployment's scope inside one (the server names none there; the
 * dev mock, which reads no header, answers it everywhere).
 * @module pages/Settings/SourceCard.scheduledRun.test
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { screen, within } from '@testing-library/react'
import { renderWithQueryClient } from '../../test/query-client'
import SourceCard from './SourceCard'
import type { PluginManifest } from '../../plugins/types'
import { setCurrentWorkspace } from '../../workspace/currentWorkspace'
import { ConfigScopeContext } from '../../workspace/configScope'
import { ACME } from '../../test/workspaceFixtures'

const mockGetSourcesStatus = vi.fn<(...args: unknown[]) => unknown>()

vi.mock('../../api/client', () => ({
  api: {
    getIntegrationStatus: () => Promise.resolve({}),
    getSourcesStatus: () => mockGetSourcesStatus(),
    enableSource: vi.fn(),
    disableSource: vi.fn(),
    resetSource: vi.fn(),
    updateIntegrationCredentials: vi.fn(),
    testIntegration: vi.fn(),
  },
}))

vi.mock('../../components/S3ImportExplorer/S3ImportExplorer', () => ({ default: () => null }))

const manifest: PluginManifest = {
  id: 'app_reviews_ios',
  name: 'iOS Reviews',
  icon: 'iOS',
  enabled: true,
  description: 'App Store reviews',
  config: [],
  hasIngestor: true,
  hasWebhook: false,
  hasS3Trigger: false,
}

const minutesAgo = (n: number) => new Date(Date.now() - n * 60 * 1000).toISOString()

const STOREFRONT_ERROR = 'Example App: 3 storefronts failed (HTTP 403 x3)'
const COMPLETED = {
  status: 'completed', started_at: minutesAgo(35), completed_at: minutesAgo(34), items_found: 2, errors: [STOREFRONT_ERROR],
}

function statusWith(scheduledRun: object) {
  return { sources: { app_reviews_ios: { enabled: true, exists: true, scheduled_run: scheduledRun } } }
}

function renderCard(scope: 'workspace' | 'deployment' = 'workspace') {
  return renderWithQueryClient(
    <ConfigScopeContext.Provider value={scope}>
      <SourceCard manifest={manifest} apiEndpoint="https://api.example.com" isAdmin />
    </ConfigScopeContext.Provider>,
  )
}

describe('SourceCard: the last scheduled run in a workspace', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    setCurrentWorkspace(ACME)
  })
  afterEach(() => { setCurrentWorkspace(null) })

  it('shows its status, when it ran, the items it found and its errors as the API gives them', async () => {
    mockGetSourcesStatus.mockResolvedValue(statusWith(COMPLETED))
    renderCard()

    expect(await screen.findByText('Last scheduled run here')).toBeInTheDocument()
    expect(screen.getByText('Completed with errors')).toBeInTheDocument()
    expect(screen.getByText('Started 35m ago · Finished 34m ago · Items found: 2')).toBeInTheDocument()
    const errors = screen.getByRole('list', { name: 'Errors of the last scheduled run' })
    expect(within(errors).getAllByRole('listitem').map((item) => item.textContent)).toStrictEqual([STOREFRONT_ERROR])
  })

  it('says Completed for a run with no errors, and lists none', async () => {
    mockGetSourcesStatus.mockResolvedValue(statusWith({ ...COMPLETED, errors: [] }))
    renderCard()

    expect(await screen.findByText('Completed')).toBeInTheDocument()
    expect(screen.queryByRole('list', { name: 'Errors of the last scheduled run' })).not.toBeInTheDocument()
  })

  it('says Failed for a run that ended in an error, with the error', async () => {
    mockGetSourcesStatus.mockResolvedValue(statusWith({ ...COMPLETED, status: 'error', items_found: 0, errors: ['HTTPError'] }))
    renderCard()

    expect(await screen.findByText('Failed')).toBeInTheDocument()
    expect(screen.getByRole('listitem')).toHaveTextContent('HTTPError')
  })

  it('says Running for a run under way, with no finish time', async () => {
    mockGetSourcesStatus.mockResolvedValue(statusWith({ ...COMPLETED, status: 'running', completed_at: null, errors: [] }))
    renderCard()

    expect(await screen.findByText('Running')).toBeInTheDocument()
    expect(screen.getByText('Started 35m ago · Items found: 2')).toBeInTheDocument()
  })

  it('lists the first three errors and counts the rest', async () => {
    const errors = ['A: HTTP 403', 'B: HTTP 403', 'C: Timeout', 'D: ConnectionError', 'E: ValueError']
    mockGetSourcesStatus.mockResolvedValue(statusWith({ ...COMPLETED, errors }))
    renderCard()

    const list = await screen.findByRole('list', { name: 'Errors of the last scheduled run' })
    expect(within(list).getAllByRole('listitem').map((item) => item.textContent)).toStrictEqual(errors.slice(0, 3))
    expect(screen.getByText('More errors: 2')).toBeInTheDocument()
  })

  it.each([
    ['never_run', 'No scheduled run here in the last day.'],
    ['unknown', 'The last scheduled run could not be read.'],
  ])('says so for %s', async (status, text) => {
    mockGetSourcesStatus.mockResolvedValue(statusWith({ status }))
    renderCard()

    expect(await screen.findByText(text)).toBeInTheDocument()
    expect(screen.queryByText('Last scheduled run here')).not.toBeInTheDocument()
  })

  it('names a status it does not know as the server sent it', async () => {
    mockGetSourcesStatus.mockResolvedValue(statusWith({ ...COMPLETED, status: 'paused' }))
    renderCard()

    expect(await screen.findByText('Status: paused')).toBeInTheDocument()
  })

  it("shows nothing in the deployment's scope, where the server names no run", async () => {
    mockGetSourcesStatus.mockResolvedValue(statusWith(COMPLETED))
    renderCard('deployment')

    expect(await screen.findByText('Enabled')).toBeInTheDocument()
    expect(screen.queryByText('Last scheduled run here')).not.toBeInTheDocument()
  })
})

describe('SourceCard: no scheduled run outside a workspace', () => {
  it('shows nothing, even when an answer names one', async () => {
    mockGetSourcesStatus.mockResolvedValue(statusWith(COMPLETED))
    renderCard()

    expect(await screen.findByText('Enabled')).toBeInTheDocument()
    expect(screen.queryByText('Last scheduled run here')).not.toBeInTheDocument()
    expect(screen.queryByText(STOREFRONT_ERROR)).not.toBeInTheDocument()
  })
})
