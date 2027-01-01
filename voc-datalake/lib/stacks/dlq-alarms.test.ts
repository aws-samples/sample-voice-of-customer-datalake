/**
 * The operational alarm topic (#247) and the "no alarm until an admin turns
 * alerting on" contract.
 *
 * CDK deploys the encrypted, TLS-only topic and NO alarm or subscription: an
 * alarm is billed every hour it exists, so the logs API creates them at runtime
 * (Settings → Logs → Alerts, lambda/shared/ops_alerts.py). These cases pin that
 * no stack synthesizes an alarm, that the topic still lets alarms publish, and
 * that the logs API is wired with the exact names of every queue and function
 * alerting watches — the same strings the owning stacks synthesize.
 */
import { describe, it, expect, beforeAll } from 'vitest';
import * as cdk from 'aws-cdk-lib';
import { Template } from 'aws-cdk-lib/assertions';
import { z } from 'zod';

import { VocCoreStack } from './core-stack';
import {
  ALARM_NAME_PREFIX, ALARM_PUBLISH_SID, ALARM_TOPIC_BASE_NAME, API_ASYNC_FAILURES_QUEUE_BASE_NAME, ENGINEERING_DLQ_BASE_NAME,
  EMAIL_INTAKE_QUEUE_BASE_NAME, INGEST_SCHEDULE_DLQ_BASE_NAME, OPS_ALERT_ALARM_BASE_NAME, opsAlertsWiring,
} from './dlq-alarms';
import { ENGINEERING_DLQ_KEY_SID } from './engineering-bus';
import { EVENTBRIDGE_DLQ_KEY_SID } from './ingestion-schedule-dlq';
import { synthIngestionStacks } from '../test-support/ingestion-stack-fixture';
import { apiTemplateAllPlugins, discoverPluginIds, policyStatementsOf, serviceEnvironment } from '../test-support/api-stack-template';
import { ENGINEERING_OFF } from '../test-support/engineering-template';
import { SYNTH_TIMEOUT_MS } from '../test-support/synth-app';
import { synthProcessingTemplate } from '../test-support/processing-stack-fixture';
import { SYNTH_ACCOUNT, SYNTH_REGION, committedFeatureFlags } from '../test-support/synth-app';
import { synthIngestionTemplate } from '../test-support/ingestion-stack-fixture';
import { applyAppAspects } from '../utils/app-aspects';
import { itemAt } from '../test-support/guards';
import { byCodeUnit } from '../utils/compare';

const env = { account: SYNTH_ACCOUNT, region: SYNTH_REGION };

const QueueSchema = z.object({ Properties: z.object({ QueueName: z.unknown() }) });
const FunctionSchema = z.object({ Properties: z.object({ FunctionName: z.unknown() }) });

/** The synthesized `QueueName` of the one queue whose logical id starts with `prefix`. */
function queueNameOf(template: Template, prefix: string): unknown {
  const queues = Object.entries(template.findResources('AWS::SQS::Queue'))
    .filter(([logicalId]) => logicalId.startsWith(prefix));
  expect(queues.map(([logicalId]) => logicalId), `expected one ${prefix} queue`).toHaveLength(1);
  return QueueSchema.parse(itemAt(queues, 0)[1]).Properties.QueueName;
}

/** The synthesized `FunctionName` of the one function whose logical id starts with `prefix`. */
function functionNameOf(template: Template, prefix: string): unknown {
  const functions = Object.entries(template.findResources('AWS::Lambda::Function'))
    .filter(([logicalId]) => logicalId.startsWith(prefix));
  expect(functions.map(([logicalId]) => logicalId), `expected one ${prefix} function`).toHaveLength(1);
  return FunctionSchema.parse(itemAt(functions, 0)[1]).Properties.FunctionName;
}

/** A key policy statement that lets EventBridge use the key for one queue of this account (strict: nothing more). */
const EventBridgeKeyGrantSchema = z.object({
  Principal: z.object({ Service: z.literal('events.amazonaws.com') }),
  Action: z.array(z.string()),
  Condition: z.object({ StringEquals: z.object({ 'kms:EncryptionContext:aws:sqs:arn': z.unknown(), 'aws:SourceAccount': z.unknown() }).strict() }).strict(),
});
const JoinSchema = z.object({ 'Fn::Join': z.tuple([z.string(), z.array(z.unknown())]) });

