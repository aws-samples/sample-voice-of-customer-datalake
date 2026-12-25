// Connect page mocks (docs/mcp.md): personal tokens for the global MCP
// endpoint, in the lambda/api/mcp_tokens_handler.py wire shapes. Stateful for the
// life of the mock process. The mock caller is an admin, so a write token is
// offered agents_run; start with MOCK_AGENTS_NON_ADMIN=1 to see the non-admin form.
// Wired into mock-server.js by handleParameterizedExtras.

import { randomBytes } from 'node:crypto';

import { credentialStatus, isoIn } from './mock-credentials.js';
import { mockOAuthSummary } from './mock-oauth.js';
import { isPlatformAdmin, named, resolve, resolving, workspaceHome } from './mock-workspaces.js';

// A credential made inside a workspace (3h-S9, lambda/shared/mcp_workspace_pin.py `pinned_context`, `require_pin`; the
// pin rule once the flip is modelled, `PUT /__mock/workspaces {"resolve": true}`, the deployment's before it): a
// platform admin who is not a member is refused (403 `NOT_A_MEMBER`); a project of that workspace pins; a project that
// lives elsewhere and that the caller can view there (another workspace they are a member of, or the deployment: the
// mock caller views every deployment project) is refused by name, 400 with `PIN_ELSEWHERE`'s text and its `code`;
// anything else is the one 404 a missing project gets. The outcomes are held to the server's by
// lambda/shared/test/fixtures/mcp-pin-outcomes.json (scripts/mock-connect-pin.test.mjs).
export const PIN_ELSEWHERE = 'That project is not in this workspace: make the credential where the project is, or pin a project of this workspace';
export const NOT_A_MEMBER = 'Only a member of an existing workspace can create a token or approve a sign-in for it: open the workspace from your list and add yourself as a member first';
const PIN_ELSEWHERE_CODE = 'pin_elsewhere';
const PIN_NOT_FOUND_CODE = 'pin_not_found';
const PROJECT_NOT_FOUND = 'Project not found';

const PIN_NOT_FOUND = [404, { success: false, error: PROJECT_NOT_FOUND, code: PIN_NOT_FOUND_CODE }];

/** The refusal of `pin` in the deployment (the mock caller views every deployment project), or null when it pins. */
const deploymentPinRefusal = (pin, shared) => (!pin || Object.hasOwn(shared.mockProjectDetails, pin) ? null : PIN_NOT_FOUND);

/** The refusal of `pin` for a credential made in `workspace`, or null when it pins (as `require_pin`). Before the
 *  flip (`resolving()` off, as on a deployment today) the pin is the deployment's, as before 3h-S9. */
function pinRefusal(pin, workspace, shared) {
  if (!pin) return null;
  if (!resolving()) return deploymentPinRefusal(pin, shared);
  const home = workspaceHome(pin, shared);
  if (home?.workspace.id === workspace.id) return null;
  const viewableElsewhere = home === null ? Object.hasOwn(shared.mockProjectDetails, pin) : home.canView;
  if (viewableElsewhere) return [400, { success: false, error: PIN_ELSEWHERE, code: PIN_ELSEWHERE_CODE }];
  return PIN_NOT_FOUND;
}

/** A mint's answer: inside the workspace X-Workspace-Id names, its pin checked there; with no header, the
 *  deployment's mint as before. As `pinned_context`, a platform admin is never let in as one: wherever they are not
 *  a member (a workspace they are not in, or none by that id) the answer is 403 `NOT_A_MEMBER`; anyone else gets the
 *  resolution's own refusal. */
function mintIn(req, body, shared) {
  if (!named(req)) return mint(body, null, () => deploymentPinRefusal(body?.project_id, shared));
  const resolved = resolve(req, shared);
  const notMember = resolved.platformAdmin || (resolved.refusal?.[0] === 404 && isPlatformAdmin(shared));
  if (notMember) return [403, { success: false, error: NOT_A_MEMBER }];
  if (resolved.refusal) return [resolved.refusal[0], { success: false, error: resolved.refusal[1] }];
  return mint(body, resolved.workspace.id, () => pinRefusal(body?.project_id, resolved.workspace, shared));
}

const CONNECT_ADMIN = process.env.MOCK_AGENTS_NON_ADMIN !== '1';
const TOKEN_ROUTE = /^\/connect\/tokens(?:\/([^/]+))?$/;
/** `n` lowercase hex characters (n even), the shape of the real token parts. */
const hex = (n) => randomBytes(n / 2).toString('hex');

