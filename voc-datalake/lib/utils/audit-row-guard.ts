/**
 * Audit rows can be changed or removed by no role, and written only by their writer (TENETS.md D4; wave C owner
 * decision 4: audit trails never expire, and only their writer can write them).
 *
 * Audit, tombstone and delete-record rows live under partition keys that start with `AUDIT#`, in the tables that
 * hold them ({@link AuditRowTables}): voc-aggregates (`AUDIT#retention`, `AUDIT#tombstone#<source>`, written by
 * voc-retention; `AUDIT#delete` for a design reference's copies, written by the settings API, and for a deployment
 * feedback form, written by the feedback forms API (7.55.00), and for the deployment's cleared validation trail,
 * written by the logs API (7.77.00); `AUDIT#platform-admins`,
 * a grant or revoke of the platform-admins group, written by the users API) and voc-projects /
 * voc-participants / voc-feature-requests / voc-conversations (`AUDIT#delete`, written by the API that deletes the
 * artifact, lambda/shared/delete_audit.py, which only PUTs a new row) and voc-workspaces (`AUDIT#WS#<ws>`, a platform
 * admin's entry into a workspace, the workspace's creation and its membership changes, written by the workspaces
 * API, lambda/shared/workspace.py, platform_workspaces.py and workspace_members.py; a deleted user's membership
 * removals, written by the users API, `AUDIT#WS#*` only; a platform admin's entry through the metrics API or the
 * feedback edits, each `AUDIT#WS#*` only; a trial's end, voc-trial-expiry, `AUDIT#WS#*` only (7.71.00); a workspace's
 * hard delete, voc-workspace-delete: its tombstones,
 * `AUDIT#tombstone#*` only, in voc-aggregates, and `AUDIT#workspace-deletes` only in voc-workspaces, where the
 * workspaces API writes that partition's request and cancel rows). Since 7.106.00 a workspace's own audit partitions
 * too, `WS#{ws}#AUDIT#…` (voc-projects' `WS#{ws}#AUDIT#product_context`, a product proposal accept's, written by the
 * projects API inside the accept's transaction). Since 8.00.00 voc-agents too (the engineering audit and the
 * repository connections' audit, written by the agents API: decision #14, stream A2), and voc-engineering's `WS#default#AUDIT#…` (the broker's host writes' audit under the
 * deployment's engineering scope: decision #9), and since stream A3 the engineering settings' history in voc-agents and
 * the skills' and Registry cards' history in voc-engineering (`…#AUDIT#engineering#settings#…`, `#skill#…`, `#card#…`,
 * written by the agents API), and since stream A5 the runs' history rows (`…#AUDIT#engineering#run#<run>`, written by the
supervisor, the delivery function, the start function and the board). Every role that can write in one of those tables
gets, on it, an
 * explicit Deny pinned by `dynamodb:LeadingKeys` to `AUDIT#*` and `WS#{one id}#AUDIT#*`:
 *
 *   - a table the role is that table's audit writer for: Deny DeleteItem, UpdateItem and BatchWriteItem (no audit
 *     row is ever changed or removed, a batch delete included; every writer puts its rows one PutItem at a time; the one
 *     exception since 8.00.00, G104: voc-retention's replacement of a +1 delete record's email-derived id,
 *     {@link AUDIT_ID_REPLACERS}, an update of that one partition's named attributes only);
 *   - every other table it writes: ONE Deny of those actions plus PutItem (it cannot forge, overwrite, change or
 *     remove one). Each table's ARN appears in one of the two statements only, to keep the policies small;
 *   - a writer limited to one audit partition (the settings API's `AUDIT#delete` and, since 7.122.00, a scope's
 *     `AUDIT#source_default` and `WS#{ws}#AUDIT#source_default`; the feedback forms and logs APIs' `AUDIT#delete` and the
 *     users API's `AUDIT#platform-admins` in voc-aggregates; the users API's `AUDIT#WS#*` in voc-workspaces): Deny
 *     PutItem and BatchWriteItem on every OTHER audit partition (it cannot forge a retention row or a tombstone).
 *
 * The audit writers are NAMED ({@link AUDIT_WRITERS}: the role that runs the code writing that table's audit rows),
 * not inferred from the grants: a role that can delete in a table (the verification fixture provider, an operational
 * cleanup) is not thereby allowed to write its audit trail. An explicit Deny wins over every Allow, so a later broad
 * grant cannot reopen the rows.
 *
 * `ForAnyValue:StringLike`, not `ForAllValues`: in a Deny, `ForAllValues` would let a batch that mixes one audit key
 * with any other key through; `ForAnyValue` denies the request when ANY partition key it names matches, and is
 * false when the request names none (https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_policies_condition-single-vs-multi-valued-context-keys.html,
 * https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/specifying-conditions.html). The one-partition
 * Deny adds `ForAnyValue:StringNotEquals` on that partition (both operators must hold): a key that is an audit key
 * and not the writer's own is refused.
 *
 * Inline, on each role's default policy (at most three statements, the tables it writes), not a managed policy per
 * stack: no new resource against the VocApiStack ceiling, and the size stays far under the 10,240-character inline
 * quota (api-stack-mcp.test.ts). A customer-managed policy that writes a guarded table is guarded the same way, its
 * Denies in the policy itself (it is attached to roles the guard cannot list), and a writer may be named by that
 * policy's path (the stack's workspace-resolution policy, lib/utils/workspace-resolution-grants.ts). A role may name a
 * customer-managed policy of its own for its Denies instead ({@link guardDeniesIn}, 8.00.00: the retention worker). Applied by
 * applyAppAspects (lib/utils/app-aspects.ts), after every grant and before the exact-grants rewrite, in bin/ and in
 * every per-stack test fixture.
 */
import type * as dynamodb from 'aws-cdk-lib/aws-dynamodb';
import * as iam from 'aws-cdk-lib/aws-iam';
import type { IConstruct } from 'constructs';
import { z } from 'zod';
import { WORKSPACE_ID_PATTERN } from '../stacks/core-buckets';
import { DEFAULT_ENGINEERING_SCOPE } from './engineering-workspace';
import { PolicyStatementSchema, StatementResourceSchema } from './policy-statement-schema';
import { addRoleDeny } from './role-denies';
import { WRITE_AUDIT_PARTITION } from './write-audit-grants';
import { PIN_FORM_LOOKUP_POLICY_ID, WORKSPACE_RESOLUTION_POLICY_ID } from './workspace-resolution-grants';

