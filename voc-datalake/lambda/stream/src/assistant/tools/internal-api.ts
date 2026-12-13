/**
 * Internal API invoker — read-only delegation from the assistant to the Python
 * domain API Lambdas.
 *
 * Generalises the removed project-chat Projects client and mirrors
 * `lambda/shared/mcp_delegate.py`: the assistant does not re-implement a route,
 * it invokes the Lambda that owns it with a synthetic API Gateway REST (v1)
 * proxy event whose authorizer claims are the CALLER'S forwarded claims. Every
 * route's validation, error mapping and authorization therefore applies to the
 * assistant exactly as it applies to the signed-in user's own requests.
 *
 * Only GET is allowed, plus the internal reads that are POSTs (`READ_POSTS`:
 * project chat context, the library's context, the personas' evidence pack, memory recall, workflow
 * validation, scraper URL analysis — each pinned to its owning function). Writes never go through here — they
 * are client tools executed by the SPA after human approval.
 *
 * The Powertools resolver routes on `httpMethod` + `path`; `resource` and
 * `pathParameters` are set for fidelity with what API Gateway delivers.
 */
import { InvokeCommand, LambdaClient, type InvocationResponse } from '@aws-sdk/client-lambda';
import { z } from 'zod';
import { runsWorkspace } from '../plan/agent-runs-scope.js';
import type { CallerClaims } from '../types.js';
import { AssistantToolError, type ServerRefusal } from './errors.js';
import { isRecord } from '../../lib/is-record.js';
import { clip, firstString } from './format.js';

const API_FUNCTIONS = [
  'metrics', 'projects', 'feedbackForms', 'settings', 'scrapers', 'memory', 'agents', 'users', 'integrations', 'feedbackEdit',
  'radar', 'engagement', 'manualImport',
] as const;
export type ApiFunction = (typeof API_FUNCTIONS)[number];

/** Env var holding each function's name (set by the stack). */
const API_FUNCTION_ENV: Record<ApiFunction, string> = {
  metrics: 'METRICS_FUNCTION',
  projects: 'PROJECTS_FUNCTION',
  feedbackForms: 'FEEDBACK_FORMS_FUNCTION',
  settings: 'SETTINGS_FUNCTION',
  scrapers: 'SCRAPERS_FUNCTION',
  memory: 'MEMORY_FUNCTION',
  agents: 'AGENTS_FUNCTION',
  // The Users API (admin-only routes): GET only — user administration writes
  // are client tools the SPA executes after approval.
  users: 'USERS_FUNCTION',
  // Only the plan-step runner (plan-step/, voc-plan-step) sets these two: the
  // writes plans make through them (app connectors, source runs, a review's
  // category) are client tools in the stream Lambda, which never sets them.
  integrations: 'INTEGRATIONS_FUNCTION',
  feedbackEdit: 'FEEDBACK_EDIT_FUNCTION',
  // Other brands (`get_radar`, docs/radar.md): GET only.
  radar: 'RADAR_FUNCTION',
  // Participant lists (`list_participant_lists`, docs/participants.md): GET only; the
  // list and member writes are client tools the SPA executes after approval.
  engagement: 'ENGAGEMENT_FUNCTION',
  // Import runs (`list_import_runs`, docs/import-history.md): GET /scrapers/manual/history only, admin-only there;
  // every import itself is a client tool the SPA executes after approval.
  manualImport: 'MANUAL_IMPORT_FUNCTION',
};

const API_LABEL: Record<ApiFunction, string> = {
  metrics: 'Metrics',
  projects: 'Projects',
  feedbackForms: 'Feedback forms',
  settings: 'Settings',
  scrapers: 'Scrapers',
  memory: 'Memory',
  agents: 'Autonomous agents',
  users: 'Users',
  integrations: 'Integrations',
  feedbackEdit: 'Feedback edit',
  radar: 'Radar',
  engagement: 'Participants',
  manualImport: 'Imports',
};

/** A read despite the verb: the project chat context. */
export const CHAT_CONTEXT_RESOURCE = '/projects/{project_id}/chat-context';
/** A read despite the verb: semantic memory recall (top-K for a query; refreshes `last_used_at` only). */
export const MEMORY_RETRIEVE_RESOURCE = '/memory/retrieve';
/** A read despite the verb: dry-run validation of a workflow definition (stores nothing). */
export const WORKFLOW_VALIDATE_RESOURCE = '/workflows/validate';
/**
 * Starts selector suggestions for a page as an assist job (admin-only route;
 * fetches the URL through the SSRF-safe opener, asks Bedrock in the scrapers
 * worker). It writes only its own job row, under the caller's `ASSIST#` key —
 * never scraper configuration; the result is read back with GET
 * /scrapers/jobs/{id}.
 */
