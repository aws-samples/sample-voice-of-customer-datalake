// Feedback-board requests mock (docs/feature-requests.md): /feature-requests/*, in the
// lambda/api/engagement_handler.py wire shape (`{request, supports}`, `{requests, board, viewer}`,
// errors as `{success: false, error}`, as shared/api.py answers). Stateful for the life of the mock
// process; totals are RECOMPUTED from the support rows on every change, as the backend does. Every
// request belongs to a board (mock-boards.js; no `board_id` = the seeded Sales board), whose fields
// and statuses its writes are checked against. Wired into mock-server.js by handleDomainModules.
//
// The viewer is the mock's admin app user. Send `x-mock-board-viewer: board` to act as a board-pool
// user (never an admin), which is how the 403 paths of status / delete / promote are reached, or
// `x-mock-board-viewer: user` to act as a second, non-admin app user with its own email (the e2e
// "user" role: its +1 on a request the admin filed is its own, never the admin's 409).
import {
  PUBLIC_BOARD_ID, Refusal, SEEDED_BOARD_ID, SUPPORT_KEYS, boardFor, boardWire, enterPlace, fieldValues, handleBoardRoutes, refusalBody, refuse,
  refuseWhenPaused, registerRequestQueries, templateOfBoard,
} from './mock-boards.js';
import { handleFeatureRequestInsightRoutes, textSha16 } from './mock-feature-request-insights.js';
import { refuseDeploymentWrite } from './mock-workspaces.js';

const PATH = /^\/feature-requests(?:\/([^/]+)(?:\/(status|promote|supports)(?:\/([^/]+))?)?)?$/;
/** An `anyone` board's per-poster daily cap on new requests (the API's own; 429 `rate_limited`). */
const DAILY_REQUESTS_PER_POSTER = 20;
const EMAIL = /^[^\s@]+@[^\s@.]+(?:\.[^\s@.]+)+$/;
/** The mock deployment refuses external people (allow_external_people false), so promote reports a skip. */
const COMPANY_DOMAINS = ['example.com'];

const ADMIN_VIEWER = { email: 'admin@example.com', name: 'Admin Demo', is_admin: true, pool: 'app' };
const BOARD_VIEWER = { email: 'sam.seller@example.com', name: 'Sam Seller', is_admin: false, pool: 'board' };
// The e2e "user" role in mock mode (the live suite's e2e-user): a signed-in app user who is not an admin.
const APP_USER_VIEWER = { email: 'e2e.user@example.com', name: 'E2E User', is_admin: false, pool: 'app' };

const fail = (status, error) => [status, { success: false, error }];
/** lambda/shared/feature_boards_access.py NOT_FILED_IN_WORKSPACE_YET and NOT_IN_WORKSPACE_YET, word for word, with their code. */
const NOT_FILED_IN_WORKSPACE_YET = "New requests and +1s aren't available in a workspace yet.";
const NOT_IN_WORKSPACE_YET = "Promote isn't available in a workspace yet: it acts only on the deployment's "
  + "requests and participants.";
const notInWorkspace = (error) => [400, { success: false, error, code: 'not_per_workspace_yet' }];
/** The request names a workspace (a non-blank X-Workspace-Id, as shared/request_workspace.py names_a_workspace). */
const namesWorkspace = (req) => typeof req.headers['x-workspace-id'] === 'string' && req.headers['x-workspace-id'].trim() !== '';
const counter = { next: 100 };
const newId = (prefix) => `${prefix}_${(counter.next++).toString(16).padStart(16, '0')}`;
const daysAgo = (days) => new Date(Date.now() - days * 86_400_000).toISOString();

function support(id, fields, created) {
  return {
    support_id: id, deal: undefined, contact_email: undefined, note: undefined, is_reporter: false,
    created_at: created, updated_at: created, ...fields,
  };
}

/** A fixture's enrichment (on `FR#{id}` / `META`, docs/feature-requests.md); requests 2 and 5 are left un-enriched for the Enrich button. */
function enriched(fields, days) {
  return {
    status: 'ok', subcategory: null, language: 'en', model_id: 'mock', prompt_version: 'mock-1',
    text_sha16: '', enriched_at: daysAgo(days), ...fields,  // set from the request's text below the store
  };
}