const tokens = [
  {
    token_id: 'tok_0a1b2c3d4e5f6a7b', name: 'Kiro on my laptop', scope: 'write', project_id: null,
    created_at: isoIn(-12), expires_at: isoIn(18), last_used_at: isoIn(-1), revoked_at: null,
    can_run_agents: CONNECT_ADMIN,
  },
  // Sparse legacy-shaped row (no scope, no status): keeps the Zod defaults exercised.
  { token_id: 'tok_9f8e7d6c5b4a3f2e', name: 'Old Copilot', created_at: isoIn(-60), expires_at: isoIn(-30) },
];
const audits = new Map([
  ['tok_0a1b2c3d4e5f6a7b', [
    { tool: 'feedback_search', at: isoIn(-1), project_id: null, outcome: 'ok' },
    { tool: 'documents_create', at: isoIn(-1.1), project_id: 'proj_1', outcome: 'ok' },
    { tool: 'agents_run', at: isoIn(-2), project_id: null, outcome: 'denied' },
  ]],
]);

const view = (token) => ({ ...token, status: credentialStatus(token) });
// MOCK_TOKEN_MINTING=0 shows the Connect page of a deployment with -c mcpTokenMinting=false.
const MINTING_ENABLED = process.env.MOCK_TOKEN_MINTING !== '0';

/** A mint in `workspaceId` (null: the deployment's): its name, scope and lifetime checked first, then its pin
 *  (`refusePin`), in the server's order (api/mcp_tokens_handler.py). */
function mint(body, workspaceId, refusePin) {
  const name = typeof body?.name === 'string' ? body.name.trim() : '';
  if (!name) return [400, { success: false, error: 'name is required' }];
  if (body.scope !== 'read' && body.scope !== 'write') {
    return [400, { success: false, error: 'scope is required and must be one of: read, write' }];
  }
  const days = body.expires_in_days ?? 30;
  if (!Number.isInteger(days) || days < 1 || days > 90) {
    return [400, { success: false, error: 'expires_in_days must be an integer between 1 and 90' }];
  }
  const refusal = refusePin();
  if (refusal) return refusal;
  const token = {
    token_id: `tok_${hex(16)}`, name, scope: body.scope, project_id: body.project_id || null,
    created_at: new Date().toISOString(), expires_at: isoIn(days), last_used_at: null, revoked_at: null,
    can_run_agents: CONNECT_ADMIN && body.scope === 'write',
    workspace_id: workspaceId,
  };
  tokens.unshift(token);
  return [200, { token: `voc_${token.token_id}_${hex(64)}`, ...view(token) }];
}

function routeConnect(req, tokenId, body, shared) {
  const { method } = req;
  if (!tokenId) {
    if (method === 'GET') {
      return [200, {
        tokens: tokens.map(view), endpoint_path: '/mcp/global', can_mint_agent_runner: CONNECT_ADMIN,
        limits: { default_expiry_days: 30, max_expiry_days: 90, max_active_tokens: 20 },
        minting_enabled: MINTING_ENABLED, oauth: mockOAuthSummary(),
      }];
    }
    if (method === 'POST' && !MINTING_ENABLED) {
      return [403, { success: false, error: 'Minting MCP tokens is turned off on this deployment; sign in with OAuth instead' }];
    }
    return method === 'POST' ? mintIn(req, body, shared) : null;
  }
  const token = tokens.find((t) => t.token_id === tokenId);
  if (!token) return [404, { success: false, error: 'Token not found' }];
  if (method === 'DELETE') {
    token.revoked_at ??= new Date().toISOString();
    return [200, { token: view(token) }];
  }
  if (method === 'GET') return [200, { token: view(token), events: audits.get(tokenId) ?? [], next_cursor: null }];
  return null;
}

/** Handle `/connect/tokens[/{id}]`; returns true when the request was taken. */
export function handleConnectRoutes(req, res, url, send, collectJson, shared) {
  const match = url.pathname.match(TOKEN_ROUTE);
  if (!match) return false;
  collectJson(req, res, (body) => {
    const result = routeConnect(req, match[1], body, shared) ?? [405, { success: false, error: 'Method not allowed' }];
    send(result[0], result[1]);
  });
  return true;
}
