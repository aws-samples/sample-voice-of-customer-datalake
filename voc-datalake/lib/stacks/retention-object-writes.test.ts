/**
 * (8.00.00) voc-retention's object writes in a second inline policy of its role (lib/stacks/retention-object-writes.ts):
 * every S3 write the worker holds and nothing else, attached to that role alone; the role's default policy keeps its
 * table deletes and audit puts and no S3 write; neither is split by CDK (processing-stack-retention.test.ts holds the
 * two together under IAM's 10,240-character inline quota).
 */
import { beforeAll, describe, expect, it } from 'vitest';
import type { Template } from 'aws-cdk-lib/assertions';

import { IamPolicySchema, statementActions } from '../test-support/iam-statements';
import { synthProcessingTemplate } from '../test-support/processing-stack-fixture';
import { SYNTH_TIMEOUT_MS } from '../test-support/synth-app';
import { findWorkerFunction } from '../test-support/worker-function';
import { byCodeUnit } from '../utils/compare';

let template: Template;
beforeAll(() => { template = synthProcessingTemplate({ withIndexes: true }); }, SYNTH_TIMEOUT_MS);

/** The S3 actions that write: deletes, version deletes, puts and an upload's abort. */
const S3_WRITE = /^s3:(?:Delete|Put|Abort)/;

const role = () => findWorkerFunction(template, 'voc-retention-').Role['Fn::GetAtt'][0];
/** The role's inline policies whose logical id is the role's (its hash aside) and `suffix`. */
const inline = (suffix: string) => {
  const prefix = `${role().replace(/[0-9A-F]{8}$/, '')}${suffix}`;
  return Object.entries(template.findResources('AWS::IAM::Policy')).filter(([id]) => id.startsWith(prefix))
    .map(([, resource]) => IamPolicySchema.parse(resource).Properties);
};

describe('voc-retention\'s object writes', () => {
  it('are one inline policy of the retention role alone', () => {
    const policies = inline('ObjectWritesPolicy');
    expect(policies).toHaveLength(1);
    expect(policies[0]?.Roles).toStrictEqual([{ Ref: role() }]);
  });

  it('hold every S3 write of the role and nothing else, each an Allow', () => {
    const statements = inline('ObjectWritesPolicy').flatMap((policy) => policy.PolicyDocument.Statement);
    expect(statements.filter((statement) => (statement.Effect ?? 'Allow') !== 'Allow')).toStrictEqual([]);
    expect(statements.flatMap(statementActions).filter((action) => !S3_WRITE.test(action))).toStrictEqual([]);
    expect([...new Set(statements.flatMap(statementActions))].sort(byCodeUnit)).toStrictEqual([
      's3:AbortMultipartUpload', 's3:DeleteObject', 's3:DeleteObjectVersion', 's3:PutObject']);
  });

  it('leave no S3 write in the role\'s default policy', () => {
    const statements = inline('DefaultPolicy').flatMap((policy) => policy.PolicyDocument.Statement);
    expect(statements.length).toBeGreaterThan(0);
    expect(statements.flatMap(statementActions).filter((action) => S3_WRITE.test(action))).toStrictEqual([]);
  });
});
