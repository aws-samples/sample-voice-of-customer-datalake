/**
 * @fileoverview The knowledge review rendered on its fetch routes, for the review's tests: the component is passed
 * in, since each test imports it after mocking the API client.
 */
import type { ComponentType } from 'react'
import { renderWithQueryClient } from './query-client'
import { TestRouter } from './TestRouter'
import { routeFetchApi, type RouteHandler } from './fetchApiRoutes'

/** Render the review of the `storefront` connection; a path the routes do not name answers 500. */
export function renderKnowledgeReview(Review: ComponentType<{ connection: string }>,
  routes: Record<string, RouteHandler>): void {
  routeFetchApi(routes, { missStatus: 500 })
  renderWithQueryClient(<TestRouter><Review connection="storefront" /></TestRouter>)
}
