import { describe, it, expect, vi } from 'vitest'
import { fireEvent, screen } from '@testing-library/react'
import { renderWithQueryClient } from '../../test/query-client'
import userEvent from '@testing-library/user-event'
import PersonasTab from './PersonasTab'
import { projectPersonaScope } from './personaScope'
import type { ProjectPersona } from '../../api/projectTypes'
import { required } from '../../components/component-spec-fixtures'

const mockPersona: ProjectPersona = {
  persona_id: '1',
  name: 'TestUser',
  tagline: 'Test tagline',
  created_at: '',
}

const noPersonas: ProjectPersona[] = []

const defaultProps = {
  scope: projectPersonaScope('proj_1'),
  personas: noPersonas,
  canEdit: true,
  selectedPersona: null,
  onSelectPersona: vi.fn(),
  onEditPersona: vi.fn(),
  onDeletePersona: vi.fn(),
  onSaveNotes: vi.fn(),
  onGeneratePersonas: vi.fn(),
  onImportPersona: vi.fn(),
  isDeleting: false,
  isSavingNotes: false,
}

describe('PersonasTab', () => {
  it('offers "Copy from…" when the page passes the action (5.60)', async () => {
    const user = userEvent.setup()
    const onCopyPersonas = vi.fn()
    renderWithQueryClient(<PersonasTab {...defaultProps} onCopyPersonas={onCopyPersonas} />)
    // Copy from… and Import share a More menu beside Generate (two buttons a row, design system rule 10).
    expect(screen.queryByRole('button', { name: /Import Persona/i })).not.toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: 'More ways to add personas' }))
    expect(screen.getAllByRole('menuitem').map((item) => item.textContent)).toStrictEqual(['Import Persona', 'Copy from…'])
    await user.click(screen.getByRole('menuitem', { name: 'Copy from…' }))
    expect(onCopyPersonas).toHaveBeenCalledTimes(1)
  })

  it('offers no "Copy from…" to an editor when the page passes no action', () => {
    renderWithQueryClient(<PersonasTab {...defaultProps} canEdit />)
    expect(screen.getByRole('button', { name: /Import Persona/i })).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Copy from…' })).not.toBeInTheDocument()
  })

  it('offers no "Copy from…" to a viewer, even with the action', () => {
    renderWithQueryClient(<PersonasTab {...defaultProps} canEdit={false} onCopyPersonas={vi.fn()} />)
    expect(screen.queryByRole('button', { name: 'More ways to add personas' })).not.toBeInTheDocument()
  })

  it('renders empty state when no personas', () => {
    renderWithQueryClient(<PersonasTab {...defaultProps} />)
    expect(screen.getByText('No personas yet')).toBeInTheDocument()
    expect(screen.getByText('Generate personas from feedback')).toBeInTheDocument()
  })

  it('renders Generate Personas button', () => {
    renderWithQueryClient(<PersonasTab {...defaultProps} />)
    expect(screen.getByRole('button', { name: /Generate Personas/i })).toBeInTheDocument()
  })

  it('renders Import Persona button', () => {
    renderWithQueryClient(<PersonasTab {...defaultProps} />)
    expect(screen.getByRole('button', { name: /Import Persona/i })).toBeInTheDocument()
  })

  it('calls onGeneratePersonas when Generate button is clicked', async () => {
    const user = userEvent.setup()
    const onGeneratePersonas = vi.fn()
    renderWithQueryClient(<PersonasTab {...defaultProps} onGeneratePersonas={onGeneratePersonas} />)
    
    await user.click(screen.getByRole('button', { name: /Generate Personas/i }))
    expect(onGeneratePersonas).toHaveBeenCalledTimes(1)
  })

  it('calls onImportPersona when Import button is clicked', async () => {
    const user = userEvent.setup()
    const onImportPersona = vi.fn()
    renderWithQueryClient(<PersonasTab {...defaultProps} onImportPersona={onImportPersona} />)
    
    await user.click(screen.getByRole('button', { name: /Import Persona/i }))
    expect(onImportPersona).toHaveBeenCalledTimes(1)
  })

  it('renders persona list when personas exist', () => {
    renderWithQueryClient(<PersonasTab {...defaultProps} personas={[mockPersona]} />)
    expect(screen.getByText('TestUser')).toBeInTheDocument()
    expect(screen.getByText('Test tagline')).toBeInTheDocument()
  })

  it('wraps the persona name and clamps the tagline to two lines with a tooltip while it is cut', async () => {
    renderWithQueryClient(<PersonasTab {...defaultProps} personas={[mockPersona]} />)
    const name = screen.getByTestId('persona-list-name')
    expect(name).toHaveClass('break-words')
    const tagline = screen.getByText('Test tagline')
    expect(tagline).toHaveClass('line-clamp-2')
    // jsdom lays nothing out: two lines of room, three of text.
    Object.defineProperty(tagline, 'clientHeight', { configurable: true, value: 32 })
    Object.defineProperty(tagline, 'scrollHeight', { configurable: true, value: 48 })
    fireEvent.pointerOver(tagline, { pointerType: 'mouse' })
    expect(await screen.findByRole('tooltip', { hidden: true })).toHaveTextContent('Test tagline')
  })

  it('shows select message when no persona selected', () => {
    renderWithQueryClient(<PersonasTab {...defaultProps} personas={[mockPersona]} />)
    expect(screen.getByText('Select a persona to view details')).toBeInTheDocument()
  })

  it('calls onSelectPersona when persona is clicked', async () => {
    const user = userEvent.setup()
    const onSelectPersona = vi.fn()
    renderWithQueryClient(<PersonasTab {...defaultProps} personas={[mockPersona]} onSelectPersona={onSelectPersona} />)
    
    await user.click(screen.getByRole('button', { name: 'TestUser' }))
    expect(onSelectPersona).toHaveBeenCalledWith(mockPersona)
  })

  // 5.35: the card is named by the persona alone (the initial and the tagline repeated it), the tagline describes it.
  it('names each persona card by the persona and describes it by the tagline', () => {
    renderWithQueryClient(<PersonasTab {...defaultProps} personas={[mockPersona]} />)
    expect(screen.getByRole('button', { name: 'TestUser' })).toHaveAccessibleDescription('Test tagline')
  })

  it('highlights selected persona', () => {
    renderWithQueryClient(<PersonasTab {...defaultProps} personas={[mockPersona]} selectedPersona={mockPersona} />)
    expect(screen.getByRole('button', { name: 'TestUser' })).toHaveClass('bg-accent-subtle', 'border-accent/40')
  })

  it('calls onGeneratePersonas from empty state button', async () => {
    const user = userEvent.setup()
    const onGeneratePersonas = vi.fn()
    renderWithQueryClient(<PersonasTab {...defaultProps} onGeneratePersonas={onGeneratePersonas} />)
    
    // Click the Generate button in empty state
    const buttons = screen.getAllByRole('button', { name: /Generate/i })
    await user.click(required(buttons.at(-1), 'the empty-state Generate button')) // Last one is in empty state
    expect(onGeneratePersonas).toHaveBeenCalledExactlyOnceWith(expect.objectContaining({ type: 'click' }))
  })

  // A viewer (`project.access.can_edit === false`) sees the personas but is offered
  // none of the controls whose request the project gate would refuse with 403.
  describe('for a viewer (canEdit false)', () => {
    it('offers no Import / Generate controls, and no call to action in the empty state', () => {
      renderWithQueryClient(<PersonasTab {...defaultProps} canEdit={false} />)
      expect(screen.getByText('No personas yet')).toBeInTheDocument()
      expect(screen.queryByRole('button', { name: /Generate/i })).not.toBeInTheDocument()
      expect(screen.queryByRole('button', { name: /Import Persona/i })).not.toBeInTheDocument()
    })

    it('shows the selected persona without Edit, Delete or research-note controls', () => {
      renderWithQueryClient(<PersonasTab {...defaultProps} canEdit={false} personas={[mockPersona]} selectedPersona={mockPersona} />)
      expect(screen.getByRole('heading', { name: 'TestUser' })).toBeInTheDocument()
      const offered = [/Edit persona/i, /Delete persona/i, /^More actions for/i, /Add note/i]
        .filter((name) => screen.queryByRole('button', { name }) !== null)
      expect(offered).toStrictEqual([])
      expect(screen.queryByRole('textbox')).not.toBeInTheDocument()
    })

    it('still lists existing research notes, read-only', () => {
      const noted = { ...mockPersona, research_notes: ['Prefers email over phone'] }
      renderWithQueryClient(<PersonasTab {...defaultProps} canEdit={false} personas={[noted]} selectedPersona={noted} />)
      expect(screen.getByText('Prefers email over phone')).toBeInTheDocument()
      expect(screen.queryByRole('button', { name: /Remove note/i })).not.toBeInTheDocument()
    })
  })

  it('as an editor, keeps Edit, Delete (in the header\'s ⋯ menu, rule 10) and the research-note input on the selected persona', async () => {
    renderWithQueryClient(<PersonasTab {...defaultProps} personas={[mockPersona]} selectedPersona={mockPersona} />)
    expect(screen.getByRole('button', { name: /Add note/i })).toBeInTheDocument()
    await userEvent.setup().click(screen.getByRole('button', { name: 'More actions for TestUser' }))
    expect(screen.getAllByRole('menuitem').map((item) => item.textContent)).toStrictEqual(expect.arrayContaining(['Edit persona', 'Delete persona']))
  })
})
