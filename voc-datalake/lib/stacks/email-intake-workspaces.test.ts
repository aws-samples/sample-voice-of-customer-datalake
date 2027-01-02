/**
 * E2 (docs/multi-workspace.md, "Email intake per workspace"): the email intake worker routes an email to the workspace
 * whose inbox claims its address. It reads that claim in voc-aggregates (`EMAIL_INBOX#{local}`, its GetItem there)
 * and the workspace's META status (the stack's status read: nothing else of voc-workspaces), and writes a workspace's
 * raw copy under its own `ws/{ws}/raw/email_intake/`. Since 7.586.00 (the route split's slice C3) it reads the
 * migration's freeze row and the cut-over's mark too: once moved, the deployment's aliases are default's.
 */
import { describe, expect, it } from 'vitest';
import { Match } from 'aws-cdk-lib/assertions';

import { SENDER_DIRECTORY_PARTITION, WATERMARK_DIRECTORY_PARTITION, WORKSPACE_RAW_EMAIL_PREFIX } from './email-intake';
import {
  MIGRATION_FREEZE_READ_CONDITION, MIGRATION_MARK_READ_CONDITION, WORKSPACE_STATUS_READ_CONDITION,
} from '../test-support/iam-statements';
import { synthIngestionStacks } from '../test-support/ingestion-stack-fixture';
import { byCodeUnit } from '../utils/compare';

const DOMAIN = 'voc.example.com';

describe('email inbox: a workspace\'s mail (E2)', () => {
  const { ingestion } = synthIngestionStacks([], { inboundEmailDomain: DOMAIN });
  const policies = () => JSON.stringify(ingestion.findResources('AWS::IAM::Policy'));
  /** The worker's own statements on voc-workspaces. */
  const onWorkspaces = () => Object.values(ingestion.findResources('AWS::IAM::Policy'))
    .filter((policy) => JSON.stringify(policy.Properties.Roles).includes('EmailIntakeRole'))
    .flatMap((policy): { Action?: unknown; Resource?: unknown; Condition?: unknown }[] =>
      policy.Properties.PolicyDocument.Statement)
    .filter((s) => JSON.stringify(s.Resource).includes('Workspaces'));

  it('hands the worker voc-workspaces', () => {
    expect(() => ingestion.hasResourceProperties('AWS::Lambda::Function', {
      Handler: 'email_intake/handler.lambda_handler',
      Environment: { Variables: Match.objectLike({ WORKSPACES_TABLE: Match.anyValue() }) },
    })).not.toThrow();
  });

  it('reads no claim partition of voc-workspaces, every read there held to its attributes', () => {
    const statements: { Condition?: unknown }[] = Object.values(ingestion.findResources('AWS::IAM::Policy'))
      .flatMap((policy) => policy.Properties.PolicyDocument.Statement);
    expect(JSON.stringify(statements)).not.toContain('INBOX#*"');
    expect(JSON.stringify(statements.filter((s) => JSON.stringify(s.Condition ?? {}).includes('EMAIL_INBOX'))))
      .toBe('[]');
    // (every statement of the worker's on voc-workspaces is an attribute-held read)
    const worker = onWorkspaces();
    expect(worker.length).toBeGreaterThan(0);
    expect(worker.filter((s) => !JSON.stringify(s.Condition ?? {}).includes('dynamodb:Attributes'))).toStrictEqual([]);
  });

  it('reads of voc-workspaces a workspace\'s status, the migration\'s freeze row and the cut-over\'s mark only', () => {
    // 7.586.00 (the route split's slice C3): once moved, email to the deployment's aliases is default's, told from
    // the freeze row's keys and the mark's keys and migrated_to, then default's META status
    // (lambda/shared/workspace_routing.py `route_marked`).
    expect(onWorkspaces().map((s) => ({ action: s.Action, condition: JSON.stringify(s.Condition) }))
      .sort((a, b) => byCodeUnit(a.condition, b.condition))).toStrictEqual([
      WORKSPACE_STATUS_READ_CONDITION, MIGRATION_FREEZE_READ_CONDITION, MIGRATION_MARK_READ_CONDITION,
    ].map((condition) => ({ action: 'dynamodb:GetItem', condition: JSON.stringify(condition) }))
      .sort((a, b) => byCodeUnit(a.condition, b.condition)));
  });

  it('puts a workspace\'s watermark directory rows and its senders\' listing rows, and nothing else, with PutItem on voc-aggregates', () => {
    expect(() => ingestion.hasResourceProperties('AWS::IAM::Policy', {
      PolicyDocument: { Statement: Match.arrayWith([Match.objectLike({
        Action: 'dynamodb:PutItem',
        Condition: { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': [
          WATERMARK_DIRECTORY_PARTITION, SENDER_DIRECTORY_PARTITION] } },
      })]) },
    })).not.toThrow();
    expect([WATERMARK_DIRECTORY_PARTITION, SENDER_DIRECTORY_PARTITION]).toStrictEqual([
      `WS#ws_${'?'.repeat(26)}#WATERMARK_KEYS`, `WS#ws_${'?'.repeat(26)}#EMAIL_SENDER_KEYS`]);
  });

  it('puts a workspace\'s raw copy under its own ws/{one id}/raw/email_intake/ prefix, never ws/*', () => {
    // G16 (8.00.00): `ws/*/raw/…`'s `*` crosses `/`, so it reached any prefix ending in `/raw/email_intake/`.
    expect(WORKSPACE_RAW_EMAIL_PREFIX).toBe(`ws/ws_${'?'.repeat(26)}/raw/email_intake/`);
    expect(policies()).toContain(`/${WORKSPACE_RAW_EMAIL_PREFIX}*`);
    const intake = JSON.stringify(Object.values(ingestion.findResources('AWS::IAM::Policy'))
      .filter((policy) => JSON.stringify(policy.Properties.Roles).includes('EmailIntakeRole')));
    expect(intake).not.toContain('/ws/*/');
  });
});