/** The partition-key pattern of every deployment-wide audit row. */
const AUDIT_PARTITION_PATTERN = 'AUDIT#*';
/**
 * A workspace's own audit partitions, `WS#{ws}#AUDIT#…` (7.106.00: a product proposal accept's
 * `WS#{ws}#AUDIT#product_context`, lambda/shared/product_proposals.py `audit_pk`, written inside the accept's
 * transaction, which a workspace's writes keep under `WS#{ws}#`). One workspace id per pattern
 * (`WORKSPACE_ID_PATTERN`'s 26 `?`), never `WS#*#AUDIT#*`: IAM's `*` also matches `#`, so that would reach any
 * workspace row whose key holds `#AUDIT#` further on (a source or a project named so).
 */
const WORKSPACE_AUDIT_PARTITION_PATTERN = `WS#${WORKSPACE_ID_PATTERN}#AUDIT#*`;
/**
 * (8.00.00, the owner's decision #9) The deployment's engineering scope's audit partitions, `WS#default#AUDIT#…`
 * (voc-engineering: the broker's host writes' audit, lambda/engineering/connectors/records.py `hostwrite_pk`; a
 * workspace's are `WORKSPACE_AUDIT_PARTITION_PATTERN`'s). Exact up to `#AUDIT#`: no other row's key starts so.
 */
const ENGINEERING_SCOPE_AUDIT_PARTITION_PATTERN = `WS#${DEFAULT_ENGINEERING_SCOPE}#AUDIT#*`;
/** (8.00.00, decision #14) The engineering audit's partitions in voc-agents (engineering_settings_view.py
 *  `engineering_audit_pk`): the deployment's and one workspace id's; and (stream A2) under them the repository
 *  connections' audit, `AUDIT#engineering#connections` and `WS#{ws}#AUDIT#engineering#connections`
 *  (lambda/engineering/connectors/connections.py `audit_partition`): the bare partition and `#*` under it, per scope
 *  (REVIEW-3 cdk-iam-02: a trailing `*` right after `engineering` also matched `AUDIT#engineeringX`; the two more keys
 *  take the Agents API's inline policy from 4,894 to 4,969 characters, under its 70% check of 10,240,
 *  api-stack-mcp.test.ts). Since stream A3 the engineering settings' history
 *  is under them too (`…#AUDIT#engineering#settings#<which>`, lambda/shared/engineering_settings_rows.py
 *  `history_partition`): the agents API writes it, with no change here. No other audit partition of voc-agents starts
 *  so. */
const ENGINEERING_AUDIT_PARTITIONS = ['AUDIT#engineering', 'AUDIT#engineering#*', `WS#${WORKSPACE_ID_PATTERN}#AUDIT#engineering`,
  `WS#${WORKSPACE_ID_PATTERN}#AUDIT#engineering#*`];
/** (8.00.00, stream A4) An agent's pause and resume history in voc-agents (lambda/shared/agents_store.py
 *  `agent_history_partition`, ws_repo.py `agent_history_pk`): `AUDIT#agent#<id>` and `WS#{ws}#AUDIT#agent#<id>`, each
 *  row naming the person by their sub alone. */
const AGENT_HISTORY_PARTITIONS = ['AUDIT#agent#*', `WS#${WORKSPACE_ID_PATTERN}#AUDIT#agent#*`];
/** (8.00.00, stream A3) The skills' and the Registry cards' history partitions under each engineering scope
 *  (engineering/skills/store.py `_log_pk`, engineering/registry/cards.py `_log_pk`; api-assistant-lambdas.ts
 *  `SkillAndCardHistory`). */
const historyPartitions = (kind: string): string[] => [
  `WS#${DEFAULT_ENGINEERING_SCOPE}#AUDIT#engineering#${kind}#*`, `WS#${WORKSPACE_ID_PATTERN}#AUDIT#engineering#${kind}#*`];
const ENGINEERING_HISTORY_PARTITIONS = ['skill', 'card', 'knowledge', 'memory'].flatMap(historyPartitions);
/** (Stream A4) The skills' history partitions alone: the proposal writer's (engineering-proposals.ts). */
const SKILL_HISTORY_PARTITIONS = historyPartitions('skill');
/** (Stream A5) The runs' audit partitions, their history rows' (`RUNLOG#`, `TASKLOG#`: lambda/engineering/run_history.py
 *  `history_pk`; engineering-core-writes.ts `RunHistory`). */
const RUN_HISTORY_PARTITIONS = historyPartitions('run');
/** (Stream A5) The holders that write them: the supervisor's, the start function's and the board's VocCoreStack writes
 *  policies (engineering-core-writes.ts), the delivery function's role (a wake's decision point or re-post, inline) and
 *  the supervisor's role itself (its inline policy keeps its registries' delete: a writer of voc-engineering there, so
 *  its Denies there must not cancel its writes policy's put). */
const RUN_HISTORY_WRITERS = ['/EngineeringSupervisorWritesPolicy', '/EngineeringStartWritesPolicy',
  '/EngineeringBoardWritesPolicy', '/EngineeringRuntime/EngineeringDeliveryRole', '/EngineeringRuntime/EngineeringSupervisorRole'];
/** The broker's host writes' audit partitions under each engineering scope (engineering-broker.ts `HostWriteAudit`). */
const HOSTWRITE_AUDIT_PARTITIONS = [`WS#${DEFAULT_ENGINEERING_SCOPE}#AUDIT#hostwrite#*`,
  `WS#${WORKSPACE_ID_PATTERN}#AUDIT#hostwrite#*`];
/** The deployment's write audit, one partition a day (8.00.00, G136 and G139: lib/utils/write-audit-grants.ts). The
 *  projects, engagement, chat and workspaces APIs write it as their tables' audit writers; every other API that
 *  installs the write audit, a writer of a few voc-aggregates partitions, names it. */
const WRITE_AUDIT_PARTITION_PATTERN = WRITE_AUDIT_PARTITION;
/** Sids of the statements this module adds. */
export const AUDIT_DENY_CHANGE_SID = 'DenyAuditRowChanges';
export const AUDIT_DENY_WRITE_SID = 'DenyAuditRowWritesByNonWriters';
export const AUDIT_DENY_OTHER_PARTITION_SID = 'DenyAuditRowWritesOutsideOwnPartition';

/** The actions that write a table (one-writer-rows.ts reads them too). */
export const WRITE_ACTIONS: ReadonlySet<string> = new Set(['dynamodb:PutItem', 'dynamodb:UpdateItem',
  'dynamodb:DeleteItem', 'dynamodb:BatchWriteItem', 'dynamodb:*']);

