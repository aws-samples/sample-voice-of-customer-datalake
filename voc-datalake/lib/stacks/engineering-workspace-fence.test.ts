/**
 * The engineering writers' fence (8.00.00, W7d; lambda/engineering/workspace_fence.py): the board API, the broker, the
 * runtime, the start function and (G155) the learning loop's writer each read a workspace's META status before they write (`grantWorkspaceStatusRead`,
 * the one GetItem every writer of a workspace's data makes) and are told voc-workspaces.
 */
import type { Template } from 'aws-cdk-lib/assertions';
import { beforeAll, describe, expect, it } from 'vitest';

import { IamPolicySchema, isAttachedToRole, statementActions, WORKSPACE_STATUS_READ_CONDITION } from '../test-support/iam-statements';
import { synthProcessingTemplate } from '../test-support/processing-stack-fixture';
import { SYNTH_TIMEOUT_MS } from '../test-support/synth-app';
import { findWorkerFunction } from '../test-support/worker-function';

const WRITERS = ['voc-engineering-board', 'voc-engineering-broker', 'voc-engineering-runtime', 'voc-engineering-start',
  // (8.00.00, G155) the learning loop's writer
  'voc-engineering-proposals'];

describe('the engineering writers\' fence', { timeout: SYNTH_TIMEOUT_MS }, () => {
  let template: Template;
  beforeAll(() => {
    template = synthProcessingTemplate({ withIndexes: true, context: { engineeringAgents: true } });
  }, SYNTH_TIMEOUT_MS);

  it.each(WRITERS)('%s reads a workspace\'s META status, and only that, of voc-workspaces', (name) => {
    const fn = findWorkerFunction(template, `${name}-`);
    const role = String(fn.Role['Fn::GetAtt'][0]);
    // (its inline policy and the managed ones CDK moves its statements to)
    const status = [...Object.values(template.findResources('AWS::IAM::Policy')),
      ...Object.values(template.findResources('AWS::IAM::ManagedPolicy'))]
      .map((resource) => IamPolicySchema.parse(resource).Properties).filter((policy) => isAttachedToRole(policy, role))
      .flatMap((policy) => policy.PolicyDocument.Statement)
      .filter((s) => JSON.stringify(s.Condition ?? {}).includes('["pk","sk","status"]'));
    expect(status.map((s) => ({ actions: statementActions(s), condition: s.Condition }))).toStrictEqual([
      { actions: ['dynamodb:GetItem'], condition: WORKSPACE_STATUS_READ_CONDITION }]);
    expect(fn.Environment.Variables).toHaveProperty('WORKSPACES_TABLE');
  });
});
