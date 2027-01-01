import { InvokeCommand, type InvocationResponse } from '@aws-sdk/client-lambda';
import { describe, expect, it, vi } from 'vitest';
import {
  buildProxyEvent,
  CHAT_CONTEXT_RESOURCE,
  EVIDENCE_PACK_RESOURCE,
  createInternalApiInvoker,
  functionNamesFromEnv,
  invokeDomainRoute,
  MEMORY_RETRIEVE_RESOURCE,
  NEW_QUOTE_CHECK_RESOURCE,
  QUOTE_CHECK_RESOURCE,
  WORKFLOW_VALIDATE_RESOURCE,
  type ApiCall,
  type ApiFunction,
} from './internal-api.js';
import { loadChatContext } from './server/chat-context.js';
import { getProjectRoute } from './server/common.js';
import { fakeContext } from './test-fixtures.js';

const encoder = new TextEncoder();
const decoder = new TextDecoder();

const CLAIMS = {
  sub: 'sub-1',
  'cognito:groups': '[admins]',
  'cognito:username': 'alice',
  email: 'alice@example.com',
};

function proxy(statusCode: number, body?: unknown): InvocationResponse {
  return {
    StatusCode: 200,
    Payload: encoder.encode(JSON.stringify({ statusCode, body: body === undefined ? undefined : JSON.stringify(body) })),
  };
}

const DEFAULT_FUNCTIONS = { metrics: 'voc-metrics-api', projects: 'voc-projects-api' } as const;

function setup(response: InvocationResponse, functionNames: Partial<Record<ApiFunction, string>> = DEFAULT_FUNCTIONS) {
  const send = vi.fn<(command: InvokeCommand) => Promise<InvocationResponse>>(() => Promise.resolve(response));
  const invoke = createInternalApiInvoker({ send }, functionNames);
  return { send, invoke };
}

function sentEvent(send: ReturnType<typeof setup>['send']): Record<string, unknown> {
  const command = send.mock.calls.at(0)?.[0];
  const payload = command?.input.Payload;
  return payload instanceof Uint8Array ? JSON.parse(decoder.decode(payload)) : {};
}

const JOBS_CALL: ApiCall = {
  fn: 'projects',
  method: 'GET',
  path: '/projects/p1/jobs',
  resource: '/projects/{project_id}/jobs',
  pathParameters: { project_id: 'p1' },
};

