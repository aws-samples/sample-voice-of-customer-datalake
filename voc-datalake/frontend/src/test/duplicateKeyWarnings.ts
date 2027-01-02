import { vi } from 'vitest'

/**
 * React's duplicate list key warnings (a console.error naming "the same key") logged while `run` runs: console.error
 * is silenced for it and restored after, even when `run` throws.
 */
export function duplicateKeyWarnings(run: () => void): unknown[][] {
  const errors = vi.spyOn(console, 'error').mockImplementation(() => undefined)
  try {
    run()
    return errors.mock.calls.filter((call) => call.some((part) => String(part).includes('same key')))
  } finally {
    errors.mockRestore()
  }
}
