/**
 * E2 (docs/multi-workspace.md, "Email intake per workspace"): the email intake worker routes an email to the workspace
 * whose inbox claims its address. It reads that claim in voc-aggregates (`EMAIL_INBOX#{local}`, its GetItem there)
 * and the workspace's META status (the stack's status read: nothing else of voc-workspaces), and writes a workspace's
 * raw copy under its own `ws/{ws}/raw/email_intake/`.
 */
import { describe, expect, it } from 'vitest';
import { Match } from 'aws-cdk-lib/assertions';

import { WATERMARK_DIRECTORY_PARTITION, WORKSPACE_RAW_EMAIL_PREFIX } from './email-intake';
import { synthIngestionStacks } from '../test-support/ingestion-stack-fixture';

const DOMAIN = 'voc.example.com';

describe('email inbox: a workspace\'s mail (E2)', () => {
  const { ingestion } = synthIngestionStacks([], { inboundEmailDomain: DOMAIN });
  const policies = () => JSON.stringify(ingestion.findResources('AWS::IAM::Policy'));

  it('hands the worker voc-workspaces', () => {
    expect(() => ingestion.hasResourceProperties('AWS::Lambda::Function', {
      Handler: 'email_intake/handler.lambda_handler',
      Environment: { Variables: Match.objectLike({ WORKSPACES_TABLE: Match.anyValue() }) },
    })).not.toThrow();
  });

  it('reads nothing of voc-workspaces but a workspace\'s status: no claim partition there', () => {
    const statements: { Condition?: unknown }[] = Object.values(ingestion.findResources('AWS::IAM::Policy'))
      .flatMap((policy) => policy.Properties.PolicyDocument.Statement);
    expect(JSON.stringify(statements)).not.toContain('INBOX#*"');
    expect(JSON.stringify(statements.filter((s) => JSON.stringify(s.Condition ?? {}).includes('EMAIL_INBOX'))))
      .toBe('[]');
    // (every statement of the worker's on voc-workspaces is the status read, held to its key and status attributes)
    const worker = Object.values(ingestion.findResources('AWS::IAM::Policy'))
      .filter((policy) => JSON.stringify(policy.Properties.Roles).includes('EmailIntakeRole'))
      .flatMap((policy): { Resource?: unknown; Condition?: unknown }[] => policy.Properties.PolicyDocument.Statement)
      .filter((s) => JSON.stringify(s.Resource).includes('Workspaces'));
    expect(worker.length).toBeGreaterThan(0);
    expect(worker.filter((s) => !JSON.stringify(s.Condition ?? {}).includes('dynamodb:Attributes'))).toStrictEqual([]);
  });

  it('puts a workspace\'s watermark directory rows, and nothing else, with PutItem on voc-aggregates', () => {
    expect(() => ingestion.hasResourceProperties('AWS::IAM::Policy', {
      PolicyDocument: { Statement: Match.arrayWith([Match.objectLike({
        Action: 'dynamodb:PutItem',
        Condition: { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': [WATERMARK_DIRECTORY_PARTITION] } },
      })]) },
    })).not.toThrow();
    expect(WATERMARK_DIRECTORY_PARTITION).toBe('WS#*#WATERMARK_KEYS');
  });

  it('puts a workspace\'s raw copy under its own ws/*/raw/email_intake/ prefix', () => {
    expect(WORKSPACE_RAW_EMAIL_PREFIX).toBe('ws/*/raw/email_intake/');
    expect(policies()).toContain(`/${WORKSPACE_RAW_EMAIL_PREFIX}*`);
  });
});
