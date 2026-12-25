// Workspaces mock, in the wire shapes of lambda/api/workspaces_handler.py (docs/multi-workspace.md):
//   GET  /me/workspaces                          → {workspaces: [{id, name, slug, role}]}, by name
//   GET  /me/workspaces/current                  → {workspace: {id, name, slug, role, platform_admin, trial, playbook}}
//        for X-Workspace-Id (`trial` and `playbook`, 7.71.00: mock-trials.js)
//   PUT  /me/workspaces/current                  {name} → the same answer, renamed (the workspace's admins; the slug
//        stays): 400 for a name of 0 or over 80 characters once trimmed, or with a control character (workspace_rename.py)
//   GET  /me/workspaces/current/members          → {members: [{sub, role, email, name, invited_by, joined_at}], next_cursor}
//   POST /me/workspaces/current/members          {email, role, playbook?} → 201 {member: {…, account: 'existing'|'created',
//        notified (an existing account: true the first time in a workspace, as with -c emailFrom; false again;
//        a created account: always false)}}
//   PUT  /me/workspaces/current/members/{sub}    {role} → {member: {sub, role}}
//   DELETE /me/workspaces/current/members/{sub}  → {removed: sub} (the caller's own sub: leave)
//   GET  /platform/workspaces                    → {workspaces: [{id, name, slug, status, created_at, trial}], next_cursor}
//   POST /platform/workspaces                    {name, slug, trial?} → 201 {workspace: {id, name, slug, role: 'admin', trial}}
//   POST /platform/workspaces/{ws}/trial/extend|convert   (mock-trials.js)
//   GET  /platform/costs                         (mock-costs.js, 7.83.00)
//   (the server's answers also carry `secret_status`, always 'ready' since decision 19, which the app does not read)
// The workspace routes answer 400 without X-Workspace-Id and one 404 for any workspace the caller cannot enter
// (never "exists"); the writes refuse as workspace_members.py does (403 for a non-admin, 409 for the last admin, a
// person already a member or an email spelt as another account's, 404 for a non-member). The /platform routes
// answer 403 unless the caller (mock-server.js MOCK_CALLER) is in `platform-admins` in the mock's users, which
// `PUT /users/{username}/platform-admin` (mock-server.js) grants and revokes.
//
// Default: the mock deployment has NO workspace, like every deployment before workspaces, so `npm run dev` and the
// other mock e2e specs open the app as before; creating one is refused until the switch is on. The dev switch
// sets the state afresh each time:
//   curl -X PUT localhost:3001/__mock/workspaces -d '{"enabled":true}'   (false: none again), then reload.
// With it on, the caller (admin-demo, a platform admin) is the admin of "Acme Outfitters" (acme, with a viewer)
// and an editor of "Juniper Trail Co." (juniper, whose admin is editor-demo). Unlike the
// server, which also lifts a platform admin who is a member below admin to admin, the mock lifts only a
// non-member (entering from the platform console), so the caller's own role shows in juniper.
// `{"enabled":true,"trial":"running"|"paused"}` (7.71.00) makes Acme Outfitters a trial in that state (mock-trials.js).
// `{"enabled":true,"member":"acme"}`: the same two workspaces, but the caller is a member of acme only and these
// routes treat them as no platform admin (no entry, and 403 on /platform), so juniper answers the one 404
// (e2e/tests/cross-workspace.spec.ts).
// `{"enabled":true,"required":true}` (7.309.00's first run; e2e/tests/workspace-first-run.spec.ts): a deployment
// born on workspaces, the projects' switch on. The same two workspaces with the caller a member of neither;
// `GET /me/workspaces` says `workspaces_required: true`, and `/projects` (the list and the create; the modules
// before this one serve the routes under it) refuses a request naming no workspace with the server's 409
// `workspace_required` (projects_handler.py `_request_scope_of`). A workspace's own projects answer inside it to its
// members, as with `resolve`; a platform admin who entered without being one gets the one 404 there (the list and
// the create), as from the server's projects seam. `"required":"refusal"`: only that 409 says so, the list does not
// (a list read before, or a server that does not say). With `"empty":true` the deployment has no workspace at all
// yet; with `"platformAdmin":false` these routes treat the caller as no platform admin (403 on /platform, no
// entry), as for `member`.
// Wired into mock-server.js by handleDomainModules; the dev-only /__mock/workspaces route is not an app route.

import { handleCostRoutes } from './mock-costs.js';
import { handleTrialRoutes, newTrial, switchTrial, trialSummary, trialView } from './mock-trials.js';

