/**
 * @fileoverview The `projectsApi` and `scrapersApi` doubles the approval-executor specs share.
 *
 * Wire both modules to it in a spec:
 *
 *   vi.mock('../../api/projectsApi', () => import('../../test/approvalProjectApis'))
 *   vi.mock('../../api/scrapersApi', () => import('../../test/approvalProjectApis'))
 *
 * and import `projectsApiMock` / `scrapersApiMock` from here to stub and assert. The factory's dynamic import and
 * the spec's static import resolve to the same module, so they are the same `vi.fn()` handles.
 */
import { vi } from 'vitest'

export const projectsApiMock = {
  createProject: vi.fn(),
  updateDocument: vi.fn<(projectId: string, documentId: string, body: Record<string, unknown>) => Promise<unknown>>(),
  createDocument: vi.fn(),
  deleteDocument: vi.fn(),
  updatePersona: vi.fn(),
  addPersonaNote: vi.fn(),
  updateProject: vi.fn(),
  updateProductContext: vi.fn(),
  runResearch: vi.fn(),
  generateDocument: vi.fn(),
  generatePersonas: vi.fn(),
  mergeDocuments: vi.fn(),
  getProject: vi.fn(),
}

export const scrapersApiMock = { runScraper: vi.fn() }

export { projectsApiMock as projectsApi, scrapersApiMock as scrapersApi }
