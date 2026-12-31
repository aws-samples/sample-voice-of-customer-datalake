/**
 * Per-Lambda IAM and environment wiring on the VoC REST API: metrics, feedback
 * edit, category access and reprocess, the data explorer, ballots and the two
 * public origin sets. Split out of api-stack.test.ts; the template builder and
 * readers are shared through lib/test-support/api-stack-template.ts.
 */

import { describe, it, expect, beforeAll } from 'vitest';
import { Template } from 'aws-cdk-lib/assertions';
import { z } from 'zod';

import {
  FREEZE_REFUSAL_READS, IamPolicySchema, managedPolicies, statementActions,
} from '../test-support/iam-statements';
import type { IamStatement } from '../test-support/iam-statements';
import { claudeRoleGrantOf, missingModelGrants, statementsWithoutStream } from '../test-support/bedrock-grants';
import { MODELS_PER_POLICY } from '../utils/claude-model-grant';
import { ALLOWED_MODEL_IDS, IMAGE_MODEL_MARKETPLACE_PRODUCT_ID, imageModelArn } from '../utils/model-allowlist';
import { allowedActions as allowedActionsOf, roleStatements as readRoleStatements } from '../test-support/iam-statements';
import {
  LambdaEnvSchema, apiMethods, apiTemplate, apiTemplateDev, apiTemplatePrefixed, buildApiStack, functionIdForHandler, nonOptions,
  resolveMethod, methodThrottles, policyStatementsOf, serviceEnvironment, unwiredMethodKeys,
  actionsWithPrefix, RefSchema, rolePermissionsOf,
} from '../test-support/api-stack-template';
import { acknowledgementCovering } from '../utils/nag-ack';
import type { IConstruct } from 'constructs';
import { SYNTH_TIMEOUT_MS } from '../test-support/synth-app';
import { byCodeUnit } from '../utils/compare';
import { WORKSPACE_RESOLUTION_POLICY_ID } from '../utils/workspace-resolution-grants';
import { itemAt } from '../test-support/guards';
import { corePolicyIdsOf, coreTemplateOf } from '../test-support/core-held-policies';
import { sourceStringConstant } from '../test-support/cross-language-invariants';
import { DESIGN_TOOLS_PARAMETER, RESERVED_NAME_MARK } from '../utils/workspace-secrets';
import { DESIGN_INTEGRATIONS_PARAMETER_PATH } from '../utils/deployment-parameters';
import { WORKSPACE_ID_PATTERN } from './core-buckets';

/** A role construct's DefaultPolicy CloudFormation resource. */
function defaultPolicyResource(role: IConstruct): IConstruct {
  const policy = role.node.findChild('DefaultPolicy').node.defaultChild;
  if (policy === undefined) throw new Error(`${role.node.path} has no DefaultPolicy resource`);
  return policy;
}

// Synthesize the shared default template once, outside any single case's 5s
// budget: the first case to call apiTemplate() would otherwise pay for it.
beforeAll(() => {
  apiTemplate();
}, SYNTH_TIMEOUT_MS);

describe('metrics Lambda IAM grants', () => {
  // The /metrics/* and /feedback/entities handlers read a whole date window with
  // a base-table Query on the aggregates table (see _query_metric_window). Every
  // Python test for those endpoints mocks `aggregates_table`, so a narrowed grant
  // would surface only as an AccessDenied 500 in a deployed environment. This
  // pins the action that makes those reads possible.
  // Resource matching is keyed on the logical-ID substring 'Aggregates' appearing
  // in the serialized Ref/GetAtt/ImportValue, since a cross-stack table ARN has no
  // stable literal to compare against. Renaming the table construct away from
  // 'Aggregates' will fail this test rather than silently pass it — the safe
  // direction, but worth knowing before you chase the failure into IAM.
  it('grants dynamodb:Query on the aggregates table itself, not only its indexes', () => {
    const aggregatesQueryStatements = policyStatementsOf(apiTemplate(), 'MetricsLambdaRole')
      .filter((s) => s.actions.includes('dynamodb:Query') && s.resource.includes('Aggregates'));
    expect(aggregatesQueryStatements.length).toBeGreaterThan(0);

    // The bare table ARN must be present, not just the `/index/*` child: a
    // grant covering only indexes would satisfy a laxer check while every
    // windowed read still failed.
    const resources = aggregatesQueryStatements.map((s) => s.resource).join('\n');
    expect(resources).toContain('Aggregates');
    const hasBareTableArn = aggregatesQueryStatements.some((s) => {
      const resource: unknown = JSON.parse(s.resource);
      const list: unknown[] = Array.isArray(resource) ? resource : [resource];
      return list.some((r) => JSON.stringify(r).includes('Aggregates') && !JSON.stringify(r).includes('index/*'));
    });
    expect(hasBareTableArn, 'aggregates Query granted on indexes only').toBe(true);
  });
});


// ── Keep-everything + categories change set ──────────────────────────────────
// Statement readers live in lib/test-support/iam-statements.ts (shared with the
// processing-stack suite); policies here are found by their role-derived id prefix.
const roleStatements = (template: Template, roleId: string) =>
  readRoleStatements(template, roleId, { byIdPrefix: true });
const allowedActions = (template: Template, roleId: string, prefix: string, resourceFragment: string) =>
  allowedActionsOf(roleStatements(template, roleId), prefix, resourceFragment);

function lambdaEnv(template: Template, handler: string): Record<string, unknown> {
  const fn = Object.values(template.findResources('AWS::Lambda::Function'))
    .map((f) => LambdaEnvSchema.parse(f).Properties)
    .find((p) => p.Handler === handler);
  expect(fn, `no Lambda with Handler ${handler}`).toBeDefined();
  return fn?.Environment?.Variables ?? {};
}

describe('feedback edit Lambda (PUT /feedback/{id}/category, PUT /feedback/{id}/dimensions)', () => {
  const ROLE = 'FeedbackEditLambdaRole';

  const EDIT_ROUTES = ['PUT /feedback/fb_1/category', 'PUT /feedback/fb_1/dimensions'];
  const editMethod = (route: string) => {
    const [verb = '', path = ''] = route.split(' ');
    return resolveMethod(apiMethods(apiTemplate()), verb, path);
  };

  it.each(EDIT_ROUTES)(
    'routes %s to its own Lambda, not the read-only metrics one',
    (route) => {
      const method = editMethod(route);
      expect(method, `${route} is not wired`).toBeDefined();
      expect(method?.path).toBe('/feedback/{id}/{proxy+}');
      expect(method?.integrationFunctionId).toBe(functionIdForHandler(apiTemplate(), 'feedback_edit_handler.py'));
    },
  );

  it.each(EDIT_ROUTES)(
    'keeps %s behind the Cognito authorizer',
    (route) => {
      const method = editMethod(route);
      expect(method?.authorizationType).toBe('COGNITO_USER_POOLS');
      expect(method?.hasAuthorizerId).toBe(true);
    },
  );

  it.each([
    ['GET', '/feedback'], ['GET', '/feedback/fb_1'], ['GET', '/feedback/fb_1/similar'],
    ['GET', '/feedback/access'], ['GET', '/feedback/urgent'], ['GET', '/feedback/entities'],
    ['GET', '/feedback/search'], ['GET', '/feedback/problems'], ['GET', '/feedback/catalogue'],
  ])('routes %s %s to the read-only metrics Lambda behind Cognito', (verb, path) => {
    const method = resolveMethod(apiMethods(apiTemplate()), verb, path);
    expect(method?.integrationFunctionId, `${verb} ${path}`).toBe(functionIdForHandler(apiTemplate(), 'metrics_handler.py'));
    expect(method?.authorizationType).toBe('COGNITO_USER_POOLS');
  });

  it('wires /feedback as three resources: GET on the collection and the item, GET + PUT on the item proxy', () => {
    // 5.47.00 folded nine child resources into these. No ANY, no DELETE, no POST anywhere under /feedback,
    // and never a `{proxy+}` sibling of `{id}` (two variable parts at one level cannot be deployed).
    const routes = nonOptions(apiTemplate()).filter((m) => m.path === '/feedback' || m.path.startsWith('/feedback/'))
      .map((m) => `${m.route} [${m.authorizationType}]`).sort(byCodeUnit);
    expect(routes).toStrictEqual([
      'GET /feedback [COGNITO_USER_POOLS]',
      'GET /feedback/{id} [COGNITO_USER_POOLS]',
      'GET /feedback/{id}/{proxy+} [COGNITO_USER_POOLS]',
      'PUT /feedback/{id}/{proxy+} [COGNITO_USER_POOLS]',
    ]);
  });

  it('holds exactly GetItem/Query/UpdateItem on feedback — never Put, Delete or Scan', () => {
    // Customer data is never deleted, and a correction is an in-place update of
    // the existing item. Query reaches the gsi4-by-feedback-id index (the grant
    // names each index of the table exactly, lib/utils/exact-grants.ts; the
    // fixture's table has the one index `gsi1`), GetItem the base item.
    expect(allowedActions(apiTemplate(), ROLE, 'dynamodb:', 'Feedback'))
      .toStrictEqual(['dynamodb:GetItem', 'dynamodb:Query', 'dynamodb:UpdateItem']);
    const feedbackResources = roleStatements(apiTemplate(), ROLE)
      .filter((s) => s.resource.includes('Feedback')).map((s) => s.resource).join(' ');
    expect(feedbackResources, 'Query must reach the feedback-by-id GSI').toContain('/index/gsi1');
    expect(feedbackResources).not.toContain('/index/*');
  });

  it('reads aggregates (category config + CATEGORY_ACCESS rows) and bumps only the cache version row', () => {
    // UpdateItem is the data_version bump, pinned to the METRIC#meta partition by
    // api-stack-cache-versions.test.ts; PutItem (8.00.00, G139) an edit's write audit row, AUDIT#write#* alone
    // (lib/utils/write-audit-grants.test.ts).
    expect(allowedActions(apiTemplate(), ROLE, 'dynamodb:', 'Aggregates'))
      .toStrictEqual(['dynamodb:GetItem', 'dynamodb:PutItem', 'dynamodb:Query', 'dynamodb:UpdateItem']);
  });

  it('cannot reach projects, conversations, the processing queue or S3 beyond keeping Silver versions', () => {
    const statements = roleStatements(apiTemplate(), ROLE);
    const offenders = statements.filter((s) =>
      ['Projects', 'Conversations', 'Jobs'].some((t) => s.resource.includes(t))
      || s.actions.some((a) => a.startsWith('sqs:') || a.startsWith('bedrock:')));
    expect(offenders).toStrictEqual([]);
    // Its S3 grants: a write-once PutObject of the review as it was (lambda/shared/silver_provenance.py), under
    // silver/ and, for a workspace's review, under one workspace's ws/{ws}/silver/ (one id: `ws_` and 26 `?`).
    const s3 = statements.filter((s) => s.actions.some((a) => a.startsWith('s3:')));
    expect(s3.map((s) => s.actions)).toStrictEqual([['s3:PutObject'], ['s3:PutObject']]);
    expect(s3.map((s) => (s.resource.includes(`/ws/ws_${'?'.repeat(26)}/silver/*`) ? 'ws' : 'deployment')).sort(byCodeUnit))
      .toStrictEqual(['deployment', 'ws']);
    expect(s3.every((s) => s.resource.includes('silver/*'))).toBe(true);
  });

  it('is handed both table names and the raw bucket', () => {
    expect(Object.keys(lambdaEnv(apiTemplate(), 'feedback_edit_handler.lambda_handler')))
      .toStrictEqual(expect.arrayContaining(['FEEDBACK_TABLE', 'AGGREGATES_TABLE', 'RAW_DATA_BUCKET']));
  });
});

