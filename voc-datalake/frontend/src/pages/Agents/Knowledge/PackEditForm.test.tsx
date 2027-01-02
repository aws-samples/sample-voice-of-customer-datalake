/**
 * @fileoverview A knowledge pack version's Add a claim (8.00.00, G204): nothing sent while the claim is blank; the
 * trimmed claim posted as one edit of the document open, on top of the version shown; the drafted version said in the
 * status and the field cleared; a refusal said in the server's words, or "try again" when it gave none.
 */
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { renderWithQueryClient } from '@test/query-client'
import { resetFetchApi, routeFetchApi, sentFetchApiBody } from '@test/fetchApiRoutes'
import type { RouteHandler } from '@test/fetchApiRoutes'
import { ApiError } from '../../../lib/errors'
import type { KnowledgePackage, PackVersion } from '../../../api/engineeringKnowledgeApi'

vi.mock('../../../api/client', () => import('@test/fetchApiRoutes').then((m) => m.fetchApiClientModule()))

const { PackEditForm } = await import('./PackEditForm')

const EDIT = '/agents/engineering/knowledge/storefront/web/versions/3/edit'
const FORM = 'Add a claim to Architecture'

const VERSION: PackVersion = {
  package: 'web', version: 3, status: 'approved', author: 'agent', author_kind: 'agent', reason: '', built_from: 'abc123',
  base_version: 2, created_at: '2026-11-01T00:00:00Z', approved_by: 'sub-1', approved_by_name: 'Ada', approved_at: '2026-11-02T00:00:00Z',
  rendering_digest: null, rejected_by: null, rejected_by_name: null, rejected_at: null, rejected_reason: null,
}
const PACKAGE: KnowledgePackage = { package: 'web', segment: 'web', approved_version: 3, versions: [VERSION] }

/** The form for storefront's `web` package, version 3, Architecture, with `routes` answering. */
function renderForm(routes: Record<string, RouteHandler> = {}) {
  routeFetchApi(routes, { missStatus: 500 })
  renderWithQueryClient(<PackEditForm connection="storefront" pkg={PACKAGE} version={VERSION} kind="architecture" />)
  return userEvent.setup()
}

/** The claim's field (the form carries the same name, so the label alone matches both). */
const claimField = () => screen.getByRole('textbox', { name: FORM })
const send = () => screen.getByRole('button', { name: 'Save as a new draft' })

beforeEach(() => { resetFetchApi() })

describe('Add a claim', () => {
  it('names the document and the version the claim goes on top of, and sends nothing while it is blank', async () => {
    const user = renderForm()
    expect(screen.getByRole('form', { name: FORM })).toBeInTheDocument()
    expect(screen.getByText(/on top of version 3 as a new draft/)).toBeInTheDocument()
    expect(send()).toBeDisabled()
    await user.type(claimField(), '   ')
    expect(send()).toBeDisabled()
  })

  it('posts the trimmed claim as one edit of the document, says the drafted version and clears the field', async () => {
    const user = renderForm({ [`POST ${EDIT}`]: () => ({ version: { version: 4, status: 'draft' } }) })
    await user.type(claimField(), '  The web package renders on the server.  ')
    await user.click(send())
    expect(await screen.findByRole('status')).toHaveTextContent('Version 4 drafted. Review and approve it above.')
    expect(sentFetchApiBody(EDIT, 'POST')).toStrictEqual({ edits: [{ kind: 'architecture', claim: 'The web package renders on the server.' }] })
    await waitFor(() => { expect(claimField()).toHaveValue('') })
    expect(screen.queryByRole('alert')).toBeNull()
  })

  it('says a refusal in the server\'s words', async () => {
    const user = renderForm({ [`POST ${EDIT}`]: () => { throw new ApiError(400, 'the claim names no file of the package') } })
    await user.type(claimField(), 'A claim')
    await user.click(send())
    expect(await screen.findByRole('alert')).toHaveTextContent('Not saved: the claim names no file of the package')
    expect(claimField()).toHaveValue('A claim')
    expect(screen.getByRole('status')).toHaveTextContent('')
  })

  it('says to try again when the refusal carries no reason', async () => {
    const user = renderForm({ [`POST ${EDIT}`]: () => { throw new ApiError(500) } })
    await user.type(claimField(), 'A claim')
    await user.click(send())
    expect(await screen.findByRole('alert')).toHaveTextContent('Not saved: try again in a moment')
  })
})
