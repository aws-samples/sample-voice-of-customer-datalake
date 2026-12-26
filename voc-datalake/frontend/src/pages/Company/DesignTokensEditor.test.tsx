/**
 * @fileoverview The design-token editor: each group lists its tokens (a colour with its swatch, an invalid colour
 * with the hatched one), edits, adds and removes rows through the draft updater, stops adding at 40 rows, and reads
 * as plain text when read-only.
 */
import { describe, it, expect, vi } from 'vitest'
import { fireEvent, render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import DesignTokensEditor from './DesignTokensEditor'
import { at } from '@test/defined'
import type { DesignTokens } from '../../api/designSystemApi'

const PRIMARY = { name: 'primary', value: '#8e48ff' }
const BROKEN = { name: 'broken', value: 'not a colour!' }
const HEADING = { role: 'heading', family: 'Inter', size: '24px', weight: '600' }
const MEDIUM = { name: 'md', value: '8px' }

const TOKENS: DesignTokens = { colors: [PRIMARY, BROKEN], typography: [HEADING], spacing: [MEDIUM], radius: [] }

/** Renders the editor; `applied()` is every change the editor asked for, applied to `tokens`. */
function renderEditor(tokens: DesignTokens = TOKENS, readOnly = false) {
  const onChange = vi.fn<(change: (current: DesignTokens) => DesignTokens) => void>()
  render(<DesignTokensEditor tokens={tokens} readOnly={readOnly} onChange={onChange} />)
  return { applied: () => onChange.mock.calls.map(([change]) => change(tokens)) }
}

/** The token group headed `label` (its heading's container). */
function group(label: string): HTMLElement {
  const container = screen.getByRole('heading', { name: label }).parentElement
  if (container === null) throw new Error(`no group "${label}"`)
  return container
}

const typeInto = (label: string, index: number, value: string) => {
  fireEvent.change(at(screen.getAllByLabelText(label), index, label), { target: { value } })
}

describe('DesignTokensEditor — editable', () => {
  it('paints a valid colour and marks one it cannot paint', () => {
    renderEditor()
    expect(screen.getByRole('img', { name: 'Color swatch #8e48ff' })).toHaveStyle({ backgroundColor: '#8e48ff' })
    expect(screen.getByRole('img', { name: 'Not a valid color value' })).toBeInTheDocument()
  })

  it.each([
    ['a colour name', 'Name', 0, 'accent', { colors: [{ ...PRIMARY, name: 'accent' }, BROKEN] }],
    ['a colour value', 'Value', 1, '#123456', { colors: [PRIMARY, { ...BROKEN, value: '#123456' }] }],
    ['a spacing value', 'Value', 2, '12px', { spacing: [{ ...MEDIUM, value: '12px' }] }],
  ])('edits %s in its own row only', (_case, label, index, value, patch) => {
    const { applied } = renderEditor()
    typeInto(label, index, value)
    expect(applied()).toStrictEqual([{ ...TOKENS, ...patch }])
  })

  it.each([
    ['Role (e.g. heading)', 'title', { role: 'title' }],
    ['Font family', 'Georgia', { family: 'Georgia' }],
    ['Size', '32px', { size: '32px' }],
    ['Weight', '700', { weight: '700' }],
    ['Size', '', { size: undefined }],
    ['Weight', '', { weight: undefined }],
  ])('edits the type style\'s "%s" to "%s"', (label, value, patch) => {
    const { applied } = renderEditor()
    typeInto(label, 0, value)
    expect(applied()).toStrictEqual([{ ...TOKENS, typography: [{ ...HEADING, ...patch }] }])
  })

  it('removes a colour row', async () => {
    const { applied } = renderEditor()
    await userEvent.setup().click(at(within(group('Colors')).getAllByRole('button', { name: 'Remove token' }), 1))
    expect(applied()).toStrictEqual([{ ...TOKENS, colors: [PRIMARY] }])
  })

  it('removes the type style', async () => {
    const { applied } = renderEditor()
    await userEvent.setup().click(within(group('Typography')).getByRole('button', { name: 'Remove token' }))
    expect(applied()).toStrictEqual([{ ...TOKENS, typography: [] }])
  })

  it.each([
    ['Colors', { colors: [PRIMARY, BROKEN, { name: '', value: '' }] }],
    ['Spacing', { spacing: [MEDIUM, { name: '', value: '' }] }],
    ['Corner radius', { radius: [{ name: '', value: '' }] }],
    ['Typography', { typography: [HEADING, { role: '', family: '', size: undefined, weight: undefined }] }],
  ])('adds an empty row to %s', async (label, patch) => {
    const { applied } = renderEditor()
    await userEvent.setup().click(within(group(label)).getByRole('button', { name: 'Add token' }))
    expect(applied()).toStrictEqual([{ ...TOKENS, ...patch }])
  })

  it('says a group has no tokens yet', () => {
    renderEditor()
    expect(within(group('Corner radius')).getByText('None yet.')).toBeInTheDocument()
  })

  it('stops adding at 40 rows', () => {
    const forty = Array.from({ length: 40 }, (_x, i) => ({ name: `space-${i}`, value: `${i}px` }))
    renderEditor({ ...TOKENS, spacing: forty })
    expect(within(group('Spacing')).getByRole('button', { name: 'Add token' })).toBeDisabled()
  })
})

describe('DesignTokensEditor — read-only', () => {
  it('reads each token as text, with no field, remove or add', () => {
    renderEditor(TOKENS, true)
    expect(screen.getByText('Inter · 24px · 600')).toBeInTheDocument()
    expect(screen.getByText('8px')).toBeInTheDocument()
    expect(screen.queryAllByRole('textbox')).toStrictEqual([])
    expect(screen.queryAllByRole('button')).toStrictEqual([])
  })
})