function fixtureRequest(id, fields, supports) {
  return {
    meta: {
      request_id: id, status: 'new', project_id: undefined, list_id: undefined, board_id: SEEDED_BOARD_ID,
      totals: { supporters: 0, customers: 0, committed_usd: 0, at_risk_usd: 0 }, ...fields,
      updated_at: fields.created_at,
    },
    supports,
  };
}

const store = new Map([
  ['fr_0000000000000001', fixtureRequest('fr_0000000000000001', {
    title: 'Single sign-on with SAML for customer admins',
    description: 'Enterprise customers need their admins to sign in through their own identity provider.',
    // A pre-boards request: no board_id, so it reads as the seeded Sales board's.
    status: 'under_review', reporter_email: 'dana.lee@example.com', reporter_name: 'Dana Lee', created_at: daysAgo(12), board_id: undefined,
    enrichment: enriched({ category: 'account_access', sentiment: 'negative', problem_summary: 'Customer admins cannot sign in with their own identity provider.' }, 11),
  }, [
    support('sup_0000000000000001', {
      email: 'dana.lee@example.com', name: 'Dana Lee', customer: 'Acme', deal: 'Acme renewal FY27', impact: 'at_risk',
      amount_usd: 240000, contact_email: 'it-lead@acme.example', note: 'Renewal is blocked on SSO.', is_reporter: true,
    }, daysAgo(12)),
    support('sup_0000000000000002', {
      email: 'rui.costa@example.com', name: 'Rui Costa', customer: 'Example Air', impact: 'committed', amount_usd: 85000,
      note: 'Would sign the expansion this quarter.',
    }, daysAgo(6)),
  ])],
  ['fr_0000000000000002', fixtureRequest('fr_0000000000000002', {
    title: 'Export dashboards to PDF',
    description: 'Sales teams want to send the weekly dashboard to customers as a PDF.',
    status: 'new', reporter_email: 'sam.seller@example.com', reporter_name: 'Sam Seller', created_at: daysAgo(3),
  }, [
    support('sup_0000000000000003', {
      email: 'sam.seller@example.com', name: 'Sam Seller', customer: 'Example Air', impact: 'none', amount_usd: 0, is_reporter: true,
    }, daysAgo(3)),
  ])],
  ['fr_0000000000000003', fixtureRequest('fr_0000000000000003', {
    title: 'Offline mode for the field app',
    description: 'Crews work without signal; the app should queue changes and sync later.',
    status: 'planned', reporter_email: 'ana.ruiz@example.com', reporter_name: 'Ana Ruiz', created_at: daysAgo(30),
    enrichment: enriched({ category: 'app_performance', sentiment: 'mixed', problem_summary: 'Field crews lose their work when the app has no signal.' }, 29),
  }, [
    support('sup_0000000000000004', {
      email: 'ana.ruiz@example.com', name: 'Ana Ruiz', customer: 'Acme', impact: 'committed', amount_usd: 120000, is_reporter: true,
    }, daysAgo(30)),
    support('sup_0000000000000005', {
      email: 'rui.costa@example.com', name: 'Rui Costa', customer: 'acme', deal: 'Acme field rollout', impact: 'at_risk',
      amount_usd: 60000, contact_email: 'ops@acme.example',
    }, daysAgo(20)),
  ])],
  ['fr_0000000000000004', fixtureRequest('fr_0000000000000004', {
    title: 'Refund email never arrives', board_id: 'brd_service', status: 'confirmed',
    enrichment: enriched({ category: 'customer_support', sentiment: 'negative', problem_summary: 'Customers who cancel never get the promised refund email.' }, 4),
    description: 'Customers who cancel a booking are told a refund email is on its way; it never comes.',
    reporter_email: 'ana.ruiz@example.com', reporter_name: 'Ana Ruiz', created_at: daysAgo(5),
    fields: { kind: 'bug', severity: 'high', reference: 'BK-10442', steps: 'Cancel a booking, then wait for the refund email.', affected_count: 12 },
  }, [
    support('sup_0000000000000006', { email: 'ana.ruiz@example.com', name: 'Ana Ruiz', is_reporter: true }, daysAgo(5)),
    support('sup_0000000000000007', { email: 'rui.costa@example.com', name: 'Rui Costa', note: 'Two more calls today.' }, daysAgo(2)),
  ])],
  ['fr_0000000000000005', fixtureRequest('fr_0000000000000005', {
    title: 'The new checkout hides the promo code field', board_id: 'brd_beta',
    description: 'Testers could not find where to enter a promo code.',
    reporter_email: 'sam.seller@example.com', reporter_name: 'Sam Seller', created_at: daysAgo(1),
    fields: { area: 'Checkout', outcome: 'confusing', rating: 3, link: 'https://beta.example.com/checkout' },
  }, [
    support('sup_0000000000000008', { email: 'sam.seller@example.com', name: 'Sam Seller', is_reporter: true }, daysAgo(1)),
  ])],
  // The fictional northwind-labs workspace's public board (mock-boards.js PUBLIC_BOARD_ID): read on /board/northwind-labs/….
  ['fr_00000000000000a1', fixtureRequest('fr_00000000000000a1', {
    title: 'Dark mode for the reports', board_id: PUBLIC_BOARD_ID,
    description: 'Reading the weekly report at night is hard on the eyes.',
    reporter_email: 'lee.park@example.com', reporter_name: 'Lee Park', created_at: daysAgo(2),
    fields: { area: 'Reports', outcome: 'works', rating: 4 },
  }, [
    support('sup_00000000000000a1', { email: 'lee.park@example.com', name: 'Lee Park', is_reporter: true }, daysAgo(2)),
  ])],
]);
// A fixture's enrichment was computed from its own text, so the Enrich button treats it as fresh (like the route).
for (const entry of store.values()) {
  if (entry.meta.enrichment) entry.meta.enrichment.text_sha16 = textSha16(entry.meta);
}