describe('buildProxyEvent', () => {
  it('builds the REST v1 proxy shape the Powertools resolver routes on', () => {
    const event = buildProxyEvent({
      fn: 'metrics',
      method: 'GET',
      path: '/metrics/summary',
      resource: '/metrics/{proxy+}',
      pathParameters: { proxy: 'summary' },
      query: { days: 7, include: true, skipped: undefined },
    }, CLAIMS);

    expect(event).toStrictEqual({
      httpMethod: 'GET',
      path: '/metrics/summary',
      resource: '/metrics/{proxy+}',
      queryStringParameters: { days: '7', include: 'true' },
      pathParameters: { proxy: 'summary' },
      body: null,
      headers: { 'Content-Type': 'application/json' },
      requestContext: { authorizer: { claims: CLAIMS }, stage: 'v1' },
      isBase64Encoded: false,
    });
  });

  it('forwards only the known claim keys, and only string values', () => {
    // A variable, not a literal: the extra `token` key must reach the builder past excess-property checks.
    const claimsWithToken = { sub: 's', 'cognito:groups': '', token: 'secret' };
    const event = buildProxyEvent(JOBS_CALL, claimsWithToken);
    expect(event.requestContext).toStrictEqual({ authorizer: { claims: { sub: 's' } }, stage: 'v1' });
  });

  it('forwards the issuer and email_verified the board routes read', () => {
    const claims = { sub: 's', email: 'j@example.com', iss: 'https://cognito-idp.us-east-1.amazonaws.com/us-east-1_app', email_verified: 'true' };
    expect(buildProxyEvent(JOBS_CALL, claims).requestContext).toStrictEqual({ authorizer: { claims }, stage: 'v1' });
  });

  it("sends the caller's workspace as the X-Workspace-Id header, never as a claim", () => {
    const event = buildProxyEvent(JOBS_CALL, { ...CLAIMS, 'voc:workspace': 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8' });
    expect(event.headers).toStrictEqual({ 'Content-Type': 'application/json', 'X-Workspace-Id': 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8' });
    expect(event.requestContext).toStrictEqual({ authorizer: { claims: CLAIMS }, stage: 'v1' });
  });

  // 8.00.00 (every feature per workspace): the agents and workflows routes act in the workspace a request names, so
  // the assistant's automations calls name the run's workspace, as the web app and the MCP server do.
  it.each([
    ['/agents', '/agents'], ['/agents/ag_0123456789ab', '/agents/{id}'], ['/agents/ag_0123456789ab/runs', '/agents/{id}/runs'],
    ['/workflows', '/workflows'], ['/workflows/wf_0123456789ab', '/workflows/{id}'], ['/workflows/validate', '/workflows/validate'],
    ['/agents/ag_0123456789ab/run', '/agents/{proxy+}'], ['/agents/ag_0123456789ab/runs/rn_1/cancel', '/agents/{proxy+}'],
  ])("sends an agents call to %s with the run's workspace", (path, resource) => {
    const call: ApiCall = { fn: 'agents', method: 'GET', path, resource };
    const event = buildProxyEvent(call, { ...CLAIMS, 'voc:workspace': 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8' });
    expect(event.headers).toStrictEqual({ 'Content-Type': 'application/json', 'X-Workspace-Id': 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8' });
  });

  it("sends an agents call outside a workspace without the header: the deployment's agents", () => {
    const event = buildProxyEvent({ fn: 'agents', method: 'GET', path: '/agents', resource: '/agents' }, CLAIMS);
    expect(event.headers).toStrictEqual({ 'Content-Type': 'application/json' });
  });

  // A user's category access (8.00.00): the assistant's read names the caller's workspace, its WS#{ws}#CATEGORY_ACCESS
  // rows (its admins', by API), as the approval card's write does (frontend userExecutors.ts USER_ACCESS_SCOPE).
  it.each([['GET'], ['PUT']] as const)("sends a user's category-access %s with the caller's workspace", (method) => {
    const event = buildProxyEvent({ fn: 'users', method, path: '/users/rita/category-access',
      resource: '/users/{proxy+}' }, { ...CLAIMS, 'voc:workspace': 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8' });
    expect(event.headers).toStrictEqual({ 'Content-Type': 'application/json', 'X-Workspace-Id': 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8' });
  });

  it("sends a user's category access without a header when the caller names no workspace (the deployment's row)", () => {
    const event = buildProxyEvent({ fn: 'users', method: 'GET', path: '/users/rita/category-access',
      resource: '/users/{proxy+}' }, CLAIMS);
    expect(event.headers).toStrictEqual({ 'Content-Type': 'application/json' });
  });

  it('keeps the workspace header on the users list', () => {
    const event = buildProxyEvent({ fn: 'users', method: 'GET', path: '/users', resource: '/users' },
      { ...CLAIMS, 'voc:workspace': 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8' });
    expect(event.headers).toStrictEqual({ 'Content-Type': 'application/json', 'X-Workspace-Id': 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8' });
  });

  // 8.00.00 (W4): every workspace has its own engineering agents, so an engineering call names the caller's
  // workspace, whatever the deployment's engineering scope; one made outside any workspace names none.
  it.each([['/agents/engineering'], ['/agents/engineering/runs'], ['/agents/engineering/ER0123/steer'], ['/workflows/templates'], ['/workflows/wf_0123456789ab/expanded'], ['/agents/engineering/settings'], ['/agents/engineering/setup']])(
    "sends an engineering call to %s with the caller's workspace", (path) => {
      vi.stubEnv('ENGINEERING_WORKSPACE', 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9');
      const event = buildProxyEvent({ fn: 'agents', method: 'GET', path, resource: '/agents/{proxy+}' },
        { ...CLAIMS, 'voc:workspace': 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8' });
      vi.unstubAllEnvs();
      expect(event.headers).toStrictEqual({ 'Content-Type': 'application/json',
        'X-Workspace-Id': 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8' });
    });

  it('sends an engineering call made outside any workspace without the header', () => {
    const event = buildProxyEvent({ fn: 'agents', method: 'GET', path: '/agents/engineering/runs',
      resource: '/agents/{proxy+}' }, CLAIMS);
    expect(event.headers).toStrictEqual({ 'Content-Type': 'application/json' });
  });

  it("keeps the engineering settings and setup on the caller's workspace, as the web app does", () => {
    vi.stubEnv('ENGINEERING_WORKSPACE', 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9');
    const claims = { ...CLAIMS, 'voc:workspace': 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8' };
    const settings = buildProxyEvent({ fn: 'agents', method: 'GET', path: '/agents/engineering/settings',
      resource: '/agents/{proxy+}' }, claims);
    const setup = buildProxyEvent({ fn: 'agents', method: 'PUT', path: '/agents/engineering/setup',
      resource: '/agents/{proxy+}' }, claims);
    vi.unstubAllEnvs();
    expect([settings.headers, setup.headers]).toStrictEqual([
      { 'Content-Type': 'application/json', 'X-Workspace-Id': 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8' },
      { 'Content-Type': 'application/json', 'X-Workspace-Id': 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8' }]);
  });

  it("never gives the scope to another agents call, or to another function: they name the caller's", () => {
    vi.stubEnv('ENGINEERING_WORKSPACE', 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9');
    const claims = { ...CLAIMS, 'voc:workspace': 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8' };
    const agents = buildProxyEvent({ fn: 'agents', method: 'GET', path: '/agents/engineeringx', resource: '/agents/{proxy+}' },
      claims);
    const projects = buildProxyEvent({ ...JOBS_CALL, path: '/agents/engineering/runs' }, claims);
    vi.unstubAllEnvs();
    expect([agents.headers, projects.headers]).toStrictEqual([
      { 'Content-Type': 'application/json', 'X-Workspace-Id': 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8' },
      { 'Content-Type': 'application/json', 'X-Workspace-Id': 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8' }]);
  });

  it("keeps the workspace header on a plan's call", () => {
    const event = buildProxyEvent({ fn: 'agents', method: 'GET', path: '/agents/plans/pl_0123456789ab', resource: '/agents/{proxy+}' },
      { ...CLAIMS, 'voc:workspace': 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8' });
    expect(event.headers).toStrictEqual({ 'Content-Type': 'application/json', 'X-Workspace-Id': 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8' });
  });
});

// 7.103.00 (3h-S3a): the projects API takes the request's workspace from X-Workspace-Id once the switch's flip
// (3h-S12) turns its seam on. The assistant's project tools and its chat context reach projects only through that API,
// so the flip covers them only while every one of their calls carries the header: pinned here on the calls themselves.
describe("the assistant's project calls carry the caller's workspace", () => {
  const WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8';
  const claims = { ...CLAIMS, 'voc:workspace': WS };

  it('sends X-Workspace-Id with the chat context', async () => {
    const { send, invoke } = setup(proxy(200, { project: { name: 'P' }, personas: [], documents: [] }));
    await loadChatContext(invoke, 'p1', ['d1'], claims);
    expect(sentEvent(send)).toMatchObject({
      path: '/projects/p1/chat-context', resource: CHAT_CONTEXT_RESOURCE,
      headers: { 'Content-Type': 'application/json', 'X-Workspace-Id': WS },
    });
  });

  it.each([undefined, 'documents/d1/versions'])('sends X-Workspace-Id with a project read (%s)', async (subpath) => {
    const { send, invoke } = setup(proxy(200, {}));
    await getProjectRoute({ invoke }, fakeContext('project', {}, { claims }), 'p1', subpath);
    expect(sentEvent(send)).toMatchObject({ headers: { 'X-Workspace-Id': WS } });
  });

  it('sends X-Workspace-Id with the project list', async () => {
    const { send, invoke } = setup(proxy(200, { projects: [] }));
    await invoke({ fn: 'projects', method: 'GET', path: '/projects', resource: '/projects' }, claims);
    expect(sentEvent(send)).toMatchObject({ headers: { 'X-Workspace-Id': WS } });
  });
});

describe('createInternalApiInvoker', () => {
  it('invokes the configured function synchronously and returns the parsed body', async () => {
    const { send, invoke } = setup(proxy(200, { success: true, jobs: [] }));

    await expect(invoke(JOBS_CALL, CLAIMS)).resolves.toStrictEqual({ success: true, jobs: [] });
    expect(send.mock.calls[0]?.[0].input).toMatchObject({
      FunctionName: 'voc-projects-api',
      InvocationType: 'RequestResponse',
    });
    expect(sentEvent(send)).toMatchObject({ httpMethod: 'GET', path: '/projects/p1/jobs' });
  });

  it('allows the chat-context POST with its JSON body', async () => {
    const { send, invoke } = setup(proxy(200, { project: {}, personas: [], documents: [] }));
    await invoke({
      fn: 'projects',
      method: 'POST',
      path: '/projects/p1/chat-context',
      resource: CHAT_CONTEXT_RESOURCE,
      body: { selected_document_ids: ['d1'] },
    }, CLAIMS);
    expect(sentEvent(send)).toMatchObject({ httpMethod: 'POST', body: '{"selected_document_ids":["d1"]}' });
  });

  it('allows the personas\' evidence-pack POST, a read, on the projects function', async () => {
    const { send, invoke } = setup(proxy(200, { personas: [], missing_persona_ids: [] }));
    await invoke({
      fn: 'projects', method: 'POST', path: '/projects/p1/personas/evidence-pack', resource: EVIDENCE_PACK_RESOURCE,
      body: { persona_ids: ['a'] },
    }, CLAIMS);
    expect(sentEvent(send)).toMatchObject({ httpMethod: 'POST', path: '/projects/p1/personas/evidence-pack' });
  });

  it('allows the quote-check POST, a read of the checked text, on the projects function (8.00.00, Q5)', async () => {
    const { send, invoke } = setup(proxy(200, { content: 'x' }));
    await invoke({
      fn: 'projects', method: 'POST', path: '/projects/p1/documents/d1/quote-check', resource: QUOTE_CHECK_RESOURCE,
      body: { content: 'x' },
    }, CLAIMS);
    expect(sentEvent(send)).toMatchObject({ httpMethod: 'POST', path: '/projects/p1/documents/d1/quote-check' });
  });

  it("allows a new document's quote-check POST on the projects function (REVIEW-3 documents-01)", async () => {
    const { send, invoke } = setup(proxy(200, { content: 'x' }));
    await invoke({
      fn: 'projects', method: 'POST', path: '/projects/p1/documents/quote-check', resource: NEW_QUOTE_CHECK_RESOURCE,
      body: { content: 'x' },
    }, CLAIMS);
    expect(sentEvent(send)).toMatchObject({ httpMethod: 'POST', path: '/projects/p1/documents/quote-check' });
  });

  it('refuses any other POST before invoking', async () => {
    const { send, invoke } = setup(proxy(200, {}));
    await expect(invoke({ fn: 'projects', method: 'POST', path: '/projects', resource: '/projects' }, CLAIMS))
      .rejects.toMatchObject({ code: 'not_permitted' });
    expect(send).not.toHaveBeenCalled();
  });

  it('lets the manual import API be read only for its import history, never a parse job', async () => {
    const { send, invoke } = setup(proxy(200, { runs: [] }), { manualImport: 'voc-manual-import-api' });
    const manual = (path: string): ApiCall => ({ fn: 'manualImport', method: 'GET', path, resource: '/scrapers/manual/{proxy+}' });
    await invoke(manual('/scrapers/manual/history'), CLAIMS);
    await invoke(manual('/scrapers/manual/history/0b6c7d4e-1f2a-4b3c-8d9e-0f1a2b3c4d5e'), CLAIMS);
    for (const path of ['/scrapers/manual/parse/job-1', '/scrapers/manual/history/a/b', '/scrapers/manual/historyx']) {
      await expect(invoke(manual(path), CLAIMS)).rejects.toMatchObject({ code: 'not_permitted' });
    }
    expect(send).toHaveBeenCalledTimes(2);
  });

  it('allows the memory-recall and workflow-validate POSTs on their owning functions only', async () => {
    const { send, invoke } = setup(proxy(200, {}), { memory: 'voc-memory-api', agents: 'voc-agents-api', projects: 'p' });
    await invoke({ fn: 'memory', method: 'POST', path: '/memory/retrieve', resource: MEMORY_RETRIEVE_RESOURCE, body: { query: 'q' } }, CLAIMS);
    await invoke({ fn: 'agents', method: 'POST', path: '/workflows/validate', resource: WORKFLOW_VALIDATE_RESOURCE, body: {} }, CLAIMS);
    expect(send.mock.calls.map((call) => call[0].input.FunctionName)).toStrictEqual(['voc-memory-api', 'voc-agents-api']);
    // The right resource on the wrong function is refused.
    await expect(invoke({ fn: 'projects', method: 'POST', path: '/memory/retrieve', resource: MEMORY_RETRIEVE_RESOURCE }, CLAIMS))
      .rejects.toMatchObject({ code: 'not_permitted' });
    expect(send).toHaveBeenCalledTimes(2);
  });

  it.each([
    ['memory', '/memory/m1/forget', MEMORY_RETRIEVE_RESOURCE],
    ['agents', '/agents/a1/run', WORKFLOW_VALIDATE_RESOURCE],
    ['projects', '/projects/p1/documents/merge', CHAT_CONTEXT_RESOURCE],
    ['projects', '/projects//chat-context', CHAT_CONTEXT_RESOURCE],
    ['projects', '/projects/p1/chat-context/x', CHAT_CONTEXT_RESOURCE],
    ['projects', '/projects/p1/documents', CHAT_CONTEXT_RESOURCE],
    ['memory', '/memory/forget', MEMORY_RETRIEVE_RESOURCE],
    // The refresh is a write: it never rides the pack's read resource.
    ['projects', '/projects/p1/personas/p2/evidence/refresh', EVIDENCE_PACK_RESOURCE],
    ['projects', '/projects/p1/personas/evidence', EVIDENCE_PACK_RESOURCE],
    // (Q5) the save itself never rides the check's read resource.
    ['projects', '/projects/p1/documents/d1', QUOTE_CHECK_RESOURCE],
    ['projects', '/projects/p1/documents/d1/versions/v1/restore', QUOTE_CHECK_RESOURCE],
    // (REVIEW-3) nor the create the new document's check's
    ['projects', '/projects/p1/documents', NEW_QUOTE_CHECK_RESOURCE],
    ['projects', '/projects/p1/documents/d1/quote-check', NEW_QUOTE_CHECK_RESOURCE],
  ] as const)('refuses a %s write path smuggled under an allowlisted read resource (%s)', async (fn, path, resource) => {
    const { send, invoke } = setup(proxy(200, {}), { memory: 'm', agents: 'a', projects: 'p' });
    await expect(invoke({ fn, method: 'POST', path, resource }, CLAIMS)).rejects.toMatchObject({ code: 'not_permitted' });
    expect(send).not.toHaveBeenCalled();
  });

  it('refuses an unconfigured function and a blank subject before invoking', async () => {
    const { send, invoke } = setup(proxy(200, {}));
    await expect(invoke({ fn: 'scrapers', method: 'GET', path: '/scrapers', resource: '/scrapers' }, CLAIMS))
      .rejects.toMatchObject({ code: 'not_configured' });
    await expect(invoke(JOBS_CALL, { sub: '  ' })).rejects.toMatchObject({ code: 'not_permitted' });
    expect(send).not.toHaveBeenCalled();
  });

  it('never relays 5xx text', async () => {
    const { invoke } = setup(proxy(500, { error: 'Internal server error', message: 'Traceback (most recent call…' }));
    const failure = invoke(JOBS_CALL, CLAIMS);
    await expect(failure).rejects.toMatchObject({ code: 'unavailable' });
    await expect(failure).rejects.not.toThrow('Traceback');
  });

  it.each([
    ['no payload', { StatusCode: 200 }],
    ['a non-proxy payload', { StatusCode: 200, Payload: encoder.encode('[1,2]') }],
    ['a non-JSON body', { StatusCode: 200, Payload: encoder.encode(JSON.stringify({ statusCode: 200, body: '<html>' })) }],
  ])('treats %s as unavailable', async (_label, response: InvocationResponse) => {
    const { invoke } = setup(response);
    await expect(invoke(JOBS_CALL, CLAIMS)).rejects.toMatchObject({ code: 'unavailable' });
  });
});

describe('functionNamesFromEnv', () => {
  it('reads every function env var and skips unset ones', () => {
    expect(functionNamesFromEnv({
      METRICS_FUNCTION: 'm',
      PROJECTS_FUNCTION: 'p',
      FEEDBACK_FORMS_FUNCTION: 'f',
      SETTINGS_FUNCTION: 's',
      SCRAPERS_FUNCTION: 'c',
      MEMORY_FUNCTION: 'y',
      AGENTS_FUNCTION: 'a',
      USERS_FUNCTION: 'u',
      RADAR_FUNCTION: 'r',
    })).toStrictEqual({
      metrics: 'm', projects: 'p', feedbackForms: 'f', settings: 's', scrapers: 'c', memory: 'y', agents: 'a', users: 'u',
      radar: 'r',
    });
    expect(functionNamesFromEnv({ PROJECTS_FUNCTION: 'p', SETTINGS_FUNCTION: '' })).toStrictEqual({ projects: 'p' });
  });
});

describe('the Users function is GET-only (user administration writes are client tools)', () => {
  const users = { users: 'voc-users-api' };

  it('invokes GET /users and GET /users/{username}/category-access as the caller', async () => {
    const { send, invoke } = setup(proxy(200, { success: true, users: [] }), users);
    await expect(invoke({ fn: 'users', method: 'GET', path: '/users', resource: '/users' }, CLAIMS))
      .resolves.toStrictEqual({ success: true, users: [] });
    await invoke({
      fn: 'users', method: 'GET', path: '/users/u1/category-access', resource: '/users/{proxy+}', pathParameters: { proxy: 'u1/category-access' },
    }, CLAIMS);
    expect(send.mock.calls.map((call) => call[0].input.FunctionName)).toStrictEqual(['voc-users-api', 'voc-users-api']);
    expect(sentEvent(send)).toMatchObject({ path: '/users', requestContext: { authorizer: { claims: CLAIMS } } });
  });

  it.each([
    ['POST /users', { fn: 'users', method: 'POST', path: '/users', resource: '/users', body: { email: 'x@example.com' } }],
    ['a POST on a user sub-route', { fn: 'users', method: 'POST', path: '/users/u1/group', resource: '/users/{proxy+}', body: { group: 'admins' } }],
    ['a read POST of another function', { fn: 'users', method: 'POST', path: '/memory/retrieve', resource: MEMORY_RETRIEVE_RESOURCE, body: {} }],
  ] as const)('refuses %s before any invoke', async (_label, call) => {
    const { send, invoke } = setup(proxy(200, {}), users);
    await expect(invoke(call, CLAIMS)).rejects.toMatchObject({ code: 'not_permitted' });
    expect(send).not.toHaveBeenCalled();
  });
});

describe('the event carries no empty maps', () => {
  it('sends null query and path parameters when none are set', () => {
    const event = buildProxyEvent({ ...JOBS_CALL, pathParameters: {}, query: { skipped: undefined } }, CLAIMS);
    expect([event.queryStringParameters, event.pathParameters]).toStrictEqual([null, null]);
    expect(buildProxyEvent({ fn: 'metrics', method: 'GET', path: '/x', resource: '/x' }, CLAIMS).queryStringParameters).toBeNull();
  });
});

describe('every refusal and failure names its cause', () => {
  const LABELS = [
    ['metrics', 'Metrics'],
    ['projects', 'Projects'],
    ['feedbackForms', 'Feedback forms'],
    ['settings', 'Settings'],
    ['scrapers', 'Scrapers'],
    ['memory', 'Memory'],
    ['agents', 'Autonomous agents'],
    ['users', 'Users'],
  ] as const;
  const call = (fn: ApiFunction): ApiCall => ({ fn, method: 'GET', path: '/x', resource: '/x' });

  it.each(LABELS)('names the unconfigured %s API', async (fn, label) => {
    const { invoke } = setup(proxy(200, {}), {});
    await expect(invoke(call(fn), CLAIMS)).rejects.toThrow(`The ${label} API is not configured for the assistant.`);
  });

  it.each(LABELS)('names the failing %s service', async (fn, label) => {
    const { invoke } = setup(proxy(503, {}), { [fn]: 'f' });
    await expect(invoke(call(fn), CLAIMS)).rejects.toThrow(`The ${label} service failed (HTTP 503). Try again later.`);
  });

  it.each([['an Error', new Error('arn:aws:iam::123'), 'Error'], ['a non-Error', 'boom', 'unknown']])(
    'names the unreachable service and logs only the route and the error name, for %s',
    async (_label, failure: unknown, name) => {
      const warn = vi.spyOn(console, 'warn').mockImplementation(() => {});
      const send = vi.fn<(command: InvokeCommand) => Promise<InvocationResponse>>(() => Promise.reject(failure));
      const invoke = createInternalApiInvoker({ send }, DEFAULT_FUNCTIONS);
      await expect(invoke(JOBS_CALL, CLAIMS)).rejects.toThrow('The Projects service could not be reached. Try again later.');
      expect(warn.mock.calls).toStrictEqual([[`internal-api: invoke failed for GET /projects/{project_id}/jobs: ${name}`]]);
      warn.mockRestore();
    },
  );

  it('refuses a write and a blank subject with their own sentences', async () => {
    const { invoke } = setup(proxy(200, {}));
    await expect(invoke({ fn: 'projects', method: 'POST', path: '/projects', resource: '/projects' }, CLAIMS))
      .rejects.toThrow('The assistant can only read data; that request is not allowed.');
    await expect(invoke(JOBS_CALL, { sub: ' ' })).rejects.toThrow('The caller identity is missing.');
  });

  it.each([
    [401, { message: 'expired' }, 'not_permitted', 'Not permitted — the signed-in user does not have access to this: expired'],
    [403, {}, 'not_permitted', 'Not permitted — the signed-in user does not have access to this.'],
    [404, undefined, 'not_found', 'Not found.'],
    [404, ['nope'], 'not_found', 'Not found.'],
    [404, { error: '', message: 'gone' }, 'not_found', 'Not found: gone'],
    [413, { error: 7 }, 'too_large', 'Too large.'],
    [400, { error: 'e'.repeat(201) }, 'invalid_input', `Invalid request: ${'e'.repeat(200)}…`],
    [499, { error: 'x' }, 'invalid_input', 'Invalid request: x'],
    [300, { error: 'x' }, 'unavailable', 'The Projects service failed (HTTP 300). Try again later.'],
    [399, { error: 'x' }, 'unavailable', 'The Projects service failed (HTTP 399). Try again later.'],
    [199, { ok: true }, 'unavailable', 'The Projects service failed (HTTP 199). Try again later.'],
  ])('maps HTTP %i with body %j to %s: %s', async (status, body, code, message) => {
    const { invoke } = setup(proxy(status, body));
    await expect(invoke(JOBS_CALL, CLAIMS)).rejects.toMatchObject({ code, message });
  });

  it('keeps a 4xx refusal\u2019s own code, and the automations a shared_flow names (7.52.00)', async () => {
    const usedBy = { automations: [{ agent_id: 'ag_1', name: 'Bug fixer' }, { name: 7 }, 'x', { name: 'n'.repeat(201) }], flows: [] };
    await expect(setup(proxy(409, { error: 'other automations run this flow', code: 'shared_flow', used_by: usedBy })).invoke(JOBS_CALL, CLAIMS))
      .rejects.toMatchObject({ code: 'invalid_input', serverCode: 'shared_flow', automations: ['Bug fixer', `${'n'.repeat(200)}…`] });
    await expect(setup(proxy(409, { error: 'stale' })).invoke(JOBS_CALL, CLAIMS))
      .rejects.toMatchObject({ code: 'invalid_input', serverCode: undefined, automations: [] });
    await expect(setup(proxy(409, { error: 'x', code: 'Not A Code' })).invoke(JOBS_CALL, CLAIMS))
      .rejects.toMatchObject({ serverCode: undefined, automations: [] });
    await expect(setup(proxy(403, { error: 'x', code: 'shared_flow' })).invoke(JOBS_CALL, CLAIMS))
      .rejects.toMatchObject({ code: 'not_permitted', serverCode: undefined });
  });

  it('accepts the 2xx edges and an empty body', async () => {
    await expect(setup(proxy(200, { a: 1 })).invoke(JOBS_CALL, CLAIMS)).resolves.toStrictEqual({ a: 1 });
    await expect(setup(proxy(299, { a: 2 })).invoke(JOBS_CALL, CLAIMS)).resolves.toStrictEqual({ a: 2 });
    await expect(setup(proxy(204)).invoke(JOBS_CALL, CLAIMS)).resolves.toBeUndefined();
    await expect(setup(proxy(200, null)).invoke(JOBS_CALL, CLAIMS)).resolves.toBeNull();
  });

  it('refuses a valid answer that came with a FunctionError', async () => {
    const { invoke } = setup({ StatusCode: 200, FunctionError: 'Unhandled', Payload: proxy(200, { a: 1 }).Payload });
    await expect(invoke(JOBS_CALL, CLAIMS)).rejects.toMatchObject({
      code: 'unavailable', message: 'The Projects service could not be reached. Try again later.',
    });
  });
});

// 8.00.00 (every feature per workspace): the transport sends every call with the run's workspace, through both the
// read-only invoker and the plan step's write transport: the automations, the engineering family and a user's category
// access included; a run outside any workspace sends none.
describe('the workspace header on the invoked calls', () => {
  const WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8';
  const IN_WS = { ...CLAIMS, 'voc:workspace': WS };
  const WITH = { 'Content-Type': 'application/json', 'X-Workspace-Id': WS };
  const WITHOUT = { 'Content-Type': 'application/json' };
  const sentHeaders = (send: ReturnType<typeof vi.fn<(command: InvokeCommand) => Promise<InvocationResponse>>>) =>
    send.mock.calls.map(([command]) => {
      const payload = command.input.Payload;
      return payload instanceof Uint8Array ? (JSON.parse(decoder.decode(payload)) as { headers: unknown }).headers : null;
    });

  it.each([
    ['/agents/engineering/er_0123456789abcdefghijklmnop', '/agents/engineering/{run_id}'],
    ['/agents/engineering', '/agents/engineering'],
    ['/workflows/templates', '/workflows/templates'],
    ['/workflows/wf_0123456789ab/expanded', '/workflows/{id}/expanded'],
  ])("sends the engineering family %s with the caller's workspace", (path, resource) => {
    const call: ApiCall = { fn: 'agents', method: 'GET', path, resource };
    expect(buildProxyEvent(call, IN_WS).headers).toStrictEqual(WITH);
  });

  it("sends a user's category access with the header, as every other call", () => {
    const access: ApiCall = { fn: 'users', method: 'GET', path: '/users/rita/category-access', resource: '/users/{proxy+}' };
    expect(buildProxyEvent(access, IN_WS).headers).toStrictEqual(WITH);
    expect(buildProxyEvent(JOBS_CALL, IN_WS).headers).toStrictEqual(WITH);
  });

  it("sends the plan step's write transport an agents call with the plan's workspace, and none outside one", async () => {
    const send = vi.fn<(command: InvokeCommand) => Promise<InvocationResponse>>(() => Promise.resolve(proxy(200, { items: [] })));
    const call: ApiCall = { fn: 'agents', method: 'POST', path: '/agents/ag_0123456789ab/run', resource: '/agents/{proxy+}' };
    await invokeDomainRoute({ send }, { agents: 'voc-agents-api' }, call, IN_WS);
    await invokeDomainRoute({ send }, { agents: 'voc-agents-api' }, call, CLAIMS);
    expect(sentHeaders(send)).toStrictEqual([WITH, WITHOUT]);
  });

  it("sends the read-only invoker's agents list with the run's workspace", async () => {
    const send = vi.fn<(command: InvokeCommand) => Promise<InvocationResponse>>(() => Promise.resolve(proxy(200, { items: [] })));
    const invoke = createInternalApiInvoker({ send }, { agents: 'voc-agents-api' });
    await invoke({ fn: 'agents', method: 'GET', path: '/agents', resource: '/agents' }, IN_WS);
    expect(sentHeaders(send)).toStrictEqual([WITH]);
  });
});
