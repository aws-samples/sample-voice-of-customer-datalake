// A person's curation of the engineering agents (8.00.00, G204; lambda/shared/agents_engineering_memory_routes.py,
// agents_engineering_curation_routes.py, agents_engineering_caps_routes.py, agents_engineering_learn_routes.py), in their
// wire shape, for `npm run dev`. Stateful for the process lifetime, on the sample connection `storefront` and the sample
// run and flow (mock-engineering-runs.js):
//   GET  /agents/engineering/memory/<conn>                        {connection, scopes, pending}
//   GET  /agents/engineering/memory/<conn>/<memory_id>?scope=&role=  {connection, memory, versions}
//   POST /agents/engineering/memory/<conn> {scope, role?, subject, kind, statement}          201 {connection, memory}
//   POST …/<memory_id>/approve|edit|forget|restore {scope, role?, …}                         {connection, memory}
//   POST /agents/engineering/memory/<conn>/retention {apply}                                 {connection, apply, due, hidden, more}
//   POST /agents/engineering/skills/<role>/versions/<n>/promote?connection=<conn> {…}         201 a shared proposal
//   POST /agents/engineering/knowledge/<conn>/<pkg>/versions/<n>/edit {edits}                 201 {connection, version}
//   POST /agents/engineering/<run_id>/caps {max_cost_usd?, max_tokens?, reason}               {run_id, status, caps, was, ceiling}
//   GET  /agents/engineering/learn?flow=&week=                     the flow's weekly record (404 for none)
//   POST /agents/engineering/learn {flow}                          202 {flow, week, status}; 409 already_ran
// MOCK_AGENTS_NON_ADMIN=1 makes the caller a non-admin: 403, as the server answers. Wired by mock-server.js before the
// skills', the knowledge's and the runs' routes, which would read these paths as theirs.
import { SAMPLE_FLOW_ID, SAMPLE_RUN_ID } from './mock-engineering-runs.js';

const isAdmin = () => process.env.MOCK_AGENTS_NON_ADMIN !== '1';
const CONNECTION = 'storefront';
const DAY = 86_400_000;
const iso = (offset) => new Date(Date.now() + offset).toISOString();
const day = (offset) => iso(offset).slice(0, 10);
const CEILING = { max_cost_usd: 50, max_tokens: 10_000_000 };

let nextId = 4;
function memory(id, fields) {
  return {
    memory_id: id, scope: 'repository', role: null, subject: '', kind: 'convention', status: 'active', latest_version: 1,
    approved_version: 1, statement: '', latest_statement: '', confidence: 1, review_by: day(60 * DAY), confirmations: 0,
    revision: 1, created_at: iso(-30 * DAY), updated_at: iso(-30 * DAY), due: '', versions: [], ...fields,
  };
}
function version(number, statement, status = 'approved', at = iso(-30 * DAY)) {
  return {
    version: number, status, statement, review_by: day(60 * DAY), provenance: { run_id: null, task_id: null, comment_url: null,
      person: 'mock-admin' }, author: 'mock-admin', author_kind: 'person', base_version: number - 1, created_at: at,
    approved_by: status === 'approved' ? 'mock-admin' : null, approved_at: status === 'approved' ? at : null,
  };
}
const memories = [
  memory('amem_0000000000000001', { subject: 'test runner', statement: 'Tests run in a container with the database seeded.',
    latest_statement: 'Tests run in a container with the database seeded.',
    versions: [version(1, 'Tests run in a container with the database seeded.')] }),
  memory('amem_0000000000000002', { subject: 'review habit', kind: 'reviewer_preference', status: 'proposed', approved_version: 0,
    statement: '', latest_statement: 'Reviewers want one commit per fix.', review_by: null, created_at: iso(-120 * DAY), due: 'unapproved_draft',
    versions: [version(1, 'Reviewers want one commit per fix.', 'draft', iso(-120 * DAY))] }),
  memory('amem_0000000000000003', { scope: 'role', role: 'fixer', subject: 'changelog', kind: 'lesson',
    statement: 'Read the changelog before a fix that touches paging.', latest_statement: 'Read the changelog before a fix that touches paging.',
    review_by: day(-100 * DAY), due: 'past_review', versions: [version(1, 'Read the changelog before a fix that touches paging.')] }),
];
/** A memory as the routes answer it: everything but its versions (the detail's own list). */
function view(item) {
  const copy = structuredClone(item);
  delete copy.versions;
  return copy;
}
const placeOf = (item) => `${item.scope}-${item.role ?? ''}`;

function listing() {
  const scopes = [{ scope: 'repository', role: null, memories: [] }];
  for (const item of memories) {
    let entry = scopes.find((each) => `${each.scope}-${each.role ?? ''}` === placeOf(item));
    if (entry === undefined) { entry = { scope: item.scope, role: item.role, memories: [] }; scopes.push(entry); }
    entry.memories.push(view(item));
  }
  const pending = memories.filter((item) => item.status !== 'archived' && item.latest_version > item.approved_version).length;
  return { connection: CONNECTION, scopes, pending };
}