const boardIdOf = (entry) => entry.meta.board_id ?? SEEDED_BOARD_ID;
registerRequestQueries({
  count: (boardId) => [...store.values()].filter((entry) => boardIdOf(entry) === boardId).length,
  statusInUse: (boardId, key) => [...store.values()].some((entry) => boardIdOf(entry) === boardId && entry.meta.status === key),
  /** Deletes up to `limit` of the board's requests (with their supports); answers how many. */
  deletePage: (boardId, limit) => {
    const page = [...store.entries()].filter(([, entry]) => boardIdOf(entry) === boardId).slice(0, limit);
    for (const [id] of page) store.delete(id);
    return page.length;
  },
});

function salesTotals(rows) {
  const sum = (impact) => rows.filter((row) => row.impact === impact).reduce((total, row) => total + (row.amount_usd ?? 0), 0);
  return {
    customers: new Set(rows.map((row) => String(row.customer ?? '').trim().toLowerCase()).filter(Boolean)).size,
    committed_usd: sum('committed'),
    at_risk_usd: sum('at_risk'),
  };
}

/** The board template's totals (feature_requests_store.compute_totals): sales money, service `affected`, beta `avg_rating`. */
function recompute(entry) {
  const template = templateOfBoard(boardIdOf(entry));
  const values = entry.meta.fields ?? {};
  const supporters = new Set(entry.supports.map((row) => row.email)).size;
  const extra = {
    sales: () => salesTotals(entry.supports),
    service: () => ({ affected: Math.max(values.affected_count ?? 1, 1) + Math.max(supporters - 1, 0) }),
    beta: () => ({ avg_rating: Number.isInteger(values.rating) ? values.rating : null }),
    blank: () => ({}),
  }[template]();
  entry.meta.totals = { supporters, ...extra };
  entry.meta.updated_at = new Date().toISOString();
}
for (const entry of store.values()) recompute(entry);

function text(body, name, { max, required }) {
  const value = body[name];
  if (value === undefined || value === null || value === '') {
    if (required) refuse(400, `${name} is required`);
    return undefined;
  }
  if (typeof value !== 'string') refuse(400, `${name} must be text`);
  const trimmed = value.trim();
  if (required && trimmed === '') refuse(400, `${name} is required`);
  if (trimmed.length > max) refuse(400, `${name} must be at most ${max} characters`);
  return trimmed === '' ? undefined : trimmed;
}

/** A support's stored values (top-level, as before boards), checked against the board's +1 fields. */
function supportValues(body, target) {
  const values = fieldValues(target, 'support', body);
  if (values.contact_email !== undefined && !EMAIL.test(values.contact_email)) refuse(400, 'contact_email is not an email address');
  return { ...values, contact_email: values.contact_email?.toLowerCase(), name: text(body, 'name', { max: 160, required: true }) };
}

