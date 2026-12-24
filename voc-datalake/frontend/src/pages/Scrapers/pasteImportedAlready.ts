/**
 * @fileoverview A paste confirmed once already (7.184.00): `POST /scrapers/manual/confirm` answers 409
 * `paste_imported` with the first import's `imported` (its queued reviews and when, from the job's own row), for a
 * second click or a retry after a lost answer. What the `ManualImportAlready` notice shows of it.
 *
 * @module pages/Scrapers/pasteImportedAlready
 */
import { apiErrorCode, ApiError } from '../../lib/errors'

/** The first import of a paste confirmed again: its queued reviews and when (null: the answer did not say). */
export interface AlreadyImported {
  readonly imported: number | null
  readonly at: string | null
}

/** The first import an error names, when it is the 409 of a paste imported already; null for any other error. */
export function alreadyImportedOf(error: unknown): AlreadyImported | null {
  if (apiErrorCode(error) !== 'paste_imported') return null
  const first = error instanceof ApiError ? error.imported : undefined
  return first === undefined ? { imported: null, at: null } : { imported: first.count, at: first.at || null }
}
