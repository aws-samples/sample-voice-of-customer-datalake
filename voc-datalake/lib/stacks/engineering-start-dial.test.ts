/**
 * (8.00.00, G173) voc-engineering-start and the way of working: a run's start reads the starter's way of working
 * (lambda/engineering/runtime/handler.py `_start_dial`, through connectors/dial.py) for the run's META, which its
 * conductor follows (flow/dial_steps.py). One GetItem on voc-aggregates, in the people's flag partitions alone and of
 * the row's `mode` alone, as the broker's own statement; the supervisor reads none.
 */
import { Match } from 'aws-cdk-lib/assertions';
import { describe, expect, it } from 'vitest';

import { count, engineeringOnStack, policyText } from '../test-support/engineering-runtime-fixture';

describe('the way of working at an engineering run\'s start', () => {
  const on = engineeringOnStack();

  it('lets a start read the starter\'s mode alone, in the people\'s flag partitions', () => {
    expect(count(on.template, 'AWS::IAM::Policy', {
      Roles: Match.arrayWith([{ Ref: Match.stringLikeRegexp('EngineeringStartRole') }]),
      PolicyDocument: { Statement: Match.arrayWith([Match.objectLike({
        Sid: 'StartReadsTheWayOfWorking', Action: 'dynamodb:GetItem',
        Resource: { 'Fn::GetAtt': [Match.stringLikeRegexp('^Aggregates'), 'Arn'] },
        Condition: {
          'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': ['USERFLAGS#*'] },
          'ForAllValues:StringEquals': { 'dynamodb:Attributes': ['pk', 'sk', 'mode'] },
          StringEqualsIfExists: { 'dynamodb:Select': 'SPECIFIC_ATTRIBUTES' },
        } })]) },
    })).toBe(1);
  });

  it('gives the supervisor no read of anyone\'s way of working', () => {
    expect(policyText(on.template, 'EngineeringSupervisorRole')).not.toContain('USERFLAGS#');
  });
});