/** The reporter's own +1: the request values the board's +1s ask for (legacy bodies: read with the +1 rules). */
function reporterSupport(body, target, values) {
  if (body.fields === undefined) return supportValues(body, target);
  const enabled = SUPPORT_KEYS.filter((key) => target.fields.support[key]?.enabled);
  return { ...Object.fromEntries(Object.entries(values).filter(([key]) => enabled.includes(key))), name: text(body, 'name', { max: 160, required: true }) };
}

/** The request and its board, as `viewer` may see them (a request on an invisible board is a 404 too). */
function find(requestId, viewer) {
  const entry = store.get(requestId) ?? refuse(404, 'Feature request not found');
  try {
    return { entry, board: boardFor(boardIdOf(entry), viewer) };
  } catch {
    return refuse(404, 'Feature request not found');
  }
}

const postsToday = new Map();
/** An `anyone` board caps each poster's new requests per UTC day. */
function countPost(target, viewer) {
  if (target.audience.mode !== 'anyone' || viewer.pool === 'app') return;
  const key = `${target.board_id}#${viewer.email}#${new Date().toISOString().slice(0, 10)}`;
  const count = (postsToday.get(key) ?? 0) + 1;
  if (count > DAILY_REQUESTS_PER_POSTER) refuse(429, 'rate_limited');
  postsToday.set(key, count);
}

/** A support as the API shows it: its stored values, and the same values under `fields`. */
const supportView = (row) => ({ ...row, fields: Object.fromEntries(SUPPORT_KEYS.filter((key) => row[key] !== undefined).map((key) => [key, row[key]])) });
const requestView = (entry) => ({ ...entry.meta, board_id: boardIdOf(entry), fields: entry.meta.fields ?? {} });
const detail = (entry) => ({ request: requestView(entry), supports: entry.supports.map(supportView) });

/** Templates whose requests need a description (shared/feature_board_fields.py DESCRIPTION_REQUIRED_TEMPLATES). */
const DESCRIPTION_REQUIRED = new Set(['sales', 'service']);

const descriptionOf = (body, template) =>
  text(body, 'description', { max: 4000, required: DESCRIPTION_REQUIRED.has(template) }) ?? '';

function createRequest(body, viewer) {
  const target = boardFor(typeof body.board === 'string' && body.board !== '' ? body.board : SEEDED_BOARD_ID, viewer);
  refuseWhenPaused(target);
  const title = text(body, 'title', { max: 160, required: true });
  // Required on sales/service boards, else optional (absent or blank is ''), like the API.
  const description = descriptionOf(body, target.template);
  const values = fieldValues(target, 'request', body);
  const fields = reporterSupport(body, target, values);
  countPost(target, viewer);
  const now = new Date().toISOString();
  const requestId = newId('fr');
  const entry = fixtureRequest(requestId, {
    title, description, reporter_email: viewer.email, reporter_name: fields.name, created_at: now,
    board_id: target.board_id, status: target.statuses[0].key, fields: values,
  }, [support(newId('sup'), { ...fields, email: viewer.email, is_reporter: true }, now)]);
  recompute(entry);
  store.set(requestId, entry);
  return [201, detail(entry)];
}

function updateRequest({ entry, board }, body, viewer) {
  if (!viewer.is_admin && entry.meta.reporter_email !== viewer.email) refuse(403, 'Only the reporter or an admin can edit this request');
  refuseWhenPaused(board);
  // A request never moves to another board (feature_requests_routes.py `_same_board`).
  if (body.board !== undefined || body.board_id !== undefined) refuse(400, 'A request cannot be moved to another board');
  if (body.title === undefined && body.description === undefined) refuse(400, 'Nothing to update: send title or description');
  if (body.title !== undefined) entry.meta.title = text(body, 'title', { max: 160, required: true });
  if (body.description !== undefined) entry.meta.description = descriptionOf(body, templateOfBoard(entry.meta.board_id ?? SEEDED_BOARD_ID));
  entry.meta.updated_at = new Date().toISOString();
  return [200, { request: requestView(entry) }];
}

function requireAdmin(viewer) {
  if (!viewer.is_admin) refuse(403, 'Only an admin can do that');
}

function setStatus({ entry, board }, body, viewer) {
  requireAdmin(viewer);
  const keys = board.statuses.map((status) => status.key);
  if (!keys.includes(body.status)) refuse(400, `status must be one of: ${keys.join(', ')}`);
  entry.meta.status = body.status;
  entry.meta.updated_at = new Date().toISOString();
  return [200, { request: requestView(entry) }];
}