export const SCRAPER_ANALYZE_RESOURCE = '/scrapers/analyze-url';

/**
 * The Documents Library's read for the assistant (lambda/shared/library_routes.py `library_context`): the mentioned or
 * searched items' passages and, for a document Converse takes as it is, a 5-minute presigned GET (never its bytes:
 * a synchronous Lambda answer is capped at 6 MB). Read with the caller's own access; it writes nothing.
 */
export const LIBRARY_CONTEXT_RESOURCE = '/projects/library/context';

/**
 * A read despite the verb: the personas' evidence pack for a focus group (lambda/shared/persona_grounding_routes.py),
 * each persona's cited and fresh reviews as the caller may see them (their category and source access). It writes
 * nothing.
 */
export const EVIDENCE_PACK_RESOURCE = '/projects/{project_id}/personas/evidence-pack';

/**
 * The only non-GET routes this invoker may call, each pinned to the function
 * that owns it — reads that carry a body. Anything else that is not a GET is
 * refused before an invoke.
 */
const READ_POSTS: ReadonlyMap<string, ApiFunction> = new Map([
  [CHAT_CONTEXT_RESOURCE, 'projects'],
  [LIBRARY_CONTEXT_RESOURCE, 'projects'],
  [EVIDENCE_PACK_RESOURCE, 'projects'],
  [MEMORY_RETRIEVE_RESOURCE, 'memory'],
  [WORKFLOW_VALIDATE_RESOURCE, 'agents'],
  [SCRAPER_ANALYZE_RESOURCE, 'scrapers'],
]);

type QueryValue = string | number | boolean | undefined;

export interface ApiCall {
  fn: ApiFunction;
  /** PUT and DELETE are refused by this module's invoker; only the plan-step runner sends them. */
  method: 'GET' | 'POST' | 'PUT' | 'DELETE';
  /** Concrete path without the stage prefix, e.g. `/projects/p1/jobs`. */
  path: string;
  /** Templated route, e.g. `/projects/{project_id}/jobs`. */
  resource: string;
  pathParameters?: Record<string, string>;
  query?: Record<string, QueryValue>;
  body?: unknown;
}

/** Invoke a route as the caller; resolves to the parsed 2xx JSON body. */
export type ApiInvoker = (call: ApiCall, claims: CallerClaims) => Promise<unknown>;

export interface LambdaInvoker {
  send(command: InvokeCommand): Promise<InvocationResponse>;
}

const proxyResponseSchema = z.object({
  statusCode: z.number().int(),
  body: z.string().nullish(),
});

/** What `parseJson` answers for text that is not JSON (distinct from a JSON `null`). */
const NOT_JSON: unique symbol = Symbol();

const encoder = new TextEncoder();
const decoder = new TextDecoder();
const MAX_ERROR_TEXT = 200;

/**
 * Only these claim keys are forwarded, and only when they are strings. The two
 * `voc:` keys here are set only by the plan runtime (a plan acting for its approver);
 * the stream Lambda's own claims never carry them (runtime/event.ts reads the
 * Cognito keys alone, plus `voc:workspace`, which is sent as a header, never as a
 * claim: `buildProxyEvent`). `iss` and `email_verified` are the app-pool authorizer's
 * own claims, which the board routes (`/feature-requests/*`) read.
 */
const FORWARDED_CLAIM_KEYS = [
  'sub', 'cognito:groups', 'cognito:username', 'email', 'iss', 'email_verified', 'voc:acting_subject', 'voc:principal',
] as const;

function forwardedClaims(claims: CallerClaims): Record<string, string> {
  const out: Record<string, string> = {};
  for (const key of FORWARDED_CLAIM_KEYS) {
    const value = claims[key];
    if (typeof value === 'string' && value.length > 0) out[key] = value;
  }
  return out;
}

/** API Gateway delivers strings; booleans as `true`/`false` (see mcp_delegate `_stringify`). */
function queryParameters(query: ApiCall['query']): Record<string, string> | null {
  if (!query) return null;
  const out: Record<string, string> = {};
  for (const [key, value] of Object.entries(query)) {
    if (value === undefined) continue;
    out[key] = String(value);
  }
  return Object.keys(out).length > 0 ? out : null;
}

