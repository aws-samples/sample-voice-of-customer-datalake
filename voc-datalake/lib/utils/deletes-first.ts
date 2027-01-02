/**
 * A role's deletes kept in its inline policy (3g3-c part 4): CDK keeps a role's statements inline in their order, first
 * fit, and moves what no longer fits to the role's managed overflow policy, where no delete may sit
 * (lib/customer-data-deletes.test.ts). `deletesFirst` holds every statement a role's grants add and adds them again
 * deletes first, so the deletes fill the inline policy and the overflow takes only reads and writes that delete
 * nothing. Only the statements' order changes, never what the role may do.
 */
import type * as iam from 'aws-cdk-lib/aws-iam';

/** A statement that deletes: any DynamoDB `Delete…` action, a batch write or a PartiQL delete; any S3 `Delete…` or
 * `Abort…` (an upload's parts); any SSM or Secrets Manager `Delete…`; a key's scheduled deletion; or a wildcard, bare
 * (`*`) or of a whole service (`<service>:*`). */
const DELETE_ACTION = new RegExp('^(\\*|[a-z0-9-]+:\\*|dynamodb:(Delete|BatchWriteItem|PartiQLDelete)|s3:(Delete|Abort)'
  + '|(ssm|secretsmanager):Delete|kms:ScheduleKeyDeletion)');

/**
 * Every statement `grantAll` adds to `role` (each goes through `addToPrincipalPolicy`: `addToPolicy`, the table and
 * key grants, the invoke grants), held and added again in the same order but each delete first. Nothing in the grants
 * reads the role's policy while it is held; the method is restored even if a grant throws. A statement added to a
 * managed policy of the role's own instead (workspace-delete-worker.ts `query`'s `WorkspaceDeleteReads`) does not go
 * through it and is neither held nor moved: harmless, as those are reads.
 */
export function deletesFirst(role: iam.Role, grantAll: () => void): void {
  const held: iam.PolicyStatement[] = [];
  const add = role.addToPrincipalPolicy.bind(role);
  role.addToPrincipalPolicy = (statement: iam.PolicyStatement): iam.AddToPrincipalPolicyResult => {
    held.push(statement);
    // Reported added, the role as what depends on it: the grants read the answer only to tie a later resource to the
    // policy (CDK's dependency), and the statement does land in the role's policy, a moment later, below.
    return { statementAdded: true, policyDependable: role };
  };
  try {
    grantAll();
  } finally {
    role.addToPrincipalPolicy = add;
  }
  const deletes = (statement: iam.PolicyStatement) => statement.actions.some((action) => DELETE_ACTION.test(action));
  for (const statement of [...held.filter(deletes), ...held.filter((statement) => !deletes(statement))]) {
    add(statement);
  }
}
