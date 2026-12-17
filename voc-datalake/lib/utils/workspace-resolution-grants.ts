/**
 * What a domain API Lambda needs to act in a workspace (lambda/shared/request_workspace.py, docs/multi-workspace.md
 * "Request flow", step 3), in these keys of voc-workspaces only (`dynamodb:LeadingKeys`):
 *
 * - GetItem on `WS#*`: the caller's `MEMBER#{sub}` row and the workspace's `META` (consistent reads);
 * - GetItem and PutItem on `AUDIT#WS#*`: a platform admin's entry audit row, and a domain API's record of a delete
 *   it made in the workspace (the settings API's `design_reference_copies`, since 7.320.00), each written as a new row
 *   only and read back after a retried put (lambda/shared/audit_rows.py).
 *
 * No Query, Scan, UpdateItem or DeleteItem. The statements live in ONE customer-managed policy per stack, attached to
 * every role that resolves, so a domain API's inline policy does not grow by them (the inline quota,
 * api-stack-mcp.test.ts) and every domain API that moves into its workspace reuses it. The audit-row guard
 * (lib/utils/audit-row-guard.ts) guards it like a role's own policy: it names the policy a writer of `AUDIT#WS#*` only,
 * so the policy also carries the Denies on changing an audit row and on putting one in any other partition. The key
 * actions a write needs go on the role itself, beside its other grants on the same key. A role that attaches it
 * must not write voc-workspaces through its own policy too unless it is also named a writer of `AUDIT#WS#*` there:
 * the guard would give that role's own policy the Deny on every audit put, and an explicit Deny wins, so its
 * platform admins could no longer enter (platform-admin-writes.test.ts pins that the settings role writes nothing
 * there itself). The live platform-admin
 * check's Cognito grants (AdminListGroupsForUser, AdminGetUser) and `USER_POOL_ID` are the caller's to add, beside
 * the role's other uses of the pool.
 */
import * as cdk from 'aws-cdk-lib';
import type * as cognito from 'aws-cdk-lib/aws-cognito';
import type * as dynamodb from 'aws-cdk-lib/aws-dynamodb';
import * as iam from 'aws-cdk-lib/aws-iam';
import { KEY_ACTIONS_FOR_WRITE_ONLY_GRANT, keyScopedWriteStatement } from './table-write-grants';

/** A workspace's entry audit partition in voc-workspaces. */
export const WORKSPACE_AUDIT_PARTITION = 'AUDIT#WS#*';
/** The construct id of the stack's one workspace-resolution policy (the audit-row guard names it by this path). */
export const WORKSPACE_RESOLUTION_POLICY_ID = 'WorkspaceResolutionPolicy';
/** A workspace prototype's pin form lookup row in voc-workspaces (lambda/shared/workspace_routing.py `hold_lookup`,
 *  3h-S7): `FORM#pf_<16 hex>` / `META`, so never a feedback form's `FORM#ff_…` row. */
const PIN_FORM_LOOKUP_PARTITION = 'FORM#pf_????????????????';
/** The attributes its put writes (lambda/shared/workspace_routing.py `claim_lookup`: the key, `workspace_id` and
 *  `created_at`), so a put IAM allows over an existing row can carry nothing but routing fields. */
const PIN_FORM_LOOKUP_ATTRIBUTES = ['pk', 'sk', 'workspace_id', 'created_at'] as const;
/** The stack's one policy that claims it ({@link grantPinFormLookup}: the projects API's role and, since 7.397.00,
 *  the document generator's), a writer of `AUDIT#WS#*` to the audit-row guard (lib/utils/audit-row-guard.ts). */
export const PIN_FORM_LOOKUP_POLICY_ID = 'PinFormLookupPolicy';