/**
 * The headers of a domain call: JSON, and the caller's workspace as `X-Workspace-Id` when their request named one
 * (docs/multi-workspace.md "Request flow": the domain Lambda resolves the caller's membership of it, exactly as for
 * the caller's own request). No Authorization header (the domain function must not see a token) and no
 * Accept-Encoding (this module decodes plain JSON).
 */
function proxyHeaders(call: ApiCall, claims: CallerClaims, moved: boolean): Record<string, string> {
  const workspace = namedWorkspace(call, claims, moved);
  return {
    'Content-Type': 'application/json',
    ...(typeof workspace === 'string' ? { 'X-Workspace-Id': workspace } : {}),
  };
}

/** A user's category access (`/users/{username}/category-access`): the assistant's tools, like Administration, act on
 *  the deployment's row (7.456.00), so its read and the write checked against it name one row. */
const USER_ACCESS_PATH = /^\/users\/[^/]+\/category-access$/;

/** The engineering family's routes on the agents API (`/agents/engineering/*`, the workflow templates and a
 *  workflow's expanded view; LOCKSTEP with lambda/shared/engineering_workspace.py `_FAMILY`, the same full match):
 *  with the projects' switch on a header there answers 409 `not_per_workspace_yet`
 *  (lambda/shared/engineering_workspace.py), so they go without one, moved or not, while the engineering scope is
 *  `default`; once it is default's id they name it ({@link namedWorkspace}, 3g3-c slice 3b). */
const ENGINEERING_PATH = /^\/agents\/engineering(?:\/|$)|^\/workflows\/templates$|^\/workflows\/[^/]+\/expanded$/;
/** The engineering pages per workspace: settings and setup (LOCKSTEP with frontend/src/api/client.ts). */
const PER_WORKSPACE_PATH = /^\/agents\/engineering\/(?:settings|setup)$/;

/**
 * Whether a call goes without the workspace header (7.80.00, docs/multi-workspace.md 3g3-a): the agents API's calls
 * but a plan's. Since 7.80.00 its agents and workflows routes act in the workspace a request names, while the web
 * app and the assistant keep the deployment's agents until a workspace's Agents page ships (3g3-ui-agents); its
 * engineering routes read no header anyway, and a plan (the approver's own) keeps its workspace. Once the deployment
 * has moved into default (`moved`: the route split, slice D) its agents are default's: the agents calls send the
 * workspace header (outside a workspace they would answer the move's 409), but the engineering family's
 * ({@link ENGINEERING_PATH}); a user's category access stays the deployment's row (docs (e4), owed on its own).
 */
export function deploymentScoped(call: ApiCall, moved: boolean = false): boolean {
  if (call.fn === 'users') return USER_ACCESS_PATH.test(call.path);
  if (call.fn !== 'agents') return false;
  if (ENGINEERING_PATH.test(call.path)) return true;
  return !moved && !call.path.startsWith('/agents/plans');
}

/**
 * The workspace a call names (3g3-c slice 3b): for the engineering family ({@link ENGINEERING_PATH}) the engineering
 * scope's, once `ENGINEERING_WORKSPACE` names one (`runsWorkspace`: default's id, from M3's step 7 deploy), never the
 * caller's, since those routes act there and answer any other request 409 (lambda/shared/deployment_freeze_routes.py
 * `opened_in`, engineering_workspace.py); none for a deployment-scoped call ({@link deploymentScoped}, the engineering
 * family's while the scope is `default`); else the caller's own.
 */
function namedWorkspace(call: ApiCall, claims: CallerClaims, moved: boolean): string | undefined {
  // The engineering pages per workspace (lambda/shared/engineering_workspace.py `MOVED`: settings and setup) act in
  // the workspace a request names: the caller's own, as the web app's requestScope keeps them.
  if (call.fn === 'agents' && PER_WORKSPACE_PATH.test(call.path)) return claims['voc:workspace'];
  if (call.fn === 'agents' && ENGINEERING_PATH.test(call.path)) return runsWorkspace();
  if (deploymentScoped(call, moved)) return undefined;
  return claims['voc:workspace'];
}

