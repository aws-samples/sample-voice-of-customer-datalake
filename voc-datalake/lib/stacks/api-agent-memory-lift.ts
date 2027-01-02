/**
 * The settings API's lift of a person's refusal to the engineering agents' memory (8.00.00;
 * lambda/shared/erasure_lift.py, lambda/shared/agent_memory_lifts.py; docs/source-policies.md, "The engineering agents").
 *
 * `POST /settings/erasure/agent-memory-lift` reads, by key only, the person's tombstones
 * (`AUDIT#tombstone#agent_memory_person`) and their lifts (`AUDIT#tombstone_lift#agent_memory_person`) in
 * voc-engineering, and puts one lift row there, create-only. Exactly that: GetItem of those two partitions and PutItem
 * of the lift partition (`dynamodb:LeadingKeys`; IAM cannot pin the sort key, the code puts a new key only), no Query,
 * no update, no delete. The audit-row guard names the role a writer of the lift partition only
 * (lib/utils/audit-row-guard.ts). The table's key is the deployment key the role already uses. Nothing without the
 * engineering agents: the route then answers 404.
 */
import type * as dynamodb from 'aws-cdk-lib/aws-dynamodb';
import * as iam from 'aws-cdk-lib/aws-iam';

import { grantKeyScopedWrites } from '../utils/table-write-grants';

/** The partitions the lift reads (lambda/shared/agent_memory_lifts.py `TOMBSTONE_PK`, `LIFT_PK`). */
const AGENT_MEMORY_TOMBSTONE_PARTITION = 'AUDIT#tombstone#agent_memory_person';
const AGENT_MEMORY_LIFT_PARTITION = 'AUDIT#tombstone_lift#agent_memory_person';

/** Grant `role` the lift (the header) and answer its environment; nothing without voc-engineering. */
export function grantAgentMemoryLift(role: iam.IRole, engineeringTable: dynamodb.ITable | undefined):
Record<string, string> {
  if (engineeringTable === undefined) return {};
  role.addToPrincipalPolicy(new iam.PolicyStatement({
    sid: 'AgentMemoryLiftReads',
    actions: ['dynamodb:GetItem'],
    resources: [engineeringTable.tableArn],
    conditions: { 'ForAllValues:StringEquals': {
      'dynamodb:LeadingKeys': [AGENT_MEMORY_TOMBSTONE_PARTITION, AGENT_MEMORY_LIFT_PARTITION] } },
  }));
  grantKeyScopedWrites(engineeringTable, role, ['PutItem'], [AGENT_MEMORY_LIFT_PARTITION]);
  return { ENGINEERING_TABLE: engineeringTable.tableName };
}
