/**
 * E3 (docs/multi-workspace.md, "Email intake per workspace"): the email intake worker routes on SES's envelope
 * recipients, so the rule's S3 action publishes SES's receipt notification (which names them) to the intake topic,
 * delivered raw to the intake queue in place of the S3 event (which names none). Only this rule may publish to the
 * topic, only this topic may send to the queue, and the platform key serves each only for them.
 */
import { describe, expect, it } from 'vitest';
import { Match } from 'aws-cdk-lib/assertions';

import { synthIngestionStacks } from '../test-support/ingestion-stack-fixture';

const DOMAIN = 'voc.example.com';
const RULE = ':receipt-rule-set/ActiveRuleSet:receipt-rule/';

interface Statement {
  Sid?: string;
  Effect?: string;
  Principal?: { Service?: string; AWS?: string };
  Action: string | string[];
  Condition?: Record<string, Record<string, unknown>>;
}

describe('email inbox: routed on the envelope (E3)', () => {
  const { ingestion, deps } = synthIngestionStacks([], { inboundEmailDomain: DOMAIN, inboundEmailRuleSet: 'ActiveRuleSet' });
  const idOf = (type: string, prefix: string): string[] =>
    Object.keys(ingestion.findResources(type)).filter((id) => id.startsWith(prefix));
  const topicId = idOf('AWS::SNS::Topic', 'EmailIntakeTopic')[0] ?? 'no-topic';
  const queueId = idOf('AWS::SQS::Queue', 'EmailIntakeQueue')[0] ?? 'no-queue';
  const keyStatement = (sid: string): Statement | undefined => Object.values(deps.findResources('AWS::KMS::Key'))
    .flatMap((key): Statement[] => key.Properties.KeyPolicy.Statement)
    .find((candidate) => candidate.Sid === sid);
  const topicPolicies = ingestion.findResources('AWS::SNS::TopicPolicy');
  const sesPublish = Object.values(topicPolicies)
    .flatMap((policy): Statement[] => policy.Properties.PolicyDocument.Statement)
    .filter((statement) => statement.Principal?.Service === 'ses.amazonaws.com');

  it('has one intake topic, named like the queue and encrypted with the platform key', () => {
    expect(idOf('AWS::SNS::Topic', 'EmailIntakeTopic')).toHaveLength(1);
    const topic = ingestion.findResources('AWS::SNS::Topic')[topicId];
    expect(JSON.stringify(topic?.Properties.TopicName)).toContain('voc-email-intake');
    expect(topic?.Properties.KmsMasterKeyId).toBeDefined();
  });

  it('publishes each email\'s receipt notification to the intake topic from the rule\'s S3 action', () => {
    expect(() => ingestion.hasResourceProperties('AWS::SES::ReceiptRule', {
      Rule: Match.objectLike({
        Actions: [{ S3Action: Match.objectLike({ ObjectKeyPrefix: 'inbound/', TopicArn: { Ref: topicId } }) }],
      }),
    })).not.toThrow();
  });

  it('lets only this rule publish to the topic', () => {
    expect(sesPublish).toHaveLength(1);
    expect(sesPublish[0]?.Action).toBe('sns:Publish');
    expect(sesPublish[0]?.Condition?.StringEquals).toStrictEqual({ 'aws:SourceAccount': { Ref: 'AWS::AccountId' } });
    expect(JSON.stringify(sesPublish[0]?.Condition?.ArnLike)).toContain(RULE);
  });

  it('creates the rule after the topic policy and the subscription', () => {
    const rules = Object.values(ingestion.findResources('AWS::SES::ReceiptRule'));
    expect(rules).toHaveLength(1);
    expect(rules[0]?.DependsOn).toStrictEqual(expect.arrayContaining(Object.keys(topicPolicies)));
    expect(rules[0]?.DependsOn).toStrictEqual(expect.arrayContaining(idOf('AWS::SNS::Subscription', 'EmailIntakeSubscription')));
  });

  it('delivers the notification raw to the intake queue, which only the topic may send to', () => {
    expect(() => ingestion.hasResourceProperties('AWS::SNS::Subscription', {
      Protocol: 'sqs', RawMessageDelivery: true, TopicArn: { Ref: topicId }, Endpoint: { 'Fn::GetAtt': [queueId, 'Arn'] },
    })).not.toThrow();
    expect(() => ingestion.hasResourceProperties('AWS::SQS::QueuePolicy', {
      Queues: [{ Ref: queueId }],
      PolicyDocument: { Statement: Match.arrayWith([Match.objectLike({
        Principal: { Service: 'sns.amazonaws.com' }, Action: 'sqs:SendMessage',
        Condition: { ArnEquals: { 'aws:SourceArn': { Ref: topicId } } },
      })]) },
    })).not.toThrow();
  });

  it('sends a delivery the topic cannot make to the alarmed intake DLQ', () => {
    const dlqId = idOf('AWS::SQS::Queue', 'EmailIntakeDLQ')[0] ?? 'no-dlq';
    expect(() => ingestion.hasResourceProperties('AWS::SNS::Subscription', {
      TopicArn: { Ref: topicId }, RedrivePolicy: { deadLetterTargetArn: { 'Fn::GetAtt': [dlqId, 'Arn'] } },
    })).not.toThrow();
    const context = keyStatement('InboundEmailTopicDeliversToTheIntakeQueue')?.Condition?.StringEquals?.['kms:EncryptionContext:aws:sqs:arn'];
    expect(JSON.stringify(context)).toContain('voc-email-intake-dlq');
  });

  it('no longer queues the S3 event, which names no envelope', () => {
    expect(Object.keys(ingestion.findResources('Custom::S3BucketNotifications'))).toHaveLength(0);
  });

  it('lets S3 neither send to the queue nor use the platform key for it: the cut-over statements went in 8.00.00', () => {
    const queueStatements = Object.values(ingestion.findResources('AWS::SQS::QueuePolicy'))
      .filter((policy) => JSON.stringify(policy.Properties.Queues).includes(queueId))
      .flatMap((policy): Statement[] => policy.Properties.PolicyDocument.Statement);
    expect(queueStatements.length).toBeGreaterThan(0);
    expect(queueStatements.filter((statement) => JSON.stringify(statement.Principal).includes('s3.amazonaws.com')))
      .toStrictEqual([]);
    expect(keyStatement('InboundEmailS3NotifiesTheIntakeQueue')).toBeUndefined();
  });

  it('denies a publish to the topic from anything but this rule', () => {
    const statements = Object.values(topicPolicies)
      .flatMap((policy): Statement[] => policy.Properties.PolicyDocument.Statement);
    const deny = statements.find((statement) => statement.Sid === 'OnlyThisRulePublishes');
    expect(deny?.Effect).toBe('Deny');
    expect([deny?.Principal, deny?.Action]).toStrictEqual([{ AWS: '*' }, 'sns:Publish']);
    expect(JSON.stringify(deny?.Condition?.ArnNotLike?.['aws:SourceArn'])).toContain(RULE);
  });

  it('lets SES use the platform key for the topic only from this rule', () => {
    const statement = keyStatement('InboundEmailSesPublishesTheIntakeTopic');
    expect(statement?.Principal?.Service).toBe('ses.amazonaws.com');
    expect(statement?.Condition?.StringEquals).toStrictEqual({ 'aws:SourceAccount': { Ref: 'AWS::AccountId' } });
    expect(JSON.stringify(statement?.Condition?.ArnLike)).toContain(RULE);
  });

  it('lets SNS use the platform key only for this queue', () => {
    const statement = keyStatement('InboundEmailTopicDeliversToTheIntakeQueue');
    expect(statement?.Principal?.Service).toBe('sns.amazonaws.com');
    expect(statement?.Condition?.StringEquals?.['aws:SourceAccount']).toStrictEqual({ Ref: 'AWS::AccountId' });
    expect(JSON.stringify(statement?.Condition?.StringEquals?.['kms:EncryptionContext:aws:sqs:arn']))
      .toContain('voc-email-intake');
  });

  it('lets SNS use the platform key only from this topic', () => {
    const source = JSON.stringify(keyStatement('InboundEmailTopicDeliversToTheIntakeQueue')?.Condition?.ArnLike?.['aws:SourceArn']);
    expect(source).toContain(':sns:');
    expect(source).toContain('voc-email-intake');
  });
});