const CONTROL_ROUTE = '/__mock/workspaces';
const MEMBERS_ROUTE = '/me/workspaces/current/members';
const MEMBER_ROUTE = /^\/me\/workspaces\/current\/members\/([^/]+)$/;
const PLATFORM_ROUTE = '/platform/workspaces';

const ROLES = ['admin', 'editor', 'viewer'];
/** The role playbooks a member add may suggest (shared/playbooks.py ROLES). */
const PLAYBOOKS = ['product', 'scrum_master', 'qa', 'engineering'];
const PLATFORM_ADMIN_GROUP = 'platform-admins';
/** Default page size of the list routes (parse_limit); ?limit= takes 1 to 100. */
const DEFAULT_LIMIT = 25;
/** workspace_ids.py `WORKSPACE_SLUG` and RESERVED_WORKSPACE_SLUGS (`default` since 7.110.00). */
const SLUG = /^[a-z0-9][a-z0-9-]{1,38}[a-z0-9]$/;
const RESERVED_SLUGS = new Set(['admin', 'api', 'app', 'default', 'platform', 'www']);
const NAME_MAX = 80;

// The refusals' texts: workspace_members.py, workspace.py, platform_workspaces.py.
const NOT_FOUND = 'Workspace not found';
const MEMBER_NOT_FOUND = 'Member not found';
export const NOT_WORKSPACE_ADMIN = 'Workspace admin access required';
const LAST_ADMIN = 'A workspace needs an admin: make another member an admin first';
const ALREADY_MEMBER = 'That person is already a member of this workspace';
const EMAIL_ELSEWHERE = 'An account already uses this email under another spelling: add it as that account writes it';
const SLUG_TAKEN = 'That slug is taken: choose another';
const CONTROL_CHARACTER = /\p{Cc}/u;
const NOT_PLATFORM_ADMIN = 'Platform admin access required';

const ACME_ID = 'ws_01JCACME0000000000000000A1';
const JUNIPER_ID = 'ws_01JCJNPR0000000000000000J1';
/** The migration's default, with `withDefault` on a moved switch (7.606.00): its slug is `default`. */
const DEFAULT_ID = 'ws_01JCDEFA0000000000000000D1';
/** acme's one project of its own (a pin an MCP credential made in acme may name, mock-connect.js). */
export const ACME_PROJECT_ID = 'proj_acme_roadmap';
/** juniper's one project of its own: a pin of it made in acme lives elsewhere (mock-connect.js). */
export const JUNIPER_PROJECT_ID = 'proj_juniper_maps';
const DAY_MS = 86_400_000;

// `resolve`: the projects API's flip (3h-S12, shared/project_request_scope.py RESOLVE), off as on a deployment today;
// `PUT /__mock/workspaces {"enabled": true, "resolve": true}` models it (a workspace's own projects, its pin rule).
// `required`: a deployment born on workspaces (false, true or 'refusal'; see the header and `control`).
// `ownData`: every workspace switched to its own data (workspaces_handler.py deployment_shared false); only its agents
// are modelled (`ownDataWorkspace`, mock-server.js).
const state = {
  enabled: false, workspaces: [], created: 0, platformAdmin: true, resolve: false, required: false, moved: false,
  ownData: false,
};

/** The active workspace a request names while `ownData` is on, or null: its agents are its own (mock-server.js). */
export function ownDataWorkspace(req) {
  const header = req.headers['x-workspace-id'];
  if (!state.ownData || typeof header !== 'string') return null;
  return state.workspaces.find((workspace) => workspace.id === header && workspace.status === 'active') ?? null;
}

/**
 * Whether the mock deployment has moved into its default workspace (`moved: true` on the switch; the route split's
 * slice A): `GET /me/workspaces` then says `deployment_moved` with `workspaces_required`, an enable closes no breaker
 * (mock-sources.js), and an agents write naming no workspace is the 409 `workspace_required` (mock-server.js).
 */
export function isDeploymentMoved() {
  return state.moved;
}

/** The default workspace of a moved switch, the caller in it as `role` (`withDefault: true` is admin, or a role). */
function defaultFixture(callerSub, role) {
  return {
    id: DEFAULT_ID, name: 'Default', slug: 'default', status: 'active', created_at: daysAgo(40),
    members: [{ sub: callerSub, role, email: '', name: '', invited_by: '', joined_at: daysAgo(40) }], projects: [],
  };
}

/** The switch's workspaces before `adminEverywhere`: none while off, a born deployment's or the two fixtures, and
 *  default with `withDefault`. */
