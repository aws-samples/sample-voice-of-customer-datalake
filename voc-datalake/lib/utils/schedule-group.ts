/** An EventBridge Scheduler schedule group (no cost) and its ARN, for the grants on its schedules. */
import * as cdk from 'aws-cdk-lib';
import * as scheduler from 'aws-cdk-lib/aws-scheduler';
import type { Construct } from 'constructs';

/** Create the schedule group `name` as construct `id` in `scope`; returns the group's ARN. */
export function createScheduleGroup(scope: Construct, id: string, name: string): string {
  new scheduler.CfnScheduleGroup(scope, id, { name });
  return cdk.Stack.of(scope).formatArn({
    service: 'scheduler', resource: 'schedule-group', resourceName: name, arnFormat: cdk.ArnFormat.SLASH_RESOURCE_NAME,
  });
}
