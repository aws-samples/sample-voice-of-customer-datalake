/**
 * @fileoverview Administration → Engineering agents → Kiro CLI (7.615.00, KiroKeyCard.tsx): whether a key is stored (its
 * last four characters at most), storing one write-only (the box cleared once saved), a key off its shape refused
 * before any call, removing it behind a confirm, the server's own words on a failure (a change that went through but
 * whose record failed included), the models its listing named and the note that their names are unverified; Refresh
 * models (slice D2b-2): asked for and the state read again, held while a listing is under way, the server's words on
 * a refusal, and why a listing read no model; (8.00.00) the state read at once on the listing's pushed end.
 */
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { act, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { createTestQueryClient, renderWithQueryClient } from '@test/query-client'
import { useConfigStore } from '../../store/configStore'
import { ApiError } from '../../lib/errors'
import { deliverNotice } from '../../realtime/hub'
import type { KiroState } from '../../api/engineeringKiroApi'

const state = vi.fn<() => Promise<KiroState>>()
const store = vi.fn<(key: string) => Promise<KiroState>>()
const remove = vi.fn<() => Promise<KiroState>>()
const refresh = vi.fn<() => Promise<void>>()
vi.mock('../../api/engineeringKiroApi', async (importOriginal) => ({
  ...await importOriginal<typeof import('../../api/engineeringKiroApi')>(),
  engineeringKiroApi: { state: () => state(), store: (key: string) => store(key), remove: () => remove(),
    refresh: () => refresh() },
}))

const { default: KiroKeyCard } = await import('./KiroKeyCard')

const NONE: KiroState = { set: false, last4: null, stored_at: null, stored_by: null, removed_at: null, removed_by: null,
  listed_at: null, models: [], unread: null, under_way: false }
const STORED: KiroState = { ...NONE, set: true, last4: 'b3H6', stored_at: '2026-12-18T05:00:00+00:00', stored_by: 'alice',
  listed_at: '2026-12-18T05:01:00+00:00', models: ['claude-sonnet-5.5', 'claude-haiku-5.5'] }
/** A stand-in key: plain words (no secret scanner reads it as one), of a key's shape. */
const KEY = 'kiro-placeholder-for-tests'

beforeEach(() => {
  useConfigStore.setState((current) => ({ config: { ...current.config, apiEndpoint: 'https://api.example.com' } }))
  state.mockReset()
  store.mockReset()
  remove.mockReset()
  refresh.mockReset()
})

describe('the Kiro CLI card', () => {
  it('says no key is stored, nothing is listed, and offers no Remove', async () => {
    state.mockResolvedValue(NONE)
    renderWithQueryClient(<KiroKeyCard />)
    expect(await screen.findByText('Not stored')).toBeInTheDocument()
    expect([screen.queryByText(/have not been listed yet/), screen.queryByRole('button', { name: 'Remove key' })])
      .toStrictEqual([expect.anything(), null])
  })

  it("shows a stored key's last four, who stored it, its listed models and that the names are unverified", async () => {
    state.mockResolvedValue(STORED)
    renderWithQueryClient(<KiroKeyCard />)
    expect(await screen.findByText('Stored (…b3H6)')).toBeInTheDocument()
    const listed = screen.getByRole('list', { name: "This key's models" })
    expect([within(listed).getAllByRole('listitem').map((item) => item.textContent),
      screen.queryAllByText(/Stored by alice/).length, screen.queryAllByText(/unverified since the listing of 12-14/).length])
      .toStrictEqual([['claude-sonnet-5.5', 'claude-haiku-5.5'], 1, 1])
  })

  it('refuses a key off its shape before any call', async () => {
    state.mockResolvedValue(NONE)
    renderWithQueryClient(<KiroKeyCard />)
    const user = userEvent.setup()
    await user.type(await screen.findByLabelText('Kiro API key'), 'too short')
    await user.click(screen.getByRole('button', { name: 'Save key' }))
    expect([screen.getByRole('alert').textContent, store.mock.calls]).toStrictEqual(
      ['A Kiro API key is 16 to 4,096 characters, with no spaces.', []])
  })

  it('stores a key write-only: the box is cleared and the card says it is stored', async () => {
    state.mockResolvedValueOnce(NONE).mockResolvedValue(STORED)
    store.mockResolvedValue(STORED)
    renderWithQueryClient(<KiroKeyCard />)
    const user = userEvent.setup()
    const box = await screen.findByLabelText('Kiro API key')
    await user.type(box, `  ${KEY}  `)
    await user.click(screen.getByRole('button', { name: 'Save key' }))
    await screen.findByText('Stored (…b3H6)')
    expect([store.mock.calls, box.getAttribute('type')]).toStrictEqual([[[KEY]], 'password'])
    expect(box).toHaveValue('')
  })

  it("says the server's words when a store went through but its record did not", async () => {
    state.mockResolvedValue(NONE)
    store.mockRejectedValue(new ApiError(503,
      'the Kiro key is stored, but its record could not be written: store it again to record it'))
    renderWithQueryClient(<KiroKeyCard />)
    const user = userEvent.setup()
    await user.type(await screen.findByLabelText('Kiro API key'), KEY)
    await user.click(screen.getByRole('button', { name: 'Save key' }))
    await waitFor(() => expect(screen.getByRole('alert').textContent).toBe(
      'the Kiro key is stored, but its record could not be written: store it again to record it'))
  })

  it('removes the key only once its confirm is accepted', async () => {
    const removed = { ...NONE, removed_at: '2026-12-18T06:00:00+00:00', removed_by: 'alice' }
    state.mockResolvedValueOnce(STORED).mockResolvedValue(removed)
    remove.mockResolvedValue(removed)
    renderWithQueryClient(<KiroKeyCard />)
    const user = userEvent.setup()
    await user.click(await screen.findByRole('button', { name: 'Remove key' }))
    const asked = remove.mock.calls.length
    const dialog = await screen.findByRole('dialog')
    await user.click(within(dialog).getByRole('button', { name: 'Remove key' }))
    await screen.findByText('Not stored')
    expect([asked, remove.mock.calls.length]).toStrictEqual([0, 1])
  })

  it('refreshes the models and reads the state again, which then says a listing is under way', async () => {
    state.mockResolvedValueOnce(STORED).mockResolvedValue({ ...STORED, under_way: true })
    refresh.mockResolvedValue()
    renderWithQueryClient(<KiroKeyCard />)
    const user = userEvent.setup()
    await user.click(await screen.findByRole('button', { name: 'Refresh models' }))
    expect(await screen.findByText(/Listing this key's models/)).toBeInTheDocument()
    expect([refresh.mock.calls.length, screen.getByRole('button', { name: 'Refresh models' })]).toStrictEqual(
      [1, expect.anything()])
    expect(screen.getByRole('button', { name: 'Refresh models' })).toBeDisabled()
  })

  it("says the server's words when a refresh is refused", async () => {
    state.mockResolvedValue(STORED)
    refresh.mockRejectedValue(new ApiError(409, 'The models were not listed: no role runs on Kiro in this deployment.'))
    renderWithQueryClient(<KiroKeyCard />)
    const user = userEvent.setup()
    await user.click(await screen.findByRole('button', { name: 'Refresh models' }))
    await waitFor(() => expect(screen.getByRole('alert').textContent).toBe(
      'The models were not listed: no role runs on Kiro in this deployment.'))
  })

  it('says why the last listing read no model, and offers no refresh without a key', async () => {
    state.mockResolvedValueOnce({ ...STORED, models: [], listed_at: null, unread: 'kiro-cli exited 1' })
    const { unmount } = renderWithQueryClient(<KiroKeyCard />)
    expect(await screen.findByText(/read no models \(kiro-cli exited 1\)/)).toBeInTheDocument()
    unmount()
    state.mockResolvedValue(NONE)
    renderWithQueryClient(<KiroKeyCard />)
    await screen.findByText('Not stored')
    expect(screen.queryByRole('button', { name: 'Refresh models' })).toBeNull()
  })

  it('reads the state again every 15 s only while a listing is under way', async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true })
    try {
      state.mockResolvedValue(STORED)
      const { unmount } = renderWithQueryClient(<KiroKeyCard />)
      await screen.findByText('Stored (…b3H6)')
      await act(async () => { await vi.advanceTimersByTimeAsync(16_000) })
      const idle = state.mock.calls.length
      unmount()
      state.mockReset()
      state.mockResolvedValue({ ...STORED, under_way: true })
      renderWithQueryClient(<KiroKeyCard />)
      await screen.findByText(/Listing this key's models/)
      await act(async () => { await vi.advanceTimersByTimeAsync(16_000) })
      expect([idle, state.mock.calls.length]).toStrictEqual([1, 2])
    } finally {
      vi.useRealTimers()
    }
  })

  it("reads the Registry again once a listing ends, so each role's Kiro line shows the new pick", async () => {
    // (7.615.00's commit review: the card's end of a listing invalidated nothing, and the role lines stayed stale)
    vi.useFakeTimers({ shouldAdvanceTime: true })
    try {
      state.mockResolvedValueOnce({ ...STORED, under_way: true }).mockResolvedValue({ ...STORED, under_way: false })
      const client = createTestQueryClient()
      const invalidated = vi.spyOn(client, 'invalidateQueries')
      renderWithQueryClient(<KiroKeyCard />, client)
      await screen.findByText(/Listing this key's models/)
      const before = invalidated.mock.calls.length
      await act(async () => { await vi.advanceTimersByTimeAsync(16_000) })
      await waitFor(() => expect(screen.queryByText(/Listing this key's models/)).toBeNull())
      expect([before, invalidated.mock.calls.slice(before).map(([filters]) => filters?.queryKey)]).toStrictEqual(
        [0, [['engineering-registry']]])
    } finally {
      vi.useRealTimers()
    }
  })

  it("reads the state at once on its listing's pushed end, without waiting for the 15 s read (8.00.00)", async () => {
    state.mockResolvedValueOnce({ ...STORED, under_way: true }).mockResolvedValue({ ...STORED, under_way: false })
    renderWithQueryClient(<KiroKeyCard />)
    await screen.findByText(/Listing this key's models/)
    act(() => { deliverNotice({ type: 'job', job_id: '01KDK3Q8Z6W9R4T2Y7V5N3M1BC', job_type: 'kiro_models', status: 'listed' }) })
    await waitFor(() => expect(screen.queryByText(/Listing this key's models/)).toBeNull())
    expect(state).toHaveBeenCalledTimes(2)
  })
})