const leadingKeys = (partitions: string[]) => ({ 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': partitions } });

/** The stack's workspace-resolution policy over `workspacesTable`, created on first use. */
function resolutionPolicy(scope: iam.Role, workspacesTable: dynamodb.ITable): iam.ManagedPolicy {
  const stack = cdk.Stack.of(scope);
  const existing = stack.node.tryFindChild(WORKSPACE_RESOLUTION_POLICY_ID);
  if (existing instanceof iam.ManagedPolicy) return existing;
  return new iam.ManagedPolicy(stack, WORKSPACE_RESOLUTION_POLICY_ID, {
    description: 'A domain API acting in a workspace: its membership reads and a platform admin\'s entry audit row',
    statements: [
      new iam.PolicyStatement({
        actions: ['dynamodb:GetItem'], resources: [workspacesTable.tableArn],
        conditions: leadingKeys(['WS#*', WORKSPACE_AUDIT_PARTITION]),
      }),
      new iam.PolicyStatement({
        actions: ['dynamodb:PutItem'], resources: [workspacesTable.tableArn],
        conditions: leadingKeys([WORKSPACE_AUDIT_PARTITION]),
      }),
      // M3's freeze (M3-2, 7.551.00): every API that attaches this policy refuses a deployment write while the row
      // stands (lambda/shared/deployment_freeze.py), so it reads the row's keys here, not in its own inline policy;
      // and the cut-over's mark, read only while the freeze stands, to refuse a write in the workspace it names.
      // Nothing is refused after the close.
      migrationFreezeReadStatement(workspacesTable),
      migrationMarkReadStatement(workspacesTable),
      // And the default slug's guard (M3-2): default's writes are refused from the freeze on, mark or no mark.
      defaultGuardReadStatement(workspacesTable),
    ],
  });
}

/** Every attribute the resolver projects (lambda/shared/workspace.py, since 7.09.00): MEMBER_READ_ATTRIBUTES of a
 *  `MEMBER#` row and META_READ_ATTRIBUTES of a `META`, so never a member's email (no `secret_status` since 7.12.00:
 *  a workspace's credentials need no secret, decision 19). */
const WORKSPACE_RESOLVER_ATTRIBUTES = ['pk', 'sk', 'role', 'status', 'name', 'slug'] as const;

/** Only the membership reads (GetItem on `WS#*`: the caller's `MEMBER#` row and `META`, held to the resolver's
 *  projections, {@link WORKSPACE_RESOLVER_ATTRIBUTES}), for a Lambda that resolves without a platform admin's entry
 *  (lambda/shared/request_workspace.py `elevate=False`): no audit row to write, so no PutItem. Returns the Lambda's
 *  `WORKSPACES_TABLE`. */
export function grantWorkspaceMembershipReads(workspacesTable: dynamodb.ITable, role: iam.IRole): Record<string, string> {
  grantWorkspaceAttributeRead(role, workspacesTable, WORKSPACE_RESOLVER_ATTRIBUTES);
  return { WORKSPACES_TABLE: workspacesTable.tableName };
}

/** The membership reads ({@link grantWorkspaceMembershipReads}' projections) of ONE workspace, `WS#<id>` (3g3-r2b:
 *  the agents' heartbeat checks a default agent's owner is a current member before a run in default's workspace
 *  starts, lambda/agents/heartbeat/handler.py `_owner_left`). Only that id's partition, never another workspace's. */
export function grantOneWorkspaceMembershipReads(role: iam.IRole, workspacesTable: dynamodb.ITable,
  workspace: string): void {
  role.addToPrincipalPolicy(workspaceAttributeReadStatement(workspacesTable, WORKSPACE_RESOLVER_ATTRIBUTES,
    [`WS#${workspace}`], ONE_WORKSPACE_MEMBERSHIP_SID));
}

/** {@link grantOneWorkspaceMembershipReads}' statement's Sid: the flag's own reach in the flagged-vs-unflagged synth
 *  comparisons (lib/app-engineering-workspace.test.ts, lib/utils/engineering-workspace.test.ts). */
const ONE_WORKSPACE_MEMBERSHIP_SID = 'ReadDefaultsMembers';

/**
 * The two reads of a writer's status check, siblings over one statement ({@link grantWorkspaceAttributeRead}: GetItem
 * on `WS#*`, `dynamodb:Attributes` required and held to the list, a projection required), told apart by their lists
 * only. The status alone, with the keys: what a writer of a workspace's data reads of its `META` (LOCKSTEP with
 * lambda/shared/ws_repo.py `STATUS_READ_ATTRIBUTES`, which lambda/shared/test/test_ws_repo_status.py holds equal,
 * and with lambda/stream/src/assistant/session/workspace-status.ts `STATUS_READ_ATTRIBUTES`).
 */
const WORKSPACE_STATUS_ATTRIBUTES = ['pk', 'sk', 'status'] as const;
/** The status and a `MEMBER#` row's `role` (LOCKSTEP with lambda/stream/src/assistant/session/workspace-member.ts
 *  `MEMBER_ROW_ATTRIBUTES`, since 7.25.00): {@link WORKSPACE_STATUS_ATTRIBUTES} and `role`, nothing else. */
const ROLE_AND_STATUS_ATTRIBUTES = ['pk', 'sk', 'role', 'status'] as const;

/**
 * GetItem on voc-workspaces' `WS#*` rows, held to `pk`, `sk` and `status` ({@link WORKSPACE_STATUS_ATTRIBUTES}): a
 * writer's status check (the ingestors, the feedback processor, the aggregator) stops for a workspace that is not
 * `active` (docs/multi-workspace.md, "Export and delete"), and a webhook routes only to an active workspace
 * (lambda/shared/workspace_routing.py). Nothing else of the table: no member row's role, email or name, no Query.
 */
export function grantWorkspaceStatusRead(role: iam.IRole, workspacesTable: dynamodb.ITable): void {
  grantWorkspaceAttributeRead(role, workspacesTable, WORKSPACE_STATUS_ATTRIBUTES);
}

/** What a reader of a workspace's slug guard `SLUG#{slug}` / `META` reads to find the workspace a slug names: the
 *  board pool's PreSignUp trigger (LOCKSTEP with lambda/auth/board_triggers.py `SLUG_GUARD_ATTRIBUTES`, 7.513.00) and
 *  the engagement Lambda's public board page (lambda/shared/ws_repo.py `SLUG_GUARD_READ_ATTRIBUTES`, 7.514.00): its
 *  keys, the workspace id and whether the workspace is deleted. Never its `created_at`. */
const SLUG_GUARD_ATTRIBUTES = ['pk', 'sk', 'workspace_id', 'deleted_at'] as const;

/** GetItem on voc-workspaces' `SLUG#*` guards held to {@link SLUG_GUARD_ATTRIBUTES}, a projection required: a slug
 *  to its workspace, for a reader that is then given the workspace's status read too ({@link grantWorkspaceStatusRead}). */
export function grantWorkspaceSlugGuardRead(role: iam.IRole, workspacesTable: dynamodb.ITable): void {
  grantWorkspaceAttributeRead(role, workspacesTable, SLUG_GUARD_ATTRIBUTES, ['SLUG#*']);
}

/** {@link grantWorkspaceStatusRead}'s statement, for a customer-managed policy to hold instead of a role's own one
 *  (the retention worker's, whose inline policy is at its size margin: lib/stacks/retention-worker.ts). */
export function workspaceStatusReadStatement(workspacesTable: dynamodb.ITable): iam.PolicyStatement {
  return workspaceAttributeReadStatement(workspacesTable, WORKSPACE_STATUS_ATTRIBUTES);
}

/** What the category reprocess reads of a workspace's `META` to know the first day its data can hold: the keys and
 *  `created_at` (LOCKSTEP with lambda/shared/ws_repo.py `CREATED_AT_READ_ATTRIBUTES`, which
 *  lib/stacks/processing-stack-consolidated.test.ts holds equal). */
export const WORKSPACE_CREATED_AT_ATTRIBUTES = ['pk', 'sk', 'created_at'] as const;

/** The status read ({@link grantWorkspaceStatusRead}) and its sibling, GetItem on voc-workspaces' `WS#*` rows held to
 *  {@link WORKSPACE_CREATED_AT_ATTRIBUTES}: a workspace's category reprocess stops when its workspace is not active
 *  (7.28.00) and starts its day walk at its creation (lambda/shared/ws_repo.py `workspace_created_at`). Never a
 *  workspace's name, slug or members. */
export function grantWorkspaceStatusAndCreatedAtReads(role: iam.IRole, workspacesTable: dynamodb.ITable): void {
  grantWorkspaceStatusRead(role, workspacesTable);
  grantWorkspaceAttributeRead(role, workspacesTable, WORKSPACE_CREATED_AT_ATTRIBUTES);
}

/** The reads of a writer that checks a member's role and the workspace's status (the assistant's stream Lambda:
 *  lambda/stream/src/assistant/session/workspace-member.ts at a run's start, workspace-status.ts before each session
 *  write): this statement held to {@link ROLE_AND_STATUS_ATTRIBUTES}, never a workspace's name or slug nor a member's
 *  email. A reader that also tells whether a workspace shares the deployment's data (the stream and the plan step,
 *  {@link grantWorkspaceSharingReads}) holds the slug in a statement of its own beside this one. IAM cannot tell a
 *  `META` from a `MEMBER#` row (both are in `WS#{ws}`), so the code's projections pick the row's own. Returns the
 *  Lambda's `WORKSPACES_TABLE`. */
export function grantWorkspaceRoleAndStatusReads(workspacesTable: dynamodb.ITable, role: iam.IRole): Record<string, string> {
  grantWorkspaceAttributeRead(role, workspacesTable, ROLE_AND_STATUS_ATTRIBUTES);
  return { WORKSPACES_TABLE: workspacesTable.tableName };
}

/** What the plan step and the chat stream read of a workspace's `META` to tell whether it still shares the
 *  deployment's data (its slug: every workspace but default shares until the flip; LOCKSTEP with
 *  lambda/stream/src/assistant/session/workspace-sharing.ts `SLUG_READ_ATTRIBUTES`). Never its name or a member's
 *  email. */
const WORKSPACE_SLUG_ATTRIBUTES = ['pk', 'sk', 'slug'] as const;

/** A reader's role and status reads ({@link grantWorkspaceRoleAndStatusReads}) plus a statement of its own held to
 *  {@link WORKSPACE_SLUG_ATTRIBUTES}, never merged into the first: the plan step (an automation create's refusal at
 *  run time, 7.258.00) and the chat stream (a plan or a write the workspace refuses, before its card, 7.272.00). Like
 *  every grant here it is held to `WS#*` (IAM cannot name the caller's workspace); the code reads a workspace's slug
 *  only for the workspace a request names, and hands its callers a boolean, never the slug. Returns
 *  `WORKSPACES_TABLE`. */
export function grantWorkspaceSharingReads(workspacesTable: dynamodb.ITable, role: iam.IRole): Record<string, string> {
  grantWorkspaceAttributeRead(role, workspacesTable, WORKSPACE_SLUG_ATTRIBUTES);
  return grantWorkspaceRoleAndStatusReads(workspacesTable, role);
}

/** Grants `role` the workspace resolution's reads and its audit row; returns the Lambda's `WORKSPACES_TABLE`. */
export function grantWorkspaceResolution(workspacesTable: dynamodb.ITable, role: iam.Role): Record<string, string> {
  role.addManagedPolicy(resolutionPolicy(role, workspacesTable));
  workspacesTable.encryptionKey?.grant(role, ...KEY_ACTIONS_FOR_WRITE_ONLY_GRANT);
  return { WORKSPACES_TABLE: workspacesTable.tableName };
}

/** A `PLUGIN#{plugin}` / `WS#{ws}` row's key, all a check of whether a workspace enabled a plugin reads
 *  (lambda/shared/workspace_plugin_settings.py `require_plugin_enabled` projects `pk`): with
 *  {@link PLUGIN_ROW_PARTITIONS}, the attribute-limited read the operator APIs and the webhooks hold (7.14.00).
 *  Both key attributes: DynamoDB counts the request's Key in `dynamodb:Attributes`, so with `pk` alone every GetItem
 *  of the row was AccessDenied (7.40.00: Run now in a workspace answered "Failed to open the workspace"). */
export const PLUGIN_ROW_KEY = ['pk', 'sk'] as const;
export const PLUGIN_ROW_PARTITIONS = ['PLUGIN#*'] as const;

/**
 * GetItem on voc-workspaces' `partitions` (default `WS#*`), held to `attributes` (`dynamodb:Attributes`, which must
 * be sent, and a projection required: `dynamodb:Select` `SPECIFIC_ATTRIBUTES` when it is sent), for a role that
 * reads a workspace's row without resolving a member through the policy above: the webhooks' routing read of a
 * `META` (lib/stacks/api-stack.ts), the MCP tokens' membership reads, and a `PLUGIN#` row's key
 * ({@link PLUGIN_ROW_KEY}). A role that attaches the policy needs none (the settings API's erasure routes read a
 * membership through it, lambda/shared/erasure_scope.py, with the resolver's projections, lambda/shared/workspace.py
 * MEMBER_READ_ATTRIBUTES and META_READ_ATTRIBUTES).
 */
export function grantWorkspaceAttributeRead(
  role: iam.IRole, workspacesTable: dynamodb.ITable, attributes: readonly string[], partitions: readonly string[] = ['WS#*'],
): void {
  role.addToPrincipalPolicy(workspaceAttributeReadStatement(workspacesTable, attributes, partitions));
}

/** The migration's freeze row in voc-workspaces (LOCKSTEP with lambda/shared/migration_freeze.py `FREEZE_PARTITION`
 *  and `FREEZE_READ_ATTRIBUTES`): its keys alone are read, its presence is the freeze (docs/multi-workspace.md, "The
 *  scheduled jobs"). */
const MIGRATION_FREEZE_PARTITION = 'MIGRATION#freeze';
const MIGRATION_FREEZE_READ_ATTRIBUTES = ['pk', 'sk'] as const;
/** What voc-retention reads of the freeze row (LOCKSTEP with lambda/shared/migration_freeze.py `HOLD_READ_ATTRIBUTES`,
 *  7.533.00): the keys, the freeze's holder, and M3's hold's start and end, so a run of the deployment's scope
 *  waits while M3's hold stands (TENETS.md D5: at most the hold, four hours). */
const MIGRATION_HOLD_READ_ATTRIBUTES = ['pk', 'sk', 'holder', 'held_at', 'hold_until'] as const;
/** voc-workspaces' migration partitions, the freeze row's and the mark's (the agents API's merged statement). */
const MIGRATION_PARTITIONS = 'MIGRATION#*';

/** GetItem on the freeze row's one partition, its keys only: a scheduled job skips the deployment's branch while M3's
 *  freeze is set, and (M3-2, 7.551.00) a role that refuses writes under the freeze reads it beside
 *  {@link grantMigrationMarkRead}. Nothing else of the table, and never a write. */
export function grantMigrationFreezeRead(role: iam.IRole, workspacesTable: dynamodb.ITable): void {
  grantWorkspaceAttributeRead(role, workspacesTable, MIGRATION_FREEZE_READ_ATTRIBUTES, [MIGRATION_FREEZE_PARTITION]);
}

/** What voc-retention reads and writes of default's saved review link rows (LOCKSTEP with
 *  lambda/jobs/retention/saved_links.py `SAVED_LINK_ATTRIBUTES`, 7.539.00): the keys and the saved link. */
const SAVED_LINK_ATTRIBUTES = ['pk', 'sk', 'link'] as const;

/** GetItem and UpdateItem of a workspace partition (`partition`: `WS#<workspace id shape>`), the keys and `link`
 *  only (no Query: the rows are read by their exact keys, from default's link registry): the erasure by email
 *  de-identifying default's saved review link rows while M3's freeze stands (lambda/jobs/retention/saved_links.py).
 *  IAM holds the partition and the attributes, not the sort key: the code holds it to `MIGRATION#docshare#` rows of
 *  the workspace the mark names. */
export function savedReviewLinksStatement(workspacesTable: dynamodb.ITable, partition: string): iam.PolicyStatement {
  return new iam.PolicyStatement({
    sid: 'SavedReviewLinks',
    actions: ['dynamodb:GetItem', 'dynamodb:UpdateItem'],
    resources: [workspacesTable.tableArn],
    conditions: {
      'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': [partition] },
      'ForAllValues:StringEquals': { 'dynamodb:Attributes': [...SAVED_LINK_ATTRIBUTES] },
      // an update limited to these attributes never reads the whole row back (ALL_OLD, ALL_NEW)
      StringEqualsIfExists: { 'dynamodb:Select': 'SPECIFIC_ATTRIBUTES', 'dynamodb:ReturnValues': ['NONE'] },
      // and a GetItem names its attributes: without a projection ForAllValues would pass and the whole row be read
      Null: { 'dynamodb:Attributes': 'false' },
    },
  });
}

/** The migration's mark (lambda/shared/migration_mark.py `MARK_KEY`, LOCKSTEP with `MARK_READ_ATTRIBUTES`, and
 *  lambda/stream/src/assistant/runtime/deployment-freeze.ts `MARK_READ_ATTRIBUTES`): its keys and where the deployment
 *  moved (`migrated_to`), on its one partition. */
export const MIGRATION_MARK_PARTITION = 'MIGRATION#mark';
export const MIGRATION_MARK_READ_ATTRIBUTES = ['pk', 'sk', 'migrated_to'] as const;

/** GetItem on the mark's one partition, its keys and `migrated_to` only: the old webhook address delivers into the
 *  workspace the mark names once writes open (plugins/_shared/base_webhook.py, 7.465.00), and (M3-2, 7.551.00) a
 *  role that refuses writes under the freeze refuses those in the workspace the mark names, reading the mark only
 *  while the freeze stands (lambda/shared/deployment_freeze.py); nothing is refused after the close. And (7.581.00)
 *  every scheduled job that reads the freeze, but the cost rollup, reads the mark beside it, leaving the deployment's
 *  branch once moved (lambda/shared/migration_mark.py `deployment_branch_closed`); the cost rollup reads the freeze
 *  alone, since the deployment's cost row is kept after the move. And (7.586.00) the email intake, whose aliases'
 *  mail is default's once moved (lambda/shared/workspace_routing.py `route_marked`). Never a write. */
export function grantMigrationMarkRead(role: iam.IRole, workspacesTable: dynamodb.ITable): void {
  grantWorkspaceAttributeRead(role, workspacesTable, MIGRATION_MARK_READ_ATTRIBUTES, [MIGRATION_MARK_PARTITION]);
}

/** LOCKSTEP with lambda/jobs/retention/gone_copies.py `RECORD_ATTRIBUTES` (7.611.00). */
export const GONE_RECORD_ATTRIBUTES = ['pk', 'sk', 'gone', 'parts', 'pages'] as const;

/** voc-retention's `erase_gone_copies` (7.611.00, the owner's item 1 of 12-15): it reads M3's records of the sources
 *  gone since M2 copied them (scripts/workspaces/migrate_copy.py `objects_gone_records`, in default's control
 *  partition) each by its own key, a GetItem of `GONE_RECORD_ATTRIBUTES` only on `partition` (a workspace's), never a
 *  Query: the role reads no row it cannot name (a Query would list every `MEMBER#{sub}` key). Its deletes and
 *  tombstones take the grants the erasure of default's copies already has, so this is its one new grant. */
export function goneReadStatement(workspacesTable: dynamodb.ITable, partition: string): iam.PolicyStatement {
  return workspaceAttributeReadStatement(workspacesTable, GONE_RECORD_ATTRIBUTES, [partition], 'ReadGoneCopiesRecords');
}

/** The retention worker's read of the freeze row, for its migration policy to hold: its keys (7.460.00: its reach
 *  past the mark lasts only while the freeze row stands) and M3's hold (7.533.00: `MIGRATION_HOLD_READ_ATTRIBUTES`,
 *  lambda/jobs/retention/migration_hold.py). One key, GetItem only, never a write. */
export function migrationHoldReadStatement(workspacesTable: dynamodb.ITable): iam.PolicyStatement {
  return workspaceAttributeReadStatement(workspacesTable, MIGRATION_HOLD_READ_ATTRIBUTES, [MIGRATION_FREEZE_PARTITION]);
}

/** {@link grantMigrationFreezeRead}'s statement, its keys only, which the stack's workspace-resolution policy holds
 *  (M3-2, 7.551.00; the retention worker's migration policy holds {@link migrationHoldReadStatement}, 7.533.00). */
function migrationFreezeReadStatement(workspacesTable: dynamodb.ITable): iam.PolicyStatement {
  return workspaceAttributeReadStatement(workspacesTable, MIGRATION_FREEZE_READ_ATTRIBUTES, [MIGRATION_FREEZE_PARTITION]);
}

/** {@link grantMigrationMarkRead}'s statement, which the stack's workspace-resolution policy holds (M3-2). */
function migrationMarkReadStatement(workspacesTable: dynamodb.ITable): iam.PolicyStatement {
  return workspaceAttributeReadStatement(workspacesTable, MIGRATION_MARK_READ_ATTRIBUTES, [MIGRATION_MARK_PARTITION]);
}

/** The `default` slug's guard (lambda/shared/platform_workspaces.py `DEFAULT_GUARD_KEY`, LOCKSTEP with
 *  `DEFAULT_GUARD_ATTRIBUTES`, and lambda/stream/src/assistant/runtime/deployment-freeze.ts `GUARD_READ_ATTRIBUTES`):
 *  its keys and the workspace it names, on its one partition (the retention worker reads the same, its own copy). */
const DEFAULT_GUARD_PARTITION = 'SLUG#default';
const DEFAULT_GUARD_READ_ATTRIBUTES = ['pk', 'sk', 'workspace_id'] as const;

/** GetItem on the `default` slug's guard, its keys and `workspace_id` only (M3-2): a role that refuses writes
 *  under the freeze refuses those in the workspace the guard names too, mark or no mark, reading it only while the
 *  freeze stands (lambda/shared/deployment_freeze.py). Never a write. */
export function grantDefaultGuardRead(role: iam.IRole, workspacesTable: dynamodb.ITable): void {
  role.addToPrincipalPolicy(defaultGuardReadStatement(workspacesTable));
}

/** The three reads of a role that refuses writes under M3's freeze and does not attach the resolution policy:
 *  {@link grantMigrationFreezeRead}, {@link grantMigrationMarkRead} and {@link grantDefaultGuardRead}, in that order,
 *  each its own statement (a thin sequence of the existing helpers, M3-2). */
export function grantFreezeRefusalReads(role: iam.IRole, workspacesTable: dynamodb.ITable): void {
  grantMigrationFreezeRead(role, workspacesTable);
  grantMigrationMarkRead(role, workspacesTable);
  grantDefaultGuardRead(role, workspacesTable);
}

/** {@link grantDefaultGuardRead}'s statement, which the stack's workspace-resolution policy holds too. */
function defaultGuardReadStatement(workspacesTable: dynamodb.ITable): iam.PolicyStatement {
  return workspaceAttributeReadStatement(workspacesTable, DEFAULT_GUARD_READ_ATTRIBUTES, [DEFAULT_GUARD_PARTITION]);
}

/**
 * {@link grantWorkspaceMembershipReads}, the freeze row, the cut-over's mark and the `default` slug's guard in ONE
 * statement: GetItem on `WS#*`, `MIGRATION#*` and `SLUG#default`, held to the union of the resolver's projections,
 * `migrated_to` and `workspace_id`. For the agents API only (M3-2): with the engineering agents on, its inline policy
 * is at IAM's size, and a statement of its own for any of the three splits it into an overflow policy, one resource
 * more (lib/stacks/api-stack-freeze-read.test.ts pins both); naming the freeze row's and the mark's partitions apart
 * does too, once the guard is in (measured), so the two are `MIGRATION#*`: voc-workspaces has no other
 * `MIGRATION#` partition (its migration records are sort keys under `WS#{d}`; scripts/workspaces/migration_families.py
 * places every form, and lambda/shared/test/test_freeze_rows_attributes.py pins that these two are the only ones).
 * Returns `WORKSPACES_TABLE`.
 *
 * The union means the role may read any of those names on any of those rows, so what keeps it to what the code reads
 * is what each row holds (lambda/shared/test/test_freeze_rows_attributes.py pins the writers): the freeze row holds
 * its keys, `holder`, `frozen_at`, `release` and `operator` (scripts/workspaces/migrate_cutover.py `freeze_row_for`),
 * and, set on it later (7.533.00, `set_freeze_attributes`), the hold's `hold_until` and `held_at` and step 7's
 * `opening_begun_at`;
 * the mark its keys, `migrated_to`, `release`, `summary`, `marked_at`, `operator` and `holder`
 * (scripts/workspaces/migrate_mark.py `mark_row_for`); the guard its keys, `workspace_id` and `created_at`. None holds
 * `role`, `status`, `name` or `slug`, the freeze row no `migrated_to` or `workspace_id`, the mark no `workspace_id`
 * and the guard no `migrated_to`, so the role reads nothing of them but what the code reads (their keys, `migrated_to`
 * of the mark, `workspace_id` of the guard). On `WS#*` it may read a `migrated_to` or a `workspace_id` on any `WS#`
 * row that holds one (no `META` or `MEMBER#` row does).
 */
export function grantWorkspaceMembershipWithFreezeRead(workspacesTable: dynamodb.ITable, role: iam.IRole): Record<string, string> {
  role.addToPrincipalPolicy(workspaceAttributeReadStatement(workspacesTable,
    [...new Set([...WORKSPACE_RESOLVER_ATTRIBUTES, ...MIGRATION_MARK_READ_ATTRIBUTES, ...DEFAULT_GUARD_READ_ATTRIBUTES])],
    ['WS#*', MIGRATION_PARTITIONS, DEFAULT_GUARD_PARTITION]));
  return { WORKSPACES_TABLE: workspacesTable.tableName };
}

/** {@link grantWorkspaceAttributeRead}'s statement, for a customer-managed policy to hold instead of a role's own one
 *  (the retention worker's `created_at` read, 7.96.00: lib/stacks/retention-worker.ts `grantFeedbackIndexReads`). */
export function workspaceAttributeReadStatement(
  workspacesTable: dynamodb.ITable, attributes: readonly string[], partitions: readonly string[] = ['WS#*'],
  sid?: string,
): iam.PolicyStatement {
  return new iam.PolicyStatement({
    sid, actions: ['dynamodb:GetItem'], resources: [workspacesTable.tableArn],
    conditions: {
      ...leadingKeys([...partitions]),
      'ForAllValues:StringEquals': { 'dynamodb:Attributes': [...attributes] },
      StringEqualsIfExists: { 'dynamodb:Select': 'SPECIFIC_ATTRIBUTES' },
      // A GetItem that names no attributes carries no `dynamodb:Attributes`, which `ForAllValues` alone would let
      // through with the whole row: it is refused (every caller sends a projection).
      Null: { 'dynamodb:Attributes': 'false' },
    },
  });
}

/**
 * The same resolution for a data-path or operator API whose role uses the user pool for nothing else (the metrics
 * API, the feedback edits, the integrations and scrapers APIs; lambda/shared/workspace_request.py): the stack's one
 * policy above, plus the live platform-admin check's Cognito `AdminListGroupsForUser` and `AdminGetUser` on the pool.
 * Returns the resolver's environment, `WORKSPACES_TABLE` and `USER_POOL_ID`.
 */
export function grantRequestWorkspace(
  workspacesTable: dynamodb.ITable, role: iam.Role, userPool: cognito.IUserPool,
): Record<string, string> {
  userPool.grant(role, 'cognito-idp:AdminListGroupsForUser', 'cognito-idp:AdminGetUser');
  return { ...grantWorkspaceResolution(workspacesTable, role), USER_POOL_ID: userPool.userPoolId };
}

/**
 * A workspace prototype version's save claims its pin form's lookup row, which the public pin submit finds the form by
 * (lambda/shared/workspace_routing.py `hold_lookup`: the projects API's `version_from_html`, and since 3h-S7's build the
 * document generator's prototype build): a conditional PutItem of a new row and, when it is already there (a replay),
 * one consistent GetItem to check it names the same workspace. Nothing else of the table and no delete (no projects
 * route or job deletes one; a workspace's hard delete removes its rows by its own role). The put is held to the
 * attributes the claim writes (`PIN_FORM_LOOKUP_ATTRIBUTES`, 7.372.00): an overwrite IAM allows carries routing fields
 * only. One customer-managed policy per stack (the owner's decision, 7.355.00's Open: one resource of the stack's
 * headroom), because the projects role's inline policy is at its size check; the audit-row guard puts its Denies here
 * too, not inline (lib/stacks/api-stack-mcp.test.ts).
 */
function pinFormLookupPolicy(stack: cdk.Stack, workspacesTable: dynamodb.ITable): iam.ManagedPolicy {
  const existing = stack.node.tryFindChild(PIN_FORM_LOOKUP_POLICY_ID);
  if (existing instanceof iam.ManagedPolicy) return existing;
  return new iam.ManagedPolicy(stack, PIN_FORM_LOOKUP_POLICY_ID, {
    description: 'A workspace prototype pin form\'s lookup row in the workspaces table (put and get, no delete)',
    statements: [
      // lambda/shared/test/test_workspace_routing.py ties the attribute list to the claim's item.
      keyScopedWriteStatement(workspacesTable, ['PutItem'], [PIN_FORM_LOOKUP_PARTITION], [...PIN_FORM_LOOKUP_ATTRIBUTES]),
      new iam.PolicyStatement({
        actions: ['dynamodb:GetItem'], resources: [workspacesTable.tableArn],
        conditions: leadingKeys([PIN_FORM_LOOKUP_PARTITION]),
      }),
    ],
  });
}

/** `role` may claim a workspace pin form's lookup row: the stack's one {@link pinFormLookupPolicy}, attached by the role
 *  (so its functions deploy after it), and the table key's write actions; the table's name for its environment. */
export function grantPinFormLookup(role: iam.Role, workspacesTable: dynamodb.ITable): Record<string, string> {
  role.addManagedPolicy(pinFormLookupPolicy(cdk.Stack.of(role), workspacesTable));
  workspacesTable.encryptionKey?.grant(role, ...KEY_ACTIONS_FOR_WRITE_ONLY_GRANT);
  return { WORKSPACES_TABLE: workspacesTable.tableName };
}

