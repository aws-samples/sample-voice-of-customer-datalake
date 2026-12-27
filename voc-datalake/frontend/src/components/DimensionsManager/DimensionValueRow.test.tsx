/**
 * One value of a dimension in the editor: its stored name, its label, and for a child dimension the parent value it
 * belongs under; each edit hands the whole value back, and the bin removes it.
 */
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import DimensionValueRow from './DimensionValueRow'
import type { DraftDimension, DraftValue } from './dimensionDraft'

const onChange = vi.fn<(value: DraftValue) => void>()
const onRemove = vi.fn<() => void>()

const LOGIN: DraftValue = { uid: 'val_login', name: 'login', label: 'Login' }
const PRODUCT: DraftDimension = {
  uid: 'dim_product', key: 'product', label: 'Product', infer: true,
  values: [
    { uid: 'val_app', name: 'mobile_app', label: 'Mobile app' },
    { uid: 'val_shop', name: 'web_shop', label: '' },
    { uid: 'val_blank', name: '  ' },
  ],
}

function renderRow(value: DraftValue, parent?: DraftDimension) {
  render(<ul><DimensionValueRow value={value} parent={parent} onChange={onChange} onRemove={onRemove} /></ul>)
  return userEvent.setup()
}

beforeEach(() => {
  onChange.mockReset()
  onRemove.mockReset()
})

describe('DimensionValueRow', () => {
  it('names a value without a name yet "new value" and hands back the typed name', async () => {
    const user = renderRow({ uid: 'val_new', name: '' })
    await user.type(screen.getByRole('textbox', { name: 'Stored name of new value' }), 'x')
    expect(onChange).toHaveBeenCalledWith({ uid: 'val_new', name: 'x' })
  })

  it('hands back the typed label, starting from an empty field when the value has none', async () => {
    const user = renderRow({ uid: 'val_search', name: 'search' })
    const label = screen.getByRole('textbox', { name: 'Display label of search' })
    await user.type(label, 'S')
    expect(onChange).toHaveBeenCalledWith({ uid: 'val_search', name: 'search', label: 'S' })
  })

  it('offers no parent picker for a top-level dimension', () => {
    renderRow(LOGIN)
    expect(screen.queryByRole('combobox')).not.toBeInTheDocument()
  })

  it('offers the parent dimension’s named values, by label or by name when the label is empty', () => {
    renderRow(LOGIN, PRODUCT)
    const options = screen.getAllByRole('option').map((option) => option.textContent)
    expect(options).toStrictEqual(['Under every parent value', 'Mobile app', 'web_shop'])
  })

  it('puts the value under the parent value picked', async () => {
    const user = renderRow(LOGIN, PRODUCT)
    await user.selectOptions(screen.getByRole('combobox', { name: 'Product value that login belongs to' }), 'mobile_app')
    expect(onChange).toHaveBeenCalledWith({ ...LOGIN, parent_value: 'mobile_app' })
  })

  it('puts the value back under every parent value, naming the parent by its key when it has no label', async () => {
    const user = renderRow({ ...LOGIN, parent_value: 'mobile_app' }, { ...PRODUCT, label: '' })
    await user.selectOptions(screen.getByRole('combobox', { name: 'product value that login belongs to' }), '')
    expect(onChange).toHaveBeenCalledWith({ ...LOGIN, parent_value: undefined })
  })

  it('removes the value with its bin', async () => {
    const user = renderRow(LOGIN)
    await user.click(screen.getByRole('button', { name: 'Remove value login' }))
    expect(onRemove).toHaveBeenCalledTimes(1)
  })
})
