/**
 * @fileoverview The project wizards' final steps (Wizards.tsx), drawn by a probe of the shared DataSourceWizard: the
 * research question's AI suggestions (listed, applied keeping a typed title, none found, a failure in its own words),
 * the fields each wizard reports as they change, the remix's two-document floor, and a PRD / PR-FAQ start's
 * refusals named per type beside the types that started.
 */
import type { ReactNode } from 'react'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { fireEvent, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import i18n from 'i18next'
import { renderWithQueryClient } from '@test/query-client'
import { ApiError } from '../../lib/errors'
import { defaultContextConfig } from '../../components/DataSourceWizard/types'
import type { ContextConfig } from '../../components/DataSourceWizard/types'
import { DocStartError } from './docStarts'
import { MergeWizard, PersonaWizard, ResearchWizard, WizardStartError } from './Wizards'
import type { MergeToolConfig, PersonaToolConfig, ResearchToolConfig } from './types'

const mockSuggest = vi.fn<(projectId: string, body: { response_language?: string }) => Promise<unknown>>()
vi.mock('../../api/projectsApi', () => ({
  projectsApi: {
    suggestResearchQuestions: (projectId: string, body: { response_language?: string }) => mockSuggest(projectId, body),
  },
}))

vi.mock('../../runtimeConfig', async (importOriginal) => ({
  ...await importOriginal<typeof import('../../runtimeConfig')>(), isWebSearchAvailable: () => false,
}))

vi.mock('../../components/DataSourceWizard/DataSourceWizard', () => ({
  default: ({ title, renderFinalStep }: { title: string; renderFinalStep: () => ReactNode }) => (
    <section><h1>{title}</h1>{renderFinalStep()}</section>
  ),
}))

const W = (key: string, opts?: Record<string, unknown>) => i18n.t(`wizards.${key}`, { ns: 'projectDetail', ...opts })
const shared = { personas: [], documents: [], generating: null, onContextChange: vi.fn(), onClose: vi.fn(), onSubmit: vi.fn() }

function renderResearch(config: Partial<ResearchToolConfig> = {}) {
  const onChange = vi.fn<(c: ResearchToolConfig) => void>()
  const researchConfig: ResearchToolConfig = { question: '', title: '', useWebSearch: false, ...config }
  renderWithQueryClient(
    <ResearchWizard {...shared} projectId="proj-1" contextConfig={defaultContextConfig} researchConfig={researchConfig}
      onResearchConfigChange={onChange} />,
  )
  return { onChange, user: userEvent.setup() }
}

/** Render the research step (the suggestions answering as `mockSuggest` was set) and press AI suggest. */
async function pressSuggest(config: Partial<ResearchToolConfig> = {}) {
  const rendered = renderResearch(config)
  await rendered.user.click(screen.getByRole('button', { name: W('researchSuggest') }))
  return rendered
}

const SUGGESTIONS = {
  suggestions: [
    { title: 'Late deliveries', question: 'Why do deliveries arrive late?' },
    { title: '', question: 'What would people pay for faster delivery?' },
    { question: 'A malformed item without a title field' },
  ],
}

beforeEach(() => {
  mockSuggest.mockResolvedValue(SUGGESTIONS)
})

describe('ResearchWizard AI suggestions', () => {
  it('asks for suggestions in the reader\'s language and lists the well-formed ones', async () => {
    await pressSuggest()
    expect(mockSuggest).toHaveBeenCalledWith('proj-1', { response_language: i18n.language })
    expect(await screen.findByText(W('researchSuggestPick'))).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /Late deliveries/ })).toHaveTextContent('Why do deliveries arrive late?')
    expect(screen.queryByText('A malformed item without a title field')).not.toBeInTheDocument()
  })

  it('names an untitled suggestion by its question', async () => {
    await pressSuggest()
    expect(await screen.findByRole('button', { name: 'What would people pay for faster delivery?' })).toBeInTheDocument()
  })

  it('applies a suggestion\'s question and title when no title was typed', async () => {
    const { user, onChange } = await pressSuggest()
    await user.click(await screen.findByRole('button', { name: /Late deliveries/ }))
    expect(onChange).toHaveBeenCalledWith({ question: 'Why do deliveries arrive late?', title: 'Late deliveries', useWebSearch: false })
  })

  it('keeps a title already typed when a suggestion is applied', async () => {
    const { user, onChange } = await pressSuggest({ title: 'Q3 delivery study' })
    await user.click(await screen.findByRole('button', { name: /Late deliveries/ }))
    expect(onChange).toHaveBeenCalledWith({ question: 'Why do deliveries arrive late?', title: 'Q3 delivery study', useWebSearch: false })
  })

  it('says so when the feedback yields no suggestion', async () => {
    mockSuggest.mockResolvedValue({ suggestions: [] })
    await pressSuggest()
    expect(await screen.findByText(W('researchSuggestEmpty'))).toBeInTheDocument()
    expect(screen.queryByText(W('researchSuggestPick'))).not.toBeInTheDocument()
  })

  it.each([
    ['an error in its own words', new Error('Too many requests'), 'Too many requests'],
    ['a generic line for anything else', 'refused', 'Failed to suggest questions'],
  ])('shows a failure as %s', async (_label, failure, text) => {
    mockSuggest.mockRejectedValue(failure)
    await pressSuggest()
    expect(await screen.findByText(text)).toBeInTheDocument()
  })

  it('holds the button while the suggestions are on their way', async () => {
    mockSuggest.mockReturnValue(new Promise(() => {}))
    await pressSuggest()
    expect(screen.getByRole('button', { name: W('researchSuggesting') })).toBeDisabled()
  })
})

