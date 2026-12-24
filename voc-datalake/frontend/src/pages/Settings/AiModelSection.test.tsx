/**
 * @fileoverview Tests for the per-surface AI model picker (issue #96).
 *
 * REVERT MAP for the Automatic label (issue #275, upstream PR #402): Automatic is labelled by the API's
 * `default_id`, which carries the pin walked through the model check (settings_handler.py `_default_of`), so a pinned
 * deployment's answers below name the pin there — each assertion names the mutation it catches:
 *   - labelling from the pin the answer names (`model_id`, `deployment_default`) instead of `default_id` →
 *     'labels Automatic by what the API says the surface runs, not by the pin it names'.
 *   - labelling every surface from one model (so a null/absent pin erases the tuned per-surface defaults) →
 *     'shows each surface default inside its Automatic option' and 'ignores an empty-string pin'.
 *   - letting the pin drive the *selected* value, not just the Automatic label →
 *     'keeps an explicit per-surface selection selected under a global pin'.
 *   - dropping the id-string fallback → 'falls back to the pinned id'.
 */
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { screen, waitFor, within } from '@testing-library/react'
import userEvent, { type UserEvent } from '@testing-library/user-event'
import { renderWithQueryClient } from '../../test/query-client'
import AiModelSection from './AiModelSection'
import { modelApi } from './ai-model-section-fixtures'

const { getModelSettings: mockGetModelSettings, saveModelSettings: mockSaveModelSettings, testModel } = modelApi

vi.mock('../../api/client', () => import('./ai-model-section-fixtures').then((m) => m.modelClientModule()))

const SONNET55 = 'global.anthropic.claude-sonnet-5-5'
const SONNET5 = 'global.anthropic.claude-sonnet-5'
const SONNET46 = 'global.anthropic.claude-sonnet-4-6'
const OPUS5 = 'global.anthropic.claude-opus-5'
const HAIKU45 = 'global.anthropic.claude-haiku-4-5-20251001-v1:0'

const SURFACE_LABELS = ['AI Assistant', 'Document Generation', 'Prototype Builder', 'Feedback Enrichment', 'Utilities']

/** Text of the first (Automatic) option of the surface select labelled `label`. */
const automaticOptionOf = (label: string) =>
  within(screen.getByLabelText(label)).getAllByRole('option').at(0)?.textContent

/** The options of the group `name` in the select labelled `label`; every option of the select when it has no such
 *  group (so a missing group fails the expectation, not the query). */
const groupOptionsOf = (label: string, name: string) => {
  const select = screen.getByLabelText(label)
  return within(within(select).queryByRole('group', { name }) ?? select).queryAllByRole('option')
    .map((option) => option.textContent)
}

const modelSettingsFixture = {
  available_models: [
    { key: 'sonnet55', id: SONNET55, label: 'Claude Sonnet 5.5', description: 'Newest Sonnet' },
    { key: 'sonnet5', id: SONNET5, label: 'Claude Sonnet 5', description: 'Latest Sonnet' },
    { key: 'sonnet46', id: SONNET46, label: 'Claude Sonnet 4.6', description: 'Previous Sonnet' },
    { key: 'opus5', id: OPUS5, label: 'Claude Opus 5', description: 'Deepest reasoning' },
    { key: 'haiku45', id: HAIKU45, label: 'Claude Haiku 4.5', description: 'Fastest' },
  ],
  // As the API says it: with no pin, Automatic runs (`default_id`) the model tuned for the surface (`built_in_default`).
  surfaces: [
    { key: 'chat', default_id: SONNET55, built_in_default: SONNET55, selected: null },
    { key: 'documents', default_id: SONNET5, built_in_default: SONNET5, selected: null },
    { key: 'prototype', default_id: OPUS5, built_in_default: OPUS5, selected: null },
    { key: 'enrichment', default_id: HAIKU45, built_in_default: HAIKU45, selected: null },
    { key: 'utility', default_id: SONNET5, built_in_default: SONNET5, selected: null },
  ],
  web_search_models: [],
  custom_models: [],
  model_id: null,
}

/** The answer of a deployment pinned to `pin`: every surface's `default_id` is the pin, as the API says it. */
const pinnedTo = (pin: string, extra: Record<string, unknown> = {}) => ({
  ...modelSettingsFixture, ...extra, surfaces: modelSettingsFixture.surfaces.map((surface) => ({ ...surface, default_id: pin })),
})