/**
 * A synthesized string value with its pseudo-parameter Refs written as
 * `<AWS::AccountId>`: comparable across stacks, whose own Refs are all the same pseudo
 * parameters. Anything else (a resource Ref, GetAtt, import) renders as `<?>`.
 */
function rendered(value: unknown): string {
  if (typeof value === 'string') return value;
  const ref = z.object({ Ref: z.string() }).safeParse(value);
  if (ref.success) return ref.data.Ref.startsWith('AWS::') ? `<${ref.data.Ref}>` : '<?>';
  const join = JoinSchema.safeParse(value);
  if (join.success) return join.data['Fn::Join'][1].map(rendered).join(join.data['Fn::Join'][0]);
  return '<?>';
}

function synthCoreTemplate(context: Record<string, unknown> = {}, deploymentPrefix?: string): Template {
  const app = new cdk.App({
    context: { ...committedFeatureFlags(), 'aws:cdk:bundling-stacks': [], skipFrontendBuildCheck: true, ...context },
  });
  const stack = new VocCoreStack(app, 'TestCoreStack', { env, deploymentPrefix });
  applyAppAspects(app, { auditRowTables: stack }); // the rewrites bin/voc-datalake.ts applies
  return Template.fromStack(stack);
}

/** Synthesize once per file: the alarm cases below read the same three stacks. */
function memo<T>(make: () => T): () => T {
  let value: T | undefined;
  return () => {
    value ??= make();
    return value;
  };
}


