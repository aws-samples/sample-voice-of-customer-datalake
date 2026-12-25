/**
 * @fileoverview Administration -> AI models says the model check (S4b): its state in one line (when it ran, past its
 * day, another release's, none yet, unread, turned off) with Check again, re-read while a check runs; under a row, a
 * saved pick, or Automatic's pin, that stopped passing and what the surface runs instead (or that its calls are refused,
 * with why for an administrator), Automatic passing nothing, a model not confirmed, one of your own not checked; a saved
 * pick the check fails stays its select's option, said so; every id is labelled, the models the check fails too.
 */
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { renderWithQueryClient } from '../../test/query-client'
import { ApiError } from '../../lib/errors'
import AiModelSection from './AiModelSection'
import ModelCheckStatus from './ModelCheckStatus'
import { modelApi } from './ai-model-section-fixtures'
import { surfaceNotes } from './surfaceNotes'
import { MODEL_CHECK_POLL_MS, MODEL_CHECK_POLL_SPAN_MS, checkPollMs } from '../../api/modelSettingsSchema'
import type { ModelCheckSummary } from '../../api/modelSettingsSchema'

vi.mock('../../api/client', () => import('./ai-model-section-fixtures').then((m) => m.modelClientModule()))

const SONNET55 = 'global.anthropic.claude-sonnet-5-5'
const SONNET5 = 'global.anthropic.claude-sonnet-5'
const OPUS55 = 'global.anthropic.claude-opus-5-5'
const CHECKED_AT = 1_800_000_000

const check = (overrides: Record<string, unknown> = {}) => ({
  read: true, enforced: true, this_release: true, checked_at: CHECKED_AT, expired: false, under_way: false, ...overrides,
})

function settings(overrides: Record<string, unknown> = {}, chat: Record<string, unknown> = {}) {
  return {
    available_models: [
      { key: 'sonnet55', id: SONNET55, label: 'Claude Sonnet 5.5', description: '', not_confirmed: false },
      { key: 'sonnet5', id: SONNET5, label: 'Claude Sonnet 5', description: '', not_confirmed: true },
    ],
    unavailable_models: [{ key: 'opus55', id: OPUS55, label: 'Claude Opus 5.5', description: '' }],
    unavailable_web_search_models: [],
    surfaces: [{ key: 'chat', default_id: SONNET55, selected: null, fallback: null, default_usable: true, ...chat }],
    web_search_models: [],
    custom_models: [],
    model_id: null,
    model_check: check(),
    ...overrides,
  }
}

const render = () => renderWithQueryClient(<AiModelSection apiEndpoint="https://api.example.com" isAdmin />)

/** The texts of the notes that describe `select`, and whether each warns. */
const notesOf = (select: HTMLElement) =>
  [...(document.getElementById(select.getAttribute('aria-describedby') ?? '')?.querySelectorAll('p') ?? [])]
    .map((note) => [note.textContent, note.classList.contains('text-warn')])

/** Press Check again, its answer read with the check under way (the re-read after it), and say what the page says. */
async function pressCheckAgain(): Promise<HTMLElement> {
  const user = userEvent.setup()
  render()
  const button = await screen.findByRole('button', { name: 'Check again' })
  modelApi.getModelSettings.mockResolvedValue(settings({ model_check: check({ under_way: true }) }))
  await user.click(button)
  return button
}

/** A summary as the client gives it (typed, for the status line alone). */
const summary = (overrides: Partial<ModelCheckSummary> = {}): ModelCheckSummary => ({
  read: true, enforced: true, this_release: true, checked_at: CHECKED_AT, expired: false, under_way: false, ...overrides,
})

/** Mount the page on a check that stays under way, with fake timers, run `body`, then real timers again. */
async function onACheckUnderWay(body: () => Promise<void>): Promise<void> {
  vi.useFakeTimers({ shouldAdvanceTime: true })
  try {
    modelApi.getModelSettings.mockResolvedValue(settings({ model_check: check({ under_way: true }) }))
    render()
    await screen.findByTestId('model-check-status')
    await body()
  } finally {
    vi.useRealTimers()
  }
}

/** The answer with the deployment's default (Opus 5.5) failing the check, under the global pick `modelId` (or none). */
const failingDefault = (modelId: string | null) => settings({ model_id: modelId, deployment_default: OPUS55,
  deployment_default_fallback: { from: OPUS55, to: SONNET5 } })

const MINE = 'arn:aws:bedrock:eu-west-1:000000000000:custom-model/mine'
const ownModel = { key: 'mine', id: MINE, label: 'Our tuned model', description: '', kind: 'bedrock', source: 'model',
  surfaces: ['chat'], eu: true, regions: ['eu-west-1'],
  capabilities: { tools: true, documents: true, json: true, temperature: true }, price: { in: 1, out: 2 } }

