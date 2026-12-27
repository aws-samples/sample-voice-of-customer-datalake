/**
 * @fileoverview The Run now confirmation names the workflow by its name: a
 * placeholder while the workflow loads, the id only when it cannot be read;
 * and (7.58.00) an engineering agent's run takes one model for every role, or
 * each role's own, with "Other model…" typed and checked before it starts.
 */
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { renderWithQueryClient } from '@test/query-client'
import { resetFetchApi, routeFetchApi } from '@test/fetchApiRoutes'
import { workflowView } from '@test/workflowFixtures'
import { FABLE_CASES, expectFableShown, fableListing, fableRetentionNote, launchableRoleCard } from '@test/registryCardFixtures'
import { normalizeAgent } from '../../api/agentsApi'
import { ApiError } from '../../lib/errors'

vi.mock('../../api/client', () => import('@test/fetchApiRoutes').then((m) => m.fetchApiClientModule()))

const { RunNowConfirm } = await import('./RunNowConfirm')

/** Through the real boundary normaliser: every omitted field takes its lenient default. */
const AGENT = normalizeAgent({ agent_id: 'ag_1', name: 'Scout', workflow_id: 'wf_1' })

const FLOW = workflowView(1, { schema: 'voc-workflow/1', name: 'Flow', nodes: [], edges: [], loops: [] })

function renderConfirm(): void {
  if (AGENT === null) throw new Error('fixture agent did not normalise')
  renderWithQueryClient(<RunNowConfirm agent={AGENT} starting={false} onConfirm={vi.fn()} onCancel={vi.fn()} />)
}

describe('RunNowConfirm', () => {
  beforeEach(() => { resetFetchApi() })

  it('names the workflow once it loads, never its id', async () => {
    routeFetchApi({ 'GET /workflows/wf_1': () => FLOW })
    renderConfirm()
    expect(screen.getByText('…')).toBeInTheDocument()
    expect(await screen.findByText('Flow')).toBeInTheDocument()
    expect(screen.queryByText('wf_1')).not.toBeInTheDocument()
  })

  it('falls back to the id when the workflow cannot be read', async () => {
    routeFetchApi({}, { missStatus: 500 })
    renderConfirm()
    expect(await screen.findByText('wf_1')).toBeInTheDocument()
  })
})

