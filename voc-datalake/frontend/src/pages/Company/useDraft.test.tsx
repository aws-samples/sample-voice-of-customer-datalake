/**
 * @fileoverview The Company sections' edit draft: the server value shows (and follows refetches) until the first
 * edit; an edit is a change only when what Save sends differs; `reset` shows the saved value again. Under the shared
 * unsaved-changes guard a clean draft leaves at once, Save runs the section's save first and Discard drops the draft.
 */
import { describe, it, expect, vi } from 'vitest'
import { useState } from 'react'
import { act, render, renderHook, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { TestRouter } from '@test/TestRouter'
import { unsavedChangesButton } from '@test/unsavedChangesDialog'
import { useDraft, useDraftGuard } from './useDraft'

type Rows = readonly string[]

const withoutBlanks = (rows: Rows): Rows => rows.filter((row) => row.trim() !== '')

function renderDraft(server: Rows = ['Example Air']) {
  return renderHook(({ saved }: { saved: Rows }) => useDraft(saved, withoutBlanks), { initialProps: { saved: server } })
}

describe('useDraft', () => {
  it('shows the server value, and follows a refetch, until the first edit', () => {
    const { result, rerender } = renderDraft()
    rerender({ saved: ['Example Air', 'Example Rail'] })
    expect([result.current.value, result.current.dirty]).toStrictEqual([['Example Air', 'Example Rail'], false])
  })

  it('is dirty once an edit changes what Save would send', () => {
    const { result } = renderDraft()
    act(() => { result.current.update((rows) => [...rows, 'Example Rail']) })
    expect([result.current.value, result.current.dirty]).toStrictEqual([['Example Air', 'Example Rail'], true])
  })

  it('is not dirty for a blank row the save would drop', () => {
    const { result } = renderDraft()
    act(() => { result.current.update((rows) => [...rows, '  ']) })
    expect([result.current.value, result.current.dirty]).toStrictEqual([['Example Air', '  '], false])
  })

  it('builds each edit on the one before, never on a stale value', () => {
    const { result } = renderDraft([])
    act(() => {
      result.current.update((rows) => [...rows, 'first'])
      result.current.update((rows) => [...rows, 'second'])
    })
    expect(result.current.value).toStrictEqual(['first', 'second'])
  })

  it('shows the saved value again after reset', () => {
    const { result } = renderDraft()
    act(() => { result.current.update(() => ['Changed']) })
    act(() => { result.current.reset() })
    expect([result.current.value, result.current.dirty]).toStrictEqual([['Example Air'], false])
  })
})

/** A one-value editor under the guard: Edit makes it dirty, Leave asks the guard before it leaves. */
function GuardedEditor({ save }: Readonly<{ save: () => Promise<unknown> }>) {
  const draft = useDraft('Saved text')
  const guard = useDraftGuard({ dirty: draft.dirty, reset: draft.reset, save })
  const [left, setLeft] = useState(false)
  return (
    <div>
      <p>Value: {draft.value}</p>
      <button type="button" onClick={() => draft.update(() => 'Edited text')}>Edit</button>
      <button type="button" onClick={() => guard.requestLeave(() => setLeft(true))}>Leave</button>
      {left ? <p>Left the editor</p> : null}
      {guard.dialog}
    </div>
  )
}

function renderGuarded() {
  const save = vi.fn<() => Promise<unknown>>(() => Promise.resolve())
  render(<TestRouter><GuardedEditor save={save} /></TestRouter>)
  return { save, user: userEvent.setup() }
}

async function editThenLeave(user: ReturnType<typeof userEvent.setup>) {
  await user.click(screen.getByRole('button', { name: 'Edit' }))
  await user.click(screen.getByRole('button', { name: 'Leave' }))
}

describe('useDraftGuard', () => {
  it('leaves at once while the draft is clean', async () => {
    const { user } = renderGuarded()
    await user.click(screen.getByRole('button', { name: 'Leave' }))
    expect(screen.getByText('Left the editor')).toBeInTheDocument()
    expect(screen.queryByRole('dialog', { name: 'Unsaved changes' })).not.toBeInTheDocument()
  })

  it("runs the section's save, then leaves, when Save is chosen", async () => {
    const { save, user } = renderGuarded()
    await editThenLeave(user)
    await user.click(await unsavedChangesButton('save'))
    expect(await screen.findByText('Left the editor')).toBeInTheDocument()
    expect(save).toHaveBeenCalledWith()
  })

  it('drops the draft, then leaves, when Discard is chosen', async () => {
    const { save, user } = renderGuarded()
    await editThenLeave(user)
    await user.click(await unsavedChangesButton('discard'))
    expect(await screen.findByText('Left the editor')).toBeInTheDocument()
    expect(screen.getByText('Value: Saved text')).toBeInTheDocument()
    expect(save).not.toHaveBeenCalled()
  })
})
