/**
 * The global MCP endpoint and its token API (global-mcp.ts, docs/mcp.md)
 * stay least-privilege and in step with the Python they deploy.
 *
 * Every number and name here is read from the Python source rather than
 * restated, so a partition key, a domain env key or a route renamed on one side
 * fails here instead of at the first tool call after a deploy.
 */
import { beforeAll, describe, expect, it } from 'vitest';

import {
  actionsWithPrefix, apiMethods, apiTemplate, functionIdForHandler, methodThrottles, nonOptions, policyStatementsOf,
  readRepoFile, resolveMethod, serviceEnvironment,
} from '../test-support/api-stack-template';
import { itemAt } from '../test-support/guards';
import {
  FREEZE_REFUSAL_READS, WORKSPACE_STATUS_READ_CONDITION,
} from '../test-support/iam-statements';
import { SYNTH_TIMEOUT_MS } from '../test-support/synth-app';
import { byCodeUnit } from '../utils/compare';
import { OAUTH_RELAY_PARTITION_PREFIX } from './api-mcp-oauth';
import { MCP_ALLOWED_METHODS, METHOD_NOT_ALLOWED_VERBS, PIN_WORKSPACE_PROJECT_PARTITION } from './global-mcp';

const pythonString = (file: string, name: string) => {
  const value = new RegExp(`^${name}: Final = '([^']+)'`, 'm').exec(readRepoFile('lambda', 'shared', file))?.[1];
  expect(value, `could not read ${name} from ${file}`).toBeDefined();
  return value ?? '';
};

/** MEMBER_READ_ATTRIBUTES, then META_READ_ATTRIBUTES's others, of shared/workspace.py: what the resolver projects. */
function resolverAttributes(): string[] {
  const source = readRepoFile('lambda', 'shared', 'workspace.py');
  const tuple = (name: string) => {
    const body = new RegExp(`^${name}: Final = \\(([^)]*)\\)`, 'm').exec(source)?.[1];
    expect(body, `could not read ${name} from workspace.py`).toBeDefined();
    return [...(body ?? '').matchAll(/'([^']+)'/g)].map((m) => itemAt(m, 1));
  };
  return [...new Set([...tuple('MEMBER_READ_ATTRIBUTES'), ...tuple('META_READ_ATTRIBUTES')])];
}

/** DOMAIN_FUNCTION_ENV in mcp_global_tools.py: env key → domain. */
function domainEnvKeys(): string[] {
  const table = /DOMAIN_FUNCTION_ENV[^=]*=\s*\{([\s\S]*?)\}/.exec(readRepoFile('lambda', 'shared', 'mcp_global_tools.py'))?.[1];
  const keys = [...(table ?? '').matchAll(/:\s*'([A-Z_]+)'/g)].map((m) => itemAt(m, 1));
  expect(keys.length, 'DOMAIN_FUNCTION_ENV parsed to nothing').toBeGreaterThan(0);
  return keys;
}

