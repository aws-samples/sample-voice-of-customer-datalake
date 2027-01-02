/**
 * The printed document ("Print or save as PDF"): its title and type, its Markdown rendered as print HTML (headings,
 * lists, emphasis, code, quotes, tables, links), and the open comments after the text when they were asked for.
 */
import { describe, expect, it } from 'vitest'
import { render, screen, within } from '@testing-library/react'
import DocumentPDFContent from './DocumentPDFContent'
import { prdDocument } from './documentExport-fixtures'
import type { CommentThread } from '../../api/documentReviewSchema'

const MARKDOWN = [
  '# Goal',
  '## Scope',
  '### Detail',
  'Plain **strong** and *soft* with `inline` and [a link](https://example.com/spec).',
  '- bullet',
  '1. numbered',
  '> quoted',
  '```\nblock\n```',
  '| Head |\n| --- |\n| Cell |',
].join('\n\n')

const THREAD: CommentThread = {
  comment_id: 'c1', document_id: 'doc-1', version: 2, status: 'open', flagged: false, from_review_link: false,
  anchor: { exact: 'Plain', prefix: '', suffix: '', heading: 'Scope' }, text: 'Too vague', addressed: null,
  author: { kind: 'user', name: 'Ada' }, created_at: '2026-11-03T08:00:00Z',
  replies: [{ reply_id: 'r1', author: { kind: 'reviewer', name: '' }, text: 'Seconded', flagged: false, at: '' }],
}

function renderPrinted(threads: readonly CommentThread[] | null) {
  const comments = threads === null ? null : { heading: 'Open comments', wholeDocument: 'On the whole document', threads }
  render(<DocumentPDFContent document={prdDocument({ title: 'Faster refunds', content: MARKDOWN })} comments={comments} />)
}

describe('DocumentPDFContent', () => {
  it('heads the page with the title and the document type', () => {
    renderPrinted(null)
    expect(screen.getByRole('heading', { level: 1, name: 'Faster refunds' })).toBeInTheDocument()
    expect(screen.getByText(/^Type: PRD \| Generated: /)).toBeInTheDocument()
  })

  it.each<[string, () => HTMLElement | null]>([
    ['a first-level heading', () => screen.getByRole('heading', { level: 1, name: 'Goal' })],
    ['a second-level heading', () => screen.getByRole('heading', { level: 2, name: 'Scope' })],
    ['a third-level heading', () => screen.getByRole('heading', { level: 3, name: 'Detail' })],
    ['strong text', () => screen.getByText('strong').closest('strong')],
    ['emphasised text', () => screen.getByText('soft').closest('em')],
    ['inline code', () => screen.getByText('inline').closest('code')],
    ['a code block', () => screen.getByText('block').closest('pre')],
    ['a bulleted list', () => screen.getByText('bullet').closest('ul')],
    ['a numbered list', () => screen.getByText('numbered').closest('ol')],
    ['a quote', () => screen.getByText('quoted').closest('blockquote')],
    ['a table header', () => screen.getByRole('columnheader', { name: 'Head' })],
    ['a table cell', () => screen.getByRole('cell', { name: 'Cell' })],
  ])('renders %s', (_element, find) => {
    renderPrinted(null)
    expect(find()).toBeInTheDocument()
  })

  it('keeps a link’s address', () => {
    renderPrinted(null)
    expect(screen.getByRole('link', { name: 'a link' })).toHaveAttribute('href', 'https://example.com/spec')
  })

  it('prints each open thread after the text with its quote, its author and its replies', () => {
    renderPrinted([THREAD])
    const section = screen.getByRole('region', { name: 'Open comments' })
    expect(within(section).getByRole('heading', { level: 2, name: 'Open comments' })).toBeInTheDocument()
    expect(section).toHaveTextContent('PlainAda: Too vagueSeconded')
  })

  it('names a thread on the whole document in place of a quote', () => {
    renderPrinted([{ ...THREAD, anchor: null, replies: [] }])
    expect(screen.getByRole('region', { name: 'Open comments' })).toHaveTextContent('On the whole documentAda: Too vague')
  })

  it('prints no comments section when there is no open thread', () => {
    renderPrinted([])
    expect(screen.queryByRole('region', { name: 'Open comments' })).not.toBeInTheDocument()
  })
})
