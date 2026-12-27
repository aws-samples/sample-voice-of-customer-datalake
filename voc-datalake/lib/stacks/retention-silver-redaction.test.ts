/**
 * (8.00.00, the owner's decision of 2026-12-27) The grants of a passed `pii_check` recheck's Silver rewrite
 * (lambda/shared/pii_silver_rewrite.py, lambda/jobs/retention/silver_redaction.py): the processor may invoke
 * voc-retention alone, by name, and is told its name; voc-retention may put only under the Silver prefixes (a new,
 * redacted version, If-None-Match), from its listings policy (no new managed policy: the role's quota of ten, held in
 * both builds by retention-layout-backfills.test.ts, and each policy's 6,144 characters, by
 * processing-stack-retention.test.ts), and its other puts stay the whole files' alone.
 */
import { beforeAll, describe, expect, it } from 'vitest';
import type { Template } from 'aws-cdk-lib/assertions';

import { recordAt } from '../test-support/guards';
import { IamPolicySchema, roleStatements, statementActions } from '../test-support/iam-statements';
import type { IamStatement } from '../test-support/iam-statements';
import { synthProcessingTemplate } from '../test-support/processing-stack-fixture';
import { SYNTH_TIMEOUT_MS } from '../test-support/synth-app';

const WORKSPACE_SILVER = `ws/ws_${'?'.repeat(26)}/silver/*`;

let template: Template;
beforeAll(() => {
  template = synthProcessingTemplate({ withIndexes: true });
}, SYNTH_TIMEOUT_MS);

/** Every statement of the retention worker's policies of `type`, with the logical id of its policy. */
function workerStatements(type: 'AWS::IAM::Policy' | 'AWS::IAM::ManagedPolicy'): { policy: string; statement: IamStatement }[] {
  return Object.entries(template.findResources(type)).filter(([id]) => id.startsWith('RetentionWorker'))
    .flatMap(([policy, resource]) => IamPolicySchema.parse(resource).Properties.PolicyDocument.Statement
      .map((statement) => ({ policy, statement })));
}

/** The key part of each resource, after the bucket's ARN. */
const keysOf = (statement: IamStatement) => [statement.Resource].flat()
  .map((resource) => /"(\/[^"]*)"\]\]\}$/.exec(JSON.stringify(resource))?.[1] ?? JSON.stringify(resource));

describe('the pending window\'s Silver rewrite', () => {
  it('lets the processor invoke voc-retention alone, by name, and tells it the name', () => {
    const invokes = roleStatements(template, 'ProcessingLambdaRole', { byIdPrefix: true })
      .filter((s) => s.actions.includes('lambda:InvokeFunction'));
    expect(invokes.map((s) => s.actions)).toStrictEqual([['lambda:InvokeFunction']]);
    expect(invokes[0]?.resource).toContain('voc-retention');
    expect(invokes[0]?.resource).not.toContain('*');
    const environment = Object.values(template.findResources('AWS::Lambda::Function'))
      .map((fn) => recordAt(fn, 'Properties', 'Environment', 'Variables'))
      .find((vars) => vars?.POWERTOOLS_SERVICE_NAME === 'voc-processor');
    expect(String(environment?.RETENTION_FUNCTION)).toContain('voc-retention');
  });

  it('lets voc-retention put only under the Silver prefixes, from its listings policy', () => {
    const silverPuts = [...workerStatements('AWS::IAM::Policy'), ...workerStatements('AWS::IAM::ManagedPolicy')]
      .filter(({ statement }) => statement.Effect === 'Allow' && statementActions(statement).includes('s3:PutObject')
        && JSON.stringify(statement.Resource).includes('silver/'));
    expect(silverPuts.map(({ policy, statement }) => [policy.startsWith('RetentionWorkerRetentionListingsPolicy'),
      statement.Sid, statementActions(statement), keysOf(statement)])).toStrictEqual([
      [true, 'RedactSilverVersions', ['s3:PutObject'], ['/silver/*', `/${WORKSPACE_SILVER}`]],
    ]);
  });

  it('keeps its other puts on the whole files alone: none reaches raw/ itself or every workspace', () => {
    const puts = [...workerStatements('AWS::IAM::Policy'), ...workerStatements('AWS::IAM::ManagedPolicy')]
      .filter(({ statement }) => statement.Effect === 'Allow' && statementActions(statement).includes('s3:PutObject'))
      .flatMap(({ statement }) => keysOf(statement));
    expect(puts).not.toContain('/raw/*');
    expect(puts.filter((key) => key.startsWith('/ws/*'))).toStrictEqual([]);
  });
});
