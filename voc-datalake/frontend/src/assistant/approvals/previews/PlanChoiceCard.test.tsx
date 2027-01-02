/**
 * The plan card shows a choosing step's every candidate in full: the user approves the exact texts a
 * step may pick from, so each one is on the card, by its id, with its label, before anything runs.
 */
import { beforeEach, describe, it, expect } from 'vitest'
import { screen, within } from '@testing-library/react'
import { renderApprovalCard } from '@test/approvalCardHarness'
import type { AssistantToolCall } from '../../types'
import { stubElementScrollIntoView } from '../../../test/stubScrollTo'

beforeEach(() => stubElementScrollIntoView())

const LONG = `Live baggage tracking in the app, ${'with every leg of the trip shown, '.repeat(12)}from the reviews only`
const PLAN = {
  schema: 'voc-plan/1',
  goal: 'Choose the delivery feature with the most evidence, then a PR/FAQ',
  steps: [
    { id: 's1', pack: 'core', kind: 'write', title: 'Create the delivery project',
      write: { tool: 'create_project', args: { name: 'Example Air - Delivery' } }, produces: ['project_id'] },
    { id: 's2', pack: 'insights', kind: 'think', after: ['s1'], title: 'Pick the strongest feature',
      think: { brief: 'Pick the feature idea with the most evidence.', choose_from: [
        { id: 'refunds', feature_idea: 'Refunds paid within two days, from the reviews only' },
        { id: 'tracking', feature_idea: LONG, custom_instructions: 'Travellers who lost a bag, from their reviews only' },
      ] }, produces: ['choice', 'feature_idea', 'reason'] },
  ],
}
const proposal: AssistantToolCall = { id: 'c1', name: 'propose_plan', args: PLAN }

/** The rendered card's s2 step. */
function choosingStep(): HTMLElement {
  renderApprovalCard(proposal, { kind: 'home', path: '/' }, { conversationId: 'conv_1' })
  return screen.getByTestId('plan-step-s2')
}

/** The `n`th approved option of the card's choosing step. */
function optionAt(options: readonly HTMLElement[], n: number): HTMLElement {
  const option = options[n]
  if (option === undefined) throw new Error(`the card shows no option ${n}`)
  return option
}

const optionsIn = (step: HTMLElement) => within(within(step).getByRole('list', { name: 'Approved options' })).getAllByRole('listitem')
const labelsIn = (option: HTMLElement) =>
  within(option).getAllByText(/^(Feature idea|Persona instructions)$/u).map((label) => label.textContent)

describe('a choosing step on the plan card', () => {
  it('shows its brief and says it picks one of the approved options', () => {
    const step = within(choosingStep())
    expect(step.getByText('Pick the feature idea with the most evidence.')).toBeInTheDocument()
    expect(step.getByText('Picks one of these approved options:')).toBeInTheDocument()
  })

  it('lists every candidate by its id', () => {
    expect(optionsIn(choosingStep()).map((option) => option.dataset.choice)).toStrictEqual(['refunds', 'tracking'])
  })

  it('shows each candidate’s texts in full, each with its label', () => {
    const options = optionsIn(choosingStep())
    expect(within(optionAt(options, 1)).getByText(LONG)).toBeInTheDocument()
    expect(within(optionAt(options, 1)).getByText('Travellers who lost a bag, from their reviews only')).toBeInTheDocument()
    expect(labelsIn(optionAt(options, 0))).toStrictEqual(['Feature idea'])
    expect(labelsIn(optionAt(options, 1))).toStrictEqual(['Feature idea', 'Persona instructions'])
  })
})