function seededWorkspaces(body, member, shared) {
  if (!body.enabled) return [];
  const switched = bornFixtures(body, shared) ?? switchFixtures(member, shared);
  if (body.withDefault === undefined) return switched;
  const role = body.withDefault === true ? 'admin' : body.withDefault;
  return [...switched, defaultFixture(shared.mockCaller.sub, role)];
}

/** Why a switch's `withDefault` cannot be taken, or null: it needs `moved`, and is true or a role. */
function withDefaultRefusal(body) {
  const { withDefault } = body;
  if (withDefault === undefined) return null;
  if (body.moved !== true) return 'withDefault needs moved: true';
  return withDefault === true || ['admin', 'editor', 'viewer'].includes(withDefault)
    ? null : 'withDefault must be true or a role (admin, editor, viewer)';
}

/** Whether the mock models the projects API's flip (see `state`). */
export const resolving = () => state.resolve;

/** project_request_scope.py WORKSPACE_REQUIRED and its code: a projects request naming no workspace, the switch on. */
export const WORKSPACE_REQUIRED = 'Projects are kept in workspaces on this deployment: open a workspace first.';
const WORKSPACE_REQUIRED_CODE = 'workspace_required';

const daysAgo = (days) => new Date(Date.now() - days * DAY_MS).toISOString();

/** The two fictional workspaces of the switch, with their members (the caller's sub from mock-server.js). */
function fixtures(callerSub, subOf) {
  const member = (sub, role, email, name, invitedBy, days) => ({ sub, role, email, name, invited_by: invitedBy, joined_at: daysAgo(days) });
  return [
    {
      id: ACME_ID, name: 'Acme Outfitters', slug: 'acme', status: 'active', created_at: daysAgo(30),
      members: [
        // The creator's row holds no email or name: the server fills them from Cognito, as the mock does below.
        member(callerSub, 'admin', '', '', '', 30),
        member(subOf('viewer-demo'), 'viewer', 'viewer@example.com', 'Vic Viewer', callerSub, 12),
      ],
      // The workspace's own projects, once the flip is modelled (`resolve`): `GET /projects` inside it lists these, and
      // an MCP credential made in it may pin them (3h-S9, mock-connect.js); every other project is the deployment's.
      projects: [{
        project_id: ACME_PROJECT_ID, name: 'Trail gear roadmap', description: 'What Acme builds next',
        status: 'active', created_at: daysAgo(25), updated_at: daysAgo(2), persona_count: 0, document_count: 0,
      }],
    },
    {
      id: JUNIPER_ID, name: 'Juniper Trail Co.', slug: 'juniper', status: 'active', created_at: daysAgo(20),
      members: [
        member(subOf('editor-demo'), 'admin', 'editor@example.com', 'Eddie Editor', '', 20),
        member(callerSub, 'editor', 'admin@example.com', 'Ada Admin', subOf('editor-demo'), 8),
      ],
      projects: [{
        project_id: JUNIPER_PROJECT_ID, name: 'Trail maps refresh', description: 'Juniper\'s map updates',
        status: 'active', created_at: daysAgo(15), updated_at: daysAgo(3), persona_count: 0, document_count: 0,
      }],
    },
  ];
}

const byName = (a, b) => a.name.localeCompare(b.name, 'en', { sensitivity: 'base' }) || a.id.localeCompare(b.id);
const roleOf = (workspace, sub) => workspace.members.find((member) => member.sub === sub)?.role ?? null;

export function isPlatformAdmin(shared) {
  return state.platformAdmin && shared.mockUsers.some((user) => user.username === shared.mockCaller.username && user.enabled && user.groups.includes(PLATFORM_ADMIN_GROUP));
}

/** `GET /me/workspaces`: the caller's memberships, by name, each with its own row's role. */
function myWorkspaces(shared) {
  const sub = shared.mockCaller.sub;
  return state.workspaces.filter((workspace) => roleOf(workspace, sub) !== null).sort(byName)
    .map((workspace) => ({ id: workspace.id, name: workspace.name, slug: workspace.slug, role: roleOf(workspace, sub) }));
}

/**
 * The workspace X-Workspace-Id names as the caller may act in it, or [status, error] (resolve_workspace). Also the
 * resolution of mock-workspace-settings.js, whose routes keep their state on the workspace (so each switch resets it).
 */
