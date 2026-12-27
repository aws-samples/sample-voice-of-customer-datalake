/**
 * The quarantine's grants (8.00.00, G210; TENETS.md D5; lambda/shared/quarantine.py, lambda/jobs/retention/
 * quarantine.py; lib/stacks/retention-quarantine.ts): the retention worker lists versions and reads only in the two
 * places, in its listings policy, and deletes only there, in its own inline policy; the places are the Python's.
 */
import { readFileSync } from 'node:fs';
import { join } from 'node:path';

import { beforeAll, describe, expect, it } from 'vitest';
import type { Template } from 'aws-cdk-lib/assertions';

import { synthProcessingTemplate } from '../test-support/processing-stack-fixture';
import { IamPolicySchema, statementActions } from '../test-support/iam-statements';
import type { IamStatement } from '../test-support/iam-statements';
import { QUARANTINE_PLACES } from './retention-quarantine';
import { SYNTH_TIMEOUT_MS } from '../test-support/synth-app';

const WORKSPACE_PLACE = `ws/ws_${'?'.repeat(26)}/quarantine/`;
const PYTHON = readFileSync(join(__dirname, '..', '..', 'lambda', 'shared', 'quarantine.py'), 'utf-8');

let template: Template;
beforeAll(() => {
  template = synthProcessingTemplate({ withIndexes: true });
}, SYNTH_TIMEOUT_MS);

/** Every statement of the worker's policies, by the policy's kind (its role's inline one, its managed ones). */
function workerStatements(type: 'AWS::IAM::Policy' | 'AWS::IAM::ManagedPolicy'): IamStatement[] {
  return Object.entries(template.findResources(type)).filter(([id]) => id.startsWith('RetentionWorker'))
    .flatMap(([, resource]) => IamPolicySchema.parse(resource).Properties.PolicyDocument.Statement);
}

const quarantineOf = (statements: IamStatement[]) => statements.filter((statement) =>
  JSON.stringify(statement).includes('quarantine/'));
/** The key part of each resource, after the bucket's ARN. */
const keysOf = (statement: IamStatement) => [statement.Resource].flat()
  .map((resource) => /"(\/[^"]*)"\]\]\}$/.exec(JSON.stringify(resource))?.[1] ?? JSON.stringify(resource));

describe('the quarantine\'s grants on the retention worker', () => {
  it('names the two places the Python writes and lists (LOCKSTEP with lambda/shared/quarantine.py)', () => {
    expect(QUARANTINE_PLACES).toStrictEqual(['quarantine/', WORKSPACE_PLACE]);
    expect(PYTHON).toContain("QUARANTINE_PREFIX: Final = 'quarantine/'");
    expect(PYTHON).toContain("QUARANTINE_TIER: Final = 'quarantine'");
  });

  it('lists versions only under the two places and reads only there, in the listings policy', () => {
    const managed = quarantineOf(workerStatements('AWS::IAM::ManagedPolicy'));
    expect(managed.map((statement) => [statement.Sid, statementActions(statement)])).toStrictEqual([
      ['ListQuarantine', ['s3:ListBucketVersions']],
      ['ReadQuarantine', ['s3:GetObject', 's3:GetObjectVersion']],
    ]);
    expect(managed[0]?.Condition).toStrictEqual({ StringLike: { 's3:prefix': ['quarantine/*', `${WORKSPACE_PLACE}*`] } });
    expect(managed[1] && keysOf(managed[1])).toStrictEqual(['/quarantine/*', `/${WORKSPACE_PLACE}*`]);
  });

  it('deletes only in the two places, in the role\'s own inline policy, and writes nothing there', () => {
    const inline = quarantineOf(workerStatements('AWS::IAM::Policy'));
    expect(inline.map((statement) => [statementActions(statement), keysOf(statement)])).toStrictEqual([
      [['s3:DeleteObject', 's3:DeleteObjectVersion'], ['/quarantine/*', `/${WORKSPACE_PLACE}*`]],
    ]);
    const every = JSON.stringify(quarantineOf([...workerStatements('AWS::IAM::Policy'),
      ...workerStatements('AWS::IAM::ManagedPolicy')]));
    expect(every).not.toMatch(/s3:PutObject|s3:CopyObject|ws\/\*\//);
  });
});
