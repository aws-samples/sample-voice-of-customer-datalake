/**
 * @fileoverview "Start from a template" then Save (7.149.00's fold-in): the copy the library creates keeps the
 * template's own budget and inputs, as the server's template has them, for each default engineering flow (the
 * Understand template among them: its run is budgeted, and its repository input is asked at its start; the Tenets
 * template asks for no inputs, and its copy sends none). One case per template.
 */
import { assert, describe, it, expect, vi, beforeEach } from 'vitest'
import { screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { RouterProvider, createMemoryRouter } from 'react-router-dom'
import { renderWithQueryClient } from '@test/query-client'
import { adminFlag, resetFetchApi, routeFetchApi as route, stubResizeObserverForSuite } from '@test/fetchApiRoutes'
import { workflowView } from '@test/workflowFixtures'
import { findEngineeringTemplate } from '../../api/engineeringTemplates'
import { flows } from '../../../../templates/orchestration/bundle.json'

vi.mock('../../api/client', () => import('@test/fetchApiRoutes').then((m) => m.fetchApiClientModule()))
vi.mock('../../store/authStore', async (importOriginal) =>
  (await import('@test/fetchApiRoutes')).authStoreWithOriginal(importOriginal))
vi.mock('../../runtimeConfig', (importOriginal) =>
  import('@test/engineeringModule').then((m) => m.runtimeConfigModule(importOriginal)))
const { engineeringModule: engineering } = await import('@test/engineeringModule')

const { default: WorkflowPage } = await import('./WorkflowPage')
const { default: WorkflowTemplatePage } = await import('./WorkflowTemplatePage')

stubResizeObserverForSuite()

beforeEach(() => {
  resetFetchApi()
  adminFlag.isAdmin = true
  engineering.available = true
})

/** A mapping's own fields, read without a schema that could drop one the server keeps. */
function fieldsOf(value: unknown): Record<string, unknown> {
  return typeof value === 'object' && value !== null ? Object.fromEntries(Object.entries(value)) : {}
}

describe('Start from a template, then Save', () => {
  it.each(flows.map((flow) => flow.template_id))('keeps the %s template\'s budget and inputs', async (templateId) => {
    const template = findEngineeringTemplate(templateId)
    assert(template !== undefined, `no ${templateId} template`)
    const created = workflowView(1, template.definition, { workflow_id: 'wf_new', kind: 'engineering' })
    const create = vi.fn((_body: unknown) => created)
    route({
      'POST /workflows/validate': () => ({ valid: true, errors: [] }),
      'GET /workflows/templates': () => ({ items: flows, count: flows.length }),
      'POST /workflows': create,
      'GET /workflows/wf_new': () => created,
    })
    const router = createMemoryRouter([
      { path: '/agents/workflows/:workflowId', element: <WorkflowPage /> },
      { path: '/agents/workflows/templates/:templateId', element: <WorkflowTemplatePage /> },
    ], { initialEntries: [`/agents/workflows/templates/${templateId}`] })
    renderWithQueryClient(<RouterProvider router={router} />)
    await userEvent.click(await screen.findByRole('button', { name: 'Save' }))
    await waitFor(() => expect(create).toHaveBeenCalledTimes(1))
    const sent = fieldsOf(fieldsOf(create.mock.calls[0]?.[0]).definition)
    const expected = fieldsOf(template.definition)
    expect(expected.budget).toBeDefined()
    expect([sent.budget, sent.inputs]).toStrictEqual([expected.budget, expected.inputs])
  })
})