/** Every route a global tool builds (every catalogue module), as `METHOD /path` with `{}` for interpolated segments. */
function toolRoutes(): string[] {
  const source = ['mcp_global_tools.py', 'mcp_global_tools_steps.py', 'mcp_global_tools_work.py', 'mcp_global_tools_forms.py',
    'mcp_global_tools_product.py'].map((file) => readRepoFile('lambda', 'shared', file)).join('\n');
  return [...source.matchAll(/RouteRequest\(DOMAIN_[A-Z_]+, '([A-Z]+)', f?['"]([^'"]+)['"]/g)]
    .map((m) => `${itemAt(m, 1)} ${collapsePlaceholders(itemAt(m, 2))}`);
}

/** Every `{…}` f-string placeholder as `{}` — a linear scan, no backtracking regex. */
function collapsePlaceholders(path: string): string {
  return path.split('{').map((part, i) => {
    if (i === 0) return part;
    const close = part.indexOf('}');
    return close < 0 ? `{${part}` : `{}${part.slice(close + 1)}`;
  }).join('');
}

const GLOBAL_ROLE = 'GlobalEndpointRole';
const TOKENS_ROLE = 'TokensApiRole';

/** DynamoDB statements on one table (the invoke statement also names `ProjectsApi`). */
const onTable = (statements: ReturnType<typeof policyStatementsOf>, table: string) =>
  statements.filter((s) => s.resource.includes(table) && s.actions.some((a) => a.startsWith('dynamodb:')));

// Synthesize once, under the synth timeout, rather than inside the first 5 s case.
beforeAll(() => {
  apiTemplate();
}, SYNTH_TIMEOUT_MS);

/** (8.00.00, G139) The tokens API's deployment write audit put: `AUDIT#write#*` alone (lib/utils/write-audit-grants.ts). */
const WRITE_AUDIT_PUT = { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': ['AUDIT#write#*'] } };

describe('global MCP endpoint wiring', () => {
  it('serves POST /mcp/global from mcp_global_handler behind the MCP token authorizer', () => {
    const method = apiMethods(apiTemplate()).find((m) => m.path === '/mcp/global' && m.httpMethod === 'POST');
    expect(method?.integrationFunctionId).toBe(functionIdForHandler(apiTemplate(), 'mcp_global_handler.py'));
    expect(method?.authorizationType).toBe('CUSTOM');
    expect(method?.hasAuthorizerId).toBe(true);
  });

  it.each([
    ['GET', '/connect/tokens'], ['POST', '/connect/tokens'],
    ['GET', '/connect/tokens/tok_1'], ['DELETE', '/connect/tokens/tok_1'],
  ])('serves %s %s from the tokens Lambda behind Cognito', (verb, path) => {
    const method = resolveMethod(apiMethods(apiTemplate()), verb, path);
    expect(method?.integrationFunctionId, `${verb} ${path}`).toBe(functionIdForHandler(apiTemplate(), 'mcp_tokens_handler.py'));
    expect(method?.authorizationType).toBe('COGNITO_USER_POOLS');
    expect(method?.hasAuthorizerId).toBe(true);
  });

  it('wires /connect as ONE Cognito proxy (5.47.00), never a public method', () => {
    const routes = nonOptions(apiTemplate()).filter((m) => m.path.startsWith('/connect'));
    expect(routes.map((m) => `${m.route} [${m.authorizationType}]`)).toStrictEqual(['ANY /connect/{proxy+} [COGNITO_USER_POOLS]']);
  });

  it('throttles the endpoint at 20 rps / 40', () => {
    expect(methodThrottles(apiTemplate(), ['/mcp/global/POST'])).toStrictEqual({
      '/mcp/global/POST': { rate: 20, burst: 40 },
    });
  });

  it.each(METHOD_NOT_ALLOWED_VERBS)('answers %s with a 405 mock behind the same token authorizer', (verb) => {
    const method = apiMethods(apiTemplate()).find((m) => m.path === '/mcp/global' && m.httpMethod === verb);
    expect(method && {
      type: method.integrationType,
      functionId: method.integrationFunctionId,
      authorization: [method.authorizationType, method.hasAuthorizerId],
      allow: method.integrationResponseHeaders.allow,
    }, `${verb} /mcp/global`).toStrictEqual({
      type: 'MOCK', functionId: undefined, authorization: ['CUSTOM', true], allow: MCP_ALLOWED_METHODS,
    });
  });

  it('throttles the 405 methods like POST', () => {
    const keys = METHOD_NOT_ALLOWED_VERBS.map((verb) => `/mcp/global/${verb}`);
    expect(methodThrottles(apiTemplate(), keys))
      .toStrictEqual(Object.fromEntries(keys.map((key) => [key, { rate: 20, burst: 40 }])));
  });

  it('states the same Allow header as the handler`s own 405', () => {
    const handler = readRepoFile('lambda', 'api', 'mcp_global_handler.py');
    expect(/^_ALLOW_HEADER: Final = '([^']+)'/m.exec(handler)?.[1]).toBe(MCP_ALLOWED_METHODS);
  });

  it('hands the handler every domain function name it reads, plus the pool and both tables', () => {
    const env = serviceEnvironment(apiTemplate(), 'voc-mcp-global-api');
    expect(domainEnvKeys().filter((key) => !(key in env))).toStrictEqual([]);
    for (const key of ['USER_POOL_ID', 'PROJECTS_TABLE', 'JOBS_TABLE', 'ALLOWED_ORIGIN']) {
      expect(env[key], key).toBeDefined();
    }
    expect(['FEEDBACK_TABLE', 'AGGREGATES_TABLE', 'MEMORY_TABLE', 'AGENTS_TABLE'].filter((key) => key in env))
      .toStrictEqual([]);
  });

  it('builds only routes that API Gateway wires (the browser reaches them the same way)', () => {
    // Resolved the way API Gateway routes (most specific resource first): `GET /feedback/urgent` is
    // served by `GET /feedback/{id}`, `PUT /feedback/{}/category` by the item proxy's PUT.
    const wired = apiMethods(apiTemplate());
    const routes = toolRoutes();
    expect(routes.length).toBeGreaterThan(10);
    const unwired = routes.filter((route) => {
      const [verb = '', path = ''] = route.split(' ');
      return resolveMethod(wired, verb, path.split('?')[0] ?? '') === undefined;
    });
    expect(unwired).toStrictEqual([]);
  });
});

describe('global MCP endpoint IAM', () => {
  const statements = () => policyStatementsOf(apiTemplate(), GLOBAL_ROLE);

  it('touches the projects table only as GetItem/UpdateItem on the global token partition', () => {
    const projects = onTable(statements(), 'Projects');
    expect(projects.length).toBeGreaterThan(0);
    expect(actionsWithPrefix(projects, 'dynamodb:')).toStrictEqual(['dynamodb:GetItem', 'dynamodb:UpdateItem']);
    for (const statement of projects) {
      expect(statement.condition).toStrictEqual({
        'ForAllValues:StringEquals': { 'dynamodb:LeadingKeys': [pythonString('mcp_global_tokens.py', 'GLOBAL_TOKEN_PK')] },
      });
    }
  });

  it('only appends audit rows, in the audit partitions of the jobs table', () => {
    const jobs = onTable(statements(), 'Jobs');
    expect(actionsWithPrefix(jobs, 'dynamodb:')).toStrictEqual(['dynamodb:PutItem']);
    expect(itemAt(jobs, 0).condition).toStrictEqual({
      'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': [`${pythonString('mcp_global_tokens.py', 'AUDIT_PK_PREFIX')}*`] },
    });
  });

  it('reads only a workspace META\'s status and a member row\'s role there, and names its table', () => {
    // the status for a workspace credential (3h-S9); a MEMBER# row's role for an engineering tool's minter in the
    // engineering scope's workspace (3g3-c slice 3, lambda/shared/request_workspace.py current_role_by_status: a
    // status-only grant made every such re-check AccessDenied); and the freeze row, the cut-over's mark and the default
    // slug's guard, for a token made outside any workspace (the route split, slice D: read as the Python APIs read it)
    const reads = onTable(statements(), 'Workspaces').map(({ actions, condition }) => ({ actions, condition }));
    const roleAndStatusRead = {
      actions: ['dynamodb:GetItem'],
      condition: {
        ...WORKSPACE_STATUS_READ_CONDITION,
        'ForAllValues:StringEquals': { 'dynamodb:Attributes': ['pk', 'sk', 'role', 'status'] },
      },
    };
    expect(reads).toStrictEqual([roleAndStatusRead, ...FREEZE_REFUSAL_READS]);
    expect(Object.keys(serviceEnvironment(apiTemplate(), 'voc-mcp-global-api'))).toContain('WORKSPACES_TABLE');
  });

  it('reads no data table directly', () => {
    const tables = statements().filter((s) => s.actions.some((a) => a.startsWith('dynamodb:'))).map((s) => s.resource);
    for (const forbidden of ['Feedback', 'Aggregates', 'Memory', 'Agents', 'Conversations']) {
      expect(tables.filter((r) => r.includes(forbidden)), forbidden).toStrictEqual([]);
    }
  });

  it('may invoke exactly the ten domain functions, by unqualified ARN', () => {
    const invoke = statements().filter((s) => s.actions.includes('lambda:InvokeFunction'));
    expect(invoke).toHaveLength(1);
    const { resource } = itemAt(invoke, 0);
    expect(['MetricsApi', 'SettingsApi', 'MemoryApi', 'ProjectsApi', 'AgentsApi', 'EngagementApi', 'RadarApi', 'FeedbackEditApi',
      'IntegrationsApi', 'FeedbackFormApi']
      .filter((fn) => !resource.includes(fn)))
      .toStrictEqual([]);
    expect(resource.match(/Api[0-9A-F]{8}/g) ?? []).toHaveLength(domainEnvKeys().length);
    expect(resource).not.toContain(':*');
  });

  it('holds exactly the two Cognito reads the minter checks need, on this pool', () => {
    const cognito = statements().filter((s) => s.actions.some((a) => a.startsWith('cognito-idp:')));
    expect(actionsWithPrefix(cognito, 'cognito-idp:'))
      .toStrictEqual(['cognito-idp:AdminGetUser', 'cognito-idp:AdminListGroupsForUser']);
    expect(itemAt(cognito, 0).resource).toContain('UserPool');
  });
});

