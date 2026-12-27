/**
 * @fileoverview One write of the engineering curation screens (a skill version's action, a benchmark case's change):
 * on success the screen's reads are read again, then `onDone`; a refusal saying what the screen showed moved reads
 * them again too and says so; any other refusal is said in the server's words.
 *
 * @module pages/Agents/useCurationWrite
 */
import { useMutation } from '@tanstack/react-query'

/** How an action failed: it changed meanwhile (reloaded), or another refusal with the server's words. */
export type ActionFailure = { kind: 'changed' } | { kind: 'refused'; message: string } | null

interface CurationWrite<V> {
  /** The write itself. */
  write: (variables: V) => Promise<unknown>
  /** Read the screen's data again. */
  reload: () => Promise<unknown>
  /** Whether a refusal says what the screen showed moved before the write. */
  isChanged: (error: unknown) => boolean
  onDone: () => void
}

export function useCurationWrite<V>({ write, reload, isChanged, onDone }: CurationWrite<V>) {
  const mutation = useMutation({
    mutationFn: write,
    onSuccess: async () => {
      await reload()
      onDone()
    },
    onError: async (error) => {
      if (isChanged(error)) await reload()
    },
  })
  return { run: mutation.mutate, pending: mutation.isPending, failure: failureOf(mutation.error, isChanged) }
}

function failureOf(error: Error | null, isChanged: (error: unknown) => boolean): ActionFailure {
  if (error === null) return null
  return isChanged(error) ? { kind: 'changed' } : { kind: 'refused', message: error.message }
}