export function resolve(req, shared) {
  const header = req.headers['x-workspace-id'];
  if (typeof header !== 'string' || header === '') return { refusal: [400, 'The X-Workspace-Id header is required'] };
  const workspace = state.workspaces.find((candidate) => candidate.id === header && candidate.status === 'active');
  const own = workspace === undefined ? null : roleOf(workspace, shared.mockCaller.sub);
  if (workspace !== undefined && own !== null) return { workspace, role: own, platformAdmin: false };
  // A platform admin who is not a member enters as admin (audited by the server).
  if (workspace !== undefined && isPlatformAdmin(shared)) return { workspace, role: 'admin', platformAdmin: true };
  return { refusal: [404, NOT_FOUND] };
}

/** common.json workspaces.sharedUntilSwitched's server twin (project_request_scope.py SHARED_UNTIL_SWITCHED). */
const SHARED_UNTIL_SWITCHED = 'Projects, people and agents are shared across the deployment until workspaces are switched on: do '
  + 'this outside a workspace or in the default workspace.';

/**
 * The refusal of a deployment write named from a workspace other than default before the flip (the mock has no flip),
 * as refuse_deployment_write_in_workspace answers it: the 400 in another workspace, the resolver's 404 for one the
 * caller may not enter, null outside a workspace or in default.
 */
export function refuseDeploymentWrite(req, shared) {
  const header = req.headers['x-workspace-id'];
  if (typeof header !== 'string' || header === '') return null;
  const entry = resolve(req, shared);
  if (entry.refusal !== undefined) return [entry.refusal[0], { success: false, error: entry.refusal[1] }];
  if (entry.workspace.slug === 'default') return null;
  return [400, { success: false, error: SHARED_UNTIL_SWITCHED, code: 'shared_until_switched_on' }];
}

/**
 * Where a workspace project lives, as the pin's check reads it (shared/mcp_workspace_pin.py): the active workspace
 * holding it and whether the caller can view it there (a member of it; the mock caller views every project of a
 * workspace they are in, as the server's `current_context` then the gate), or null for none.
 */
export function workspaceHome(projectId, shared) {
  const home = state.workspaces.find((workspace) => (workspace.projects ?? []).some((p) => p.project_id === projectId));
  if (home === undefined) return null;
  return { workspace: home, canView: home.status === 'active' && roleOf(home, shared.mockCaller.sub) !== null };
}

/** The active workspace of `slug`, as a public board page names it (X-Board-Workspace), or undefined. */
export const activeWorkspaceBySlug = (slug) => state.workspaces.find((workspace) => workspace.slug === slug && workspace.status === 'active');

/** The slug of the workspace `id`, or undefined (a board's share link: /board/{slug}/{board slug}). */
export const workspaceSlugOf = (id) => state.workspaces.find((workspace) => workspace.id === id)?.slug;

/** Whether the request names a workspace (a non-empty X-Workspace-Id). */
export const named = (req) => typeof req.headers['x-workspace-id'] === 'string' && req.headers['x-workspace-id'] !== '';

/** The projects seam's refusal of a resolved entry (the resolver's, or the one 404 for an elevated non-member). */
const projectsRefusal = (resolved) => (resolved.platformAdmin ? [404, NOT_FOUND] : resolved.refusal ?? null);

/**
 * `GET /projects` inside a workspace: that workspace's own projects only, as the server lists them there, to its
 * members only. The projects seam resolves without elevating (project_request_scope.py `project_scope`,
 * `elevate=False`), so a platform admin who is not a member gets the one 404 there, though the workspaces API lets
 * them enter (`resolve`).
 */
function workspaceProjects(req, send, shared) {
  const resolved = resolve(req, shared);
  const refusal = projectsRefusal(resolved);
  if (refusal) {
    send(refusal[0], { success: false, error: refusal[1] });
    return;
  }
  send(200, { projects: resolved.workspace.projects ?? [] });
}

/**
 * `POST /projects` inside a workspace: refused as the list is (a non-member platform admin's 404 included); a
 * member's create is left to the projects module (true when the request was answered here).
 */
function refuseWorkspaceCreate(req, send, shared) {
  const refusal = projectsRefusal(resolve(req, shared));
  if (refusal === null) return false;
  send(refusal[0], { success: false, error: refusal[1] });
  return true;
}

/** A member as the list answers it: an empty email or name filled from the mock's users, like Cognito by sub. */
function listed(member, shared) {
  if (member.email !== '') return member;
  const user = shared.mockUsers.find((candidate) => shared.mockSub(candidate.username) === member.sub);
  return user === undefined ? member : { ...member, email: user.email, name: member.name || user.name };
}

