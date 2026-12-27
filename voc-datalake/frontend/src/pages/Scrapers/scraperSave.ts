/**
 * @fileoverview The write rules of a scraper saved from its editor (`POST /scrapers`, docs/scrapers.md → Write rules).
 *
 * Since 8.00.00 the API takes no save without a `mode`: a new scraper (the editor opened from New Source, no scraper
 * being edited) is a create, refused 409 when its id exists; an edit is an update of the scraper it was opened on,
 * stale-checked by the `etag` that scraper was read with (409 when someone changed it meanwhile).
 * @module pages/Scrapers/scraperSave
 */
import type { ConfigWriteRules, ScraperConfig } from '../../api/types'

/** The rules of a save from the editor: `editing` is the scraper it was opened on (null for a new one). */
export function scraperWriteRules(editing: ScraperConfig | null): ConfigWriteRules {
  if (editing === null) return { mode: 'create' }
  return editing.etag === undefined ? { mode: 'update' } : { mode: 'update', base_etag: editing.etag }
}
