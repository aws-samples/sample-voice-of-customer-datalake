/**
 * @fileoverview Protect a persona from the Personas tab (ported from #429 by @aws-bryan): the lock
 * (an item of the persona header's ⋯ menu) saves through `PUT .../protection`, the shown state is the loaded
 * project's (not the click-time copy), and the wait belongs to the persona being saved (bbdc635a).
 */
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { renderWithQueryClient } from '../../test/query-client'
import PersonasTab from './PersonasTab'
import { projectPersonaScope } from './personaScope'
import type { ProjectPersona } from '../../api/projectTypes'
import type { ComponentProps } from 'react'

const setPersonaProtected = vi.hoisted(() => vi.fn())
vi.mock('../../api/projectsApi', () => ({
  projectsApi: { setPersonaProtected, regeneratePersonaAvatar: vi.fn() },
}))

const ada: ProjectPersona = { persona_id: 'p-ada', name: 'Ada Moreno', tagline: 'Plans ahead', created_at: '' }
const grace: ProjectPersona = { persona_id: 'p-grace', name: 'Grace Okafor', tagline: 'Flies weekly', created_at: '' }

function props(overrides: Partial<ComponentProps<typeof PersonasTab>> = {}): ComponentProps<typeof PersonasTab> {
  return {
    scope: projectPersonaScope('proj_1'), personas: [ada, grace], canEdit: true, selectedPersona: ada,
    onSelectPersona: vi.fn(), onEditPersona: vi.fn(), onDeletePersona: vi.fn(), onSaveNotes: vi.fn(),
    onGeneratePersonas: vi.fn(), onImportPersona: vi.fn(), isDeleting: false, isSavingNotes: false,
    ...overrides,
  }
}

/** The selected persona's ⋯ menu opened (two controls a row, design system rule 10): its protect item. */
async function lockItem(persona: string, name: RegExp): Promise<HTMLElement> {
  await userEvent.click(screen.getByRole('button', { name: `More actions for ${persona}` }))
  return screen.getByRole('menuitem', { name })
}

/** Whether the item waits ("Saving…" under it, aria-disabled), then the menu closed again. */
async function waits(item: HTMLElement): Promise<boolean> {
  const busy = item.getAttribute('aria-disabled') === 'true'
  await userEvent.keyboard('{Escape}')
  return busy
}

describe('PersonasTab protect toggle', () => {
  beforeEach(() => { setPersonaProtected.mockReset() })

  it('protects the selected persona', async () => {
    setPersonaProtected.mockResolvedValue({ success: true })
    renderWithQueryClient(<PersonasTab {...props()} />)
    await userEvent.click(await lockItem('Ada Moreno', /^Protect this persona/))
    expect(setPersonaProtected).toHaveBeenCalledWith('proj_1', 'p-ada', true)
  })

  it('shows the loaded project\'s state, not the click-time copy', async () => {
    // Selected before it was protected; the project has since reloaded with protected: true.
    renderWithQueryClient(<PersonasTab {...props({ personas: [{ ...ada, protected: true }, grace] })} />)
    expect(await lockItem('Ada Moreno', /^Stop protecting/)).toBeInTheDocument()
    expect(screen.getAllByText('Protected').length).toBeGreaterThan(0)
  })

  it('marks a protected persona in the list', () => {
    renderWithQueryClient(<PersonasTab {...props({ personas: [ada, { ...grace, protected: true }] })} />)
    const graceCard = screen.getByRole('button', { name: /^Grace Okafor/ })
    expect(within(graceCard).getByLabelText('Protected')).toBeInTheDocument()
  })

  it('keeps the wait on the persona being saved when another one is selected', async () => {
    setPersonaProtected.mockReturnValue(new Promise(() => {}))
    const view = renderWithQueryClient(<PersonasTab {...props()} />)
    await userEvent.click(await lockItem('Ada Moreno', /^Protect this persona/))
    expect(await waits(await lockItem('Ada Moreno', /^Protect this persona/))).toBe(true)

    view.rerender(<PersonasTab {...props({ selectedPersona: grace })} />)
    expect(await waits(await lockItem('Grace Okafor', /^Protect this persona/))).toBe(false)
    view.rerender(<PersonasTab {...props({ selectedPersona: ada })} />)
    expect(await waits(await lockItem('Ada Moreno', /^Protect this persona/))).toBe(true)
  })

  it('says when the save failed', async () => {
    setPersonaProtected.mockRejectedValue(new Error('API Error: 500'))
    renderWithQueryClient(<PersonasTab {...props()} />)
    await userEvent.click(await lockItem('Ada Moreno', /^Protect this persona/))
    expect(await screen.findByRole('alert')).toHaveTextContent('Could not change the protection')
  })

  it('offers no toggle to a viewer', () => {
    renderWithQueryClient(<PersonasTab {...props({ canEdit: false, personas: [{ ...ada, protected: true }, grace] })} />)
    expect(screen.queryByRole('button', { name: /protect|^More actions for/i })).toBeNull()
    expect(screen.getAllByText('Protected').length).toBeGreaterThan(0)
  })
})
