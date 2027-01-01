/**
 * (8.00.00, stream A5) The voc-engineering writes of three VocProcessingStack roles, each in a customer-managed policy
 * of its own in VocCoreStack: the supervisor's (voc-engineering-runtime, `EngineeringSupervisorRole`), the start
 * function's (voc-engineering-start, `EngineeringStartRole`) and the board's (voc-engineering-board, `BoardRole`).
 *
 * Why: the supervisor's inline policy and the two overflow policies CDK split it into were full (8,532, 6,143 and 5,978
 * characters of 10,240 and 6,144), so any grant more would have made a third overflow policy, a new VocProcessingStack
 * resource. A customer-managed policy made in VocCoreStack costs VocProcessingStack no resource (the role names the
 * policy's ARN, an import of VocCoreStack's export) and takes its statements off the role's own policies: the Agents
 * API's `AgentsApiEngineeringWritesPolicy` (api-core-policies.ts, api-assistant-lambdas.ts) is the precedent. And the
 * audit-row guard (lib/utils/audit-row-guard.ts) puts the Denies of a customer-managed policy in that policy: with every
 * voc-engineering write of a role in one place, the guard can name that policy a writer of an audit partition without a
 * Deny elsewhere in the role cancelling the put (an explicit Deny in any of a role's policies wins over every Allow).
 *
 * What goes there: every Allow of the role that puts or updates voc-engineering rows, as its grant wrote it (same Sid,
 * actions, resource and condition), through {@link addEngineeringWrite}; its reads that share a statement with a write
 * move with it. The reads in statements of their own stay on the role, and so does the supervisor's one delete (of its
 * registries' rows): no table delete lives in a managed policy (lib/customer-data-deletes.test.ts). The statements name VocCoreStack's own table and key
 * patterns only, so VocCoreStack, which deploys first, never names a VocProcessingStack resource; the policy is
 * attached from the role's side (`ManagedPolicyArns`), as the realtime publish policies are (lib/utils/realtime.ts).
 * A stack that holds the table itself (a per-stack test fixture) gets the policy in that stack, attached from the
 * policy's side.
 */
import * as cdk from 'aws-cdk-lib';
import type * as dynamodb from 'aws-cdk-lib/aws-dynamodb';
import * as iam from 'aws-cdk-lib/aws-iam';
import type { IConstruct } from 'constructs';

import { engineeringFamilyPartitions } from '../utils/engineering-partitions';

/** The supervisor role's writes policy (the runtime's and, through it, Learn's, the run end's and the tick's). */
export const SUPERVISOR_WRITES_POLICY_ID = 'EngineeringSupervisorWritesPolicy';
/** The start function role's writes policy (a start, a restart, a Stop, a signal, a caps raise). */
export const START_WRITES_POLICY_ID = 'EngineeringStartWritesPolicy';
/** The board role's writes policy (the board's tasks, their history, a person's go, the inbox). */
export const BOARD_WRITES_POLICY_ID = 'EngineeringBoardWritesPolicy';

/** (Stream A5) A run's audit partition's family under its scope, where its history rows (`RUNLOG#`, `TASKLOG#`) are
 *  written since 8.00.00. LOCKSTEP with lambda/engineering/run_history.py `RUN_HISTORY_FAMILY`. */
export const RUN_HISTORY_FAMILY = 'AUDIT#engineering#run';

/** The runs' audit partitions under each scope a grant names (`default` and one workspace id's exact shape). */
export function runHistoryPartitions(scope: IConstruct): string[] {
  return engineeringFamilyPartitions(scope, RUN_HISTORY_FAMILY);
}

/**
 * (Stream A5) A run's history rows written create-only in its audit partition (lambda/engineering/run_history.py), by a
 * role that records a run's changes: `PutItem`, and with `reads` the `Query` its readers make (the board's history,
 * Learn). No update, no delete: the audit-row guard denies every change of an audit row to every role, and names these
 * roles' writes policies (and the delivery function's role) the writers of those partitions alone.
 */
export function grantRunHistory(role: iam.IRole, table: dynamodb.ITable, reads = false): void {
  addEngineeringWrite(role, new iam.PolicyStatement({
    sid: 'RunHistory', actions: ['dynamodb:PutItem', ...(reads ? ['dynamodb:Query'] : [])],
    resources: [table.tableArn],
    conditions: { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': runHistoryPartitions(role) } },
  }));
}

/** The roles whose voc-engineering writes go into a VocCoreStack policy, and that policy. */
const WRITES_POLICIES = new WeakMap<iam.IRole, iam.ManagedPolicy>();

/**
 * From now on every voc-engineering write {@link addEngineeringWrite} is given for `role` goes into the
 * customer-managed policy `id`, made in the table's stack (VocCoreStack) with `description` and attached to `role`
 * alone. Call it right after the role is made, before any grant. One policy per role and per id.
 */
export function engineeringWritesIn(role: iam.Role, table: dynamodb.ITable, id: string,
  description: string): iam.ManagedPolicy {
  const home = cdk.Stack.of(table);
  if (WRITES_POLICIES.has(role) || home.node.tryFindChild(id) !== undefined) {
    throw new Error(`${role.node.path}: the voc-engineering writes policy ${id} is made once, for one role`);
  }
  const policy = new iam.ManagedPolicy(home, id, { description });
  // (across stacks from the role's side: VocCoreStack deploys first and cannot name the role)
  if (home === cdk.Stack.of(role)) policy.attachToRole(role);
  else role.addManagedPolicy(policy);
  WRITES_POLICIES.set(role, policy);
  return policy;
}

/** A statement that writes voc-engineering, for `role`: in its VocCoreStack writes policy when it has one
 *  ({@link engineeringWritesIn}), else on the role, as before. */
export function addEngineeringWrite(role: iam.IRole, statement: iam.PolicyStatement): void {
  const policy = WRITES_POLICIES.get(role);
  if (policy === undefined) role.addToPrincipalPolicy(statement);
  else policy.addStatements(statement);
}
