/**
 * The counters' rebuild panel (8.00.00): the newest daily check with its mismatches and repair, a range checked
 * before it can start, the confirmation, the 409 when the scope already replays, and the job's progress; the range
 * rule (rebuildForm.ts) and the lenient answers (aggregatesRebuildApi.ts).
 */
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'

const mockFetchApi = vi.fn<(endpoint: string, options?: unknown) => Promise<unknown>>()
vi.mock('../../api/client', () => ({
  fetchApi: (endpoint: string, options?: unknown) => mockFetchApi(endpoint, options),
}))

import AggregatesRebuildPanel from './AggregatesRebuildPanel'
import { buildRange } from './rebuildForm'
import { normalizeChanges, normalizeRebuildState } from '../../api/aggregatesRebuildApi'

const CHECK = {
  day: '2026-12-09', checked_at: '2026-12-10T04:20:00+00:00', status: 'mismatch', items: 4, rows_checked: 9,
  mismatched_rows: 1, repair: 'Rebuild the counters of 2026-12-09',
  mismatches: [{ pk: 'METRIC#daily_total', day: '2026-12-09', field: 'count', stored: 3, expected: 4 }],
}
const RUNNING = {
  job_id: 'ab_0123456789ab', status: 'running', date_from: '2026-12-01', date_to: '2026-12-03', days_total: 3,
  days_done: 1, items: 12, rows_written: 3, rows_unchanged: 9, rows_zeroed: 1, rows_conflicted: 0, days_unsettled: 0,
  days_too_large: 0, days_empty: 0, started_by: 'alice', created_at: 't0',
}

function renderPanel() {
  const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  return render(<QueryClientProvider client={queryClient}><AggregatesRebuildPanel /></QueryClientProvider>)
}

/** A day `n` days before today (UTC), as the date inputs give it: the panel refuses a day after today. */
const daysAgo = (n: number): string => new Date(Date.now() - n * 24 * 60 * 60 * 1000).toISOString().slice(0, 10)
const FIRST = daysAgo(3)
const LAST = daysAgo(1)

function pickRange(from: string, to: string): void {
  fireEvent.change(screen.getByLabelText('From'), { target: { value: from } })
  fireEvent.change(screen.getByLabelText('To'), { target: { value: to } })
}

beforeEach(() => {
  vi.clearAllMocks()
  mockFetchApi.mockResolvedValue({ job: null, last_check: CHECK })
})

describe('AggregatesRebuildPanel', () => {
  it('shows the newest check, what differs and what repairs it', async () => {
    renderPanel()
    const check = await screen.findByTestId('aggregates-last-check')
    expect(within(check).getByText('Counters differ')).toBeInTheDocument()
    expect(within(check).getByText(/METRIC#daily_total · count: 3 → 4/)).toBeInTheDocument()
    expect(within(check).getByText('Rebuild the counters of 2026-12-09')).toBeInTheDocument()
  })

  it('starts only once the range is a bounded past one, after confirmation', async () => {
    const user = userEvent.setup()
    renderPanel()
    const start = await screen.findByRole('button', { name: 'Rebuild the counters' })
    expect(start).toBeDisabled()
    pickRange(FIRST, LAST)
    expect(start).toBeEnabled()
    mockFetchApi.mockResolvedValueOnce({ job: { ...RUNNING, status: 'queued', days_done: 0 } })
    await user.click(start)
    const dialog = await screen.findByRole('dialog')
    await user.click(within(dialog).getByRole('button', { name: 'Rebuild the counters' }))
    await waitFor(() => expect(mockFetchApi).toHaveBeenCalledWith('/settings/aggregates/rebuild', {
      method: 'POST', body: JSON.stringify({ date_from: FIRST, date_to: LAST }),
    }))
  })

  it('says another replay of the scope runs when the start is a 409', async () => {
    const user = userEvent.setup()
    renderPanel()
    await screen.findByLabelText('From')
    pickRange(FIRST, FIRST)
    mockFetchApi.mockRejectedValueOnce(new Error('API Error: 409'))
    await user.click(screen.getByRole('button', { name: 'Rebuild the counters' }))
    await user.click(within(await screen.findByRole('dialog')).getByRole('button', { name: 'Rebuild the counters' }))
    expect(await screen.findByRole('alert')).toHaveTextContent(/already running/)
  })

  it("shows a running rebuild's progress and keeps the start disabled", async () => {
    mockFetchApi.mockResolvedValue({ job: RUNNING, last_check: null })
    renderPanel()
    expect(await screen.findByText('2026-12-01 – 2026-12-03 · 1 of 3 days')).toBeInTheDocument()
    expect(screen.getByText('Set to zero')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Rebuild the counters' })).toBeDisabled()
  })
})

describe('the range rule', () => {
  const today = '2026-12-10'
  it.each([
    ['2026-12-01', '2026-12-03', true], ['2026-12-03', '2026-12-01', false], ['2026-12-01', '2026-12-11', false],
    ['2026-09-01', '2026-12-10', false], ['2026-09-10', '2026-12-10', true], ['2026-02-30', '2026-03-01', false],
    ['', '2026-12-01', false],
  ])('%s to %s is a range: %s', (from, to, ok) => {
    expect(buildRange(from, to, today) !== null).toBe(ok)
  })
})

describe('the answers, read leniently', () => {
  it('reads a drifted job as failed and drops a malformed mismatch row', () => {
    const state = normalizeRebuildState({ job: { ...RUNNING, status: 'exploded' },
      last_check: { ...CHECK, status: 'new', mismatches: [CHECK.mismatches[0], 'junk'] } })
    expect(state.job?.status).toBe('failed')
    expect(state.lastCheck?.status).toBe('mismatch')
    expect(state.lastCheck?.mismatches).toHaveLength(1)
    expect(normalizeRebuildState('nonsense')).toStrictEqual({ job: null, lastCheck: null })
  })

  it('keeps a comparison whose rows are well formed', () => {
    const changes = normalizeChanges({ job_id: 'rp_1', total: 3, kept_limit: 200, truncated: true, items: [
      { feedback_id: 'fb1', source_platform: 'web', fields: [{ field: 'category', values_kept: true, before: 'a', after: 'b' }] },
      42,
    ] })
    expect(changes.items).toHaveLength(1)
    expect(changes.truncated).toBe(true)
  })
})
