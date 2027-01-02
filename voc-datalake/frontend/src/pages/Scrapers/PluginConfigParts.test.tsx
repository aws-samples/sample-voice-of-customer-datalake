/**
 * @fileoverview The plugin config modals' shared parts: one labelled control per manifest field (a select with its
 * "Select..." option, a textarea, a masked secret, a text field with its hint and error), the setup steps, and the
 * save result in its success or failure colours.
 */
import { describe, expect, it, vi } from 'vitest'
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import i18n from 'i18next'
import { PluginFieldGrid, ResultMessage, SetupInstructions } from './PluginConfigParts'
import type { FieldNote } from './PluginConfigParts'
import type { ConfigField } from '../../plugins/types'

const selectField: ConfigField = {
  key: 'region', label: 'Region', type: 'select', required: true,
  options: [{ value: 'eu', label: 'Europe' }, { value: 'us', label: 'United States' }],
}
const textareaField: ConfigField = { key: 'notes', label: 'Notes', type: 'textarea', placeholder: 'Anything else' }
const secretField: ConfigField = { key: 'token', label: 'API Token', type: 'password' }
const textField: ConfigField = { key: 'name', label: 'Page Name', type: 'text' }

function renderGrid(fields: readonly ConfigField[], notes?: Readonly<Record<string, FieldNote>>) {
  const onChange = vi.fn<(key: string, value: string) => void>()
  render(<PluginFieldGrid fields={fields} values={{ region: 'eu' }} notes={notes} onChange={onChange} />)
  return onChange
}

/** The required select (its label carries a hidden `*`, so the name is matched, not equalled). */
const region = () => screen.getByRole('combobox', { name: /Region/ })
const pageName = () => screen.getByRole('textbox', { name: 'Page Name' })

describe('PluginFieldGrid', () => {
  it('offers a select field\'s options after the empty choice', () => {
    renderGrid([selectField])
    const options = screen.getAllByRole('option').map((o) => o.textContent)
    expect(options).toStrictEqual([i18n.t('pluginConfig.select', { ns: 'scrapers' }), 'Europe', 'United States'])
  })

  it('shows a select field\'s stored value and marks it required', () => {
    renderGrid([selectField])
    const select = region()
    expect(select).toHaveValue('eu')
    expect(select).toBeRequired()
  })

  it('reports a chosen option with the field\'s key', async () => {
    const onChange = renderGrid([selectField])
    await userEvent.selectOptions(region(), 'us')
    expect(onChange).toHaveBeenCalledWith('region', 'us')
  })

  it('renders a textarea field with its own placeholder and reports what is typed', async () => {
    const onChange = renderGrid([textareaField])
    const box = screen.getByRole('textbox', { name: 'Notes' })
    await userEvent.type(box, 'x')
    expect(box).toHaveAttribute('placeholder', 'Anything else')
    expect(onChange).toHaveBeenCalledWith('notes', 'x')
  })

  it('masks a secret field and derives its placeholder from the label', () => {
    renderGrid([secretField])
    const input = screen.getByLabelText('API Token')
    expect(input).toHaveAttribute('type', 'password')
    expect(input).toHaveAttribute('placeholder', 'Enter api token')
  })

  it('leaves a text field undescribed and valid without a note', () => {
    renderGrid([textField])
    const input = pageName()
    expect(input).not.toHaveAttribute('aria-describedby')
    expect(input).not.toHaveAttribute('aria-invalid')
  })

  it('describes a text field by its hint alone while it is valid', () => {
    renderGrid([textField], { name: { hint: 'Up to 40 characters' } })
    const input = pageName()
    expect(input).toHaveAccessibleDescription('Up to 40 characters')
    expect(screen.queryByRole('alert')).not.toBeInTheDocument()
  })

  it('marks a text field invalid and says why as an alert', () => {
    renderGrid([textField], { name: { hint: 'Up to 40 characters', error: 'That name is taken' } })
    const input = pageName()
    expect(input).toHaveAttribute('aria-invalid', 'true')
    expect(input).toHaveAccessibleDescription('Up to 40 characters That name is taken')
    expect(screen.getByRole('alert')).toHaveTextContent('That name is taken')
  })
})

describe('SetupInstructions', () => {
  it('lists the setup steps under the title', () => {
    render(<SetupInstructions setup={{ title: 'Connect your store', steps: ['Open settings', 'Copy the key'] }} />)
    expect(screen.getByRole('heading', { name: 'Connect your store' })).toBeInTheDocument()
    expect(screen.getAllByRole('listitem').map((li) => li.textContent)).toStrictEqual(['Open settings', 'Copy the key'])
  })
})

describe('ResultMessage', () => {
  it.each([
    ['a success', true, 'text-ok'],
    ['a failure', false, 'text-danger'],
  ])('shows %s in its own colour', (_label, success, colour) => {
    render(<ResultMessage success={success} message="Saved the settings" />)
    expect(screen.getByText('Saved the settings')).toHaveClass(colour)
  })
})
