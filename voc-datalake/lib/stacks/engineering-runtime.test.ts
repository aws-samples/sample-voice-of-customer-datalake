import { Match, type Template } from 'aws-cdk-lib/assertions';
import { describe, expect, it } from 'vitest';
import { z } from 'zod';

import { ENGINEERING_OFF, policiesWithStatement } from '../test-support/engineering-template';
import {
  ACCOUNT, EnvSchema, count, engineeringOnStack, functionEnv, policyText, runtimeStack, supervisorEnv,
} from '../test-support/engineering-runtime-fixture';
import { ENGINEERING_WORKSPACE_READER_SERVICES } from './dlq-alarms';
import { synthProcessingTemplate } from '../test-support/processing-stack-fixture';
import { SYNTH_TIMEOUT_MS } from '../test-support/synth-app';
import { byCodeUnit } from '../utils/compare';
import { benchmarkCaseIds } from './engineering-benchmark-cases';
import { PACK_DRAFT_ATTRIBUTES, PACK_DRAFT_UPDATES, TENETS_DRAFT_ATTRIBUTES } from './engineering-runtime-grants';
import { ONE_WORKSPACE } from '../test-support/iam-conditions';

/** The repositories' partitions in every scope a grant names (8.00.00: `default` and one workspace id's exact shape;
 *  never the agent memory's `WS#<ws>#AMEM#REPO#…`, core-buckets.test.ts). */
const REPO_PARTITIONS = ['WS#default#REPO#*', `WS#${ONE_WORKSPACE}#REPO#*`];

const StatementsSchema = z.array(z.looseObject({
  Sid: z.string().optional(),
  Resource: z.unknown().optional(),
  Condition: z.looseObject({ StringLike: z.looseObject({ 's3:prefix': z.array(z.string()).optional() }).optional() })
    .optional(),
}));

/** The engineering agents' roles (their logical ids). */
function agentRoles(template: Template): string[] {
  return Object.keys(template.findResources('AWS::IAM::Role'))
    .filter((id) => /^EngineeringRuntimeEngineeringAgent\w+Role/.test(id) || /EngineeringAgent\w+Role/.test(id));
}

/** The start function's role holds every one of `statements` in one of its policies. */
function expectStartRoleHolds(template: Template, statements: unknown[]): void {
  template.hasResourceProperties('AWS::IAM::Policy', {
    Roles: Match.arrayWith([{ Ref: Match.stringLikeRegexp('EngineeringStartRole') }]),
    PolicyDocument: { Statement: Match.arrayWith(statements) },
  });
}

/** How many of the fixer agent role's policies hold every one of `statements`. */
function fixerPoliciesWith(template: Template, statements: unknown[]): number {
  return count(template, 'AWS::IAM::Policy', {
    Roles: [{ Ref: Match.stringLikeRegexp('EngineeringAgentFixerRole') }],
    PolicyDocument: Match.objectLike({ Statement: Match.arrayWith(statements) }),
  });
}

describe('the engineering runtime is on by default, off with engineeringAgents=false', () => {
  it.each([{ context: {}, present: true }, { context: ENGINEERING_OFF, present: false }])(
    'is in the processing stack ($present) synthesized with $context', ({ context, present }) => {
      const resources = JSON.stringify(synthProcessingTemplate({ context }).toJSON());
      expect([resources.includes('voc-engineering-runtime'), resources.includes('voc-engineering-supervisor')])
        .toStrictEqual([present, present]);
    }, SYNTH_TIMEOUT_MS);

  it('refuses a mistyped flag rather than deploying the opposite',
    () => expect(() => runtimeStack({ engineeringAgents: 'ture' })).toThrow(/engineeringAgents/));

  it.each([[{ engineeringAgents: 'false' }], [{ engineeringAgents: false }]])(
    'adds nothing with engineeringAgents=false (%j)', (context) => {
      const { template, added } = runtimeStack(context);
      expect(added).toBe(false);
      template.resourceCountIs('AWS::Lambda::Function', 0);
    });
});

