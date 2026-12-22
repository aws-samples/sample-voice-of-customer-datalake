/**
 * A prototype's actions in the Documents tab (7.627.00, the owner's item 3b): the row of links and pill buttons is
 * now the actions bar (a menu bar and a toolbar), and every action the row had is in it. An editor's: Edit with the
 * assistant (opens the assistant with its starter), Feedback (its dialog), Revise with feedback (its dialog), Tester
 * pins, Walkthrough, Open in new tab and Download .html (anchors); a viewer's: the two links alone.
 */
import { fireEvent, screen, within } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { describe, expect, it, vi } from 'vitest'
import { renderWithQueryClient } from '@test/query-client'
import { FEEDBACK_ANSWER } from '../../api/prototype-feedback-fixtures'
import DocumentsTab from './DocumentsTab'
import { documentsTabStubs, makeDocument, makeProject } from './project-detail-fixtures'
import { VIEWER_ACCESS } from './projectAccess-fixtures'

const mocks = vi.hoisted(() => ({ openAssistant: vi.fn(), fetchApi: vi.fn<(endpoint: string) => Promise<unknown>>() }))
vi.mock('../../assistant/store/openAssistant', () => ({ openAssistant: mocks.openAssistant }))
vi.mock('../../api/client', async (importOriginal) => ({
  ...await importOriginal<typeof import('../../api/client')>(),
  fetchApi: mocks.fetchApi,
}))

const prototype = makeDocument({
  document_id: 'proto-1', document_type: 'prototype', title: 'Checkout (v1)', prototype_format: 'html',
  prototype_url: 'https://d111.cloudfront.net/prototypes/proj-1/proto-1.html',
})

function showPrototype(viewer = false) {
  mocks.fetchApi.mockResolvedValue(FEEDBACK_ANSWER)
  const props = {
    ...documentsTabStubs(), onSelectDoc: vi.fn(), documents: [prototype], selectedDoc: prototype,
    project: makeProject({ project_id: 'proj-1', ...(viewer ? { access: VIEWER_ACCESS } : {}) }),
  }
  renderWithQueryClient(<MemoryRouter><DocumentsTab {...props} /></MemoryRouter>)
  return screen.getByRole('toolbar', { name: 'Prototype tools' })
}

const names = (items: HTMLElement[]) => items.map((item) => item.getAttribute('aria-label'))

describe('a prototype\'s actions bar in the Documents tab', () => {
  it('keeps every action the row had, for an editor', () => {
    const toolbar = showPrototype()
    expect(names(within(toolbar).getAllByRole('button')))
      .toStrictEqual(['Edit with the assistant', 'Feedback', 'Revise with feedback', 'Tester pins', 'Walkthrough'])
    expect(names(within(toolbar).getAllByRole('link'))).toStrictEqual(['Open in new tab', 'Download .html'])
    expect([screen.getByRole('button', { name: 'Prototype' }), screen.getByRole('button', { name: 'Review' })])
      .toStrictEqual([expect.anything(), expect.anything()])
  })

  it('opens the assistant with its starter, and the feedback and revise dialogs', async () => {
    const toolbar = showPrototype()
    fireEvent.click(within(toolbar).getByRole('button', { name: 'Edit with the assistant' }))
    expect(mocks.openAssistant).toHaveBeenCalledWith({ prompt: 'Change this prototype: ' })
    fireEvent.click(within(toolbar).getByRole('button', { name: 'Feedback' }))
    expect(await screen.findByRole('dialog', { name: 'Prototype feedback' })).toBeInTheDocument()
    fireEvent.click(screen.getByRole('button', { name: 'Close feedback' }))
    fireEvent.click(within(toolbar).getByRole('button', { name: 'Revise with feedback' }))
    expect(await screen.findByRole('dialog', { name: 'Revise prototype with feedback' })).toBeInTheDocument()
  })

  it('gives a viewer the two links alone, and no Review menu', () => {
    const toolbar = showPrototype(true)
    expect([names(within(toolbar).queryAllByRole('button')), names(within(toolbar).getAllByRole('link'))])
      .toStrictEqual([[], ['Open in new tab', 'Download .html']])
    expect(screen.queryByRole('button', { name: 'Review' })).not.toBeInTheDocument()
  })
})
