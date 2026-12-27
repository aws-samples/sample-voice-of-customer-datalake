/**
 * The Lineage sheet and its door: which documents offer it; each cited sentence with its reviews, a resolved one linking
 * to the review and listing its keys in the lake, a hidden or erased one unavailable with no link; a document traced by
 * the reviews it was written from; "Load more" asking for the pending ids (`?ids=`) and adding what it traces; the
 * empty, loading and failed states.
 */
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { QueryClientProvider } from '@tanstack/react-query'
import { MemoryRouter } from 'react-router-dom'
import { createTestQueryClient } from '../../../test/query-client'
import { configStoreModule } from '../../../pages/Categories/categories-fixtures'
import { normalizeDocumentLineage } from '../../../api/sentenceLineageSchema'
import enDocuments from '../../../../public/locales/en/documents.json'
import enCommon from '../../../../public/locales/en/common.json'
import LineageDoor from './LineageDoor'
import { lineageOffered } from './lineageOffered'
import type { DocumentLineage } from '../../../api/sentenceLineageSchema'
import type { ProjectDocument } from '../../../api/types'

const api = vi.hoisted(() => ({
  getDocumentLineage: vi.fn<(projectId: string, documentId: string, ids: readonly string[]) => Promise<DocumentLineage>>(),
}))
vi.mock('../../../api/sentenceLineageApi', () => ({
  getDocumentLineage: (projectId: string, documentId: string, ids: readonly string[]) => api.getDocumentLineage(projectId, documentId, ids),
  sentenceLineageKeys: { document: (projectId: string, documentId: string) => ['document-lineage', projectId, documentId] },
}))
vi.mock('../../../store/configStore', () => configStoreModule())

const text = enDocuments.lineage

const RESOLVED = {
  feedback_id: 'r1', status: 'resolved', source_platform: 'webscraper', category: 'delivery', sentiment_label: 'negative',
  source_created_at: '2026-10-01T00:00:00Z',
  raw: { archived: true, current: 'raw/webscraper/2026/10/01/r1/aaaa.json',
    versions: [{ key: 'raw/webscraper/2026/10/01/r1/aaaa.json', last_modified: null }], truncated: false },
  silver: { versions: [{ key: 'silver/webscraper/r1/20261002T000000000000Z-bbbb.json', last_modified: null }], truncated: false },
}

const CITED = {
  document_id: 'doc-1', document_type: 'focus_group', traced_by: 'citations', cited_ids: ['r1', 'r2', 'r3'],
  sentences: [{ index: 0, text: 'Deliveries are late.', feedback_ids: ['r1', 'r2'] }, { index: 3, text: 'Tracking is vague.', feedback_ids: ['r3'] }],
  reviews: [RESOLVED, { feedback_id: 'r2', status: 'unavailable' }],
  pending_ids: ['r3'], pending_count: 1,
}

const DOC: ProjectDocument = {
  document_id: 'doc-1', document_type: 'focus_group', title: 'Focus group', content: 'Deliveries are late. [fb:r1]', created_at: '',
}

function renderDoor() {
  const user = userEvent.setup()
  render(
    <QueryClientProvider client={createTestQueryClient()}>
      <MemoryRouter initialEntries={['/projects/p1/documents/doc-1']}>
        <LineageDoor projectId="p1" document={DOC} />
      </MemoryRouter>
    </QueryClientProvider>,
  )
  return user
}

async function openSheet(answer: Record<string, unknown>) {
  api.getDocumentLineage.mockResolvedValueOnce(normalizeDocumentLineage(answer))
  const user = renderDoor()
  await user.click(screen.getByRole('button', { name: text.open }))
  return { user, sheet: screen.getByRole('dialog', { name: text.title }) }
}

const sentence = (sheet: HTMLElement, n: number) => within(sheet).getByRole('listitem', { name: `Sentence ${n}` })

/** Open the sheet on {@link CITED} and answer its first sentence once it shows. */
async function firstSentence(): Promise<HTMLElement> {
  const { sheet } = await openSheet(CITED)
  return within(sheet).findByRole('listitem', { name: 'Sentence 1' })
}

beforeEach(() => { api.getDocumentLineage.mockReset() })

describe('lineageOffered', () => {
  it('offers Lineage for a document that cites reviews or records the reviews it was written from', () => {
    expect(lineageOffered({ content: 'Late. [fb:r_1-a]' })).toBe(true)
    expect(lineageOffered({ content: 'Plain.', input_feedback_ids: ['r1'] })).toBe(true)
    expect(lineageOffered({ content: 'Plain. [FR:req1]', input_feedback_ids: [] })).toBe(false)
  })
})

