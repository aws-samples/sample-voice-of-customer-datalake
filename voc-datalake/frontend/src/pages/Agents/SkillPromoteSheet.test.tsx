/**
 * @fileoverview Agents → Skills → Promote to shared (8.00.00, G204): the connection's version read first (a loading
 * status, a failed read said with Retry), then its instructions and examples as the start of the shared skill's next
 * version; nothing sent without a summary; the proposal sent on the shared version it was opened on, said as a
 * proposal once made, and a refusal said in the server's words.
 */
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { renderWithQueryClient } from '@test/query-client'
import { resetFetchApi, routeFetchApi, sentFetchApiBody } from '@test/fetchApiRoutes'
import type { RouteHandler } from '@test/fetchApiRoutes'
import { PERSON_PROPOSAL } from '@test/skillVersionFixtures'
import { ApiError } from '../../lib/errors'

vi.mock('../../api/client', () => import('@test/fetchApiRoutes').then((m) => m.fetchApiClientModule()))

const { SkillPromoteSheet } = await import('./SkillPromoteSheet')

const VERSION = '/agents/engineering/skills/fixer/versions/3?connection=storefront'
const PROMOTE = '/agents/engineering/skills/fixer/versions/3/promote?connection=storefront'
const NO_DIFF = { instructions: [], examples: [], tools_added: [], tools_removed: [], tools_reordered: false, model: null, harness: null, first: false }
const SOURCE = {
  ...PERSON_PROPOSAL, status: 'accepted', version: 3, summary: 'Storefront fixer v3',
  record: { instructions: 'Fix the bug with a failing test first.', examples: [{ situation: 'A flaky test', action: 'Quarantine it' }],
    tool_policy: ['run'], model: 'model-a', harness: 'converse' },
  diff: NO_DIFF,
}
const TITLE = 'Promote Fixer v3 to the shared skill'

/** The sheet for storefront's fixer v3 on the shared v2, with `routes` answering: the user and the close spy. */
function renderSheet(routes: Record<string, RouteHandler>) {
  routeFetchApi(routes)
  const onClose = vi.fn()
  renderWithQueryClient(<SkillPromoteSheet connection="storefront" role="fixer" version={3} shared={2} onClose={onClose} />)
  return { user: userEvent.setup(), onClose }
}

/** The sheet once the version is read (the loading sheet before it is another one, under the same title). */
async function promoteForm(): Promise<HTMLElement> {
  await screen.findByLabelText('Instructions')
  return screen.getByRole('dialog', { name: TITLE })
}

beforeEach(() => { resetFetchApi() })

describe('Promote to shared', () => {
  it("starts from the connection's version: its instructions and its examples", async () => {
    renderSheet({ [`GET ${VERSION}`]: () => ({ version: SOURCE }) })
    const sheet = await promoteForm()
    expect(await within(sheet).findByLabelText('Instructions')).toHaveValue('Fix the bug with a failing test first.')
    expect([within(sheet).getByLabelText('When'), within(sheet).getByLabelText('Do')].map((field) => (field instanceof HTMLTextAreaElement ? field.value : '')))
      .toStrictEqual(['A flaky test', 'Quarantine it'])
  })

  it('sends nothing without a summary, then proposes it on the shared version it opened on', async () => {
    const { user } = renderSheet({ [`GET ${VERSION}`]: () => ({ version: SOURCE }), [`POST ${PROMOTE}`]: () => ({ version: { ...SOURCE, version: 4 } }) })
    const sheet = await promoteForm()
    const send = await within(sheet).findByRole('button', { name: 'Propose it to the shared skill' })
    expect(send).toBeDisabled()
    await user.type(within(sheet).getByLabelText('Summary: what it changes, on one line'), ' Test first, in general terms ')
    await user.click(send)
    expect(await within(sheet).findByRole('status')).toHaveTextContent('Proposed as shared version 4. Accept it on the shared skills.')
    expect(sentFetchApiBody(PROMOTE, 'POST')).toStrictEqual({
      expected_shared: 2, instructions: 'Fix the bug with a failing test first.', summary: 'Test first, in general terms',
      examples: [{ situation: 'A flaky test', action: 'Quarantine it' }],
    })
  })

  it("says a refused proposal in the server's words", async () => {
    const { user } = renderSheet({
      [`GET ${VERSION}`]: () => ({ version: SOURCE }),
      [`POST ${PROMOTE}`]: () => { throw new ApiError(400, 'It names this repository') },
    })
    const sheet = await promoteForm()
    await user.type(await within(sheet).findByLabelText('Summary: what it changes, on one line'), 'General')
    await user.click(within(sheet).getByRole('button', { name: 'Propose it to the shared skill' }))
    expect(await within(sheet).findByRole('alert')).toHaveTextContent('Not proposed: It names this repository')
  })

  it('closes on Cancel', async () => {
    const { user, onClose } = renderSheet({ [`GET ${VERSION}`]: () => ({ version: SOURCE }) })
    const sheet = await promoteForm()
    await user.click(await within(sheet).findByRole('button', { name: 'Cancel' }))
    expect(onClose).toHaveBeenCalledTimes(1)
  })

  it('says it is loading, then when the version cannot be read', async () => {
    renderSheet({})
    expect(screen.getByRole('status', { name: 'Loading the skills…' })).toBeInTheDocument()
    expect(await screen.findByText('The version could not be loaded. Try again in a moment.')).toBeInTheDocument()
  })
})
