// A repository connection's own benchmark cases (8.00.00, G251; lambda/shared/agents_engineering_bench_routes.py over
// lambda/engineering/benchmark/connection_cases.py), in their wire shape, for `npm run dev`. Stateful for the process:
//   GET /agents/engineering/connections/<id>/benchmark-cases
//       → {connection, cases: [{id, version, kind, title, retired, by, at}], max_live}
//   PUT /agents/engineering/connections/<id>/benchmark-cases/<case>
//       {expected_version, case: {record, files}, reason?}   a new version of the case (0: a new case)
//       {expected_version, retired: true, reason?}           its retirement, a version of its own
//       → {connection, case: {id, version, kind, title, retired, by, at}}
// The server's answers: 400 for a connection or case id off its shape, a body of neither shape, a case that does not
// load as the benchmark loads it (here: a `voc-bench/1` record of its fields whose id is the path's, 1-100 fixture files
// as text) or past the live cases' bound; 404 for the retirement of a case not stored; 409 when the case moved since
// the screen read it (`expected_version`). Errors are `{success: false, error}`. Nothing is ever deleted: a change is a
// new version, a retired case comes back with its next one.
// The sample connection `storefront` (mock-engineering-runs.js) holds one live case and one retired; any other
// connection starts with none. MOCK_AGENTS_NON_ADMIN=1 makes the caller a non-admin: 403, as the server answers.
// Wired into mock-server.js by handleDomainModules right after the skills' routes, before the connections' and the
// runs' routes (which would read `benchmark-cases` as a connection's sub-route or a run id).

const CASES_PATH = /^\/agents\/engineering\/connections\/([^/]+)\/benchmark-cases(?:\/([^/]+))?$/;
const CONNECTION = /^[A-Za-z0-9][A-Za-z0-9_-]{0,127}$/;
const CASE_ID = /^(?:[a-z0-9][a-z0-9-]{0,62}|ws_[0-7][0-9A-HJKMNP-TV-Z]{25})$/;
const MAX_LIVE = 10;
const MAX_FILES = 100;
const MAX_REASON = 2000;
const MAX_TITLE = 200;
const KINDS = new Set(['bug', 'review', 'feature']);
const RECORD_FIELDS = ['schema', 'id', 'kind', 'title', 'task', 'fixture', 'check'];
const BODY = '{expected_version, case: {record, files}, reason?} or {expected_version, retired: true, reason?}';
const CALLER = 'admin-demo';
const isAdmin = () => process.env.MOCK_AGENTS_NON_ADMIN !== '1';
const daysAgo = (n) => new Date(Date.now() - n * 86_400_000).toISOString();
const refused = (status, error) => [status, { success: false, error }];

/** Each connection's cases by id, as Maps: a request's ids are keys, never property names (CodeQL
 * js/remote-property-injection). A case is its current line (each change a version of its own on the server). */
const STORE = new Map([['storefront', new Map([
  ['cart-total-bug', {
    line: { id: 'cart-total-bug', version: 2, kind: 'bug', title: 'A cart of one item totals zero', retired: false, by: CALLER, at: daysAgo(3) },
  }],
  ['coupon-review', {
    line: { id: 'coupon-review', version: 2, kind: 'review', title: 'A coupon applied twice is not flagged', retired: true, by: CALLER, at: daysAgo(9) },
  }],
])]]);

function casesOf(connection) {
  if (!STORE.has(connection)) STORE.set(connection, new Map());
  return STORE.get(connection);
}

const linesOf = (connection) => [...(STORE.get(connection)?.values() ?? [])]
  .map((stored) => stored.line)
  .sort((a, b) => a.id.localeCompare(b.id));

const isObject = (value) => typeof value === 'object' && value !== null && !Array.isArray(value);