describe('VocCoreStack alarm topic', () => {
  let template: Template;
  beforeAll(() => {
    template = synthCoreTemplate();
  }, SYNTH_TIMEOUT_MS);

  function topic(): { id: string; props: Record<string, unknown> } {
    const topics = Object.entries(template.findResources('AWS::SNS::Topic'))
      .filter(([logicalId]) => logicalId.startsWith('OpsAlarms'));
    expect(topics, 'expected exactly one alarm topic').toHaveLength(1);
    const [id, resource] = itemAt(topics, 0);
    return { id, props: z.object({ Properties: z.record(z.string(), z.unknown()) }).parse(resource).Properties };
  }

  it('is one topic, named for the stacks that import it', () => {
    expect(JSON.stringify(topic().props.TopicName)).toContain(`${ALARM_TOPIC_BASE_NAME}-`);
  });

  /** The Core key's policy statements (the deployment's one customer-managed key). */
  function coreKeyStatements(t: Template): Record<string, unknown>[] {
    const keys = Object.entries(t.findResources('AWS::KMS::Key'));
    expect(keys.map(([logicalId]) => logicalId), 'the Core stack holds exactly one KMS key').toHaveLength(1);
    return z.object({ Properties: z.object({ KeyPolicy: z.object({ Statement: z.array(z.record(z.string(), z.unknown())) }) }) })
      .parse(itemAt(keys, 0)[1]).Properties.KeyPolicy.Statement;
  }

  it('is encrypted with the Core key, the deployment\'s one CMK', () => {
    const { KmsMasterKeyId } = topic().props;
    const keyId = z.object({ 'Fn::GetAtt': z.tuple([z.string(), z.literal('Arn')]) }).parse(KmsMasterKeyId)['Fn::GetAtt'][0];
    expect(keyId).toMatch(/^VocKmsKey/);
  });

  it('lets CloudWatch use the Core key only from this account (the topic policy narrows to voc-* alarms)', () => {
    expect(coreKeyStatements(template).filter((s) => s.Sid === ALARM_PUBLISH_SID)).toStrictEqual([{
      Sid: ALARM_PUBLISH_SID,
      Effect: 'Allow',
      Principal: { Service: 'cloudwatch.amazonaws.com' },
      Action: ['kms:Decrypt', 'kms:GenerateDataKey*'],
      Resource: '*',
      Condition: {
        StringEquals: { 'aws:SourceAccount': SYNTH_ACCOUNT },
      },
    }]);
  });

  it('lets EventBridge use the Core key only for the schedule DLQ of this account (moved from its own key)', () => {
    const grants = coreKeyStatements(template).filter((s) => s.Sid === EVENTBRIDGE_DLQ_KEY_SID);
    expect(grants).toHaveLength(1);
    const grant = EventBridgeKeyGrantSchema.parse(itemAt(grants, 0));
    expect({ actions: [...grant.Action].sort(byCodeUnit), account: grant.Condition.StringEquals['aws:SourceAccount'] })
      .toStrictEqual({ actions: ['kms:Decrypt', 'kms:GenerateDataKey'], account: SYNTH_ACCOUNT });
    // The queue ARN is built from the fixed name, so Core holds no reference to VocIngestionStack.
    const contextArn = JSON.stringify(grant.Condition.StringEquals['kms:EncryptionContext:aws:sqs:arn']);
    expect(contextArn).toContain(`${INGEST_SCHEDULE_DLQ_BASE_NAME}-`);
    expect(contextArn).not.toContain('Fn::ImportValue');
  });

  it('names in the Core key grant exactly the queue the Ingestion stack creates', () => {
    // Core builds the ARN from the queue's fixed name; if either stack's uniqueName() inputs drift,
    // EventBridge is denied GenerateDataKey and failed schedule events are lost with no synth error.
    const grant = z.object({ Condition: z.object({ StringEquals: z.object({ 'kms:EncryptionContext:aws:sqs:arn': z.unknown() }) }) })
      .parse(itemAt(coreKeyStatements(template).filter((s) => s.Sid === EVENTBRIDGE_DLQ_KEY_SID), 0));
    const arn = rendered(grant.Condition.StringEquals['kms:EncryptionContext:aws:sqs:arn']);
    const queueName = rendered(queueNameOf(synthIngestionTemplate(['webscraper']), 'IngestScheduleDLQ'));
    expect(queueName).not.toContain('<?>');
    // Core's region is concrete in the synth env, so its formatArn resolves the partition to `aws`.
    expect(arn).toBe(`arn:aws:sqs:${SYNTH_REGION}:${SYNTH_ACCOUNT}:${queueName}`);
  });

  it('denies non-TLS publishes (enforceSSL)', () => {
    const { id } = topic();
    const policies = Object.values(template.findResources('AWS::SNS::TopicPolicy'))
      .map((resource) => JSON.stringify(resource))
      .filter((serialized) => serialized.includes(id));
    expect(policies).toHaveLength(1);
    expect(itemAt(policies, 0)).toContain('"aws:SecureTransport":"false"');
  });

  it('lets CloudWatch alarms of this account (voc-* names) publish, least privilege (F2)', () => {
    // Without this Allow the enforceSSL policy (which replaces SNS's default
    // access policy) holds only a Deny, and every alarm action fails.
    const { id } = topic();
    expect(publishGrantsOn(template, id)).toStrictEqual([expectedPublishGrant(id, 'voc-')]);
  });

  it('scopes the publish grant to the deployment prefix', () => {
    const prefixed = synthCoreTemplate({}, 'stg');
    const ids = Object.keys(prefixed.findResources('AWS::SNS::Topic')).filter((logicalId) => logicalId.startsWith('OpsAlarms'));
    expect(ids).toHaveLength(1);
    const id = itemAt(ids, 0);
    expect(publishGrantsOn(prefixed, id)).toStrictEqual([expectedPublishGrant(id, 'stg-voc-')]);
  });

  it('has no subscription and ignores a leftover -c alarmEmail', () => {
    expect(Object.keys(template.findResources('AWS::SNS::Subscription'))).toStrictEqual([]);
    const withEmail = synthCoreTemplate({ alarmEmail: 'ops@example.com' });
    expect(Object.keys(withEmail.findResources('AWS::SNS::Subscription'))).toStrictEqual([]);
  });

  it('names the API async-failure queue for the stack that imports it, encrypted with the Core CMK', () => {
    const queue = z.object({ Properties: z.object({ QueueName: z.unknown(), KmsMasterKeyId: z.unknown() }) })
      .parse(Object.entries(template.findResources('AWS::SQS::Queue'))
        .find(([logicalId]) => logicalId.startsWith('ApiAsyncInvokeFailures'))?.[1]).Properties;
    expect(JSON.stringify(queue.QueueName)).toContain(`${API_ASYNC_FAILURES_QUEUE_BASE_NAME}-`);
    expect(JSON.stringify(queue.KmsMasterKeyId)).toContain('VocKmsKey');
  });
});