/** Every action the users Lambda's role is granted. */
const usersRoleActions = () => roleStatements(apiTemplate(), 'UsersLambdaRole').flatMap((s) => s.actions);

/** The stack's workspace-resolution managed policies, and `role`'s template (as JSON), which attaches the first. */
function resolutionPolicyAttachment(role: string): { policies: string[]; attached: string } {
  const policies = Object.keys(apiTemplate().findResources('AWS::IAM::ManagedPolicy'))
    .filter((id) => id.startsWith(WORKSPACE_RESOLUTION_POLICY_ID));
  const attached = JSON.stringify(Object.entries(apiTemplate().findResources('AWS::IAM::Role'))
    .find(([id]) => id.startsWith(role))?.[1]);
  return { policies, attached };
}

// ── X-Workspace-Id on the data path (docs/multi-workspace.md, lib/utils/workspace-resolution-grants.ts) ───────
// The metrics API, the feedback edits and the operator APIs (integrations, scrapers) resolve a request's workspace
// (lambda/shared/workspace_request.py) through the stack's one workspace-resolution policy, as the settings API does
// (platform-admin-writes.test.ts pins what that policy allows: GetItem on WS#* and AUDIT#WS#*, PutItem on AUDIT#WS#*
// only), and run the live platform-admin check in Cognito; nothing else of the control plane.
// The operator APIs also read, from their own policy, a PLUGIN# row's key (pk and sk: DynamoDB counts the request's
// Key in dynamodb:Attributes): a run in a workspace starts only a plugin the workspace enabled (7.14.00,
// lambda/shared/workspace_plugin_settings.py require_plugin_enabled); a read naming no attributes is refused (Null).
const PLUGIN_KEY_READ = [{
  actions: ['dynamodb:GetItem'],
  condition: {
    'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': ['PLUGIN#*'] },
    'ForAllValues:StringEquals': { 'dynamodb:Attributes': ['pk', 'sk'] },
    StringEqualsIfExists: { 'dynamodb:Select': 'SPECIFIC_ATTRIBUTES' },
    Null: { 'dynamodb:Attributes': 'false' },
  },
}];
// The S3 import is deployment-only (8.00.00, lib/utils/plugin-pause-grants.ts): no PLUGIN# row says a workspace has it
// on, so its check reads the workspace's META, its keys, status and trial alone (on while active, not a paused trial).
const PAUSE_READ = [{
  actions: ['dynamodb:GetItem'],
  condition: {
    'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': ['WS#*'] },
    'ForAllValues:StringEquals': { 'dynamodb:Attributes': ['pk', 'sk', 'status', 'trial'] },
    StringEqualsIfExists: { 'dynamodb:Select': 'SPECIFIC_ATTRIBUTES' },
    Null: { 'dynamodb:Attributes': 'false' },
  },
}];
describe.each([
  ['MetricsLambdaRole', []], ['FeedbackEditLambdaRole', []],
  ['IntegrationsLambdaRole', PLUGIN_KEY_READ], ['ScrapersLambdaRole', PLUGIN_KEY_READ],
  // The manual import (7.67.00, the import wizard): an import in a workspace.
  ['ManualImportLambdaRole', []],
  // The S3 import: its files under ws/{ws}/ and its runs in WS#{ws}#SOURCE_RUN#s3_import; an import there only with
  // the s3_import plugin on (the PR #606 review): the workspace active and not a paused trial.
  ['S3ImportLambdaRole', PAUSE_READ],
])('%s resolves X-Workspace-Id', (role, own) => {
  it('attaches the one workspace-resolution policy and writes nothing in voc-workspaces from its own', () => {
    const { policies, attached } = resolutionPolicyAttachment(role);
    expect(policies).toHaveLength(1);
    expect(attached).toContain(JSON.stringify({ Ref: policies[0] }));
    expect(policyStatementsOf(apiTemplate(), role)
      .filter((s) => s.resource.includes('Workspaces') && s.actions.some((a) => a.startsWith('dynamodb:')))
      .map((s) => ({ actions: s.actions, condition: s.condition })))
      .toStrictEqual(own);
  });
});

// Every API that resolves X-Workspace-Id, the feedback forms included: the live check and the resolver's environment.
describe.each([
  ['MetricsLambdaRole', 'metrics_handler.lambda_handler'],
  ['FeedbackEditLambdaRole', 'feedback_edit_handler.lambda_handler'],
  ['IntegrationsLambdaRole', 'integrations_handler.lambda_handler'],
  ['ScrapersLambdaRole', 'scrapers_handler.lambda_handler'],
  ['FeedbackFormLambdaRole', 'feedback_form_handler.lambda_handler'],
  ['ManualImportLambdaRole', 'manual_import_handler.lambda_handler'],
  ['S3ImportLambdaRole', 's3_import_handler.lambda_handler'],
])('%s runs the live platform-admin check', (role, handler) => {
  it('may run the live platform-admin check and nothing else in Cognito', () => {
    expect(actionsWithPrefix(roleStatements(apiTemplate(), role), 'cognito-idp:').sort(byCodeUnit))
      .toStrictEqual(['cognito-idp:AdminGetUser', 'cognito-idp:AdminListGroupsForUser']);
  });

  it('is handed the workspaces table and the user pool', () => {
    expect(Object.keys(lambdaEnv(apiTemplate(), handler)))
      .toStrictEqual(expect.arrayContaining(['WORKSPACES_TABLE', 'USER_POOL_ID']));
  });
});