describe('with -c engineeringAgents=true', { timeout: SYNTH_TIMEOUT_MS }, () => {
  const on = engineeringOnStack();

  it('ticks the supervisor every minute from an EventBridge rule created disabled, failures to the bus\'s DLQ', () => {
    const [dlq] = Object.keys(on.template.findResources('AWS::SQS::Queue'));
    expect(count(on.template, 'AWS::Events::Rule', {
      Name: 'voc-engineering-supervisor',
      ScheduleExpression: 'rate(1 minute)',
      State: 'DISABLED',
      Targets: [Match.objectLike({
        Input: '{"action":"tick"}',
        RetryPolicy: { MaximumRetryAttempts: 0 },
        DeadLetterConfig: { Arn: { 'Fn::GetAtt': [dlq, 'Arn'] } },
      })],
    })).toBe(1);
    expect(count(on.template, 'AWS::Lambda::Function', {
      FunctionName: 'voc-engineering-runtime', Handler: 'engineering/runtime/handler.lambda_handler',
    })).toBe(1);
  });

  it('makes no queue of its own: every queue is on the stack\'s key (the bus\'s DLQ, given to it)', () => {
    // Only the test's stand-in for voc-engineering-dlq, on the customer-managed key.
    expect(count(on.template, 'AWS::SQS::Queue')).toBe(1);
    expect(count(on.template, 'AWS::SQS::Queue', { KmsMasterKeyId: Match.objectLike({ 'Fn::GetAtt': Match.anyValue() }) }))
      .toBe(1);
    expect(() => runtimeStack({ engineeringAgents: 'true' }, false)).toThrow(/engineering bus/);
  });

  it('runs voc-engineering-delivery on the supervisor\'s code with a role of its own, retried twice, failures to the DLQ', () => {
    const [dlq] = Object.keys(on.template.findResources('AWS::SQS::Queue'));
    const functions = on.template.findResources('AWS::Lambda::Function', {
      Properties: { FunctionName: Match.stringLikeRegexp('^voc-engineering-(runtime|delivery)$') },
    });
    const roles = new Set(Object.values(functions).map((fn) => JSON.stringify(fn.Properties?.Role)));
    expect([Object.keys(functions).length, roles.size]).toStrictEqual([2, 2]);
    on.template.hasResourceProperties('AWS::Lambda::Function', {
      FunctionName: 'voc-engineering-delivery',
      Role: { 'Fn::GetAtt': [Match.stringLikeRegexp('EngineeringDeliveryRole'), 'Arn'] },
    });
    expect(count(on.template, 'AWS::Lambda::Function', {
      FunctionName: 'voc-engineering-delivery', Handler: 'engineering/runtime/handler.delivery_handler',
    })).toBe(1);
    expect(count(on.template, 'AWS::Lambda::EventInvokeConfig', {
      MaximumRetryAttempts: 2,
      DestinationConfig: { OnFailure: { Destination: { 'Fn::GetAtt': [dlq, 'Arn'] } } },
    })).toBe(1);
  });

  /** voc-engineering-start's function resource. */
  const startFunction = () => Object.values(on.template.findResources('AWS::Lambda::Function', {
    Properties: { FunctionName: 'voc-engineering-start' },
  }))[0];

  it('runs voc-engineering-start on the runtime\'s code with a role of its own, entered where only start_run runs', () => {
    const start = startFunction();
    // (the Agents API's grant names this function alone: api-engineering-reads.test.ts)
    expect([start?.Properties?.Handler, JSON.stringify(start?.Properties?.Role)]).toStrictEqual([
      'engineering/runtime/handler.start_handler', expect.stringMatching(/EngineeringStartRole/)]);
    // What a start reads (the hard cap's table, the rule it switches on, the images, the launcher's roles); no
    // benchmark cases: it runs no retrospective.
    const env = Object.keys(EnvSchema.parse(start?.Properties?.Environment).Variables);
    expect(['ENGINEERING_SETTINGS_TABLE', 'SUPERVISOR_RULE_NAME', 'ENGINEERING_AGENT_RUNTIMES', 'ENGINEERING_AGENT_ROLES',
      'ENGINEERING_RUNTIME_FUNCTION', 'ENGINEERING_BENCHMARK_CASES'].map((name) => env.includes(name)))
      .toStrictEqual([true, true, true, true, true, false]);
    expect(count(on.template, 'AWS::Lambda::EventInvokeConfig', {
      FunctionName: { Ref: Match.stringLikeRegexp('EngineeringStart') }, MaximumRetryAttempts: 0,
    })).toBe(1);
  });

  it('writes the run within the API\'s wait and hands the coordinator\'s launch on to the runtime, which it may invoke', () => {
    const start = startFunction();
    // (30 s: the API waits 25 s, under API Gateway's 29; the launch runs in the runtime's 5 minutes)
    expect([start?.Properties?.Timeout, JSON.stringify(EnvSchema.parse(start?.Properties?.Environment).Variables
      .ENGINEERING_RUNTIME_FUNCTION)]).toStrictEqual([30, expect.stringMatching(/EngineeringSupervisor/)]);
    expect(policyText(on.template, 'EngineeringStartRole')).toMatch(/lambda:InvokeFunction[^\]]*function:/);
  });

  it('gives the start function only what a start needs: no session, no agent role, no bus, no delete, no rule off', () => {
    const start = policyText(on.template, 'EngineeringStartRole');
    expect(start).not.toMatch(/bedrock-agentcore|sts:|events:(PutEvents|DisableRule)|DeleteItem|s3:|sqs:|bedrock:/);
    const actions = new Set(start.match(/"(dynamodb|events|lambda|kms):[A-Za-z]+"/g)
      ?.filter((name) => !/LeadingKeys|ViaService|FunctionUrlAuthType|InvokedViaFunctionUrl|Attributes|Select/.test(name)));
    expect([...actions].sort((a, b) => a.localeCompare(b, 'en'))).toStrictEqual([
      '"dynamodb:GetItem"', '"dynamodb:PutItem"', '"dynamodb:Query"', '"dynamodb:UpdateItem"', '"events:EnableRule"',
      '"kms:Decrypt"', '"kms:GenerateDataKey"', '"lambda:InvokeFunction"', '"lambda:InvokeFunctionUrl"']);
    // A Stop's reads (7.50.03): Query of the run's own partition only, never the registry of the runs.
    expectStartRoleHolds(on.template, [Match.objectLike({
      Sid: 'StopRunReads', Action: 'dynamodb:Query',
      Condition: { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': ['WS#*#RUN#*'] } } })]);
    // Its writes stay in the runs' partitions, the registry and the runs list (7.51.00); its other reads are a flow's
    // month and the hard cap.
    // (8.00.00: the runs list's months under `default` and one workspace id's exact shape)
    expect(start).toContain(`"WS#*#RUN#*","WS#*#RUNS","WS#default#RUNLIST#20??-??","WS#${ONE_WORKSPACE}#RUNLIST#20??-??"`);
    // The agent roles trust only the two launchers, never the start function.
    expect(policyText(on.template, 'EngineeringAgentFixerRole')).not.toMatch(/EngineeringStartRole/);
  });

  it('hands a person\'s signal on with the grants a start had (7.51.02): its statements exactly, one invoke of the runtime', () => {
    // signal_run reads the run's META, the agent's row and its task (GetItem), puts its RUNLOG# row in the run's
    // partition (StartRunRows) and invokes the runtime's signal (HandTheLaunchOn): nothing was added for it.
    const statements = z.array(z.looseObject({ Sid: z.string().optional(), Action: z.unknown(), Resource: z.unknown() }))
      .parse(Object.values(on.template.findResources('AWS::IAM::Policy', {
        Properties: { Roles: Match.arrayWith([{ Ref: Match.stringLikeRegexp('EngineeringStartRole') }]) },
      })).flatMap((policy) => policy.Properties?.PolicyDocument?.Statement ?? []));
    expect(statements.map((statement) => statement.Sid ?? [statement.Action].flat().join()).sort((a, b) => a.localeCompare(b, 'en')))
      // (W7d: the writers' fence's read of a workspace's META status, no Sid: grantWorkspaceStatusRead)
      .toStrictEqual(['dynamodb:GetItem', 'HandTheLaunchOn', 'KiroListingReads', 'kms:Decrypt,kms:GenerateDataKey', 'RestartReadsTheParent',
        'RunScopeRows', 'StartBrokerHead', 'StartBrokerHeadThroughUrl', 'StartBudgetHold', 'StartFlowMonthTotal', 'StartHardCapSetting',
        'StartReadsTheModelCheck', 'StartRunRows', 'StopRunReads', 'SwitchTheSupervisorOn']);
    // (7.616.00) the Kiro listing's rows, read only, at a start where a judgement seat on Kiro takes Fable
    expect(statements.find((statement) => statement.Sid === 'KiroListingReads')).toMatchObject({
      Action: 'dynamodb:GetItem', Condition: { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': ['KIRO_LISTING#*'] } },
    });
    // (8.00.00) a hard-capped start's hold on its flow's month: updates of the spend partitions only
    expect(statements.find((statement) => statement.Sid === 'StartBudgetHold')).toMatchObject({
      Action: 'dynamodb:UpdateItem', Condition: { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': [
        'WS#default#SPEND#20??-??', `WS#${ONE_WORKSPACE}#SPEND#20??-??`] } },
    });
    const invokes = statements.filter((statement) => JSON.stringify(statement.Action) === '"lambda:InvokeFunction"');
    // (the runtime by its function's name, the broker through its function URL alone)
    expect(invokes.map((statement) => JSON.stringify(statement.Resource))).toStrictEqual([
      expect.stringMatching(/:function:",\{"Ref":"EngineeringRuntimeEngineeringSupervisor[0-9A-F]+"\}\]\]\}$/),
      expect.stringMatching(/function:voc-engineering-broker"$/)]);
  });

  it('lets a start resolve its commit through the broker\'s function URL alone, IAM-authenticated (7.47.00)', () => {
    const broker = `${ACCOUNT}:function:voc-engineering-broker`;
    expectStartRoleHolds(on.template, [
      Match.objectLike({ Sid: 'StartBrokerHead', Action: 'lambda:InvokeFunctionUrl', Resource: broker,
        Condition: { StringEquals: { 'lambda:FunctionUrlAuthType': 'AWS_IAM' } } }),
      Match.objectLike({ Sid: 'StartBrokerHeadThroughUrl', Action: 'lambda:InvokeFunction', Resource: broker,
        Condition: { Bool: { 'lambda:InvokedViaFunctionUrl': 'true' } } }),
    ]);
    // The broker is asked to admit this role, by the start function's name, for its `head` alone.
    expect(on.admitted.filter((entry) => entry.start === true)).toStrictEqual([
      { role: { Ref: expect.stringMatching(/^EngineeringRuntimeEngineeringStartRole/) }, functionName: 'voc-engineering-start', start: true },
    ]);
    expect(Object.keys(EnvSchema.parse(startFunction()?.Properties?.Environment).Variables))
      .toContain('ENGINEERING_BROKER_URL');
  });

  it('configures no agent runtime by default, so every launch is refused until an image is named', () => {
    expect(supervisorEnv(on.template).ENGINEERING_AGENT_RUNTIMES).toBe('{}');
    expect(count(on.template, 'AWS::BedrockAgentCore::Runtime')).toBe(0);
  });

  it('prices model tokens at the runtime\'s defaults unless -c engineeringModelPrices names a model\'s own (7.50.00)', () => {
    // {} keeps runtime/caps.py DEFAULT_TOKEN_PRICES; the delivery prices a continuation's writes the same way.
    expect(supervisorEnv(on.template).ENGINEERING_MODEL_PRICES).toBe('{}');
    expect(functionEnv(on.template, 'voc-engineering-delivery').ENGINEERING_MODEL_PRICES).toBe('{}');
    const prices = { 'global.anthropic.claude-sonnet-5-5': { input: '3', output: '15', cacheRead: '0.3' } };
    const priced = runtimeStack({ engineeringAgents: 'true', engineeringModelPrices: JSON.stringify(prices) }).template;
    expect(JSON.parse(String(supervisorEnv(priced).ENGINEERING_MODEL_PRICES))).toStrictEqual(prices);
  }, SYNTH_TIMEOUT_MS);

  it.each([
    ['not JSON', '{sonnet:'],
    ['a list', '[]'],
    ['a model without its output price', { 'global.anthropic.claude-sonnet-5-5': { input: '3' } }],
    ['an unknown part', { m: { input: '1', output: '1', batch: '1' } }],
    ['a price a few orders of magnitude off', { m: { input: '1', output: '10000' } }],
    ['a price that is not a decimal', { m: { input: '1e-3', output: '1' } }],
    ['a model id with a space', { 'my model': { input: '1', output: '1' } }],
  ])('refuses -c engineeringModelPrices with %s at synth', (_case, value) => {
    const context = typeof value === 'string' ? value : JSON.stringify(value);
    expect(() => runtimeStack({ engineeringAgents: 'true', engineeringModelPrices: context }))
      .toThrow(/engineeringModelPrices/);
  });

  it('prices a Kiro credit at $0.04 unless -c engineeringKiroCreditPrice names its own (7.58.00)', () => {
    // runtime/caps.py DEFAULT_KIRO_CREDIT_PRICE; the delivery prices a continuation's writes the same way.
    expect(supervisorEnv(on.template).ENGINEERING_KIRO_CREDIT_PRICE).toBe('0.04');
    expect(functionEnv(on.template, 'voc-engineering-delivery').ENGINEERING_KIRO_CREDIT_PRICE).toBe('0.04');
    const priced = runtimeStack({ engineeringAgents: 'true', engineeringKiroCreditPrice: ' 0.05 ' }).template;
    expect(supervisorEnv(priced).ENGINEERING_KIRO_CREDIT_PRICE).toBe('0.05');
    expect(supervisorEnv(runtimeStack({ engineeringAgents: 'true', engineeringKiroCreditPrice: '0' }).template)
      .ENGINEERING_KIRO_CREDIT_PRICE).toBe('0');
  }, SYNTH_TIMEOUT_MS);

  it.each([
    ['not a number', 'cheap'],
    ['a negative price', '-0.04'],
    ['a price a few orders of magnitude off', '40'],
    ['an exponent', '4e-2'],
    ['more than 12 digits after the point', '0.0000000000001'],
  ])('refuses -c engineeringKiroCreditPrice with %s at synth', (_case, value) => {
    expect(() => runtimeStack({ engineeringAgents: 'true', engineeringKiroCreditPrice: value }))
      .toThrow(/engineeringKiroCreditPrice is a price in USD per Kiro credit, 0 to 10/);
  });

  it('adds no alarm unless asked (an alarm is a fixed cost)', () => {
    expect(count(on.template, 'AWS::CloudWatch::Alarm')).toBe(0);
    const withAlarm = runtimeStack({ engineeringAgents: 'true', engineeringSupervisorAlarm: 'true' }).template;
    // The supervisor's errors; its undelivered ticks are the engineering DLQ's, which alerting already watches.
    expect(count(withAlarm, 'AWS::CloudWatch::Alarm')).toBe(1);
  });

  it('has one fixed role per agent role, trusted only by the two launchers (the supervisor, the delivery)', () => {
    const roles = on.template.findResources('AWS::IAM::Role', { Properties: { RoleName: Match.stringLikeRegexp('^voc-eng-') } });
    // The broker's and the board's 14 roles (connectors/identity.py AGENT_ROLES), named as their pattern reads them.
    expect(Object.keys(roles)).toHaveLength(14);
    on.template.hasResourceProperties('AWS::IAM::Role', { RoleName: 'voc-eng-gate-runner' });
    const launcher = (roleId: string) => Match.objectLike({
      Action: ['sts:AssumeRole', 'sts:TagSession'],
      Principal: { AWS: { 'Fn::GetAtt': [Match.stringLikeRegexp(roleId), 'Arn'] } },
    });
    on.template.hasResourceProperties('AWS::IAM::Role', {
      RoleName: 'voc-eng-fixer',
      AssumeRolePolicyDocument: Match.objectLike({
        Statement: [launcher('EngineeringSupervisorRole'), launcher('EngineeringDeliveryRole')],
      }),
    });
  });

  it('lets each launcher assume an agent role only with all four session tags', () => {
    const tagged = Match.objectLike({
      Action: ['sts:AssumeRole', 'sts:TagSession'],
      Condition: { Null: {
        'aws:RequestTag/ws': 'false', 'aws:RequestTag/run': 'false', 'aws:RequestTag/agent': 'false',
        'aws:RequestTag/connection': 'false',
      } },
    });
    // Every one of the 14 agent roles, both of its trust statements.
    expect(count(on.template, 'AWS::IAM::Role', {
      AssumeRolePolicyDocument: Match.objectLike({ Statement: [tagged, tagged] }),
    })).toBe(14);
  });

  it('reads and lists the same keys: its cache in the raw bucket, its run in the workspace bucket', () => {
    const agent = on.template.findResources('AWS::IAM::Policy', {
      Properties: { Roles: [{ Ref: Match.stringLikeRegexp('EngineeringAgentFixerRole') }] },
    });
    const statements = Object.values(agent).flatMap((policy) => StatementsSchema.parse(policy.Properties?.PolicyDocument?.Statement));
    const prefixes = (sid: string) => statements.find((statement) => statement.Sid === sid)?.Condition?.StringLike?.['s3:prefix'];
    const read = JSON.stringify(statements.find((statement) => statement.Sid === 'ReadCacheAndRun')?.Resource);
    const listed = [...prefixes('ListCache') ?? [], ...prefixes('ListRun') ?? []];
    expect(listed).toStrictEqual(['engineering/cache/${aws:PrincipalTag/connection}/*',
      'ws/${aws:PrincipalTag/ws}/runs/${aws:PrincipalTag/run}/*']);
    for (const keys of listed) expect(read).toContain(`/${keys}`);
    // Each in its own bucket: the cache in the raw one, the run (read, list, its own writes) in the workspace one.
    const resourceOf = (sid: string) => JSON.stringify(statements.find((statement) => statement.Sid === sid)?.Resource);
    expect([resourceOf('ListCache'), resourceOf('ListRun'), resourceOf('WriteOwnKeys')].map((text) => /Workspace/.test(text)))
      .toStrictEqual([false, true, true]);
    expect(read).toMatch(/Raw.*engineering\/cache|engineering\/cache.*Raw/);
    expect(read).toMatch(/Workspace.*ws\/|ws\/.*Workspace/);
  });

  it('scopes an agent role to its session: its cache and run, its own keys, and no queue', () => {
    const agent = policyText(on.template, 'EngineeringAgentFixerRole');
    expect(agent).toContain('ws/${aws:PrincipalTag/ws}/runs/${aws:PrincipalTag/run}/${aws:PrincipalTag/agent}/*');
    expect(agent).not.toContain('engineering/runs/');
    expect(agent).toContain('engineering/cache/${aws:PrincipalTag/connection}/*');
    // No queue: an agent's run's messages are pushed to it (the delivery function) and read through the board.
    expect(agent).not.toMatch(/s3:DeleteObject|s3:\*|dynamodb:|iam:|lambda:\*|sqs:/);
  });

  it('lets an agent role call the board\'s and the broker\'s function URLs, and invoke them only through one', () => {
    const board = `${ACCOUNT}:function:voc-engineering-board`;
    const broker = `${ACCOUNT}:function:voc-engineering-broker`;
    const iamOnly = { StringEquals: { 'lambda:FunctionUrlAuthType': 'AWS_IAM' } };
    expect(fixerPoliciesWith(on.template, [
          Match.objectLike({ Sid: 'BoardUrl', Action: 'lambda:InvokeFunctionUrl', Resource: board, Condition: iamOnly }),
          Match.objectLike({ Sid: 'BrokerUrl', Action: 'lambda:InvokeFunctionUrl', Resource: broker, Condition: iamOnly }),
          Match.objectLike({
            Sid: 'BoardAndBrokerThroughUrls', Action: 'lambda:InvokeFunction', Resource: [board, broker],
            Condition: { Bool: { 'lambda:InvokedViaFunctionUrl': 'true' } },
          }),
    ])).toBe(1);
  });

  it('gives every agent role the broker\'s function URL alone, IAM-authenticated, and no other URL call', () => {
    const broker = `${ACCOUNT}:function:voc-engineering-broker`;
    const agentPolicies = on.template.findResources('AWS::IAM::Policy', {
      Properties: { Roles: [{ Ref: Match.stringLikeRegexp('^EngineeringRuntimeEngineeringAgent') }] },
    });
    const UrlStatements = z.array(z.looseObject({
      Sid: z.string().optional(), Action: z.union([z.string(), z.array(z.string())]), Resource: z.unknown(),
      Condition: z.unknown().optional(),
    }));
    const urlCalls = Object.values(agentPolicies)
      .map((policy) => UrlStatements.parse(policy.Properties?.PolicyDocument?.Statement)
        .filter((statement) => [statement.Action].flat().includes('lambda:InvokeFunctionUrl')));
    expect(urlCalls).toHaveLength(14);
    for (const statements of urlCalls) {
      // Exactly the board's and the broker's, one function each, never a wildcard or another function.
      expect(statements.map((statement) => [statement.Sid, statement.Resource])).toStrictEqual([
        ['BoardUrl', `${ACCOUNT}:function:voc-engineering-board`], ['BrokerUrl', broker]]);
      expect(statements.map((statement) => statement.Condition)).toStrictEqual([
        { StringEquals: { 'lambda:FunctionUrlAuthType': 'AWS_IAM' } },
        { StringEquals: { 'lambda:FunctionUrlAuthType': 'AWS_IAM' } }]);
    }
  });

  it('hands the broker\'s function URL to the agents through the supervisor and the delivery', () => {
    for (const name of ['voc-engineering-runtime', 'voc-engineering-delivery', 'voc-engineering-start']) {
      expect(functionEnv(on.template, name).ENGINEERING_BROKER_URL).toBe('https://def456.lambda-url.us-east-1.on.aws/');
    }
  });

  it('lets the runtime\'s two roles speak on the bus only as the supervisor', () => {
    const { pins } = runtimeStack({ engineeringAgents: 'true' });
    expect([pins.get('Supervisor'), pins.get('Delivery')]).toStrictEqual(['voc.engineering/supervisor',
      'voc.engineering/supervisor']);
    for (const role of ['EngineeringSupervisorRole', 'EngineeringDeliveryRole']) {
      on.template.hasResourceProperties('AWS::IAM::Policy', {
        Roles: [{ Ref: Match.stringLikeRegexp(role) }],
        PolicyDocument: Match.objectLike({ Statement: Match.arrayWith([Match.objectLike({
          Sid: 'SpeakAsTheSupervisor', Action: 'events:PutEvents',
          Condition: { StringEquals: { 'events:source': 'voc.engineering/supervisor' } },
        })]) }),
      });
    }
  });

  it('pins every agent role with a voice, and the runtime\'s two roles, to its own source on the bus as well', () => {
    const { pins } = runtimeStack({ engineeringAgents: 'true' });
    // 7.608.00: every agent role but the coordinator and the coach shares one pin, its role segment the role's own
    // tag (engineering-runtime.ts `busSource`; the bus holds each role in it: engineering-bus.test.ts).
    expect([...pins.keys()].sort(byCodeUnit)).toStrictEqual(['Agents', 'Coach', 'Coordinator', 'Delivery', 'Supervisor']);
    expect(pins.get('Agents')).toBe(
      'voc.engineering/agent/${aws:PrincipalTag/agent-role}/${aws:PrincipalTag/ws}/${aws:PrincipalTag/run}/${aws:PrincipalTag/agent}');
    expect(pins.get('Coordinator')).toBe('voc.engineering/conductor/${aws:PrincipalTag/ws}/${aws:PrincipalTag/run}');
  });

  it('keeps each agent role\'s own put on the bus, its own policy naming its source in full (the fixer\'s role segment)', () => {
    expect(policyText(on.template, 'EngineeringAgentFixerRole')).toContain(':event-bus/voc-engineering');
    expect(policyText(on.template, 'EngineeringAgentFixerRole')).toContain(
      'voc.engineering/agent/fixer/${aws:PrincipalTag/ws}/${aws:PrincipalTag/run}/${aws:PrincipalTag/agent}');
  });

  it('lets the coach speak on the bus only as its own run\'s coach (a run-scoped source)', () => {
    const { pins } = runtimeStack({ engineeringAgents: 'true' });
    expect(pins.get('Coach')).toBe('voc.engineering/coach/${aws:PrincipalTag/ws}/${aws:PrincipalTag/run}');
    expect(policyText(on.template, 'EngineeringAgentCoachRole')).toContain('PutOnTheBus');
  });

  it('lets each engineering role use the key only through the services that store its data', () => {
    const via = Match.objectLike({
      Action: ['kms:Decrypt', 'kms:GenerateDataKey'],
      Condition: { StringEquals: { 'kms:ViaService': Match.anyValue() } },
    });
    for (const role of ['EngineeringAgentFixerRole', 'EngineeringSupervisorRole', 'EngineeringDeliveryRole']) {
      expect(count(on.template, 'AWS::IAM::Policy', {
        Roles: [{ Ref: Match.stringLikeRegexp(role) }],
        PolicyDocument: Match.objectLike({ Statement: Match.arrayWith([via]) }),
      })).toBe(1);
      expect(policyText(on.template, role)).not.toMatch(/kms:Encrypt"|kms:ReEncrypt/);
    }
    // The delivery's failed invocations go to the encrypted DLQ: without SQS here their records would be lost.
    expect(count(on.template, 'AWS::IAM::Policy', {
      Roles: [{ Ref: Match.stringLikeRegexp('EngineeringDeliveryRole') }],
      PolicyDocument: Match.objectLike({ Statement: Match.arrayWith([Match.objectLike({
        Action: ['kms:Decrypt', 'kms:GenerateDataKey'],
        Condition: { StringEquals: { 'kms:ViaService': Match.arrayWith(['sqs.us-east-1.amazonaws.com']) } },
      })]) }),
    })).toBe(1);
  });

  it('lets the run coordinator speak on the bus only as its run\'s conductor', () => {
    expect(policyText(on.template, 'EngineeringAgentCoordinatorRole'))
      .toContain('voc.engineering/conductor/${aws:PrincipalTag/ws}/${aws:PrincipalTag/run}');
  });

  it('denies an agent role any role chaining and any bus source but its own', () => {
    expect(fixerPoliciesWith(on.template, [
          Match.objectLike({ Sid: 'NoRoleChaining', Effect: 'Deny', Action: ['sts:AssumeRole', 'sts:TagSession'] }),
          Match.objectLike({
            Sid: 'OwnEventSourceOnly', Effect: 'Deny', Action: 'events:PutEvents',
            Condition: { StringNotEquals: { 'events:source': 'voc.engineering/agent/fixer/${aws:PrincipalTag/ws}/${aws:PrincipalTag/run}/${aws:PrincipalTag/agent}' } },
          }),
    ])).toBe(1);
  });

  it('lets the supervisor touch only the runs\' rows and their registry, its own rule and the agent roles', () => {
    on.template.hasResourceProperties('AWS::IAM::Policy', {
      PolicyDocument: Match.objectLike({
        Statement: Match.arrayWith([
          Match.objectLike({
            Action: ['dynamodb:GetItem', 'dynamodb:PutItem', 'dynamodb:UpdateItem', 'dynamodb:ConditionCheckItem',
              'dynamodb:Query'],
            Condition: { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': ['WS#*#RUN#*', 'WS#*#RUNS'] } },
          }),
          // Its one delete: an ended run's registry row and (8.00.00) its row in the registry of the scopes with
          // active runs, never a run's own rows.
          Match.objectLike({
            Action: 'dynamodb:DeleteItem',
            Condition: { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': ['WS#*#RUNS', 'RUN_SCOPES'] } },
          }),
        ]),
      }),
    });
    const supervisor = policyText(on.template, 'EngineeringSupervisorRole');
    expect(supervisor).toContain(':rule/voc-engineering-supervisor');
    // The checkpoints it reads are the agents' in the workspace bucket's layout; the raw bucket only for the cache.
    expect(supervisor).toMatch(/"Workspace\w*","Arn"\]\},"\/ws\/\*\/runs\/\*\/\*\/commits\/\*\/_checkpoints/);
    // No AgentCore grant without a runtime (engineering-agentcore.test.ts has them).
    expect(supervisor).not.toMatch(/bedrock-agentcore|Microvm/);
    expect(supervisor).not.toMatch(/s3:DeleteObject|dynamodb:\*|s3:\*|gsi1|engineering\/runs\//);
    on.template.hasResourceProperties('AWS::Lambda::Function', {
      FunctionName: 'voc-engineering-runtime',
      Environment: { Variables: Match.objectLike({ ENGINEERING_TABLE: Match.anyValue() }) },
    });
  });

  /** The supervisor role's statements, parsed: its inline policies' and the managed ones CDK moves a long one's into. */
  function supervisorStatements(): z.infer<typeof StatementsSchema> {
    const roles = { Properties: { Roles: Match.arrayWith([{ Ref: Match.stringLikeRegexp('EngineeringSupervisorRole') }]) } };
    const policies = [...Object.values(on.template.findResources('AWS::IAM::Policy', roles)),
      ...Object.values(on.template.findResources('AWS::IAM::ManagedPolicy', roles))];
    return StatementsSchema.parse(policies.flatMap((policy) => z.looseObject({
      Properties: z.looseObject({ PolicyDocument: z.looseObject({ Statement: z.array(z.unknown()) }) }),
    }).parse(policy).Properties.PolicyDocument.Statement));
  }

  it('lets Learn read the agents\' transcripts and list them under their prefix only (7.50.00)', () => {
    const statements = supervisorStatements();
    const bySid = (sid: string) => statements.find((statement) => statement.Sid === sid);
    expect(JSON.stringify(bySid('LearnReadsTranscripts')?.Resource))
      .toContain('/ws/default/runs/*/*/commits/*/_transcripts/*');
    expect(bySid('LearnListsTranscripts')?.Condition?.StringLike?.['s3:prefix'])
      .toStrictEqual(['default', ONE_WORKSPACE].map((scope) => `ws/${scope}/runs/*/*/commits/*/_transcripts/*`));
  });

  it('lets the run\'s end write only its manifest and index entry: never a transcript, never an agent\'s keys', () => {
    const puts = supervisorStatements().filter((statement) => JSON.stringify(statement).includes('"s3:PutObject"'));
    // (7.53.00: and the cross-run Learn pass's weekly records, engineering-cross-run.test.ts; 7.114.00: a pack draft's
    // version objects, below)
    expect(puts.map((statement) => statement.Sid ?? '').sort((a, b) => a.localeCompare(b, 'en')))
      .toStrictEqual(['CrossRunRecords', 'PackVersionObjects', 'WriteRestartSeeds', 'WriteRunManifests']);
    const written = JSON.stringify(puts.find((statement) => statement.Sid === 'WriteRunManifests')?.Resource);
    expect([written.includes('/ws/default/runs/*/_manifest/*'), written.includes('/ws/default/transcripts-index/*'),
      written.includes('_transcripts')]).toStrictEqual([true, true, false]);
  });

  describe('a child run (7.51.00: a Resume or Restart of an ended run)', () => {
    const bySid = (sid: string) => supervisorStatements().find((statement) => statement.Sid === sid);

    it('lets the runtime copy a parent\'s patches into the child\'s own seeds, create-only, and nothing else', () => {
      expect(JSON.stringify(bySid('RestartReadsPatches')?.Resource))
        .toContain('/ws/default/runs/*/*/commits/*/_patches/*');
      expect(JSON.stringify(bySid('WriteRestartSeeds')?.Resource)).toContain('/ws/default/runs/*/_seed/*');
      // (the seeds' puts are the bucket's create-only puts: no delete, no other key)
      expect(JSON.stringify(bySid('WriteRestartSeeds'))).not.toMatch(/DeleteObject|_checkpoints|_transcripts/);
    });

    it('keeps the runs list current from the runtime, its month partitions only', () => {
      expect(bySid('RunsListRows')).toMatchObject({
        Action: ['dynamodb:GetItem', 'dynamodb:UpdateItem'],
        Condition: { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': ['WS#default#RUNLIST#20??-??',
          `WS#${ONE_WORKSPACE}#RUNLIST#20??-??`] } },
      });
    });

    it('lets the start function read the parent\'s partition for its plan (a Query of the runs\' partitions only)', () => {
      expect(policiesWithStatement(on.template, 'EngineeringStartRole', {
        Sid: 'RestartReadsTheParent', Action: 'dynamodb:Query',
        Condition: { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': ['WS#*#RUN#*'] } },
      })).toHaveLength(1);
    });

    it('lets no agent role write a seed, its own run\'s or another\'s, nor read another run\'s', () => {
      const roles = Object.keys(on.template.findResources('AWS::IAM::Role'))
        .filter((id) => /EngineeringAgent\w+Role/.test(id));
      expect(roles.length).toBeGreaterThan(10);
      for (const role of roles) {
        const text = policyText(on.template, role);
        expect(text).not.toMatch(/_seed|_patches/);
        // Its reads are its run's keys, by its session's tags; its writes its own keys (the test above).
        expect(text).toContain('/ws/${aws:PrincipalTag/ws}/runs/${aws:PrincipalTag/run}/*');
        expect(text).not.toMatch(/"s3:PutObject"[^\]]*runs\/\*\//);
      }
    });
  });

  it('lets the launch read the skills\' rows (the coach\'s statement), never write or delete one (7.50.00, G155)', () => {
    // The skills' rows: the launch's resolution reads them (GetItem); the coach's proposal is the writer's
    // (voc-engineering-proposals, engineering-proposals.test.ts).
    expect(JSON.stringify(on.template.toJSON())).not.toMatch(/"dynamodb:DeleteItem"[^\]]*WS#\*#SKILL#\*/);
    expect(policiesWithStatement(on.template, 'EngineeringSupervisorRole', {
      Sid: 'LearningCoachSkills', Action: 'dynamodb:GetItem',
      Condition: { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': ['WS#*#SKILL#*'] } },
    })).toHaveLength(1);
  });

  it('lets no agent role write anything but its own keys: no other agent\'s transcript, no manifest (7.50.00)', () => {
    const roles = agentRoles(on.template);
    expect(roles.length).toBeGreaterThan(10);
    for (const role of roles) {
      const statements = Object.values(on.template.findResources('AWS::IAM::Policy', {
        Properties: { Roles: Match.arrayWith([{ Ref: role }]) },
      })).flatMap((policy) => z.looseObject({
        Properties: z.looseObject({ PolicyDocument: z.looseObject({ Statement: z.array(z.looseObject({
          Sid: z.string().optional(), Action: z.unknown(), Resource: z.unknown() })) }) }),
      }).parse(policy).Properties.PolicyDocument.Statement);
      const puts = statements.filter((statement) => JSON.stringify(statement.Action).includes('s3:PutObject'));
      expect(puts.map((statement) => statement.Sid)).toStrictEqual(['WriteOwnKeys']);
      expect(JSON.stringify(puts[0]?.Resource))
        .toContain('/ws/${aws:PrincipalTag/ws}/runs/${aws:PrincipalTag/run}/${aws:PrincipalTag/agent}/*');
      expect(policyText(on.template, role)).not.toMatch(/_manifest|transcripts-index/);
    }
  });

  it('gives no agent role a repository\'s knowledge, tenets or docs rows, or the packs\' objects (7.52.00)', () => {
    // (its tenets go under its own keys, and only the runtime drafts them; the docs write is the start's, never an
    // agent's: the broker refuses push_approved_docs to every agent role, test_broker_docs.py)
    const roles = agentRoles(on.template);
    expect(roles.length).toBeGreaterThan(10);
    expect(roles.filter((role) => /REPO#|DOCS#|\/knowledge\//.test(policyText(on.template, role)))).toStrictEqual([]);
  });

  it('gives the supervisor one IAM action: the pass of the reactions schedule\'s role, never an IAM write', () => {
    // (to EventBridge Scheduler alone, 7.10.00: engineering-reactions.test.ts pins the statement)
    expect(policyText(on.template, 'EngineeringSupervisorRole').match(/"iam:\w+"/g))
      .toStrictEqual(['"iam:PassRole"', '"iam:PassedToService"']);
  });

  it('gives the delivery only what a wake needs: the runs\' rows, the checkpoints, the launch, its DLQ (no runtime yet)', () => {
    const policies = on.template.findResources('AWS::IAM::Policy', {
      Properties: { Roles: Match.arrayWith([{ Ref: Match.stringLikeRegexp('EngineeringDeliveryRole') }]) },
    });
    const statements = Object.values(policies)
      .flatMap((policy) => z.array(z.looseObject({ Action: z.union([z.string(), z.array(z.string())]) }))
        .parse(policy.Properties?.PolicyDocument?.Statement));
    expect(new Set(statements.flatMap((statement) => [statement.Action].flat()))).toStrictEqual(new Set([
      'dynamodb:GetItem', 'dynamodb:PutItem', 'dynamodb:Query', 'dynamodb:UpdateItem',
      'events:PutEvents',
      'kms:Decrypt', 'kms:GenerateDataKey',
      's3:GetObject', 's3:ListBucket',
      'sqs:SendMessage',
      'sts:AssumeRole', 'sts:TagSession',
    ]));
  });

  it('lets the delivery touch the runs\' partitions only: never the registry of active runs, its rule or a delete', () => {
    on.template.hasResourceProperties('AWS::IAM::Policy', {
      Roles: [{ Ref: Match.stringLikeRegexp('EngineeringDeliveryRole') }],
      PolicyDocument: Match.objectLike({
        Statement: Match.arrayWith([Match.objectLike({
          Sid: 'RunRows',
          Condition: { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': ['WS#*#RUN#*'] } },
        })]),
      }),
    });
    const delivery = policyText(on.template, 'EngineeringDeliveryRole');
    expect(delivery).not.toMatch(/WS#\*#RUNS|events:Put(Rule|Targets)|events:(Enable|Disable)|s3:PutObject|dynamodb:DeleteItem|InvokeAgentRuntimeCommand|iam:/);
    // Its one bus action, only as the supervisor (a wake's continuation is reported to the run).
    expect(delivery.match(/"events:[A-Z]\w*"/g)).toStrictEqual(['"events:PutEvents"']);
    expect(delivery).toMatch(/"Workspace\w*","Arn"\]\},"\/ws\/\*\/runs\/\*\/\*\/commits\/\*\/_checkpoints/);
  });

  /** The policies of `role` holding statement `sid`: `action` on the table, only on `keys`' partitions (one partition,
   *  or a `WS#default#…` one with its twin under one workspace id's exact shape beside it: 8.00.00; a comma list:
   *  exactly those, as the run's settings are: the deployment's partition and any one workspace's). */
  const keyedGrants = (role: string, sid: string, action: string | string[], keys: string) => policiesWithStatement(
    on.template, role, { Sid: sid, Action: action, Condition: { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys':
      keys.startsWith('WS#default#') ? [keys, keys.replace('WS#default#', `WS#${ONE_WORKSPACE}#`)] : keys.split(',') } } });

  it.each(['EngineeringSupervisorRole', 'EngineeringDeliveryRole'])(
    'lets %s update the spend ledger\'s month partitions only (the same transaction as a priced session write)', (role) => {
      expect(keyedGrants(role, 'SpendLedger', 'dynamodb:UpdateItem', 'WS#default#SPEND#20??-??')).toHaveLength(1);
    });

  it.each([
    ['SpendTotals', 'dynamodb:GetItem', 'WS#default#SPEND#20??-??'],
    // (8.00.00) the hard cap's holds: a month's HOLD# rows, read to give back a dead run's hold
    ['SpendHolds', 'dynamodb:Query', 'WS#default#SPEND#20??-??'],
    ['BudgetAlerts', ['dynamodb:GetItem', 'dynamodb:UpdateItem'], 'WS#default#BUDGET#20??-??'],
    ['HardCapSetting', 'dynamodb:GetItem', `SETTINGS#engineering,WS#${ONE_WORKSPACE}#SETTINGS#engineering`],
  ])('gives the supervisor alone %s (%s on %s): a flow\'s month total, the alerts\' own partition', (sid, action, keys) => {
    expect(keyedGrants('EngineeringSupervisorRole', sid, action, keys)).toHaveLength(1);
    expect(policyText(on.template, 'EngineeringDeliveryRole')).not.toMatch(/#BUDGET#|SETTINGS#/);
  });

  it.each(['EngineeringSupervisorRole', 'EngineeringDeliveryRole'])(
    'lets %s, a launcher, put the sessions\' walls (one row per language) and nothing else there', (role) => {
      expect(keyedGrants(role, 'SandboxRecord', 'dynamodb:PutItem', 'WS#*#SANDBOX')).toHaveLength(1);
      expect(policyText(on.template, role).match(/WS#\*#SANDBOX/g)).toHaveLength(1);
    });

  it('gives the delivery role only UpdateItem on the spend ledger, whatever the statement', () => {
    const Statement = z.array(z.looseObject({ Action: z.union([z.string(), z.array(z.string())]), Condition: z.unknown().optional() }));
    const policies = on.template.findResources('AWS::IAM::Policy', {
      Properties: { Roles: Match.arrayWith([{ Ref: Match.stringLikeRegexp('EngineeringDeliveryRole') }]) },
    });
    const onLedger = Object.values(policies)
      .flatMap((policy) => Statement.parse(policy.Properties?.PolicyDocument?.Statement))
      .filter((statement) => JSON.stringify(statement.Condition ?? {}).includes('#SPEND#'));
    expect(onLedger.flatMap((statement) => [statement.Action].flat())).toStrictEqual(['dynamodb:UpdateItem']);
  });

  it('runs the delivery without what only the supervisor uses (its rule\'s name, the extra egress of a launch)', () => {
    const [fn] = Object.values(on.template.findResources('AWS::Lambda::Function', {
      Properties: { FunctionName: 'voc-engineering-delivery' },
    }));
    const env = Object.keys(EnvSchema.parse(fn?.Properties?.Environment).Variables);
    expect(env).toStrictEqual(expect.arrayContaining(['ENGINEERING_AGENT_ROLES', 'ENGINEERING_BOARD_URL',
      'ENGINEERING_BUS_NAME',
      'ENGINEERING_AGENT_RUNTIMES', 'ENGINEERING_KIRO_CREDIT_PRICE',
      'ENGINEERING_MODEL_PRICES', 'ENGINEERING_SESSION_RATES', 'ENGINEERING_TABLE', 'ENGINEERING_TIMINGS',
      'ENGINEERING_WORKSPACE_BUCKET',
      'RAW_DATA_BUCKET']));
    // Nor the benchmark's cases, nor the hard cap's table (only a start reads it).
    expect(env.filter((name) => ['SUPERVISOR_RULE_NAME', 'ENGINEERING_EXTRA_EGRESS', 'ENGINEERING_BENCHMARK_CASES',
      'ENGINEERING_SETTINGS_TABLE', 'ENGINEERING_MAX_SESSIONS'].includes(name))).toStrictEqual([]);
  });

  describe('the learning loop (a run\'s retrospective, lambda/engineering/learning/)', () => {
    /** voc-agents in the stack fixture (its logical id). */
    const AGENTS_TABLE = /"Agents[0-9A-F]{8}"/;

    /** The supervisor role's statement with `sid`. */
    function statement(sid: string): Record<string, unknown> | undefined {
      return supervisorStatements().find((found) => found.Sid === sid);
    }

    it.each([
      ['LearningCoachSkills', 'dynamodb:GetItem', 'WS#*#SKILL#*'],
      ['LearningRoleLessons', ['dynamodb:GetItem', 'dynamodb:Query'], 'WS#*#AMEM#ROLE#*'],
    ])('grants the runtime %s on those partitions only, reads only (G155: the writes are the writer\'s)', (sid, actions, partition) => {
      expect(statement(sid)).toMatchObject({
        Effect: 'Allow', Action: actions,
        Condition: { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': [partition] } },
      });
    });

    it('never lets the runtime write a person\'s memories, touch a knowledge pack or delete a learning row', () => {
      // (W7d: but the writers' fence's read of a workspace's META status in voc-workspaces, `WS#*` held to its status;
      // 8.00.00: and a flow's memory steps' read, engineering-learning-grants.test.ts; their repo write is the
      // proposal writer's, engineering-proposals.test.ts)
      const memorySteps = ['FlowMemoryReads'];
      const supervisor = JSON.stringify(supervisorStatements().filter((s) => !JSON.stringify(s.Condition ?? {}).includes('"status"]') && !memorySteps.includes(String(s.Sid))));
      expect(supervisor).not.toMatch(/AMEM#PERSON|AMEM#REPO|AMEM#\*|#KNOW|WS#\*"/);
      expect(memorySteps.map((sid) => statement(sid)?.Effect)).toStrictEqual(['Allow']);
      expect(statement('FlowRepositoryMemoryWrites')).toBeUndefined();
      // (the registry's, above; the voc-agents Deny of the hard cap's rows names it too, as a Deny)
      expect(JSON.stringify(supervisorStatements().filter((found) => found.Effect !== 'Deny'))
        .match(/dynamodb:DeleteItem/g)).toHaveLength(1);
    });

    it('reads only the gate records in the workspace bucket, never listing or writing them', () => {
      const gate = statement('LearningReadsGateRecords');
      expect(gate).toMatchObject({ Effect: 'Allow', Action: 's3:GetObject' });
      expect(JSON.stringify(gate?.Resource))
        .toMatch(/"Workspace\w*","Arn"\]\},"\/ws\/\*\/runs\/\*\/\*\/commits\/\*\/_gate\/attempt-\*\/record\.json"/);
    });

    it('reads only the plan reviewers\' reviews for a plan check, never another review or a listing (7.608.00)', () => {
      const reviews = statement('ReadPlanReviews');
      expect(reviews).toMatchObject({ Effect: 'Allow', Action: 's3:GetObject' });
      expect(JSON.stringify(reviews?.Resource))
        .toMatch(/"Workspace\w*","Arn"\]\},"\/ws\/\*\/runs\/\*\/plan-reviewer-\*\/commits\/\*\/_review\/attempt-\*\/review\.json"/);
    });

    it('never retries an asynchronous invocation of the runtime (each learning step is claimed once)', () => {
      const [fn] = Object.keys(on.template.findResources('AWS::Lambda::Function', {
        Properties: { FunctionName: 'voc-engineering-runtime' },
      }));
      expect(count(on.template, 'AWS::Lambda::EventInvokeConfig', {
        FunctionName: { Ref: fn }, MaximumRetryAttempts: 0,
      })).toBe(1);
    });

    it('hands the retrospective on to the runtime function itself, by name, and invokes nothing but the cache writer, '
      + 'the report builder, the memory API and the learning loop\'s writer', () => {
      const invoke = statement('LearningHandsOnToItself');
      expect(invoke).toMatchObject({ Effect: 'Allow', Action: 'lambda:InvokeFunction' });
      expect(JSON.stringify(invoke?.Resource)).toMatch(/:function:voc-engineering-runtime"\]\]\}$/);
      // (8.00.00) the report builder, by name: a run's reports at its end and after each lesson (reports/requests.py)
      const reports = statement('AskTheReportBuilder');
      expect(reports).toMatchObject({ Effect: 'Allow', Action: 'lambda:InvokeFunction' });
      expect(JSON.stringify(reports?.Resource)).toMatch(/:function:voc-engineering-reports"\]\]\}$/);
      expect(supervisorEnv(on.template).ENGINEERING_REPORTS_FUNCTION).toBe('voc-engineering-reports');
      // (8.00.00) the memory API, by name: a flow's memory step's company recall (runtime/company_memory.py)
      const memory = statement('FlowMemoryRecall');
      expect(memory).toMatchObject({ Effect: 'Allow', Action: 'lambda:InvokeFunction' });
      expect(JSON.stringify(memory?.Resource)).toMatch(/:function:voc-memory-api"\]\]\}$/);
      expect(supervisorEnv(on.template).MEMORY_FUNCTION).toBe('voc-memory-api');
      // (the others: the checkout cache's writer, engineering-cache.test.ts; the broker, only through its function URL,
      // for the reactions read, engineering-reactions.test.ts; the learning loop's writer, engineering-proposals.test.ts)
      expect(policyText(on.template, 'EngineeringSupervisorRole').match(/lambda:InvokeFunction"/g)).toHaveLength(6);
    });

    it('lets the runtime call the allowlisted Claude models (the coach), and the delivery none', () => {
      const attachedTo = (role: string): number => count(on.template, 'AWS::IAM::ManagedPolicy', {
        Roles: Match.arrayWith([{ Ref: Match.stringLikeRegexp(role) }]),
        PolicyDocument: Match.objectLike({ Statement: Match.arrayWith([Match.objectLike({
          Sid: 'ClaudeProfiles', Action: 'bedrock:InvokeModel',
        })]) }),
      });
      expect(attachedTo('EngineeringSupervisorRole')).toBeGreaterThan(0);
      expect(attachedTo('EngineeringDeliveryRole')).toBe(0);
    });

    const agentModelPolicies = (template: Template) => Object.values(template.findResources('AWS::IAM::ManagedPolicy', {
      Properties: { PolicyDocument: Match.objectLike({ Statement: Match.arrayWith([Match.objectLike({
        Sid: 'AgentClaudeProfiles', Action: ['bedrock:InvokeModel', 'bedrock:InvokeModelWithResponseStream'],
      })]) }) },
    }));
    const FABLE_PRICE = JSON.stringify({ 'global.anthropic.claude-fable-5-2': { input: '8', output: '40' } });

    it('grants the agents\' own model (Fable 5.2) by default, priced by the runtime\'s defaults (7.614.00)', () => {
      // (7.607.00 to 7.613.00: to nobody until -c engineeringModelPrices priced it; the harness still waits on the
      // account's data retention, engineering-fable-retention.test.ts)
      const [policy, ...more] = agentModelPolicies(on.template);
      expect(more).toStrictEqual([]);
      expect(JSON.stringify(policy)).toContain('inference-profile/global.anthropic.claude-fable-5-2');
      expect(JSON.stringify(policy?.Properties.Roles)).not.toMatch(/EngineeringSupervisorRole|EngineeringDeliveryRole/);
    });

    it('grants a priced Fable 5.2 in one policy of its own, to the agent roles alone, and in no other (7.607.00)', () => {
      const { template } = runtimeStack({ engineeringAgents: 'true', engineeringModelPrices: FABLE_PRICE });
      const [policy, ...more] = agentModelPolicies(template);
      expect(more).toStrictEqual([]);
      const text = JSON.stringify(policy);
      expect(text).toContain('inference-profile/global.anthropic.claude-fable-5-2');
      // (never the shared allowlist's: every IAM policy naming Fable is this one; its price is in the Lambdas' setting)
      const iam = ['AWS::IAM::ManagedPolicy', 'AWS::IAM::Policy'].flatMap((type) => Object.values(template.findResources(type)));
      expect(iam.filter((resource) => JSON.stringify(resource).includes('claude-fable'))).toStrictEqual([policy]);
      expect(JSON.stringify(policy?.Properties.Roles)).not.toMatch(/EngineeringSupervisorRole|EngineeringDeliveryRole/);
    }, SYNTH_TIMEOUT_MS);

    it('attaches a priced Fable 5.2\'s policy to the agent roles (7.607.00)', () => {
      const { template } = runtimeStack({ engineeringAgents: 'true', engineeringModelPrices: FABLE_PRICE });
      expect(JSON.stringify(agentModelPolicies(template)[0]?.Properties.Roles)).toMatch(/Fixer/);
    }, SYNTH_TIMEOUT_MS);

    it('never attaches it to a role on Kiro, which never calls Bedrock\'s Fable (Kiro\'s is Kiro\'s, 7.616.00)', () => {
      const { template } = runtimeStack({ engineeringAgents: 'true', engineeringModelPrices: FABLE_PRICE,
        engineeringHarness: 'kiro:fixer' });
      const roles = JSON.stringify(agentModelPolicies(template)[0]?.Properties.Roles);
      expect(roles).not.toMatch(/Fixer/);
      expect(roles).toMatch(/Builder/);
    }, SYNTH_TIMEOUT_MS);

    it('runs under a service the denied-reads alarm sums (it reads the gate records as missing when denied)', () => {
      expect(supervisorEnv(on.template).POWERTOOLS_SERVICE_NAME).toBe(ENGINEERING_WORKSPACE_READER_SERVICES[3]);
    });

    it('writes an issue\'s trusted triage row create-only: PutItem on ISSUE_TRIAGE#* alone (7.50.00)', () => {
      expect(statement('IssueTriageRows')).toMatchObject({
        Effect: 'Allow', Action: 'dynamodb:PutItem',
        Condition: { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': ['ISSUE_TRIAGE#*'] } },
      });
      expect(JSON.stringify(statement('IssueTriageRows')?.Resource)).toMatch(AGENTS_TABLE);
      expect(statement('DenyHardCapWrites')).toMatchObject({ Effect: 'Deny' });
    });

    it('lets the runtime update or delete no triage row and write no other part of voc-agents', () => {
      const supervisor = policyText(on.template, 'EngineeringSupervisorRole');
      expect(supervisor).not.toMatch(/"dynamodb:(UpdateItem|DeleteItem|BatchWriteItem)"[^}]*ISSUE_TRIAGE/);
      const agentsWrites = supervisorStatements().filter((found) => AGENTS_TABLE.test(JSON.stringify(found.Resource))
        && found.Effect !== 'Deny' && /PutItem|UpdateItem|DeleteItem/.test(JSON.stringify(found)));
      expect(agentsWrites.map((found) => found.Sid)).toStrictEqual(['IssueTriageRows', 'KiroListingRows']);
    });

    it('reads only the understanders\' recorded triage objects at a run\'s end, never listing or writing them', () => {
      const records = statement('IssueTriageRecords');
      expect(records).toMatchObject({ Effect: 'Allow', Action: 's3:GetObject' });
      expect(JSON.stringify(records?.Resource))
        .toMatch(/"Workspace\w*","Arn"\]\},"\/ws\/\*\/runs\/\*\/\*\/commits\/\*\/_triage\/\*"/);
      expect(policyText(on.template, 'EngineeringDeliveryRole')).not.toMatch(/_triage|ISSUE_TRIAGE/);
    });

    /** Every statement of the supervisor's role: its inline policies' and the managed ones CDK moves a long one's into. */
    function everyStatement(): Record<string, unknown>[] {
      const roles = { Properties: { Roles: Match.arrayWith([{ Ref: Match.stringLikeRegexp('EngineeringSupervisorRole') }]) } };
      return [...Object.values(on.template.findResources('AWS::IAM::Policy', roles)),
        ...Object.values(on.template.findResources('AWS::IAM::ManagedPolicy', roles))]
        .flatMap((policy) => StatementsSchema.parse(policy.Properties?.PolicyDocument?.Statement));
    }

    it('drafts the tenets at a Tenets run\'s end with a draft\'s attributes alone, never an acceptance (7.52.00)', () => {
      expect(everyStatement().find((found) => found.Sid === 'TenetsDrafts')).toMatchObject({
        Effect: 'Allow', Action: ['dynamodb:PutItem', 'dynamodb:UpdateItem'],
        Condition: {
          // (7.58.00: the workspace's own; never the agent memory's WS#<ws>#AMEM#REPO#…, core-buckets.test.ts)
          'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': REPO_PARTITIONS },
          'ForAllValues:StringEquals': { 'dynamodb:Attributes': TENETS_DRAFT_ATTRIBUTES },
        },
      });
      const decided = ['accepted_version', 'accepted_digest', 'accepted_ids', 'decided_by', 'rendering_digest',
        'approved_version', 'approved_by'];
      expect(TENETS_DRAFT_ATTRIBUTES.filter((attribute) => decided.includes(attribute))).toStrictEqual([]);
      const repositoryWriters = everyStatement().filter((found) => JSON.stringify(found.Condition ?? {})
        .includes('REPO') && /PutItem|UpdateItem|DeleteItem/.test(JSON.stringify(found.Action)));
      // (7.114.00: and an Understand run's pack drafts, below)
      expect(repositoryWriters.map((found) => found.Sid).sort((a, b) => String(a).localeCompare(String(b), 'en')))
        .toStrictEqual(['PackDraftRows', 'PackDraftUpdates', 'TenetsDrafts']);
    });

    it('puts an Understand run\'s pack drafts\' rows with a draft\'s attributes alone, never an approval (7.114.00)', () => {
      expect(everyStatement().find((found) => found.Sid === 'PackDraftRows')).toMatchObject({
        Effect: 'Allow', Action: 'dynamodb:PutItem',
        Condition: {
          'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': REPO_PARTITIONS },
          'ForAllValues:StringEquals': { 'dynamodb:Attributes': PACK_DRAFT_ATTRIBUTES },
        },
      });
      const decided = ['approved_version', 'approved_by', 'approved_at', 'rendering_digest', 'accepted_version'];
      expect(PACK_DRAFT_ATTRIBUTES.filter((attribute) => decided.includes(attribute))).toStrictEqual([]);
      expect(PACK_DRAFT_ATTRIBUTES).toStrictEqual(expect.arrayContaining(['versions', 'built_from', 'run_id']));
    });

    it('updates only the counter\'s versions and the run\'s drafted and failed for them (7.114.00)', () => {
      const updates = ['pk', 'sk', 'versions', 'drafted', 'failed'];
      expect(everyStatement().find((found) => found.Sid === 'PackDraftUpdates')).toMatchObject({
        Effect: 'Allow', Action: 'dynamodb:UpdateItem',
        Condition: {
          'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': REPO_PARTITIONS },
          'ForAllValues:StringEquals': { 'dynamodb:Attributes': updates },
        },
      });
      expect(PACK_DRAFT_UPDATES).toStrictEqual(updates);
    });

    describe('an Understand run\'s pack drafts\' objects (7.114.00)', () => {
      const bySid = (sid: string) => everyStatement().find((found) => found.Sid === sid);
      const versions = /"Workspace\w*","Arn"\]\},"\/ws\/default\/knowledge\/\*\/\*\/v\*\/\*"/;

      it('reads the mappers\' notes only, never listing or writing them', () => {
        expect(bySid('PackNotes')).toMatchObject({ Effect: 'Allow', Action: 's3:GetObject' });
        expect(JSON.stringify(bySid('PackNotes')?.Resource))
          .toMatch(/"Workspace\w*","Arn"\]\},"\/ws\/default\/runs\/\*\/\*\/commits\/\*\/\*\/attempt-\*\/\*\.jsonl"/);
        // (8.00.00) and the mappers' listings beside them, the kept citations' check
        expect(JSON.stringify(bySid('PackNotes')?.Resource))
          .toMatch(/"Workspace\w*","Arn"\]\},"\/ws\/default\/runs\/\*\/\*\/commits\/\*\/\*\/attempt-\*\/listing\.json"/);
      });

      it('reads the packs\' versions and writes a version\'s objects alone, never a delete or a run\'s key', () => {
        // (the approved one a draft starts from; create-only puts: the bucket refuses one without If-None-Match)
        expect(bySid('PackVersionObjects')).toMatchObject({ Effect: 'Allow', Action: ['s3:GetObject', 's3:PutObject'] });
        expect(JSON.stringify(bySid('PackVersionObjects')?.Resource)).toMatch(versions);
        expect(JSON.stringify(bySid('PackVersionObjects'))).not.toMatch(/DeleteObject|\/runs\//);
      });

      it('gives the delivery role none of them', () => {
        expect(policyText(on.template, 'EngineeringDeliveryRole')).not.toMatch(/\/knowledge\/|attempt-\*\/\*\.jsonl/);
      });
    });

    it('reads the tenets\' counter and the understanders\' tenets records alone for it, the delivery neither (7.52.00)', () => {
      // (the counter: the triage's hard lock and the draft's number)
      expect(everyStatement().find((found) => found.Sid === 'TenetsReads')).toMatchObject({
        Effect: 'Allow', Action: 'dynamodb:GetItem',
        Condition: { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': REPO_PARTITIONS } },
      });
      const records = everyStatement().find((found) => found.Sid === 'TenetsRecords');
      expect(records).toMatchObject({ Effect: 'Allow', Action: 's3:GetObject' });
      expect(JSON.stringify(records?.Resource))
        .toMatch(/"Workspace\w*","Arn"\]\},"\/ws\/\*\/runs\/\*\/\*\/commits\/\*\/_tenets\/\*"/);
      expect(policyText(on.template, 'EngineeringDeliveryRole')).not.toMatch(/_tenets|REPO#/);
    });

    it('names the benchmark\'s shipped cases for the coach', () => {
      expect(benchmarkCaseIds()).toStrictEqual(
        ['divide-floor-bug', 'duration-hours-feature', 'monorepo-units-bug', 'pagination-review', 'slug-cut-bug']);
      expect(supervisorEnv(on.template).ENGINEERING_BENCHMARK_CASES).toBe(JSON.stringify(benchmarkCaseIds()));
    });
  });
});
