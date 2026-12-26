/**
 * A category's product and product owners: the product is saved trimmed when the field is left (or Enter), owners are
 * picked from the enabled users list and removed by their chip, and the picker says why it cannot add more.
 */
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { renderWithQueryClient } from '@test/query-client'
import type { Category, CategoryOwner } from './CategoriesManager'

const getUsers = vi.hoisted(() => vi.fn<() => Promise<unknown>>())
vi.mock('../../api/client', () => ({ api: { getUsers: () => getUsers() } }))

import CategoryDetailsEditor from './CategoryDetailsEditor'

type Details = Pick<Category, 'product' | 'owners'>
const onChange = vi.fn<(updates: Details) => void>()

const ANA: CategoryOwner = { sub: 'u1', username: 'ana', email: 'ana@example.com' }
const BO: CategoryOwner = { sub: 'u2', username: '', email: 'bo@example.com' }
const DEE: CategoryOwner = { sub: 'u4', username: 'dee', email: '' }
const USERS = [ANA, BO, { sub: 'u3', username: 'cy', email: 'cy@example.com', enabled: false }, DEE]

function category(overrides: Partial<Category> = {}): Category {
  return { id: 'cat_1', name: 'delivery', description: 'Delivery', subcategories: [], ...overrides }
}

function renderEditor(overrides: Partial<Category> = {}, disabled = false) {
  renderWithQueryClient(<CategoryDetailsEditor category={category(overrides)} disabled={disabled} onChange={onChange} />)
  return userEvent.setup()
}

const productField = () => screen.getByRole('textbox', { name: 'Product' })
const ownerPicker = () => screen.getByRole('combobox', { name: 'Product owners' })

beforeEach(() => {
  onChange.mockReset()
  getUsers.mockReset()
  getUsers.mockResolvedValue({ success: true, users: USERS })
})

describe('CategoryDetailsEditor — product', () => {
  it('saves the trimmed product when the field is left', async () => {
    const user = renderEditor({ owners: [ANA] })
    await user.type(productField(), '  Mobile app ')
    await user.tab()
    expect(onChange).toHaveBeenCalledWith({ product: 'Mobile app', owners: [ANA] })
  })

  it('clears the product on Enter once its text is removed', async () => {
    const user = renderEditor({ product: 'Mobile app' })
    await user.clear(productField())
    await user.keyboard('{Enter}')
    expect(onChange).toHaveBeenCalledWith({ product: undefined, owners: undefined })
  })

  it('saves nothing when the product is left unchanged', async () => {
    const user = renderEditor({ product: 'Mobile app' })
    await user.click(productField())
    await user.keyboard('{Enter}')
    await user.tab()
    expect(onChange).not.toHaveBeenCalled()
  })
})

describe('CategoryDetailsEditor — owners', () => {
  it('lists only the enabled users who are not owners yet, each with their email when they have one', async () => {
    renderEditor({ owners: [ANA] })
    expect(await screen.findByRole('option', { name: 'bo@example.com — bo@example.com' })).toBeInTheDocument()
    expect(screen.getByRole('option', { name: 'dee' })).toBeInTheDocument()
    expect(screen.queryByRole('option', { name: /ana/ })).not.toBeInTheDocument()
    expect(screen.queryByRole('option', { name: /cy/ })).not.toBeInTheDocument()
  })

  it('adds the picked user as an owner, keeping the product', async () => {
    const user = renderEditor({ product: 'Mobile app', owners: [BO] })
    await screen.findByRole('option', { name: 'ana — ana@example.com' })
    await user.selectOptions(ownerPicker(), 'u1')
    expect(onChange).toHaveBeenCalledWith({ product: 'Mobile app', owners: [BO, ANA] })
  })

  it('removes an owner by their chip, named by email when they have no username', async () => {
    const user = renderEditor({ owners: [ANA, BO] })
    await user.click(screen.getByRole('button', { name: 'Remove bo@example.com' }))
    expect(onChange).toHaveBeenCalledWith({ product: undefined, owners: [ANA] })
  })

  it('stops at twenty owners and says so', async () => {
    const owners = Array.from({ length: 20 }, (_, i) => ({ sub: `o${i}`, username: `owner${i}`, email: '' }))
    renderEditor({ owners })
    expect(await screen.findByRole('option', { name: 'At most 20 owners' })).toBeInTheDocument()
    expect(ownerPicker()).toBeDisabled()
  })

  it('explains that owners cannot be added when the user list fails to load', async () => {
    getUsers.mockRejectedValue(new Error('boom'))
    renderEditor()
    expect(await screen.findByText('The user list could not be loaded, so owners cannot be added right now.'))
      .toBeInTheDocument()
    expect(ownerPicker()).toBeDisabled()
  })

  it('offers no one when the users answer carries no list', async () => {
    getUsers.mockResolvedValue({ success: true })
    renderEditor()
    expect(await screen.findByText("Owners automatically see this category's feedback.")).toBeInTheDocument()
    expect(screen.getAllByRole('option')).toHaveLength(1)
  })

  it('locks the chips and the picker while the category saves', async () => {
    renderEditor({ owners: [ANA] }, true)
    await screen.findByRole('option', { name: 'dee' })
    expect(screen.getByRole('button', { name: 'Remove ana' })).toBeDisabled()
    expect(ownerPicker()).toBeDisabled()
  })
})
