/**
 * @fileoverview The server's refusal of a deployment write made from a workspace that still shares the deployment's
 * data (lambda/shared/project_request_scope.py `refuse_deployment_write_in_workspace`, code
 * `shared_until_switched_on`), as a fetch Response, and the start of the translated sentence each write's error text
 * shows for it (common.json `workspaces.sharedUntilSwitched`).
 *
 * @module test/sharedUntilSwitchedRefusal
 */

/** A fresh Response of the refusal (a Response's body is read once). */
export function sharedUntilSwitchedRefusal(): Response {
  return new Response(JSON.stringify({ success: false, error: 'Projects, people and agents are shared…',
    code: 'shared_until_switched_on' }), { status: 400, headers: { 'Content-Type': 'application/json' } })
}

/** The translated sentence's start, which the error text shows instead of the server's own words. */
export const SHARED_UNTIL_SWITCHED_TEXT =
  /^Projects, people and agents are shared across the deployment until workspaces are switched on: do this/
