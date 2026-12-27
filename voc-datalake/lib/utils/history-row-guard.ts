/**
 * A workspace's plugin config history rows can be written only by their writers (TENETS.md D4; 8.00.00, G136).
 *
 * Every list a save replaces is kept as a history row, `WS#{ws}#PLUGIN_CONFIG#HISTORY` / `{plugin}#{iso}#{random}` in
 * voc-aggregates (lambda/shared/plugin_configs.py `save_configs`, `delete_configs`), with who saved it and who
 * replaced it. Until 8.00.00 only the code kept them: many roles hold voc-aggregates writes table-wide. So every role
 * and customer-managed policy that writes voc-aggregates gets one explicit Deny, pinned by `dynamodb:LeadingKeys` to
 * that partition (one workspace id per pattern, `WORKSPACE_ID_PATTERN`), of every write but its own:
 *
 *   - the integrations and scrapers APIs (and the scrapers' assist twin, the same role) PUT a new history row, inside
 *     the save's transaction (which IAM checks as PutItem): they are denied UpdateItem, DeleteItem and BatchWriteItem;
 *   - a workspace's hard delete (voc-workspace-delete) removes them with the workspace, by BatchWriteItem
 *     (jobs/workspace_delete/sweeps.py): it is denied PutItem and UpdateItem (a batch could put too, as IAM cannot
 *     tell a batch's puts from its deletes; the code sends deletes only);
 *   - every other writer: all four.
 *
 * WHERE THE DENY LIVES. A role attaches one of three customer-managed policies, one per Deny above, made once in the
 * table's own stack (VocCoreStack in bin/: `PluginConfigHistoryNoWrites`, `…PutOnly`, `…DeleteOnly`), from the role's
 * side (`ManagedPolicyArns`; the precedent of lib/stacks/api-core-policies.ts): so no role's inline policy grows (the
 * retention worker's and the projects API's sit near their size checks) and VocApiStack, at its resource ceiling,
 * gets no resource. A customer-managed policy that writes the table carries the Deny in itself (the audit-row guard's
 * rule: it may be attached to roles the guard cannot list), and so does a role's own Denies policy for a role that has
 * one (lib/utils/audit-row-guard.ts `guardDeniesIn`: the retention worker, whose role is at IAM's 10 managed policies).
 *
 * Applied by applyAppAspects (lib/utils/app-aspects.ts) after the audit-row guard and before the exact-grants
 * rewrite, on the holders lib/utils/audit-row-guard.ts `tableWriters` finds. An operator's script (the migration's
 * copy) runs as its operator, outside the app's roles.
 */
import * as cdk from 'aws-cdk-lib';
import type * as dynamodb from 'aws-cdk-lib/aws-dynamodb';
import * as iam from 'aws-cdk-lib/aws-iam';
import type { IConstruct } from 'constructs';
import { WORKSPACE_ID_PATTERN } from '../stacks/core-buckets';
import { hasOwnDeniesPolicy, tableWriters, type GuardedHolder } from './audit-row-guard';

/** The history partition of any one workspace (lambda/shared/ws_repo.py `plugin_config_history_pk`). */
export const HISTORY_PARTITION_PATTERN = `WS#${WORKSPACE_ID_PATTERN}#PLUGIN_CONFIG#HISTORY`;
export const HISTORY_DENY_SID = 'DenyPluginConfigHistoryWrites';
/** The managed policies' ids start so (the variants' names follow). */
export const HISTORY_POLICY_ID_PREFIX = 'PluginConfigHistory';

const WRITES = ['dynamodb:BatchWriteItem', 'dynamodb:DeleteItem', 'dynamodb:PutItem', 'dynamodb:UpdateItem'] as const;
type Write = (typeof WRITES)[number];

/** What a holder may write in the history partition: nothing, a new row's put, or a delete. */
type Variant = 'NoWrites' | 'PutOnly' | 'DeleteOnly';
const MAY: Readonly<Record<Variant, readonly Write[]>> = {
  NoWrites: [],
  PutOnly: ['dynamodb:PutItem'],
  DeleteOnly: ['dynamodb:BatchWriteItem', 'dynamodb:DeleteItem'],
};

/** The history rows' writers, by the construct-path suffix of their role. */
const HISTORY_WRITERS: readonly { readonly rolePathSuffix: string; readonly variant: Variant }[] = [
  { rolePathSuffix: '/IntegrationsLambdaRole', variant: 'PutOnly' },
  { rolePathSuffix: '/ScrapersLambdaRole', variant: 'PutOnly' },
  { rolePathSuffix: '/WorkspaceDeleteWorker/DeleteRole', variant: 'DeleteOnly' },
];

function variantOf(holder: Pick<GuardedHolder, 'path'>): Variant {
  return HISTORY_WRITERS.find((writer) => holder.path.endsWith(writer.rolePathSuffix))?.variant ?? 'NoWrites';
}

/** The Deny of every history write a `variant` may not make. */
function historyDeny(variant: Variant, table: dynamodb.ITable): iam.PolicyStatement {
  return new iam.PolicyStatement({
    sid: HISTORY_DENY_SID,
    effect: iam.Effect.DENY,
    actions: WRITES.filter((action) => !MAY[variant].includes(action)),
    resources: [table.tableArn],
    conditions: { 'ForAnyValue:StringLike': { 'dynamodb:LeadingKeys': [HISTORY_PARTITION_PATTERN] } },
  });
}

/** Add the history Deny to every role (by one of the shared policies) and customer-managed policy (in itself) under
 *  `scope` that writes `aggregatesTable`; nothing when the scope has no such table (a fixture without it). */
export function applyHistoryRowGuard(scope: IConstruct, aggregatesTable: dynamodb.ITable | undefined): void {
  if (aggregatesTable === undefined) return;
  const policies = new Map<Variant, iam.ManagedPolicy>();
  const policyOf = (variant: Variant): iam.ManagedPolicy => {
    const made = policies.get(variant) ?? new iam.ManagedPolicy(cdk.Stack.of(aggregatesTable),
      `${HISTORY_POLICY_ID_PREFIX}${variant}`, {
        description: 'Only their writers write a workspace\'s plugin config history rows (docs/multi-workspace.md)',
        statements: [historyDeny(variant, aggregatesTable)],
      });
    policies.set(variant, made);
    return made;
  };
  for (const { holder } of tableWriters(scope, [aggregatesTable.tableArn])) {
    const variant = variantOf(holder);
    // A role whose guards' Denies live in a policy of its own (audit-row-guard.ts `guardDeniesIn`) gets the Deny
    // there (`holder.add` writes it into that policy), not one more attached policy: the retention worker's role is
    // at IAM's quota of 10 managed policies.
    if (holder.role === undefined || hasOwnDeniesPolicy(holder.role)) holder.add(historyDeny(variant, aggregatesTable));
    else holder.role.addManagedPolicy(policyOf(variant));
  }
}
