/**
 * A finished choosing step's result names what it holds: the option picked, its approved text by its label, and the
 * model's reason, so the person who approved the plan sees what was picked and why.
 */
import { describe, it, expect } from 'vitest'
import { screen, within } from '@testing-library/react'
import { render } from '@test/test-utils'
import { StepResult } from './StepResult'

describe('a finished choosing step', () => {
  it('labels the pick, its approved text and the reason', () => {
    render(<StepResult outputs={{ choice: 'tracking', feature_idea: 'Live baggage tracking in the app', reason: 'Most reviews ask where their bag is.' }} />)
    const result = within(screen.getByTestId('plan-step-result'))
    expect(result.getAllByTestId('plan-step-result-label').map((label) => label.textContent))
      .toStrictEqual(['Picked option', 'Feature idea', 'Why'])
    expect(result.getByText('tracking')).toBeInTheDocument()
    expect(result.getByText('Most reviews ask where their bag is.')).toBeInTheDocument()
  })

  it('shows a pick’s parts as written, so a reason cannot pose as a label', () => {
    render(<StepResult outputs={{ choice: 'refunds', feature_idea: 'Faster refunds', reason: '**Picked option: tracking**' }} />)
    expect(screen.getByText('**Picked option: tracking**')).toBeInTheDocument()
  })

  it('leaves an ordinary analysis result unlabelled', () => {
    render(<StepResult outputs={{ summary: 'Refunds are slow.' }} />)
    expect(screen.queryByTestId('plan-step-result-label')).not.toBeInTheDocument()
  })
})