/** The tables that hold `AUDIT#*` rows, named like VocCoreStack's properties (a stack or a fixture's props fit). */
export interface AuditRowTables {
  readonly aggregatesTable?: dynamodb.ITable;
  readonly projectsTable?: dynamodb.ITable;
  readonly participantsTable?: dynamodb.ITable;
  readonly featureRequestsTable?: dynamodb.ITable;
  readonly conversationsTable?: dynamodb.ITable;
  readonly workspacesTable?: dynamodb.ITable;
  /** voc-engineering (7.84.00): the agents' memory erasure's tombstone and delete record (built only with the
   *  engineering agents, on by default). */
  readonly engineeringTable?: dynamodb.ITable;
  /** voc-agents (8.00.00, the owner's decision #14; the PR #606 review, engineering-19): the engineering audit, the
   *  deployment's `AUDIT#engineering` and a workspace's `WS#{ws}#AUDIT#engineering`
   *  (lambda/shared/engineering_settings_view.py `engineering_audit_pk`), and the repository connections' audit
   *  under them (`…#AUDIT#engineering#connections`, lambda/engineering/connectors/connections.py `audit_partition`). */
  readonly agentsTable?: dynamodb.ITable;
}

/** An audit writer of one table, by the construct-path suffix of its role (or of a customer-managed policy). */
export interface NamedAuditWriter {
  readonly table: dynamodb.ITable;
  readonly rolePathSuffixes: readonly string[];
  /** The one audit partition it may put (or the few exact ones); absent = any `AUDIT#*` partition. */
  readonly partitionKey?: string | readonly string[];
}

export interface AuditGuardOptions {
  readonly tables: readonly dynamodb.ITable[];
  readonly writers: readonly NamedAuditWriter[];
  /** (8.00.00, G104) The id replacements allowed ({@link AuditIdReplacer}); none when absent. */
  readonly idReplacers?: readonly GuardIdReplacer[];
  /** (8.00.00, the owner's decision #9) The tables that also hold the deployment's engineering scope's audit
   *  partitions (`WS#default#AUDIT#…`): voc-engineering; none when absent. */
  readonly engineeringScopeTables?: readonly dynamodb.ITable[];
}

/** An id replacement on one table, by a part of its holders' construct paths. */
interface GuardIdReplacer {
  readonly table: dynamodb.ITable;
  readonly holderPathPart: string;
  readonly partitionKey: string;
}

/** One named audit writer: a table, the role (or policy) by its construct-path suffix, the partitions it may put. */
interface AuditWriterEntry {
  readonly table: keyof AuditRowTables;
  readonly rolePathSuffix: string;
  readonly partitionKey?: string | readonly string[];
}

/** The write audit's writers of voc-aggregates (8.00.00, G139), each of `AUDIT#write#*` alone. */
function writeAuditWriters(rolePathSuffixes: readonly string[]): AuditWriterEntry[] {
  return rolePathSuffixes.map((rolePathSuffix) => (
    { table: 'aggregatesTable', rolePathSuffix, partitionKey: WRITE_AUDIT_PARTITION_PATTERN }));
}

/** Every audit writer, per table (lambda/shared/delete_audit.py's callers, voc-retention, shared/workspace.py). Each entry is pinned over
 *  the whole app by audit-row-guard.test.ts. */
