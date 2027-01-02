/**
 * @fileoverview A document excerpt inside a Prioritization row keeps the page outline whole: its own
 * headings render below the row's level-4 section headings (axe `heading-order`), the title as a
 * level 5 and every other heading as a level 6.
 */
import { describe, expect, it } from 'vitest'
import { render, screen } from '@testing-library/react'
import ReactMarkdown from 'react-markdown'
import { PREVIEW_MARKDOWN_COMPONENTS } from './previewMarkdown'

const EXCERPT = [
  '# Faster check-in',
  '## Summary',
  '### Problem',
  '#### Customer quote',
  '##### Details',
  '###### Footnote',
].join('\n\n')

function renderExcerpt() {
  render(<ReactMarkdown components={PREVIEW_MARKDOWN_COMPONENTS}>{EXCERPT}</ReactMarkdown>)
}

describe('PREVIEW_MARKDOWN_COMPONENTS', () => {
  it('renders the excerpt title as a level-5 heading in the large style', () => {
    renderExcerpt()
    expect(screen.getByRole('heading', { level: 5, name: 'Faster check-in' })).toHaveClass('text-lg', 'font-bold')
  })

  it('renders a level-2 heading as a level 6 in the base style', () => {
    renderExcerpt()
    expect(screen.getByRole('heading', { level: 6, name: 'Summary' })).toHaveClass('text-base')
  })

  it.each(['Problem', 'Customer quote', 'Details', 'Footnote'])('collapses the minor heading %s to level 6', (name) => {
    renderExcerpt()
    expect(screen.getByRole('heading', { level: 6, name })).toBeInTheDocument()
  })

  it('leaves no heading above level 5 in the excerpt', () => {
    renderExcerpt()
    expect(screen.queryAllByRole('heading', { level: 1 })).toHaveLength(0)
  })
})
