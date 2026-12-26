/**
 * An answer's actions (docs/kiro-design-system.md rule 10, two buttons a row): on a project page, Save as document is
 * a button beside Copy, and with Regenerate beside them it is the item of a More menu whose outcome is said on a
 * status line.
 */
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { renderWithQueryClient } from '@test/query-client'
import AnswerActions from './AnswerActions'
import type { PageContext } from '@stream/assistant/contract'

const createDocument = vi.hoisted(() => vi.fn(() => Promise.resolve({ document_id: 'doc_1' })))
vi.mock('../../api/projectsApi', () => ({ projectsApi: { createDocument } }))

const PROJECT: PageContext = { kind: 'project', path: '/projects/proj_1', projectId: 'proj_1' }

beforeEach(() => { createDocument.mockClear() })

describe('AnswerActions', () => {
  it('offers Copy and Save as document as buttons when there is no Regenerate', () => {
    renderWithQueryClient(<AnswerActions text="An answer" page={PROJECT} />)
    expect(screen.getAllByRole('button').map((button) => button.textContent)).toStrictEqual(['Copy', 'Save as document'])
  })

  it('with Regenerate, puts Save as document in a More menu and says what it did', async () => {
    const user = userEvent.setup()
    renderWithQueryClient(<AnswerActions text="An answer" page={PROJECT} onRegenerate={vi.fn()} />)
    expect(screen.queryByRole('button', { name: 'Save as document' })).toBeNull()
    await user.click(screen.getByRole('button', { name: 'More actions' }))
    await user.click(screen.getByRole('menuitem', { name: 'Save as document' }))
    expect(await screen.findByRole('status')).toHaveTextContent('Saved to documents')
    expect(createDocument).toHaveBeenCalledWith('proj_1', expect.objectContaining({ content: 'An answer', document_type: 'custom' }))
  })
})
