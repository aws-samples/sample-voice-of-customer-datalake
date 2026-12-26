/**
 * @fileoverview One metric of the Scoring setup editor: its heading names it (the built-in's default name, or
 * "New metric", when the name is blank), each field hands its edit on for this metric's key, the weight
 * shows its share of the score, the direction toggle says which way is better, and the move and archive
 * buttons act on this metric, the first one never moving up and the last never down.
 */
import { describe, expect, it, vi } from 'vitest'
import { fireEvent, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { ScoringMetricEditor } from './ScoringMetricEditor'
import type { DraftAxis, DraftEdit } from './scoringDraft'

const EFFORT: DraftAxis = {
  key: 'ax_effort',
  id: 'ax_effort',
  builtin: false,
  label: 'Effort',
  description: 'How long it takes',
  weight: 30,
  direction: 'higher_better',
  lowLabel: 'Weeks',
  highLabel: 'Hours',
  archived: false,
}

interface Placement {
  readonly axis?: Partial<DraftAxis>
  readonly index?: number
  readonly count?: number
  readonly defaultName?: string
}

/** The metric at `index` of `count` active metrics, with spies for its actions. */
function renderEditor({ axis = {}, index = 1, count = 3, defaultName = '' }: Placement = {}) {
  const actions = { onEdit: vi.fn<(key: string, edit: DraftEdit) => void>(), onMove: vi.fn(), onArchive: vi.fn() }
  render(
    <ul>
      <ScoringMetricEditor axis={{ ...EFFORT, ...axis }} index={index} count={count} share={25} actions={actions} defaultName={defaultName} />
    </ul>,
  )
  return actions
}

describe('the metric heading', () => {
  it('numbers the metric by its place and names it', () => {
    renderEditor()
    expect(screen.getByRole('heading', { level: 3 })).toHaveTextContent('2.Effort')
  })

  it.each([
    ['the built-in\'s default name when its name is blank', 'Reach', 'Reach'],
    ['"New metric" for a blank metric with no default name', '', 'New metric'],
  ])('shows %s', (_title, defaultName, shown) => {
    renderEditor({ axis: { label: '  ' }, defaultName })
    expect(screen.getByRole('heading', { level: 3 })).toHaveTextContent(`2.${shown}`)
  })
})

describe('editing the metric', () => {
  it.each<[string, keyof DraftEdit]>([
    ['Name', 'label'],
    ['Description', 'description'],
    ['What 1 means', 'lowLabel'],
    ['What 5 means', 'highLabel'],
  ])('hands on a change of %s as its %s', (field, key) => {
    const actions = renderEditor()
    fireEvent.change(screen.getByRole('textbox', { name: field }), { target: { value: 'Changed' } })
    expect(actions.onEdit).toHaveBeenCalledWith('ax_effort', { [key]: 'Changed' })
  })

  it.each([
    ['the number field', 'spinbutton', 'Weight', '40', 40],
    ['the slider', 'slider', 'Weight of Effort', '55', 55],
  ])('hands on a weight typed in %s as a number', (_title, role, name, typed, weight) => {
    const actions = renderEditor()
    fireEvent.change(screen.getByRole(role, { name }), { target: { value: typed } })
    expect(actions.onEdit).toHaveBeenCalledWith('ax_effort', { weight })
  })

  it('shows the weight\'s share of the score, also as the slider\'s spoken value', () => {
    renderEditor()
    expect(screen.getByText('25 % of the score')).toBeInTheDocument()
    expect(screen.getByRole('slider', { name: 'Weight of Effort' })).toHaveAttribute('aria-valuetext', '25 % of the score')
  })

  it('turns the direction to lower is better', async () => {
    const user = userEvent.setup()
    const actions = renderEditor()
    await user.click(screen.getByRole('button', { name: 'Lower is better' }))
    expect(actions.onEdit).toHaveBeenCalledWith('ax_effort', { direction: 'lower_better' })
  })

  it.each([
    ['higher_better', 'Higher is better', 'A 5 makes the proposal rank higher.'],
    ['lower_better', 'Lower is better', 'A 1 makes the proposal rank higher — use this for costs such as effort.'],
  ] as const)('marks %s as chosen and says what it means', (direction, pressed, hint) => {
    renderEditor({ axis: { direction } })
    expect(screen.getByRole('button', { name: pressed })).toHaveAttribute('aria-pressed', 'true')
    expect(screen.getByText(hint)).toBeInTheDocument()
  })
})

describe('the row actions', () => {
  it.each([
    ['up', 'Move Effort up', -1],
    ['down', 'Move Effort down', 1],
  ] as const)('moves the metric %s', async (_way, button, delta) => {
    const user = userEvent.setup()
    const actions = renderEditor()
    await user.click(screen.getByRole('button', { name: button }))
    expect(actions.onMove).toHaveBeenCalledWith('ax_effort', delta)
  })

  it('never moves the first metric up', () => {
    renderEditor({ index: 0 })
    expect(screen.getByRole('button', { name: 'Move Effort up' })).toBeDisabled()
  })

  it('never moves the last metric down', () => {
    renderEditor({ index: 2, count: 3 })
    expect(screen.getByRole('button', { name: 'Move Effort down' })).toBeDisabled()
  })

  it('archives the metric', async () => {
    const user = userEvent.setup()
    const actions = renderEditor()
    await user.click(screen.getByRole('button', { name: 'Archive Effort' }))
    expect(actions.onArchive).toHaveBeenCalledWith('ax_effort')
  })
})
