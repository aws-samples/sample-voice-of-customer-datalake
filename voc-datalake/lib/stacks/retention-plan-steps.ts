/**
 * voc-retention's decline of a plan step whose waiting write names the erased address (8.00.00, review retention-04
 * #2; lambda/jobs/retention/plan_steps.py, TENETS.md D1, D5), in the role's inline policy beside its every other put
 * (processing-stack-retention.test.ts): the people fields' policy, which reads the step's status and waiting write with
 * the plan's text (retention-people-fields.ts), is at its size quota, and the role at IAM's ten managed policies with
 * the engineering agents.
 *
 * - One UpdateItem on a plan's partitions (the deployment's `PLAN#*`, one workspace id's layer): the step failed
 *   (`status`, `finished_at`, `error`, `updated_at`) and its waiting write REMOVEd (`pending_json`,
 *   `pending_fingerprint`, `pending_since`), asking for nothing back; and the journal's counter on the plan's META
 *   (`ADD event_seq`, lambda/shared/plans_store.py `append_event`), asking for its new value alone (`UPDATED_NEW`).
 * - One PutItem of the journal event's row, these attributes only, asking for nothing back.
 *
 * IAM cannot pin the sort key or the values: the code updates a `STEP#` row only while it waits on the very write it
 * read, and puts an `EVT#` row under the counter's new key, conditioned on no row holding it (`attribute_not_exists`),
 * so it never replaces a plan's row.
 */
import type * as dynamodb from 'aws-cdk-lib/aws-dynamodb';
import * as iam from 'aws-cdk-lib/aws-iam';

import { keyScopedWriteStatement } from '../utils/table-write-grants';
import { WORKSPACE_PLAN_PARTITION } from '../utils/workspace-delete-grants';

/** A plan's partitions: the deployment's, and (review cdk-08 #2) one workspace id's layer. */
const PLAN_STEP_PARTITIONS = ['PLAN#*', WORKSPACE_PLAN_PARTITION];
/** What the decline and the journal's counter may name. */
const PLAN_STEP_DECLINE_ATTRIBUTES = ['pk', 'sk', 'status', 'finished_at', 'error', 'updated_at', 'pending_json',
  'pending_fingerprint', 'pending_since', 'event_seq'];
/** What the journal event's row holds (lambda/shared/plans_store.py `append_event`, with no methodology block). */
const PLAN_EVENT_ATTRIBUTES = ['pk', 'sk', 'plan_id', 'seq', 'at', 'kind', 'summary', 'step_id'];

/** The two statements, added to the role's own policy (the header). */
export function grantPlanStepDeclines(role: iam.Role, agentsTable: dynamodb.ITable): void {
  role.addToPrincipalPolicy(new iam.PolicyStatement({
    actions: ['dynamodb:UpdateItem'],
    resources: [agentsTable.tableArn],
    conditions: {
      'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': PLAN_STEP_PARTITIONS },
      'ForAllValues:StringEquals': { 'dynamodb:Attributes': PLAN_STEP_DECLINE_ATTRIBUTES },
      StringEqualsIfExists: { 'dynamodb:ReturnValues': ['NONE', 'UPDATED_NEW'] },
    },
  }));
  role.addToPrincipalPolicy(keyScopedWriteStatement(agentsTable, ['PutItem'], PLAN_STEP_PARTITIONS,
    PLAN_EVENT_ATTRIBUTES, { noReturnValues: true }));
}