/** One page of `rows` from `?cursor=` (an offset the mock hands out) and `?limit=`; null for a bad one. */
function page(rows, url) {
  const limitText = url.searchParams.get('limit');
  const limit = limitText === null ? DEFAULT_LIMIT : Number(limitText);
  const cursorText = url.searchParams.get('cursor');
  const start = cursorText === null ? 0 : Number(cursorText);
  if (!Number.isInteger(limit) || limit < 1 || limit > 100 || !Number.isInteger(start) || start < 0) return null;
  const end = start + limit;
  return { rows: rows.slice(start, end), next: end < rows.length ? String(end) : null };
}

function listMembers(workspace, url, send, shared) {
  const rows = [...workspace.members].sort((a, b) => a.sub.localeCompare(b.sub)).map((member) => listed(member, shared));
  const found = page(rows, url);
  if (found === null) return send(400, { success: false, error: 'limit or cursor is not valid' });
  return send(200, { members: found.rows, next_cursor: found.next });
}

/** The add's account: the mock user with that email, a 409 for one spelt otherwise, else a new account. */
function accountFor(email, shared) {
  const exact = shared.mockUsers.find((user) => user.email === email);
  if (exact !== undefined) return { sub: shared.mockSub(exact.username), email: exact.email, name: exact.name, account: 'existing' };
  if (shared.mockUsers.some((user) => user.email.toLowerCase() === email.toLowerCase())) return { refusal: [409, EMAIL_ELSEWHERE] };
  // The mock caller is in `admins`, so it may create one (a workspace admin outside `admins` gets 403 from the server).
  state.created += 1;
  return { sub: `sub-new-member-${state.created}`, email, name: '', account: 'created' };
}

/** One `@`, a local part, and a dotted domain with no empty label, no whitespace (the server's rule is stricter). */
function isEmailShape(email) {
  const [local = '', domain = '', ...rest] = email.split('@');
  const labels = domain.split('.');
  return rest.length === 0 && local !== '' && labels.length > 1 && labels.every((label) => label !== '') && !/\s/.test(email);
}

function addMember(workspace, body, send, shared) {
  const email = typeof body?.email === 'string' ? body.email.trim() : '';
  if (!isEmailShape(email)) return send(400, { success: false, error: 'email is not a valid address' });
  if (!ROLES.includes(body?.role)) return send(400, { success: false, error: 'role must be "admin", "editor" or "viewer"' });
  const playbook = body?.playbook ?? null;
  if (playbook !== null && !PLAYBOOKS.includes(playbook)) {
    return send(400, { success: false, error: `playbook must be one of: ${PLAYBOOKS.join(', ')}, or null` });
  }
  const account = accountFor(email, shared);
  if (account.refusal) return send(account.refusal[0], { success: false, error: account.refusal[1] });
  if (roleOf(workspace, account.sub) !== null) return send(409, { success: false, error: ALREADY_MEMBER });
  const member = { sub: account.sub, role: body.role, email: account.email, name: account.name, invited_by: shared.mockCaller.sub,
    joined_at: new Date().toISOString(), ...(playbook === null ? {} : { playbook }) };
  workspace.members.push(member);
  if (account.account === 'created') return send(201, { member: { ...member, account: 'created', notified: false } });
  // The notice (lambda/shared/member_notice.py), as a deployment with -c emailFrom answers it (the mock mails nothing): sent
  // the first time, not again for the same person in this workspace (the server's one notice a day).
  const notified = !(workspace.notified ?? []).includes(account.sub);
  workspace.notified = [...(workspace.notified ?? []), account.sub];
  return send(201, { member: { ...member, account: 'existing', notified } });
}

/** 409 when `sub` is the workspace's only admin (a demotion or a removal of them). */
const isLastAdmin = (workspace, sub) => roleOf(workspace, sub) === 'admin'
  && !workspace.members.some((member) => member.sub !== sub && member.role === 'admin');

function changeRole(workspace, sub, body, send) {
  if (!ROLES.includes(body?.role)) return send(400, { success: false, error: 'role must be "admin", "editor" or "viewer"' });
  const member = workspace.members.find((candidate) => candidate.sub === sub);
  if (member === undefined) return send(404, { success: false, error: MEMBER_NOT_FOUND });
  if (body.role !== 'admin' && isLastAdmin(workspace, sub)) return send(409, { success: false, error: LAST_ADMIN });
  member.role = body.role;
  return send(200, { member: { sub, role: member.role } });
}

