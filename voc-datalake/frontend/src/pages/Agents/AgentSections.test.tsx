/**
 * @fileoverview An automation's Settings, Instructions, Models and Budget tabs: the feedback it watches (all, some
 * categories or subcategories, only some sources, at most 20 of them), its name, description, workflow (an engineering
 * agent's engineering flows only) and hand-off visibility, its instructions (an engineering agent's shorter), its
 * role models and its budget (an engineering agent's runs a day only), each written back to the draft.
 */
import { describe, it, expect, vi } from 'vitest'
import { fireEvent, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import type { ReactNode } from 'react'
import { renderWithQueryClient } from '@test/query-client'
import { scoutAgent } from '@test/agentFixtures'
import { BudgetSection, InstructionsSection, ModelsSection, SettingsSection } from './AgentSections'
import { draftOf } from './agentDraft'
import type { SectionProps } from './AgentSections'
import type { AgentDraft } from './agentDraft'

const world = vi.hoisted(() => ({
  sonnet55: 'global.anthropic.claude-sonnet-5-5',
  categories: [
    { id: 'c_checkout', name: 'checkout', subcategories: [{ id: 's_payment', name: 'payment' }] },
    { id: 'c_delivery', name: 'delivery', subcategories: [] },
  ],
  profiles: { data: [{ id: 'shop_reviews', label: 'Shop reviews', restricted: false }] },
  labels: {
    category: (id: string) => `Category ${id}`,
    subcategory: (id: string, parent: string) => `${parent} › ${id}`,
    source: (id: string) => `Source ${id}`,
  },
}))

vi.mock('../../api/client', () => ({
  api: {
    getModelSettings: () => Promise.resolve({
      available_models: [{ key: 'sonnet55', id: world.sonnet55, label: 'Claude Sonnet 5.5', description: '' }],
    }),
  },
  fetchApi: () => Promise.resolve({ items: [
    { workflow_id: 'wf_1', name: 'Flow', revision: 7, kind: 'agents' },
    { workflow_id: 'wf_eng', name: 'Bug hunt', revision: 1, kind: 'engineering' },
  ] }),
}))
vi.mock('../../hooks/useCategories', async (importOriginal) => ({
  ...await importOriginal<typeof import('../../hooks/useCategories')>(),
  useVisibleCategories: () => ({ categories: world.categories, isLoading: false }),
}))
vi.mock('../../hooks/useDimensions', async (importOriginal) => ({
  ...await importOriginal<typeof import('../../hooks/useDimensions')>(),
  useSourceProfiles: () => world.profiles,
}))
vi.mock('../../hooks/useDisplayLabels', async (importOriginal) => ({
  ...await importOriginal<typeof import('../../hooks/useDisplayLabels')>(),
  useDisplayLabels: () => world.labels,
}))

const SONNET55 = world.sonnet55

type Scope = AgentDraft['scope']

const SOME: Scope = { all: false, categories: [], subcategories: [] }

const draftWith = (fields: Partial<AgentDraft> = {}): AgentDraft => ({ ...draftOf(scoutAgent()), scope: SOME, ...fields })

function renderSection(Section: (props: Readonly<SectionProps>) => ReactNode, draft: AgentDraft,
  { readOnly = false, engineering = false } = {}) {
  const onChange = vi.fn<(next: AgentDraft) => void>()
  renderWithQueryClient(<Section draft={draft} readOnly={readOnly} onChange={onChange} engineering={engineering} />)
  return { sent: () => onChange.mock.lastCall?.[0] }
}

const clickBox = (name: string) => userEvent.setup().click(screen.getByRole('checkbox', { name }))

describe('SettingsSection — the feedback it watches', () => {
  it.each([
    ['ticks a category', SOME, 'Category checkout', { ...SOME, categories: ['checkout'] }],
    ['unticks a category', { ...SOME, categories: ['checkout'] }, 'Category checkout', SOME],
    ['ticks a subcategory', SOME, 'checkout › payment', { ...SOME, subcategories: [{ category: 'checkout', name: 'payment' }] }],
    ['unticks a subcategory', { ...SOME, subcategories: [{ category: 'checkout', name: 'payment' }] }, 'checkout › payment', SOME],
    ['keeps its sources through a category change', { ...SOME, sources: ['webscraper'] }, 'Category delivery',
      { ...SOME, categories: ['delivery'], sources: ['webscraper'] }],
    ['watches every category again', { ...SOME, categories: ['delivery'] }, 'All categories', { all: true, categories: [], subcategories: [] }],
  ])('%s', async (_what, scope, box, expected) => {
    const { sent } = renderSection(SettingsSection, draftWith({ scope }))
    await clickBox(box)
    expect(sent()?.scope).toStrictEqual(expected)
  })

  it("hides a ticked category's subcategories", () => {
    renderSection(SettingsSection, draftWith({ scope: { ...SOME, categories: ['checkout'] } }))
    expect(screen.queryByRole('checkbox', { name: 'checkout › payment' })).not.toBeInTheDocument()
  })

  it('lists no category while it watches them all', () => {
    renderSection(SettingsSection, draftWith({ scope: { all: true, categories: [], subcategories: [] } }))
    expect(screen.queryByRole('checkbox', { name: 'Category checkout' })).not.toBeInTheDocument()
  })

  it("offers the built-in sources, the scope's own and one already picked", () => {
    renderSection(SettingsSection, draftWith({ scope: { ...SOME, sources: ['legacy_feed'] } }))
    const sources = within(screen.getByRole('group', { name: 'Only these sources' }))
    expect(sources.getByRole('checkbox', { name: 'Source webscraper' })).not.toBeChecked()
    expect(sources.getByRole('checkbox', { name: 'Source shop_reviews' })).not.toBeChecked()
    expect(sources.getByRole('checkbox', { name: 'Source legacy_feed' })).toBeChecked()
  })

  it.each([
    ['picks a source', SOME, { ...SOME, sources: ['webscraper'] }],
    ['drops the last source, watching every source again', { ...SOME, sources: ['webscraper'] }, SOME],
  ])('%s', async (_what, scope, expected) => {
    const { sent } = renderSection(SettingsSection, draftWith({ scope }))
    await clickBox('Source webscraper')
    expect(sent()?.scope).toStrictEqual(expected)
  })

  it('offers no further source once 20 are picked', () => {
    const twenty = Array.from({ length: 20 }, (_x, i) => `feed_${i}`)
    renderSection(SettingsSection, draftWith({ scope: { ...SOME, sources: twenty } }))
    expect(screen.getByRole('checkbox', { name: 'Source webscraper' })).toBeDisabled()
    expect(screen.getByRole('checkbox', { name: 'Source feed_0' })).toBeEnabled()
  })
})

describe('SettingsSection — its fields', () => {
  it.each([
    ['Name', 'Checkout scout', { name: 'Checkout scout' }],
    ['Description', 'Watches the checkout', { description: 'Watches the checkout' }],
    ['Visibility of the projects it hands off', 'public', { output: { visibility: 'public' } }],
  ])('writes "%s" back to the draft', (label, value, patch) => {
    const draft = draftWith()
    const { sent } = renderSection(SettingsSection, draft)
    fireEvent.change(screen.getByLabelText(label), { target: { value } })
    expect(sent()).toStrictEqual({ ...draft, ...patch })
  })

  it("offers the built-in workflow and the agents' workflows, and picks one", async () => {
    const { sent } = renderSection(SettingsSection, draftWith({ workflow_id: null }))
    const picker = screen.getByLabelText('Workflow')
    await userEvent.setup().selectOptions(picker, await within(picker).findByRole('option', { name: 'Flow · r7' }))
    expect(within(picker).getByRole('option', { name: 'Reviews → Prototype (built-in)' })).toBeInTheDocument()
    expect(within(picker).queryByRole('option', { name: 'Bug hunt · r1' })).not.toBeInTheDocument()
    expect(sent()?.workflow_id).toBe('wf_1')
  })

  it('offers an engineering agent its engineering flows only, on the feedback of where it is set up (G268)', async () => {
    renderSection(SettingsSection, draftWith({ workflow_id: null }), { engineering: true })
    const picker = screen.getByLabelText('Workflow')
    expect(await within(picker).findByRole('option', { name: 'Bug hunt · r1' })).toBeInTheDocument()
    expect(within(picker).queryByRole('option', { name: 'Reviews → Prototype (built-in)' })).not.toBeInTheDocument()
    expect(screen.getByText('Runs only on the feedback of where it is set up.')).toBeInTheDocument()
  })
})

describe('InstructionsSection', () => {
  it.each([
    [false, /^Guidance the agent follows in every step \(up to 8,000 characters\)\.$/],
    [true, /^They start every run's goal \(up to 300 characters\)\./],
  ])('states the limit of the instructions (engineering: %s)', (engineering, hint) => {
    renderSection(InstructionsSection, draftWith(), { engineering })
    expect(screen.getByText(hint)).toBeInTheDocument()
  })

  it('writes the instructions back to the draft', () => {
    const { sent } = renderSection(InstructionsSection, draftWith())
    fireEvent.change(screen.getByLabelText('Instructions'), { target: { value: 'Be brief' } })
    expect(sent()?.instructions).toBe('Be brief')
  })

  it('reads the instructions as text when read-only', () => {
    renderSection(InstructionsSection, draftWith({ instructions: 'Quote the reviews you use' }), { readOnly: true })
    expect(screen.getByText('Quote the reviews you use')).toBeInTheDocument()
    expect(screen.queryByRole('textbox')).not.toBeInTheDocument()
  })
})

describe('ModelsSection', () => {
  it("sets a role's model", async () => {
    const { sent } = renderSection(ModelsSection, draftWith())
    const planner = screen.getByLabelText('Planner')
    await userEvent.setup().selectOptions(planner, await within(planner).findByRole('option', { name: 'Claude Sonnet 5.5' }))
    expect(sent()?.models.orchestrator).toBe(SONNET55)
  })

  it("sends a role back to the settings' default", () => {
    const draft = draftWith()
    const { sent } = renderSection(ModelsSection, { ...draft, models: { ...draft.models, worker: SONNET55 } })
    fireEvent.change(screen.getByLabelText('Writer'), { target: { value: '' } })
    expect(sent()?.models.worker).toBeNull()
  })
})

describe('BudgetSection', () => {
  it.each([
    ['Scheduled runs per day', '1', { max_scheduled_runs_per_day: 1 }],
    ['Model calls per run', '300', { max_model_calls_per_run: 300 }],
    ['Monthly model-call cap', '9000', { monthly_call_cap: 9000 }],
  ])('writes "%s" back to the budget', (label, value, patch) => {
    const draft = draftWith()
    const { sent } = renderSection(BudgetSection, draft)
    fireEvent.change(screen.getByLabelText(label), { target: { value } })
    expect(sent()?.budget).toStrictEqual({ ...draft.budget, ...patch })
  })

  it.each([
    ['lifts a monthly cap', 5000, null],
    ['brings back a monthly cap of 5,000 calls', null, 5000],
  ])('%s', async (_what, cap, next) => {
    const draft = draftWith()
    const { sent } = renderSection(BudgetSection, { ...draft, budget: { ...draft.budget, monthly_call_cap: cap } })
    await clickBox('No monthly cap')
    expect(sent()?.budget.monthly_call_cap).toBe(next)
  })

  it('offers no monthly cap field while the budget is uncapped', () => {
    const draft = draftWith()
    renderSection(BudgetSection, { ...draft, budget: { ...draft.budget, monthly_call_cap: null } })
    expect(screen.queryByLabelText('Monthly model-call cap')).not.toBeInTheDocument()
  })

  it("sets an engineering agent's runs a day, its only budget here", () => {
    const { sent } = renderSection(BudgetSection, draftWith(), { engineering: true })
    fireEvent.change(screen.getByLabelText('Scheduled runs per day'), { target: { value: '9' } })
    expect(sent()?.budget.max_scheduled_runs_per_day).toBe(5)
    expect(screen.getByText('At most 5 runs a day from its triggers. Run now is not counted.')).toBeInTheDocument()
    expect(screen.queryByLabelText('Model calls per run')).not.toBeInTheDocument()
  })
})

describe('SettingsSection — who decides at its gates (8.00.00)', () => {
  it("follows its workflow by default and may override it", async () => {
    const { sent } = renderSection(SettingsSection, draftWith())
    const picker = screen.getByLabelText('Who decides at a gate')
    expect(picker).toHaveValue('workflow')
    await userEvent.setup().selectOptions(picker, within(picker).getByRole('option', { name: 'A person' }))
    expect(sent()?.gate_decider).toBe('human')
  })

  it('goes back to its workflow\'s option', async () => {
    const { sent } = renderSection(SettingsSection, draftWith({ gate_decider: 'ai' }))
    const picker = screen.getByLabelText('Who decides at a gate')
    expect(picker).toHaveValue('ai')
    await userEvent.setup().selectOptions(picker, within(picker).getByRole('option', { name: 'As the workflow says' }))
    expect(sent()?.gate_decider).toBeNull()
  })

  it('an engineering agent has no such option', () => {
    renderSection(SettingsSection, draftWith(), { engineering: true })
    expect(screen.queryByLabelText('Who decides at a gate')).not.toBeInTheDocument()
  })
})
