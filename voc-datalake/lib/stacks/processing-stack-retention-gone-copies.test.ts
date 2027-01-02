/**
 * voc-retention's `erase_gone_copies` mode (the owner's item 1 of 12-15, lambda/jobs/retention/gone_copies.py): its
 * one new grant, a GetItem of M3's records of the gone sources in a workspace's partitions of voc-workspaces, read
 * only, those attributes only, never a Query, in the worker's migration policy (its own file, so the other retention
 * tests' registered digests stay).
 */
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { beforeAll, describe, expect, it } from 'vitest';
import type { Template } from 'aws-cdk-lib/assertions';

import { synthProcessingTemplate } from '../test-support/processing-stack-fixture';
import { IamPolicySchema, isAttachedToRole } from '../test-support/iam-statements';
import { findWorkerFunction } from '../test-support/worker-function';
import { GONE_RECORD_ATTRIBUTES } from '../utils/workspace-resolution-grants';
import { SYNTH_TIMEOUT_MS } from '../test-support/synth-app';

let template: Template;
beforeAll(() => { template = synthProcessingTemplate({ withIndexes: true }); }, SYNTH_TIMEOUT_MS);

/** The statements of the role's managed policies that read M3's records (by their sid). */
function recordReads(synthesized: Template, role: string) {
  const managed = Object.values(synthesized.findResources('AWS::IAM::ManagedPolicy'))
    .map((resource) => IamPolicySchema.parse(resource).Properties)
    .filter((policy) => isAttachedToRole(policy, role));
  return managed.flatMap((policy) => policy.PolicyDocument.Statement)
    .filter((statement) => statement.Sid === 'ReadGoneCopiesRecords');
}

describe('the retention worker\'s erase_gone_copies', () => {
  it('reads M3\'s records by their keys in a workspace\'s partitions, those attributes only, never a Query', () => {
    const role = findWorkerFunction(template, 'voc-retention-').Role['Fn::GetAtt'][0];
    const statements = recordReads(template, role);
    expect(statements.map((statement) => [statement.Effect, statement.Action, statement.Condition])).toStrictEqual([[
      'Allow', 'dynamodb:GetItem', {
        'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': [`WS#ws_${'?'.repeat(26)}`] },
        'ForAllValues:StringEquals': { 'dynamodb:Attributes': ['pk', 'sk', 'gone', 'parts', 'pages'] },
        StringEqualsIfExists: { 'dynamodb:Select': 'SPECIFIC_ATTRIBUTES' },
        Null: { 'dynamodb:Attributes': 'false' },
      }]]);
  });

  it('names the attributes the mode projects (LOCKSTEP with gone_copies.py RECORD_ATTRIBUTES)', () => {
    const source = readFileSync(join(__dirname, '..', '..', 'lambda', 'jobs', 'retention', 'gone_copies.py'), 'utf8');
    const line = /^RECORD_ATTRIBUTES: Final = \(([^)]*)\)$/m.exec(source);
    const names = (line?.[1] ?? '').split(',').map((name) => name.trim().replaceAll("'", ''));
    expect(names).toStrictEqual([...GONE_RECORD_ATTRIBUTES]);
  });
});
