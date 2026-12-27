/**
 * The comment filters' look and names: the author and persona filters are the design system's `select` (its theme
 * chevron and control edge, not a text field's), each named for assistive technology.
 */
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import enComponents from '../../../public/locales/en/components.json'
import CommentFiltersBar from './CommentFiltersBar'
import { DEFAULT_FILTER } from './commentFilters'
import type { CommentFilter } from './commentFilters'
import type { CommentThread } from '../../api/documentReviewSchema'

const text = enComponents.documentComments

function thread(id: string, author: CommentThread['author']): CommentThread {
  return {
    comment_id: id, document_id: 'doc_1', version: 1, text: id, status: 'open', flagged: false, anchor: null,
    created_at: '2026-10-28T10:00:00Z', author, replies: [], from_review_link: false, addressed: null,
  }
}

const ADA: CommentThread['author'] = { kind: 'user', name: 'Ada' }
const RESOLVED_CY: CommentThread = { ...thread('c', { kind: 'persona', name: 'Cy', persona_id: 'p2' }), status: 'resolved' }
const THREADS = [thread('a', ADA), thread('b', { kind: 'persona', name: 'Ben', persona_id: 'p1' }), RESOLVED_CY]
const onFilterChange = vi.fn<(filter: CommentFilter) => void>()

function renderBar(threads: readonly CommentThread[], filter: CommentFilter = DEFAULT_FILTER, onCommentWhole?: () => void) {
  render(<CommentFiltersBar threads={threads} filter={filter} onFilterChange={onFilterChange} onCommentWhole={onCommentWhole} />)
  return userEvent.setup()
}

describe('CommentFiltersBar', () => {
  beforeEach(() => {
    onFilterChange.mockReset()
  })

  it('draws the author and persona filters as named selects', () => {
    const threads = [
      thread('a', { kind: 'user', name: 'Ada' }),
      thread('b', { kind: 'persona', name: 'Ben', persona_id: 'p1' }),
      thread('c', { kind: 'persona', name: 'Cy', persona_id: 'p2' }),
    ]
    render(<CommentFiltersBar threads={threads} onFilterChange={vi.fn()}
      filter={{ author: 'persona', personaId: '', showResolved: false, addressedOnly: false }} />)
    const looks = [text.filterAuthor, text.filterPersona].map((name) => {
      const select = screen.getByRole('combobox', { name })
      return { select: select.classList.contains('select'), field: select.classList.contains('input') }
    })
    expect(looks).toStrictEqual([{ select: true, field: false }, { select: true, field: false }])
  })

  it('counts the open threads only', () => {
    renderBar(THREADS)
    expect(screen.getByText('2 open comments')).toBeInTheDocument()
  })

  it('offers no author filter while every thread comes from one kind of author', () => {
    renderBar([thread('a', ADA), thread('d', { kind: 'user', name: 'Dee' })])
    expect(screen.queryByRole('combobox', { name: text.filterAuthor })).not.toBeInTheDocument()
  })

  it('switches the author filter and forgets the persona picked before', async () => {
    const user = renderBar(THREADS, { ...DEFAULT_FILTER, author: 'persona', personaId: 'p2' })
    await user.selectOptions(screen.getByRole('combobox', { name: text.filterAuthor }), 'user')
    expect(onFilterChange).toHaveBeenCalledWith({ ...DEFAULT_FILTER, author: 'user', personaId: '' })
  })

  it('narrows the persona threads to the persona picked', async () => {
    const user = renderBar(THREADS, { ...DEFAULT_FILTER, author: 'persona' })
    await user.selectOptions(screen.getByRole('combobox', { name: text.filterPersona }), 'p2')
    expect(onFilterChange).toHaveBeenCalledWith({ ...DEFAULT_FILTER, author: 'persona', personaId: 'p2' })
  })

  it('shows the resolved threads when asked', async () => {
    const user = renderBar(THREADS)
    await user.click(screen.getByRole('checkbox', { name: text.showResolved }))
    expect(onFilterChange).toHaveBeenCalledWith({ ...DEFAULT_FILTER, showResolved: true })
  })

  it('offers "Addressed" only once a version has answered a thread', () => {
    renderBar(THREADS)
    expect(screen.queryByRole('checkbox', { name: 'Addressed' })).not.toBeInTheDocument()
  })

  it('keeps only the addressed threads when asked', async () => {
    const answered: CommentThread = { ...thread('e', ADA), addressed: { version: 2, at: '2026-10-29T10:00:00Z', by_kind: 'ai' } }
    const user = renderBar([...THREADS, answered])
    await user.click(screen.getByRole('checkbox', { name: 'Addressed' }))
    expect(onFilterChange).toHaveBeenCalledWith({ ...DEFAULT_FILTER, addressedOnly: true })
  })

  it('keeps "Addressed" on screen while it is on, so it can be turned off', () => {
    renderBar(THREADS, { ...DEFAULT_FILTER, addressedOnly: true })
    expect(screen.getByRole('checkbox', { name: 'Addressed' })).toBeChecked()
  })

  it('starts a comment on the whole document for a reader who may comment', async () => {
    const onCommentWhole = vi.fn<() => void>()
    const user = renderBar(THREADS, DEFAULT_FILTER, onCommentWhole)
    await user.click(screen.getByRole('button', { name: text.commentWhole }))
    expect(onCommentWhole).toHaveBeenCalledTimes(1)
  })

  it('offers no whole-document comment to a reader who cannot comment', () => {
    renderBar(THREADS)
    expect(screen.queryByRole('button', { name: text.commentWhole })).not.toBeInTheDocument()
  })
})
