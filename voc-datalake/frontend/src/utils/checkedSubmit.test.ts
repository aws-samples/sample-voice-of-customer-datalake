/**
 * @fileoverview Tests for checkedSubmit: a problem is shown and nothing is sent; a send runs under the busy flag; a
 * failure's text is shown unless the caller handled it.
 */
import { describe, it, expect, vi } from 'vitest'
import { checkedSubmit } from './checkedSubmit'

function spies() {
  return { setError: vi.fn<(message: string) => void>(), setBusy: vi.fn<(busy: boolean) => void>() }
}

describe('checkedSubmit', () => {
  it('shows the problem and sends nothing', async () => {
    const { setError, setBusy } = spies()
    const send = vi.fn(() => Promise.resolve())
    await checkedSubmit({ problem: 'Too short', setError, setBusy, send, failure: () => 'x' })
    expect(setError).toHaveBeenCalledWith('Too short')
    expect(send).not.toHaveBeenCalled()
    expect(setBusy).not.toHaveBeenCalled()
  })

  it('sends under the busy flag and shows no error on success', async () => {
    const { setError, setBusy } = spies()
    await checkedSubmit({ problem: null, setError, setBusy, send: () => Promise.resolve(), failure: () => 'x' })
    expect(setBusy.mock.calls).toStrictEqual([[true], [false]])
    expect(setError).not.toHaveBeenCalled()
  })

  it("shows a failure's text, and nothing when the caller handled it", async () => {
    const { setError, setBusy } = spies()
    const send = () => Promise.reject(new Error('boom'))
    await checkedSubmit({ problem: null, setError, setBusy, send, failure: (err) => (err instanceof Error ? err.message : '') })
    await checkedSubmit({ problem: null, setError, setBusy, send, failure: () => null })
    expect(setError.mock.calls).toStrictEqual([['boom']])
    expect(setBusy).toHaveBeenLastCalledWith(false)
  })
})
