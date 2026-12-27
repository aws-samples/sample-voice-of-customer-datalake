/**
 * The coach's benchmark step's grants on the runtime's role (8.00.00, G249 and G251; engineering-benchmark-grants.ts):
 * the request's create-only put under the runs' `_bench/` keys, the session's scorecards read under its own agent keys,
 * and a connection's own cases read on their partitions alone; nothing for any other role, no delete.
 */
import { Match } from 'aws-cdk-lib/assertions';
import { describe, expect, it } from 'vitest';

import { policiesWithStatement, processingSynths } from '../test-support/engineering-template';

const template = processingSynths({ on: { engineeringAgents: true } });
const RUNTIME = 'EngineeringSupervisorRole';

/** The runtime's policies holding `statement` (its fields matched as given, its resources by their text). */
const holding = (role: string, statement: Record<string, unknown>) => policiesWithStatement(template('on'), role,
  statement);

describe('the coach\'s benchmark step (8.00.00)', () => {
  it('writes a benchmark\'s request under the runs\' _bench/ keys alone, create-only by the bucket\'s rule', () => {
    expect(holding(RUNTIME, {
      Sid: 'BenchmarkRequests', Effect: 'Allow', Action: 's3:PutObject',
      Resource: Match.arrayWith([Match.objectLike({ 'Fn::Join': Match.arrayWith([
        Match.arrayWith(['/ws/default/runs/*/_bench/*'])]) })]),
    })).toHaveLength(1);
  });

  it('reads a session\'s scorecards under its agent keys\' _bench/ alone, never listing them', () => {
    expect(holding(RUNTIME, {
      Sid: 'BenchmarkResults', Effect: 'Allow', Action: 's3:GetObject',
      Resource: Match.arrayWith([Match.objectLike({ 'Fn::Join': Match.arrayWith([
        Match.arrayWith(['/ws/default/runs/*/*/commits/*/_bench/*'])]) })]),
    })).toHaveLength(1);
  });

  it('reads a connection\'s own cases on their partitions alone, with no write', () => {
    expect(holding(RUNTIME, {
      Sid: 'BenchmarkCaseReads', Effect: 'Allow', Action: ['dynamodb:GetItem', 'dynamodb:Query'],
      Condition: Match.objectLike({ 'ForAllValues:StringLike': {
        'dynamodb:LeadingKeys': Match.arrayWith(['WS#default#BENCH#*']) } }),
    })).toHaveLength(1);
  });

  it('gives these grants to no other role', () => {
    for (const role of ['EngineeringDeliveryRole', 'EngineeringStartRole', 'EngineeringAgentFixerRole']) {
      for (const sid of ['BenchmarkRequests', 'BenchmarkResults', 'BenchmarkCaseReads']) {
        expect(holding(role, { Sid: sid }), `${role} ${sid}`).toStrictEqual([]);
      }
    }
  });
});