/**
 * The alarm-publish Allow statements in the TopicPolicy of topic `topicId`, with
 * the stack-level tokens left as synthesized.
 */
function publishGrantsOn(template: Template, topicId: string): unknown[] {
  const PolicySchema = z.object({
    Properties: z.object({
      Topics: z.array(z.unknown()),
      PolicyDocument: z.object({ Statement: z.array(z.record(z.string(), z.unknown())) }),
    }),
  });
  return Object.values(template.findResources('AWS::SNS::TopicPolicy'))
    .map((resource) => PolicySchema.parse(resource).Properties)
    .filter((policy) => JSON.stringify(policy.Topics) === JSON.stringify([{ Ref: topicId }]))
    .flatMap((policy) => policy.PolicyDocument.Statement)
    .filter((statement) => statement.Effect === 'Allow');
}

function expectedPublishGrant(topicId: string, alarmNamePrefix: string): Record<string, unknown> {
  return {
    Sid: ALARM_PUBLISH_SID,
    Effect: 'Allow',
    Principal: { Service: 'cloudwatch.amazonaws.com' },
    Action: 'sns:Publish',
    Resource: { Ref: topicId },
    Condition: {
      StringEquals: { 'aws:SourceAccount': SYNTH_ACCOUNT },
      ArnLike: { 'aws:SourceArn': `arn:aws:cloudwatch:${SYNTH_REGION}:${SYNTH_ACCOUNT}:alarm:${alarmNamePrefix}*` },
    },
  };
}

describe('no stack deploys an alarm (alerting is turned on at runtime)', () => {
  const templates: [string, () => Template][] = [
    ['Core', memo(() => synthCoreTemplate())],
    ['Ingestion', memo(() => synthIngestionTemplate(discoverPluginIds()))],
    ['Processing', memo(() => synthProcessingTemplate())],
    ['Api', apiTemplateAllPlugins],
  ];

  it.each(templates)('%s synthesizes no CloudWatch alarm and no SNS subscription', (_stack, synth) => {
    expect(Object.keys(synth().findResources('AWS::CloudWatch::Alarm'))).toStrictEqual([]);
    expect(Object.keys(synth().findResources('AWS::SNS::Subscription'))).toStrictEqual([]);
  }, SYNTH_TIMEOUT_MS);

  it('the app has exactly one ALARM topic, so the publish grant on it covers every alarm action', () => {
    const topics = templates.flatMap(([, synth]) => Object.values(synth().findResources('AWS::SNS::Topic')));
    const names = topics.map((topic) => {
      const props: unknown = topic.Properties;
      return typeof props === 'object' && props !== null && 'DisplayName' in props ? String(props.DisplayName) : '';
    });
    // The only other topic is the morning brief's (VocProcessingStack, docs/briefing.md): its
    // messages go to each user's own email, never to an alarm, and it grants CloudWatch nothing.
    const sorted = [...names].sort(byCodeUnit);
    expect(sorted).toStrictEqual(['VoC morning brief', 'VoC operational alarms']);
  }, SYNTH_TIMEOUT_MS);
});