// The settings API's erasure routes (lambda/shared/erasure_scope.py) resolve X-Workspace-Id for a member admin only,
// never elevating a platform admin. They read the membership through the stack's one workspace-resolution policy,
// which the role holds since 6.18.00 for its other workspace routes (platform-admin-writes.test.ts pins both): the
// role's own policy names voc-workspaces for nothing.
describe('SettingsLambdaRole reads a workspace membership for the erasure routes', () => {
  const role = 'SettingsLambdaRole';

  it('writes and reads nothing in voc-workspaces from its own policy', () => {
    expect(policyStatementsOf(apiTemplate(), role)
      .filter((s) => s.resource.includes('Workspaces') && s.actions.some((a) => a.startsWith('dynamodb:'))))
      .toStrictEqual([]);
  });

  it('is handed the workspaces table', () => {
    expect(Object.keys(lambdaEnv(apiTemplate(), 'settings_handler.lambda_handler')))
      .toStrictEqual(expect.arrayContaining(['WORKSPACES_TABLE']));
  });
});

// The operator APIs keep a workspace's plugin credentials in its own SSM parameters (decision 19,
// lambda/shared/workspace_plugin_store.py, lib/utils/workspace-secrets.ts): Get and Put on
// `voc/ws/{one workspace id}/credentials/*`, GetParametersByPath on that path, the key through SSM for those names
// only, never a Delete; no `voc/ws/*` secret; the prefix and the key in the environment. (Their config lists are
// voc-aggregates rows, under the PutItem these roles already hold there.)
const ONE_WORKSPACE = `ws_${'?'.repeat(26)}`;
/** The names of a workspace's credentials path no plugin id can be (`_design_tools`, `_radar_exa`): denied (G15). */
const RESERVED_NAMES = `:parameter/voc/ws/${ONE_WORKSPACE}/credentials/${RESERVED_NAME_MARK}*`;
/** The role's grants on the workspaces' parameters (its Allows: the Denies on {@link RESERVED_NAMES} left out). */
const onWorkspaceParameters = (role: string) => policyStatementsOf(apiTemplate(), role)
  .filter((s) => s.resource.includes(':parameter/voc/ws/') || JSON.stringify(s.condition ?? {}).includes(':parameter/voc/ws/'))
  .filter((s) => !`${s.resource}${JSON.stringify(s.condition ?? {})}`.includes(RESERVED_NAMES));
/** The role's Deny statements on the workspaces' parameters or their key use, as the template holds them (G15). */
const parameterDenies = (role: string) => Object.entries(apiTemplate().findResources('AWS::IAM::Policy'))
  .filter(([id]) => id.startsWith(role))
  .flatMap(([, resource]) => IamPolicySchema.parse(resource).Properties.PolicyDocument.Statement)
  .filter((s) => s.Effect === 'Deny' && JSON.stringify(s).includes(':parameter/voc/ws/'));
/** A statement's actions (sorted) and whether its resource or condition names `fragment`. */
const shapeOf = (s: { actions: string[]; resource: string; condition?: unknown }, fragment: string) => ({
  actions: [...s.actions].sort(byCodeUnit),
  names: s.resource.includes(fragment) || JSON.stringify(s.condition ?? {}).includes(fragment),
});

describe.each([
  ['IntegrationsLambdaRole', 'integrations_handler.lambda_handler'],
  ['ScrapersLambdaRole', 'scrapers_handler.lambda_handler'],
])('%s reads and writes a workspace\'s parameters', (role, handler) => {
  it('may Get and Put every plugin\'s credentials parameter of one workspace id, and list that path', () => {
    const ssm = onWorkspaceParameters(role).filter((s) => s.actions.some((a) => a.startsWith('ssm:')))
      .map((s) => ({ ...shapeOf(s, `:parameter/voc/ws/${ONE_WORKSPACE}/credentials`), resource: s.resource }))
      .sort((a, b) => byCodeUnit(a.actions.join(), b.actions.join()));
    expect(ssm.map(({ actions, names }) => ({ actions, names }))).toStrictEqual([
      { actions: ['ssm:GetParameter', 'ssm:PutParameter'], names: true },
      { actions: ['ssm:GetParametersByPath'], names: true }]);
    expect(ssm.map((s) => [s.resource.includes('/credentials/*"'), s.resource.includes('/configs')]))
      .toStrictEqual([[true, false], [false, false]]);
    expect(actionsWithPrefix(policyStatementsOf(apiTemplate(), role), 'ssm:')).toStrictEqual([
      'ssm:GetParameter', 'ssm:GetParametersByPath', 'ssm:PutParameter']);
  });

  it('decrypts and encrypts with the deployment key only through SSM, for those parameters only', () => {
    const kms = onWorkspaceParameters(role).filter((s) => s.actions.some((a) => a.startsWith('kms:')));
    const condition = JSON.stringify(kms[0]?.condition);
    expect({
      statements: kms.length, actions: [...(kms[0]?.actions ?? [])].sort(byCodeUnit),
      onTheKey: /Key/.test(kms[0]?.resource ?? ''), throughSsm: condition.includes('"kms:ViaService"') && condition.includes('ssm.'),
      forTheNames: condition.includes('"kms:EncryptionContext:PARAMETER_ARN"')
        && condition.includes(`:parameter/voc/ws/${ONE_WORKSPACE}/credentials/*`),
    }).toStrictEqual({ statements: 1, actions: ['kms:Decrypt', 'kms:Encrypt'], onTheKey: true, throughSsm: true,
      forTheNames: true });
  });

  it('is denied the workspace\'s names no plugin id can be, and the key\'s use for them (G15, 8.00.00)', () => {
    // `credentials/*` matches `_design_tools` and `_radar_exa` too, the settings and Radar APIs' alone: an explicit
    // Deny keeps them out of this role in IAM, not only in its code.
    const denies = parameterDenies(role).map((s) => ({
      actions: [...statementActions(s)].sort(byCodeUnit),
      reserved: JSON.stringify(s).includes(RESERVED_NAMES),
      everyPlugin: JSON.stringify(s).includes('/credentials/*'),
      byEncryptionContext: JSON.stringify(s.Condition ?? {}).includes('"kms:EncryptionContext:PARAMETER_ARN"'),
    })).sort((a, b) => byCodeUnit(a.actions.join(), b.actions.join()));
    expect(denies).toStrictEqual([
      { actions: ['kms:Decrypt', 'kms:Encrypt'], reserved: true, everyPlugin: false, byEncryptionContext: true },
      { actions: ['ssm:GetParameter', 'ssm:PutParameter'], reserved: true, everyPlugin: false, byEncryptionContext: false },
    ]);
  });

  it('holds no secret of a workspace any more, only the shared one\'s Get, Put and (8.00.00) Describe', () => {
    const secrets = policyStatementsOf(apiTemplate(), role).filter((s) => s.actions.some((a) => a.startsWith('secretsmanager:')));
    expect(actionsWithPrefix(secrets, 'secretsmanager:'))
      .toStrictEqual(['secretsmanager:DescribeSecret', 'secretsmanager:GetSecretValue', 'secretsmanager:PutSecretValue']);
    expect(secrets.some((s) => s.resource.includes('voc/ws'))).toBe(false);
    expect(actionsWithPrefix(policyStatementsOf(apiTemplate(), role), 'ssm:DeleteParameter')).toStrictEqual([]);
  });

  it('is handed the workspaces\' parameter prefix and the key, and no secret prefix', () => {
    const env = lambdaEnv(apiTemplate(), handler);
    expect({
      prefix: env.WORKSPACE_PARAMETER_PREFIX, key: /Key/.test(JSON.stringify(env.WORKSPACE_PARAMETER_KEY_ARN)),
      secretPrefix: 'WORKSPACE_SECRET_PREFIX' in env,
    }).toStrictEqual({ prefix: '/voc/ws', key: true, secretPrefix: false });
  });
});