/** An approve: the latest version becomes the approved one, unless the memory moved since the caller read it. */
function approved(item, body) {
  if (body.version !== item.latest_version) return [409, { message: 'the memory changed meanwhile: read it again' }];
  Object.assign(item, { status: 'active', approved_version: item.latest_version, statement: item.latest_statement, due: '' });
  item.versions[item.versions.length - 1] = { ...item.versions.at(-1), status: 'approved', approved_by: 'mock-admin', approved_at: iso(0) };
  return null;
}

/** An edit: a new approved version on top of the latest one (a blank statement keeps the latest text). */
function edited(item, body) {
  if (item.status === 'archived') return [409, { message: 'a forgotten memory is restored before it is edited' }];
  if (body.base_version !== item.latest_version) return [409, { message: `version ${String(item.latest_version)} is the latest now: edit that one` }];
  const text = typeof body.statement === 'string' && body.statement.trim() !== '' ? body.statement.trim() : item.latest_statement;
  const number = item.latest_version + 1;
  item.versions.push(version(number, text, 'approved', iso(0)));
  Object.assign(item, { latest_version: number, approved_version: number, statement: text, latest_statement: text,
    status: 'active', review_by: day(90 * DAY), due: '' });
  return null;
}

/** A forget archives the memory; a restore brings it back as active once approved, else as proposed. */
function restoredStatus(item, kind) {
  if (kind === 'forget') return 'archived';
  return item.approved_version > 0 ? 'active' : 'proposed';
}

const CHANGES = new Map([['approve', approved], ['edit', edited]]);

function changed(item, kind, body) {
  const change = CHANGES.get(kind);
  if (change === undefined) item.status = restoredStatus(item, kind);
  else {
    const refused = change(item, body);
    if (refused) return refused;
  }
  item.revision += 1;
  item.updated_at = iso(0);
  return [200, { connection: CONNECTION, memory: view(item) }];
}

function written(body) {
  if (typeof body.subject !== 'string' || typeof body.statement !== 'string' || body.statement.trim() === '') {
    return [400, { message: 'the body is {scope, role?, subject, kind, statement, review_by?}' }];
  }
  const text = body.statement.trim();
  const item = memory(`amem_${String(nextId).padStart(16, '0')}`, {
    scope: body.scope === 'role' ? 'role' : 'repository', role: body.scope === 'role' ? body.role : null, subject: body.subject,
    kind: body.kind, statement: text, latest_statement: text, created_at: iso(0), updated_at: iso(0), versions: [version(1, text, 'approved', iso(0))],
  });
  nextId += 1;
  memories.push(item);
  return [201, { connection: CONNECTION, memory: view(item), confirmed: false }];
}

function retention(body) {
  const due = memories.filter((item) => item.status !== 'archived' && item.due !== '');
  if (body.apply === true) for (const item of due) item.status = 'archived';
  return [200, { connection: CONNECTION, apply: body.apply === true, due: due.map(view),
    hidden: body.apply === true ? due.map((item) => item.memory_id) : [], more: false }];
}

const MEMORY = /^\/agents\/engineering\/memory\/([^/]+)(?:\/([^/]+))?(?:\/(approve|edit|forget|restore))?$/;
function memoryRoute(method, path, body) {
  const match = MEMORY.exec(path);
  if (match === null) return null;
  const [, connection, second, change] = match;
  if (decodeURIComponent(connection) !== CONNECTION) return [404, { message: 'no such connection' }];
  if (second === undefined) return method === 'GET' ? [200, listing()] : written(body);
  if (second === 'retention' && method === 'POST') return retention(body);
  const item = memories.find((each) => each.memory_id === decodeURIComponent(second));
  if (item === undefined) return [404, { message: 'no such memory' }];
  if (change === undefined) return [200, { connection: CONNECTION, memory: view(item), versions: structuredClone(item.versions) }];
  return changed(item, change, body);
}

let sharedVersion = 0;
const PROMOTE = /^\/agents\/engineering\/skills\/([^/]+)\/versions\/(\d+)\/promote$/;
function promoted(role, number, body) {
  if (typeof body.summary !== 'string' || body.summary.trim() === '') return [400, { message: 'summary is one line of 1-200 characters' }];
  if (body.expected_shared !== sharedVersion) return [409, { message: 'it changed since you opened it: the shared version moved; read it again' }];
  sharedVersion += 1;
  const line = { version: sharedVersion, status: 'proposed', summary: body.summary.trim(), proposed_by: 'mock-admin', proposed_at: iso(0),
    provenance: 'promotion', base: null, events: [], why: { run_id: '', failure: '', comment: body.summary.trim() } };
  return [201, { connection: '', role, version: line, event: null, announcement: null, promoted_from: Number(number) }];
}