const AUDIT_WRITERS: readonly AuditWriterEntry[] = [
  // voc-retention: AUDIT#retention (run rows) and AUDIT#tombstone#<source> (one per deleted item, batched), which
  // since 7.170.00 includes AUDIT#tombstone#prioritization (one record and one outcome per erasure job by email, naming
  // no board, row or person: lambda/jobs/retention/board_ballots.py, put only if new).
  // Every AUDIT# partition of voc-aggregates (no partitionKey): its tombstones' partitions are one per source.
  { table: 'aggregatesTable', rolePathSuffix: '/RetentionWorker/RetentionRole' },
  // The settings API (and its assist twin, same role): the AUDIT#delete row of an archived design reference's copies;
  // since 7.122.00 a change of a scope's default PII policy (PUT /settings/sources, in the row's transaction): the
  // deployment's AUDIT#source_default and a workspace's WS#{ws}#AUDIT#source_default (one workspace id per pattern);
  // since 7.618.00 an admin's Check again of the models (POST /settings/model/check, AUDIT#model_check); since
  // 8.00.00 an admin's resolution of a deployment erasure's participants part (AUDIT#erasure_resolutions,
  // lambda/shared/erasure_resolution.py) and (G136) the deployment's write audit, one partition a day
  // (AUDIT#write#<day>, lambda/shared/write_audit.py).
  { table: 'aggregatesTable', rolePathSuffix: '/SettingsLambdaRole',
    partitionKey: ['AUDIT#delete', 'AUDIT#source_default', `WS#${WORKSPACE_ID_PATTERN}#AUDIT#source_default`,
      'AUDIT#model_check', 'AUDIT#erasure_resolutions', WRITE_AUDIT_PARTITION_PATTERN] },
  // The users API: a grant or revoke of the platform-admins group (AUDIT#platform-admins, lambda/api/users_handler.py).
  // The feedback forms (7.55.00): a deployment form's delete (AUDIT#delete, lambda/api/feedback_form_handler.py through
  // shared/delete_audit.py record_delete_once; a workspace form's goes to voc-workspaces, below); since 8.00.00 (G136)
  // the deployment's write audit (AUDIT#write#<day>).
  { table: 'aggregatesTable', rolePathSuffix: '/FeedbackFormLambdaRole',
    partitionKey: ['AUDIT#delete', WRITE_AUDIT_PARTITION_PATTERN] },
  // The logs API (7.77.00): the deployment's cleared validation trail (AUDIT#delete, lambda/api/logs_handler.py through
  // shared/delete_audit.py record_delete_first; a workspace's clear goes to voc-workspaces' AUDIT#WS#); since 8.00.00
  // (G139) the deployment's write audit (AUDIT#write#<day>).
  { table: 'aggregatesTable', rolePathSuffix: '/LogsLambdaRole',
    partitionKey: ['AUDIT#delete', WRITE_AUDIT_PARTITION_PATTERN] },
  // and since 8.00.00 (G139) its write audit (AUDIT#write#<day>; a username in a path is never kept).
  { table: 'aggregatesTable', rolePathSuffix: '/UsersLambdaRole',
    partitionKey: ['AUDIT#platform-admins', WRITE_AUDIT_PARTITION_PATTERN] },
  // Project, persona, document, revision, product doc and comment deletes (the projects API and its assist twin);
  // a replace regeneration's removed personas (the persona generator).
  { table: 'projectsTable', rolePathSuffix: '/ProjectsLambdaRole' },
  { table: 'projectsTable', rolePathSuffix: '/PersonaGeneratorRole' },
  // (8.00.00, G139) The MCP tokens API: a mint's, a revoke's and a consent's write audit row, the deployment's in
  // voc-projects (AUDIT#write#<day> alone; a workspace's in its AUDIT#WS#, below).
  { table: 'projectsTable', rolePathSuffix: '/TokensApiRole', partitionKey: WRITE_AUDIT_PARTITION_PATTERN },
  { table: 'workspacesTable', rolePathSuffix: '/TokensApiRole', partitionKey: 'AUDIT#WS#*' },
  // (8.00.00, G123) voc-projects' TTL removals, each recorded (kind ttl_expired, put only if new): its AUDIT#delete
  // only, built only with -c enableProjectsTtl=true (lib/stacks/projects-ttl-audit.ts).
  { table: 'projectsTable', rolePathSuffix: '/ProjectsTtlAudit/Role', partitionKey: 'AUDIT#delete' },
  // Lists, people (participant erasure tombstones too), boards, requests and +1s.
  { table: 'participantsTable', rolePathSuffix: '/EngagementLambdaRole' },
  // voc-retention (7.72.00, projects 3g2): an erasure by email's participant erasure writes the person's tombstone
  // (AUDIT#tombstone#participant) and delete record (AUDIT#delete), each put only if new; those two partitions only
  // (its PutItem grant names them too: lib/stacks/retention-participants.ts `PARTICIPANT_ACCESS`).
  { table: 'participantsTable', rolePathSuffix: '/RetentionWorker/RetentionRole',
    partitionKey: ['AUDIT#tombstone#participant', 'AUDIT#delete'] },
  // Its reads policy (7.84.00, attached to that role alone) holds the participants' UpdateItem, so the guard guards it
  // in itself: named a writer of the same two partitions, it carries the change Deny and the other-partition Deny, never
  // a Deny of the role's own puts (an explicit Deny in any policy of the role would cancel the role's inline Allow).
  { table: 'participantsTable', rolePathSuffix: '/RetentionWorker/RetentionReadsPolicy',
    partitionKey: ['AUDIT#tombstone#participant', 'AUDIT#delete'] },
  { table: 'featureRequestsTable', rolePathSuffix: '/EngagementLambdaRole' },
  // A deleted conversation.
  { table: 'conversationsTable', rolePathSuffix: '/ChatLambdaRole' },
  // (8.00.00, G18) A workspace's deleted conversation's record copied into its own audit (AUDIT#WS#<ws> only,
  // lambda/shared/delete_audit.py workspace_twin); the persona generator's the same for a workspace's replaced personas.
  { table: 'workspacesTable', rolePathSuffix: '/ChatLambdaRole', partitionKey: 'AUDIT#WS#*' },
  { table: 'workspacesTable', rolePathSuffix: '/PersonaGeneratorRole', partitionKey: 'AUDIT#WS#*' },
  // (8.00.00, G118) The agents API: a workspace's agent or workflow deleted for good, its record in that workspace's own
  // audit before anything goes (AUDIT#WS#* only, lambda/shared/agents_delete.py; lib/stacks/api-agents-delete.ts).
  { table: 'workspacesTable', rolePathSuffix: '/AgentsLambdaRole', partitionKey: 'AUDIT#WS#*' },
  // A platform admin's entry into a workspace and a workspace's creation (AUDIT#WS#<ws>; the only audit partitions
  // its PutItem's LeadingKeys reach, lib/stacks/api-workspaces-lambda.ts).
  { table: 'workspacesTable', rolePathSuffix: '/WorkspacesLambdaRole' },
  // The users API: the member_removed rows of a deleted user's memberships (AUDIT#WS#<ws> only,
  // lambda/shared/workspace_members.py remove_user_memberships; lib/stacks/api-engagement-lambdas.ts).
  { table: 'workspacesTable', rolePathSuffix: '/UsersLambdaRole', partitionKey: 'AUDIT#WS#*' },
  // A domain API acting in a workspace (the settings API first): a platform admin's entry (AUDIT#WS#<ws> only,
  // lambda/shared/request_workspace.py) and the settings API's record of a reference's copies deleted there (7.320.00),
  // by the stack's one workspace-resolution policy, not by each role.
  { table: 'workspacesTable', rolePathSuffix: `/${WORKSPACE_RESOLUTION_POLICY_ID}`, partitionKey: 'AUDIT#WS#*' },
  // The feedback forms (7.06.00): they attach that policy too, and also write voc-workspaces from their own policy
  // (a workspace form's FORM# lookup row, and its form_deleted audit row before the delete), so the role is named a
  // writer of AUDIT#WS#* itself (lib/stacks/api-engagement-lambdas.ts).
  { table: 'workspacesTable', rolePathSuffix: '/FeedbackFormLambdaRole', partitionKey: 'AUDIT#WS#*' },
  // The ballots API (8.00.00): a room vote opened or closed (lambda/shared/write_audit.py), a workspace's in its
  // AUDIT#WS#<ws> (its PutItem there is pinned to that partition, lib/stacks/api-engagement-lambdas.ts), the
  // deployment's in voc-aggregates' AUDIT#write#<day> (the write audit's partitions).
  { table: 'workspacesTable', rolePathSuffix: '/BallotsLambdaRole', partitionKey: 'AUDIT#WS#*' },
  { table: 'aggregatesTable', rolePathSuffix: '/BallotsLambdaRole', partitionKey: WRITE_AUDIT_PARTITION_PATTERN },
  // (8.00.00, G139) The other APIs that install the write audit (lambda/api/test/test_write_audit_contract.py AUDITED):
  // the deployment's rows in voc-aggregates' AUDIT#write#<day> alone (lib/utils/write-audit-grants.ts); a workspace's
  // go through the stack's resolution policy, above.
  ...writeAuditWriters(['/AgentsApiWriteAuditPolicy', '/DataExplorerLambdaRole', '/FeedbackEditLambdaRole', '/IntegrationsLambdaRole',
    '/ManualImportLambdaRole', '/MemoryLambdaRole', '/RadarLambdaRole', '/S3ImportLambdaRole',
    '/ScrapersLambdaRole']),
  // The projects API's pin form lookup policy (3h-S7, lib/stacks/api-projects-lambda.ts): it puts only `FORM#pf_…`
  // rows, but the role also holds the resolution policy's AUDIT#WS#* put, which a non-writer's put Deny here would
  // cancel. So it is named a writer of that partition: it carries the change and other-partition Denies only.
  { table: 'workspacesTable', rolePathSuffix: `/${PIN_FORM_LOOKUP_POLICY_ID}`, partitionKey: 'AUDIT#WS#*' },
  // A workspace's hard delete (lib/stacks/workspace-delete-worker.ts): one tombstone per deleted item and memory
  // (AUDIT#tombstone#<source>, AUDIT#tombstone#memory: a conditional put of a new key, shared/ws_repo.py
  // WorkspaceTombstones), and the platform's completed row (AUDIT#workspace-deletes).
  { table: 'aggregatesTable', rolePathSuffix: '/WorkspaceDeleteWorker/DeleteRole', partitionKey: 'AUDIT#tombstone#*' },
  { table: 'workspacesTable', rolePathSuffix: '/WorkspaceDeleteWorker/DeleteRole',
    partitionKey: 'AUDIT#workspace-deletes' },
  // A trial workspace's end (7.71.00, lib/stacks/trial-expiry.ts): its trial_paused row and each plugin's
  // plugin_disabled row (AUDIT#WS#<ws> only).
  { table: 'workspacesTable', rolePathSuffix: '/TrialExpiry/Role', partitionKey: 'AUDIT#WS#*' },
  // voc-retention (7.84.00, projects 3g3-b; with the engineering agents): an erasure by email's erasure of a person
  // from the agents' memory writes their tombstone (AUDIT#tombstone#agent_memory_person, put only if new) and delete
  // record (AUDIT#delete); those two partitions only (lambda/engineering/agent_memory/erasure.py).
  { table: 'engineeringTable', rolePathSuffix: '/RetentionWorker/RetentionRole',
    partitionKey: ['AUDIT#tombstone#agent_memory_person', 'AUDIT#delete'] },
  // Its engineering policy (attached to that role alone) updates voc-engineering: named a writer of the same two
  // partitions, as its reads policy is in voc-participants. (8.00.00, G70: the knowledge packs' updates are in it.)
  { table: 'engineeringTable', rolePathSuffix: '/RetentionWorker/RetentionEngineeringPolicy',
    partitionKey: ['AUDIT#tombstone#agent_memory_person', 'AUDIT#delete'] },
  // The settings API (8.00.00): an admin's lift of a person's refusal to the agents' memory puts one lift row
  // (AUDIT#tombstone_lift#agent_memory_person, put only if new; lambda/shared/agent_memory_lifts.py), never a
  // tombstone; lib/stacks/api-agent-memory-lift.ts.
  { table: 'engineeringTable', rolePathSuffix: '/SettingsLambdaRole',
    partitionKey: 'AUDIT#tombstone_lift#agent_memory_person' },
  // (8.00.00, the owner's decision #9; the PR #606 review, cdk-iam-04) The broker: each host write's audit row, put only
  // if new, in its partition of its own (WS#<scope>#AUDIT#hostwrite#…, lambda/engineering/connectors/records.py
  // hostwrite_pk), those partitions only; its claims' partitions (WS#<scope>#WRITES#…, #DOCS#…) are no audit partition.
  { table: 'engineeringTable', rolePathSuffix: '/EngineeringBroker/Role', partitionKey: HOSTWRITE_AUDIT_PARTITIONS },
  // voc-retention (8.00.00): a workspace erasure job's review lists in that workspace's own audit (AUDIT#WS#<one id>,
  // lambda/jobs/retention/review_lists.py; the PutItem in the role's inline policy). Its reads and migration policies
  // update voc-workspaces, so they are named writers of the same partition: no forge Deny in them cancels the role's put.
  { table: 'workspacesTable', rolePathSuffix: '/RetentionWorker/RetentionRole',
    partitionKey: `AUDIT#WS#${WORKSPACE_ID_PATTERN}` },
  { table: 'workspacesTable', rolePathSuffix: '/RetentionWorker/RetentionReadsPolicy',
    partitionKey: `AUDIT#WS#${WORKSPACE_ID_PATTERN}` },
  { table: 'workspacesTable', rolePathSuffix: '/RetentionWorker/RetentionMigrationPolicy',
    partitionKey: `AUDIT#WS#${WORKSPACE_ID_PATTERN}` },
  // (8.00.00, the owner's decision #14; the PR #606 review, engineering-19) The agents API: the engineering audit, one
  // create-only row per engineering write of a person (a memory's curation, a skill's promotion, a knowledge pack's
  // edit, a run's raised caps, a hand-started Learn pass, the Kiro key, the judgement seats' Fable switch:
  // lambda/shared/engineering_audit.py, engineering_kiro_key.py, agents_engineering_judgement_routes.py), the
  // deployment's AUDIT#engineering and a workspace's WS#{ws}#AUDIT#engineering (one workspace id per pattern), and
  // (stream A2) the repository connections' audit under each, AUDIT#engineering#connections and
  // WS#{ws}#AUDIT#engineering#connections (a connection's, a GitHub App's and the Issues source's changes, put in the
  // change's transaction: lambda/engineering/connectors/connections.py `audit_row`, github_apps.py, issues_sync.py);
  // and (stream A4) an agent's pause and resume history (AUDIT#agent#<id>, WS#{ws}#AUDIT#agent#<id>: put only if new in
  // the pause's transaction, the person by their sub alone, lambda/shared/agents_store.py `set_paused`); those only.
  { table: 'agentsTable', rolePathSuffix: '/AgentsLambdaRole',
    partitionKey: [...ENGINEERING_AUDIT_PARTITIONS, ...AGENT_HISTORY_PARTITIONS] },
  // (8.00.00, stream A3) The agents API's engineering writes' VocCoreStack policy (api-assistant-lambdas.ts
  // `AGENTS_ENGINEERING_WRITES_POLICY_ID`, which holds every voc-engineering write of the role): a skill version's and a
  // Registry card's history rows, each put only if new in the decision's transaction, in their own audit partitions
  // (WS#<scope>#AUDIT#engineering#skill#<connection>#<role>, …#card#<id>), and (stream A4) a connection's knowledge
  // log rows (a pack's approval or rejection, the tenets' decisions, the docs' renderings:
  // WS#<scope>#AUDIT#engineering#knowledge#<connection>, lambda/engineering/knowledge/store.py) and a person's decision on
  // a repository or role memory (WS#<scope>#AUDIT#engineering#memory#…, lambda/engineering/agent_memory/store.py
  // `_log_pk`), those only; and (the same stream) the
  // engineering settings' history in voc-agents, AUDIT#engineering#settings#<which> and its workspace form, are under
  // the agents API's ENGINEERING_AUDIT_PARTITIONS above.
  { table: 'engineeringTable', rolePathSuffix: '/AgentsApiEngineeringWritesPolicy',
    partitionKey: ENGINEERING_HISTORY_PARTITIONS },
  // (8.00.00, stream A4) voc-engineering-proposals: the platform's benchmark record of a coach's version, its
  // `benchmarked` row put only if new in the record's transaction (engineering/skills/store.py `record_benchmark`,
  // through proposals/writer.py op `benchmark`; lib/stacks/engineering-proposals.ts `ProposalSkillHistory`), in the
  // skills' history partitions only (never the cards').
  { table: 'engineeringTable', rolePathSuffix: '/EngineeringProposalsRole', partitionKey: SKILL_HISTORY_PARTITIONS },
  // (8.00.00, stream A5) A run's history rows (its status changes, a person's signals and caps raises, its board's task
  // moves), each put only if new in the change's transaction, in the run's audit partition
  // (WS#<scope>#AUDIT#engineering#run#<run>, lambda/engineering/run_history.py), the person by their sub alone; those
  // only. What a person typed on one is a note row in the run's own partition, which is no audit partition.
  ...RUN_HISTORY_WRITERS.map((rolePathSuffix): AuditWriterEntry => (
    { table: 'engineeringTable', rolePathSuffix, partitionKey: RUN_HISTORY_PARTITIONS })),
];

