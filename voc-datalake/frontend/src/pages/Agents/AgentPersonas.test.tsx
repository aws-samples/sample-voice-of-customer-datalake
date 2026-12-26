/**
 * @fileoverview The Personas tab of an automation: the fixed personas it consults (by project name, or the project's
 * id once the project is gone), whether it may generate new ones, adding a persona of a project (one already fixed is
 * not offered again), removing one, the cap of six, and the read-only view.
 */
import { describe, it, expect, vi } from 'vitest'
import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { renderWithQueryClient } from '@test/query-client'
import { scoutAgent } from '@test/agentFixtures'
import { at } from '@test/defined'
import { PersonasSection } from './AgentPersonas'
import { draftOf } from './agentDraft'
import type { AgentDraft } from './agentDraft'

const library = vi.hoisted(() => ({
  projects: [{ project_id: 'p_checkout', name: 'Checkout revamp' }, { project_id: 'p_delivery', name: 'Delivery promise' }],
  personas: [{ persona_id: 'pe_parent', name: 'Busy parent' }, { persona_id: 'pe_hunter', name: 'Bargain hunter' }],
}))

vi.mock('../../api/projectsApi', () => ({
  projectsApi: {
    getProjects: () => Promise.resolve({ projects: library.projects }),
    getProject: (id: string) => Promise.resolve({ project: { project_id: id }, personas: library.personas }),
  },
}))

type FixedPersona = AgentDraft['personas']['fixed'][number]

const PARENT: FixedPersona = { project_id: 'p_checkout', persona_id: 'pe_parent' }

function renderPersonas(fixed: FixedPersona[] = [], { readOnly = false, allowGenerate = true } = {}) {
  const onChange = vi.fn<(draft: AgentDraft) => void>()
  const draft: AgentDraft = { ...draftOf(scoutAgent()), personas: { fixed, allow_generate: allowGenerate } }
  renderWithQueryClient(<PersonasSection draft={draft} readOnly={readOnly} onChange={onChange} />)
  return { personasSent: () => onChange.mock.lastCall?.[0].personas }
}

const fixedList = () => within(screen.getByRole('list'))

describe('PersonasSection', () => {
  it('says the agent has no fixed personas yet, out of six', () => {
    renderPersonas()
    expect(screen.getByText('No fixed personas — the agent picks them from the project.')).toBeInTheDocument()
    expect(screen.getByText('Fixed personas (0 of 6)')).toBeInTheDocument()
  })

  it("lists each fixed persona under its project's name, or the project's id once it is gone", async () => {
    renderPersonas([PARENT, { project_id: 'p_gone', persona_id: 'pe_old' }])
    expect(await fixedList().findByText('Checkout revamp')).toBeInTheDocument()
    expect(fixedList().getByText('p_gone')).toBeInTheDocument()
    expect(fixedList().getByText('pe_old')).toBeInTheDocument()
    expect(screen.getByText('Fixed personas (2 of 6)')).toBeInTheDocument()
  })

  it('turns off generating new personas', async () => {
    const { personasSent } = renderPersonas()
    await userEvent.setup().click(screen.getByRole('checkbox', { name: 'Allow the agent to generate new personas when none fit' }))
    expect(personasSent()).toStrictEqual({ fixed: [], allow_generate: false })
  })

  it('removes the fixed persona whose Remove was pressed', async () => {
    const hunter = { ...PARENT, persona_id: 'pe_hunter' }
    const { personasSent } = renderPersonas([PARENT, hunter])
    await userEvent.setup().click(at(screen.getAllByRole('button', { name: 'Remove persona' }), 0))
    expect(personasSent()).toStrictEqual({ fixed: [hunter], allow_generate: true })
  })

  it('waits for a project and a persona before it can add one', () => {
    renderPersonas()
    expect(screen.getByLabelText('Persona')).toBeDisabled()
    expect(screen.getByRole('button', { name: 'Add persona' })).toBeDisabled()
  })

  it('adds a persona of the chosen project, never offering one it already consults', async () => {
    const user = userEvent.setup()
    const { personasSent } = renderPersonas([PARENT])
    await user.selectOptions(screen.getByLabelText('Project'), await screen.findByRole('option', { name: 'Checkout revamp' }))
    await user.selectOptions(screen.getByLabelText('Persona'), await screen.findByRole('option', { name: 'Bargain hunter' }))
    expect(screen.queryByRole('option', { name: 'Busy parent' })).not.toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: 'Add persona' }))
    expect(personasSent()).toStrictEqual({ fixed: [PARENT, { project_id: 'p_checkout', persona_id: 'pe_hunter' }], allow_generate: true })
  })

  it('offers no picker once six personas are fixed', () => {
    renderPersonas(Array.from({ length: 6 }, (_x, i) => ({ project_id: 'p_checkout', persona_id: `pe_${i}` })))
    expect(screen.queryByLabelText('Project')).not.toBeInTheDocument()
  })

  it('shows the fixed personas with no remove, no picker and the switch disabled when read-only', () => {
    renderPersonas([PARENT], { readOnly: true, allowGenerate: false })
    expect(screen.queryAllByRole('button')).toStrictEqual([])
    expect(screen.queryByLabelText('Project')).not.toBeInTheDocument()
    expect(screen.getByRole('checkbox')).toBeDisabled()
  })
})
