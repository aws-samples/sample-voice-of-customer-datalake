/**
 * @fileoverview Why the server refused an MCP credential's project pin (3h-S9, shared/mcp_workspace_pin.py
 * `require_pin`), for the two pages that make one: the Connect page's mint and the OAuth consent's approval. Read by
 * the body's `code`, never the sentence:
 *
 * - `elsewhere`: the 400 carrying `pin_elsewhere` (`PIN_ELSEWHERE_CODE`), a project its maker can view that lives in
 *   another workspace or the deployment;
 * - `notFound`: the 404 carrying `pin_not_found` (`PIN_NOT_FOUND_CODE`), the one answer for a missing project and one
 *   out of sight (so nobody learns a project exists). The workspace's own 404, raised before any pin, carries none.
 *
 * @module pages/Connect/pinRefusal
 */
import { ApiError } from '../../lib/errors'

/** shared/mcp_workspace_pin.py `PIN_ELSEWHERE_CODE` and `PIN_NOT_FOUND_CODE`. */
const PIN_ELSEWHERE_CODE = 'pin_elsewhere'
const PIN_NOT_FOUND_CODE = 'pin_not_found'

export type PinRefusal = 'elsewhere' | 'notFound'

/** The pin refusal `error` is, or null when it is none. */
export function pinRefusalOf(error: unknown): PinRefusal | null {
  if (!(error instanceof ApiError)) return null
  if (error.status === 400 && error.code === PIN_ELSEWHERE_CODE) return 'elsewhere'
  if (error.status === 404 && error.code === PIN_NOT_FOUND_CODE) return 'notFound'
  return null
}
