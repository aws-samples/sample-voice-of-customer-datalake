/**
 * @fileoverview A form's submit in one shape: its check first (the problem shown, nothing sent), then the call under
 * the busy flag, and its failure's text shown (Login's steps, Account → Change password).
 * @module utils/checkedSubmit
 */

interface CheckedSubmit {
  /** What the check found, or null to send. */
  readonly problem: string | null
  readonly setError: (message: string) => void
  readonly setBusy: (busy: boolean) => void
  /** The call and what follows its success. */
  readonly send: () => Promise<void>
  /** The failure's text, or null when the caller handled it (a sign-in challenge followed). */
  readonly failure: (err: unknown) => string | null
}

/** Run `send` once `problem` is null (the module comment). */
export async function checkedSubmit({ problem, setError, setBusy, send, failure }: CheckedSubmit): Promise<void> {
  if (problem !== null) {
    setError(problem)
    return
  }
  setBusy(true)
  try {
    await send()
  } catch (err: unknown) {
    const message = failure(err)
    if (message !== null) setError(message)
  } finally {
    setBusy(false)
  }
}