describe('ResearchWizard fields', () => {
  it.each([
    ['question', 'e.g., What are the main pain points...', { question: 'W', title: '', useWebSearch: false }],
    ['title', 'e.g., Delivery Pain Points Analysis', { question: '', title: 'W', useWebSearch: false }],
  ])('reports the %s as it is typed', async (_field, placeholder, expected) => {
    const { user, onChange } = renderResearch()
    await user.type(screen.getByPlaceholderText(placeholder), 'W')
    expect(onChange).toHaveBeenCalledWith(expected)
  })
})

describe('PersonaWizard fields', () => {
  const personaConfig: PersonaToolConfig = { personaCount: 3, customInstructions: '', mode: 'add' }

  function renderPersonas() {
    const onChange = vi.fn<(c: PersonaToolConfig) => void>()
    renderWithQueryClient(
      <PersonaWizard {...shared} projectId="proj-1" contextConfig={defaultContextConfig} personaConfig={personaConfig}
        onPersonaConfigChange={onChange} />,
    )
    return onChange
  }

  it('reports the persona count from the slider', () => {
    const onChange = renderPersonas()
    fireEvent.change(screen.getByRole('slider'), { target: { value: '5' } })
    expect(onChange).toHaveBeenCalledWith({ ...personaConfig, personaCount: 5 })
  })

  it('reports the custom instructions as they are typed', async () => {
    const onChange = renderPersonas()
    await userEvent.type(screen.getByPlaceholderText('e.g., Focus on business travelers...'), 'F')
    expect(onChange).toHaveBeenCalledWith({ ...personaConfig, customInstructions: 'F' })
  })
})

describe('MergeWizard fields', () => {
  const mergeConfig: MergeToolConfig = { outputType: 'prd', title: '', instructions: '' }

  function renderMerge(contextConfig: ContextConfig = defaultContextConfig) {
    const onChange = vi.fn<(c: MergeToolConfig) => void>()
    renderWithQueryClient(
      <MergeWizard {...shared} contextConfig={contextConfig} mergeConfig={mergeConfig} onMergeConfigChange={onChange} />,
    )
    return onChange
  }

  it('marks the chosen output type and reports another', async () => {
    const onChange = renderMerge()
    expect(screen.getByRole('button', { name: 'PRD' })).toHaveAttribute('aria-pressed', 'true')
    await userEvent.click(screen.getByRole('button', { name: 'PRFAQ' }))
    expect(onChange).toHaveBeenCalledWith({ ...mergeConfig, outputType: 'prfaq' })
  })

  it.each([
    ['title', W('newDocTitlePlaceholder'), { ...mergeConfig, title: 'R' }],
    ['instructions', W('remixInstructionsPlaceholder'), { ...mergeConfig, instructions: 'R' }],
  ])('reports the %s as it is typed', async (_field, placeholder, expected) => {
    const onChange = renderMerge()
    await userEvent.type(screen.getByPlaceholderText(placeholder), 'R')
    expect(onChange).toHaveBeenCalledWith(expected)
  })

  it('drops the two-document warning once two documents are selected', () => {
    renderMerge({ ...defaultContextConfig, selectedDocumentIds: ['doc-1'], selectedResearchIds: ['res-1'] })
    expect(screen.queryByText(W('selectAtLeast2'))).not.toBeInTheDocument()
  })
})

describe('WizardStartError for a PRD / PR-FAQ start', () => {
  it('names each refused type with its reason, or a retry line without one', () => {
    renderWithQueryClient(<WizardStartError error={new DocStartError([
      { docType: 'prd', error: new ApiError(400, 'No feedback matches the filters') },
      { docType: 'prfaq', error: new TypeError('Failed to fetch') },
    ], [])} />)
    expect(screen.getByText(W('docNotStarted', { docType: 'PRD', reason: 'No feedback matches the filters' }))).toBeInTheDocument()
    expect(screen.getByText(W('docNotStartedRetry', { docType: 'PR/FAQ' }))).toBeInTheDocument()
  })

  it('says which type started and is running beside the refused one', () => {
    renderWithQueryClient(<WizardStartError error={new DocStartError([{ docType: 'prfaq', error: new TypeError('offline') }], ['prd'])} />)
    expect(screen.getByRole('alert')).toHaveTextContent(W('docStartedRunning', { docType: 'PRD' }))
  })

  it('shows nothing without a failure', () => {
    renderWithQueryClient(<WizardStartError error={null} />)
    expect(screen.queryByRole('alert')).not.toBeInTheDocument()
  })
})
