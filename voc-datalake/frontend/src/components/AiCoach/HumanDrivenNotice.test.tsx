/**
 * The Human-driven coaching notice (docs/ways-of-working.md): "Coach me" and "Review my draft" open the assistant on a
 * prompt naming the document, and the stored-document notice shows only for a PR/FAQ / PRD the person writes.
 */
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import type { AiMode } from '../../api/aiModeApi'
import type { OpenAssistantRequest } from '../../assistant/store/openAssistant'

const assistant = vi.hoisted(() => ({ openAssistant: vi.fn<(request: OpenAssistantRequest) => void>() }))
const aiMode: { current: AiMode } = vi.hoisted(() => ({
  current: { mode: 'human_driven', ai_writing_prfaq: false, ai_writing_prd: false },
}))
vi.mock('../../assistant/store/openAssistant', () => assistant)
vi.mock('../../hooks/useMyAiMode', () => ({ useMyAiMode: () => aiMode.current }))

import HumanDrivenNotice, { DocumentCoachingNotice } from './HumanDrivenNotice'

const HUMAN: AiMode = { mode: 'human_driven', ai_writing_prfaq: false, ai_writing_prd: false }
const COACH_PRFAQ = 'Coach me while I write the PR/FAQ. Do not write it for me: ask me the questions a Working '
  + 'Backwards reviewer would ask, one section at a time, and tell me what a strong answer contains.'
const REVIEW_PRD = 'Review my draft of the PRD "Faster refunds". Quote my own words, say what works and what is '
  + 'missing, and back it with customer feedback. Do not rewrite it for me.'

beforeEach(() => {
  assistant.openAssistant.mockReset()
  aiMode.current = HUMAN
})

describe('HumanDrivenNotice', () => {
  it('opens the assistant on a coaching prompt for the document type when it has no title', async () => {
    render(<HumanDrivenNotice docType="prfaq" title="   " />)
    await userEvent.click(screen.getByRole('button', { name: 'Coach me' }))
    expect(assistant.openAssistant).toHaveBeenCalledWith({ prompt: COACH_PRFAQ })
  })

  it('offers no review before a draft exists', () => {
    render(<HumanDrivenNotice docType="prd" />)
    expect(screen.queryByRole('button', { name: 'Review my draft' })).not.toBeInTheDocument()
  })

  it('asks for a review of the named draft once one exists', async () => {
    render(<HumanDrivenNotice docType="prd" title=" Faster refunds " canReview />)
    await userEvent.click(screen.getByRole('button', { name: 'Review my draft' }))
    expect(assistant.openAssistant).toHaveBeenCalledWith({ prompt: REVIEW_PRD })
  })
})

describe('DocumentCoachingNotice', () => {
  it('shows the notice, with the review button, on a PR/FAQ a Human-driven person has drafted', () => {
    render(<DocumentCoachingNotice documentType="prfaq" title="Faster refunds" hasContent />)
    expect(screen.getByRole('note')).toHaveTextContent('Human-driven: you write, AI coaches.')
    expect(screen.getByRole('button', { name: 'Review my draft' })).toBeInTheDocument()
  })

  it.each<[string, string, AiMode]>([
    ['a document type the mode does not gate', 'custom', HUMAN],
    ['a person working AI-driven', 'prd', { mode: 'ai_driven', ai_writing_prfaq: false, ai_writing_prd: false }],
    ['a PRD unlocked for the AI', 'prd', { mode: 'human_driven', ai_writing_prfaq: false, ai_writing_prd: true }],
  ])('shows nothing for %s', (_case, documentType, mode) => {
    aiMode.current = mode
    render(<DocumentCoachingNotice documentType={documentType} title="Faster refunds" hasContent={false} />)
    expect(screen.queryByRole('note')).not.toBeInTheDocument()
  })
})
