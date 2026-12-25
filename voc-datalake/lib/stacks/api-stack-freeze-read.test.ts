/**
 * M3-2 (7.551.00): every API Lambda that refuses a deployment write under M3's freeze can read the freeze row, its
 * keys only (lib/utils/workspace-resolution-grants.ts `grantMigrationFreezeRead`, MIGRATION_FREEZE_READ_CONDITION):
 * each Python API handler on the shared resolver (lambda/shared/api.py's middleware), the webhooks
 * (plugins/_shared/base_webhook.py) and the chat stream (lambda/stream/src/assistant/runtime/deployment-freeze.ts).
 *
 * The read sits in the stack's one WorkspaceResolutionPolicy for the roles that attach it (no inline policy grows,
 * no resource is added), and in the role's own policy for the others; the agents API's joins its membership
 * statement (`grantWorkspaceMembershipWithFreezeRead`), since a statement of its own splits that role's policy, at
 * IAM's size with the engineering agents on, into an overflow policy (one resource more; pinned below).
 *
 * The cut-over's mark (`MIGRATION#mark` / `mark`, its keys and `migrated_to`; `grantMigrationMarkRead`,
 * MIGRATION_MARK_READ_CONDITION): every refusing role reads it beside the freeze, in the same policy, in a statement of
 * its own held to exactly those three attributes; the agents API's joins its one membership statement, as its freeze
 * read does (a statement of its own splits that role's policy too; measured). The users API attaches the resolution
 * policy since 7.456.00 (a workspace's category access), so it reads the freeze row and the mark there, and the
 * guard beside them; the webhooks read the freeze row and the mark since 7.465.00 (the old address's route), and the
 * guard since M3-2.
 *
 * The `default` slug's guard (`SLUG#default` / `META`, its keys and `workspace_id`; `grantDefaultGuardRead`,
 * DEFAULT_GUARD_READ_CONDITION): every refusing role reads it beside the mark, in the same policy, in a
 * statement of its own; the agents API's joins its one membership statement. And every refusing function carries
 * `APP_VERSION`: M1's release check (scripts/workspaces/migrate_default.py) holds every function that carries one to
 * the checkout's release and only counts one that carries none, so M3's `run --apply` can be held to a release with
 * these refusals only if each refusing function says its release. The workspaces API refuses too, with no grant of
 * its own (below): it is held to `APP_VERSION`, `WORKSPACES_TABLE` and the alarm's services with the others.
 */
import { readFileSync } from 'node:fs';
import { join } from 'node:path';

import { beforeAll, describe, expect, it } from 'vitest';
import { z } from 'zod';

import { apiTemplateAllPlugins, discoverPluginIds, synthApiTemplate } from '../test-support/api-stack-template';
import {
  DEFAULT_GUARD_READ_CONDITION, IamAnyPolicySchema, isAttachedToRole, MIGRATION_FREEZE_READ_CONDITION,
  MIGRATION_MARK_READ_CONDITION, SLUG_GUARD_READ_CONDITION, statementActions, TemplateResourcesSchema,
} from '../test-support/iam-statements';
import { committedFeatureFlags, SYNTH_TIMEOUT_MS } from '../test-support/synth-app';
import { ATTRIBUTE_READ_CONDITION_SHAPE } from '../test-support/iam-conditions';
import { LambdaEnvironmentSchema } from '../test-support/template-resources';
import { byCodeUnit } from '../utils/compare';
import { WORKSPACE_RESOLUTION_POLICY_ID } from '../utils/workspace-resolution-grants';

const FunctionSchema = z.object({
  Type: z.literal('AWS::Lambda::Function'),
  Properties: z.object({
    Handler: z.string(),
    Role: z.object({ 'Fn::GetAtt': z.tuple([z.string(), z.literal('Arn')]) }),
    Environment: LambdaEnvironmentSchema.optional(),
  }),
});

