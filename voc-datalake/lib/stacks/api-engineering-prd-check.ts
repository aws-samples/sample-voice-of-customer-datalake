/**
 * The Agents API's check of a PRD's project (7.80.00, lambda/api/agents_handler.py `_require_deployment_prd`, through
 * lambda/shared/project_writes.py `project_live`): with
 * the engineering agents, a feature agent's Run now and a run request name a PRD of a project of the run's own scope
 * (8.00.00: lambda/shared/engineering_prd.py). The role reads that project's `META` (`PROJECT#{id}`, or one workspace
 * id's `WS#{id}#PROJECT#{id}`) with one strongly consistent GetItem, projected to whether it is being deleted: no claim,
 * no other attribute, no other action on voc-projects. (8.00.00: in the role's VocCoreStack policy, api-core-policies.ts,
 * a read of VocCoreStack's table: the inline policy was past its 70% size check.)
 */
import type * as dynamodb from 'aws-cdk-lib/aws-dynamodb';
import * as iam from 'aws-cdk-lib/aws-iam';

import { WORKSPACE_ID_PATTERN } from './core-buckets';

/** The project partitions a PRD run checks (lambda/shared/engineering_prd.py `prd_project_live`, 8.00.00): the
 *  deployment's (`project_pk` without a workspace) and any ONE workspace id's own (`WS#{id}#PROJECT#*`, the run's
 *  workspace; the code reads only the run's own scope). */
export const PRD_PROJECT_PARTITIONS = ['PROJECT#*', `WS#${WORKSPACE_ID_PATTERN}#PROJECT#*`] as const;
/** What the check reads of a project's `META`: its key, its status and the deletion mark (shared/project_writes.py
 *  `project_live`'s `LIVE_PROJECTION`, `pk, sk, #status, #deleting`, with `PROJECT_DELETION_ATTRIBUTE`). */
export const PRD_PROJECT_ATTRIBUTES = ['deletion_started_at', 'pk', 'sk', 'status'] as const;

/** The grant, in the agents API role's `policy`; returns the environment that names the table to the check. */
export function grantPrdProjectCheck(policy: iam.ManagedPolicy, projectsTable: dynamodb.ITable): Record<string, string> {
  policy.addStatements(new iam.PolicyStatement({
    sid: 'PrdProjectCheck', actions: ['dynamodb:GetItem'], resources: [projectsTable.tableArn],
    conditions: {
      'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': [...PRD_PROJECT_PARTITIONS] },
      'ForAllValues:StringEquals': { 'dynamodb:Attributes': [...PRD_PROJECT_ATTRIBUTES] },
      StringEqualsIfExists: { 'dynamodb:Select': 'SPECIFIC_ATTRIBUTES' },
      // (a request naming no key or no attributes never matches ForAllValues vacuously: the whole row is refused)
      Null: { 'dynamodb:LeadingKeys': 'false', 'dynamodb:Attributes': 'false' },
    },
  }));
  return { PROJECTS_TABLE: projectsTable.tableName };
}
