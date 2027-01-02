/**
 * @fileoverview (8.00.00, G251) One change to a connection's benchmark case (api/engineeringBenchCasesApi.ts): on
 * success the connection's cases are read again; a 409 (the case moved since the screen read it, its one 409) reads them
 * again too and says so; any other refusal is said in the server's words.
 *
 * @module pages/Agents/useBenchCaseChange
 */
import { useQueryClient } from '@tanstack/react-query'
import { engineeringBenchCasesApi, engineeringBenchCasesKeys } from '../../api/engineeringBenchCasesApi'
import { ApiError } from '../../lib/errors'
import { useCurationWrite } from './useCurationWrite'
import type { BenchCaseChange } from '../../api/engineeringBenchCasesApi'

/** Any 409: the case's only one says it moved since the screen read it. */
const isConflict = (error: unknown): boolean => error instanceof ApiError && error.status === 409

export function useBenchCaseChange(connection: string, onDone: () => void) {
  const queryClient = useQueryClient()
  return useCurationWrite({
    write: ({ caseId, change }: { caseId: string; change: BenchCaseChange }) =>
      engineeringBenchCasesApi.save(connection, caseId, change),
    reload: () => queryClient.invalidateQueries({ queryKey: engineeringBenchCasesKeys.list(connection) }),
    isChanged: isConflict,
    onDone,
  })
}