describe('the logs API is wired to run alerting', () => {
  const env = (): Record<string, unknown> => serviceEnvironment(apiTemplateAllPlugins(), 'voc-logs-api');
  const queues = (): Map<string, string> => new Map(rendered(env().OPS_ALERTS_QUEUES).split(',').map((pair) => {
    const [slug = '', name = ''] = pair.split('=');
    return [slug, name];
  }));

  it('names every failure queue exactly as its owning stack synthesizes it', () => {
    const ingestion = synthIngestionTemplate(discoverPluginIds());
    const processing = synthProcessingTemplate();
    expect(Object.fromEntries(queues())).toStrictEqual({
      'processing-dlq': rendered(queueNameOf(ingestion, 'ProcessingDLQ')),
      'ingest-schedule-dlq': rendered(queueNameOf(ingestion, 'IngestScheduleDLQ')),
      'aggregator-stream-failures': rendered(queueNameOf(processing, 'AggregatorStreamFailures')),
      'memory-extract-dlq': rendered(queueNameOf(processing, 'MemoryWorkersMemoryExtractDLQ')),
      'briefing-dlq': rendered(queueNameOf(processing, 'BriefingWorkerDLQ')),
      'api-async-failures': rendered(queueNameOf(synthCoreTemplate(), 'ApiAsyncInvokeFailures')),
      // (8.00.00, G119) voc-retention's failure record, in every build
      'retention-failures': rendered(queueNameOf(processing, 'RetentionWorkerFailures')),
      // (8.00.00, the review's cdk-iam-06) the Silver rewrite queue's dead letters, in every build
      'pii-silver-rewrite-dlq': rendered(queueNameOf(processing, 'SilverRewriteDLQ')),
      // the engineering agents' bus (on by default)
      'engineering-dlq': rendered(queueNameOf(processing, 'EngineeringBusDLQ')),
    });
  }, SYNTH_TIMEOUT_MS);

  it('names the processor, the aggregator and every enabled ingestor as Processing / Ingestion do', () => {
    const ingestion = synthIngestionTemplate(discoverPluginIds());
    const processing = synthProcessingTemplate();
    expect(rendered(env().OPS_ALERTS_PROCESSOR_FUNCTION)).toBe(rendered(functionNameOf(processing, 'FeedbackProcessor')));
    expect(rendered(env().OPS_ALERTS_AGGREGATOR_FUNCTION)).toBe(rendered(functionNameOf(processing, 'AggregationProcessor')));
    const ingestors = Object.entries(ingestion.findResources('AWS::Lambda::Function'))
      .filter(([logicalId]) => logicalId.startsWith('Ingestor'))
      .map(([, fn]) => rendered(FunctionSchema.parse(fn).Properties.FunctionName))
      .sort(byCodeUnit);
    expect(ingestors.length).toBeGreaterThan(0);
    expect(rendered(env().OPS_ALERTS_INGESTOR_FUNCTIONS).split(',').sort(byCodeUnit)).toStrictEqual(ingestors);
  }, SYNTH_TIMEOUT_MS);

  it('names the retention worker as Processing does: its Lambda Errors and dropped events join its alarm (8.00.00, G119)', () => {
    expect(rendered(env().OPS_ALERTS_RETENTION_FUNCTION))
      .toBe(rendered(functionNameOf(synthProcessingTemplate(), 'RetentionWorkerRetention')));
  }, SYNTH_TIMEOUT_MS);

  it('never alarms on the board sign-up triggers, whose refusals count as Lambda Errors by design', () => {
    // A refused board sign-up MUST raise (that is how Cognito refuses it), so its Errors metric is not a fault.
    const watched = Object.values(env()).map(rendered).join(',');
    expect(watched).not.toMatch(/voc-board-/);
  });

  it('addresses the Core topic by its name and reserves a voc-alerts prefix for the alarms', () => {
    // formatArn writes partition/region/account literally when the stack has an env.
    expect(rendered(env().OPS_ALERTS_TOPIC_ARN))
      .toMatch(new RegExp(`^arn:(?:<AWS::Partition>|[^:<]+):sns:(?:<AWS::Region>|[^:<]+):(?:<AWS::AccountId>|[^:<]+):${ALARM_TOPIC_BASE_NAME}-<AWS::AccountId>-<AWS::Region>$`));
    expect(rendered(env().OPS_ALERTS_ALARM_PREFIX)).toBe(`${OPS_ALERT_ALARM_BASE_NAME}-<AWS::AccountId>-<AWS::Region>`);
    // Under the topic's publish grant (`alarm:voc-*`), or SNS would refuse every notification.
    expect(OPS_ALERT_ALARM_BASE_NAME.startsWith(ALARM_NAME_PREFIX)).toBe(true);
  });

  it('grants CloudWatch alarm writes only under the alert prefix, the read-only list on alarm:*, and SNS only on the topic', () => {
    const statements = policyStatementsOf(apiTemplateAllPlugins(), 'LogsLambdaRole');
    // cloudwatch:GetMetricData (the failure-queue ages, api-logs-diagnostics.ts) is a metrics read, not an alarm grant.
    const alarmGrants = statements.filter((s) => s.actions.some((action) => action.startsWith('cloudwatch:') && action !== 'cloudwatch:GetMetricData'));
    const byActions = alarmGrants.map((s) => [[...s.actions].sort(byCodeUnit).join(','), rendered(JSON.parse(s.resource))] as const);
    const arn = (name: string) => `^arn:(?:<AWS::Partition>|[^:<]+):cloudwatch:(?:<AWS::Region>|[^:<]+):(?:<AWS::AccountId>|[^:<]+):alarm:${name}$`;
    expect(byActions.map(([actions]) => actions).sort(byCodeUnit))
      .toStrictEqual(['cloudwatch:DeleteAlarms,cloudwatch:PutMetricAlarm', 'cloudwatch:DescribeAlarms']);
    // CloudWatch authorizes DescribeAlarms (a list call) against alarm:*, even with AlarmNamePrefix:
    // a prefix-scoped grant answered AccessDenied live. The writes must stay on the prefix.
    expect(byActions.find(([actions]) => actions.includes('PutMetricAlarm'))?.[1])
      .toMatch(new RegExp(arn(`${OPS_ALERT_ALARM_BASE_NAME}-<AWS::AccountId>-<AWS::Region>-\\*`)));
    expect(byActions.find(([actions]) => actions === 'cloudwatch:DescribeAlarms')?.[1]).toMatch(new RegExp(arn('\\*')));
    const snsGrants = statements.filter((s) => s.actions.some((action) => action.startsWith('sns:')));
    expect(snsGrants.map((s) => [[...s.actions].sort(byCodeUnit), s.resource.includes(`:${ALARM_TOPIC_BASE_NAME}-`), s.resource.includes('*')]))
      .toStrictEqual([[['sns:ListSubscriptionsByTopic', 'sns:Subscribe', 'sns:Unsubscribe'], true, false]]);
  });
});

