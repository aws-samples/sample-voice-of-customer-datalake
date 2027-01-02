/**
 * @fileoverview A CSV dataset upload's run says how many of its unchanged rows were linked to its file (7.183.00,
 * `links_queued`): what an erasure of their items will find. Any other run says nothing of links.
 */
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { screen } from '@testing-library/react'
import { renderWithQueryClient } from '@test/query-client'

const get = vi.fn<(runId: string) => unknown>()

vi.mock('../../api/importHistoryApi', async (importOriginal) => {
  const actual = await importOriginal<typeof import('../../api/importHistoryApi')>()
  return { ...actual, importHistoryApi: { list: vi.fn(), get: (runId: string) => get(runId) } }
})

const { default: ImportRunDetail } = await import('./ImportRunDetail')
const { normalizeImportRunDetail } = await import('../../api/importHistoryApi')

const run = (extra: Record<string, unknown>) => normalizeImportRunDetail({ run: {
  run_id: 'run-csv', method: 'csv', source: 'Example Air survey', actor: 'sub-1', actor_email: '',
  started_at: '2026-11-29T10:00:00+00:00', finished_at: '2026-11-29T10:00:04+00:00',
  counts: { received: 250, imported: 0, skipped: 250, duplicate: 0, failed: 0 }, status: 'completed',
  warning_count: 0, error_count: 0, truncated: false, raw_s3_key: 's3://raw/raw/csv_upload/x.csv', warnings: [], errors: [],
  ...extra,
} })

beforeEach(() => { get.mockReset() })

describe('an import run\'s links', () => {
  it('says how many unchanged rows were linked to the file', async () => {
    get.mockResolvedValue(run({ links_queued: 250 }))
    renderWithQueryClient(<ImportRunDetail runId="run-csv" onClose={() => {}} />)
    const label = await screen.findByText('Unchanged rows queued to link to this file')
    expect(label.nextElementSibling?.textContent).toBe('250')
  })

  it('says nothing of links for a run without them', async () => {
    get.mockResolvedValue(run({ links_queued: null }))
    renderWithQueryClient(<ImportRunDetail runId="run-csv" onClose={() => {}} />)
    await screen.findByText('s3://raw/raw/csv_upload/x.csv')
    expect(screen.queryByText('Unchanged rows queued to link to this file')).toBeNull()
  })
})