function addSupport({ entry, board }, body, viewer) {
  // One +1 per person per request, the reporter's own included (feature_requests_routes.py).
  refuseWhenPaused(board);
  const email = viewer.email.toLowerCase();
  if (entry.supports.some((row) => row.email.toLowerCase() === email)) refuse(409, 'already_supported');
  const now = new Date().toISOString();
  const row = support(newId('sup'), { ...supportValues(body, board), email: viewer.email }, now);
  entry.supports.push(row);
  recompute(entry);
  return [201, { support: supportView(row), request: requestView(entry) }];
}

function changeSupport({ entry, board }, supportId, body, viewer, method) {
  const row = entry.supports.find((candidate) => candidate.support_id === supportId) ?? refuse(404, 'Support not found');
  if (!viewer.is_admin && row.email !== viewer.email) refuse(403, 'Only its author or an admin can change this support');
  // An admin may still remove a +1 on a paused board (triage); nobody edits one.
  if (method !== 'DELETE' || !viewer.is_admin) refuseWhenPaused(board);
  if (method === 'DELETE') entry.supports = entry.supports.filter((candidate) => candidate !== row);
  else {
    for (const key of SUPPORT_KEYS) delete row[key];
    Object.assign(row, supportValues(body, board), { updated_at: new Date().toISOString() });
  }
  recompute(entry);
  return [200, { request: requestView(entry) }];
}

function promote({ entry }, body, viewer, shared) {
  requireAdmin(viewer);
  const projectId = typeof body.project_id === 'string' ? body.project_id : '';
  if (!shared.mockProjectDetails[projectId]) refuse(404, 'Project not found');
  const supporters = entry.supports.map((row) => row.email);
  const contacts = entry.supports.map((row) => row.contact_email).filter(Boolean);
  const emails = [...new Set([...supporters, ...contacts])];
  const internal = (email) => COMPANY_DOMAINS.includes(email.split('@')[1] ?? '');
  const listId = entry.meta.list_id ?? newId('lst');
  const listName = `Requests: ${entry.meta.title}`;
  entry.meta.project_id = projectId;
  entry.meta.list_id = listId;
  if (entry.meta.status === 'new' || entry.meta.status === 'under_review') entry.meta.status = 'planned';
  entry.meta.updated_at = new Date().toISOString();
  return [200, {
    request: requestView(entry),
    list: { list_id: listId, name: listName, kind: 'requesters', feature_request_id: entry.meta.request_id, member_count: emails.filter(internal).length },
    added: emails.filter(internal).length,
    skipped: emails.filter((email) => !internal(email)).map((email) => ({ email, reason: 'external_not_allowed' })),
  }];
}

function listRequests(viewer, boardRef) {
  const target = boardFor(boardRef ?? SEEDED_BOARD_ID, viewer);
  const requests = [...store.values()]
    .filter((entry) => boardIdOf(entry) === target.board_id)
    .map(requestView)
    .sort((a, b) => b.created_at.localeCompare(a.created_at));
  return [200, { requests, board: boardWire(target, viewer), viewer }];
}

function requestRoute(req, scoped, body, viewer) {
  const { entry } = scoped;
  if (req.method === 'GET') return [200, detail(entry)];
  if (req.method === 'PUT') return updateRequest(scoped, body, viewer);
  if (req.method === 'DELETE') {
    requireAdmin(viewer);
    store.delete(entry.meta.request_id);
    return [200, { success: true }];
  }
  return fail(405, 'Method not allowed');
}

const SUB_ROUTES = {
  'PUT status': (entry, body, viewer) => setStatus(entry, body, viewer),
  'POST promote': (entry, body, viewer, shared) => promote(entry, body, viewer, shared),
  'POST supports': (entry, body, viewer) => addSupport(entry, body, viewer),
};

function collectionRoute(req, body, viewer, url) {
  if (req.method === 'GET') return listRequests(viewer, url.searchParams.get('board') ?? undefined);
  // A new request in a workspace: the API's 400 (feature_boards_access.py refuse_filing_in_workspace says when).
  if (req.method === 'POST') return namesWorkspace(req) ? notInWorkspace(NOT_FILED_IN_WORKSPACE_YET) : createRequest(body, viewer);
  return fail(405, 'Method not allowed');
}

