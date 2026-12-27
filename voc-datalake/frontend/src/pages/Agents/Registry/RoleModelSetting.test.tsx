/**
 * @fileoverview Registry → a role's card → Model (7.58.00): the select with each option's harness (no Auto on the
 * native harness), what the choice runs on the harness this deployment runs the role on (on Kiro with no choice, its
 * card's model by Kiro's name), "Other model…" shown only when picked (on Kiro a model id typed and checked for its
 * shape; on the native harness a select of the other models this deployment enables), Save's body and the server's
 * refusal in its words, who changed it last; and a made card's role choice, read only.
 */
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { cleanup, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { renderWithQueryClient } from '@test/query-client'
import { resetFetchApi, routeFetchApi, sentFetchApiBody } from '@test/fetchApiRoutes'
import { ApiError } from '../../../lib/errors'
import { parseCardDetail } from '../../../api/engineeringRegistryApi'
import { fableRetentionNote } from '@test/registryCardFixtures'

vi.mock('../../../api/client', () => import('@test/fetchApiRoutes').then((m) => m.fetchApiClientModule()))

const { RoleModelSetting } = await import('./RoleModelSetting')

const ENABLED = ['global.anthropic.claude-haiku-5-5', 'global.anthropic.claude-opus-5-5', 'global.anthropic.claude-sonnet-5-5']
/** Another model this deployment grants and prices (with -c engineeringModelPrices). */
const OPUS_5 = 'global.anthropic.claude-opus-5'
const FABLE = 'global.anthropic.claude-fable-5-2'
const OPUS_55 = 'global.anthropic.claude-opus-5-5'
const BUILDER = {
  kind: 'role', id: 'builder', base_role: 'builder', title: 'builder', purpose: 'Builds a feature.', launchable: true,
  template: { version: 3, label: 'builder@template-3', digest: 'sha256:b' },
  skill: { source: 'template', label: 'builder@template-3', connection: null, version: null, provenance: 'template', template_version: 3 },
  model: 'global.anthropic.claude-sonnet-5-5', tools: ['read_file'], harness: 'converse', caps: {}, inputs: [], outputs: [],
}
const PATH = '/agents/engineering/registry/builder/model'
/** (7.614.00) The greyed note, the recorded mode `inherit` in it (the server's value itself only marks Fable held). */
const RETENTION = fableRetentionNote('inherit')
const NOT_ENABLED = "global.anthropic.claude-opus-5 isn't enabled in this deployment. An admin adds it with -c engineeringModelPrices (docs/deployment.md)."
/** (8.00.00) A role's `kiro` as the Registry answers it, the key's listing naming `fable` first (null: no Fable model)
 *  among its Fable names (`fableModels`). */
const kiroListing = (fable: string | null, fableModels: readonly string[] = fable === null ? [] : [fable]) => ({
  defaults: { main: 'claude-sonnet-5.5', backup: 'claude-opus-5.5' }, main: 'claude-sonnet-5.5', backup: 'claude-opus-5.5',
  not_listed: [], on_kiro: true, listed_at: '2026-12-26T05:00:00+00:00', key_set: true, fable, fable_models: [...fableModels] })

function renderSetting(card: Record<string, unknown>, enabled: readonly string[] = ENABLED, price: number | null = null,
  refused: Record<string, string> = {}) {
  const detail = parseCardDetail({ card: { ...BUILDER, ...card }, versions: [], bedrock_enabled: enabled,
    bedrock_refused: refused, fable_retention_mode: 'inherit', ...(price === null ? {} : { kiro_credit_price_usd: price }) })
  return renderWithQueryClient(<RoleModelSetting card={detail.card} enabled={detail.bedrockEnabled}
    refused={detail.bedrockRefused} retentionMode={detail.fableRetentionMode} creditPrice={detail.kiroCreditPrice} />)
}

const select = () => screen.getByLabelText('The model this role runs on')
const save = () => screen.getByRole('button', { name: 'Save model' })
const modelId = () => screen.getByLabelText('Model ID')
const enabledModel = () => screen.getByLabelText('Enabled model')
/** The ids a select's aria-describedby names. */
const describedBy = (element: HTMLElement) => (element.getAttribute('aria-describedby') ?? '').split(' ')
const options = (element: HTMLElement) => [...element.querySelectorAll('option')].map((option) => option.textContent)
/** (7.614.00) The held note is shown and describes the model select. */
const heldNoteDescribesTheSelect = (): boolean =>
  (select().getAttribute('aria-describedby') ?? '').split(' ').includes(screen.getByText(RETENTION).id)

beforeEach(() => { resetFetchApi() })

describe('Registry: a role\'s model', () => {
  it('offers the role\'s default first, each option with where it runs, and nothing to save until it changes', () => {
    renderSetting({ runs_on: 'kiro' })
    expect([...select().querySelectorAll('option')].map((option) => option.textContent)).toStrictEqual([
      "Role's default (Sonnet 5.5)", 'Auto (Kiro only)', 'Opus 5.5 (Kiro and native)', 'Sonnet 5.5 (Kiro and native)',
      'Haiku 5.5 (Kiro and native)', 'Fable 5.2', 'GPT 5.6 Sol (Kiro only)', 'GPT 5.6 Terra (Kiro only)',
      'GPT 5.6 Luna (Kiro only)', 'Other model…'])
    expect(screen.getByText('This deployment runs the role on Kiro: it runs on Sonnet 5.5 (claude-sonnet-5.5).')).toBeInTheDocument()
    expect(save()).toBeDisabled()
  })

  it.each([
    ['kiro', 'Kiro CLI', /^The agent runs in Kiro's command-line agent with this deployment's Kiro key/],
    ['native', 'Native harness (Bedrock)', /^The agent runs in VoC's own loop on Amazon Bedrock in this AWS account/],
  ] as const)('names the harness a %s role runs on, with its line (7.615.00)', (runsOn, label, line) => {
    renderSetting({ runs_on: runsOn })
    expect([screen.getByText(label).textContent, screen.getByText(line).tagName]).toStrictEqual([label, 'P'])
  })

  it('says a role on Kiro is billed in Kiro credits at the deployment\'s price, which the cost cap counts (7.58.00)', () => {
    renderSetting({ runs_on: 'kiro' }, ENABLED, 0.04)
    expect(screen.getByText('Billed in Kiro credits at $0.04 a credit, which the cost cap counts.')).toBeInTheDocument()
  })

  it('says nothing of Kiro credits for a native role, nor without a price', () => {
    renderSetting({ runs_on: 'native' }, ENABLED, 0.04)
    expect(screen.queryByText(/Billed in Kiro credits/)).toBeNull()
    cleanup()
    renderSetting({ runs_on: 'kiro' })
    expect(screen.queryByText(/Billed in Kiro credits/)).toBeNull()
  })

  it('says what a choice runs on Kiro (its Kiro id, or Kiro\'s pick for Auto), and that one Kiro cannot use stops the step', async () => {
    const user = userEvent.setup()
    renderSetting({ runs_on: 'kiro' })
    await user.selectOptions(select(), 'opus')
    expect(screen.getByText('This deployment runs the role on Kiro: it runs on Opus 5.5 (claude-opus-5.5).')).toBeInTheDocument()
    expect(screen.getByText(/If Kiro cannot use that model on this account, the step stops for a person/)).toBeInTheDocument()
    await user.selectOptions(select(), 'auto')
    expect(screen.getByText('This deployment runs the role on Kiro: Kiro chooses its model per task.')).toBeInTheDocument()
  })

  it('offers no Auto on the native harness (Kiro\'s alone), and runs the role\'s default with none', () => {
    renderSetting({ runs_on: 'native' })
    expect(options(select())).toStrictEqual(["Role's default (Sonnet 5.5)", 'Opus 5.5 (Kiro and native)',
      'Sonnet 5.5 (Kiro and native)', 'Haiku 5.5 (Kiro and native)', 'Other model…'])
    expect(screen.getByText(/native harness \(Amazon Bedrock\): it runs on Sonnet 5\.5 \(global\.anthropic\.claude-sonnet-5-5\)/))
      .toBeInTheDocument()
  })

  it('offers Fable 5.2 on a native role where this deployment enables it, saying it runs on Bedrock (7.607.00)', async () => {
    const user = userEvent.setup()
    renderSetting({ runs_on: 'native' }, [...ENABLED, FABLE])
    expect(options(select())).toContain('Fable 5.2')
    expect(options(select())).not.toContain('GPT 5.6 Sol (Kiro only)')
    await user.selectOptions(select(), 'fable')
    expect(screen.getByText(`Fable 5.2 runs on the native harness (${FABLE}, Amazon Bedrock). `
      + "It needs the account's 30-day data retention on Bedrock, and runs only where this deployment grants and prices "
      + 'it.')).toBeInTheDocument()
    expect(screen.queryByText(/Kiro's terms/)).toBeNull()
  })

  it('offers no Fable on a native role where this deployment does not enable it (7.607.00)', () => {
    renderSetting({ runs_on: 'native' })
    expect(options(select())).not.toContain('Fable 5.2')
  })

  it('shows Fable 5.2 greyed on a native role, with why, while the account\'s data retention holds it back (7.614.00)', () => {
    renderSetting({ runs_on: 'native' }, ENABLED, null, { [FABLE]: RETENTION })
    const fable = [...select().querySelectorAll('option')].find((option) => option.textContent === 'Fable 5.2')
    expect(fable?.disabled).toBe(true)
    expect(heldNoteDescribesTheSelect()).toBe(true)
    // (where it sits once enabled: after Haiku, before Other model…)
    expect(options(select())).toStrictEqual(["Role's default (Sonnet 5.5)", 'Opus 5.5 (Kiro and native)',
      'Sonnet 5.5 (Kiro and native)', 'Haiku 5.5 (Kiro and native)', 'Fable 5.2', 'Other model…'])
  })

  it('says why on a role whose saved pick is Fable while the retention holds it back (7.614.00)', () => {
    renderSetting({ runs_on: 'native', model_choice: 'fable' }, ENABLED, null, { [FABLE]: RETENTION })
    expect(select()).toHaveValue('fable')
    expect(heldNoteDescribesTheSelect()).toBe(true)
    // (the saved pick is the one Fable option: never a greyed one beside it; unlike a run's field, it stays an open
    // option and its note stays muted, never an alert)
    const fable = [...select().querySelectorAll('option')].filter((option) => option.textContent === 'Fable 5.2')
    expect([fable.length, fable[0]?.disabled, screen.queryByRole('alert')]).toStrictEqual([1, false, null])
  })

  it('shows no greyed Fable once it is enabled, nor on a role on Kiro, where it is open (7.614.00, 8.00.00)', () => {
    renderSetting({ runs_on: 'native' }, [...ENABLED, FABLE])
    const fable = [...select().querySelectorAll('option')].find((option) => option.textContent === 'Fable 5.2')
    expect(fable?.disabled).toBe(false)
    expect(screen.queryByText(RETENTION)).toBeNull()
    cleanup()
    renderSetting({ runs_on: 'kiro' }, ENABLED, null, { [FABLE]: RETENTION })
    const onKiro = [...select().querySelectorAll('option')].find((option) => option.textContent === 'Fable 5.2')
    expect(onKiro?.disabled).toBe(false)
    expect(screen.queryByText(RETENTION)).toBeNull()
  })

  it('runs a Kiro role\'s Fable as the Fable model the Kiro key lists, under Kiro\'s terms, and saves it (8.00.00)', async () => {
    const user = userEvent.setup()
    routeFetchApi({ [`PUT ${PATH}`]: () => ({ role: 'builder', model_choice: 'fable', updated_at: '2026-12-26T09:00:00Z', updated_by: 'admin' }) })
    renderSetting({ runs_on: 'kiro', kiro: kiroListing('claude-fable-5.2') })
    await user.selectOptions(select(), 'fable')
    expect(screen.getByText('On Kiro, Fable 5.2 runs as claude-fable-5.2, the Fable model this Kiro key lists, billed in '
      + "Kiro credits. A Fable call through Kiro runs under Kiro's terms, outside this account's Bedrock data retention "
      + 'mode.')).toBeInTheDocument()
    expect(screen.getByText(/This deployment runs the role on Kiro: it runs on .*\(claude-fable-5\.2\)/)).toBeInTheDocument()
    await user.click(save())
    await waitFor(() => { expect(sentFetchApiBody(PATH, 'PUT')).toStrictEqual({ model: 'fable' }) })
  })

  it('says a Kiro role runs a saved Fable id as typed where the key lists it, else the first listed Fable (8.00.00)', () => {
    const listed = ['claude-fable-5.2', 'claude-fable-5.2-1m']
    const { unmount } = renderSetting({ runs_on: 'kiro', model_choice: 'claude-fable-5.2-1m', kiro: kiroListing(listed[0] ?? null, listed) })
    expect(screen.getByText(/This deployment runs the role on Kiro: it runs on .*\(claude-fable-5\.2-1m\)/)).toBeInTheDocument()
    unmount()
    renderSetting({ runs_on: 'kiro', model_choice: 'claude-fable-5.3', kiro: kiroListing(listed[0] ?? null, listed) })
    expect(screen.getByText(/This deployment runs the role on Kiro: it runs on .*\(claude-fable-5\.2\)/)).toBeInTheDocument()
  })

  it('holds a Kiro role\'s Fable while the Kiro key lists none, saying how to fix it (8.00.00)', async () => {
    const user = userEvent.setup()
    renderSetting({ runs_on: 'kiro', kiro: kiroListing(null) })
    await user.selectOptions(select(), 'fable')
    expect(screen.getByText(/this key's list names none yet: refresh the models on the Kiro CLI card \(Administration → /))
      .toBeInTheDocument()
    expect(screen.getByText(/A Fable call through Kiro runs under Kiro's terms/)).toBeInTheDocument()
    expect(save()).toBeDisabled()
  })

  it('offers a GPT 5.6 choice on a role on Kiro only, saying it is Kiro\'s (7.607.00)', async () => {
    const user = userEvent.setup()
    renderSetting({ runs_on: 'kiro' }, [...ENABLED, FABLE])
    await user.selectOptions(select(), 'luna')
    expect(screen.getByText('GPT 5.6 Luna on Kiro only (gpt-5.6-luna): the native harness runs Claude alone. Kiro bills it in '
      + 'credits at its own rate.')).toBeInTheDocument()
  })

  it('shows an Auto saved while the role ran on Kiro as it is, on the role\'s default, and drops it once changed', async () => {
    const user = userEvent.setup()
    renderSetting({ runs_on: 'native', model_choice: 'auto' })
    expect(select()).toHaveValue('auto')
    expect(screen.getByText(/native harness \(Amazon Bedrock\): it runs on Sonnet 5\.5/)).toBeInTheDocument()
    await user.selectOptions(select(), 'opus')
    expect(options(select())).not.toContain('Auto (Kiro only)')
  })

  it('makes a native role\'s Other model… a list of the other models this deployment enables, never an id typed', async () => {
    const user = userEvent.setup()
    renderSetting({ runs_on: 'native' }, [...ENABLED, OPUS_5])
    await user.selectOptions(select(), 'other')
    expect(screen.queryByLabelText('Model ID')).not.toBeInTheDocument()
    expect(options(enabledModel())).toStrictEqual(['Choose a model…', OPUS_5])   // (the three named ones are above)
    expect(screen.getByText(/The Bedrock models this deployment grants and prices besides the named ones above/)).toBeInTheDocument()
    expect(save()).toBeDisabled()
  })

  it('saves the enabled model picked from the list', async () => {
    const user = userEvent.setup()
    routeFetchApi({ [`PUT ${PATH}`]: () => ({ role: 'builder', model_choice: OPUS_5, updated_at: '2026-11-20T09:00:00Z', updated_by: 'admin' }) })
    renderSetting({ runs_on: 'native' }, [...ENABLED, OPUS_5])
    await user.selectOptions(select(), 'other')
    await user.selectOptions(enabledModel(), OPUS_5)
    expect(screen.getByText(/native harness \(Amazon Bedrock\): it runs on .* \(global\.anthropic\.claude-opus-5\)/)).toBeInTheDocument()
    await user.click(save())
    await waitFor(() => { expect(sentFetchApiBody(PATH, 'PUT')).toStrictEqual({ model: OPUS_5 }) })
  })

  it('shows a saved model no longer enabled as it is, says so, and will not save it again', () => {
    renderSetting({ runs_on: 'native', model_choice: 'other-model' }, [...ENABLED, OPUS_5])
    const chosen = [...enabledModel().querySelectorAll('option')].find((option) => option.selected)?.textContent
    expect([options(enabledModel()), chosen]).toStrictEqual([['Choose a model…', 'other-model', OPUS_5], 'other-model'])
    expect(screen.getByText("other-model isn't enabled in this deployment. An admin adds it with -c engineeringModelPrices (docs/deployment.md)."))
      .toBeInTheDocument()
    expect(save()).toBeDisabled()
  })

  it('says a saved model the deployment no longer prices is not enabled', () => {
    renderSetting({ runs_on: 'native', model_choice: OPUS_5 }, ENABLED)
    expect(screen.getByText(NOT_ENABLED)).toBeInTheDocument()
  })

  it('says no other model is enabled when the deployment enables only the three named ones', async () => {
    const user = userEvent.setup()
    renderSetting({ runs_on: 'native' })
    await user.selectOptions(select(), 'other')
    expect(screen.getByText(/No other model is enabled in this deployment/)).toBeInTheDocument()
    expect(screen.queryByLabelText('Enabled model')).not.toBeInTheDocument()
    expect(save()).toBeDisabled()
  })

  it('takes any Kiro id of its shape for a role on Kiro (its hint says where to find them), and saves it', async () => {
    const user = userEvent.setup()
    routeFetchApi({ [`PUT ${PATH}`]: () => ({ role: 'builder', model_choice: 'claude-sonnet-5.5', updated_at: '2026-11-19T09:00:00Z', updated_by: 'admin' }) })
    renderSetting({ runs_on: 'kiro' })
    await user.selectOptions(select(), 'other')
    expect(screen.getByText(/A Kiro model ID, as `kiro-cli chat --list-models` lists them/)).toBeInTheDocument()
    await user.type(modelId(), 'two words')
    expect(screen.getByText(/A model ID starts with a letter or a digit/)).toBeInTheDocument()
    await user.clear(modelId())
    await user.type(modelId(), 'claude-sonnet-5.5')
    await user.click(save())
    await waitFor(() => { expect(sentFetchApiBody(PATH, 'PUT')).toStrictEqual({ model: 'claude-sonnet-5.5' }) })
    expect(await screen.findByText('Saved.')).toBeInTheDocument()
  })

  it('sends null to go back to the role\'s default, and says who changed it last and when', async () => {
    const user = userEvent.setup()
    routeFetchApi({ [`PUT ${PATH}`]: () => ({ role: 'builder', model_choice: null, updated_at: null, updated_by: null }) })
    renderSetting({ model_choice: 'haiku', model_choice_updated_by: 'admin-demo', model_choice_updated_at: '2026-11-18T10:00:00Z' })
    expect(select()).toHaveValue('haiku')
    expect(screen.getByText(/Changed by admin-demo/)).toBeInTheDocument()
    await user.selectOptions(select(), '')
    await user.click(save())
    await waitFor(() => { expect(sentFetchApiBody(PATH, 'PUT')).toStrictEqual({ model: null }) })
  })

  it('says the server\'s refusal in its words', async () => {
    const user = userEvent.setup()
    routeFetchApi({ [`PUT ${PATH}`]: () => { throw new ApiError(400, 'model is not a model id') } })
    renderSetting({})
    await user.selectOptions(select(), 'opus')
    await user.click(save())
    expect(await screen.findByRole('alert')).toHaveTextContent('Not saved: model is not a model id')
  })

  it('says the server\'s refusal at the field: the select is described by it and marked invalid', async () => {
    const user = userEvent.setup()
    const words = `${OPUS_55} does not pass the model check now (it cannot be called in this account): check Administration -> AI models (GET /settings/model lists what can run)`
    routeFetchApi({ [`PUT ${PATH}`]: () => { throw new ApiError(400, words) } })
    renderSetting({ runs_on: 'native' })
    await user.selectOptions(select(), 'opus')
    await user.click(save())
    const alert = await screen.findByRole('alert')
    expect([alert.textContent, describedBy(select()).includes(alert.id), select().getAttribute('aria-invalid')])
      .toStrictEqual([`Not saved: ${words}`, true, 'true'])
  })

  it('says at the field why a pick the model check refuses cannot be saved, and blocks Save', async () => {
    const user = userEvent.setup()
    renderSetting({ runs_on: 'native' }, ENABLED.filter((model) => model !== OPUS_55), null, { [OPUS_55]: 'refused by the check' })
    await user.selectOptions(select(), 'opus')
    const why = screen.queryByText(`${OPUS_55} doesn't pass this deployment's model check now. An administrator can see why in Administration → AI models.`)
    expect([why !== null && describedBy(select()).includes(why.id), select().getAttribute('aria-invalid'),
      save().hasAttribute('disabled')]).toStrictEqual([true, 'true', true])
  })

  it('says a saved other model the check refuses in the check\'s words, never as one to add with the prices', () => {
    renderSetting({ runs_on: 'native', model_choice: OPUS_5 }, ENABLED, null, { [OPUS_5]: 'refused by the check' })
    expect([screen.queryByText(NOT_ENABLED), screen.queryByText(`${OPUS_5} doesn't pass this deployment's model check now. An administrator can see why in Administration → AI models.`) !== null])
      .toStrictEqual([null, true])
  })

  it('says nothing of the model check on a role on Kiro, whose models are not Bedrock\'s', async () => {
    const user = userEvent.setup()
    renderSetting({ runs_on: 'kiro' }, ENABLED, null, { [OPUS_55]: 'refused by the check' })
    await user.selectOptions(select(), 'opus')
    expect([screen.queryByText(/model check/), save().hasAttribute('disabled')]).toStrictEqual([null, false])
  })

  it('says a made card runs its role\'s choice, read only; and nothing on a card never launched', () => {
    const { unmount } = renderSetting({ kind: 'card', id: 'builder-fast', version: 1, model_choice: 'opus' })
    expect(screen.getByText("Runs its role's model: Opus 5.5.")).toBeInTheDocument()
    expect(screen.queryByRole('combobox')).not.toBeInTheDocument()
    unmount()
    renderSetting({ id: 'coach', base_role: 'coach', launchable: false })
    expect(screen.queryByRole('combobox')).not.toBeInTheDocument()
  })
})