beforeEach(() => {
  vi.clearAllMocks()
  modelApi.testModel.mockRejectedValue(new Error('not under test here'))
  modelApi.startModelCheck.mockResolvedValue({ status: 'started' })
})

describe('the model check\'s state', () => {
  it.each([
    ['when it ran', check(), /^Last checked which models this account can call: /],
    ['past its day', check({ expired: true }), /more than a day ago/],
    ['none yet', check({ checked_at: null, this_release: null }), /No check of this release yet/],
    ['another release\'s', check({ this_release: false }), /from an earlier release/],
    ['unread', check({ read: false }), /could not be read just now/],
    ['turned off', check({ enforced: false }), /turned off for this deployment/],
  ])('says %s', async (_case, summary, words) => {
    modelApi.getModelSettings.mockResolvedValue(settings({ model_check: summary }))
    render()
    const status = await screen.findByTestId('model-check-status')
    expect(within(status).queryByText(words)).not.toBeNull()
  })

  it('starts Check again and says so while the check runs, the button described by it', async () => {
    modelApi.getModelSettings.mockResolvedValue(settings())
    const button = await pressCheckAgain()
    await waitFor(() => {
      const status = screen.queryByRole('status')
      expect([status?.textContent, button.getAttribute('aria-describedby') === status?.getAttribute('id')])
        .toStrictEqual(['Check started: the lists update when it finishes.', true])
    })
  })

  it('says a check is already under way when Check again finds one', async () => {
    modelApi.getModelSettings.mockResolvedValue(settings())
    modelApi.startModelCheck.mockRejectedValue(new ApiError(409, 'under way'))
    await pressCheckAgain()
    await waitFor(() => { expect(screen.queryByRole('status')?.textContent).toBe('A check is already under way.') })
  })

  it('says Check again could not start', async () => {
    modelApi.getModelSettings.mockResolvedValue(settings())
    modelApi.startModelCheck.mockRejectedValue(new ApiError(503, 'not started'))
    await pressCheckAgain()
    await waitFor(() => {
      expect(screen.queryByRole('status')?.textContent).toBe('The check could not start. Try again in a minute.')
    })
  })

  it('says nothing of Check again once the check has landed', async () => {
    modelApi.getModelSettings.mockResolvedValue(settings())
    const user = userEvent.setup()
    render()
    await user.click(await screen.findByRole('button', { name: 'Check again' }))
    await waitFor(() => { expect(modelApi.startModelCheck).toHaveBeenCalledTimes(1) })
    await waitFor(() => { expect(screen.queryByRole('status')?.textContent).toBe('') })
  })

  it('re-reads the answer through the page while a check runs', async () => {
    await onACheckUnderWay(async () => {
      const reads = modelApi.getModelSettings.mock.calls.length
      await vi.advanceTimersByTimeAsync(MODEL_CHECK_POLL_MS + 100)
      expect(modelApi.getModelSettings.mock.calls.length).toBeGreaterThan(reads)
    })
  })

  it('stops re-reading one claim after it first saw the check under way', async () => {
    await onACheckUnderWay(async () => {
      await vi.advanceTimersByTimeAsync(MODEL_CHECK_POLL_SPAN_MS + MODEL_CHECK_POLL_MS)
      const reads = modelApi.getModelSettings.mock.calls.length
      await vi.advanceTimersByTimeAsync(3 * MODEL_CHECK_POLL_MS)
      expect(modelApi.getModelSettings.mock.calls).toHaveLength(reads)
    })
  })

  it('re-reads the answer while a check runs, and stops when it lands', () => {
    expect([checkPollMs(check({ under_way: true }), null, 0), checkPollMs(check(), null, 0), checkPollMs(null, null, 0)])
      .toStrictEqual([MODEL_CHECK_POLL_MS, false, false])
  })

  it('re-reads for one claim from when it first saw the check under way, and not with enforcement off', () => {
    const running = check({ under_way: true })
    expect([checkPollMs(running, 0, MODEL_CHECK_POLL_SPAN_MS - 1), checkPollMs(running, 0, MODEL_CHECK_POLL_SPAN_MS),
      checkPollMs(check({ under_way: true, enforced: false }), null, 0)]).toStrictEqual([MODEL_CHECK_POLL_MS, false, false])
  })

  it('ties Check again\'s answer to the check it started, not to one a later read starts', async () => {
    const user = userEvent.setup()
    const { rerender } = renderWithQueryClient(<ModelCheckStatus check={summary()} />)
    await user.click(screen.getByRole('button', { name: 'Check again' }))
    await waitFor(() => { expect(modelApi.startModelCheck).toHaveBeenCalledTimes(1) })
    rerender(<ModelCheckStatus check={summary({ under_way: true })} />)
    await waitFor(() => {
      expect(screen.queryByRole('status')?.textContent).toBe('Check started: the lists update when it finishes.')
    })
    rerender(<ModelCheckStatus check={summary()} />)
    rerender(<ModelCheckStatus check={summary({ under_way: true })} />)
    await waitFor(() => { expect(screen.queryByRole('status')?.textContent).toBe('A check is under way.') })
  })

  it('offers no Check again while the check is turned off', async () => {
    modelApi.getModelSettings.mockResolvedValue(settings({ model_check: check({ enforced: false }) }))
    render()
    await screen.findByTestId('model-check-status')
    expect(screen.queryByRole('button', { name: 'Check again' })).toBeNull()
  })

  it("says the check but offers no Check again to a workspace's admin outside the deployment's admins", async () => {
    modelApi.getModelSettings.mockResolvedValue(settings())
    renderWithQueryClient(<AiModelSection apiEndpoint="https://api.example.com" isAdmin canCheckAgain={false} />)
    const status = await screen.findByTestId('model-check-status')
    expect(within(status).queryByText(/^Last checked which models this account can call: /)).not.toBeNull()
    expect(screen.queryByRole('button', { name: 'Check again' })).toBeNull()
  })
})