const TABLE_KEYS = ['aggregatesTable', 'projectsTable', 'participantsTable', 'featureRequestsTable',
  'conversationsTable', 'workspacesTable', 'engineeringTable', 'agentsTable'] as const satisfies readonly (keyof AuditRowTables)[];

/**
 * (8.00.00, G104; TENETS.md D4, D5) The one change an audit row may take: voc-retention, in an erasure by email,
 * replaces the email-derived id a +1's delete record kept (`target.support_id`, lambda/shared/feature_requests_store.py
 * `support_id_for`: anyone who knows the address could recompute it) with a reference keyed by the erasure's own secret
 * (`target.support_ref`), and records the replacement (`id_replaced_at`, `id_replaced_by`, and a tombstone first:
 * lambda/jobs/retention/support_audit_ids.py). An UpdateItem only, on that one partition only, of those attributes only;
 * its holders are every policy of the retention worker's role that writes the table (an explicit Deny in any of them
 * would cancel the role's Allow). Every other change of an audit row stays denied to every role, this one included.
 */
interface AuditIdReplacer {
  readonly table: keyof AuditRowTables;
  /** The holders: the retention worker's role and its customer-managed policies (their construct paths hold it). */
  readonly holderPathPart: string;
  /** The one audit partition (a pattern: a workspace id's `?`s) whose rows' ids it replaces. */
  readonly partitionKey: string;
}

