/**
 * @fileoverview (8.00.00, G251) One change to a connection's benchmark case (api/engineeringBenchCasesApi.ts): on
 * success the connection's cases are read again; a 409 (the case moved since the screen read it, its one 409) reads them
 * again too and says so; any other refusal is said in the server's words.
 *
 * @module pages/Agents/useBenchCaseChange
 */
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { engineeringBenchCasesApi, engineeringBenchCasesKeys } from '../../api/engineeringBenchCasesApi'
import { ApiError } from '../../lib/errors'
import type { BenchCaseChange } from '../../api/engineeringBenchCasesApi'
import type { ActionFailure } from './useSkillAction'

const isChanged = (error: unknown): boolean => error instanceof ApiError && error.status === 409

export function useBenchCaseChange(connection: string, onDone: () => void) {
  const queryClient = useQueryClient()
  const reload = () => queryClient.invalidateQueries({ queryKey: engineeringBenchCasesKeys.list(connection) })
  const mutation = useMutation({
    mutationFn: ({ caseId, change }: { caseId: string; change: BenchCaseChange }) =>
      engineeringBenchCasesApi.save(connection, caseId, change),
    onSuccess: async () => {
      await reload()
      onDone()
    },
    onError: async (error) => {
      if (isChanged(error)) await reload()
    },
  })
  return { run: mutation.mutate, pending: mutation.isPending, failure: failureOf(mutation.error) }
}

function failureOf(error: Error | null): ActionFailure {
  if (error === null) return null
  return isChanged(error) ? { kind: 'changed' } : { kind: 'refused', message: error.message }
}