describe('RunNowConfirm: the model for this run (7.58.00)', () => {
  const ENGINEERING = normalizeAgent({ agent_id: 'ag_2', name: 'Bug fixer', workflow_id: 'wf_1',
    engineering: { connection: 'storefront', language: 'python', feedback_type: 'bug' } })

  function renderEngineering(onConfirm = vi.fn()) {
    if (ENGINEERING === null) throw new Error('fixture agent did not normalise')
    renderWithQueryClient(<RunNowConfirm agent={ENGINEERING} starting={false} onConfirm={onConfirm} onCancel={vi.fn()} />)
    return onConfirm
  }

  beforeEach(() => {
    resetFetchApi()
    routeFetchApi({ 'GET /workflows/wf_1': () => FLOW })
  })

  it('offers each role\'s own model first, then Auto (Kiro only), the three 5.5 models, Fable, the GPT 5.6 three and Other model…', () => {
    renderEngineering()
    const select = screen.getByLabelText('Model for this run')
    expect(select).toHaveValue('')
    expect([...select.querySelectorAll('option')].map((option) => option.textContent)).toStrictEqual([
      "Each role's own model", 'Auto (Kiro only)', 'Opus 5.5 (Kiro and native)', 'Sonnet 5.5 (Kiro and native)',
      'Haiku 5.5 (Kiro and native)', 'Fable 5.2', 'GPT 5.6 Sol (Kiro only)', 'GPT 5.6 Terra (Kiro only)',
      'GPT 5.6 Luna (Kiro only)', 'Other model…'])
    expect(screen.queryByLabelText('Model ID')).not.toBeInTheDocument()
  })

  const card = launchableRoleCard
  const FABLE = 'global.anthropic.claude-fable-5-2'
  const options = async () => {
    const select = screen.getByLabelText('Model for this run')
    // (the offer is read once the dialog opens: the options settle on it)
    await screen.findByText('Opus 5.5 (Kiro and native)')
    return [...select.querySelectorAll('option')].map((option) => option.textContent)
  }

  it('offers Fable but no GPT 5.6 where every role runs natively and Fable is enabled (7.607.00)', async () => {
    routeFetchApi({ 'GET /workflows/wf_1': () => FLOW, 'GET /agents/engineering/registry': () => (
      { cards: [card('fixer', 'native'), card('hunter', 'native')], bedrock_enabled: [FABLE] }) })
    renderEngineering()
    // (before the offer is read the field is for any harness, which lists the GPT choices: wait for them to go)
    await vi.waitFor(async () => {
      expect((await options()).filter((text) => text.includes('GPT 5.6') || text.startsWith('Auto'))).toStrictEqual([])
    })
    expect(await options()).toContain('Fable 5.2')
  })

  it.each(FABLE_CASES)('shows Fable as the listing says ($listing): greyed with the note only while held (7.616.00)',
    async (want) => {
      routeFetchApi({ 'GET /workflows/wf_1': () => FLOW,
        'GET /agents/engineering/registry': () => fableListing(want.state, want.kiro) })
      renderEngineering()
      await expectFableShown(screen.getByLabelText('Model for this run'), document.body, want)
    })

  it('offers neither Fable nor GPT 5.6 where the roles run on both harnesses and the Kiro key lists no Fable (7.607.00, 8.00.00)', async () => {
    routeFetchApi({ 'GET /workflows/wf_1': () => FLOW, 'GET /agents/engineering/registry': () => (
      { cards: [card('fixer', 'native'), card('builder', 'kiro')], bedrock_enabled: [FABLE] }) })
    renderEngineering()
    await vi.waitFor(async () => { expect(await options()).not.toContain('Fable 5.2') })
    expect((await options()).filter((text) => text.includes('GPT 5.6'))).toStrictEqual([])
    expect(await options()).toContain('Auto (Kiro only)')
  })

  it('offers Fable where the roles run on both harnesses once it is enabled and the Kiro key lists one (8.00.00)', async () => {
    const kiro = { defaults: { main: 'claude-sonnet-5.5', backup: 'claude-opus-5.5' }, main: 'claude-sonnet-5.5', backup: null,
      not_listed: ['claude-opus-5.5'], on_kiro: true, listed_at: '2026-12-26T05:00:00+00:00', key_set: true, fable: 'claude-fable-5.2' }
    routeFetchApi({ 'GET /workflows/wf_1': () => FLOW, 'GET /agents/engineering/registry': () => (
      { cards: [card('fixer', 'native'), { ...card('builder', 'kiro'), kiro }], bedrock_enabled: [FABLE] }) })
    renderEngineering()
    await vi.waitFor(async () => { expect((await options()).filter((text) => text.includes('GPT 5.6'))).toStrictEqual([]) })
    await userEvent.setup().selectOptions(screen.getByLabelText('Model for this run'), 'fable')
    expect(screen.getByText(/and on Kiro as the Fable model the Kiro key lists\. A Fable call through Kiro runs under Kiro's terms/))
      .toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Start run' })).toBeEnabled()
  })

  /** The dialog open with `pick` chosen before the Registry listing arrives, then `listing` answered. */
  async function pickedBeforeTheListing(pick: string, listing: unknown) {
    const held: { answer?: (value: unknown) => void } = {}
    const later = new Promise((resolve) => { held.answer = resolve })
    routeFetchApi({ 'GET /workflows/wf_1': () => FLOW, 'GET /agents/engineering/registry': () => later })
    const onConfirm = renderEngineering()
    await userEvent.setup().selectOptions(screen.getByLabelText('Model for this run'), pick)
    held.answer?.(listing)
    return onConfirm
  }

  it('refuses a GPT 5.6 pick made before the listing said every role runs natively, and starts nothing (7.607.00)', async () => {
    const onConfirm = await pickedBeforeTheListing('sol', { cards: [card('fixer', 'native')], bedrock_enabled: [] })
    expect(await screen.findByRole('alert')).toHaveTextContent(
      "GPT 5.6 Sol (Kiro only) doesn't run on this run's roles here: choose another model.")
    expect(screen.getByRole('button', { name: 'Start run' })).toBeDisabled()
    expect(onConfirm).not.toHaveBeenCalled()
  })

  it('says only the held note, as the alert, for a Fable pick made before the listing said it is held, and starts nothing (7.616.00)', async () => {
    const onConfirm = await pickedBeforeTheListing('fable', fableListing('held'))
    expect(await screen.findByRole('alert')).toHaveTextContent(fableRetentionNote('inherit'))
    expect(screen.queryByText(/doesn't run on this run's roles here/)).toBeNull()
    // (the pick kept, shown greyed: never a normal option while it is held; Start held, a click starting nothing)
    const select = screen.getByLabelText('Model for this run')
    const fable = within(select).getByRole('option', { name: 'Fable 5.2' })
    const start = screen.getByRole('button', { name: 'Start run' })
    await userEvent.setup({ pointerEventsCheck: 0 }).click(start)
    expect({
      selected: within(select).getByRole('option', { selected: true }) === fable,
      fableDisabled: fable.hasAttribute('disabled'),
      startDisabled: start.hasAttribute('disabled'),
      confirmed: onConfirm.mock.calls.length,
    }).toStrictEqual({ selected: true, fableDisabled: true, startDisabled: true, confirmed: 0 })
  })

  it('lets a held Fable pick go for another model: the alert goes and Start comes back (7.616.00)', async () => {
    await pickedBeforeTheListing('fable', fableListing('held'))
    await screen.findByRole('alert')
    await userEvent.setup().selectOptions(screen.getByLabelText('Model for this run'), 'opus')
    expect(screen.queryByRole('alert')).toBeNull()
    expect(screen.getByRole('button', { name: 'Start run' })).toBeEnabled()
  })

  it('takes a Fable pick as any other once Fable is enabled: open, no alert, Start enabled (7.616.00)', async () => {
    await pickedBeforeTheListing('fable', fableListing('enabled'))
    const select = screen.getByLabelText('Model for this run')
    // (once the listing is read: the GPT 5.6 choices go, every role being native)
    await vi.waitFor(() => { expect(within(select).queryByRole('option', { name: 'GPT 5.6 Sol (Kiro only)' })).toBeNull() })
    expect(within(select).getByRole('option', { name: 'Fable 5.2' })).toBeEnabled()
    expect(screen.queryByRole('alert')).toBeNull()
    expect(screen.getByRole('button', { name: 'Start run' })).toBeEnabled()
  })

  it('still says a pick the harness does not take is not offered while Fable is held (7.616.00)', async () => {
    await pickedBeforeTheListing('sol', fableListing('held'))
    expect(await screen.findByRole('alert')).toHaveTextContent(
      "GPT 5.6 Sol (Kiro only) doesn't run on this run's roles here: choose another model.")
  })

  it('holds a Fable pick where a role runs on Kiro and the Kiro key lists no Fable, saying how to fix it (8.00.00)', async () => {
    const onConfirm = await pickedBeforeTheListing('fable', { cards: [card('builder', 'kiro')], bedrock_enabled: [] })
    expect(await screen.findByText(/this key's list names none yet: refresh the models on the Kiro CLI card/)).toBeInTheDocument()
    expect(screen.queryByText(/doesn't run on this run's roles here/)).toBeNull()
    expect(screen.getByRole('button', { name: 'Start run' })).toBeDisabled()
    expect(onConfirm).not.toHaveBeenCalled()
  })

  it('says a Fable pick is not offered where Fable is refused for another reason than the retention (7.616.00)', async () => {
    await pickedBeforeTheListing('fable', { cards: [card('fixer', 'native')], bedrock_enabled: [] })
    expect(await screen.findByRole('alert')).toHaveTextContent(
      "Fable 5.2 doesn't run on this run's roles here: choose another model.")
  })

  it('offers every choice, as before, where the Registry does not answer (7.607.00)', async () => {
    const refused = vi.fn()
    routeFetchApi({ 'GET /workflows/wf_1': () => FLOW, 'GET /agents/engineering/registry': () => {
      refused()
      throw new ApiError(403, 'forbidden')
    } })
    renderEngineering()
    // (once the Registry has answered 403, not on the first render's any)
    await vi.waitFor(() => { expect(refused).toHaveBeenCalledWith() })
    await new Promise((resolve) => { setTimeout(resolve, 50) })   // (the refused read settled)
    expect(await options()).toContain('Fable 5.2')
    expect(await options()).toContain('GPT 5.6 Sol (Kiro only)')
  })

  it('makes Other model… a list of the enabled models where every role runs natively, never an id typed (7.607.00)', async () => {
    const user = userEvent.setup()
    routeFetchApi({ 'GET /workflows/wf_1': () => FLOW, 'GET /agents/engineering/registry': () => (
      { cards: [card('fixer', 'native')], bedrock_enabled: [FABLE, 'global.anthropic.claude-opus-5'] }) })
    renderEngineering()
    await vi.waitFor(async () => { expect((await options()).filter((text) => text.includes('GPT 5.6'))).toStrictEqual([]) })
    await user.selectOptions(screen.getByLabelText('Model for this run'), 'other')
    expect(screen.queryByLabelText('Model ID')).not.toBeInTheDocument()
    expect([...screen.getByLabelText('Enabled model').querySelectorAll('option')].map((option) => option.textContent))
      .toStrictEqual(['Choose a model…', 'global.anthropic.claude-opus-5'])
  })

  it('makes Other model… the enabled-models list where the roles run on both harnesses too (7.607.00)', async () => {
    const user = userEvent.setup()
    routeFetchApi({ 'GET /workflows/wf_1': () => FLOW, 'GET /agents/engineering/registry': () => (
      { cards: [card('fixer', 'native'), card('builder', 'kiro')], bedrock_enabled: ['global.anthropic.claude-opus-5'] }) })
    renderEngineering()
    await vi.waitFor(async () => { expect(await options()).not.toContain('Fable 5.2') })
    await user.selectOptions(screen.getByLabelText('Model for this run'), 'other')
    expect(screen.queryByLabelText('Model ID')).not.toBeInTheDocument()
    expect(screen.getByLabelText('Enabled model')).toBeInTheDocument()
  })

  it('sends nothing of the model for each role\'s own, and the named model chosen', async () => {
    const user = userEvent.setup()
    const onConfirm = renderEngineering()
    await user.click(screen.getByRole('button', { name: 'Start run' }))
    expect(onConfirm).toHaveBeenLastCalledWith(undefined)
    await user.selectOptions(screen.getByLabelText('Model for this run'), 'opus')
    expect(screen.getByText(/claude-opus-5\.5 on Kiro, global\.anthropic\.claude-opus-5-5 on the native harness/)).toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: 'Start run' }))
    expect(onConfirm).toHaveBeenLastCalledWith({ model: 'opus' })
  })

  it('sends Auto with the issue, saying Kiro chooses per task', async () => {
    const user = userEvent.setup()
    const onConfirm = renderEngineering()
    await user.type(screen.getByLabelText('Issue number (optional)'), '7')
    await user.selectOptions(screen.getByLabelText('Model for this run'), 'auto')
    expect(screen.getByText(/Kiro chooses the model per task/)).toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: 'Start run' }))
    expect(onConfirm).toHaveBeenLastCalledWith({ issue: 7, model: 'auto' })
  })

  it('holds the start while Other model… has no id, or one off its shape', async () => {
    const user = userEvent.setup()
    renderEngineering()
    await user.selectOptions(screen.getByLabelText('Model for this run'), 'other')
    expect(screen.getByText('Type a model ID.')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Start run' })).toBeDisabled()
    await user.type(screen.getByLabelText('Model ID'), 'https://example.com/model')
    expect(screen.getByLabelText('Model ID')).toHaveAttribute('aria-invalid', 'true')
    expect(screen.getByRole('button', { name: 'Start run' })).toBeDisabled()
  })

  it('sends a typed id trimmed, and hides the field once another model is picked', async () => {
    const user = userEvent.setup()
    const onConfirm = renderEngineering()
    await user.selectOptions(screen.getByLabelText('Model for this run'), 'other')
    await user.type(screen.getByLabelText('Model ID'), ' claude-sonnet-5.5 ')
    expect(screen.getByText(/for roles on Kiro, a Kiro model ID/i)).toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: 'Start run' }))
    expect(onConfirm).toHaveBeenLastCalledWith({ model: 'claude-sonnet-5.5' })
    await user.selectOptions(screen.getByLabelText('Model for this run'), '')
    expect(screen.queryByLabelText('Model ID')).not.toBeInTheDocument()
  })

  it('asks no model of an agent that is not an engineering one', () => {
    renderConfirm()
    expect(screen.queryByLabelText('Model for this run')).not.toBeInTheDocument()
  })
})