describe('the email inbox DLQ is watched only when the inbox exists', () => {
  const queuesWith = (context: Record<string, unknown>): string => {
    const stack = new cdk.Stack(new cdk.App({ context }), 'Probe');
    const queues = opsAlertsWiring({ stack, uniqueName: (base) => base, enabledPlugins: [] }).environment.OPS_ALERTS_QUEUES;
    return queues ?? '';
  };

  it('adds email-intake-dlq with -c inboundEmailDomain', () => {
    expect(queuesWith({ inboundEmailDomain: 'voc.example.com' })).toContain('email-intake-dlq=voc-email-intake-dlq');
  });

  it('leaves it out when the inbox is off, and always watches the brief DLQ', () => {
    const queues = queuesWith({});
    expect(queues).not.toContain('email-intake-dlq');
    expect(queues).toContain('briefing-dlq=voc-briefing-dlq');
  });
});

describe("the email intake queue's age alarm's queue (7.597.00): only when the inbox exists", () => {
  const intakeQueueWith = (context: Record<string, unknown>): string | undefined => {
    const stack = new cdk.Stack(new cdk.App({ context }), 'Probe');
    return opsAlertsWiring({ stack, uniqueName: (base) => `${base}-u`, enabledPlugins: [] })
      .environment.OPS_ALERTS_INTAKE_QUEUE;
  };

  it("names the intake queue by the stack's own name with -c inboundEmailDomain", () => {
    expect(intakeQueueWith({ inboundEmailDomain: 'voc.example.com' })).toBe(`${EMAIL_INTAKE_QUEUE_BASE_NAME}-u`);
    // the queue the ingestion stack synthesizes is named from that base, so the alarm never watches a name no
    // queue has (a missing metric reads as not breaching)
    const { ingestion } = synthIngestionStacks([], { inboundEmailDomain: 'voc.example.com' });
    const names = Object.entries(ingestion.findResources('AWS::SQS::Queue'))
      .filter(([id]) => id.startsWith('EmailIntakeQueue'))
      .map(([, queue]) => JSON.stringify(queue.Properties.QueueName));
    expect(names).toHaveLength(1);
    expect(names[0]).toContain(`"${EMAIL_INTAKE_QUEUE_BASE_NAME}-"`);
  }, SYNTH_TIMEOUT_MS);

  it('passes no intake queue when the inbox is off', () => {
    expect(intakeQueueWith({})).toBeUndefined();
  });
});

