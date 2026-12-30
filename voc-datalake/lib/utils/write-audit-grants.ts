/**
 * The write audit's grants (8.00.00, G136 and G139; TENETS.md D4): every accepted REST write of an API that installs
 * lambda/shared/write_audit.py's middleware leaves one row, in the request's workspace's `AUDIT#WS#<ws>` (voc-workspaces:
 * the stack's workspace-resolution policy, or the role's own put there) or in the deployment's `AUDIT#write#<day>` of the
 * table the handler's middleware names. The audit-row guard (lib/utils/audit-row-guard.ts `AUDIT_WRITERS`) names each
 * such role a writer of that partition, so it can put nowhere else under `AUDIT#`, and no role changes or removes a row.
 */
import type * as dynamodb from 'aws-cdk-lib/aws-dynamodb';
import type * as iam from 'aws-cdk-lib/aws-iam';
import { grantKeyScopedWrites, keyScopedWriteStatement } from './table-write-grants';

/** The deployment's write audit, one partition a day: `AUDIT#write#<YYYY-MM-DD>` (lambda/shared/write_audit.py
 *  `deployment_partition`). */
export const WRITE_AUDIT_PARTITION = 'AUDIT#write#*';

/**
 * `role` may put its handler's deployment write audit rows in `table`: PutItem alone, on `AUDIT#write#*` alone (each
 * row a conditional put of a new key, shared/audit_rows.py `put_new_audit_row`). For a role whose PutItem on the table
 * is not already table-wide; the guard's naming is still needed for one that is.
 */
export function grantWriteAudit(table: dynamodb.ITable, role: iam.IGrantable): void {
  grantKeyScopedWrites(table, role, ['PutItem'], [WRITE_AUDIT_PARTITION]);
}

/**
 * The same put as {@link grantWriteAudit}, as a statement for a customer-managed policy (the role holds the table key's
 * actions itself): a role whose inline policy is at its size check (the Agents API's, lib/stacks/api-assistant-lambdas.ts).
 * The audit-row guard names that policy the partition's writer, so it holds its own other-partition Deny.
 */
export function writeAuditStatement(table: dynamodb.ITable): iam.PolicyStatement {
  return keyScopedWriteStatement(table, ['PutItem'], [WRITE_AUDIT_PARTITION]);
}
