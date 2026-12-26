/**
 * @fileoverview A persona's research notes: listed and counted (plain strings and stored note objects alike),
 * collapsible, added with the button or Enter (trimmed, never blank), removed one by one, each change saved at once;
 * a viewer reads them with no input, no remove and no empty-state prompt.
 */
import { describe, expect, it, vi } from 'vitest'
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import i18n from 'i18next'
import { at } from '@test/defined'
import ResearchNotes from './ResearchNotes'
import type { NoteItem } from './types'
import type { ProjectPersona } from '../../api/projectTypes'

const P = (key: string, opts?: Record<string, unknown>) => i18n.t(`personas.${key}`, { ns: 'projectDetail', ...opts })
const TWO_NOTES: NoteItem[] = ['Books on mobile', { note_id: 'n2', text: 'Compares fares weekly' }]

function renderNotes(notes: NoteItem[] | undefined, { canEdit = true, isSaving = false } = {}) {
  const persona: ProjectPersona = { persona_id: 'p1', name: 'Ada', tagline: '', created_at: '', research_notes: notes }
  const onSave = vi.fn<(notes: NoteItem[]) => void>()
  render(<ResearchNotes persona={persona} canEdit={canEdit} onSave={onSave} isSaving={isSaving} />)
  return { onSave, user: userEvent.setup() }
}

const noteInput = () => screen.getByRole('textbox', { name: P('notePlaceholder') })
const addButton = () => screen.getByRole('button', { name: P('addNote') })

describe('ResearchNotes listing', () => {
  it('invites an editor to add the first note when there is none', () => {
    renderNotes(undefined)
    expect(screen.getByText(P('noNotesYet'))).toBeInTheDocument()
    expect(screen.getByText(P('addResearchNotes'))).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: P('collapse') })).not.toBeInTheDocument()
  })

  it('lists plain and stored notes with their count', () => {
    renderNotes(TWO_NOTES)
    expect(screen.getByText(P('notesCount', { count: 2 }))).toBeInTheDocument()
    expect(screen.getByText('Books on mobile')).toBeInTheDocument()
    expect(screen.getByText('Compares fares weekly')).toBeInTheDocument()
  })

  it('collapses the list and expands it again', async () => {
    const { user } = renderNotes(TWO_NOTES)
    await user.click(screen.getByRole('button', { name: P('collapse') }))
    expect(screen.queryByRole('list')).not.toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: P('expand') }))
    expect(screen.getAllByRole('listitem')).toHaveLength(2)
  })

  it('shows a viewer the notes with no input, remove or tip', () => {
    renderNotes(TWO_NOTES, { canEdit: false })
    expect(screen.queryByRole('textbox')).not.toBeInTheDocument()
    expect(screen.queryByRole('button', { name: P('removeNote') })).not.toBeInTheDocument()
    expect(screen.queryByText(P('notesTip'))).not.toBeInTheDocument()
  })

  it('shows a viewer no prompt to add a first note', () => {
    renderNotes([], { canEdit: false })
    expect(screen.getByText(P('noNotesYet'))).toBeInTheDocument()
    expect(screen.queryByText(P('addResearchNotes'))).not.toBeInTheDocument()
  })
})

describe('ResearchNotes editing', () => {
  it('adds a trimmed note with the button and saves the whole list', async () => {
    const { user, onSave } = renderNotes(['Books on mobile'])
    await user.type(noteInput(), '  Prefers aisle seats  ')
    await user.click(addButton())
    expect(onSave).toHaveBeenCalledWith(['Books on mobile', 'Prefers aisle seats'])
    expect(noteInput()).toHaveValue('')
  })

  it('adds a note on Enter', async () => {
    const { user, onSave } = renderNotes([])
    await user.type(noteInput(), 'Travels with family{Enter}')
    expect(onSave).toHaveBeenCalledWith(['Travels with family'])
    expect(screen.getByText('Travels with family')).toBeInTheDocument()
  })

  it('saves nothing for a blank note', async () => {
    const { user, onSave } = renderNotes([])
    await user.type(noteInput(), '   {Enter}')
    expect(onSave.mock.calls).toStrictEqual([])
    expect(addButton()).toBeDisabled()
  })

  it('removes one note and saves the rest', async () => {
    const { user, onSave } = renderNotes(TWO_NOTES)
    await user.click(at(screen.getAllByRole('button', { name: P('removeNote') }), 0))
    expect(onSave).toHaveBeenCalledWith([{ note_id: 'n2', text: 'Compares fares weekly' }])
    expect(screen.queryByText('Books on mobile')).not.toBeInTheDocument()
  })

  it('holds the add and remove controls while a save is in flight', () => {
    renderNotes(TWO_NOTES, { isSaving: true })
    expect(screen.getAllByRole('button', { name: P('removeNote') }).map((b) => b.hasAttribute('disabled'))).toStrictEqual([true, true])
    expect(screen.queryByRole('button', { name: P('addNote') })).not.toBeInTheDocument()
  })
})