describe("the API's 4XX share alarm's API (G235 on Y6's G265 alarm)", () => {
  const RestApiSchema = z.object({ Properties: z.object({ Name: z.unknown() }) });

  it('names the REST API the gateway synthesizes, so the alarm never reads a name no API has, and no stage', () => {
    const template = apiTemplateAllPlugins();
    const environment = serviceEnvironment(template, 'voc-logs-api');
    const names = Object.values(template.findResources('AWS::ApiGateway::RestApi'))
      .map((api) => JSON.stringify(RestApiSchema.parse(api).Properties.Name));
    expect(names).toContain(JSON.stringify(environment.OPS_ALERTS_API_NAME));
    expect(environment).not.toHaveProperty('OPS_ALERTS_API_STAGE');
  }, SYNTH_TIMEOUT_MS);
});

describe("the freeze alarm's engineering services (3g3-c, slice 2a; only with the engineering agents)", () => {
  const servicesWith = (context: Record<string, unknown>): string[] => {
    const stack = new cdk.Stack(new cdk.App({ context }), 'Probe');
    const wiring = opsAlertsWiring({ stack, uniqueName: (base) => base, enabledPlugins: [] });
    return (wiring.environment.OPS_ALERTS_FREEZE_SERVICES ?? '').split(',');
  };

  it("sums the board's and the broker's failed freeze reads only when the engineering agents are on", () => {
    // the two functions' Powertools services, as engineering-bus.ts and engineering-broker.ts name them
    expect(servicesWith({ engineeringAgents: true }).filter((service) => service.startsWith('voc-engineering')))
      .toStrictEqual(['voc-engineering-board', 'voc-engineering-broker']);
    expect(servicesWith({}).filter((service) => service.startsWith('voc-engineering')))
      .toStrictEqual(['voc-engineering-board', 'voc-engineering-broker']);
    expect(servicesWith(ENGINEERING_OFF).filter((service) => service.startsWith('voc-engineering'))).toStrictEqual([]);
  });
});

describe('the engineering bus DLQ (only with the engineering agents)', () => {
  const on = { engineeringAgents: true };
  const queuesWith = (context: Record<string, unknown>): string => {
    const stack = new cdk.Stack(new cdk.App({ context }), 'Probe');
    return opsAlertsWiring({ stack, uniqueName: (base) => base, enabledPlugins: [] }).environment.OPS_ALERTS_QUEUES ?? '';
  };
  const engineeringKeyGrants = (context: Record<string, unknown>): Record<string, unknown>[] => {
    const keys = Object.values(synthCoreTemplate(context).findResources('AWS::KMS::Key'));
    return z.array(z.object({ Properties: z.object({ KeyPolicy: z.object({ Statement: z.array(z.record(z.string(), z.unknown())) }) }) }))
      .parse(keys).flatMap((key) => key.Properties.KeyPolicy.Statement).filter((s) => s.Sid === ENGINEERING_DLQ_KEY_SID);
  };

  it('is watched by alerting only when the engineering agents are on (an alarm only once alerting is on)', () => {
    expect(queuesWith(on)).toContain(`engineering-dlq=${ENGINEERING_DLQ_BASE_NAME}`);
    expect(queuesWith({})).toContain(`engineering-dlq=${ENGINEERING_DLQ_BASE_NAME}`);
    expect(queuesWith(ENGINEERING_OFF)).not.toContain('engineering-dlq');
  });

  it('lets EventBridge use the Core key for exactly the queue VocProcessingStack creates, and only with the flag', () => {
    expect(engineeringKeyGrants(ENGINEERING_OFF)).toStrictEqual([]);
    const grant = EventBridgeKeyGrantSchema.parse(itemAt(engineeringKeyGrants(on), 0));
    const queueName = rendered(queueNameOf(synthProcessingTemplate({ context: on }), 'EngineeringBusDLQ'));
    expect({
      actions: [...grant.Action].sort(byCodeUnit), arn: rendered(grant.Condition.StringEquals['kms:EncryptionContext:aws:sqs:arn']),
    }).toStrictEqual({
      actions: ['kms:Decrypt', 'kms:GenerateDataKey'], arn: `arn:aws:sqs:${SYNTH_REGION}:${SYNTH_ACCOUNT}:${queueName}`,
    });
  }, SYNTH_TIMEOUT_MS);
});