// The feedback forms (docs/multi-workspace.md, "Public and non-user entry points"): the signed-in routes resolve
// X-Workspace-Id, and a workspace form's FORM#{id} lookup row is read, put and deleted (lambda/shared/workspace_routing.py).
describe('FeedbackFormLambdaRole routes a workspace\'s forms', () => {
  const role = 'FeedbackFormLambdaRole';
  const onWorkspaces = () => policyStatementsOf(apiTemplate(), role)
    .filter((s) => s.resource.includes('Workspaces') && s.actions.some((a) => a.startsWith('dynamodb:')));

  it('reads, puts and deletes FORM#* only from its own policy, and resolves through the one resolution policy', () => {
    // WS#* and AUDIT#WS#* (the membership reads, the entry and form_deleted audit rows) come with the stack's
    // workspace-resolution policy (lib/utils/workspace-resolution-grants.ts), as for every API that resolves.
    const shapes = onWorkspaces().map((s) => ({ actions: [...s.actions].sort(byCodeUnit), condition: s.condition }));
    const keys = (keys: string[]) => ({ 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': keys } });
    expect(shapes).toStrictEqual(expect.arrayContaining([
      { actions: ['dynamodb:GetItem'], condition: keys(['FORM#*']) },
      { actions: ['dynamodb:DeleteItem', 'dynamodb:PutItem'], condition: keys(['FORM#*']) },
      // A form put live in a workspace checks its trial in the write's own transaction (7.71.00, review round 1 S5):
      // a ConditionCheck of META, which writes nothing.
      { actions: ['dynamodb:ConditionCheckItem'], condition: keys(['WS#*']) },
    ]));
    expect(shapes).toHaveLength(3);
    const { policies, attached } = resolutionPolicyAttachment(role);
    expect(attached).toContain(JSON.stringify({ Ref: policies[0] }));
  });

  it('deletes only the deployment\'s and one workspace\'s form rows and test responses in aggregates', () => {
    const deletes = policyStatementsOf(apiTemplate(), role)
      .filter((s) => s.actions.includes('dynamodb:DeleteItem') && s.resource.includes('Aggregates'));
    expect(deletes.map((s) => s.condition)).toStrictEqual([{ 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': [
      'FEEDBACK_FORM', `WS#ws_${'?'.repeat(26)}#FEEDBACK_FORM`,
      'FEEDBACK_FORM_TEST', `WS#ws_${'?'.repeat(26)}#FEEDBACK_FORM_TEST`] } }]);
  });
});

// 3h-S7 (the owner's decision on 7.355.00's Open): a workspace prototype version's save claims its pin form's lookup row,
// which the public pin submit finds the form by (lambda/shared/workspace_routing.py hold_lookup): a conditional put,
// and on a replay one consistent read of it. In a customer-managed policy of its own, so the role's inline policy keeps
// its size (api-stack-mcp.test.ts). VocCoreStack's since 8.00.00 (the table's stack: VocApiStack's resource budget).
describe('ProjectsLambdaRole claims a workspace pin form\'s lookup row', () => {
  const pinForms = { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': [`FORM#pf_${'?'.repeat(16)}`] } };
  const corePolicies = () => coreTemplateOf(apiTemplate()).findResources('AWS::IAM::ManagedPolicy');
  const policyEntry = () => Object.entries(corePolicies()).find(([id]) => id.startsWith('PinFormLookupPolicy'));

  it('puts and reads FORM#pf_<16> rows only, deletes none, from a policy of its own attached to the role', () => {
    const entry = policyEntry();
    expect(entry, 'no PinFormLookupPolicy').toBeDefined();
    const allows = IamPolicySchema.parse(entry?.[1]).Properties.PolicyDocument.Statement
      .filter((s) => (s.Effect ?? 'Allow') === 'Allow')
      .map((s) => ({ actions: [...statementActions(s)].sort(byCodeUnit), resource: s.Resource, condition: s.Condition }));
    // The workspaces table itself, never `*`, another table or an index.
    const workspacesTable = { 'Fn::GetAtt': [expect.stringMatching(/^Workspaces[0-9A-F]{8}$/), 'Arn'] };
    // The put held to the attributes the claim writes (7.372.00): an overwrite IAM allows carries routing fields only.
    const putHeld = { ...pinForms, 'ForAllValues:StringEquals': { 'dynamodb:Attributes': ['pk', 'sk', 'workspace_id', 'created_at'] } };
    expect(allows).toStrictEqual([
      { actions: ['dynamodb:PutItem'], resource: workspacesTable, condition: putHeld },
      { actions: ['dynamodb:GetItem'], resource: workspacesTable, condition: pinForms },
    ]);
    expect(corePolicyIdsOf(apiTemplate(), 'ProjectsLambdaRole')).toContain(entry?.[0]);
    // Nothing of voc-workspaces in the role's inline policy (its size check): no put, read or delete of a FORM# row.
    const inline = policyStatementsOf(apiTemplate(), 'ProjectsLambdaRoleDefaultPolicy');
    expect(inline.filter((s) => s.resource.includes('Workspaces'))).toStrictEqual([]);
  });

  it('is the document generator\'s too, for a workspace build, with the table named and nothing inline (7.397.00)', () => {
    const entry = policyEntry();
    // One policy for both roles: no second copy, and none in VocApiStack (the stack's resource headroom).
    const copies = (policies: Record<string, unknown>) => Object.keys(policies)
      .filter((id) => id.startsWith('PinFormLookupPolicy')).length;
    expect({ core: copies(corePolicies()), api: copies(apiTemplate().findResources('AWS::IAM::ManagedPolicy')) })
      .toStrictEqual({ core: 1, api: 0 });
    expect(corePolicyIdsOf(apiTemplate(), 'DocumentGeneratorRole')).toContain(entry?.[0]);
    const inline = policyStatementsOf(apiTemplate(), 'DocumentGeneratorRoleDefaultPolicy');
    expect(inline.filter((s) => s.resource.includes('Workspaces') && s.actions.some((a) => a.startsWith('dynamodb:'))))
      .toStrictEqual([]);
    const generator = Object.entries(apiTemplate().findResources('AWS::Lambda::Function'))
      .find(([id]) => id.startsWith('DocumentGeneratorJob'));
    expect(LambdaEnvSchema.parse(generator?.[1]).Properties.Environment?.Variables).toHaveProperty('WORKSPACES_TABLE');
  });
});

describe('the integrations API clears a workspace\'s breaker row', () => {
  it('may delete only CIRCUIT#* and one workspace\'s WS#{ws}#CIRCUIT#* rows in aggregates', () => {
    const deletes = policyStatementsOf(apiTemplate(), 'IntegrationsLambdaRole')
      .filter((s) => s.actions.includes('dynamodb:DeleteItem'));
    expect(deletes.map((s) => s.condition)).toStrictEqual([{ 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': [
      'CIRCUIT#*', `WS#ws_${'?'.repeat(26)}#CIRCUIT#*`] } }]);
  });
});

describe('category access wiring', () => {
  it('serves GET /feedback/access from the metrics Lambda behind Cognito', () => {
    const method = resolveMethod(apiMethods(apiTemplate()), 'GET', '/feedback/access');
    expect(method, 'GET /feedback/access is not wired').toBeDefined();
    expect(method?.authorizationType).toBe('COGNITO_USER_POOLS');
    expect(method?.integrationFunctionId).toBe(functionIdForHandler(apiTemplate(), 'metrics_handler.py'));
  });

  it('lets the metrics Lambda read the CATEGORY_ACCESS rows in aggregates', () => {
    expect(allowedActions(apiTemplate(), 'MetricsLambdaRole', 'dynamodb:', 'Aggregates'))
      .toStrictEqual(expect.arrayContaining(['dynamodb:GetItem', 'dynamodb:Query']));
  });

  it('gives the users Lambda exactly GetItem/PutItem/BatchGetItem (+ the version bumps) on aggregates, and its name', () => {
    // GET/PUT /users/{username}/category-access read and write ONE row per user;
    // GET /users batch-reads every listed user's USERFLAGS row (shared/user_flags.py).
    // UpdateItem: the config_version bump, pinned to METRIC#meta (api-stack-cache-versions.test.ts).
    // UpdateItem also: a workspace's own version bump after a save inside it (7.456.00). No delete.
    // Query (8.00.00, G64): the accounts an address named, read back for an erasure (lambda/shared/identity_rows.py),
    // on the IDENTITY# partitions alone (api-users-identity-grant.test.ts).
    expect(allowedActions(apiTemplate(), 'UsersLambdaRole', 'dynamodb:', 'Aggregates'))
      .toStrictEqual(['dynamodb:BatchGetItem', 'dynamodb:GetItem', 'dynamodb:PutItem', 'dynamodb:Query',
        'dynamodb:UpdateItem']);
    expect(allowedActions(apiTemplate(), 'UsersLambdaRole', 'dynamodb:', 'Feedback')).toStrictEqual([]);
    expect(lambdaEnv(apiTemplate(), 'users_handler.lambda_handler')).toHaveProperty('AGGREGATES_TABLE');
  });

  it('gives the manual import Lambda only BatchGetItem on the feedback table, and its name', () => {
    // A CSV dataset upload (issue #411, docs/csv-import.md) reads the stored rows it names to
    // tell new / changed / unchanged apart. Keyed reads only: no Scan, no Query, no write.
    expect(allowedActions(apiTemplate(), 'ManualImportLambdaRole', 'dynamodb:', 'Feedback'))
      .toStrictEqual(['dynamodb:BatchGetItem']);
    expect(lambdaEnv(apiTemplate(), 'manual_import_handler.lambda_handler')).toHaveProperty('FEEDBACK_TABLE');
  });

  it('lets the users Lambda list group memberships per group for GET /users (E2E F10)', () => {
    // users_handler._groups_by_username: ListGroups + ListUsersInGroup instead of
    // one AdminListGroupsForUser per user. Without them GET /users is a 500.
    expect(usersRoleActions()).toStrictEqual(expect.arrayContaining(['cognito-idp:ListGroups', 'cognito-idp:ListUsersInGroup']));
  });

  it('keeps cognito-idp:AdminGetUser on the users Lambda (username → sub)', () => {
    expect(usersRoleActions()).toContain('cognito-idp:AdminGetUser');
  });

  it('gives the users Lambda the group reads and writes of PUT /users/{username}/platform-admin', () => {
    // Grant = AdminAddUserToGroup, revoke = AdminRemoveUserFromGroup; the target's groups and the last enabled
    // platform admin are read with AdminListGroupsForUser and ListUsersInGroup (users_handler.py).
    expect(usersRoleActions()).toStrictEqual(expect.arrayContaining(['cognito-idp:AdminAddUserToGroup',
      'cognito-idp:AdminRemoveUserFromGroup', 'cognito-idp:AdminListGroupsForUser', 'cognito-idp:ListUsersInGroup']));
  });
});