describe('LineageSheet', () => {
  it('reads nothing until it is opened, then reads the document\u2019s lineage', async () => {
    api.getDocumentLineage.mockResolvedValue(normalizeDocumentLineage(CITED))
    const user = renderDoor()
    expect(api.getDocumentLineage).not.toHaveBeenCalled()
    await user.click(screen.getByRole('button', { name: text.open }))
    expect(api.getDocumentLineage).toHaveBeenCalledWith('p1', 'doc-1', [])
    expect(screen.getByRole('dialog', { name: text.title })).toHaveTextContent('Focus group')
  })

  it('shows each cited sentence with the reviews it cites', async () => {
    const { sheet } = await openSheet(CITED)
    expect(await within(sheet).findByText('Deliveries are late.')).toBeInTheDocument()
    const first = sentence(sheet, 1)
    expect(within(first).getByRole('list', { name: text.cites }).children).toHaveLength(2)
    expect(within(sentence(sheet, 4)).getByText('Tracking is vague.')).toBeInTheDocument()
  })

  it('links a resolved review to its review, with its category and where the lake keeps it', async () => {
    const first = await firstSentence()
    const link = within(first).getByRole('link', { name: text.openReview })
    expect(link.getAttribute('href')).toContain('review=r1')
    expect(within(first).getByText('delivery')).toBeInTheDocument()
    expect(within(first).getByText(text.keys.summary)).toBeInTheDocument()
  })

  it('lists a resolved review\u2019s bronze and silver keys in the lake', async () => {
    const first = await firstSentence()
    // Inside "Where the lake keeps it", a closed disclosure until the reader opens it.
    const bronze = within(first).getByRole('list', { name: text.keys.bronze, hidden: true })
    expect(bronze).toHaveTextContent('raw/webscraper/2026/10/01/r1/aaaa.json')
    expect(bronze).toHaveTextContent(text.keys.current)
    expect(within(first).getByRole('list', { name: text.keys.silver, hidden: true })).toHaveTextContent('silver/webscraper/r1/')
  })

  it('shows a hidden or erased review as unavailable, with no link', async () => {
    const first = await firstSentence()
    expect(within(first).getByTestId('lineage-unavailable')).toHaveTextContent(text.unavailable)
    expect(within(first).getAllByRole('link')).toHaveLength(1)
  })

  it('says a review left for later is not traced yet', async () => {
    const { sheet } = await openSheet(CITED)
    const last = await within(sheet).findByRole('listitem', { name: 'Sentence 4' })
    expect(last).toHaveTextContent(text.notTraced)
    expect(within(sheet).getByText('1 left to trace')).toBeInTheDocument()
  })

  it('Load more asks for the pending ids and traces them', async () => {
    const { user, sheet } = await openSheet(CITED)
    await within(sheet).findByRole('listitem', { name: 'Sentence 4' })
    api.getDocumentLineage.mockResolvedValueOnce(normalizeDocumentLineage({
      ...CITED, reviews: [{ ...RESOLVED, feedback_id: 'r3' }], pending_ids: [], pending_count: 0,
    }))
    await user.click(within(sheet).getByRole('button', { name: text.loadMore }))

    expect(api.getDocumentLineage).toHaveBeenLastCalledWith('p1', 'doc-1', ['r3'])
    expect(await within(sentence(sheet, 4)).findByRole('link', { name: text.openReview })).toBeInTheDocument()
    expect(within(sheet).queryByRole('button', { name: text.loadMore })).not.toBeInTheDocument()
  })

  it('traces a document that cites nothing inline by the reviews it was written from', async () => {
    const { sheet } = await openSheet({
      traced_by: 'evidence', evidence_count: 2, sentences: [],
      reviews: [RESOLVED, { feedback_id: 'r2', status: 'unavailable' }], pending_ids: [], pending_count: 0,
    })
    const list = await within(sheet).findByRole('list', { name: text.evidenceHeading })
    // One entry a review (each resolved one holds its own lists of keys, so count the list's own entries).
    expect(list.children).toHaveLength(2)
    expect(within(sheet).getByText(/the 2 reviews it was written from/)).toBeInTheDocument()
    expect(within(sheet).queryByRole('button', { name: text.loadMore })).not.toBeInTheDocument()
  })

  it('says when there is nothing to trace', async () => {
    const { sheet } = await openSheet({ sentences: [], reviews: [], pending_ids: [], pending_count: 0 })
    expect(await within(sheet).findByText(text.empty)).toBeInTheDocument()
  })

  it('offers a retry when the read fails', async () => {
    api.getDocumentLineage.mockRejectedValueOnce(new Error('boom'))
    const user = renderDoor()
    await user.click(screen.getByRole('button', { name: text.open }))
    const sheet = screen.getByRole('dialog', { name: text.title })
    expect(await within(sheet).findByRole('alert')).toHaveTextContent(enCommon.loadFailed.message)
  })
})
