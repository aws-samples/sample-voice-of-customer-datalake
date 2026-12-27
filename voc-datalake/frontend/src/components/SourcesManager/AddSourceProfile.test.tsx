/**
 * A scraper's own name typed as a new profile (8.00.00): a name outside the id format is added under its key, the
 * profile its reviews bind to, and the field says so; the windows' editor keeps the id as typed.
 */
import { describe, expect, it, vi } from 'vitest'
import { fireEvent, render, screen } from '@testing-library/react'
import AddSourceProfile from './AddSourceProfile'
import { newProfile } from './sourceDraft'

function renderAdd(copy?: { label: string; hint: string; duplicate: string }) {
  const onAdd = vi.fn<(id: string) => void>()
  render(<AddSourceProfile knownIds={[]} draft={[newProfile('web')]} disabled={false} onAdd={onAdd} copy={copy} />)
  return onAdd
}

function type(text: string) {
  fireEvent.change(screen.getByRole('combobox'), { target: { value: text } })
}

describe('AddSourceProfile', () => {
  it('adds a scraper name under its key and says which id it is saved as', () => {
    const onAdd = renderAdd()
    type('Shop Reviews')
    expect(screen.getByText(/^Saved as shop_reviews/)).toBeInTheDocument()
    fireEvent.click(screen.getByRole('button', { name: /Add/ }))
    expect(onAdd).toHaveBeenCalledWith('shop_reviews')
  })

  it('adds an id in the format as it is, with no note', () => {
    const onAdd = renderAdd()
    type('support_tickets')
    expect(screen.queryByText(/^Saved as/)).toBeNull()
    fireEvent.click(screen.getByRole('button', { name: /Add/ }))
    expect(onAdd).toHaveBeenCalledWith('support_tickets')
  })

  it('names a name whose key is already listed as a duplicate', () => {
    const onAdd = renderAdd()
    type('WEB')
    fireEvent.click(screen.getByRole('button', { name: /Add/ }))
    expect(onAdd).not.toHaveBeenCalled()
  })

  it('keeps a window id as typed, so a name outside the format is refused there', () => {
    const onAdd = renderAdd({ label: 'Source', hint: 'A source id', duplicate: 'Already listed' })
    type('Shop Reviews')
    fireEvent.click(screen.getByRole('button', { name: /Add/ }))
    expect(onAdd).not.toHaveBeenCalled()
  })
})
