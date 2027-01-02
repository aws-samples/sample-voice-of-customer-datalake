/**
 * 7.223.00: the PRD / PR-FAQ wizard's final step says why a start failed (it used to stop its
 * spinner and say nothing), names the type refused when only one of the two was, and says the
 * other is running. The step is drawn by a probe of the shared wizard (the steps before it are
 * the shared wizard's own); that the wizard stays open for the retry is the page's test
 * (ProjectDetail.docStart.test.tsx).
 */
import type { ReactNode } from 'react'
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen } from '@testing-library/react'
import { ApiError } from '../../lib/errors'
import { baseWizardProps, createWizardWrapper, resetWizardMocks } from './wizard-fixtures'
import { wizardApiClientMock, wizardConfigStoreMock } from '../../components/DataSourceWizard/dataSourceWizard-fixtures'
import { DocWizard } from './DocWizard'
import { DocStartError } from './docStarts'
import type { DocToolConfig } from './types'

vi.mock('../../api/projectsApi', () => ({ projectsApi: {} }))
vi.mock('../../api/client', () => wizardApiClientMock())
vi.mock('../../store/configStore', () => wizardConfigStoreMock())
interface WizardProbeProps {
  readonly renderFinalStep: () => ReactNode
}

vi.mock('../../components/DataSourceWizard/DataSourceWizard', () => ({
  default: ({ renderFinalStep }: WizardProbeProps) => <section>{renderFinalStep()}</section>,
}))

const NO_BOARDS = "Feedback board requests aren't available in workspaces yet: leave data_sources.feature_requests off."
const BOTH: DocToolConfig = {
  docTypes: ['prd', 'prfaq'],
  title: 'Checkout revamp',
  featureIdea: 'Pay in one tap',
  customerQuestions: ['', '', '', '', ''],
}

async function finalStepWith(startError: unknown, docConfig: DocToolConfig = BOTH) {
  render(<DocWizard {...baseWizardProps()} docConfig={docConfig} onDocConfigChange={vi.fn()} startError={startError} />,
    { wrapper: createWizardWrapper() })
  await screen.findByText(/document type/i)
}

describe('DocWizard start failure (7.223.00)', () => {
  beforeEach(resetWizardMocks)

  it("names the refused type with the server's reason, and says the other is running", async () => {
    await finalStepWith(new DocStartError([{ docType: 'prd', error: new ApiError(400, NO_BOARDS) }], ['prfaq']))

    const alert = screen.getByRole('alert')
    expect(alert).toHaveTextContent(`PRD wasn't started: ${NO_BOARDS}`)
    expect(alert).toHaveTextContent("PR/FAQ started and is running. Generating again starts only what wasn't started.")
  })

  it('names each type when both were refused, and nothing as running', async () => {
    await finalStepWith(new DocStartError([
      { docType: 'prd', error: new ApiError(400, NO_BOARDS) },
      { docType: 'prfaq', error: new ApiError(400, NO_BOARDS) },
    ], []))

    const alert = screen.getByRole('alert')
    expect(alert).toHaveTextContent(`PRD wasn't started: ${NO_BOARDS}`)
    expect(alert).toHaveTextContent(`PR/FAQ wasn't started: ${NO_BOARDS}`)
    expect(alert).not.toHaveTextContent('is running')
  })

  it('falls back to the retry line for a network failure', async () => {
    await finalStepWith(new DocStartError([{ docType: 'prfaq', error: new TypeError('Failed to fetch') }], []),
      { ...BOTH, docTypes: ['prfaq'] })

    const alert = screen.getByRole('alert')
    expect(alert).toHaveTextContent("PR/FAQ wasn't started. Try again.")
    expect(alert).not.toHaveTextContent('Failed to fetch')
  })

  it('shows nothing before a failed attempt', async () => {
    await finalStepWith(undefined)

    expect(screen.queryByRole('alert')).not.toBeInTheDocument()
  })
})
