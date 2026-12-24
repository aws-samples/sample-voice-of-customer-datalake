/**
 * 7.627.00, the owner's item 1: a persona whose avatar could not be made says so and offers Regenerate, instead of its
 * initial alone. The note goes once an avatar is made; a viewer reads it without the button.
 */
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { renderPersonaDetail } from './persona-detail-fixtures'
import type { ProjectPersona } from '../../api/projectTypes'

const regeneratePersonaAvatar = vi.hoisted(() => vi.fn<(projectId: string, personaId: string) => Promise<{ avatar_url: string | null }>>())
vi.mock('../../api/projectsApi', () => ({ projectsApi: { regeneratePersonaAvatar } }))

const failed: ProjectPersona = {
  persona_id: 'persona_1', name: 'Ada', tagline: 'Ships on Fridays', created_at: '', avatar_failed: true,
}

describe('An avatar that could not be made', () => {
  beforeEach(() => { regeneratePersonaAvatar.mockReset() })

  it('says so and offers Regenerate, which asks first', async () => {
    const user = userEvent.setup()
    renderPersonaDetail(failed)
    expect(screen.getByRole('status')).toHaveTextContent("The avatar couldn't be made.")
    await user.click(screen.getByRole('button', { name: 'Regenerate' }))
    expect(screen.getByRole('dialog')).toHaveTextContent(/replaces the current one/)
    expect(regeneratePersonaAvatar).not.toHaveBeenCalled()
  })

  it('goes once the regenerated avatar is made', async () => {
    regeneratePersonaAvatar.mockResolvedValue({ avatar_url: 'https://cdn.example/avatars/persona_1/new.jpeg?Signature=b' })
    const user = userEvent.setup()
    renderPersonaDetail(failed)
    await user.click(screen.getByRole('button', { name: 'Regenerate' }))
    await user.click(within(screen.getByRole('dialog')).getByRole('button', { name: 'Regenerate avatar' }))
    expect(await screen.findByTestId('persona-avatar')).toBeInTheDocument()
    expect(screen.queryByText("The avatar couldn't be made.")).toBeNull()
  })

  it('tells a viewer without offering the button', () => {
    renderPersonaDetail(failed, { canEdit: false })
    expect(screen.getByRole('status')).toHaveTextContent("The avatar couldn't be made.")
    expect(screen.queryByRole('button', { name: 'Regenerate' })).toBeNull()
  })

  it('is not said for a persona whose avatar was never marked failed', () => {
    renderPersonaDetail({ ...failed, avatar_failed: undefined })
    expect(screen.queryByText("The avatar couldn't be made.")).toBeNull()
  })
})