/** The attributes an id replacement may write (LOCKSTEP with lambda/jobs/retention/support_audit_ids.py
 *  `REPLACED_ATTRIBUTES`, and the record's keys). */
export const AUDIT_ID_REPLACEMENT_ATTRIBUTES: readonly string[] = ['pk', 'sk', 'target', 'id_replaced_at', 'id_replaced_by'];
export const AUDIT_DENY_CHANGE_BUT_ID_SID = 'DenyAuditRowChangesButIdReplacement';
export const AUDIT_DENY_UPDATE_OUTSIDE_ID_SID = 'DenyAuditRowUpdatesOutsideIdReplacement';
export const AUDIT_DENY_ID_OTHER_ATTRIBUTES_SID = 'DenyAuditIdReplacementOfOtherAttributes';

const AUDIT_ID_REPLACERS: readonly AuditIdReplacer[] = [
  // The deployment's +1 delete records (lambda/shared/delete_audit.py: every scope's in the one partition).
  { table: 'featureRequestsTable', holderPathPart: '/RetentionWorker/', partitionKey: 'AUDIT#delete' },
  // A workspace's copy of such a record (`AUDIT#WS#{ws}`, delete_audit.py `workspace_twin`).
  { table: 'workspacesTable', holderPathPart: '/RetentionWorker/', partitionKey: `AUDIT#WS#${WORKSPACE_ID_PATTERN}` },
];

/** The guard options for the audit tables `tables` names (the tables it leaves out are not guarded). */
export function auditRowGuardFor(tables: AuditRowTables): AuditGuardOptions {
  const writers = AUDIT_WRITERS.flatMap((writer) => {
    const table = tables[writer.table];
    return table === undefined ? [] : [{ table, rolePathSuffixes: [writer.rolePathSuffix], partitionKey: writer.partitionKey }];
  });
  const idReplacers = AUDIT_ID_REPLACERS.flatMap((replacer) => {
    const table = tables[replacer.table];
    return table === undefined ? [] : [{ table, holderPathPart: replacer.holderPathPart, partitionKey: replacer.partitionKey }];
  });
  return { tables: TABLE_KEYS.flatMap((key) => tables[key] ?? []), writers, idReplacers,
    engineeringScopeTables: tables.engineeringTable === undefined ? [] : [tables.engineeringTable] };
}

const StatementSchema = PolicyStatementSchema.extend({ Resource: StatementResourceSchema });
/** A policy document's statements, each still to be parsed (one-writer-rows.ts reads them too). */
export const DocumentSchema = z.looseObject({ Statement: z.array(z.unknown()).optional() }).optional();

/** The guarded table ARNs one Allow statement writes, or none. */
function tablesWritten(statement: z.infer<typeof StatementSchema>, tableArns: ReadonlySet<string>): string[] {
  const actions = [statement.Action ?? []].flat();
  if ((statement.Effect ?? 'Allow') !== 'Allow' || !actions.some((action) => WRITE_ACTIONS.has(action))) return [];
  return [statement.Resource ?? []].flat()
    .filter((resource): resource is string => typeof resource === 'string' && tableArns.has(resource));
}

/** The guarded tables (by their ARN tokens) a policy document writes. */
function writtenTables(document: iam.PolicyDocument, tableArns: ReadonlySet<string>): Set<string> {
  const statements = DocumentSchema.parse(document.toJSON())?.Statement ?? [];
  return new Set(statements.flatMap((raw) => tablesWritten(StatementSchema.parse(raw), tableArns)));
}

/** Every audit partition's pattern, the deployment's and a workspace's (a construct's own Deny uses them too). */
export const AUDIT_ROW_PARTITION_PATTERNS: readonly string[] = [AUDIT_PARTITION_PATTERN,
  WORKSPACE_AUDIT_PARTITION_PATTERN];

/** The audit keys' condition of a statement on `arns`: every audit partition's pattern, and (8.00.00, decision #9) the
 *  deployment's engineering scope's too when it names a table that holds them ({@link AuditGuardOptions}'s
 *  `engineeringScopeTables`: voc-engineering), so a role writing no such table keeps its policy's size. */
type AuditKeys = (arns: readonly string[]) => Record<string, unknown>;

