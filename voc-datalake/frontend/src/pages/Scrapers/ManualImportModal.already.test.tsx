/**
 * @fileoverview A paste confirmed again (7.184.00): `POST /scrapers/manual/confirm` answers 409 `paste_imported` with
 * the first import's `imported` (its queued reviews and when), and the dialog says so as information on the paste
 * step, never as a failure, and that pasting the reviews again imports a new copy. Any other refusal stays an error.
 */
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import ManualImportModal from './ManualImportModal'
import { useManualImportStore } from '../../store/manualImportStore'
import { ApiError } from '../../lib/errors'

const confirm = vi.fn<(...args: unknown[]) => unknown>()

vi.mock('../../api/scrapersApi', () => ({
  scrapersApi: { confirmManualImport: (...args: unknown[]) => confirm(...args) },
}))
// The policy note's source label (hooks/useDisplayLabels, tested on its own): no QueryClient in these tests.
vi.mock('../../hooks/useDisplayLabels', () => ({ useDisplayLabels: () => ({ source: () => 'Manual import' }) }))
vi.mock('../../api/invalidateFeedbackData', () => ({ useInvalidateFeedbackData: () => vi.fn() }))
vi.mock('../../api/importHistoryApi', async (importOriginal) => ({
  ...await importOriginal<typeof import('../../api/importHistoryApi')>(),
  useRefreshImportHistory: () => vi.fn(),
}))

const SENTENCE = 'This paste was imported already. To import a new copy, paste the reviews again.'
const importedAgain = (imported?: { count: number; at: string }) =>
  new ApiError(409, SENTENCE, 'paste_imported', undefined, undefined, imported)

async function confirmTheReview() {
  const user = userEvent.setup()
  render(<ManualImportModal />)
  await user.click(screen.getByRole('button', { name: /import 1 review/i }))
}

beforeEach(() => {
  confirm.mockReset()
  useManualImportStore.setState({
    isModalOpen: true, step: 'preview', jobId: 'job-123', sourceOrigin: 'g2', sourceUrl: 'https://example.com/reviews',
    parsedReviews: [{ text: 'Great product!', rating: 5, author: 'Ann', date: '2026-01-05', title: null }],
    unparsedSections: [],
  })
})

describe('a paste imported already', () => {
  it('says so with the first import\'s count, as information, and how to import a new copy', async () => {
    confirm.mockRejectedValue(importedAgain({ count: 1, at: '2026-11-29T18:00:04+00:00' }))
    await confirmTheReview()
    const notice = await screen.findByRole('status')
    expect(notice).toHaveTextContent(/This paste was imported already, on .* \(reviews queued: 1\)\./)
    expect(notice).toHaveTextContent('To import a new copy, paste the reviews again.')
    expect([screen.queryByRole('alert'), useManualImportStore.getState().step]).toStrictEqual([null, 'input'])
  })

  it('still says so when the answer gives no figures', async () => {
    confirm.mockRejectedValue(importedAgain())
    await confirmTheReview()
    expect(await screen.findByRole('status')).toHaveTextContent(SENTENCE)
  })

  it('keeps any other refusal an error', async () => {
    confirm.mockRejectedValue(new ApiError(409, 'This paste is being imported. Read the import history in a moment.',
      'paste_importing'))
    await confirmTheReview()
    expect(await screen.findByRole('alert')).toHaveTextContent('This paste is being imported.')
    expect(screen.queryByRole('status')).toBeNull()
  })
})