/** The synthetic REST proxy event, exported for the shape tests (`moved`: the deployment has moved into default). */
export function buildProxyEvent(call: ApiCall, claims: CallerClaims, moved: boolean = false): Record<string, unknown> {
  return {
    httpMethod: call.method,
    path: call.path,
    resource: call.resource,
    queryStringParameters: queryParameters(call.query),
    pathParameters: call.pathParameters && Object.keys(call.pathParameters).length > 0
      ? { ...call.pathParameters }
      : null,
    body: call.body === undefined ? null : JSON.stringify(call.body),
    headers: proxyHeaders(call, claims, moved),
    requestContext: {
      authorizer: { claims: forwardedClaims(claims) },
      stage: 'v1',
    },
    isBase64Encoded: false,
  };
}

/** A concrete path matches a resource template when each `{param}` stands for exactly one non-empty segment. */
function pathMatchesResource(path: string, resource: string): boolean {
  const pathSegments = path.split('/');
  const templateSegments = resource.split('/');
  if (pathSegments.length !== templateSegments.length) return false;
  return templateSegments.every((segment, i) => {
    const concrete = pathSegments[i];
    // Stryker disable next-line Regex: the templates are the READ_POSTS resources only, whose segments are a bare word or a whole `{param}`, so either anchor alone matches the same set
    return /^\{\w+\}$/.test(segment) ? Boolean(concrete) : concrete === segment;
  });
}

/**
 * GET, or one of `READ_POSTS` called on its owning function. The resolver
 * routes on `path`, not `resource`, so a read POST must also carry a path that
 * IS that resource — otherwise an allowlisted resource could smuggle a write path.
 */
/**
 * The GETs a function is held to, when it is held (others take any GET): the manual import API only for its import
 * history (`list_import_runs`), never a parse job's raw text and authors (`/scrapers/manual/parse/{job}`).
 */
const HISTORY = '/scrapers/manual/history';
const RUN_ID = /^[\w-]{1,64}$/;
const GET_PATHS: Partial<Record<ApiFunction, (path: string) => boolean>> = {
  manualImport: (path) => path === HISTORY || (path.startsWith(`${HISTORY}/`) && RUN_ID.test(path.slice(HISTORY.length + 1))),
};

function assertAllowed(call: ApiCall): void {
  if (call.method === 'GET' && (GET_PATHS[call.fn]?.(call.path) ?? true)) return;
  if (call.method === 'POST' && READ_POSTS.get(call.resource) === call.fn
    && pathMatchesResource(call.path, call.resource)) return;
  throw new AssistantToolError('not_permitted', 'The assistant can only read data; that request is not allowed.');
}

function parseJson(text: string): unknown {
  try {
    return JSON.parse(text);
  } catch {
    return NOT_JSON;
  }
}

/** `error ?? message` from an error body, clipped; undefined when absent. */
function errorText(body: unknown): string | undefined {
  if (!isRecord(body)) return undefined;
  const text = firstString(body.error, body.message);
  return text === undefined ? undefined : clip(text, MAX_ERROR_TEXT);
}

/** A refusal's machine-readable code: a snake_case word (lambda/shared/exceptions.py `ApiError.code`). */
const SERVER_CODE = /^[a-z][a-z0-9_]{0,63}$/;
/** At most this many automation names are kept from a refusal (each clipped like the error text). */
const MAX_NAMED_AUTOMATIONS = 10;

/** The automations a refusal names (7.52.00: `used_by.automations[].name` of a `shared_flow` 409), clipped. */
function namedAutomations(usedBy: unknown): string[] {
  const automations = isRecord(usedBy) && Array.isArray(usedBy.automations) ? usedBy.automations : [];
  return automations.flatMap((automation: unknown) => {
    const name = isRecord(automation) ? firstString(automation.name) : undefined;
    return name === undefined ? [] : [clip(name, MAX_ERROR_TEXT)];
  }).slice(0, MAX_NAMED_AUTOMATIONS);
}

/** What a 4xx body says beyond its words: its `code`, and the automations a `shared_flow` names. */
function refusalOf(body: unknown): ServerRefusal {
  if (!isRecord(body)) return {};
  const code = typeof body.code === 'string' && SERVER_CODE.test(body.code) ? body.code : undefined;
  return code === undefined ? {} : { serverCode: code, automations: namedAutomations(body.used_by) };
}

