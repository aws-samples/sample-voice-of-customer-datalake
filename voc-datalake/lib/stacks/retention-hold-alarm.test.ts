/**
 * The alarm at M3's hold's end (7.534.00, lib/stacks/retention-hold-alarm.ts): one schedule group, and the scheduler's
 * role, assumed by EventBridge Scheduler for that group in this account only, which may invoke voc-retention and
 * nothing else.
 */
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { beforeAll, describe, expect, it } from 'vitest';
import { Match, type Template } from 'aws-cdk-lib/assertions';

import { synthProcessingTemplate } from '../test-support/processing-stack-fixture';
import { SYNTH_TIMEOUT_MS } from '../test-support/synth-app';

let template: Template;
beforeAll(() => { template = synthProcessingTemplate({ withIndexes: true }); }, SYNTH_TIMEOUT_MS);

/** The logical ids of `kind` whose id starts with `prefix`. */
function idsOf(kind: string, prefix: string): string[] {
  return Object.keys(template.findResources(kind)).filter((id) => id.startsWith(prefix));
}

const ROLE_PREFIX = 'RetentionWorkerMigrationHoldSchedulerRole';

describe("M3's hold alarm", () => {
  it('has one schedule group, named for the deployment', () => {
    // uniqueName's name (the deployment's prefix and suffix, as every named resource): one group, ours
    const groups = template.findResources('AWS::Scheduler::ScheduleGroup');
    expect(Object.keys(groups).filter((id) => JSON.stringify(groups[id]).includes('voc-migration-holds')))
      .toHaveLength(1);
  });

  it("lets EventBridge Scheduler alone assume its role, for this account's hold group only", () => {
    const roleId = idsOf('AWS::IAM::Role', ROLE_PREFIX)[0] ?? '';
    const trust = JSON.stringify(template.findResources('AWS::IAM::Role')[roleId]);
    expect(trust).toContain('scheduler.amazonaws.com');
    expect(trust).toContain('aws:SourceAccount');
    expect(trust).toContain('schedule-group/voc-migration-holds');
  });

  it("names the worker, the role and the group as the operator's script finds them", () => {
    // LOCKSTEP with scripts/workspaces/migrate_hold_alarm.py's logical id prefixes: a renamed construct would leave
    // every run --hold stopping hold_alarm_not_set
    const script = readFileSync(join(__dirname, '..', '..', 'scripts', 'workspaces', 'migrate_hold_alarm.py'), 'utf8');
    const prefix = (name: string): string => {
      const value = new RegExp(`^${name}: Final = '([A-Za-z0-9]+)'$`, 'm').exec(script)?.[1] ?? '';
      expect(value, name).not.toBe('');
      return value;
    };
    expect(idsOf('AWS::Lambda::Function', prefix('WORKER_LOGICAL_PREFIX'))).toHaveLength(1);
    expect(idsOf('AWS::IAM::Role', prefix('ROLE_LOGICAL_PREFIX'))).toHaveLength(1);
    expect(idsOf('AWS::Scheduler::ScheduleGroup', prefix('GROUP_LOGICAL_PREFIX'))).toHaveLength(1);
  });

  it('may invoke voc-retention and nothing else', () => {
    const roleId = idsOf('AWS::IAM::Role', ROLE_PREFIX)[0] ?? '';
    const policies = template.findResources('AWS::IAM::Policy', { Properties: { Roles: [{ Ref: roleId }] } });
    expect(Object.keys(policies)).toHaveLength(1);
    template.hasResourceProperties('AWS::IAM::Policy', {
      Roles: [{ Ref: roleId }],
      PolicyDocument: { Statement: [Match.objectLike({ Action: 'lambda:InvokeFunction', Effect: 'Allow' })] },
    });
    const text = JSON.stringify(policies);
    expect(text).toContain(':function:voc-retention');
    expect(text).not.toContain('*');
  });
});
