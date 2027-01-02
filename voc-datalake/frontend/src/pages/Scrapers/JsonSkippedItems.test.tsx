/**
 * @fileoverview JsonSkippedItems: each skipped item is listed by its 1-based position with every reason in plain
 * words (a missing field, a wrong type, not an object, a bound Zod names), at most ten of them, and the rest counted.
 */
import { describe, expect, it } from 'vitest'
import { render, screen } from '@testing-library/react'
import i18n from 'i18next'
import JsonSkippedItems from './JsonSkippedItems'
import type { SkipReason, SkippedItem } from './jsonUploadSchema'

const T = (key: string, opts?: Record<string, unknown>) => i18n.t(`jsonUpload.${key}`, { ns: 'scrapers', ...opts })

function reason(kind: SkipReason['kind'], field = '', message = ''): SkipReason {
  return { kind, field, message }
}

function items(count: number): SkippedItem[] {
  return Array.from({ length: count }, (_, i) => ({ position: i + 1, reasons: [reason('required', 'text')] }))
}

describe('JsonSkippedItems', () => {
  it('renders nothing when no item is skipped', () => {
    const { container } = render(<JsonSkippedItems skipped={[]} />)
    expect(container).toBeEmptyDOMElement()
  })

  it.each([
    ['a wrong type', reason('type', 'rating'), T('reasonType', { field: 'rating' })],
    ['not an object', reason('notObject'), T('reasonNotObject')],
    ['a bound Zod names', reason('invalid', 'text', 'Too big'), T('reasonInvalid', { field: 'text', message: 'Too big' })],
  ])('names %s in plain words', (_label, why, text) => {
    render(<JsonSkippedItems skipped={[{ position: 3, reasons: [why] }]} />)
    expect(screen.getByText(T('skippedItem', { position: 3, reasons: text }))).toBeInTheDocument()
  })

  it('joins an item\'s reasons with a semicolon', () => {
    render(<JsonSkippedItems skipped={[{ position: 2, reasons: [reason('required', 'id'), reason('type', 'url')] }]} />)
    const reasons = `${T('reasonRequired', { field: 'id' })}; ${T('reasonType', { field: 'url' })}`
    expect(screen.getByText(T('skippedItem', { position: 2, reasons }))).toBeInTheDocument()
  })

  it('lists the first ten items and counts the rest', () => {
    render(<JsonSkippedItems skipped={items(12)} />)
    expect(screen.getAllByRole('listitem')).toHaveLength(10)
    expect(screen.getByText(T('moreItems', { count: 2 }))).toBeInTheDocument()
  })

  it('counts every skipped item in the title', () => {
    render(<JsonSkippedItems skipped={items(12)} />)
    expect(screen.getByText(T('skippedTitle', { count: 12 }))).toBeInTheDocument()
  })

  it('says nothing more when ten items or fewer are skipped', () => {
    render(<JsonSkippedItems skipped={items(10)} />)
    expect(screen.queryByText(/more item/)).not.toBeInTheDocument()
  })
})
