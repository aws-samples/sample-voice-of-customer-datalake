/**
 * voc-retention's reach for the layout backfills (8.00.00, G113; lambda/jobs/retention/layout_backfills.py, TENETS.md
 * D5): the counters' `ws_counter` and the plans' registry, run by the worker itself instead of an operator's script.
 *
 * - The counters need nothing new: their Scan is the worker's keys-only Scan of voc-aggregates (`ScanBriefKeys`,
 *   retention-person-data.ts: `pk`, `sk`, `metric_type`, `ws_counter`), their UpdateItem the role's table grant there.
 * - The plans: a Scan of voc-agents for the plans' `META` rows, `pk`, `sk` and `workspace_id` alone (with the table's
 *   index keys, which DynamoDB counts in `dynamodb:Attributes`; `dynamodb:Select` `SPECIFIC_ATTRIBUTES` required), a
 *   read in the role's migration policy (`host`: the walks' and reads' policies are at their quota, and the role at
 *   IAM's ten managed policies with the engineering agents, so no new policy); and a PutItem, create-only in code,
 *   held to a workspace's agents registry (`WS#{one id}#AGENT_REGISTRY`), the deployment's plans registry
 *   (`PLAN#deployment_registry`, 8.00.00) and the backfills' marks
 *   (`PLAN#registry_backfill`, shared/plans_store.py `BACKFILL_MARK` and `COUNTERS_BACKFILL_MARK`), in the role's
 *   inline policy beside its every other put (processing-stack-retention.test.ts). IAM cannot pin the sort key.
 */
import type * as dynamodb from 'aws-cdk-lib/aws-dynamodb';
import * as iam from 'aws-cdk-lib/aws-iam';

import { keyScopedWriteStatement } from '../utils/table-write-grants';
import { WORKSPACE_ID_PATTERN } from './core-buckets';

/** The marks' partition (shared/plans_store.py `BACKFILL_MARK`). */
export const LAYOUT_BACKFILL_MARK_PARTITION = 'PLAN#registry_backfill';
/** A workspace's agents registry (shared/ws_repo.py `agent_registry_pk`). */
export const AGENT_REGISTRY_PARTITION = `WS#${WORKSPACE_ID_PATTERN}#AGENT_REGISTRY`;
/** (8.00.00, review retention-04 residual) The deployment's plans registry (shared/plans_store.py
 *  `DEPLOYMENT_REGISTRY_PK`): the `deployment_plans` backfill lists a deployment plan approved before it there. */
export const DEPLOYMENT_PLANS_REGISTRY_PARTITION = 'PLAN#deployment_registry';
/** What the plans' Scan may read: the table's keys, its listing index's, and the plan's workspace. */
export const PLAN_META_SCAN_ATTRIBUTES = ['pk', 'sk', 'gsi1pk', 'gsi1sk', 'workspace_id'];

/** The Scan in `host`, the put in the role's own policy (the header). */
export function grantLayoutBackfills(role: iam.Role, host: iam.ManagedPolicy, agentsTable: dynamodb.ITable): void {
  host.addStatements(new iam.PolicyStatement({
    sid: 'ScanPlanMetaKeys',
    actions: ['dynamodb:Scan'],
    resources: [agentsTable.tableArn],
    conditions: {
      'ForAllValues:StringEquals': { 'dynamodb:Attributes': PLAN_META_SCAN_ATTRIBUTES },
      StringEquals: { 'dynamodb:Select': 'SPECIFIC_ATTRIBUTES' },
    },
  }));
  role.addToPrincipalPolicy(keyScopedWriteStatement(agentsTable, ['PutItem'],
    [AGENT_REGISTRY_PARTITION, DEPLOYMENT_PLANS_REGISTRY_PARTITION, LAYOUT_BACKFILL_MARK_PARTITION]));
}
