/**
 * @fileoverview The Knowledge review's **Reject** (the owner's 08:48): beside Approve, a draft is rejected with a reason
 * (required, sent as `{reason}` and nothing else); a rejected version shows as Rejected with who, when and why, and can
 * no longer be approved (no Approve); a 409 says it moved.
 */
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { resetFetchApi, sentFetchApiBody } from '@test/fetchApiRoutes'
import { ApiError } from '../../../lib/errors'
import type { RouteHandler } from '@test/fetchApiRoutes'
import { BASE } from '@test/knowledgeReviewFixtures'
import { renderKnowledgeReview } from '@test/knowledgeReviewRender'

vi.mock('../../../api/client', () => import('@test/fetchApiRoutes').then((m) => m.fetchApiClientModule()))

const { KnowledgeReview } = await import('./KnowledgeReview')

const REASON = 'The conventions misread the indent rule.'
const version = (number: number, status: string, extra: Record<string, unknown> = {}) => ({ package: '.', version: number,
  status, author: 'understander-1', author_kind: 'agent', built_from: 'a'.repeat(40), created_at: '2026-11-16T09:00:00Z', ...extra })
const overview = (v2: Record<string, unknown>) => ({ connection: 'storefront', rendering: null,
  packages: [{ package: '.', segment: '=2E', approved_version: 1, versions: [version(1, 'approved'), v2] }] })
const documents = (v: Record<string, unknown>) => ({ connection: 'storefront', version: v,
  documents: { architecture: '# Architecture\n\nThe API lives in src/api.\n' } })

function renderReview(v2: Record<string, unknown>, routes: Record<string, RouteHandler> = {}) {
  renderKnowledgeReview(KnowledgeReview, {
    [`GET ${BASE}`]: () => overview(v2),
    [`GET ${BASE}/%3D2E/versions/1`]: () => documents(version(1, 'approved')),
    [`GET ${BASE}/%3D2E/versions/2`]: () => documents(v2),
    ...routes,
  })
}

/** Open Reject on v2, give the reason and send it. */
async function rejectWithTheReason() {
  await userEvent.click(await screen.findByRole('button', { name: 'Reject v2' }))
  await userEvent.type(screen.getByLabelText('Why are you rejecting it?'), REASON)
  await userEvent.click(screen.getByRole('button', { name: 'Reject' }))
}

beforeEach(() => { resetFetchApi() })

describe('Knowledge review: Reject', () => {
  it('rejects the draft with the reason, sending nothing else', async () => {
    renderReview(version(2, 'draft'), {
      [`POST ${BASE}/%3D2E/versions/2/reject`]: () => ({ connection: 'storefront', version: version(2, 'rejected') }),
    })
    await rejectWithTheReason()
    // (the pack's edit form keeps a live region of its own beside it, G204)
    expect(await screen.findByText('Rejected v2.')).toHaveAttribute('role', 'status')
    await waitFor(() => { expect(sentFetchApiBody(`${BASE}/%3D2E/versions/2/reject`, 'POST')).toStrictEqual({ reason: REASON }) })
  })

  it('asks for a reason before it sends anything', async () => {
    renderReview(version(2, 'draft'))
    await userEvent.click(await screen.findByRole('button', { name: 'Reject v2' }))
    await userEvent.click(screen.getByRole('button', { name: 'Reject' }))
    expect(screen.getByRole('alert')).toHaveTextContent('Say why in a few words.')
    expect(screen.getByLabelText('Why are you rejecting it?')).toHaveAttribute('aria-invalid', 'true')
    expect(() => sentFetchApiBody(`${BASE}/%3D2E/versions/2/reject`, 'POST')).toThrow(/was not called/)
  })

  it('cancels back to the Reject button', async () => {
    renderReview(version(2, 'draft'))
    await userEvent.click(await screen.findByRole('button', { name: 'Reject v2' }))
    await userEvent.click(screen.getByRole('button', { name: 'Cancel' }))
    expect(screen.getByRole('button', { name: 'Reject v2' })).toBeInTheDocument()
    expect(screen.queryByLabelText('Why are you rejecting it?')).not.toBeInTheDocument()
  })

  it('puts focus in the reason when it opens, and back on its button when it is cancelled', async () => {
    renderReview(version(2, 'draft'))
    const button = await screen.findByRole('button', { name: 'Reject v2' })
    expect(button).toHaveAttribute('aria-expanded', 'false')
    await userEvent.click(button)
    expect(screen.getByLabelText('Why are you rejecting it?')).toHaveFocus()
    await userEvent.click(screen.getByRole('button', { name: 'Cancel' }))
    expect(screen.getByRole('button', { name: 'Reject v2' })).toHaveFocus()
  })

  it('on a 409 says the version moved', async () => {
    renderReview(version(2, 'draft'), {
      [`POST ${BASE}/%3D2E/versions/2/reject`]: () => { throw new ApiError(409, 'version 2 is approved: only a draft is rejected') },
    })
    await rejectWithTheReason()
    expect(await screen.findByRole('alert')).toHaveTextContent('The version changed since you read it. Read it again before you reject it.')
  })
})

describe('Knowledge review: a rejected version', () => {
  it('shows as Rejected with who, when and why, and offers no Approve or Reject', async () => {
    renderReview(version(2, 'rejected', { rejected_by: 'admin-demo', rejected_by_name: 'Demo Admin',
      rejected_at: '2026-11-17T09:00:00Z', rejected_reason: REASON }))
    // (a rejected version is not the one the review opens on: the approved one is; it is chosen here)
    await userEvent.selectOptions(await screen.findByRole('combobox', { name: 'Version' }), '2')
    expect(await screen.findByText(new RegExp(`^Rejected by Demo Admin, .*: ${REASON}$`))).toBeInTheDocument()
    expect(screen.getByText('Rejected', { selector: '.badge' })).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: /^Approve/ })).not.toBeInTheDocument()
    expect(screen.queryByRole('button', { name: /^Reject/ })).not.toBeInTheDocument()
  })
})