function auditKeysFor(engineeringScopeTables: readonly dynamodb.ITable[]): AuditKeys {
  const scoped = new Set(engineeringScopeTables.map((table) => table.tableArn));
  return (arns) => ({ 'ForAnyValue:StringLike': { 'dynamodb:LeadingKeys': arns.some((arn) => scoped.has(arn))
    ? [...AUDIT_ROW_PARTITION_PATTERNS, ENGINEERING_SCOPE_AUDIT_PARTITION_PATTERN] : [...AUDIT_ROW_PARTITION_PATTERNS] } });
}

const denyOnAuditRows = (sid: string, actions: string[], resources: string[], conditions: Record<string, unknown>) =>
  new iam.PolicyStatement({ sid, effect: iam.Effect.DENY, actions, resources, conditions });

const PUT_ACTIONS = ['dynamodb:PutItem', 'dynamodb:BatchWriteItem'];
/**
 * What no role may do to an audit row, writers included. BatchWriteItem too: IAM checks a batch as BatchWriteItem, so
 * a DeleteRequest inside it is NOT checked as DeleteItem; every audit writer puts its rows one PutItem at a time
 * (lambda/shared/delete_audit.py, participants_erasure.py, workspace.py, jobs/retention/copies.py) or as one Put of a
 * transaction, which IAM checks as PutItem (platform_workspaces.py, a workspace's creation), so none needs a batch there.
 * PartiQL is not listed: no role is granted a PartiQL action (grantReadWriteData and the exact grants hold none).
 */
const CHANGE_ACTIONS = ['dynamodb:DeleteItem', 'dynamodb:UpdateItem', 'dynamodb:BatchWriteItem'];

/** What a role may put in each table it writes: every audit partition, one, or none. */
type PutRight = { readonly kind: 'any' } | { readonly kind: 'one'; readonly partitionKey: string | readonly string[] }
  | { readonly kind: 'none' };

function putRight(holder: GuardedHolder, arn: string, writers: readonly NamedAuditWriter[]): PutRight {
  const named = writers.find((writer) => writer.table.tableArn === arn
    && writer.rolePathSuffixes.some((suffix) => holder.path.endsWith(suffix)));
  if (named === undefined) return { kind: 'none' };
  return named.partitionKey === undefined ? { kind: 'any' } : { kind: 'one', partitionKey: named.partitionKey };
}

/** What holds a grant: a role (its Denies go on its default policy) or a customer-managed policy (in itself). */
export interface GuardedHolder {
  readonly path: string;
  readonly add: (statement: iam.PolicyStatement) => void;
  /** The role, when the holder is one (a guard may attach a managed policy to it instead of adding a statement). */
  readonly role?: iam.Role;
}

/** Add the audit-row Denies to one holder (see the module comment). Each guarded table appears in ONE of the first two
 *  statements, so its ARN is written once (the projects API's inline policy is close to the 70% size check); a table
 *  whose audit ids the holder replaces ({@link GuardIdReplacer}) in its own pair instead (`idDenies`): */
function guardHolder(holder: GuardedHolder, written: ReadonlySet<string>, writers: readonly NamedAuditWriter[],
  replacers: readonly GuardIdReplacer[], keys: AuditKeys): void {
  const rights = [...written].map((arn) => ({ arn, right: putRight(holder, arn, writers),
    replacer: replacers.find((r) => r.table.tableArn === arn && holder.path.includes(r.holderPathPart)) }));
  const plain = rights.filter(({ replacer }) => replacer === undefined);
  //  - the tables it writes audit rows in: no change, no delete (a batch included);
  const writes = plain.filter(({ right }) => right.kind !== 'none').map(({ arn }) => arn);
  if (writes.length > 0) holder.add(denyOnAuditRows(AUDIT_DENY_CHANGE_SID, CHANGE_ACTIONS, writes, keys(writes)));
  //  - the tables it does not: no put either (it cannot forge or overwrite a row);
  const none = plain.filter(({ right }) => right.kind === 'none').map(({ arn }) => arn);
  if (none.length > 0) {
    holder.add(denyOnAuditRows(AUDIT_DENY_WRITE_SID, [...new Set([...CHANGE_ACTIONS, ...PUT_ACTIONS])], none,
      keys(none)));
  }
  idDenies(holder, rights.flatMap(({ arn, right, replacer }) => (replacer === undefined ? [] : [{ arn, right, replacer }])),
    keys);
  //  - a writer limited to one partition: no put on any other audit partition. A pattern (`AUDIT#WS#*`, or
  //    `WS#{ws}#AUDIT#…` with a workspace id's `?`s, 7.122.00) is matched with StringNotLike, exact keys alone with
  //    StringNotEquals (StringNotEquals would compare a pattern literally and deny every key it means). A role
  //    limited in two tables gets one statement per table, the second Sid numbered (Sids are unique in a policy). A
  //    writer of a few partitions lists them all: a negated operator holds when a key matches none of them.
  const limited = rights.flatMap(({ arn, right }) => (right.kind === 'one' ? [{ arn, partitionKeys: [right.partitionKey].flat() }] : []));
  limited.forEach(({ arn, partitionKeys }, index) => {
    const operator = partitionKeys.some((key) => /[*?]/.test(key)) ? 'ForAnyValue:StringNotLike' : 'ForAnyValue:StringNotEquals';
    const sid = index === 0 ? AUDIT_DENY_OTHER_PARTITION_SID : `${AUDIT_DENY_OTHER_PARTITION_SID}${index + 1}`;
    holder.add(denyOnAuditRows(sid, PUT_ACTIONS, [arn], {
      ...keys([arn]),
      [operator]: { 'dynamodb:LeadingKeys': partitionKeys },
    }));
  });
}

/** Add the audit-row Denies to every role and customer-managed policy under `scope` that writes a guarded table (see
 *  the module comment). */
export function applyAuditRowGuard(scope: IConstruct, options: AuditGuardOptions): void {
  const keys = auditKeysFor(options.engineeringScopeTables ?? []);
  for (const { holder, written } of tableWriters(scope, options.tables.map((table) => table.tableArn))) {
    guardHolder(holder, written, options.writers, options.idReplacers ?? [], keys);
  }
}

/**
 * (8.00.00, G104) The Denies of the tables whose audit ids `holder` replaces, the same as {@link guardHolder}'s but for
 * the one UpdateItem an id replacement makes: every change but an update (and every put, for a table it is no audit
 * writer of) on any audit row; an update on any audit partition but the table's replaced one; and on that, an update of
 * any attribute but {@link AUDIT_ID_REPLACEMENT_ATTRIBUTES} (both operators of a statement must hold). The change Deny
 * is one statement, every replaced table of the holder in it, split only by the put right (`…ButIdReplacement` a
 * writer's, `…ButIdReplacement2` a non-writer's); the update Denies one pair per replaced partition, on its tables.
 */
