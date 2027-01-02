/**
 * @fileoverview Whether the app knows its API (a read waits until it does).
 *
 * @module store/useApiConfigured
 */
import { useConfigStore } from './configStore'

/** True once the API endpoint is configured. */
export function useApiConfigured(): boolean {
  return useConfigStore((s) => s.config.apiEndpoint) !== ''
}