/** The functions outside the refusing functions' grant pins and alarm services. The MCP server has no write route of
 *  its own (its tools reach the domain APIs); since 7.574.00 it reads the freeze, the mark and the guard for a token
 *  made outside any workspace (global-mcp.ts `grantFreezeRefusalReads`, pinned by api-stack-mcp-global.test.ts), and
 *  a failed read there is a failed tool call (its own `mcp-tool-failed` alarm).
 *  The workspaces API does read the freeze, the mark and the guard (its middleware,
 *  for a control-plane write naming a workspace; its member add before it creates an account; its handler, for the
 *  routes that name the marked workspace by their path), but its role reads the whole table anyway, so it needs no
 *  grant here (it is a refusing function all the same: `everyRefusingFunction`). Held on the Python side by
 *  lambda/api/test/test_freeze_route_inventory.py `test_the_apis_without_a_freeze_grant_have_no_write_it_governs`. */
const NO_GRANT_OF_ITS_OWN = new Set(['mcp_global_handler.lambda_handler', 'workspaces_handler.lambda_handler',
  // The metrics API serves reads only: no write reaches the freeze there.
  'metrics_handler.lambda_handler']);
/** An API handler on the shared resolver (lambda/api/*_handler.py; the job workers' `handler.lambda_handler` and the
 *  custom resources' `index.handler` are not). */
const API_HANDLER = /^[a-z0-9_]+_handler\.lambda_handler$/;
/** The webhooks' one role and the chat stream's function (api-stack.ts, api-assistant-lambdas.ts). */
const WEBHOOK_ROLE = /^WebhookLambdaRole[0-9A-F]{8}$/;
const CHAT_STREAM = /^ChatStreamApi[0-9A-F]{8}$/;

const RoleSchema = z.object({
  Type: z.literal('AWS::IAM::Role'),
  Properties: z.object({ ManagedPolicyArns: z.array(z.unknown()).optional() }),
});
const RefSchema = z.object({ Ref: z.string() });

interface Policy { id: string; type: string; roles: unknown[]; statements: { actions: string[]; resource: string; condition: unknown }[] }

let policies: Policy[];
let functions: { id: string; handler: string; role: string; env: Record<string, unknown> }[];
/** Role logical id -> the logical ids of the customer-managed policies it attaches. */
let attached: Map<string, string[]>;

beforeAll(() => {
  const resources = TemplateResourcesSchema.parse(apiTemplateAllPlugins().toJSON()).Resources;
  attached = new Map(Object.entries(resources).flatMap(([id, resource]) => {
    const role = RoleSchema.safeParse(resource);
    if (!role.success) return [];
    const refs = (role.data.Properties.ManagedPolicyArns ?? []).flatMap((arn) => {
      const ref = RefSchema.safeParse(arn);
      return ref.success ? [ref.data.Ref] : [];
    });
    return [[id, refs] as const];
  }));
  policies = Object.entries(resources).flatMap(([id, resource]) => {
    const parsed = IamAnyPolicySchema.safeParse(resource);
    if (!parsed.success) return [];
    return [{
      id, type: parsed.data.Type, roles: parsed.data.Properties.Roles ?? [],
      statements: parsed.data.Properties.PolicyDocument.Statement
        .filter((statement) => (statement.Effect ?? 'Allow') === 'Allow')
        .map((statement) => ({ actions: statementActions(statement), resource: JSON.stringify(statement.Resource),
          condition: statement.Condition })),
    }];
  });
  functions = Object.entries(resources).flatMap(([id, resource]) => {
    const parsed = FunctionSchema.safeParse(resource);
    return parsed.success
      ? [{ id, handler: parsed.data.Properties.Handler, role: parsed.data.Properties.Role['Fn::GetAtt'][0],
        env: parsed.data.Properties.Environment?.Variables ?? {} }] : [];
  });
}, SYNTH_TIMEOUT_MS);

/** An attribute-limited GetItem's condition (workspace-resolution-grants.ts `workspaceAttributeReadStatement`). */
const AttributeReadSchema = z.object({
  'ForAllValues:StringLike': z.object({ 'dynamodb:LeadingKeys': z.array(z.string()) }).strict(),
  ...ATTRIBUTE_READ_CONDITION_SHAPE,
}).strict();
/** The agents API's one statement: its membership reads, the freeze row, the mark and the guard together (no
 *  overflow policy). */
