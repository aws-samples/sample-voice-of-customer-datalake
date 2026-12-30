/**
 * VocApiStack's engagement API (5.33.00): the `voc-engagement-api` Lambda, its IAM, its routes and
 * their two authorizers, the public unsubscribe route's throttle, the feedback-form Lambda's
 * participant attribution grant, and the runtime config.json flags — with and without
 * `-c emailFrom` (which, since 5.45.00, only decides how the always-present board pool emails).
 */
import { beforeAll, describe, expect, it } from 'vitest';
import { Template } from 'aws-cdk-lib/assertions';
import { z } from 'zod';

import {
  apiMethods, apiTemplate, buildApiStack, methodThrottles, nonOptions, policyStatementsOf, serviceEnvironment,
} from '../test-support/api-stack-template';
import { SLUG_GUARD_READ_CONDITION } from '../test-support/iam-statements';
import { SYNTH_TIMEOUT_MS } from '../test-support/synth-app';
import { byCodeUnit } from '../utils/compare';
import { SWEEP_ROW_ATTRIBUTES } from './api-participants-lambda';

const EMAIL_FROM = 'noreply@voc.example.com';

let cachedEmailStack: ReturnType<typeof buildApiStack> | undefined;
let cachedEmail: Template | undefined;
const emailStack = () => (cachedEmailStack ??= buildApiStack({ emailFrom: EMAIL_FROM }));
const withEmail = () => (cachedEmail ??= Template.fromStack(emailStack()));

// Synthesize both shapes once, up front, under the synth timeout (not inside a 5 s case).
beforeAll(() => {
  apiTemplate();
  withEmail();
}, SYNTH_TIMEOUT_MS * 2);

const SERVICE = 'voc-engagement-api';

/** How a fixture table's ARN reaches this stack: a cross-stack export named after its construct id. */
const exportOf = (tableId: string) => `ExportsOutputFnGetAtt${tableId}`;

const FunctionSchema = z.object({
  Properties: z.object({
    Handler: z.string(), Runtime: z.string(), Architectures: z.array(z.string()),
    MemorySize: z.number(), Timeout: z.number(), FunctionName: z.unknown(),
  }),
});

function engagementFunction(template: Template) {
  const fns = Object.entries(template.findResources('AWS::Lambda::Function'))
    .filter(([id]) => /^EngagementApi[0-9A-F]{8}$/.test(id));
  expect(fns).toHaveLength(1);
  const [id, resource] = fns[0] ?? ['', {}];
  return { id, ...FunctionSchema.parse(resource).Properties };
}

/** Logical id of the one resource of `type` whose id starts with `prefix`. */
function idStartingWith(template: Template, type: string, prefix: string): string {
  const ids = Object.keys(template.findResources(type)).filter((id) => id.startsWith(prefix));
  expect(ids, `${type} ${prefix}`).toHaveLength(1);
  return ids[0] ?? '';
}

