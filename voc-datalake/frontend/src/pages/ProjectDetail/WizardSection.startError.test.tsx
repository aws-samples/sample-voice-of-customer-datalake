/**
 * 7.223.00: WizardSection hands each wizard its own start's refusal. The page passes
 * docMut.error and mergeMut.error; without the hand-over a refused PRD or remix said nothing.
 */
import type { ReactNode } from 'react'
import { screen } from '@testing-library/react'
import { renderWithQueryClient } from '@test/query-client'
import { describe, expect, it, vi } from 'vitest'
import { ApiError } from '../../lib/errors'
import { defaultContextConfig } from '../../components/DataSourceWizard/types'
import WizardSection from './WizardSection'

interface WizardProbeProps {
  readonly renderFinalStep: () => ReactNode
}

vi.mock('../../components/DataSourceWizard/DataSourceWizard', () => ({
  default: ({ renderFinalStep }: WizardProbeProps) => <section>{renderFinalStep()}</section>,
}))
vi.mock('../../api/projectsApi', () => ({ projectsApi: {} }))

const REMIX_REFUSED = 'Select at least two documents to combine'
const DOC_REFUSED = 'The project has no feedback in this window'

function renderSection(activeWizard: 'doc' | 'merge', errors: { doc?: unknown; merge?: unknown }) {
  renderWithQueryClient(
    <WizardSection
      activeWizard={activeWizard}
      projectId="proj-1"
      personas={[]}
      documents={[]}
      contextConfig={defaultContextConfig}
      personaConfig={{ personaCount: 3, customInstructions: '', mode: 'add' }}
      researchConfig={{ question: '', title: '', useWebSearch: false }}
      docConfig={{ docTypes: ['prd'], title: '', featureIdea: '', customerQuestions: ['', '', '', '', ''] }}
      mergeConfig={{ outputType: 'prd', title: '', instructions: '' }}
      generating={null}
      docStartError={errors.doc}
      mergeStartError={errors.merge}
      onContextChange={vi.fn()}
      onPersonaConfigChange={vi.fn()}
      onResearchConfigChange={vi.fn()}
      onDocConfigChange={vi.fn()}
      onMergeConfigChange={vi.fn()}
      onClose={vi.fn()}
      onSubmitPersona={vi.fn()}
      onSubmitResearch={vi.fn()}
      onSubmitDoc={vi.fn()}
      onSubmitMerge={vi.fn()}
    />,
  )
}

describe('WizardSection start refusals (7.223.00)', () => {
  it("gives the remix wizard the remix's refusal, never the documents'", () => {
    renderSection('merge', { merge: new ApiError(400, REMIX_REFUSED), doc: new ApiError(400, DOC_REFUSED) })

    expect(screen.getByRole('alert')).toHaveTextContent(REMIX_REFUSED)
    expect(screen.getByRole('alert')).not.toHaveTextContent(DOC_REFUSED)
  })

  it("gives the documents wizard the documents' refusal, never the remix's", () => {
    renderSection('doc', { doc: new ApiError(400, DOC_REFUSED), merge: new ApiError(400, REMIX_REFUSED) })

    expect(screen.getByRole('alert')).toHaveTextContent(DOC_REFUSED)
    expect(screen.getByRole('alert')).not.toHaveTextContent(REMIX_REFUSED)
  })
})