function idDenies(holder: GuardedHolder,
  tables: readonly { arn: string; right: PutRight; replacer: GuardIdReplacer }[], keys: AuditKeys): void {
  if (tables.length === 0) return;
  const changes = CHANGE_ACTIONS.filter((action) => action !== 'dynamodb:UpdateItem');
  const writes = tables.filter(({ right }) => right.kind !== 'none').map(({ arn }) => arn);
  const none = tables.filter(({ right }) => right.kind === 'none').map(({ arn }) => arn);
  if (writes.length > 0) holder.add(denyOnAuditRows(AUDIT_DENY_CHANGE_BUT_ID_SID, changes, writes, keys(writes)));
  if (none.length > 0) {
    holder.add(denyOnAuditRows(`${AUDIT_DENY_CHANGE_BUT_ID_SID}2`, [...new Set([...changes, ...PUT_ACTIONS])], none,
      keys(none)));
  }
  const arnsByPartition = new Map<string, string[]>();
  for (const { arn, replacer } of tables) {
    arnsByPartition.set(replacer.partitionKey, [...(arnsByPartition.get(replacer.partitionKey) ?? []), arn]);
  }
  // (8.00.00) One pair per replaced partition, each on its own tables: a holder replacing ids in two tables is let
  // update each table's own partition only, never the other table's (the second pair's Sids numbered).
  [...arnsByPartition].forEach(([partition, arns], index) => {
    const suffix = index === 0 ? '' : String(index + 1);
    holder.add(denyOnAuditRows(`${AUDIT_DENY_UPDATE_OUTSIDE_ID_SID}${suffix}`, ['dynamodb:UpdateItem'], arns, {
      ...keys(arns), 'ForAnyValue:StringNotLike': { 'dynamodb:LeadingKeys': [partition] },
    }));
    holder.add(denyOnAuditRows(`${AUDIT_DENY_ID_OTHER_ATTRIBUTES_SID}${suffix}`, ['dynamodb:UpdateItem'], arns, {
      'ForAnyValue:StringLike': { 'dynamodb:LeadingKeys': [partition] },
      'ForAnyValue:StringNotEquals': { 'dynamodb:Attributes': [...AUDIT_ID_REPLACEMENT_ATTRIBUTES] },
    }));
  });
}

/**
 * Every role (its default policy) and customer-managed policy under `scope` that writes one of `tableArns`, with the
 * ones it writes: where a guard adds its Denies (this module's, and lib/utils/history-row-guard.ts's).
 */
export function tableWriters(scope: IConstruct, tableArns: readonly string[]):
  { holder: GuardedHolder; written: Set<string> }[] {
  const arns = new Set(tableArns);
  if (arns.size === 0) return [];
  return scope.node.findAll().flatMap((construct) => {
    const holder = holderOf(construct);
    const written = holder === undefined ? new Set<string>() : writtenTables(holder.document, arns);
    return holder !== undefined && written.size > 0 ? [{ holder, written }] : [];
  });
}

/** The roles whose guard Denies go into a customer-managed policy of their own ({@link guardDeniesIn}). */
const DENY_POLICIES = new WeakMap<iam.Role, iam.ManagedPolicy>();

/**
 * (8.00.00) Write the guards' Denies for `role` (this module's, one-writer-rows.ts's, history-row-guard.ts's) into
 * `policy`, a customer-managed policy attached to that role alone, instead of the role's default policy (and, for the
 * history guard, instead of one more attached policy). For a role whose inline policy keeps every
 * delete and put by design and would pass the size at which CDK splits it with its Denies too (the retention worker:
 * lib/stacks/retention-worker.ts). A Deny binds wherever it is attached, so the role's grants are the same; the guards
 * still read the role's own grants to decide them.
 */
export function guardDeniesIn(role: iam.Role, policy: iam.ManagedPolicy): void {
  DENY_POLICIES.set(role, policy);
}

/** The customer-managed policies of one role alone whose guard Denies go to that role's Denies policy. */
const OWN_POLICY_DENIES = new WeakMap<iam.ManagedPolicy, iam.ManagedPolicy>();

/** `role`'s own Denies policy ({@link guardDeniesIn}); a role without one is a construction error. */
function ownDeniesPolicy(role: iam.Role): iam.ManagedPolicy {
  const denies = DENY_POLICIES.get(role);
  if (denies === undefined) throw new Error(`${role.node.path} names no Denies policy of its own (guardDeniesIn)`);
  return denies;
}

/**
 * (8.00.00) The guards' Denies for each of `policies`, customer-managed policies attached to `role` alone, go into the
 * role's Denies policy ({@link guardDeniesIn}, which must name it first) instead of each policy, joined where they repeat
 * one another (lib/utils/role-denies.ts): the role is refused the same, and each policy keeps its quota for its grants.
 * Never for a policy another role may attach: there its own Denies must travel with it.
 */
export function ownPoliciesDenyIn(role: iam.Role, policies: readonly iam.ManagedPolicy[]): void {
  const denies = ownDeniesPolicy(role);
  for (const policy of policies) OWN_POLICY_DENIES.set(policy, denies);
}

/** Whether `role`'s guard Denies go into a customer-managed policy of its own ({@link guardDeniesIn}): a guard that
 *  would attach a shared Deny policy to it adds its statement there instead (lib/utils/history-row-guard.ts). */
export function hasOwnDeniesPolicy(role: iam.Role): boolean {
  return DENY_POLICIES.has(role);
}

/** A role with a default policy, or a customer-managed policy: what it grants and where its Denies go (one-writer-rows.ts
 *  guards the same holders). */
export function holderOf(construct: IConstruct): (GuardedHolder & { readonly document: iam.PolicyDocument }) | undefined {
  if (construct instanceof iam.ManagedPolicy) {
    const target = OWN_POLICY_DENIES.get(construct);
    return { path: construct.node.path, document: construct.document, add: (statement) => {
      if (target === undefined) construct.addStatements(statement);
      else addRoleDeny(target, statement);
    } };
  }
  if (!(construct instanceof iam.Role)) return undefined;
  const policy = construct.node.tryFindChild('DefaultPolicy');
  if (!(policy instanceof iam.Policy)) return undefined;
  const denies = DENY_POLICIES.get(construct);
  return { path: construct.node.path, document: policy.document, role: construct,
    add: (statement) => {
      if (denies === undefined) construct.addToPrincipalPolicy(statement);
      else addRoleDeny(denies, statement);
    } };
}
