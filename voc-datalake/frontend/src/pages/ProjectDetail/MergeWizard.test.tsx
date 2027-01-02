import type { ReactNode } from 'react'
import { screen } from '@testing-library/react'
import { renderWithQueryClient } from '@test/query-client'
import { describe, expect, it, vi } from 'vitest'
import { ApiError } from '../../lib/errors'
import { defaultContextConfig } from '../../components/DataSourceWizard/types'
import { MergeWizard } from './Wizards'
import type { MergeToolConfig } from './types'

interface WizardProbeProps {
  readonly title: string
  readonly renderFinalStep: () => ReactNode
  readonly submitLabel: ReactNode
}

vi.mock('react-i18next', () => ({
  useTranslation: (namespace: string) => ({
    t: (key: string) => `${namespace}:${key}`,
  }),
}))

vi.mock('../../components/DataSourceWizard/DataSourceWizard', () => ({
  default: ({ title, renderFinalStep, submitLabel }: WizardProbeProps) => (
    <section>
      <h1>{title}</h1>
      {renderFinalStep()}
      <div>{submitLabel}</div>
    </section>
  ),
}))

const mergeConfig: MergeToolConfig = {
  outputType: 'prd',
  title: '',
  instructions: '',
}

describe('MergeWizard translations', () => {
  it('renders every user-facing wizard label through projectDetail translation keys', () => {
    renderWithStartError(undefined)

    // Keyed by catalogue key, so a failure names the label that went missing.
    const rendered = {
      'wizards.remixDocuments': screen.queryByRole('heading', { level: 1, name: 'projectDetail:wizards.remixDocuments' }),
      'wizards.outputDocType': screen.queryByRole('heading', { level: 3, name: 'projectDetail:wizards.outputDocType' }),
      'wizards.newDocTitle': screen.queryByRole('heading', { level: 3, name: 'projectDetail:wizards.newDocTitle' }),
      'wizards.newDocTitlePlaceholder': screen.queryByPlaceholderText('projectDetail:wizards.newDocTitlePlaceholder'),
      'wizards.remixInstructions': screen.queryByRole('heading', { level: 3, name: 'projectDetail:wizards.remixInstructions' }),
      'wizards.remixInstructionsPlaceholder': screen.queryByPlaceholderText('projectDetail:wizards.remixInstructionsPlaceholder'),
      'wizards.selectAtLeast2': screen.queryByText('projectDetail:wizards.selectAtLeast2'),
      'wizards.submitRemixDocuments': screen.queryByText('projectDetail:wizards.submitRemixDocuments'),
    }
    const missing = Object.entries(rendered).filter(([, element]) => element === null).map(([key]) => key)
    expect(missing).toStrictEqual([])
  })
})

/** The wizard (its final step drawn by the probe), with `startError` if a start failed. */
function renderWithStartError(startError: unknown) {
  renderWithQueryClient(
    <MergeWizard
      personas={[]} documents={[]} contextConfig={defaultContextConfig} mergeConfig={mergeConfig} generating={null}
      startError={startError}
      onContextChange={vi.fn()} onMergeConfigChange={vi.fn()} onClose={vi.fn()} onSubmit={vi.fn()}
    />,
  )
}

describe('MergeWizard start failure (7.223.00)', () => {
  it("shows the server's reason when the start was refused", () => {
    renderWithStartError(new ApiError(400, 'Select at least two documents to combine'))

    expect(screen.getByRole('alert')).toHaveTextContent('Select at least two documents to combine')
  })

  it('falls back to the retry line for a network failure', () => {
    renderWithStartError(new TypeError('Failed to fetch'))

    expect(screen.getByRole('alert')).toHaveTextContent('projectDetail:wizards.startFailed')
  })

  it('shows nothing before a failed attempt', () => {
    renderWithStartError(undefined)

    expect(screen.queryByRole('alert')).not.toBeInTheDocument()
  })
})
