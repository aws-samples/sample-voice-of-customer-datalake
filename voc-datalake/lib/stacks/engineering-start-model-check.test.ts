/**
 * voc-engineering-start and the model check: a run's start reads the check's row alone (one GetItem on voc-aggregates,
 * its partition `SETTINGS#model_check`, and the table's name in the start's environment), and the supervisor reads no
 * check at all (no aggregates table in its environment or its role): a run keeps the model its start chose
 * (lambda/engineering/runtime/model_check_start.py).
 */
import { Match } from 'aws-cdk-lib/assertions';
import { describe, expect, it } from 'vitest';

import { EnvSchema, count, engineeringOnStack, policyText } from '../test-support/engineering-runtime-fixture';

describe('the model check at an engineering run\'s start', () => {
  const on = engineeringOnStack();

  /** A function's environment's variable names, by its name. */
  const envOf = (functionName: string): string[] => Object.keys(EnvSchema.parse(Object.values(
    on.template.findResources('AWS::Lambda::Function', { Properties: { FunctionName: functionName } }))[0]
    ?.Properties?.Environment).Variables);

  it('lets a start read the check\'s row alone: one GetItem on its partition', () => {
    expect(count(on.template, 'AWS::IAM::Policy', {
      Roles: Match.arrayWith([{ Ref: Match.stringLikeRegexp('EngineeringStartRole') }]),
      PolicyDocument: { Statement: Match.arrayWith([Match.objectLike({
        Sid: 'StartReadsTheModelCheck', Action: 'dynamodb:GetItem',
        Resource: { 'Fn::GetAtt': [Match.stringLikeRegexp('^Aggregates'), 'Arn'] },
        Condition: { 'ForAllValues:StringEquals': { 'dynamodb:LeadingKeys': ['SETTINGS#model_check'] } } })]) },
    })).toBe(1);
  });

  it('names the table to the start alone: the supervisor reads no check, in its environment or its role', () => {
    expect([envOf('voc-engineering-start').includes('AGGREGATES_TABLE'),
      envOf('voc-engineering-runtime').includes('AGGREGATES_TABLE'),
      /Aggregates/.test(policyText(on.template, 'EngineeringSupervisorRole'))]).toStrictEqual([true, false, false]);
  });
});