describe('category reprocess is started by the settings Lambda', () => {
  const WORKER = 'voc-category-reprocess';

  it('names the worker in CATEGORY_REPROCESS_FUNCTION', () => {
    const env = lambdaEnv(apiTemplate(), 'settings_handler.lambda_handler');
    expect(JSON.stringify(env.CATEGORY_REPROCESS_FUNCTION)).toContain(WORKER);
  });

  /** The settings role's ONE lambda:InvokeFunction statement's resource. */
  function settingsInvokeResource(): string {
    // (8.00.00: in the role's customer-managed policy in VocCoreStack, api-data-lambdas.ts SETTINGS_API_CORE_POLICY_ID)
    const invokes = rolePermissionsOf(apiTemplate(), 'SettingsLambdaRole')
      .filter((s) => s.actions.includes('lambda:InvokeFunction'));
    expect(invokes, 'expected exactly one lambda:InvokeFunction statement').toHaveLength(1);
    return itemAt(invokes, 0).resource;
  }

  it('may invoke exactly that worker, the retention worker, the design capture, the forms API and its assist twin (never itself)', () => {
    // The twin only (never itself): a design-reference refresh and every settings
    // assist job run on voc-settings-assist (api-assist-workers.ts).
    // The retention worker: POST /settings/erasure starts an erasure job.
    // voc-design-capture (VocIngestionStack): a live-website design reference.
    // (8.00.00, G135) voc-aggregates-rebuild: POST /settings/aggregates/rebuild starts the counters' rebuild.
    // (8.00.00) voc-feedback-form-api: a form report's AI summary reads the stored answers as its starter.
    const resource = settingsInvokeResource();
    const names = [`${WORKER}-`, 'voc-retention-', 'voc-settings-assist-', 'voc-design-capture-', 'voc-aggregates-rebuild-',
      'voc-feedback-form-api-'];
    expect(names.filter((name) => !resource.includes(`:function:${name}`)), 'missing invoke targets').toStrictEqual([]);
    expect(resource.match(/:function:/g)).toHaveLength(names.length);
    expect(resource, 'settings must not invoke itself').not.toContain(':function:voc-settings-api-');
    expect(JSON.stringify(lambdaEnv(apiTemplate(), 'settings_handler.lambda_handler').FEEDBACK_FORM_FUNCTION))
      .toContain('voc-feedback-form-api-');
  });

  it('names the retention worker in RETENTION_FUNCTION (prefix-aware, like the processing stack)', () => {
    expect(JSON.stringify(lambdaEnv(apiTemplate(), 'settings_handler.lambda_handler').RETENTION_FUNCTION))
      .toContain('voc-retention-');
    expect(JSON.stringify(lambdaEnv(apiTemplatePrefixed(), 'settings_handler.lambda_handler').RETENTION_FUNCTION))
      .toContain('b-voc-retention-');
  }, SYNTH_TIMEOUT_MS);

  it('invokes by deterministic unqualified ARNs', () => {
    expect(settingsInvokeResource(), 'no version/alias wildcard').not.toContain('*');
  });

  it('prefixes the worker name in a prefixed deployment, matching the processing stack', () => {
    const env = lambdaEnv(apiTemplatePrefixed(), 'settings_handler.lambda_handler');
    expect(JSON.stringify(env.CATEGORY_REPROCESS_FUNCTION)).toContain(`b-${WORKER}-`);
  });
});

describe('the settings Lambda can test models and read their quotas', () => {
  const ROLE = 'SettingsLambdaRole';

  it('may invoke every allowlisted model (POST /settings/model/test calls Converse on it)', () => {
    // The text models' profile statements (one per shared Claude policy, lib/utils/claude-model-grant.ts;
    // their other parts: lib/utils/claude-model-grant.test.ts); the image model's own one (ARN only) is pinned in
    // api-settings-image-model-iam.test.ts.
    const grant = claudeRoleGrantOf('Api', apiTemplate().toJSON(), ROLE);
    const profiles = grant.statements.filter((s) => s.resources.some((arn) => arn.includes(':inference-profile/')));
    expect(profiles).toHaveLength(Math.ceil(ALLOWED_MODEL_IDS.length / MODELS_PER_POLICY));
    expect(missingModelGrants([grant], ALLOWED_MODEL_IDS, 'global')).toStrictEqual([]);
  });

  it('may stream every model it may invoke (Check tools on the chat surface calls ConverseStream, 7.66.00)', () => {
    // shared/model_capacity.py _streamed_tool_call: without InvokeModelWithResponseStream every tools check of a
    // model that may serve chat answers no_access.
    expect(statementsWithoutStream(claudeRoleGrantOf('Api', apiTemplate().toJSON(), ROLE))).toStrictEqual([]);
  });

  it('holds ListServiceQuotas on * and GetServiceQuota on Bedrock quotas only, no other Service Quotas action', () => {
    const quotaStatements = roleStatements(apiTemplate(), ROLE)
      .filter((s) => s.actions.some((action) => action.startsWith('servicequotas:')));
    expect(quotaStatements.map((s) => s.actions)).toStrictEqual([['servicequotas:ListServiceQuotas'], ['servicequotas:GetServiceQuota']]);
    expect(JSON.parse(itemAt(quotaStatements, 0).resource)).toBe('*');
    // Scoped to this account and region's Bedrock quotas, never `*`.
    expect(itemAt(quotaStatements, 1).resource).toMatch(/:servicequotas:.*:bedrock\/\*/);
  });

  it('documents the read-only wildcards with scoped cdk-nag acknowledgements', () => {
    // Read where cdk-nag 3 looks: the role's DefaultPolicy resource and its ancestors.
    const policy = defaultPolicyResource(buildApiStack().node.findChild(ROLE));
    expect(acknowledgementCovering(policy, 'AwsSolutions-IAM5[Resource::*]')?.reason)
      .toContain('servicequotas:ListServiceQuotas supports no resource-level permission');
    expect(acknowledgementCovering(
      policy, 'AwsSolutions-IAM5[Resource::arn:<AWS::Partition>:servicequotas:<AWS::Region>:<AWS::AccountId>:bedrock/*]',
    )?.reason).toContain('servicequotas:GetServiceQuota is read-only');
  }, SYNTH_TIMEOUT_MS);

  it('may list the raw bucket, so archiving a design reference can find its copied icons (5.48.00)', () => {
    // ListObjectsV2 is authorized by s3:ListBucket on the BUCKET ARN, not by an object grant. The
    // `company-context/*` read grant carries s3:ListBucket on the bucket itself; without it every
    // reference archive would answer 503 after the row is archived.
    const reads = roleStatements(apiTemplate(), ROLE)
      .filter((s) => s.effect === 'Allow' && s.actions.includes('s3:ListBucket') && s.resource.includes('company-context/*'));
    expect(reads).toHaveLength(1);
    const resources = z.array(z.unknown()).parse(JSON.parse(itemAt(reads, 0).resource));
    const bucketLevel = resources.filter((r) => !JSON.stringify(r).includes('/'));
    expect(bucketLevel).toHaveLength(1);
  });

  // ws/{one id}/company-context/design/*: one workspace id per pattern (26 `?`), never `ws/*`. Read and put on the
  // whole design prefix (part 2a); every version's delete on a reference's preview and icons only (part 2b).
  const design = `ws/ws_${'?'.repeat(26)}/company-context/design/`;
  const workspaceDesign = () => roleStatements(apiTemplate(), ROLE).filter((s) => s.resource.includes(design));

  it("reads and writes a workspace's design objects, and deletes only its read copies, under one workspace id's prefix", () => {
    expect(workspaceDesign().map((s) => s.actions)).toStrictEqual([
      ['s3:DeleteObject', 's3:DeleteObjectVersion', 's3:ListBucketVersions'], ['s3:GetObject', 's3:PutObject'],
    ]);
    expect(roleStatements(apiTemplate(), ROLE).some((s) => s.resource.includes('ws/*/company-context'))).toBe(false);
  });

  /** The role's SSM statements (its inline ones and those of its customer-managed policy in VocCoreStack). */
  const ssmStatements = () => rolePermissionsOf(apiTemplate(), ROLE).filter((s) => s.actions.some((a) => a.startsWith('ssm:')));

  it("reads and writes the deployment's design-tool tokens parameter alone, its only other SSM statement (8.00.00, G151)", () => {
    // One SecureString in place of a secret (lib/utils/deployment-parameters.ts `/voc/design/integrations`).
    expect(ssmStatements().filter((s) => s.resource.includes(DESIGN_INTEGRATIONS_PARAMETER_PATH)).map((s) => s.actions))
      .toStrictEqual([['ssm:GetParameter', 'ssm:PutParameter']]);
  });

  it("reads and writes a workspace's design-tool tokens parameter only, never a plugin's, and deletes none (part 2b)", () => {
    const ssm = ssmStatements().filter((s) => !s.resource.includes(DESIGN_INTEGRATIONS_PARAMETER_PATH));
    expect(ssm.map((s) => s.actions)).toStrictEqual([['ssm:GetParameter', 'ssm:PutParameter']]);
    expect(ssm[0]?.resource).toContain(`/ws_${'?'.repeat(26)}/credentials/_design_tools"`);
    expect(ssm[0]?.resource).not.toContain('credentials/*');
    expect(Object.keys(serviceEnvironment(apiTemplate(), 'voc-settings-api'))).toStrictEqual(
      expect.arrayContaining(['WORKSPACE_PARAMETER_PREFIX', 'WORKSPACE_PARAMETER_KEY_ARN']));
  });

  it("names the design-tool tokens parameter as the settings API builds it", () => {
    expect(DESIGN_TOOLS_PARAMETER)
      .toBe(sourceStringConstant('DESIGN_TOOLS_NAME', 'lambda', 'shared', 'workspace_ids.py'));
  });

  it("deletes a workspace's reference previews and icons only, and reads and puts its whole design prefix", () => {
    const [deletes, readWrite] = workspaceDesign();
    expect(deletes?.resource).toContain(`${design}logo_preview_*"`);
    expect(deletes?.resource).toContain(`${design}icons_*"`);
    expect(deletes?.resource).not.toContain(`${design}*"`);
    expect(readWrite?.resource).toContain(`${design}*"`);
  });
});