function removeMember(workspace, sub, send) {
  if (roleOf(workspace, sub) === null) return send(404, { success: false, error: MEMBER_NOT_FOUND });
  if (isLastAdmin(workspace, sub)) return send(409, { success: false, error: LAST_ADMIN });
  workspace.members = workspace.members.filter((member) => member.sub !== sub);
  return send(200, { removed: sub });
}

/** The members routes, each in the workspace X-Workspace-Id names; true when the request was taken. */
function handleMembers(req, res, url, send, shared) {
  const target = MEMBER_ROUTE.exec(url.pathname);
  const isList = url.pathname === MEMBERS_ROUTE && (req.method === 'GET' || req.method === 'POST');
  const isOne = target !== null && (req.method === 'PUT' || req.method === 'DELETE');
  if (!isList && !isOne) return false;
  shared.collectJson(req, res, (body) => {
    const entry = resolve(req, shared);
    if (entry.refusal) return send(entry.refusal[0], { success: false, error: entry.refusal[1] });
    const { workspace, role } = entry;
    if (req.method === 'GET') return listMembers(workspace, url, send, shared);
    const sub = target === null ? null : decodeURIComponent(target[1]);
    // Leaving (removing yourself) is for any member; every other write is for the workspace's admins.
    const leaving = req.method === 'DELETE' && sub === shared.mockCaller.sub;
    if (!leaving && role !== 'admin') return send(403, { success: false, error: NOT_WORKSPACE_ADMIN });
    if (req.method === 'POST') return addMember(workspace, body, send, shared);
    return req.method === 'PUT' ? changeRole(workspace, sub, body, send) : removeMember(workspace, sub, send);
  });
  return true;
}

function createWorkspace(body, send, shared) {
  const name = typeof body?.name === 'string' ? body.name.trim() : '';
  if (name === '' || name.length > NAME_MAX) return send(400, { success: false, error: `name must be 1 to ${NAME_MAX} characters` });
  const slug = body?.slug;
  if (typeof slug !== 'string' || !SLUG.test(slug)) {
    return send(400, { success: false, error: 'slug must be 3 to 40 characters of a-z, 0-9 and "-", not starting or ending with "-"' });
  }
  if (RESERVED_SLUGS.has(slug)) return send(400, { success: false, error: `slug "${slug}" is reserved: choose another` });
  if (!state.enabled) {
    return send(400, { success: false, error: 'The dev mock creates workspaces only after PUT /__mock/workspaces {"enabled": true}' });
  }
  const trial = newTrial(body?.trial, shared.mockCaller.sub);
  if (trial.refusal) return send(400, { success: false, error: trial.refusal });
  if (state.workspaces.some((workspace) => workspace.slug === slug)) return send(409, { success: false, error: SLUG_TAKEN });
  state.created += 1;
  const id = `ws_01JCNEW${String(state.created).padStart(19, '0')}`;
  const createdAt = new Date().toISOString();
  const creator = { sub: shared.mockCaller.sub, role: 'admin', email: '', name: '', invited_by: '', joined_at: createdAt };
  state.workspaces.push({ id, name, slug, status: 'active', created_at: createdAt, members: [creator], trial: trial.value });
  return send(201, { workspace: { id, name, slug, role: 'admin', trial: trialView(trial.value) } });
}

/** `GET` and `POST /platform/workspaces`, platform admins only; true when the request was taken. */
function handlePlatform(req, res, url, send, shared) {
  if (url.pathname !== PLATFORM_ROUTE || (req.method !== 'GET' && req.method !== 'POST')) return false;
  shared.collectJson(req, res, (body) => {
    if (!isPlatformAdmin(shared)) return send(403, { success: false, error: NOT_PLATFORM_ADMIN });
    if (req.method === 'POST') return createWorkspace(body, send, shared);
    const rows = [...state.workspaces].sort(byName)
      .map(({ id, name, slug, status, created_at, trial }) => ({ id, name, slug, status, created_at, trial: trialSummary(trial) }));
    const found = page(rows, url);
    if (found === null) return send(400, { success: false, error: 'limit or cursor is not valid' });
    return send(200, { workspaces: found.rows, next_cursor: found.next });
  });
  return true;
}