const AGENTS_MEMBERSHIP_AND_FREEZE = {
  ...MIGRATION_FREEZE_READ_CONDITION,
  'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': ['WS#*', 'MIGRATION#*', 'SLUG#default'] },
  'ForAllValues:StringEquals': {
    'dynamodb:Attributes': ['pk', 'sk', 'role', 'status', 'name', 'slug', 'migrated_to', 'workspace_id'],
  },
};
const AGENTS = 'agents_handler.lambda_handler';
/** The engagement API reads every slug guard for a public board page (7.514.00, `SLUG#*`, the guard's three
 *  attributes and `deleted_at`) in its own policy, beside the `default` guard read the resolution policy it attaches
 *  since 8.00.00 holds (the participants routes' platform-admin entry): two statements reach that row. */
const ENGAGEMENT = 'engagement_handler.lambda_handler';
/** Whether `handler`'s read of `partition` is the engagement API's guard read, the one with that second statement. */
const engagementGuard = (handler: string, partition: string): boolean =>
  handler === ENGAGEMENT && partition === 'SLUG#default';

type Statement = Policy['statements'][number];

/** Whether IAM's StringLike `pattern` (`*` and `?`) matches `key`. */
function likeMatches(pattern: string, key: string): boolean {
  const escaped = pattern.replace(/[.+^${}()|[\]\\]/g, '\\$&').replace(/\*/g, '.*').replace(/\?/g, '.');
  return new RegExp(`^${escaped}$`).test(key);
}

/** GetItem alone on voc-workspaces, attribute-limited, whose key patterns cover `partition` and whose attributes
 *  include `attributes` (a row's read, by its own partition or a pattern over it). */
function readsRow(s: Statement, partition: string, attributes: readonly string[]): boolean {
  const condition = AttributeReadSchema.safeParse(s.condition);
  return JSON.stringify(s.actions) === JSON.stringify(['dynamodb:GetItem']) && s.resource.includes('Workspaces')
    && condition.success
    && condition.data['ForAllValues:StringLike']['dynamodb:LeadingKeys'].some((p) => likeMatches(p, partition))
    && attributes.every((key) => condition.data['ForAllValues:StringEquals']['dynamodb:Attributes'].includes(key));
}

/** GetItem alone on voc-workspaces, attribute-limited, covering the freeze row's partition and its two keys. */
function readsTheFreezeRow(s: Statement): boolean {
  return readsRow(s, 'MIGRATION#freeze', ['pk', 'sk']);
}

/** The policies (inline or customer-managed) of `role`. */
function rolePolicies(role: string): Policy[] {
  const managed = new Set(attached.get(role) ?? []);
  return policies.filter((policy) => managed.has(policy.id)
    || isAttachedToRole({ Roles: policy.roles, PolicyDocument: { Statement: [] } }, role));
}

/** The policies (inline or customer-managed) of `role` holding a freeze read. */
function freezeReads(role: string): Policy[] {
  return rolePolicies(role).filter((policy) => policy.statements.some(readsTheFreezeRow));
}

/** The two rows read beside the freeze, each with its partition, its attributes and its own statement's condition:
 *  the cut-over's mark, and the `default` slug's guard (default's writes are refused from the freeze
 *  on, mark or no mark, so a reader whose cache has not seen the mark yet refuses them all the same). */
const BESIDE_THE_FREEZE = [
  ['mark', 'MIGRATION#mark', ['pk', 'sk', 'migrated_to'], MIGRATION_MARK_READ_CONDITION],
  ['guard', 'SLUG#default', ['pk', 'sk', 'workspace_id'], DEFAULT_GUARD_READ_CONDITION],
] as const;

/** The policies (inline or customer-managed) of `role` holding a read of `partition`'s row. */
function rowReads(role: string, partition: string, attributes: readonly string[]): Policy[] {
  return rolePolicies(role).filter((policy) => policy.statements.some((s) => readsRow(s, partition, attributes)));
}

/** The freeze reads' conditions of `role`, serialized. */
function freezeConditions(role: string): string[] {
  return freezeReads(role).flatMap((policy) => policy.statements).filter(readsTheFreezeRow)
    .map((s) => JSON.stringify(s.condition));
}

/** The functions that refuse with a freeze, mark and guard grant of their own (the grant pins below hold these). */
function refusingFunctions(): typeof functions {
  return functions.filter((fn) => (API_HANDLER.test(fn.handler) && !NO_GRANT_OF_ITS_OWN.has(fn.handler))
    || WEBHOOK_ROLE.test(fn.role) || CHAT_STREAM.test(fn.id));
}