describe('the data explorer never deletes customer data', () => {
  const ROLE = 'DataExplorerLambdaRole';

  it.each(['DELETE /data-explorer/s3', 'DELETE /data-explorer/feedback'])('does not wire %s', (route) => {
    const methods = apiMethods(apiTemplate());
    const parts = route.split(' ');
    expect(resolveMethod(methods, itemAt(parts, 0), itemAt(parts, 1)), `${route} reaches a Lambda`).toBeUndefined();
  });

  it('routes no ANY and no DELETE anywhere under /data-explorer (the proxy lists its verbs)', () => {
    const anyOrDelete = apiMethods(apiTemplate())
      .filter((m) => m.path.startsWith('/data-explorer'))
      .filter((m) => m.httpMethod === 'ANY' || m.httpMethod === 'DELETE');
    expect(anyOrDelete.map((m) => m.route)).toStrictEqual([]);
  });

  it('wires exactly GET and PUT on one Cognito proxy (5.47.00)', () => {
    const routes = nonOptions(apiTemplate())
      .filter((m) => m.path.startsWith('/data-explorer'))
      .map((m) => `${m.route} [${m.authorizationType}]`)
      .sort(byCodeUnit);
    expect(routes).toStrictEqual([
      'GET /data-explorer/{proxy+} [COGNITO_USER_POOLS]',
      'PUT /data-explorer/{proxy+} [COGNITO_USER_POOLS]',
    ]);
  });

  it.each([
    ['GET', '/data-explorer/buckets'], ['GET', '/data-explorer/s3'], ['GET', '/data-explorer/s3/preview'],
    ['PUT', '/data-explorer/s3'], ['PUT', '/data-explorer/feedback'],
  ])('routes %s %s to the data explorer Lambda', (verb, path) => {
    expect(resolveMethod(apiMethods(apiTemplate()), verb, path)?.integrationFunctionId)
      .toBe(functionIdForHandler(apiTemplate(), 'data_explorer_handler.py'));
  });

  it('holds no s3:DeleteObject* and no dynamodb:DeleteItem', () => {
    const allowed = roleStatements(apiTemplate(), ROLE)
      .filter((s) => s.effect === 'Allow')
      .flatMap((s) => s.actions);
    expect(allowed.filter((a) => a.startsWith('s3:Delete') || a === 'dynamodb:DeleteItem'
      || a === 'dynamodb:BatchWriteItem')).toStrictEqual([]);
  });

  it('edits feedback in place only: read actions plus UpdateItem', () => {
    const writes = allowedActions(apiTemplate(), ROLE, 'dynamodb:', 'Feedback')
      .filter((a) => !['dynamodb:BatchGetItem', 'dynamodb:ConditionCheckItem', 'dynamodb:DescribeTable',
        'dynamodb:GetItem', 'dynamodb:GetRecords', 'dynamodb:GetShardIterator', 'dynamodb:Query',
        'dynamodb:Scan'].includes(a));
    expect(writes).toStrictEqual(['dynamodb:UpdateItem']);
  });

  it('reads the aggregates table (the categories config a category edit is validated against) and bumps only the version row', () => {
    // UpdateItem: the data_version bump, pinned to METRIC#meta (api-stack-cache-versions.test.ts); PutItem (8.00.00,
    // G139) a write's audit row, AUDIT#write#* alone (lib/utils/write-audit-grants.test.ts).
    expect(allowedActions(apiTemplate(), ROLE, 'dynamodb:', 'Aggregates'))
      .toStrictEqual(['dynamodb:GetItem', 'dynamodb:PutItem', 'dynamodb:UpdateItem']);
    expect(lambdaEnv(apiTemplate(), 'data_explorer_handler.lambda_handler').AGGREGATES_TABLE).toBeDefined();
  });

  it('resolves a request\'s workspace: the resolver\'s environment and the live platform-admin check', () => {
    // lambda/api/data_explorer_handler.py `ResolvedRoutes` (lambda/shared/workspace_request.py): the workspaces table
    // and the user pool the platform admin's live check reads (lib/utils/workspace-resolution-grants.ts).
    expect(Object.keys(lambdaEnv(apiTemplate(), 'data_explorer_handler.lambda_handler')))
      .toStrictEqual(expect.arrayContaining(['WORKSPACES_TABLE', 'USER_POOL_ID']));
    const cognito = roleStatements(apiTemplate(), ROLE)
      .filter((s) => s.effect === 'Allow' && s.actions.some((a) => a.startsWith('cognito-idp:')))
      .flatMap((s) => s.actions)
      .sort(byCodeUnit);
    expect(cognito).toStrictEqual(['cognito-idp:AdminGetUser', 'cognito-idp:AdminListGroupsForUser']);
  });

  it('can keep the Silver version of an edit: a put that covers silver/*, the raw bucket and the app release', () => {
    // lambda/shared/silver_provenance.py writes silver/{source}/{id}/…; the bucket-wide put covers it, and the
    // bucket policy's write-once Deny applies (the writer sends If-None-Match).
    const puts = roleStatements(apiTemplate(), ROLE)
      .filter((s) => s.effect === 'Allow' && s.actions.includes('s3:PutObject'))
      .map((s) => s.resource);
    expect(puts.some((r) => r.includes('RawData') && r.includes('"/*"'))).toBe(true);  // the bucket's every key
    expect(Object.keys(lambdaEnv(apiTemplate(), 'data_explorer_handler.lambda_handler')))
      .toStrictEqual(expect.arrayContaining(['RAW_DATA_BUCKET', 'APP_VERSION']));
  });
});


