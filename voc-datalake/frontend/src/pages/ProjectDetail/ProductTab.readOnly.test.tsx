/**
 * @fileoverview The Product tab for a viewer (`project.access.can_edit === false`).
 *
 * Every write on this tab — per-field autosave, uploads and deletes of product
 * docs, the report job, and the assistant interview that ends in an
 * `update_product_context` card — is refused by the project gate with 403. A viewer
 * therefore gets the description and the uploaded docs to read, and none of the
 * controls that could only fail.
 */
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { screen, waitFor } from '@testing-library/react'
import { renderWithQueryClient } from '@test/query-client'
import ProductTab from './ProductTab'
import { emptyProductContext } from './productContextFields'
import type { ProductDoc } from '../../api/projectTypes'

const api = vi.hoisted(() => ({
  getProductContext: vi.fn(),
  updateProductContext: vi.fn(),
  listProductDocs: vi.fn(),
  deleteProductDoc: vi.fn(),
  generateProductReport: vi.fn(),
  getProductDocUploadUrl: vi.fn(),
  getJobs: vi.fn(),
  getLatestProductProposal: vi.fn(),
  acceptProductProposal: vi.fn(),
  startProductExtract: vi.fn(),
}))
vi.mock('../../api/projectsApi', () => ({ projectsApi: api }))
vi.mock('./CompanyContextStrip', () => import('./product-tab-fixtures').then((m) => m.companyStripModule()))

const readyDoc: ProductDoc = {
  doc_id: 'doc-1',
  filename: 'brief.md',
  content_type: 'text/markdown',
  size_bytes: 2048,
  status: 'ready',
  extracted_chars: 900,
  error: null,
  created_at: new Date().toISOString(),
  source_kind: 'file',
  injection_flag: false,
  method: 'text',
  pages: null,
  truncated: false,
  url: null,
  final_url: null,
  title: null,
  interview_mode: null,
}

/** Renders the tab for a viewer and waits until the uploaded doc is listed. */
async function renderReadOnlyWithDocs() {
  renderWithQueryClient(<ProductTab canEdit={false} projectId="proj-1" />)
  await waitFor(() => expect(screen.getByText('brief.md')).toBeInTheDocument())
}

describe('ProductTab for a viewer', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    api.getProductContext.mockResolvedValue({ context: { ...emptyProductContext(), product_name: 'VoC' } })
    api.listProductDocs.mockResolvedValue({ docs: [readyDoc] })
    api.getJobs.mockResolvedValue({ success: true, jobs: [] })
    api.getLatestProductProposal.mockResolvedValue({ proposal: null, context: emptyProductContext(), field_meta: {}, sources: [readyDoc] })
  })

  it('shows the description fields disabled, so no blur can save', async () => {
    renderWithQueryClient(<ProductTab canEdit={false} projectId="proj-1" />)

    const field = await screen.findByLabelText(/product name/i)
    expect(field).toHaveValue('VoC')
    expect(field).toBeDisabled()
    expect(screen.getByLabelText(/current state/i)).toBeDisabled()
    expect(screen.getByLabelText(/target users/i)).toBeDisabled()
  })

  it('offers neither the AI assistant interview nor the report', async () => {
    renderWithQueryClient(<ProductTab canEdit={false} projectId="proj-1" />)
    await screen.findByLabelText(/product name/i)

    expect(screen.queryByRole('button', { name: /fill with ai assistant/i })).not.toBeInTheDocument()
    expect(screen.queryByRole('button', { name: /generate report/i })).not.toBeInTheDocument()
  })

  it('lists the uploaded docs read-only: no drop zone and no Delete', async () => {
    await renderReadOnlyWithDocs()
    expect(screen.queryByRole('button', { name: /drop files/i })).not.toBeInTheDocument()
    expect(screen.queryByRole('button', { name: /delete/i })).not.toBeInTheDocument()
  })

  it('never issues a write while read-only', async () => {
    await renderReadOnlyWithDocs()

    const writes = [api.updateProductContext, api.deleteProductDoc, api.startProductExtract, api.acceptProductProposal]
    expect(writes.map((write) => write.mock.calls.length)).toStrictEqual([0, 0, 0, 0])
  })

  it('offers no Extract, link, answers or voice, and reads the questions only (7.104.00)', async () => {
    renderWithQueryClient(<ProductTab canEdit={false} projectId="proj-1" />)
    await waitFor(() => expect(screen.getByText('brief.md')).toBeInTheDocument())

    expect(screen.queryAllByRole('button', { name: /extract|type answers|talk it through|answer in the ai chat/i })).toStrictEqual([])
    expect(screen.queryByLabelText('Add a link')).not.toBeInTheDocument()
    expect(screen.getByRole('region', { name: 'Questions' })).toHaveTextContent('In one sentence, what does it do and for whom?')
  })
})
