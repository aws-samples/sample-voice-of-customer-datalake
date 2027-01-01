import { Match, type Template } from 'aws-cdk-lib/assertions';
import { describe, expect, it } from 'vitest';
import { z } from 'zod';

import { ENGINEERING_OFF, policiesWithStatement } from '../test-support/engineering-template';
import {
  ACCOUNT, EnvSchema, count, engineeringOnStack, functionEnv, policyText, runtimeStack, supervisorEnv,
} from '../test-support/engineering-runtime-fixture';
import { synthProcessingTemplate } from '../test-support/processing-stack-fixture';
import { SYNTH_TIMEOUT_MS } from '../test-support/synth-app';
import { byCodeUnit } from '../utils/compare';
import { StatementsSchema, supervisorStatementsOf } from '../test-support/engineering-supervisor-statements';
import { engineeringScoped, ONE_WORKSPACE } from '../test-support/iam-conditions';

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
      // `default` and one workspace id, never `WS#*#…` (whose `*` crosses `#`: the PR #606 review)
      Condition: { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': ['WS#default#RUN#*', `WS#${ONE_WORKSPACE}#RUN#*`] } } })]);
    // Its writes stay in the runs' partitions, the registry and the runs list (7.51.00); its other reads are a flow's
    // month and the hard cap.
    // (8.00.00: the runs list's months under `default` and one workspace id's exact shape)
    expect(start).toContain(`"WS#default#RUN#*","WS#${ONE_WORKSPACE}#RUN#*","WS#default#RUNS","WS#${ONE_WORKSPACE}#RUNS",`
      + `"WS#default#RUNLIST#20??-??","WS#${ONE_WORKSPACE}#RUNLIST#20??-??"`);
    // The agent roles trust only the two launchers, never the start function.
    expect(policyText(on.template, 'EngineeringAgentFixerRole')).not.toMatch(/EngineeringStartRole/);
  });

  it('hands a person\'s signal on with the grants a start had (7.51.02): its statements exactly, one invoke of the runtime', () => {
    // signal_run reads the run's META, the agent's row and its task (GetItem), puts its RUNLOG# row in the run's
    // partition (StartRunRows) and invokes the runtime's signal (HandTheLaunchOn): nothing was added for it.
    const statements = z.array(z.looseObject({ Sid: z.string().optional(), Action: z.unknown(), Resource: z.unknown() }))
      // (its inline policy and, 8.00.00 stream A5, its writes policy: engineering-core-writes.ts)
      .parse(['AWS::IAM::Policy', 'AWS::IAM::ManagedPolicy'].flatMap((type) => Object.values(on.template.findResources(type, {
        Properties: { Roles: Match.arrayWith([{ Ref: Match.stringLikeRegexp('EngineeringStartRole') }]) },
      }))).flatMap((policy) => policy.Properties?.PolicyDocument?.Statement ?? []));
    expect(statements.map((statement) => statement.Sid ?? [statement.Action].flat().join()).sort((a, b) => a.localeCompare(b, 'en')))
      // (W7d: the writers' fence's read of a workspace's META status, no Sid: grantWorkspaceStatusRead)
      .toStrictEqual(['dynamodb:GetItem', 'HandTheLaunchOn', 'KiroListingReads', 'kms:Decrypt,kms:GenerateDataKey', 'RestartReadsTheParent',
        'RunHistory', 'RunScopeRows', 'StartBrokerHead', 'StartBrokerHeadThroughUrl', 'StartBudgetHold', 'StartFlowMonthTotal', 'StartHardCapSetting',
        'StartReadsTheModelCheck', 'StartReadsTheWayOfWorking', 'StartRunRows', 'StopRunReads', 'SwitchTheSupervisorOn']);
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
    expect(listed).toStrictEqual(['engineering/cache/${aws:PrincipalTag/ws}/${aws:PrincipalTag/connection}/*',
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
    expect(agent).toContain('engineering/cache/${aws:PrincipalTag/ws}/${aws:PrincipalTag/connection}/*');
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
    // (8.00.00, stream A5) Its run rows' writes in its VocCoreStack writes policy (engineering-core-writes.ts; in this
    // fixture's one stack, attached from the policy's side), its one delete on the role itself (no table delete lives
    // in a managed policy).
    on.template.hasResourceProperties('AWS::IAM::ManagedPolicy', {
      Roles: [{ Ref: Match.stringLikeRegexp('EngineeringSupervisorRole') }],
      PolicyDocument: Match.objectLike({
        Statement: Match.arrayWith([
          Match.objectLike({
            Action: ['dynamodb:GetItem', 'dynamodb:PutItem', 'dynamodb:UpdateItem', 'dynamodb:ConditionCheckItem',
              'dynamodb:Query'],
            Condition: { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': [...engineeringScoped('RUN#*'),
              ...engineeringScoped('RUNS')] } },
          }),
        ]),
      }),
    });
    on.template.hasResourceProperties('AWS::IAM::Policy', {
      Roles: [{ Ref: Match.stringLikeRegexp('EngineeringSupervisorRole') }],
      PolicyDocument: Match.objectLike({
        Statement: Match.arrayWith([
          // Its one delete: an ended run's registry row and (8.00.00) its row in the registry of the scopes with
          // active runs, never a run's own rows.
          Match.objectLike({
            Action: 'dynamodb:DeleteItem',
            Condition: { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': [...engineeringScoped('RUNS'),
              'RUN_SCOPES'] } },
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

  /** The supervisor role's statements, parsed (test-support/engineering-supervisor-statements.ts). */
  const supervisorStatements = () => supervisorStatementsOf(on.template);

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
    // version objects, below; 8.00.00, G249: the coach's benchmark request under the runs' `_bench/` keys,
    // engineering-benchmark-grants.test.ts)
    expect(puts.map((statement) => statement.Sid ?? '').sort((a, b) => a.localeCompare(b, 'en')))
      .toStrictEqual(['BenchmarkRequests', 'CrossRunRecords', 'PackVersionObjects', 'WriteRestartSeeds',
        'WriteRunManifests']);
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
        Condition: { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': ['WS#default#RUN#*', `WS#${ONE_WORKSPACE}#RUN#*`] } },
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
    expect(JSON.stringify(on.template.toJSON())).not.toMatch(/"dynamodb:DeleteItem"[^\]]*#SKILL#\*/);
    expect(policiesWithStatement(on.template, 'EngineeringSupervisorRole', {
      Sid: 'LearningCoachSkills', Action: 'dynamodb:GetItem',
      Condition: { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': engineeringScoped('SKILL#*') } },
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
          Condition: { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': engineeringScoped('RUN#*') } },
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
      // (8.00.00) `default` and one workspace id's walls record, never `WS#*#SANDBOX`
      expect(keyedGrants(role, 'SandboxRecord', 'dynamodb:PutItem', 'WS#default#SANDBOX')).toHaveLength(1);
      expect(policyText(on.template, role).match(/#SANDBOX"/g)).toHaveLength(2);
      expect(policyText(on.template, role)).not.toMatch(/WS#\*#/);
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
});