function statusError(fn: ApiFunction, status: number, body: unknown): AssistantToolError {
  const detail = errorText(body);
  const suffix = detail ? `: ${detail}` : '.';
  if (status === 403 || status === 401) {
    return new AssistantToolError('not_permitted', `Not permitted — the signed-in user does not have access to this${suffix}`);
  }
  if (status === 404) return new AssistantToolError('not_found', `Not found${suffix}`);
  if (status === 413) return new AssistantToolError('too_large', `Too large${suffix}`);
  if (status >= 400 && status < 500) return new AssistantToolError('invalid_input', `Invalid request${suffix}`, refusalOf(body));
  // 5xx text is internal; never relay it.
  return new AssistantToolError('unavailable', `The ${API_LABEL[fn]} service failed (HTTP ${status}). Try again later.`);
}

function unreachable(fn: ApiFunction): AssistantToolError {
  return new AssistantToolError('unavailable', `The ${API_LABEL[fn]} service could not be reached. Try again later.`);
}

function decodeResponse(fn: ApiFunction, response: InvocationResponse): unknown {
  const unavailable = unreachable(fn);
  if (response.FunctionError || !response.Payload) throw unavailable;
  const proxy = proxyResponseSchema.safeParse(parseJson(decoder.decode(response.Payload)));
  if (!proxy.success) throw unavailable;
  const { statusCode, body } = proxy.data;
  const parsedBody = body ? parseJson(body) : undefined;
  if (statusCode < 200 || statusCode >= 300) throw statusError(fn, statusCode, parsedBody);
  if (parsedBody === NOT_JSON) throw unavailable;
  return parsedBody;
}

/**
 * Invoke one route on its domain function as `claims`, with no method check:
 * the transport under the read-only invoker below, and under the plan-step
 * runner's write invoker (`invoke` in plan-step/handler.ts), which is the ONLY
 * other caller. Resolves to the parsed 2xx JSON body.
 */
export async function invokeDomainRoute(
  client: LambdaInvoker,
  functionNames: Partial<Record<ApiFunction, string>>,
  call: ApiCall,
  claims: CallerClaims,
  moved: boolean = false,
): Promise<unknown> {
  if (!claims.sub.trim()) {
    throw new AssistantToolError('not_permitted', 'The caller identity is missing.');
  }
  const functionName = functionNames[call.fn];
  if (!functionName) {
    throw new AssistantToolError('not_configured', `The ${API_LABEL[call.fn]} API is not configured for the assistant.`);
  }
  const response = await client.send(new InvokeCommand({
    FunctionName: functionName,
    InvocationType: 'RequestResponse',
    Payload: encoder.encode(JSON.stringify(buildProxyEvent(call, claims, moved))),
  })).catch((err: unknown) => {
    // Route only — never the event, which may carry user input.
    console.warn(`internal-api: invoke failed for ${call.method} ${call.resource}: ${err instanceof Error ? err.name : 'unknown'}`);
    throw unreachable(call.fn);
  });
  return decodeResponse(call.fn, response);
}

/** Whether the deployment has moved into default, as this container can tell (true only when it is known: an
 *  unknown move goes as before, and the agents API's own middleware answers its 503). */
export type MoveReader = () => Promise<boolean>;
const NOT_MOVED: MoveReader = () => Promise.resolve(false);

export function createInternalApiInvoker(
  client: LambdaInvoker,
  functionNames: Partial<Record<ApiFunction, string>>,
  moved: MoveReader = NOT_MOVED,
): ApiInvoker {
  return async (call, claims) => {
    assertAllowed(call);
    return invokeDomainRoute(client, functionNames, call, claims, await moved());
  };
}

/** Function names from the environment. */
export function functionNamesFromEnv(env: NodeJS.ProcessEnv = process.env): Partial<Record<ApiFunction, string>> {
  const out: Partial<Record<ApiFunction, string>> = {};
  for (const fn of API_FUNCTIONS) {
    const name = env[API_FUNCTION_ENV[fn]];
    if (name) out[fn] = name;
  }
  return out;
}

const defaultInvoker: { instance?: ApiInvoker; moved: MoveReader } = { moved: NOT_MOVED };

/** The move the process-wide invoker reads (the chat handler's freeze reader, set once at start). */
export function setInternalApiMove(moved: MoveReader): void {
  defaultInvoker.moved = moved;
}

/** The process-wide invoker (lazy: one LambdaClient per container). */
export function getInternalApiInvoker(): ApiInvoker {
  defaultInvoker.instance ??= createInternalApiInvoker(
    new LambdaClient({ maxAttempts: 2 }),
    functionNamesFromEnv(),
    () => defaultInvoker.moved(),
  );
  return defaultInvoker.instance;
}