/** The refusing function that needs no grant of its own: the workspaces API (its middleware, its member add and its
 *  handler refuse while frozen; its role reads the whole table). Not in the grant pins, which look for the rows' own
 *  statements, but in every pin of what a refusing function must carry: its alarm service, the table's name and
 *  `APP_VERSION`. */
const WORKSPACES = 'workspaces_handler.lambda_handler';

/** Every function that refuses a write under the freeze: those with a grant of their own and the workspaces API. */
function everyRefusingFunction(): typeof functions {
  return [...refusingFunctions(), ...functions.filter((fn) => fn.handler === WORKSPACES)];
}

describe("M3's freeze read on every refusing API function", () => {
  it('reads every API function of the template (none dropped by the schema)', () => {
    const raw = Object.entries(TemplateResourcesSchema.parse(apiTemplateAllPlugins().toJSON()).Resources)
      .filter(([, resource]) => JSON.stringify(resource).includes('_handler.lambda_handler')
        && z.object({ Type: z.literal('AWS::Lambda::Function') }).safeParse(resource).success)
      .map(([id, resource]) => [id, JSON.stringify(z.object({ Properties: z.object({ Role: z.unknown() }) })
        .parse(resource).Properties.Role)]);
    const read = new Set(functions.map((fn) => fn.id));
    expect(raw.filter(([id]) => !read.has(id ?? ''))).toStrictEqual([]);
  });

  it('finds the API functions, the webhooks and the chat stream', () => {
    const found = refusingFunctions();
    for (const handler of ['projects_handler.lambda_handler', 'engagement_handler.lambda_handler',
      'feedback_form_handler.lambda_handler', 'ballots_handler.lambda_handler', 'chat_handler.lambda_handler',
      'agents_handler.lambda_handler']) {
      expect(found.some((fn) => fn.handler === handler), handler).toBe(true);
    }
    expect(found.filter((fn) => WEBHOOK_ROLE.test(fn.role)).length).toBeGreaterThan(0);
    expect(found.filter((fn) => CHAT_STREAM.test(fn.id))).toHaveLength(1);
    expect(everyRefusingFunction().filter((fn) => fn.handler === WORKSPACES)).toHaveLength(1);
  });

  it('lets every role of a refusing API function read the freeze row, its keys only', () => {
    const refusing = refusingFunctions();
    expect(refusing.length).toBeGreaterThan(15);
    const missing = refusing.filter((fn) => freezeReads(fn.role).length === 0).map((fn) => `${fn.id} (${fn.handler})`);
    expect(missing).toStrictEqual([]);
  });

  it('alarms on an unreadable freeze over every refusing service, the workspaces API and the stream included', () => {
    // The stream and the plan step (Node) have no Powertools service: their EMF lines name their own
    // (deployment-freeze.ts, plan-step/handler.ts), held here; the plan step lives in VocProcessingStack.
    const nodeService = (...file: string[]) => /^const FREEZE_METRIC_SERVICE = '([^']+)';$/m
      .exec(readFileSync(join(__dirname, '..', '..', 'lambda', 'stream', 'src', ...file), 'utf-8'))?.[1];
    const streamService = nodeService('assistant', 'runtime', 'deployment-freeze.ts');
    expect([streamService, nodeService('plan-step', 'handler.ts')]).toStrictEqual(['voc-chat-stream', 'voc-plan-step']);
    // The engineering agents' board and broker (VocProcessingStack; on by default) refuse under the freeze too
    // (engineering/freeze.py): their services, as engineering-bus.ts and engineering-broker.ts name them.
    const services = new Set([...everyRefusingFunction().filter((fn) => !CHAT_STREAM.test(fn.id))
      .map((fn) => String(fn.env.POWERTOOLS_SERVICE_NAME)), String(streamService), 'voc-plan-step',
    'voc-engineering-board', 'voc-engineering-broker']);
    const logs = functions.find((fn) => fn.env.POWERTOOLS_SERVICE_NAME === 'voc-logs-api');
    const alarmed = String(logs?.env.OPS_ALERTS_FREEZE_SERVICES ?? '').split(',');
    expect([...new Set(alarmed)].sort(byCodeUnit)).toStrictEqual([...services].sort(byCodeUnit));
    expect(alarmed).toHaveLength(new Set(alarmed).size);
  });

  it('names the workspaces table to every refusing function, the stream included (without it every write 503s)', () => {
    const unnamed = everyRefusingFunction()
      .filter((fn) => !JSON.stringify(fn.env.WORKSPACES_TABLE ?? null).includes('Workspaces'))
      .map((fn) => `${fn.id} (${fn.handler})`);
    expect(unnamed).toStrictEqual([]);
  });

  it("reads the row's keys only, but on the agents API, whose one membership statement holds it", () => {
    const keysOnly = JSON.stringify(MIGRATION_FREEZE_READ_CONDITION);
    const conditions = refusingFunctions().map((fn) => [fn.handler, freezeConditions(fn.role)] as const);
    expect(conditions.filter(([handler, found]) => handler !== 'agents_handler.lambda_handler'
      && JSON.stringify(found) !== JSON.stringify([keysOnly]))).toStrictEqual([]);
    expect(conditions.filter(([handler]) => handler === 'agents_handler.lambda_handler').map(([, found]) => found))
      .toStrictEqual([[JSON.stringify(AGENTS_MEMBERSHIP_AND_FREEZE)]]);
  });

  it('holds the read once in the one workspace-resolution policy', () => {
    const resolutions = policies.filter((policy) => policy.id.startsWith(WORKSPACE_RESOLUTION_POLICY_ID));
    expect(resolutions.map((policy) => policy.type)).toStrictEqual(['AWS::IAM::ManagedPolicy']);
    const reads = resolutions.flatMap((policy) => policy.statements).filter((s) => JSON.stringify(s.condition)
      === JSON.stringify(MIGRATION_FREEZE_READ_CONDITION));
    expect(reads.map((s) => [s.actions, s.resource.includes('Workspaces')]))
      .toStrictEqual([[['dynamodb:GetItem'], true]]);
  });

  it('gives a role that attaches the policy no second copy inline', () => {
    const resolution = policies.find((policy) => policy.id.startsWith(WORKSPACE_RESOLUTION_POLICY_ID));
    const attaching = functions.filter((fn) => freezeReads(fn.role).some((p) => p.id === resolution?.id));
    expect(attaching.length).toBeGreaterThan(10);
    for (const fn of attaching) {
      expect(freezeReads(fn.role).map((p) => p.type), fn.id).toStrictEqual(['AWS::IAM::ManagedPolicy']);
    }
  });

  it('splits no API role into an overflow policy as deployed, with the engineering agents on (the largest role)', () => {
    const deployed = synthApiTemplate({ ...committedFeatureFlags(), engineeringAgents: true }, discoverPluginIds());
    const overflow = [...Object.keys(deployed.findResources('AWS::IAM::ManagedPolicy')),
      ...Object.keys(deployed.findResources('AWS::IAM::Policy'))].filter((id) => /OverflowPolicy\d+/.test(id));
    expect(overflow).toStrictEqual([]);
  }, SYNTH_TIMEOUT_MS * 2);

  // The cut-over's mark (docs/multi-workspace.md, "The cut-over mark", step 4) and the `default` slug's guard: every role
  // that reads the freeze to refuse a write reads each beside it, in a statement of its own held to exactly its
  // attributes; the agents API's within its one membership statement (above), for its policy's size.
  it.each(BESIDE_THE_FREEZE)('lets every role of a refusing API function read the %s', (_name, partition, attributes) => {
    const missing = refusingFunctions().filter((fn) => rowReads(fn.role, partition, attributes).length === 0)
      .map((fn) => `${fn.id} (${fn.handler})`);
    expect(missing).toStrictEqual([]);
  });

  it.each(BESIDE_THE_FREEZE)('reads the %s in its own statement held to exactly its attributes, but on the agents API',
    (_name, partition, attributes, condition) => {
      const conditions = refusingFunctions().map((fn) => [fn.handler, rolePolicies(fn.role)
        .flatMap((policy) => policy.statements).filter((s) => readsRow(s, partition, attributes))
        .map((s) => JSON.stringify(s.condition))] as const);
      const expected = (handler: string): string[] => (engagementGuard(handler, partition)
        ? [JSON.stringify(condition), JSON.stringify(SLUG_GUARD_READ_CONDITION)] : [JSON.stringify(condition)])
        .sort(byCodeUnit);
      expect(conditions.filter(([handler, found]) => handler !== AGENTS
        && JSON.stringify([...found].sort(byCodeUnit)) !== JSON.stringify(expected(handler)))).toStrictEqual([]);
      expect(conditions.filter(([handler]) => handler === AGENTS).map(([, found]) => found))
        .toStrictEqual([[JSON.stringify(AGENTS_MEMBERSHIP_AND_FREEZE)]]);
    });

  it.each(BESIDE_THE_FREEZE)('holds the %s read once in the resolution policy, and in the policy of the freeze read',
    (_name, partition, attributes, condition) => {
      const resolution = policies.filter((policy) => policy.id.startsWith(WORKSPACE_RESOLUTION_POLICY_ID));
      expect(resolution.flatMap((policy) => policy.statements)
        .filter((s) => JSON.stringify(s.condition) === JSON.stringify(condition))).toHaveLength(1);
      for (const fn of refusingFunctions()) {
        const reading = rowReads(fn.role, partition, attributes).map((policy) => policy.id);
        // (the engagement API's own slug guard read, in its role's policy, besides the resolution policy's)
        const own = engagementGuard(fn.handler, partition)
          ? rolePolicies(fn.role).filter((policy) => policy.type === 'AWS::IAM::Policy').map((policy) => policy.id) : [];
        expect(reading.filter((id) => !own.includes(id)), fn.id)
          .toStrictEqual(freezeReads(fn.role).map((policy) => policy.id));
      }
    });

  // The route split (slice A, 7.566.00): the mark is read with no freeze too, to tell the move. Every function that
  // asks it outside the middleware (shared/deployment_freeze.py `deployment_moved`, `read_may_write`) holds the read:
  // the integrations API (a source's enable), the ballots API (a room vote's routing), the projects API (the shared
  // stores' default check), the settings API (the erasure route, the reads that write), the memory API (the recall)
  // and the webhooks (the old address's route); the workspaces API (`GET /me/workspaces`) reads the whole table.
  it("lets every caller of the route split's moved read read the mark", () => {
    const callers = ['integrations_handler.lambda_handler', 'ballots_handler.lambda_handler',
      'projects_handler.lambda_handler', 'settings_handler.lambda_handler', 'memory_handler.lambda_handler'];
    const found = functions.filter((fn) => callers.includes(fn.handler) || WEBHOOK_ROLE.test(fn.role));
    expect(new Set(found.map((fn) => fn.handler)).size).toBeGreaterThanOrEqual(callers.length);
    const missing = found.filter((fn) => rowReads(fn.role, 'MIGRATION#mark', ['pk', 'sk', 'migrated_to']).length === 0)
      .map((fn) => `${fn.id} (${fn.handler})`);
    expect(missing).toStrictEqual([]);
    const workspaces = functions.filter((fn) => fn.handler === WORKSPACES);
    expect(workspaces).toHaveLength(1);
    const wholeTable = rolePolicies(workspaces[0]?.role ?? '').flatMap((policy) => policy.statements)
      .filter((s) => s.actions.includes('dynamodb:GetItem') && s.resource.includes('Workspaces') && !s.condition);
    expect(wholeTable.length).toBeGreaterThan(0);
  });

  it('gives every refusing function APP_VERSION, so M1 can hold the deployed release to these refusals', () => {
    const unversioned = everyRefusingFunction().filter((fn) => fn.env.APP_VERSION === undefined)
      .map((fn) => `${fn.id} (${fn.handler})`);
    expect(unversioned).toStrictEqual([]);
  });

  it('gives the webhooks, the chat stream and the APIs without the policy the read in their own role', () => {
    const own = refusingFunctions().filter((fn) => WEBHOOK_ROLE.test(fn.role) || CHAT_STREAM.test(fn.id)
      || ['ballots_handler.lambda_handler', 'chat_handler.lambda_handler',
        'agents_handler.lambda_handler', 'mcp_tokens_handler.lambda_handler'].includes(fn.handler));
    expect(own.length).toBeGreaterThanOrEqual(6);
    for (const fn of own) {
      expect(freezeReads(fn.role).map((p) => p.type), fn.id).toStrictEqual(['AWS::IAM::Policy']);
    }
  });
});