/** Why `kase` ({record, files}) does not load as the benchmark loads it, or '' (a case's main rules only). */
function caseProblem(caseId, kase) {
  if (!isObject(kase) || Object.keys(kase).sort().join(',') !== 'files,record') return 'case is {record, files}';
  const { record, files } = kase;
  if (!isObject(record) || record.schema !== 'voc-bench/1' || record.id !== caseId) {
    return "a connection's case is a voc-bench/1 record whose id is the case's";
  }
  const fields = Object.keys(record);
  if (fields.length !== RECORD_FIELDS.length || !RECORD_FIELDS.every((name) => fields.includes(name))) {
    return `the case does not load: a case's record holds ${RECORD_FIELDS.join(', ')}`;
  }
  if (!KINDS.has(record.kind)) return "the case does not load: a case's kind is one of bug, feature, review";
  if (typeof record.title !== 'string' || record.title.trim() === '' || record.title.length > MAX_TITLE) {
    return `the case does not load: a case's title is 1-${MAX_TITLE} characters`;
  }
  if (!isObject(files)) return "a connection's case is {id, record, files}";
  const texts = Object.values(files);
  if (texts.length === 0 || texts.length > MAX_FILES) return `a connection's case holds 1-${MAX_FILES} fixture files`;
  if (!texts.every((text) => typeof text === 'string')) return 'a fixture file is text';
  return '';
}

/** The body when it is one of BODY's two shapes, else null. */
function changeOf(body) {
  if (!isObject(body)) return null;
  const keys = Object.keys(body);
  const known = keys.every((key) => ['expected_version', 'case', 'retired', 'reason'].includes(key)) && 'expected_version' in body;
  const one = ('case' in body) !== ('retired' in body) && (body.retired === undefined || body.retired === true);
  const reason = body.reason === undefined || typeof body.reason === 'string';
  return known && one && reason ? body : null;
}

function save(connection, caseId, body) {
  const change = changeOf(body);
  if (change === null) return refused(400, `the body is ${BODY}`);
  const seen = change.expected_version;
  if (!Number.isInteger(seen) || seen < 0 || seen >= 999_999) {
    return refused(400, 'expected_version is the version the screen showed, 0 for a new case');
  }
  const reason = (change.reason ?? '').trim();
  if (reason.length > MAX_REASON) return refused(400, `a change names who made it, and a reason of at most ${MAX_REASON} characters`);
  const cases = casesOf(connection);
  const stored = cases.get(caseId);
  const retiring = change.retired === true;
  if (retiring && stored === undefined) return refused(404, `no case ${caseId} to retire`);
  if (!retiring) {
    const problem = caseProblem(caseId, change.case);
    if (problem) return refused(400, problem);
    const live = [...cases.values()].filter((other) => !other.line.retired && other.line.id !== caseId).length;
    if (live >= MAX_LIVE) return refused(400, `a connection runs at most ${MAX_LIVE} cases of its own: retire one first`);
  }
  if ((stored?.line.version ?? 0) !== seen) return refused(409, 'the case changed since you opened it: read it again');
  const record = retiring ? null : change.case.record;
  const line = {
    id: caseId, version: seen + 1, kind: record?.kind ?? stored.line.kind, title: record?.title ?? stored.line.title,
    retired: retiring, by: CALLER, at: new Date().toISOString(),
  };
  cases.set(caseId, { line });
  return [200, { connection, case: line }];
}

export function handleEngineeringBenchCaseRoutes(req, res, url, send, shared) {
  const match = CASES_PATH.exec(url.pathname);
  if (!match) return false;
  const connection = decodeURIComponent(match[1]);
  const caseId = match[2] === undefined ? null : decodeURIComponent(match[2]);
  const method = caseId === null ? 'GET' : 'PUT';
  if (req.method !== method) send(405, { message: 'Method not allowed' });
  else if (!isAdmin()) send(403, { message: 'Admin access required' });
  else if (!CONNECTION.test(connection)) send(...refused(400, 'a connection id is its letters, digits and hyphens'));
  else if (caseId === null) send(200, { connection, cases: linesOf(connection), max_live: MAX_LIVE });
  else if (!CASE_ID.test(caseId)) send(...refused(400, 'a case id is lower case letters, digits and hyphens, at most 63'));
  else shared.collectJson(req, res, (body) => send(...save(connection, caseId, body ?? {})));
  return true;
}