describe('ballots Lambda IAM grants', () => {
  // A ballot is a DECISION record, not customer voice: it is never written to the
  // feedback table and never enqueued for processing, so it gains no sentiment, no
  // persona and no place in any customer metric. That split was made at the write
  // path on purpose, and a comment cannot enforce it — the grants can. The ballots
  // role holds the aggregates table and nothing else, so the unwanted write is
  // impossible rather than merely absent from today's handler.
  const ballotsStatements = () => roleStatements(apiTemplate(), 'BallotsLambdaRole');

  it('can write the aggregates table, which holds sessions and ballots', () => {
    const writes = ballotsStatements().filter(
      (s) => s.actions.includes('dynamodb:UpdateItem') && s.resource.includes('Aggregates'),
    );

    expect(writes.length).toBeGreaterThan(0);
  });

  it('holds only the three item actions the handler calls, and no listing or deletion', () => {
    // `grantReadWriteData` would have handed over Query, Scan, DeleteItem,
    // BatchGetItem and BatchWriteItem across the whole aggregates table — which
    // also holds every feedback-form configuration and every signed-in reviewer's
    // ballot — on the ONE function in this stack that two unauthenticated routes
    // reach. The handler reads one item at a time, creates a session and upserts;
    // it never lists, never deletes, never writes in bulk.
    //
    // Asserted as an exact SET rather than as an absence list, so an action nobody
    // considered cannot arrive unremarked: a new grant fails this test and has to
    // be argued for.
    expect(actionsWithPrefix(ballotsStatements(), 'dynamodb:')).toStrictEqual([
      'dynamodb:GetItem',
      'dynamodb:PutItem',
      'dynamodb:UpdateItem',
    ]);
  });

  it('may only GetItem the projects table, to gate a session on project access', () => {
    const onProjects = ballotsStatements().filter((s) => s.resource.includes('Projects'));
    // Guard the logical-id filter so a construct rename cannot make this vacuous.
    expect(onProjects.length, 'no ballots statement names the Projects table').toBeGreaterThan(0);
    const actions = new Set(onProjects.flatMap((s) => s.actions));

    expect([...actions]).toStrictEqual(['dynamodb:GetItem']);
  });

  it('reads only a workspace\'s membership and status in voc-workspaces, and writes there only a room vote\'s audit row', () => {
    // A room vote in a workspace (7.301.00): the facilitator routes resolve the caller's membership (the projects seam,
    // no platform-admin entry), and a phone's routed vote checks its workspace is active. Its VOTE#{id} routing row is
    // in voc-aggregates, under the three actions above. (8.00.00) An open or a close of a workspace's room vote puts
    // one audit row in AUDIT#WS#{ws} (lambda/shared/write_audit.py): PutItem on that partition alone.
    const onWorkspaces = policyStatementsOf(apiTemplate(), 'BallotsLambdaRole')
      .filter((s) => s.resource.includes('Workspaces'))
      .map((s) => ({ actions: s.actions, condition: s.condition }));
    expect(onWorkspaces.filter((s) => s.actions.includes('dynamodb:PutItem'))).toStrictEqual([{
      actions: ['dynamodb:PutItem'],
      condition: { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': ['AUDIT#WS#*'] } },
    }]);
    expect(onWorkspaces.filter((s) => !s.actions.includes('dynamodb:PutItem'))).toStrictEqual([{
      actions: ['dynamodb:GetItem'],
      condition: {
        'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': ['WS#*'] },
        'ForAllValues:StringEquals': { 'dynamodb:Attributes': ['pk', 'sk', 'role', 'status', 'name', 'slug'] },
        StringEqualsIfExists: { 'dynamodb:Select': 'SPECIFIC_ATTRIBUTES' },
        Null: { 'dynamodb:Attributes': 'false' },
      },
    // And M3's freeze row, its keys only (M3-2, 7.551.00): a ballot or an open on the deployment's board is refused
    // while it stands; and the cut-over's mark and the default slug's guard, a ballot on default's board too. Still
    // GetItem alone, so the three actions above are unchanged.
    }, ...FREEZE_REFUSAL_READS]);
    expect(lambdaEnv(apiTemplate(), 'ballots_handler.lambda_handler')).toHaveProperty('WORKSPACES_TABLE');
  });

  it('cannot reach the feedback table or the processing queue', () => {
    // The resource-name matching is the same logical-ID substring approach the
    // metrics grant test above uses, and carries the same caveat: renaming the
    // Feedback table construct fails this test rather than silently passing it.
    const offenders = ballotsStatements().filter(
      (s) => s.resource.includes('Feedback') || s.actions.some((a) => a.startsWith('sqs:')),
    );

    expect(
      offenders,
      'the ballots Lambda has been granted access to customer feedback or to the '
      + 'processing queue. A ballot is an internal decision record: enriching it '
      + 'would assign a colleague\'s vote a customer persona.',
    ).toStrictEqual([]);
  });
});


describe('the public ballot routes', () => {
  /** The two routes a phone reaches with no credentials, as
   *  `deployOptions.methodOptions` keys them: `{resource path}/{METHOD}`. */
  const PUBLIC_BALLOT_METHOD_KEYS = [
    '/voting-sessions/{session_id}/config/GET',
    '/voting-sessions/{session_id}/submit/POST',
  ];

  it('throttles both of them below the stage default', () => {
    // The stage default is 100/200 for `/*/*`. These two answer an anonymous
    // caller a DynamoDB read — and `submit` a conditional write — against a
    // bounded room, so they get their own tighter pair. (The widget's `submit`
    // shares it; the two widget reads deliberately do not — see
    // `the public feedback-form routes` below.)
    expect(methodThrottles(apiTemplate(), PUBLIC_BALLOT_METHOD_KEYS)).toStrictEqual(
      Object.fromEntries(PUBLIC_BALLOT_METHOD_KEYS.map((key) => [key, { rate: 20, burst: 40 }])),
    );
  });

  it('spells those throttle keys the same way the wired routes are spelled', () => {
    // A methodOptions key is a STRING matched against a resource path at deploy
    // time. A typo in it throttles nothing, breaks nothing and reports nothing —
    // the setting is simply never applied — so the two spellings are compared
    // against each other here rather than each being trusted on its own.
    expect(unwiredMethodKeys(apiTemplate(), PUBLIC_BALLOT_METHOD_KEYS)).toStrictEqual([]);
  });

  it('answers CORS preflight on both, which a cross-origin JSON POST requires', () => {
    // `submitBallot` sends Content-Type: application/json to a different host from
    // the SPA, which makes it a non-simple request: the browser sends OPTIONS
    // first and never sends the POST if that fails. Each method-bearing resource
    // adds its own preflight (`addBrowserPreflight`, api-gateway.ts; the RestApi has
    // no default since 5.47.00), so this asserts the two resources carry one —
    // the failure mode is a room whose ballots never leave the phone.
    const preflight = new Set(
      apiMethods(apiTemplate()).filter((m) => m.httpMethod === 'OPTIONS').map((m) => m.path),
    );

    expect([...PUBLIC_BALLOT_METHOD_KEYS].map((key) => key.replace(/\/[A-Z]+$/, ''))
      .filter((path) => !preflight.has(path))).toStrictEqual([]);
  });

  it('serves the ballots Lambda the site origin, not a wildcard', () => {
    // ALLOWED_ORIGIN is per-FUNCTION, and the three facilitator routes share this
    // function with the two public ones, so a '*' for the benefit of the ballot
    // page would also publish a facilitator's session responses to any origin.
    // It needs no wildcard: the ballot page is a route of this SPA, so a phone
    // opening it sends the same Origin every other page does.
    expect(serviceEnvironment(apiTemplate(), 'voc-ballots-api').ALLOWED_ORIGIN)
      .toBe('https://app.example.invalid');
  });
});


/** ALLOWED_ORIGIN for one API Lambda, by its POWERTOOLS_SERVICE_NAME.
 *
 *  Returns `undefined` when the function exists but names no such variable,
 *  which is a distinct failure from "no such function" and the two assertions
 *  below distinguish them. */
function allowedOriginOf(template: Template, serviceName: string): unknown {
  return serviceEnvironment(template, serviceName).ALLOWED_ORIGIN;
}


describe('the public routes answer their own origin, the signed-in routes the site origin (8.00.00)', () => {
  // Both functions serve unauthenticated routes beside signed-in ones. ALLOWED_ORIGIN is per FUNCTION, so it is the
  // site origin on both: a '*' there would publish the signed-in routes' answers to any origin. The forms Lambda's
  // four widget routes answer PUBLIC_ALLOWED_ORIGIN instead (shared/public_route_cors.py), '*', because the widget
  // (lambda/api/static/feedback-widget.js) is embedded on CUSTOMER sites this stack cannot enumerate. The ballot page
  // is a route of THIS SPA, so it needs no public origin at all.
  //
  // `https://app.example.invalid` is this fixture's `frontendDomainName` interpolated by `allowedOrigin`, i.e. the
  // RESOLVED form of a value a real deploy carries as an Fn::Join over the CloudFront domain.
  it('gives the feedback-form Lambda the site origin for its signed-in routes', () => {
    expect(allowedOriginOf(apiTemplate(), 'voc-feedback-form-api')).toBe('https://app.example.invalid');
  });

  it('gives the feedback-form Lambda the wildcard for its public widget routes only', () => {
    expect(serviceEnvironment(apiTemplate(), 'voc-feedback-form-api').PUBLIC_ALLOWED_ORIGIN).toBe('*');
  });

  it('gives the ballots Lambda the site origin and no public origin', () => {
    const env = serviceEnvironment(apiTemplate(), 'voc-ballots-api');
    expect(env.ALLOWED_ORIGIN).toBe('https://app.example.invalid');
    expect(env.PUBLIC_ALLOWED_ORIGIN).toBeUndefined();
  });

  it('moves the forms site origin with environment=dev, never the public one', () => {
    // `-c environment=dev` loosens `allowedOrigin` to '*' for every API Lambda, the forms one now included; the
    // public widget origin is '*' in both contexts.
    const dev = serviceEnvironment(apiTemplateDev(), 'voc-feedback-form-api');
    expect([dev.ALLOWED_ORIGIN, dev.PUBLIC_ALLOWED_ORIGIN]).toStrictEqual(['*', '*']);
  }, SYNTH_TIMEOUT_MS);
});