/** Mount the section as an admin against a configured API. */
function renderAdminSection() {
  return renderWithQueryClient(<AiModelSection apiEndpoint="https://api.example.com" isAdmin />)
}

/** Mount as admin, wait for the surfaces to load, then pick `modelId` for the AI Assistant. */
async function renderAndPickAssistantModel(user: UserEvent, modelId: string) {
  renderAdminSection()
  await waitFor(() => expect(screen.getByLabelText('AI Assistant')).toBeInTheDocument())
  await user.selectOptions(screen.getByLabelText('AI Assistant'), modelId)
}

/** Press the row's Save, then confirm saving the (untested) model. */
async function saveAndConfirm(user: UserEvent) {
  await user.click(screen.getByRole('button', { name: 'Save' }))
  await user.click(await screen.findByRole('button', { name: 'Save anyway' }))
}

describe('AiModelSection', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    testModel.mockRejectedValue(new Error('not under test here'))
    mockGetModelSettings.mockResolvedValue(modelSettingsFixture)
    mockSaveModelSettings.mockResolvedValue({ success: true, surface: 'chat', model_id: HAIKU45 })
  })

  it('renders nothing without an API endpoint', () => {
    const { container } = renderWithQueryClient(<AiModelSection apiEndpoint="" isAdmin />)

    expect(container).toBeEmptyDOMElement()
    expect(mockGetModelSettings).not.toHaveBeenCalled()
  })

  it('renders nothing (and never fetches) for non-admins', () => {
    const { container } = renderWithQueryClient(<AiModelSection apiEndpoint="https://api.example.com" isAdmin={false} />)

    expect(container).toBeEmptyDOMElement()
    expect(mockGetModelSettings).not.toHaveBeenCalled()
  })

  it('renders one selector per surface, all on Automatic by default', async () => {
    renderAdminSection()

    await waitFor(() => expect(screen.getByLabelText('AI Assistant')).toBeInTheDocument())
    for (const label of SURFACE_LABELS) {
      const select = screen.getByLabelText(label)
      expect(select).toHaveValue('')
    }
  })

  it('lists the surface\'s tuned model under "Recommended" and the rest under "Other models"', async () => {
    renderAdminSection()

    await screen.findByLabelText('Prototype Builder')
    expect(groupOptionsOf('Prototype Builder', 'Recommended')).toStrictEqual(['Claude Opus 5'])
    expect(groupOptionsOf('Prototype Builder', 'Other models')).toStrictEqual(['Claude Sonnet 5.5', 'Claude Sonnet 5', 'Claude Sonnet 4.6', 'Claude Haiku 4.5'])
  })

  it('lists the model tuned for the surface under "Recommended" on a pinned deployment, not the pin', async () => {
    // As the API says it: every surface's `default_id` is the pin (what Automatic runs), its `built_in_default` the
    // model tuned for it (pinnedTo keeps the fixture's).
    mockGetModelSettings.mockResolvedValue(pinnedTo(SONNET46, { model_id: SONNET46 }))
    renderAdminSection()

    await screen.findByLabelText('Prototype Builder')
    expect([automaticOptionOf('Prototype Builder'), groupOptionsOf('Prototype Builder', 'Recommended')]).toStrictEqual([
      'Automatic — Claude Sonnet 4.6', ['Claude Opus 5']])
  })

  it('lists no "Recommended" group when the model tuned for the surface is not offered (the check fails it)', async () => {
    // The API: the tuned Opus 5 fails the check, so it is not offered and Automatic falls to Sonnet 5 (`default_id`).
    mockGetModelSettings.mockResolvedValue({
      ...modelSettingsFixture,
      available_models: modelSettingsFixture.available_models.filter((model) => model.id !== OPUS5),
      surfaces: modelSettingsFixture.surfaces.map((s) => (s.key === 'prototype' ? { ...s, default_id: SONNET5 } : s)),
    })
    renderAdminSection()

    const select = await screen.findByLabelText('Prototype Builder')
    expect([automaticOptionOf('Prototype Builder'), within(select).queryAllByRole('group').length]).toStrictEqual([
      'Automatic — Claude Sonnet 5', 0])
  })

  it('lists no "Recommended" group when the answer names no built-in default (an older API)', async () => {
    mockGetModelSettings.mockResolvedValue({
      ...modelSettingsFixture,
      model_id: SONNET46,
      surfaces: modelSettingsFixture.surfaces.map((s) =>
        Object.fromEntries(Object.entries({ ...s, default_id: SONNET46 }).filter(([key]) => key !== 'built_in_default'))),
    })
    renderAdminSection()

    const select = await screen.findByLabelText('Prototype Builder')
    expect(within(select).queryAllByRole('group')).toHaveLength(0)
  })

  it('shows each surface default inside its Automatic option', async () => {
    renderAdminSection()

    await waitFor(() => expect(screen.getByLabelText('Prototype Builder')).toBeInTheDocument())
    expect({
      prototype: automaticOptionOf('Prototype Builder'),
      assistant: automaticOptionOf('AI Assistant'),
      enrichment: automaticOptionOf('Feedback Enrichment'),
    }).toStrictEqual({
      prototype: 'Automatic — Claude Opus 5',
      assistant: 'Automatic — Claude Sonnet 5.5',
      enrichment: 'Automatic — Claude Haiku 4.5',
    })
    expect(screen.getByText('Floating page-aware assistant and the full-screen chat page')).toBeInTheDocument()
  })

  it('keeps each surface default in its Automatic option when the pin field is absent', async () => {
    // Positive control for the null case above: `model_id` missing from the
    // payload (not merely null) must not be read as a pin either.
    const withoutPinField = Object.fromEntries(
      Object.entries(modelSettingsFixture).filter(([key]) => key !== 'model_id'),
    )
    mockGetModelSettings.mockResolvedValue(withoutPinField)
    renderAdminSection()

    await waitFor(() => expect(screen.getByLabelText('Prototype Builder')).toBeInTheDocument())
    expect(automaticOptionOf('Prototype Builder')).toBe('Automatic — Claude Opus 5')
    expect(automaticOptionOf('AI Assistant')).toBe('Automatic — Claude Sonnet 5.5')
  })

  it('names the deployment-wide pin in every Automatic option', async () => {
    // The resolver ranks settings.model_id above SURFACE_DEFAULTS, so a pinned
    // deployment runs Sonnet 4.6 everywhere — the label has to say so (#275).
    mockGetModelSettings.mockResolvedValue(pinnedTo(SONNET46, { model_id: SONNET46 }))
    renderAdminSection()

    await waitFor(() => expect(screen.getByLabelText('AI Assistant')).toBeInTheDocument())
    for (const label of SURFACE_LABELS) {
      expect(automaticOptionOf(label)).toBe('Automatic — Claude Sonnet 4.6')
      expect(screen.getByLabelText(label)).toHaveValue('')
    }
    // No surface keeps advertising its built-in default under a pin.
    expect(screen.queryByText('Automatic — Claude Opus 5')).not.toBeInTheDocument()
  })

  it('names the deployment default in every Automatic option when nobody picked a global model', async () => {
    // A deployment pinned at deploy since the split: the pin is SETTINGS#model_default, below the global pick.
    mockGetModelSettings.mockResolvedValue(pinnedTo(SONNET46, { model_id: null, deployment_default: SONNET46 }))
    renderAdminSection()

    await screen.findByLabelText('AI Assistant')
    expect(new Set(SURFACE_LABELS.map(automaticOptionOf))).toStrictEqual(new Set(['Automatic — Claude Sonnet 4.6']))
  })

  it('keeps the product extract on its own default under a pin (7.104.00)', async () => {
    // shared/model_config.py: neither the global pick nor the deployment's default replaces the product extract's
    // default, and the API says so (`own_default`); the other surfaces still run the pin.
    const pinned = pinnedTo(SONNET46, { model_id: SONNET46, deployment_default: HAIKU45 })
    mockGetModelSettings.mockResolvedValue({
      ...pinned,
      surfaces: [...pinned.surfaces, { key: 'product_extract', default_id: SONNET55, selected: null, own_default: true }],
    })
    renderAdminSection()

    await screen.findByLabelText('Product description extract')
    expect(automaticOptionOf('Product description extract')).toBe('Automatic — Claude Sonnet 5.5')
    expect(automaticOptionOf('Document Generation')).toBe('Automatic — Claude Sonnet 4.6')
  })

  it('labels Automatic by what the API says the surface runs, not by the pin it names', async () => {
    // The API ranks the pins (the global pick above the deployment default) and walks them through the model check:
    // its `default_id` is what the calls run, which here is not the pin (the pin does not pass).
    mockGetModelSettings.mockResolvedValue({ ...modelSettingsFixture, model_id: OPUS5, deployment_default: SONNET46 })
    renderAdminSection()

    await waitFor(() => expect(screen.getByLabelText('AI Assistant')).toBeInTheDocument())
    expect(automaticOptionOf('AI Assistant')).toBe('Automatic — Claude Sonnet 5.5')
  })

  it('keeps an explicit per-surface selection selected under a global pin', async () => {
    // The pin only re-labels Automatic; a stored per-surface choice still wins
    // in the resolver and must stay the selected option.
    const pinned = pinnedTo(SONNET46, { model_id: SONNET46 })
    mockGetModelSettings.mockResolvedValue({
      ...pinned,
      surfaces: pinned.surfaces.map((s) =>
        s.key === 'chat' ? { ...s, selected: OPUS5 } : s,
      ),
    })
    renderAdminSection()

    await waitFor(() => expect(screen.getByLabelText('AI Assistant')).toHaveValue(OPUS5))
    expect(automaticOptionOf('AI Assistant')).toBe('Automatic — Claude Sonnet 4.6')
  })

  it('falls back to the pinned id when no friendly label is available', async () => {
    mockGetModelSettings.mockResolvedValue(pinnedTo('global.anthropic.claude-unknown-9', { model_id: 'global.anthropic.claude-unknown-9' }))
    renderAdminSection()

    await waitFor(() => expect(screen.getByLabelText('AI Assistant')).toBeInTheDocument())
    expect(automaticOptionOf('AI Assistant')).toBe('Automatic — global.anthropic.claude-unknown-9')
  })

  it('ignores an empty-string pin and keeps the surface default', async () => {
    // '' is not an allowlisted id; treating it as a pin would label Automatic
    // with the empty string and lose the default entirely.
    mockGetModelSettings.mockResolvedValue({ ...modelSettingsFixture, model_id: '' })
    renderAdminSection()

    await waitFor(() => expect(screen.getByLabelText('Prototype Builder')).toBeInTheDocument())
    expect(automaticOptionOf('Prototype Builder')).toBe('Automatic — Claude Opus 5')
  })

  it('saves a per-surface selection after confirming the untested model, then shows Saved', async () => {
    const user = userEvent.setup()
    await renderAndPickAssistantModel(user, HAIKU45)
    await saveAndConfirm(user)

    expect(mockSaveModelSettings).toHaveBeenCalledWith('chat', HAIKU45)
    await waitFor(() => expect(screen.getByText('Saved')).toBeInTheDocument())
  })

  it('clears a selection back to Automatic (null)', async () => {
    mockGetModelSettings.mockResolvedValue({
      ...modelSettingsFixture,
      surfaces: modelSettingsFixture.surfaces.map((s) =>
        s.key === 'chat' ? { ...s, selected: HAIKU45 } : s,
      ),
    })
    mockSaveModelSettings.mockResolvedValue({ success: true, surface: 'chat', model_id: null })
    const user = userEvent.setup()
    renderAdminSection()

    await waitFor(() => expect(screen.getByLabelText('AI Assistant')).toHaveValue(HAIKU45))
    await user.selectOptions(screen.getByLabelText('AI Assistant'), '')
    await saveAndConfirm(user)

    expect(mockSaveModelSettings).toHaveBeenCalledWith('chat', null)
  })

  it('shows an error state instead of an infinite spinner when the load fails', async () => {
    mockGetModelSettings.mockRejectedValue(new Error('boom'))
    renderAdminSection()

    await waitFor(() =>
      expect(screen.getByText('Could not load model settings.')).toBeInTheDocument(),
    )
    expect(screen.queryByText('Loading models...')).not.toBeInTheDocument()
  })

  it('shows a save error message when the mutation fails', async () => {
    mockSaveModelSettings.mockRejectedValue(new Error('403'))
    const user = userEvent.setup()
    await renderAndPickAssistantModel(user, HAIKU45)
    await saveAndConfirm(user)

    await waitFor(() =>
      expect(screen.getByText('Failed to save model selection. Try again.')).toBeInTheDocument(),
    )
  })
})