function currentWorkspace(req, send, shared) {
  const entry = resolve(req, shared);
  if (entry.refusal) return send(entry.refusal[0], { success: false, error: entry.refusal[1] });
  const { id, name, slug, trial, members } = entry.workspace;
  const playbook = members.find((member) => member.sub === shared.mockCaller.sub)?.playbook ?? null;
  // The mock has no flip: every workspace but default still shows the deployment's data (workspaces_handler.py
  // deployment_shared; the server's default too while the projects' switch is on, until the move, is not modelled);
  // its projects too until the projects' switch (`resolve`), none once it is on, exactly as workspaces_handler.py
  // projects_shared (7.614.00: the shared-data note then names no projects).
  return send(200, { workspace: { id, name, slug, role: entry.role, platform_admin: entry.platformAdmin,
    trial: trialSummary(trial), playbook, deployment_shared: !state.ownData && slug !== 'default',
    projects_shared: !state.resolve && slug !== 'default' } });
}

/** The 400 of a rename's body (platform_workspaces.py `validated_workspace_name`), or null; `name` is trimmed. */
function renameRefusal(body) {
  const unknown = Object.keys(body ?? {}).filter((field) => field !== 'name').sort();
  if (unknown.length > 0) return `Unknown field(s): ${unknown.join(', ')}`;
  const value = body?.name ?? '';
  if (typeof value !== 'string') return 'name must be a string';
  const name = value.trim();
  if (name === '') return 'name is required';
  if ([...name].length > NAME_MAX) return `name must be at most ${NAME_MAX} characters`;
  return CONTROL_CHARACTER.test(name) ? 'name must not contain control characters' : null;
}

/** `PUT /me/workspaces/current` {name}: the body first, then the workspace, then its admins only (workspace_rename.py). */
function renameWorkspace(req, res, send, shared) {
  shared.collectJson(req, res, (body) => {
    const refusal = renameRefusal(body);
    if (refusal !== null) return send(400, { success: false, error: refusal });
    const entry = resolve(req, shared);
    if (entry.refusal) return send(entry.refusal[0], { success: false, error: entry.refusal[1] });
    if (entry.role !== 'admin') return send(403, { success: false, error: NOT_WORKSPACE_ADMIN });
    // The member rows answer the new name too (`GET /me/workspaces` reads the workspace's own name here).
    entry.workspace.name = body.name.trim();
    return currentWorkspace(req, send, shared);
  });
}

/** The switch's fixtures; with `member` (a slug) the caller keeps only that workspace's membership. */
function switchFixtures(member, shared) {
  const workspaces = fixtures(shared.mockCaller.sub, shared.mockSub);
  if (member === undefined) return workspaces;
  return workspaces.map((workspace) => workspace.slug === member
    ? workspace
    : { ...workspace, members: workspace.members.filter((row) => row.sub !== shared.mockCaller.sub) });
}

/** `workspace` with the caller (`sub`), where a member, made its admin. */
function adminIn(workspace, sub) {
  return { ...workspace, members: workspace.members.map((row) => (row.sub === sub ? { ...row, role: 'admin' } : row)) };
}

/** A born deployment's workspaces (`required`): the caller in none of them, or none at all (`empty`); else null. */
function bornFixtures(body, shared) {
  if (body.required === undefined) return null;
  if (body.empty === true) return [];
  const sub = shared.mockCaller.sub;
  return fixtures(sub, shared.mockSub)
    .map((workspace) => ({ ...workspace, members: workspace.members.filter((row) => row.sub !== sub) }));
}

/** Why a born deployment's fields (`required`, `empty`, `platformAdmin`) cannot be taken, or null. */
function bornRefusal(body) {
  const { required, empty, platformAdmin } = body;
  if (required === undefined) {
    return empty === undefined && platformAdmin === undefined ? null : 'empty and platformAdmin need required';
  }
  if (required !== true && required !== 'refusal') return 'required must be true or "refusal"';
  if (!body.enabled) return 'required needs enabled: true';
  if (body.member !== undefined) return 'required and member cannot be combined: the caller is a member of none';
  if (empty !== undefined && typeof empty !== 'boolean') return 'empty must be true or false';
  const takenAdmin = platformAdmin === undefined || typeof platformAdmin === 'boolean';
  return takenAdmin ? null : 'platformAdmin must be true or false';
}

/**
 * PUT /__mock/workspaces {enabled, member?, required?, empty?, platformAdmin?, moved?, withDefault?, adminEverywhere?, ownData?}: the dev switch
 * (no other method is served); each call starts afresh. `moved: true` is a deployment moved into default
 * ({@link isDeploymentMoved}); `withDefault` (with it) lists default too, the caller its admin (`true`) or the role given.
 * `ownData: true` (7.617.00): every workspace holds its own agents ({@link ownDataWorkspace}).
 */
