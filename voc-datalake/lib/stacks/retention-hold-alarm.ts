/**
 * The alarm at M3's hold's end (7.534.00; docs/multi-workspace.md "The cut-over mark", step 6).
 *
 * M3's `run --hold` (scripts/workspaces/migrate_cutover.py, an operator's script) ends with the freeze standing and
 * puts one one-time EventBridge Scheduler entry in this deployment's schedule group, at the hold's end. It invokes
 * voc-retention in `migration_hold_check` mode (lambda/jobs/retention/migration_hold.py `check_hold`), which prints
 * `MigrationHoldPastMax` (its own alarm, lambda/shared/ops_alerts.py) only while that hold still
 * stands past its end. `resume` deletes the entry (`unfreeze` has none), and it deletes itself once it has run
 * (ActionAfterCompletion DELETE). Nothing runs, and nothing costs anything, unless a hold outlives its end: then one
 * invocation.
 *
 * What CDK makes here: the schedule group (no cost) and the scheduler's own role, assumed by EventBridge Scheduler for
 * this group only, which may invoke voc-retention and nothing else. The operator's own permissions (TENETS.md tenet
 * 6's row): `scheduler:CreateSchedule`, `scheduler:UpdateSchedule` and `scheduler:DeleteSchedule` on this group's
 * schedules, and `iam:PassRole` on this one role, passed to scheduler.amazonaws.com only. IAM cannot hold a schedule's input to the check's event, so
 * together they amount to invoking voc-retention with any event: grant them only to a principal that may already
 * (M3's operator, who also writes the deployment's tables).
 */
import * as cdk from 'aws-cdk-lib';
import * as iam from 'aws-cdk-lib/aws-iam';
import { Construct } from 'constructs';

import { isFreshWorkshop } from '../utils/fresh-workshop';
import { createScheduleGroup } from '../utils/schedule-group';

/** The schedule group's base name (`uniqueName` adds the deployment's prefix); the script finds it by this name. */
const MIGRATION_HOLD_GROUP_BASE_NAME = 'voc-migration-holds';

/** The group and the scheduler's role for M3's hold alarm; `functionName` is voc-retention's. */
export function createHoldAlarmSchedules(scope: Construct, uniqueName: (baseName: string) => string,
  functionName: string): void {
  // M3 migrates an existing deployment's own data; a fresh Workshop Studio deployment never runs it (fresh-workshop.ts).
  if (isFreshWorkshop(scope)) return;
  const stack = cdk.Stack.of(scope);
  const groupName = uniqueName(MIGRATION_HOLD_GROUP_BASE_NAME);
  const groupArn = createScheduleGroup(scope, 'MigrationHoldSchedules', groupName);
  const retentionArn = stack.formatArn({
    service: 'lambda', resource: 'function', resourceName: functionName, arnFormat: cdk.ArnFormat.COLON_RESOURCE_NAME,
  });
  const role = new iam.Role(scope, 'MigrationHoldSchedulerRole', {
    description: "EventBridge Scheduler's role for M3's hold alarm: invokes the retention worker only",
    assumedBy: new iam.ServicePrincipal('scheduler.amazonaws.com', {
      conditions: { StringEquals: { 'aws:SourceAccount': stack.account }, ArnEquals: { 'aws:SourceArn': groupArn } },
    }),
  });
  role.addToPrincipalPolicy(new iam.PolicyStatement({
    sid: 'InvokeTheRetentionWorker', actions: ['lambda:InvokeFunction'], resources: [retentionArn],
  }));
}