// Promote makes the deployment's list and links its project: refused first from another workspace, before the
// request is looked up or the caller's role is checked (the server's order, feature_requests_routes.py).
function promoteRefusal(req, sub, shared) {
  if (sub !== 'promote' || req.method !== 'POST') return null;
  const refusal = refuseDeploymentWrite(req, shared);
  if (refusal !== null) return refusal;
  return namesWorkspace(req) ? notInWorkspace(NOT_IN_WORKSPACE_YET) : null;
}

function entryRoute(req, entry, sub, rawSupportId, rest) {
  const { body, viewer, shared } = rest;
  if (sub === 'supports' && rawSupportId === undefined && req.method === 'POST' && namesWorkspace(req)) {
    return notInWorkspace(NOT_FILED_IN_WORKSPACE_YET);  // found, then refused, as the API (refuse_filing_in_workspace)
  }
  if (sub === undefined) return requestRoute(req, entry, body, viewer);
  if (sub === 'supports' && rawSupportId !== undefined && (req.method === 'PUT' || req.method === 'DELETE')) {
    return changeSupport(entry, decodeURIComponent(rawSupportId), body, viewer, req.method);
  }
  const handler = rawSupportId === undefined ? SUB_ROUTES[`${req.method} ${sub}`] : undefined;
  return handler ? handler(entry, body, viewer, shared) : fail(405, 'Method not allowed');
}

function route(req, match, body, viewer, shared, url) {
  const [, rawId, sub, rawSupportId] = match;
  if (rawId === undefined) return collectionRoute(req, body, viewer, url);
  const refusal = promoteRefusal(req, sub, shared);
  if (refusal !== null) return refusal;
  const entry = find(decodeURIComponent(rawId), viewer);
  return entryRoute(req, entry, sub, rawSupportId, { body, viewer, shared });
}

/** `x-mock-board-viewer`: `board` the board-pool user, `user` a second, non-admin app user (its own
 *  email, so its +1 is not the admin's); anything else the mock's admin app user. */
const VIEWERS = { board: BOARD_VIEWER, user: APP_USER_VIEWER };
// Own keys only: a header such as `constructor` or `__proto__` is no viewer.
const viewerOf = (req) => {
  const header = req.headers['x-mock-board-viewer'];
  return typeof header === 'string' && Object.hasOwn(VIEWERS, header) ? VIEWERS[header] : ADMIN_VIEWER;
};

/** The board `boardId` as `viewer` may use it as evidence (archived boards never), else null. */
function evidenceBoard(boardId, viewer) {
  try {
    const target = boardFor(boardId, viewer);
    return target.archived ? null : target;
  } catch {
    return null;
  }
}

/**
 * The store entries of one board (`boardRef`, 404 when not visible) or of every non-archived board
 * the viewer may see, as the Insights / search routes read them (mock-feature-request-insights.js).
 */
function entriesFor(viewer, boardRef) {
  const board = boardRef === undefined ? null : boardFor(boardRef, viewer);
  const entries = [...store.values()].filter((entry) => (board === null
    ? evidenceBoard(boardIdOf(entry), viewer) !== null
    : boardIdOf(entry) === board.board_id));
  return { entries, board };
}

const refusalAnswer = (error) => (error instanceof Refusal ? [error.status, refusalBody(error)] : fail(500, 'Mock error'));

/** Returns true when it handled the request. */
export function handleFeatureRequestRoutes(req, res, url, send, shared) {
  if (handleBoardRoutes(req, res, url, send, shared, viewerOf)) return true;
  // The insights and the search read the request's own place's boards (7.492.00): entered when their read runs,
  // inside the body's callback, so another request's place cannot slip in between. (The mock's requests stay one
  // list: in a workspace they are counted on that place's boards of the same ids.)
  const placeEntries = (...args) => {
    enterPlace(req, viewerOf(req));
    return entriesFor(...args);
  };
  if (handleFeatureRequestInsightRoutes(req, res, url, send, shared, { viewer: viewerOf(req), entriesFor: placeEntries, onRefusal: refusalAnswer })) return true;
  const match = url.pathname.match(PATH);
  if (!match) return false;
  const viewer = viewerOf(req);
  shared.collectJson(req, res, (body) => {
    try {
      enterPlace(req, viewer);  // a request's board is the place's own (mock-boards.js); a public page's reads only
      send(...route(req, match, body ?? {}, viewer, shared, url));
    } catch (error) {
      send(...refusalAnswer(error));
    }
  });
  return true;
}