describe('voc-engagement-api Lambda', () => {
  it('runs engagement_handler (Python 3.15, ARM64, 1024 MB, 60 s)', () => {
    const fn = engagementFunction(apiTemplate());
    expect([fn.Handler, fn.Runtime, fn.Architectures, fn.MemorySize, fn.Timeout])
      .toStrictEqual(['engagement_handler.lambda_handler', 'python3.15', ['arm64'], 1024, 60]);
  });

  it('carries exactly the contract environment', () => {
    expect(Object.keys(serviceEnvironment(apiTemplate(), SERVICE)).sort(byCodeUnit)).toStrictEqual([
      'AGGREGATES_TABLE', 'ALLOWED_ORIGIN', 'APP_CLIENT_IDS', 'APP_USER_POOL_ID', 'APP_VERSION', 'BOARD_USER_POOL_ID',
      'EMAIL_FROM', 'ENGAGEMENT_FUNCTION', 'FEATURE_REQUESTS_TABLE', 'FRONTEND_URL', 'LOG_LEVEL', 'PARTICIPANTS_TABLE',
      'POWERTOOLS_SERVICE_NAME', 'PROJECTS_TABLE', 'RAW_DATA_BUCKET',
      // The request's workspace and the live platform-admin check of an entry (participants_access.py, 8.00.00).
      'USER_POOL_ID', 'WORKSPACES_TABLE',
      // (8.00.00) G78's HMAC key for an anyone board's poster counters, G82's raw-copy sweep on voc-retention by name,
      // and (review cdk-02) the settings API by name, which starts a participant's boards erasure.
      'DIGEST_KEY_PARAMETER', 'RETENTION_FUNCTION', 'SETTINGS_FUNCTION',
    ].sort(byCodeUnit));
  });

  it('has email off but still names the board pool without -c emailFrom (the pool is always deployed)', () => {
    const env = serviceEnvironment(apiTemplate(), SERVICE);
    expect([env.EMAIL_FROM, env.FRONTEND_URL]).toStrictEqual(['', 'https://app.example.invalid']);
    expect(JSON.stringify(env.BOARD_USER_POOL_ID)).toContain('BoardUserPool');
  });

  it('names its sender and the board pool with -c emailFrom', () => {
    const env = serviceEnvironment(withEmail(), SERVICE);
    expect(env.EMAIL_FROM).toBe(EMAIL_FROM);
    expect(JSON.stringify(env.BOARD_USER_POOL_ID)).toContain('BoardUserPool');
  });

  it('names itself for the send continuation, and never retries an async invoke', () => {
    const template = apiTemplate();
    const fn = engagementFunction(template);
    expect(serviceEnvironment(template, SERVICE).ENGAGEMENT_FUNCTION).toStrictEqual(fn.FunctionName);
    const configs = Object.values(template.findResources('AWS::Lambda::EventInvokeConfig'))
      .map((c) => z.object({ Properties: z.object({ FunctionName: z.object({ Ref: z.string() }), MaximumRetryAttempts: z.number().optional() }) }).parse(c).Properties)
      .filter((c) => c.FunctionName.Ref === fn.id);
    expect(configs.map((c) => c.MaximumRetryAttempts)).toStrictEqual([0]);
  });
});

