/**
 * @fileoverview What the Agents → Automations specs share: the page's routes with no assistant plan, the storefront
 * repository connected through the deployment's GitHub App, and an engineering automation's issue trigger and repository.
 */
import { routeFetchApi } from './fetchApiRoutes'
import type { RouteHandler } from './fetchApiRoutes'

/** No assistant plan: the Agents page's own read of its plans. */
const NO_PLANS: Record<string, RouteHandler> = { 'GET /agents/plans?limit=20': () => ({ plans: [] }) }

/** The Agents page's routes: `routes`, no plan, and a 500 for anything else. */
export function routeAgentsPage(routes: Record<string, RouteHandler>): void {
  routeFetchApi({ ...NO_PLANS, ...routes }, { missStatus: 500 })
}

/** `example-org/storefront`, connected through the GitHub App. */
export const STOREFRONT_CONNECTION = {
  connection_id: 'storefront', host: 'github', repository: 'example-org/storefront', default_branch: 'main',
  credential: { kind: 'app', set: true, app_id: null, installation_id: null, expires_at: null }, version: 1,
}

/** An engineering automation's GitHub issue trigger (label `voc-agent`) and its repository, a Python bug fixer's. */
export const ISSUE_AUTOMATION_FIELDS = {
  triggers: [{ kind: 'github_issue', label: 'voc-agent', trusted_authors: false, lookback_days: 7 }],
  engineering: { connection: 'storefront', language: 'python', feedback_type: 'bug' },
}