describe('a row under the model check', () => {
  it('keeps a saved pick that stopped passing as its option, said so, with what the surface runs instead', async () => {
    modelApi.getModelSettings.mockResolvedValue(settings({}, {
      selected: OPUS55, fallback: { from: OPUS55, to: SONNET55, why: 'No access in this account.' } }))
    render()
    const select = await screen.findByLabelText('AI Assistant')
    await waitFor(() => { expect(select).toHaveValue(OPUS55) })
    const options = within(select).queryAllByRole('option').map((option) => option.textContent)
    expect([options.includes('Claude Opus 5.5 (does not pass the model check now)'), notesOf(select)]).toStrictEqual([true, [
      ['Claude Opus 5.5 does not pass the model check now: this feature uses Claude Sonnet 5.5.', true],
      ['Why: No access in this account.', true]]])
  })

  it('says a saved pick\'s calls are refused when no fallback passes', async () => {
    modelApi.getModelSettings.mockResolvedValue(settings({}, { selected: OPUS55, fallback: { from: OPUS55, to: null } }))
    render()
    await screen.findByLabelText('AI Assistant')
    await waitFor(() => {
      expect(screen.queryByText(/Claude Opus 5\.5 does not pass the model check now, and no fallback model passes/))
        .not.toBeNull()
    })
  })

  it('says Automatic\'s calls are refused when nothing it can run passes', async () => {
    modelApi.getModelSettings.mockResolvedValue(settings({}, { default_usable: false }))
    render()
    await screen.findByLabelText('AI Assistant')
    await waitFor(() => {
      expect(screen.queryByText(/Neither this feature's default model nor any fallback passes/)).not.toBeNull()
    })
  })

  it('names what Automatic runs when the pin fails the check, and says the pin\'s fall', async () => {
    modelApi.getModelSettings.mockResolvedValue(settings({ model_id: OPUS55, model_id_fallback: { from: OPUS55, to: SONNET5 } }))
    render()
    const select = await screen.findByLabelText('AI Assistant')
    await waitFor(() => {
      expect([within(select).queryAllByRole('option').at(0)?.textContent, notesOf(select)]).toStrictEqual([
        'Automatic — Claude Sonnet 5.5',
        [['Claude Opus 5.5 does not pass the model check now: this feature uses Claude Sonnet 5.5.', true]]])
    })
  })

  it('names what Automatic runs when the deployment\'s default, the pin, fails the check', async () => {
    modelApi.getModelSettings.mockResolvedValue(failingDefault(null))
    render()
    const select = await screen.findByLabelText('AI Assistant')
    await waitFor(() => {
      expect(notesOf(select)).toStrictEqual([
        ['Claude Opus 5.5 does not pass the model check now: this feature uses Claude Sonnet 5.5.', true]])
    })
  })

  it('says no fall where a global pick that passes outranks a deployment default that fails', async () => {
    modelApi.getModelSettings.mockResolvedValue(failingDefault(SONNET55))
    render()
    const select = await screen.findByLabelText('AI Assistant')
    await waitFor(() => { expect(select).toHaveValue('') })
    expect(notesOf(select)).toStrictEqual([])
  })

  it('says no pin\'s fall on a row that keeps its own default', async () => {
    modelApi.getModelSettings.mockResolvedValue(settings({ model_id: OPUS55, model_id_fallback: { from: OPUS55, to: SONNET5 },
      surfaces: [{ key: 'product_extract', default_id: SONNET5, selected: null, fallback: null, default_usable: true,
        own_default: true }] }))
    render()
    const select = await screen.findByLabelText('Product description extract')
    await waitFor(() => { expect(select).toHaveValue('') })
    expect(notesOf(select).map(([text]) => text)).toStrictEqual([
      'Claude Sonnet 5 is not confirmed: the check got no clear answer for it just now, so it stays offered.'])
  })

  it('keeps an unsaved pick a re-read fails as its option, said so', async () => {
    modelApi.getModelSettings.mockResolvedValue(settings({
      available_models: [{ key: 'sonnet55', id: SONNET55, label: 'Claude Sonnet 5.5', description: '', not_confirmed: false },
        { key: 'opus55', id: OPUS55, label: 'Claude Opus 5.5', description: '', not_confirmed: false }],
      unavailable_models: [] }))
    const user = userEvent.setup()
    render()
    const select = await screen.findByLabelText('AI Assistant')
    await user.selectOptions(select, OPUS55)
    modelApi.getModelSettings.mockResolvedValue(settings({ model_check: check({ under_way: true }) }))
    await user.click(screen.getByRole('button', { name: 'Check again' }))
    await waitFor(() => {
      expect([select instanceof HTMLSelectElement ? select.value : '',
        within(select).queryAllByRole('option').some((option) => option.textContent === 'Claude Opus 5.5 (does not pass the model check now)')])
        .toStrictEqual([OPUS55, true])
    })
  })

  it('says, quietly, a model kept on a transient read is not confirmed', async () => {
    modelApi.getModelSettings.mockResolvedValue(settings({}, { selected: SONNET5 }))
    render()
    const select = await screen.findByLabelText('AI Assistant')
    await waitFor(() => {
      expect(notesOf(select)).toStrictEqual([[
        'Claude Sonnet 5 is not confirmed: the check got no clear answer for it just now, so it stays offered.', false]])
    })
  })

  it('says, quietly, one of your own models is not checked', async () => {
    modelApi.getModelSettings.mockResolvedValue(settings({ custom_models: [ownModel] }, { selected: MINE }))
    render()
    const select = await screen.findByLabelText('AI Assistant')
    await waitFor(() => {
      expect(notesOf(select)).toStrictEqual([['Our tuned model is one of your own models: the model check does not test it.',
        false]])
    })
  })
})

describe('surfaceNotes', () => {
  const labelOf = (id: string) => id
  const base = { draft: '', stored: '', resolvedId: SONNET55, fallback: null, automaticFall: null, defaultUsable: true,
    notConfirmed: new Set<string>(), custom: new Set<string>(), labelOf }

  it('says nothing for a row whose model passes', () => {
    expect(surfaceNotes(base)).toStrictEqual([])
  })

  it('says Automatic\'s walk passes nothing', () => {
    expect(surfaceNotes({ ...base, defaultUsable: false }).map((note) => note.key)).toStrictEqual(['defaultUnusable'])
  })

  it('says a saved pick\'s fall only while the draft is the saved pick', () => {
    const fall = { from: OPUS55, to: SONNET55 }
    expect([surfaceNotes({ ...base, draft: OPUS55, stored: OPUS55, fallback: fall }).map((note) => note.key),
      surfaceNotes({ ...base, draft: SONNET5, stored: OPUS55, fallback: fall }).map((note) => note.key)])
      .toStrictEqual([['fallsTo'], []])
  })

  it('says Automatic\'s pin fell, and what the row runs, only on Automatic', () => {
    const fall = { from: OPUS55, to: SONNET5, why: 'No access.' }
    expect([surfaceNotes({ ...base, automaticFall: fall }).map((note) => [note.key, note.values]),
      surfaceNotes({ ...base, draft: SONNET5, stored: SONNET5, automaticFall: fall })]).toStrictEqual([
      [['fallsTo', { from: OPUS55, to: SONNET55 }], ['why', { why: 'No access.' }]], []])
  })

  it('judges not confirmed on the model a saved pick falls to', () => {
    expect(surfaceNotes({ ...base, draft: OPUS55, stored: OPUS55, resolvedId: OPUS55,
      fallback: { from: OPUS55, to: SONNET5 }, notConfirmed: new Set([SONNET5]) }).map((note) => [note.key, note.values]))
      .toStrictEqual([['fallsTo', { from: OPUS55, to: SONNET5 }], ['notConfirmed', { model: SONNET5 }]])
  })

  it('says one of your own models is not checked', () => {
    expect(surfaceNotes({ ...base, resolvedId: 'mine', custom: new Set(['mine']) }).map((note) => note.key))
      .toStrictEqual(['notChecked'])
  })
})
