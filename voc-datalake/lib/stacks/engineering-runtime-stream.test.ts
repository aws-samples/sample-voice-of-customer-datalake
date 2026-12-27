/**
 * (8.00.00) The engineering agents' model grant streams: the native harness's calls are ConverseStream
 * (lambda/engineering/runtime/harness/stream.py), which Bedrock authorises as bedrock:InvokeModelWithResponseStream,
 * granted beside InvokeModel on the same model ARNs (the allowlist's shared stream policies, and the agents' own
 * models' policy, Fable 5.2's). The coach's role (the supervisor's) keeps InvokeModel alone: its one call is Converse.
 */
import { Match, type Template } from 'aws-cdk-lib/assertions';
import { describe, expect, it } from 'vitest';

import { engineeringOnStack } from '../test-support/engineering-runtime-fixture';

const STREAM = ['bedrock:InvokeModel', 'bedrock:InvokeModelWithResponseStream'];

/** The roles every managed policy holding a statement `sid` with `actions` is attached to, as one text. */
function rolesHolding(template: Template, sid: string, actions: string | string[]): string {
  return Object.values(template.findResources('AWS::IAM::ManagedPolicy', {
    Properties: { PolicyDocument: Match.objectLike({ Statement: Match.arrayWith([Match.objectLike({
      Sid: sid, Action: actions,
    })]) }) },
  })).map((policy) => JSON.stringify(policy.Properties.Roles)).join(' ');
}

describe('the engineering agents\' streaming model grant (8.00.00)', () => {
  const on = engineeringOnStack();

  it('lets an agent role stream the allowlisted Claude models, and no runtime role but the agents\'', () => {
    const streaming = rolesHolding(on.template, 'ClaudeProfiles', STREAM);
    expect(streaming).toMatch(/Fixer/);
    expect(streaming).not.toMatch(/EngineeringSupervisorRole|EngineeringDeliveryRole/);
    // (an agent role holds no invoke-only copy beside it)
    expect(rolesHolding(on.template, 'ClaudeProfiles', 'bedrock:InvokeModel')).not.toMatch(/Fixer/);
  });

  it('lets an agent role stream the agents\' own model (Fable 5.2) in its one policy', () => {
    const roles = rolesHolding(on.template, 'AgentClaudeProfiles', STREAM);
    expect(roles).toMatch(/Fixer/);
    expect(rolesHolding(on.template, 'AgentClaudeProfiles', 'bedrock:InvokeModel')).toBe('');
  });

  it('keeps the coach\'s role on InvokeModel alone', () => {
    expect(rolesHolding(on.template, 'ClaudeProfiles', 'bedrock:InvokeModel')).toMatch(/EngineeringSupervisorRole/);
  });
});