function control(req, res, send, shared) {
  shared.collectJson(req, res, (body) => {
    const member = body?.member;
    if (typeof body?.enabled !== 'boolean') {
      send(400, { success: false, error: 'enabled must be true or false' });
      return;
    }
    if (member !== undefined && !body.enabled) {
      send(400, { success: false, error: 'member needs enabled: true' });
      return;
    }
    const born = bornRefusal(body) ?? withDefaultRefusal(body);
    if (born !== null) {
      send(400, { success: false, error: born });
      return;
    }
    const seeded = seededWorkspaces(body, member, shared);
    // `adminEverywhere: true` (the every-tab walk, e2e/tests/workspace-tabs.spec.ts): the caller is an admin of every
    // workspace it belongs to, so it can make data in B as in A and read B as its admin.
    const workspaces = body.adminEverywhere === true ? seeded.map((workspace) => adminIn(workspace, shared.mockCaller.sub)) : seeded;
    if (member !== undefined && !workspaces.some((workspace) => workspace.slug === member)) {
      send(400, { success: false, error: 'member must be the slug of a mock workspace (acme, juniper)' });
      return;
    }
    const trial = switchTrial(body?.trial, shared.mockCaller.sub);
    state.enabled = body.enabled;
    state.workspaces = workspaces.map((workspace) => (workspace.slug === 'acme' ? { ...workspace, trial } : workspace));
    state.created = 0;
    // `member` (or a born deployment's `platformAdmin: false`) also makes the caller no platform admin to these routes;
    // off again restores the default.
    state.platformAdmin = !(body.enabled && member !== undefined) && body.platformAdmin !== false;
    // A moved deployment requires a workspace, as the server's `my_workspaces` says (`required = RESOLVE or moved`).
    state.moved = body.enabled && body.moved === true;
    state.required = state.moved ? true : body.required ?? false;
    state.ownData = body.enabled && body.ownData === true;
    // A deployment born on workspaces has the projects' flip on: a workspace's own projects answer inside it.
    // (from the switch's own `required`: a move requires a workspace but does not turn the projects' flip on)
    state.resolve = body.enabled && (body.resolve === true || (body.required ?? false) !== false);
    send(200, { enabled: state.enabled });
  });
}

/** `/projects` as a deployment born on workspaces answers it; true when the request was taken. */
function handleProjectsList(req, url, send, shared) {
  if (url.pathname !== '/projects') return false;
  // The projects list or create naming no workspace is refused (any method).
  if (state.required !== false && !named(req)) {
    send(409, { success: false, error: WORKSPACE_REQUIRED, code: WORKSPACE_REQUIRED_CODE });
    return true;
  }
  // (before the flip the projects API ignores X-Workspace-Id: the deployment's list answers, as on a deployment)
  if (req.method === 'GET' && !url.searchParams.has('ids') && named(req) && state.resolve) {
    workspaceProjects(req, send, shared);
    return true;
  }
  // A create naming a workspace: a platform admin who is not its member gets the server's 404, as the list does.
  if (req.method === 'POST' && named(req) && state.resolve) return refuseWorkspaceCreate(req, send, shared);
  return false;
}

/** Handle the workspace (and its rename), members, platform and `/__mock/workspaces` routes; true when the request was taken. */
export function handleWorkspaceRoutes(req, res, url, send, shared) {
  if (url.pathname === CONTROL_ROUTE && req.method === 'PUT') {
    control(req, res, send, shared);
    return true;
  }
  if (handleMembers(req, res, url, send, shared) || handlePlatform(req, res, url, send, shared)) return true;
  if (handleTrialRoutes(req, res, url, send, shared, {
    workspaces: () => state.workspaces, isPlatformAdmin: () => isPlatformAdmin(shared), sub: shared.mockCaller.sub,
  })) return true;
  if (handleCostRoutes(req, res, url, send, shared, {
    workspaces: () => [...state.workspaces].sort(byName), isPlatformAdmin: () => isPlatformAdmin(shared),
  })) return true;
  if (url.pathname === '/me/workspaces/current' && req.method === 'PUT') {
    renameWorkspace(req, res, send, shared);
    return true;
  }
  if (handleProjectsList(req, url, send, shared)) return true;
  if (req.method !== 'GET') return false;
  if (url.pathname === '/me/workspaces') {
    send(200, {
      workspaces: myWorkspaces(shared), ...(state.required === true ? { workspaces_required: true } : {}),
      ...(state.moved ? { deployment_moved: true } : {}),
    });
    return true;
  }
  if (url.pathname === '/me/workspaces/current') {
    currentWorkspace(req, send, shared);
    return true;
  }
  return false;
}