let packVersion = 3;
const PACK_EDIT = /^\/agents\/engineering\/knowledge\/([^/]+)\/([^/]+)\/versions\/(\d+)\/edit$/;
function packEdited(number, body) {
  if (!Array.isArray(body.edits) || body.edits.length === 0) return [400, { message: 'the body is {edits: [{kind, claim, citations?, subject?, replaces?}]}, 1-20' }];
  packVersion += 1;
  return [201, { connection: CONNECTION, version: { package: '.', version: packVersion, status: 'draft', author: 'mock-admin', author_kind: 'person',
    reason: 'edit', built_from: 'a'.repeat(40), base_version: Number(number), created_at: iso(0) } }];
}

let runCostCap = 25;
function capsRaised(body) {
  if (typeof body.reason !== 'string' || body.reason.trim() === '') return [400, { message: 'a raise says why: reason is text of 1-500 characters' }];
  if (typeof body.max_cost_usd === 'number' && body.max_cost_usd > CEILING.max_cost_usd) {
    return [400, { message: `max_cost_usd is a positive amount, at most the deployment's $${CEILING.max_cost_usd.toFixed(2)} (-c engineeringRunCapUsd)` }];
  }
  if (typeof body.max_cost_usd === 'number' && body.max_cost_usd <= runCostCap) {
    return [409, { message: `the run's cost cap is ${String(runCostCap)} already: a raise is above it` }];
  }
  const was = runCostCap;
  if (typeof body.max_cost_usd === 'number') runCostCap = body.max_cost_usd;
  return [200, { run_id: SAMPLE_RUN_ID, status: 'raised', caps: { max_cost_usd: runCostCap, max_tokens: CEILING.max_tokens },
    was: { max_cost_usd: was, max_tokens: CEILING.max_tokens }, ceiling: CEILING }];
}

const LEARN_WEEK = '2026-W51';
const LABEL = "model text: written by Learn's model from the runs' records, unverified; a proposal is used only once a person accepts it";
const learnRecords = new Map([[`${SAMPLE_FLOW_ID}/${LEARN_WEEK}`, {
  schema: 'voc-cross-run/1', flow: SAMPLE_FLOW_ID, week: LEARN_WEEK, written_at: iso(-5 * DAY),
  analysis: { label: LABEL, outcome: 'analysed', convergence: 'The runs converge: two of three fixes passed the gate on their first attempt.',
    failures: [{ index: 1, note: 'The paging fixes miss the last page twice in a row.' }] },
  proposals: { label: LABEL, lessons: [{ role: 'fixer', statement: 'Test the last page of every paged list.' }],
    coach: [{ role: 'fixer', why: 'repeated_finding', add_instructions: ['Add a test for the last page before you submit a paging fix.'] }], dropped: [] },
  spend: { booked_as: `learn-${SAMPLE_FLOW_ID}-${LEARN_WEEK}`, cost_usd: '0.0420', cap_usd: '5.00' }, model_text: [],
}]]);
let learnStartedWeek = '';
function learnRoute(method, url, body) {
  if (url.pathname !== '/agents/engineering/learn') return null;
  if (method === 'POST') {
    if (typeof body.flow !== 'string' || body.flow === '') return [400, { message: 'the body is {flow}' }];
    if (learnStartedWeek !== '') return [409, { message: 'This week\'s pass of the flow has run already.', code: 'already_ran', week: learnStartedWeek }];
    learnStartedWeek = '2026-W52';
    return [202, { flow: body.flow, week: learnStartedWeek, status: 'asked' }];
  }
  const flow = url.searchParams.get('flow') ?? '';
  const weeks = [...learnRecords.keys()].filter((key) => key.startsWith(`${flow}/`)).map((key) => key.slice(flow.length + 1)).sort().reverse();
  const week = url.searchParams.get('week') || weeks[0];
  const record = learnRecords.get(`${flow}/${week ?? ''}`);
  if (record === undefined) return [404, { message: 'No cross-run Learn record for this flow and week' }];
  return [200, { flow, week, weeks, key: `ws/default/learn/${flow}/${week}/v1.json`, record: structuredClone(record), label: LABEL, model_text: [] }];
}

function route(method, url, body) {
  const path = url.pathname;
  const promote = PROMOTE.exec(path);
  if (promote && method === 'POST') return promoted(decodeURIComponent(promote[1]), promote[2], body);
  const edit = PACK_EDIT.exec(path);
  if (edit && method === 'POST') return packEdited(edit[3], body);
  if (path === `/agents/engineering/${SAMPLE_RUN_ID}/caps` && method === 'POST') return capsRaised(body);
  return memoryRoute(method, path, body) ?? learnRoute(method, url, body);
}

const OURS = [/^\/agents\/engineering\/memory\//, PROMOTE, PACK_EDIT, /^\/agents\/engineering\/[^/]+\/caps$/, /^\/agents\/engineering\/learn$/];

export function handleEngineeringCurationRoutes(req, res, url, send, shared) {
  if (!OURS.some((pattern) => pattern.test(url.pathname))) return false;
  if (!isAdmin()) { send(403, { message: 'Admin access required' }); return true; }
  const answer = (body) => {
    const found = route(req.method, url, body ?? {});
    send(...(found ?? [404, { message: 'Not found' }]));
  };
  if (req.method === 'POST') shared.collectJson(req, res, answer);
  else answer({});
  return true;
}
