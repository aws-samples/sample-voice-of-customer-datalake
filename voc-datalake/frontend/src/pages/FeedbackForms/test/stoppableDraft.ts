/**
 * A draft request that never answers and fails with an AbortError once it is stopped (StopDraftButton); every signal
 * it was given is kept, so a spec can see that Stop aborted it.
 */
import { screen } from '@testing-library/react'
import type { UserEvent } from '@testing-library/user-event'
import { expect } from 'vitest'
import type { DraftAnswer, DraftRequest } from '../../../api/feedbackFormsV2Api'

export function stoppableDraft(signals: AbortSignal[]): (request: DraftRequest, signal?: AbortSignal) => Promise<DraftAnswer> {
  return (_request, signal) => new Promise((_resolve, reject) => {
    if (signal !== undefined) signals.push(signal)
    signal?.addEventListener('abort', () => reject(new DOMException('Aborted', 'AbortError')))
  })
}

/** Press Stop, confirm with Stop drafting, and check the one draft request given `signals` was aborted. */
export async function stopDrafting(user: UserEvent, signals: readonly AbortSignal[]): Promise<void> {
  await user.click(screen.getByRole('button', { name: 'Stop' }))
  await user.click(screen.getByRole('button', { name: 'Stop drafting' }))
  expect(signals.map((signal) => signal.aborted)).toStrictEqual([true])
}