describe('document generator: prototype pin forms (§6.2)', () => {
  // Each built prototype gets ONE prototype_pin feedback form, written by a
  // conditional put. The generator otherwise only READS aggregates (model picker,
  // company context), so it can create a form and never delete one (feedback forms share that table). Its one
  // update (G185, 8.00.00) closes the Validate card on the version a build left: in the forms partitions, naming
  // only that update's attributes (lambda/shared/prototype_validation.py CLOSE_CARD_ATTRIBUTES), no values returned.
  it('writes aggregates with PutItem, and one UpdateItem held to closing a moved card', () => {
    const actions = allowedActions(apiTemplate(), 'DocumentGeneratorRole', 'dynamodb:', 'Aggregates');

    expect(actions).toContain('dynamodb:PutItem');
    expect(actions.filter((a) => /(Update|Delete|BatchWrite)/.test(a))).toStrictEqual(['dynamodb:UpdateItem']);
    const updates = policyStatementsOf(apiTemplate(), 'DocumentGeneratorRole')
      .filter((s) => s.actions.includes('dynamodb:UpdateItem') && s.resource.includes('Aggregates'));
    expect(updates.map((s) => s.condition)).toStrictEqual([{
      'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': ['FEEDBACK_FORM', `WS#${WORKSPACE_ID_PATTERN}#FEEDBACK_FORM`] },
      'ForAllValues:StringEquals': {
        'dynamodb:Attributes': ['form_type', 'pk', 'sk', 'updated_at', 'updated_by', 'validation_open', 'write_count'],
      },
      StringEqualsIfExists: { 'dynamodb:ReturnValues': ['NONE'] },
    }]);
  });

  it('gives the publicly reachable feedback-form Lambda no projects-table access', () => {
    // Pins are stored in aggregates precisely so the public submit's Lambda needs
    // no new grant; moderating them happens behind the projects API.
    const onProjects = roleStatements(apiTemplate(), 'FeedbackFormLambdaRole')
      .filter((s) => s.resource.includes('Projects'));

    expect(onProjects).toStrictEqual([]);
  });
});

describe('Marketplace image model access (issue #274)', () => {
  // The avatar model is a Marketplace listing: the first InvokeModel in an account
  // subscribes AS THE CALLER, so a role holding only bedrock:InvokeModel is denied
  // in a fresh account. Every role that can reach the model must hold both.
  const MARKETPLACE_ACTIONS = ['aws-marketplace:Subscribe', 'aws-marketplace:ViewSubscriptions'];

  /** Statements of every IAM policy (inline and customer-managed), grouped by the role(s) it is attached to. */
  function statementsByRole(template: Template): Map<string, IamStatement[]> {
    const byRole = new Map<string, IamStatement[]>();
    const inline = Object.values(template.findResources('AWS::IAM::Policy'))
      .map((resource) => IamPolicySchema.parse(resource).Properties);
    for (const policy of [...inline, ...managedPolicies(template)]) {
      for (const role of policy.Roles ?? []) {
        const roleId = RefSchema.parse(role).Ref;
        byRole.set(roleId, [...(byRole.get(roleId) ?? []), ...policy.PolicyDocument.Statement]);
      }
    }
    return byRole;
  }

  const allowStatements = (statements: IamStatement[]) => statements.filter((s) => (s.Effect ?? 'Allow') === 'Allow');
  const invokesImageModel = (statements: IamStatement[], imageArn: string) => allowStatements(statements)
    .some((s) => statementActions(s).includes('bedrock:InvokeModel') && JSON.stringify(s.Resource).includes(imageArn));
  /** A role's logical id without CDK's 8-hex hash suffix. */
  const roleStem = (roleId: string) => roleId.replace(/[0-9A-F]{8}$/, '');

  it('grants ViewSubscriptions + Subscribe to every role that may invoke the image model', () => {
    const imageArn = imageModelArn();
    const invokers = [...statementsByRole(apiTemplate())]
      .filter(([, statements]) => invokesImageModel(statements, imageArn));

    // Count first: a renamed grant must not turn this into a vacuous pass.
    // SettingsLambdaRole since 5.45.00: POST /settings/model/test sends one image request.
    expect(invokers.map(([roleId]) => roleStem(roleId)).sort(byCodeUnit)).toStrictEqual([
      'PersonaGeneratorRole', 'PersonaImporterRole', 'ProjectsLambdaRole', 'SettingsLambdaRole',
    ]);
    for (const [roleId, statements] of invokers) {
      const marketplace = statements
        .filter((s) => (s.Effect ?? 'Allow') === 'Allow')
        .flatMap(statementActions)
        .filter((a) => a.startsWith('aws-marketplace:'));
      expect([...new Set(marketplace)].sort(byCodeUnit), roleId).toStrictEqual(MARKETPLACE_ACTIONS);
    }
  });

  it('grants Marketplace actions to EXACTLY the roles that may invoke the image model (least privilege)', () => {
    // Scrapers and ChatStream invoke text models only, so they must not hold the
    // grant: holders are compared to the image-model invokers, not a superset.
    const imageArn = imageModelArn();
    const byRole = [...statementsByRole(apiTemplate())];
    const stems = (rows: typeof byRole) => rows.map(([roleId]) => roleStem(roleId)).sort(byCodeUnit);
    const holders = byRole.filter(([, statements]) => allowStatements(statements)
      .flatMap(statementActions).some((a) => a.startsWith('aws-marketplace:')));
    const invokers = byRole.filter(([, statements]) => invokesImageModel(statements, imageArn));

    expect(stems(holders)).toStrictEqual(['PersonaGeneratorRole', 'PersonaImporterRole', 'ProjectsLambdaRole', 'SettingsLambdaRole']);
    expect(stems(holders)).toStrictEqual(stems(invokers));
  });

  it('scopes every Subscribe grant to the image model Marketplace product (decision 4)', () => {
    // Subscribe is the only Marketplace action that honours aws-marketplace:ProductId
    // (Bedrock model-access guide); unconditioned it lets a role subscribe the
    // account to ANY Marketplace listing. ViewSubscriptions has no condition key
    // and stays on `*`.
    const ConditionedStatementSchema = z.object({
      Action: z.union([z.string(), z.array(z.string())]),
      Effect: z.string().optional(),
      Condition: z.unknown().optional(),
    });
    const PolicySchema = z.object({
      Properties: z.object({ PolicyDocument: z.object({ Statement: z.array(ConditionedStatementSchema) }) }),
    });
    type ConditionedStatement = z.infer<typeof ConditionedStatementSchema>;
    const actionsOf = (s: ConditionedStatement): string[] => (Array.isArray(s.Action) ? s.Action : [s.Action]);
    const marketplaceStatements = Object.values(apiTemplate().findResources('AWS::IAM::Policy'))
      .flatMap((resource) => PolicySchema.parse(resource).Properties.PolicyDocument.Statement)
      .filter((s) => actionsOf(s).some((a) => a.startsWith('aws-marketplace:')));
    const subscribe = marketplaceStatements
      .filter((s) => actionsOf(s).includes('aws-marketplace:Subscribe'));

    // One per grantMarketplaceSubscription call site — not a vacuous pass.
    expect(subscribe.length).toBeGreaterThanOrEqual(3);
    for (const statement of subscribe) {
      expect(actionsOf(statement)).toStrictEqual(['aws-marketplace:Subscribe']);
      expect(statement.Condition).toStrictEqual({
        'ForAnyValue:StringEquals': { 'aws-marketplace:ProductId': [IMAGE_MODEL_MARKETPLACE_PRODUCT_ID] },
      });
    }
    const viewOnly = marketplaceStatements.filter((s) => s.Condition === undefined);
    for (const statement of viewOnly) {
      expect(actionsOf(statement)).toStrictEqual(['aws-marketplace:ViewSubscriptions']);
    }
  });
});
