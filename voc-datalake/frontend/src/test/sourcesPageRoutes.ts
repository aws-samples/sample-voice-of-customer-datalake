/**
 * The Sources page's routes besides the profiles, for the Sources editor's tests: the platform's retention windows
 * (7.133.00, projects 3h-M0c: the GET answers `windows`, by default the fixtures' support_tickets window saved before
 * 6.00.00, so with no basis, on a row the upgrade step has finished; the PUT echoes what it is sent), the dimensions,
 * no erasure job and no scraper. A test overrides any of them by naming it after the spread.
 */
import { dimensionsWire } from './dimensionFixtures'
import type { RouteHandler } from './fetchApiRoutes'

/** The fixtures' support_tickets window as the platform row holds it. */
const SUPPORT_WINDOW = { windows: [{ id: 'support_tickets', retention_days: 365, retention_legal_basis: null }], state: 'stripped' }

export function sourcesPageRoutes(windows: RouteHandler = () => SUPPORT_WINDOW): Record<string, RouteHandler> {
  return {
    'GET /settings/retention-windows': windows,
    'PUT /settings/retention-windows': (body) => body,
    'GET /settings/dimensions': () => dimensionsWire,
    'GET /settings/erasure': () => ({ jobs: [] }),
    'GET /scrapers': () => ({ scrapers: [] }),
    // The move, read again before an erasure starts (7.613.00: erasureScope.ts readMoveAgain): not moved.
    'GET /me/workspaces': () => ({ workspaces: [] }),
  }
}
