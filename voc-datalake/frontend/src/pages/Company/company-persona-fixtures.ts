/**
 * @fileoverview Test-only fixtures shared by the company persona specs.
 */
import type { ProjectPersona } from '../../api/projectTypes'
import type { RouteHandler } from '@test/fetchApiRoutes'

/** The one persona in the company library. */
export const FARAH: ProjectPersona = {
  persona_id: 'cpersona_1', name: 'Frequent-Flyer Farah', tagline: 'Books Example Air every month',
  created_at: '2026-10-01T00:00:00Z', research_notes: [],
}

/** Routes for an editable library holding only FARAH and no jobs, plus the test's own ``extra`` routes. */
export function editableLibraryRoutes(extra: Record<string, RouteHandler>): Record<string, RouteHandler> {
  return {
    'GET /company-personas': () => ({ personas: [FARAH], can_edit: true }),
    'GET /company-personas/jobs': () => ({ jobs: [] }),
    ...extra,
  }
}
