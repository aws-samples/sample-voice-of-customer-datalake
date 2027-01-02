/**
 * The assistant's `import_reviews`: an approved import is a run of the import history (it goes through the JSON
 * upload route, which records one), so the history open beside the assistant shows it (7.614.00), with the
 * feedback reads it already refreshed.
 */
import { describe, expect, it, vi } from 'vitest'
import { createTestQueryClient } from '@test/query-client'
import { importHistoryKey } from '../../api/importHistoryApi'
import { importReviews } from './reviewImportExecutors'

vi.mock('../../api/scrapersApi', () => ({
  scrapersApi: { uploadJsonFeedback: vi.fn(() => Promise.resolve({ success: true, imported_count: 1, errors: [] })) },
}))

describe('importReviews', () => {
  it('refreshes the import history (every page and run of it) once the rows are sent', async () => {
    const queryClient = createTestQueryClient()
    const invalidate = vi.spyOn(queryClient, 'invalidateQueries')

    await importReviews({ source_name: 'Pasted reviews', items: [{ text: 'The checkout is slow' }] }, { queryClient })

    expect(invalidate).toHaveBeenCalledWith({ queryKey: importHistoryKey() })
  })
})