describe('voc-engagement-api IAM', () => {
  const statements = (template: Template) => policyStatementsOf(template, 'EngagementLambdaRole');
  const onTable = (template: Template, tableId: string) => statements(template)
    .filter((s) => s.resource.includes(exportOf(tableId))).flatMap((s) => s.actions).sort(byCodeUnit);

  it('reads and writes its own two tables (index included), with exactly the reads its code makes (G148)', () => {
    for (const table of ['Participants', 'FeatureRequests']) {
      // (no Scan, no stream read, no DescribeTable: 8.00.00, G148)
      expect([...new Set(onTable(apiTemplate(), table))], table).toStrictEqual([
        'dynamodb:BatchGetItem', 'dynamodb:BatchWriteItem', 'dynamodb:ConditionCheckItem', 'dynamodb:DeleteItem',
        'dynamodb:GetItem', 'dynamodb:PutItem', 'dynamodb:Query', 'dynamodb:UpdateItem',
      ]);
    }
  });

  it('only reads a project\'s META in voc-projects (a link\'s check too, G116), only GetItems the aggregates but a sweep row', () => {
    expect([...new Set(onTable(apiTemplate(), 'Projects'))])
      .toStrictEqual(['dynamodb:ConditionCheckItem', 'dynamodb:GetItem']);
    const aggregates = statements(apiTemplate()).filter((s) => s.resource.includes(exportOf('Aggregates')));
    // (8.00.00, G82) and a board row's raw-copy sweep row, put on the erasure job partitions alone, (review cdk-02) of a
    // sweep row's attributes alone (feature_requests_raw_gone.py SWEEP_ROW_ATTRIBUTES, LOCKSTEP): never an erasure
    // job's row (its field, value hash and legal basis), never updated, never read back.
    expect(aggregates.map((s) => [s.actions, s.resource.includes('/index/')])).toStrictEqual([[['dynamodb:GetItem'], false],
      [['dynamodb:PutItem'], false]]);
    expect(SWEEP_ROW_ATTRIBUTES).toStrictEqual(['pk', 'sk', 'kind', 'entries', 'status', 'queued_at', 'cutoff',
      'workspace_id']);
    expect(aggregates[1]?.condition).toStrictEqual({
      'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': ['JOB#erasure', `WS#ws_${'?'.repeat(26)}#JOB#erasure`] },
      'ForAllValues:StringEquals': { 'dynamodb:Attributes': SWEEP_ROW_ATTRIBUTES },
      StringEqualsIfExists: { 'dynamodb:ReturnValues': ['NONE'] },
    });
  });

  it('(review cdk-02) invokes voc-retention for the raw-copy sweep and the settings API for a participant\'s erasure, by name', () => {
    const invokes = statements(apiTemplate()).filter((s) => s.actions.includes('lambda:InvokeFunction'));
    const named = JSON.stringify(invokes.map((s) => s.resource));
    for (const name of ['voc-engagement-api-', 'voc-retention-', 'voc-settings-api-']) expect(named, name).toContain(name);
  });

  it('only GetItems the workspaces table inline (the slug guard, the freeze rows)', () => {
    expect([...new Set(onTable(apiTemplate(), 'Workspaces'))]).toStrictEqual(['dynamodb:GetItem']);
  });

  it("resolves a participants request's workspace through the stack's one resolution policy (8.00.00)", () => {
    // participants_access.py participants_scope: a platform admin's entry, live-checked and audited (AUDIT#WS#*).
    const template = apiTemplate();
    const role = idStartingWith(template, 'AWS::IAM::Role', 'EngagementLambdaRole');
    const arns = JSON.stringify(z.object({ Properties: z.object({ ManagedPolicyArns: z.array(z.unknown()) }) })
      .parse(template.findResources('AWS::IAM::Role')[role]).Properties.ManagedPolicyArns);
    expect(arns).toContain('WorkspaceResolutionPolicy');
    const cognito = statements(template).flatMap((s) => s.actions).filter((a) => a.startsWith('cognito-idp:'));
    expect([...new Set(cognito)].sort(byCodeUnit)).toStrictEqual(
      ['cognito-idp:AdminGetUser', 'cognito-idp:AdminListGroupsForUser']);
  });

  it('reads a slug guard only projected to its keys, workspace id and deletion (a public board page, 7.514.00)', () => {
    const conditions = statements(apiTemplate()).filter((s) => s.resource.includes(exportOf('Workspaces')))
      .map((s) => JSON.stringify(s.condition));
    const slugReads = conditions.filter((condition) => condition.includes('SLUG#'));
    // The Python projection is held to the same four by core-engagement.test.ts (the trigger's spelled list) and
    // lambda/api/test/test_feature_boards_public_workspace.py (the trigger's list equals ws_repo's).
    expect(slugReads).toStrictEqual([JSON.stringify(SLUG_GUARD_READ_CONDITION)]);
  });

  it('invokes exactly itself, by name', () => {
    const invoke = statements(apiTemplate()).filter((s) => s.actions.includes('lambda:InvokeFunction'));
    expect(invoke).toHaveLength(1);
    expect(invoke[0]?.resource).toMatch(/function:voc-engagement-api-/);
  });

  it('invokes Claude through the stack\'s shared managed policies (the request enrichment), never inline', () => {
    const inline = statements(apiTemplate()).flatMap((s) => s.actions).filter((a) => a.startsWith('bedrock:'));
    expect(inline).toStrictEqual([]);
    const role = idStartingWith(apiTemplate(), 'AWS::IAM::Role', 'EngagementLambdaRole');
    const managed = Object.entries(apiTemplate().findResources('AWS::IAM::ManagedPolicy'))
      .filter(([, policy]) => JSON.stringify(policy).includes(`"Ref":"${role}"`)).map(([id]) => id);
    expect(managed.length).toBeGreaterThan(0);
    expect(managed.every((id) => id.includes('ClaudeInvokePolicy'))).toBe(true);
  });

  it('cannot send email without -c emailFrom', () => {
    expect(statements(apiTemplate()).flatMap((s) => s.actions).filter((a) => a.startsWith('ses:'))).toStrictEqual([]);
  });

  it('sends only from the configured address, on its SES identities, with -c emailFrom', () => {
    const ses = statements(withEmail()).filter((s) => s.actions.some((a) => a.startsWith('ses:')));
    expect(ses.map((s) => s.actions)).toStrictEqual([['ses:SendEmail']]);
    const identities = z.array(z.unknown()).parse(JSON.parse(ses[0]?.resource ?? '[]')).map((arn) => JSON.stringify(arn));
    expect(identities).toHaveLength(2);
    expect(identities.map((arn) => /:ses:us-east-1:111111111111:identity\/([^"]+)"/.exec(arn)?.[1]))
      .toStrictEqual(['voc.example.com', EMAIL_FROM]);
    expect(ses[0]?.condition).toStrictEqual({ StringEquals: { 'ses:FromAddress': EMAIL_FROM } });
  });
});

describe('engagement routes', () => {
  const AuthorizerSchema = z.object({ AuthorizerId: z.object({ Ref: z.string() }).optional() });
  /** route -> authorizer logical id ('' = none). apiMethods() walks the same findResources() map in
   *  the same (insertion) order, so index i is the same method in both lists. */
  const authorizers = (template: Template): Map<string, string> => {
    const routes = apiMethods(template);
    const raw = Object.values(template.findResources('AWS::ApiGateway::Method'))
      .map((m) => AuthorizerSchema.parse(z.object({ Properties: z.unknown() }).parse(m).Properties).AuthorizerId?.Ref ?? '');
    return new Map(routes.map((route, i) => [route.route, raw[i] ?? '']));
  };
  const appAuthorizer = (t: Template) => idStartingWith(t, 'AWS::ApiGateway::Authorizer', 'VocCognitoAuthorizer');

  const BOARD_ROUTES = ['ANY /feature-requests/{proxy+}', 'GET /feature-requests', 'POST /feature-requests'];

  it('serves /participants through a Cognito proxy only (nothing on the bare collection)', () => {
    const routes = nonOptions(apiTemplate()).map((m) => m.route).filter((r) => r.includes('/participants'));
    expect(routes).toStrictEqual(['ANY /participants/{proxy+}']);
    expect(authorizers(apiTemplate()).get('ANY /participants/{proxy+}')).toBe(appAuthorizer(apiTemplate()));
  });

  it('serves the board routes and the public unsubscribe from voc-engagement-api', () => {
    const fn = engagementFunction(apiTemplate()).id;
    const served = nonOptions(apiTemplate()).filter((m) => m.integrationFunctionId === fn).map((m) => m.route).sort(byCodeUnit);
    expect(served).toStrictEqual(['ANY /participants/{proxy+}', ...BOARD_ROUTES, 'POST /unsubscribe'].sort(byCodeUnit));
  });

  /** The board-authorizer routes: the board (engagement Lambda) and the review links (projects Lambda). */
  const BOARD_AUTHORIZER_ROUTES = [...BOARD_ROUTES, 'ANY /review/{proxy+}'].sort(byCodeUnit);

  it.each([
    ['without -c emailFrom (the default)', apiTemplate],
    ['with -c emailFrom', withEmail],
  ])('%s, puts the board and review routes on the two-pool board authorizer, every other route on the app one', (_shape, template) => {
    const t = template();
    const board = idStartingWith(t, 'AWS::ApiGateway::Authorizer', 'VocBoardAuthorizer');
    const app = appAuthorizer(t);
    const byRoute = authorizers(t);
    const isOptions = (route: string) => route.startsWith('OPTIONS ');
    const boardRoutes = [...byRoute].filter(([, id]) => id === board).map(([route]) => route).sort(byCodeUnit);
    const others = [...byRoute].filter(([route, id]) => !isOptions(route) && id !== '' && id !== board && id !== app);
    expect(boardRoutes).toStrictEqual(BOARD_AUTHORIZER_ROUTES);
    // /mcp/global's own token authorizer is the one other authorizer (CUSTOM_AUTHORIZER_ROUTE_PREFIXES).
    expect(others.filter(([route]) => !route.includes('/mcp')).map(([route]) => route)).toStrictEqual([]);
    const ProvidersSchema = z.object({ Properties: z.object({ ProviderARNs: z.array(z.unknown()) }) });
    const providers = ProvidersSchema.parse(t.findResources('AWS::ApiGateway::Authorizer')[board]).Properties.ProviderARNs;
    expect(JSON.stringify(providers)).toMatch(/GetAttUserPool[0-9A-F]{8}Arn.*GetAttBoardUserPool[0-9A-F]{8}Arn/);
  });

  it('serves the review routes from the projects Lambda, never the engagement one', () => {
    const review = nonOptions(apiTemplate()).filter((m) => m.route.includes('/review'));
    expect(review.map((m) => m.route)).toStrictEqual(['ANY /review/{proxy+}']);
    expect(review[0]?.integrationFunctionId).toMatch(/^ProjectsApi/);
  });

  it('throttles every review-link method at 10 rps / 20', () => {
    // Per HTTP method: API Gateway refuses a `*` method key for one path (the 5.45.00 deploy failed on it).
    const keys = ['/review/{proxy+}/GET', '/review/{proxy+}/POST']
    expect(methodThrottles(apiTemplate(), keys)).toStrictEqual(Object.fromEntries(keys.map((key) => [key, { rate: 10, burst: 20 }])));
  });

  it('throttles the public unsubscribe at 5 rps / 10', () => {
    expect(methodThrottles(apiTemplate(), ['/unsubscribe/POST'])).toStrictEqual({ '/unsubscribe/POST': { rate: 5, burst: 10 } });
  });
});

describe('feedback-form Lambda participant attribution', () => {
  it('knows the participants table', () => {
    expect(JSON.stringify(serviceEnvironment(apiTemplate(), 'voc-feedback-form-api').PARTICIPANTS_TABLE)).toContain('Participants');
  });

  it('may only GetItem / UpdateItem the participants table itself', () => {
    const onParticipants = policyStatementsOf(apiTemplate(), 'FeedbackFormLambdaRole')
      .filter((s) => s.resource.includes(exportOf('Participants')));
    expect(onParticipants.map((s) => [s.actions, s.resource.includes('/index/')]))
      .toStrictEqual([[['dynamodb:GetItem', 'dynamodb:UpdateItem'], false]]);
  });
});

describe('runtime config.json', () => {
  const BoardSchema = z.object({ userPoolId: z.unknown(), clientId: z.unknown(), signIn: z.string(), selfSignUp: z.boolean() });
  const ConfigSchema = z.object({ features: z.record(z.string(), z.unknown()), board: BoardSchema });

  it('has features.email false and the board pool with the code sign-in without -c emailFrom', () => {
    const config = buildApiStack();
    const resolved = ConfigSchema.parse(config.resolve(config.runtimeConfig));
    expect([resolved.features.email, resolved.board.signIn, resolved.board.selfSignUp]).toStrictEqual([false, 'code', false]);
    expect(JSON.stringify(resolved.board)).toMatch(/BoardUserPool.*BoardUserPoolBoardClient/);
  });

  it('has features.email true and the board pool with the EMAIL_OTP sign-in with -c emailFrom', () => {
    const stack = emailStack();
    const resolved = ConfigSchema.parse(stack.resolve(stack.runtimeConfig));
    expect([resolved.features.email, resolved.board.signIn]).toStrictEqual([true, 'email_otp']);
    expect(JSON.stringify(resolved.board)).toMatch(/BoardUserPool.*BoardUserPoolBoardClient/);
  });

  it('tells the SPA the board pool takes self sign-ups only with -c boardSelfSignUp=true, as the pool itself does', () => {
    const stack = buildApiStack({ boardSelfSignUp: true });
    expect(ConfigSchema.parse(stack.resolve(stack.runtimeConfig)).board.selfSignUp).toBe(true);
  });
}, SYNTH_TIMEOUT_MS);