describe('MCP token API IAM', () => {
  const statements = () => policyStatementsOf(apiTemplate(), TOKENS_ROLE);

  it('writes only the global token partition, and reads project META and claims only to check a pin', () => {
    const projects = onTable(statements(), 'Projects');
    const byPartition = Object.fromEntries(projects.map((s) => [JSON.stringify(s.condition), [...s.actions].sort(byCodeUnit)]));
    const tokenPartition = pythonString('mcp_global_tokens.py', 'GLOBAL_TOKEN_PK');
    expect(byPartition).toStrictEqual({
      [JSON.stringify({ 'ForAllValues:StringEquals': { 'dynamodb:LeadingKeys': [tokenPartition] } })]:
        ['dynamodb:BatchGetItem', 'dynamodb:GetItem', 'dynamodb:PutItem', 'dynamodb:Query', 'dynamodb:UpdateItem'],
      [JSON.stringify({ 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': ['PROJECT#*'] } })]: ['dynamodb:GetItem'],
      // 3h-S9: the pin is checked in the workspace the credential is made in (a workspace project's META).
      [JSON.stringify({ 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': [PIN_WORKSPACE_PROJECT_PARTITION] } })]:
        ['dynamodb:GetItem'],
      // 3h-S9: where a refused pin's project lives, its id's claim, for its workspace id only.
      [JSON.stringify({
        'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': ['PROJECT_ID#*'] },
        'ForAllValues:StringEquals': { 'dynamodb:Attributes': ['pk', 'sk', pythonString('workspace_ids.py', 'WORKSPACE_FIELD')] },
        StringEqualsIfExists: { 'dynamodb:Select': 'SPECIFIC_ATTRIBUTES' },
        Null: { 'dynamodb:Attributes': 'false' },
      })]: ['dynamodb:GetItem'],
      // (8.00.00, G139) a signed-in write's audit row, the deployment's: a put alone, on AUDIT#write#* alone.
      [JSON.stringify(WRITE_AUDIT_PUT)]: ['dynamodb:PutItem'],
    });
    expect(PIN_WORKSPACE_PROJECT_PARTITION).toBe(`WS#ws_${'?'.repeat(26)}#PROJECT#*`);
  });

  it('adds no Query, Scan or wildcard key for the pin', () => {
    const projects = onTable(statements(), 'Projects');
    const pinReads = projects.filter((s) => !JSON.stringify(s.condition).includes(pythonString('mcp_global_tokens.py', 'GLOBAL_TOKEN_PK'))
      && JSON.stringify(s.condition) !== JSON.stringify(WRITE_AUDIT_PUT));
    expect(actionsWithPrefix(pinReads, 'dynamodb:')).toStrictEqual(['dynamodb:GetItem']);
    for (const statement of pinReads) {
      const keys = JSON.stringify(statement.condition);
      expect(keys).not.toContain('"*"');
      expect(keys).not.toContain('"WS#*"');
    }
  });

  it('reads only membership rows of voc-workspaces, held to the resolver\'s projections, and writes there only a workspace write\'s audit row', () => {
    const workspaces = onTable(statements(), 'Workspaces');
    expect(workspaces.map((s) => ({ actions: s.actions, condition: s.condition }))).toStrictEqual([
      { actions: ['dynamodb:GetItem'], condition: {
        'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': ['WS#*'] },
        'ForAllValues:StringEquals': { 'dynamodb:Attributes': resolverAttributes() },
        StringEqualsIfExists: { 'dynamodb:Select': 'SPECIFIC_ATTRIBUTES' },
        // A read naming no attributes (the whole row) is refused, not let through by an empty ForAllValues.
        Null: { 'dynamodb:Attributes': 'false' },
      } },
      // M3's freeze row, its keys only (M3-2, 7.551.00): a mint, a consent or an OAuth register or token exchange
      // outside a workspace is refused while it stands; and the cut-over's mark and the default slug's guard, such a
      // write in default's workspace too.
      ...FREEZE_REFUSAL_READS,
      // (8.00.00, G139) a write inside a workspace: its audit row in AUDIT#WS#<ws>, a put alone.
      { actions: ['dynamodb:PutItem'], condition: { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': ['AUDIT#WS#*'] } } },
    ]);
    expect(resolverAttributes()).not.toContain('email');
  });

  it('queries the audit partitions and puts/consumes only OAuth relay rows; no other delete, Cognito or invoke', () => {
    const all = statements();
    const jobs = onTable(all, 'Jobs');
    const byPartition = Object.fromEntries(jobs.map((s) => [JSON.stringify(s.condition), [...s.actions].sort(byCodeUnit)]));
    expect(byPartition).toStrictEqual({
      [JSON.stringify({ 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': [`${pythonString('mcp_global_tokens.py', 'AUDIT_PK_PREFIX')}*`] } })]:
        ['dynamodb:Query'],
      // The loopback relay's single-use rows (shared/mcp_oauth_relay.py, api-mcp-oauth.ts).
      [JSON.stringify({ 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': [`${pythonString('mcp_oauth_relay.py', 'PARTITION_PREFIX')}*`] } })]:
        ['dynamodb:DeleteItem', 'dynamodb:PutItem'],
    });
    const deletes = all.filter((s) => s.actions.some((a) => a.includes('Delete')));
    expect({
      relayPrefix: pythonString('mcp_oauth_relay.py', 'PARTITION_PREFIX'),
      deleteConditions: deletes.map((s) => s.condition),
      cognito: actionsWithPrefix(all, 'cognito-idp:'),
      invoke: actionsWithPrefix(all, 'lambda:'),
    }).toStrictEqual({
      relayPrefix: OAUTH_RELAY_PARTITION_PREFIX,
      deleteConditions: [{ 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': [`${OAUTH_RELAY_PARTITION_PREFIX}*`] } }],
      cognito: [],
      invoke: [],
    });
  });
});
