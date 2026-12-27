/**
 * Some of the engineering runtime's grants (engineering-runtime.ts), kept apart so that file stays within its size:
 * the spend ledger's update (the session store's priced writes), the supervisor's budget work (a flow's month total,
 * the budget alerts, the hard cap), the Deny that keeps every other voc-agents writer off the hard cap's row (the
 * agents' runtime, agent-runtime.ts), an issue's trusted triage row (7.50.00: the runtime's create-only write, and the
 * Deny that keeps every other voc-agents writer off it), the agents' transcripts and the runs' manifests (7.50.00), the
 * sessions' walls record (7.50.03), a KMS key's use through named services only, and the checkout cache's READY
 * markers' read (a launch's and a continuation's).
 */
import * as cdk from 'aws-cdk-lib';
import type * as dynamodb from 'aws-cdk-lib/aws-dynamodb';
import * as iam from 'aws-cdk-lib/aws-iam';
import type * as kms from 'aws-cdk-lib/aws-kms';
import type * as s3 from 'aws-cdk-lib/aws-s3';
import type { Construct } from 'constructs';

import {
  ENGINEERING_PLAN_REVIEW_KEYS, type EngineeringKeys, WORKSPACE_ID_PATTERN, engineeringKeysOf, engineeringObjectArns,
} from './core-buckets';
import { engineeringAgentsEnabled } from './engineering-broker';
import { modelPrices } from './engineering-agentcore';
import { engineeringHarness } from './engineering-kiro';
import { AGENT_ONLY_MODEL_IDS, DEFAULT_PRICED_AGENT_MODEL_IDS } from '../utils/model-allowlist';
import { CACHE_READY_KEYS } from './engineering-cache';
import { acknowledgeNag, resourceFinding } from '../utils/nag-ack';

/** A `dynamodb:LeadingKeys` condition held to `pick`'s partitions under each scope a grant names (core-buckets.ts
 *  `engineeringGrantScopesOf`: `default` and any one workspace id). */
function inEngineeringPartitions(role: iam.IRole, pick: (keys: EngineeringKeys) => string) {
  return { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': engineeringKeysOf(role, pick) } };
}

/**
 * The spend ledger's rows (engineering/spend.py): the session store ADDs to them in the same transaction as each
 * priced write of a session (a transaction is authorised by its items' own actions), so every role that saves a
 * session needs this. UpdateItem only, on the month partitions only; no GetItem, Query or delete here (IAM cannot
 * limit an update to ADDs: the code's ADD-only expressions do; the supervisor's own GetItem of a flow's month total
 * is a statement of its own, grantBudgetWork's SpendTotals).
 */
function grantSpendLedger(role: iam.IRole, table: dynamodb.ITable): void {
  role.addToPrincipalPolicy(new iam.PolicyStatement({
    sid: 'SpendLedger',
    actions: ['dynamodb:UpdateItem'],
    resources: [table.tableArn],
    conditions: inEngineeringPartitions(role, (keys) => keys.spendPartitions),
  }));
}

/**
 * The walls each language's sessions said they run behind (7.50.03, lambda/engineering/runtime/sandbox.py): one row
 * per language, put by a launcher (the supervisor's or the delivery function's role) at each session's start, which the
 * Agents API's readiness reads (`sandbox`, with the GetItem its role has already). PutItem only, on that partition only.
 */
function grantSandboxRecord(role: iam.IRole, table: dynamodb.ITable): void {
  role.addToPrincipalPolicy(new iam.PolicyStatement({
    sid: 'SandboxRecord', actions: ['dynamodb:PutItem'], resources: [table.tableArn],
    conditions: { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': ['WS#*#SANDBOX'] } },
  }));
}

/** A launcher's own rows beside the runs' (the supervisor's and the delivery function's roles): the spend ledger's
 * update and the sessions' walls record. */
export function grantLauncherRows(role: iam.IRole, table: dynamodb.ITable): void {
  grantSpendLedger(role, table);
  grantSandboxRecord(role, table);
}

/** The hard cap's partition in voc-agents (lambda/engineering/settings.py SETTINGS_KEY). */
export const HARD_CAP_PARTITION = 'SETTINGS#engineering';
/** (8.00.00) Any one workspace's engineering settings partition in voc-agents, `WS#{ws}#SETTINGS#engineering`
 *  (lambda/shared/engineering_settings_rows.py): its hard cap, Fable switch and roles' models, which a run in that
 *  workspace reads (lambda/engineering/settings.py `scope_settings`). */
const WORKSPACE_ENGINEERING_SETTINGS_PARTITION = `WS#${WORKSPACE_ID_PATTERN}#SETTINGS#engineering`;
/** Every engineering settings partition a run may read: the deployment's and any one workspace's. */
export const ENGINEERING_SETTINGS_PARTITIONS = [HARD_CAP_PARTITION, WORKSPACE_ENGINEERING_SETTINGS_PARTITION];
/** The repository connections' partitions in voc-agents (lambda/engineering/connectors/connections.py PARTITION). */
export const CONNECTIONS_PARTITIONS = 'CONNECTIONS#*';
/** The Sid of {@link denyHardCapWrites}' statement. */
export const HARD_CAP_DENY_SID = 'DenyHardCapWrites';

/**
 * An explicit Deny of every write on the administrators' engineering partitions of voc-agents, for a role that may
 * write voc-agents elsewhere: the engineering settings' (the deployment's and, since 8.00.00, any workspace's: the hard
 * cap's, the Fable switch's and the roles' models' rows and their `LOG#` history rows) and the repository
 * connections' (each connection's row and its `LOG#` audit rows, 7.03.00). The Agents API is their one writer, so no
 * other role can turn the cap on or off, change a connection, or overwrite their history. `ForAnyValue`, as
 * audit-row-guard.ts and engineering-bus.ts denyCostRows: denied when ANY key a request names is one of those
 * partitions. An explicit Deny wins over every Allow, so a later broad grant cannot reopen it.
 */
function denyHardCapWrites(role: iam.IRole, agentsTable: dynamodb.ITable): void {
  role.addToPrincipalPolicy(hardCapDenyStatement(agentsTable));
}

/** {@link denyHardCapWrites}' statement, for a customer-managed policy that writes voc-agents (7.84.00: the
 *  retention worker's engineering policy, retention-worker.ts). */
function hardCapDenyStatement(agentsTable: dynamodb.ITable): iam.PolicyStatement {
  return new iam.PolicyStatement({
    sid: HARD_CAP_DENY_SID,
    effect: iam.Effect.DENY,
    actions: ['dynamodb:PutItem', 'dynamodb:UpdateItem', 'dynamodb:DeleteItem', 'dynamodb:BatchWriteItem'],
    resources: [agentsTable.tableArn],
    conditions: { 'ForAnyValue:StringLike': { 'dynamodb:LeadingKeys': [...ENGINEERING_SETTINGS_PARTITIONS, CONNECTIONS_PARTITIONS] } },
  });
}

/**
 * The supervisor's budget work (engineering/spend.py, engineering/settings.py): a flow's month total, its budget
 * alerts' own partition and the administrators' hard cap. The supervisor's role alone: the delivery role has none of it.
 */
export function grantBudgetWork(role: iam.IRole, engineeringTable: dynamodb.ITable, agentsTable: dynamodb.ITable): void {
  // A flow's month total, read by GetItem for its budget's alerts and the hard cap (spend.py flow_month_usd); never a
  // Query of a month.
  role.addToPrincipalPolicy(new iam.PolicyStatement({
    sid: 'SpendTotals',
    actions: ['dynamodb:GetItem'],
    resources: [engineeringTable.tableArn],
    conditions: inEngineeringPartitions(role, (keys) => keys.spendPartitions),
  }));
  // (8.00.00, lambda/engineering/budget_holds.py) The hard cap's holds: a month's HOLD# rows read by one Query of the
  // spend partition (a key range, never the ledger's DAY# rows), so a tick gives back the holds of runs that died
  // before their run was written. Their writes are the SpendLedger statement's UpdateItem.
  role.addToPrincipalPolicy(new iam.PolicyStatement({
    sid: 'SpendHolds',
    actions: ['dynamodb:Query'],
    resources: [engineeringTable.tableArn],
    conditions: inEngineeringPartitions(role, (keys) => keys.spendPartitions),
  }));
  // The budget alerts' claims and their close (spend.py claim_alert, alert_sent), in a partition of their own: the
  // delivery role has no grant on it, and the bus's table-wide roles an explicit Deny (engineering-bus.ts
  // denyCostRows), so no other writer can make, and so mute, an alert.
  role.addToPrincipalPolicy(new iam.PolicyStatement({
    sid: 'BudgetAlerts',
    // (GetItem: a refused claim reads back the row it found, ReturnValuesOnConditionCheckFailure)
    actions: ['dynamodb:GetItem', 'dynamodb:UpdateItem'],
    resources: [engineeringTable.tableArn],
    conditions: inEngineeringPartitions(role, (keys) => keys.budgetAlertPartitions),
  }));
  // The administrators' engineering settings (engineering/settings.py): the hard cap's row, and since 7.58.00 and
  // 7.616.00 the roles' models and the Fable switch beside it, read at a budgeted start; since 8.00.00 the run's
  // scope's own (the deployment's partition, or any one workspace's). The Agents API writes them. GetItem only.
  role.addToPrincipalPolicy(new iam.PolicyStatement({
    sid: 'HardCapSetting',
    actions: ['dynamodb:GetItem'],
    resources: [agentsTable.tableArn],
    conditions: { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': ENGINEERING_SETTINGS_PARTITIONS } },
  }));
}

/**
 * An issue's trusted triage rows in voc-agents (7.50.00, `ISSUE_TRIAGE#<ws>` / `<owner/name>#<n>`:
 * lambda/engineering/runtime/triage_end.py writes them create-only, at a triage run's end; an act trigger's
 * `requires_triage` reads them, agents/heartbeat/issues.py).
 */
export const ISSUE_TRIAGE_PARTITIONS = 'ISSUE_TRIAGE#*';
/** The Sid of {@link denyIssueTriageWrites}' statement. */
export const ISSUE_TRIAGE_DENY_SID = 'DenyIssueTriageWrites';

/**
 * An explicit Deny of every write on the issues' trusted triage rows, for a role that may write voc-agents elsewhere
 * (the Agents API, the heartbeat, the agents' runtime): voc-engineering-runtime is their one writer, so the row an
 * engineering agent's `requires_triage` trusts is only ever a triage run's. `ForAnyValue`, as {@link denyHardCapWrites}.
 */
export function denyIssueTriageWrites(scope: Construct, role: iam.IRole, agentsTable: dynamodb.ITable): void {
  // (only with the engineering module: without it no row of the kind exists and the default synth stays as it was)
  if (!engineeringAgentsEnabled(scope)) return;
  role.addToPrincipalPolicy(issueTriageDenyStatement(agentsTable));
}

/** {@link denyIssueTriageWrites}' statement, for a customer-managed policy that writes voc-agents (7.84.00). */
function issueTriageDenyStatement(agentsTable: dynamodb.ITable): iam.PolicyStatement {
  return new iam.PolicyStatement({
    sid: ISSUE_TRIAGE_DENY_SID,
    effect: iam.Effect.DENY,
    actions: ['dynamodb:PutItem', 'dynamodb:UpdateItem', 'dynamodb:DeleteItem', 'dynamodb:BatchWriteItem'],
    resources: [agentsTable.tableArn],
    conditions: { 'ForAnyValue:StringLike': { 'dynamodb:LeadingKeys': [ISSUE_TRIAGE_PARTITIONS] } },
  });
}

/** An understander's recorded triage of a run (7.50.00, lambda/engineering/runtime/triage_end.py). */
const TRIAGE_RECORD_KEYS = 'ws/*/runs/*/*/commits/*/_triage/*';

/**
 * A triage run's end (7.50.00, lambda/engineering/runtime/triage_end.py, from the retrospective), on the runtime's role:
 * the understander's recorded triage read (`GetObject` on the runs' `_triage/` objects only, no listing) and the
 * issue's trusted row written to voc-agents, create-only (`PutItem` on `ISSUE_TRIAGE#*` only: no update, no delete, no
 * other partition of voc-agents; the hard cap's and the connections' rows explicitly denied, as for every voc-agents
 * writer).
 */
function grantIssueTriage(role: iam.IRole, workspaceBucket: s3.IBucket, agentsTable: dynamodb.ITable): void {
  const records = workspaceBucket.arnForObjects(TRIAGE_RECORD_KEYS);
  role.addToPrincipalPolicy(new iam.PolicyStatement({
    sid: 'IssueTriageRecords', actions: ['s3:GetObject'], resources: [records],
  }));
  acknowledgeNag(role, [{
    id: 'AwsSolutions-IAM5',
    reason: 'Read-only on the understanders\' triage objects of every run: a run\'s end reads only the key its understander task recorded',
    findings: [resourceFinding(records)],
  }]);
  role.addToPrincipalPolicy(new iam.PolicyStatement({
    sid: 'IssueTriageRows', actions: ['dynamodb:PutItem'], resources: [agentsTable.tableArn],
    conditions: { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': [ISSUE_TRIAGE_PARTITIONS] } },
  }));
  denyHardCapWrites(role, agentsTable);
}

/** A Kiro key's models listings in voc-agents (7.615.00, slice D2b-2: `KIRO_LISTING#engineering` / `<listing id>`). */
export const KIRO_LISTING_PARTITIONS = 'KIRO_LISTING#*';
/** The Sid of {@link kiroListingDenyStatement} (7.617.00). */
export const KIRO_LISTING_DENY_SID = 'DenyKiroListingWrites';
/** The id of the managed policy, one per stack, that holds it for that stack's voc-agents writers. */
const KIRO_LISTING_DENY_POLICY = 'DenyKiroListingWritesPolicy';

/**
 * (7.617.00) An explicit Deny of every write on a Kiro key's models listings, for a role that may write voc-agents
 * elsewhere (the Agents API, the heartbeat, the agents' runtime): the engineering runtime's create-only put is their
 * one writer ({@link grantKiroListing}), so the models an administrator's card names are only ever a listing run's,
 * never a forged row. In a customer-managed policy of the role's stack, one for every such role there (the roles'
 * inline policies are near their size limit), attached to each. `ForAnyValue`, as {@link denyHardCapWrites}.
 * `policyStack` puts that policy in another stack, attached from the role's side (8.00.00: the Agents API's is
 * VocCoreStack's, api-core-policies.ts, VocApiStack being at its resource ceiling).
 */
export function denyKiroListingWrites(scope: Construct, role: iam.IRole, agentsTable: dynamodb.ITable,
  policyStack: cdk.Stack = cdk.Stack.of(role)): void {
  // (only with the engineering module: without it no listing exists and the default synth stays as it was)
  if (!engineeringAgentsEnabled(scope)) return;
  const found = policyStack.node.tryFindChild(KIRO_LISTING_DENY_POLICY);
  const policy = found instanceof iam.ManagedPolicy ? found
    : new iam.ManagedPolicy(policyStack, KIRO_LISTING_DENY_POLICY, { statements: [kiroListingDenyStatement(agentsTable)] });
  // (from the policy's side in the role's own stack, as before; from the role's across stacks: the policy's stack
  // deploys first and cannot name the role)
  if (policyStack === cdk.Stack.of(role)) policy.attachToRole(role);
  else role.addManagedPolicy(policy);
}

/**
 * Every Deny a voc-agents writer other than the Agents API and the engineering runtime holds: the hard cap's and the
 * connections' rows ({@link denyHardCapWrites}), an issue's trusted triage ({@link denyIssueTriageWrites}) and a Kiro
 * key's models listings ({@link denyKiroListingWrites}); the agents' runtime's roles take it.
 */
export function denyOtherWritersRows(scope: Construct, role: iam.IRole, agentsTable: dynamodb.ITable): void {
  denyHardCapWrites(role, agentsTable);
  denyIssueTriageWrites(scope, role, agentsTable);
  denyKiroListingWrites(scope, role, agentsTable);
}

/** The same three Denies as statements, for a customer-managed policy that writes voc-agents (the retention's). */
export function otherWritersDenyStatements(agentsTable: dynamodb.ITable): iam.PolicyStatement[] {
  return [hardCapDenyStatement(agentsTable), issueTriageDenyStatement(agentsTable), kiroListingDenyStatement(agentsTable)];
}

/** {@link denyKiroListingWrites}' statement, for a customer-managed policy that writes voc-agents. */
function kiroListingDenyStatement(agentsTable: dynamodb.ITable): iam.PolicyStatement {
  return new iam.PolicyStatement({
    sid: KIRO_LISTING_DENY_SID,
    effect: iam.Effect.DENY,
    actions: ['dynamodb:PutItem', 'dynamodb:UpdateItem', 'dynamodb:DeleteItem', 'dynamodb:BatchWriteItem'],
    resources: [agentsTable.tableArn],
    conditions: { 'ForAnyValue:StringLike': { 'dynamodb:LeadingKeys': [KIRO_LISTING_PARTITIONS] } },
  });
}

/**
 * A Kiro key's models listing (7.615.00, slice D2b-2: lambda/engineering/runtime/kiro_models_run.py), on the runtime's
 * role: its one result row written to voc-agents, create-only (`PutItem` on `KIRO_LISTING#*` only, put with
 * `attribute_not_exists`: no update, no delete, no other partition). The listing's lock is the Agents API's, on
 * `SETTINGS#engineering`, which this role stays denied ({@link denyHardCapWrites}); its VM's start, exec, poll and end
 * are the grants it already has (engineering-agentcore.ts), its Kiro session the launcher's.
 */
export function grantKiroListing(role: iam.IRole, agentsTable: dynamodb.ITable): void {
  role.addToPrincipalPolicy(new iam.PolicyStatement({
    sid: 'KiroListingRows', actions: ['dynamodb:PutItem'], resources: [agentsTable.tableArn],
    conditions: { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': [KIRO_LISTING_PARTITIONS] } },
  }));
}

/**
 * (7.616.00) A run's first start reads the stored Kiro key's listed models where a judgement seat runs on Kiro with
 * "Use Fable for the judgement seats" on (lambda/engineering/judgement_fable.py), and (8.00.00) where a role on Kiro has
 * a person's Fable choice; the runtime's own role reads it too, at that role's launch (8.00.00, runtime/handler.py
 * `_launch_model`): `GetItem` on `KIRO_LISTING#*` only (the key's row and the listing's lock are
 * `SETTINGS#engineering`'s, which both roles already read). No update or delete of a listing: the runtime's
 * create-only PutItem is its one write ({@link grantKiroListing}).
 */
export function grantKiroListingReads(role: iam.IRole, agentsTable: dynamodb.ITable): void {
  role.addToPrincipalPolicy(new iam.PolicyStatement({
    sid: 'KiroListingReads', actions: ['dynamodb:GetItem'], resources: [agentsTable.tableArn],
    conditions: { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': [KIRO_LISTING_PARTITIONS] } },
  }));
}

/**
 * 7.51.00, on the runtime's role: a run's row in its month's runs list kept current at its end (runtime/runs.py
 * RunStore._listed: GetItem and UpdateItem of those partitions only), and a child run's seeds (`seed_restart`:
 * lambda/engineering/runtime/restart.py): the parent's working trees read (its agents' checkpoint and submitted
 * patches; its checkpoints and transcripts are read with the grants it has), and each seed and its patch written
 * under the child's own `_seed/` (create-only: the bucket refuses a put without If-None-Match). Learn's model and its
 * spend are the grants it already has. No agent role is granted anything: an agent reads its own run's `_seed/` with
 * its run's keys, and writes none.
 */
function grantChildRuns(role: iam.IRole, table: dynamodb.ITable, workspaceBucket: s3.IBucket): void {
  role.addToPrincipalPolicy(new iam.PolicyStatement({
    sid: 'RunsListRows', actions: ['dynamodb:GetItem', 'dynamodb:UpdateItem'], resources: [table.tableArn],
    conditions: inEngineeringPartitions(role, (keys) => keys.runlistPartitions),
  }));
  const picks: readonly (readonly [string, string, (keys: EngineeringKeys) => string])[] = [
    ['RestartReadsPatches', 's3:GetObject', (keys) => keys.patches],
    // 7.53.00: a Kiro agent's saved session, copied beside its seed (the child's agent session/loads it).
    ['RestartReadsKiroSessions', 's3:GetObject', (keys) => keys.kiroSessions],
    ['WriteRestartSeeds', 's3:PutObject', (keys) => keys.seeds]];
  const granted = picks.flatMap(([sid, action, pick]) => {
    const objects = engineeringObjectArns(role, workspaceBucket, pick);
    role.addToPrincipalPolicy(new iam.PolicyStatement({ sid, actions: [action], resources: objects }));
    return objects;
  });
  acknowledgeNag(role, [{
    id: 'AwsSolutions-IAM5',
    reason: 'The agents\' patch objects and saved Kiro sessions of every run (read only: a child run\'s seed copies its parent\'s) and the runs\' seeds (create-only, each under its child run\'s own _seed/): known only at run time',
    findings: granted.map(resourceFinding),
  }]);
}

/** `actions` on `key`, only when one of `services` (in this region) calls KMS for the role. */
export function viaServices(key: kms.IKey, actions: string[], services: string[]): iam.PolicyStatement {
  const region = cdk.Stack.of(key).region;
  return new iam.PolicyStatement({
    actions,
    resources: [key.keyArn],
    conditions: { StringEquals: { 'kms:ViaService': services.map((service) => `${service}.${region}.amazonaws.com`) } },
  });
}

/**
 * The runtime's role at a run's end (7.50.00): the issue's trusted triage row (``grantIssueTriage``), and Learn's read
 * of the agents' transcripts and the run's manifest and index entry (``grantTranscripts``); 7.51.00: the runs list and
 * a child run's seeds (``grantChildRuns``); 7.52.00: a Tenets run's draft and a triage's lock (``grantTenetsEnd``);
 * 7.114.00: an Understand run's pack drafts (``grantPackDrafts``).
 *
 * The runtime's role (Learn, the run's end): read the agents' transcripts (GetObject, and a listing under their
 * prefix only), and write each run's manifest and its index entry, create-only (the workspace bucket refuses a put
 * without If-None-Match). No other run object is written, and no transcript.
 */
export function grantRunEnd(role: iam.IRole, workspaceBucket: s3.IBucket, agentsTable: dynamodb.ITable,
  engineeringTable: dynamodb.ITable): void {
  grantIssueTriage(role, workspaceBucket, agentsTable);
  grantTranscripts(role, workspaceBucket);
  grantChildRuns(role, engineeringTable, workspaceBucket);
  grantTenetsEnd(role, workspaceBucket, engineeringTable);
  grantPackDrafts(role, workspaceBucket, engineeringTable);
}

/** An understander's recorded tenets of a run (7.52.00, lambda/engineering/runtime/tenets_end.py). */
const TENETS_RECORD_KEYS = 'ws/*/runs/*/*/commits/*/_tenets/*';
/**
 * Every attribute a tenets draft writes (lambda/engineering/knowledge/tenets.py DRAFT_ATTRIBUTES; a Python test holds the
 * two equal): the counter's `versions`, the version's and its log's and its run's rows. Never an acceptance's
 * (`accepted_version`, `accepted_digest`, `accepted_ids`, `decided_by`, `rendering_digest`), nor a knowledge pack's
 * approval (`approved_version`), which the Agents API alone writes.
 */
export const TENETS_DRAFT_ATTRIBUTES = ['pk', 'sk', 'versions', 'version', 'status', 'record', 'author', 'author_kind',
  'run_id', 'base_version', 'created_at', 'event', 'by', 'at'];

/**
 * A Tenets run's end and a triage run's hard lock (7.52.00), on the runtime's role: the understander's recorded tenets
 * read (`GetObject` on the runs' `_tenets/` objects only, no listing); the repositories' rows read (`GetItem` on
 * `WS#<scope>#REPO#*` under each scope a grant names, never the agent memory's `…#AMEM#REPO#…`: the tenets' counter, its accepted ids, for the
 * triage's lock and the draft's number); and the draft
 * written (`PutItem` and `UpdateItem` on those partitions, of the draft's attributes alone: `dynamodb:Attributes`), so the
 * runtime drafts and never accepts, rejects or approves anything.
 */
function grantTenetsEnd(role: iam.IRole, workspaceBucket: s3.IBucket, engineeringTable: dynamodb.ITable): void {
  const records = workspaceBucket.arnForObjects(TENETS_RECORD_KEYS);
  role.addToPrincipalPolicy(new iam.PolicyStatement({
    sid: 'TenetsRecords', actions: ['s3:GetObject'], resources: [records],
  }));
  acknowledgeNag(role, [{
    id: 'AwsSolutions-IAM5',
    reason: 'Read-only on the understanders\' tenets objects of every run: a run\'s end reads only the key its understander task recorded',
    findings: [resourceFinding(records)],
  }]);
  const repoPartitions = engineeringKeysOf(role, (keys) => keys.repoPartitions);
  role.addToPrincipalPolicy(new iam.PolicyStatement({
    sid: 'TenetsReads', actions: ['dynamodb:GetItem'], resources: [engineeringTable.tableArn],
    conditions: { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': repoPartitions } },
  }));
  role.addToPrincipalPolicy(new iam.PolicyStatement({
    sid: 'TenetsDrafts', actions: ['dynamodb:PutItem', 'dynamodb:UpdateItem'], resources: [engineeringTable.tableArn],
    conditions: {
      'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': repoPartitions },
      'ForAllValues:StringEquals': { 'dynamodb:Attributes': TENETS_DRAFT_ATTRIBUTES },
    },
  }));
}

/**
 * Every attribute a run's pack drafts put (lambda/engineering/knowledge/store.py PACK_DRAFT_ATTRIBUTES; a Python test
 * holds the two equal): a version's row and the run's `KPACKRUN#` row (and the names its updates write). Never an
 * approval's (`approved_version`, `approved_by`, `approved_at`) nor its rendering's (`rendering_digest`), which the Agents
 * API alone writes.
 */
export const PACK_DRAFT_ATTRIBUTES = ['pk', 'sk', 'versions', 'package', 'version', 'status', 'author', 'author_kind',
  'reason', 'built_from', 'base_version', 'created_at', 'flagged', 'run_id', 'at', 'packages', 'unreadable', 'drafted',
  'failed'];
/**
 * What a run's pack drafts update (store.py PACK_DRAFT_UPDATES): the counter's `ADD versions`, and each package's outcome
 * added to the run's row's `drafted` or `failed` as its publish ends.
 */
export const PACK_DRAFT_UPDATES = ['pk', 'sk', 'versions', 'drafted', 'failed'];

/**
 * An Understand run's end (7.114.00, KB-1), on the runtime's role: the done mappers' recorded notes read (`GetObject` on
 * the runs' `<shard>.jsonl` objects, no listing); the packages' versions read (the approved one a draft starts from) and
 * each draft's objects written (`GetObject` and `PutObject` on the pack version keys, create-only: the bucket refuses a
 * put without If-None-Match, so no version's object is ever written over); and the drafts' rows: `PutItem` of a version's
 * or the run's row (their attributes alone) and `UpdateItem` of the counter's `versions` or the run's `drafted` and
 * `failed` alone, on `WS#<scope>#REPO#*` (each scope a grant names), so the runtime drafts and never approves. The rows' reads are grantTenetsEnd's `TenetsReads`
 * (GetItem on the same partitions).
 */
function grantPackDrafts(role: iam.IRole, workspaceBucket: s3.IBucket, engineeringTable: dynamodb.ITable): void {
  // The mappers' notes of a run (7.114.00, lambda/engineering/runtime/understand_end.py): `<shard>.jsonl` under a
  // mapper's package (workspace/layout.py agent_shard_key; the hunters' finding shards share the layout, read by no
  // end step); a knowledge pack version's objects (workspace/layout.py knowledge_key).
  // (8.00.00) and each mapper's listing of its package beside them (runtime/listing.py `listing.json`), the kept
  // citations' check; read only, by the keys a mapper task recorded.
  const notes = [(keys: EngineeringKeys) => keys.findings, (keys: EngineeringKeys) => keys.listings]
    .flatMap((pick) => engineeringObjectArns(role, workspaceBucket, pick));
  const versions = engineeringObjectArns(role, workspaceBucket, (keys) => keys.packVersions);
  role.addToPrincipalPolicy(new iam.PolicyStatement({ sid: 'PackNotes', actions: ['s3:GetObject'], resources: notes }));
  role.addToPrincipalPolicy(new iam.PolicyStatement({
    sid: 'PackVersionObjects', actions: ['s3:GetObject', 's3:PutObject'], resources: versions,
  }));
  acknowledgeNag(role, [{
    id: 'AwsSolutions-IAM5',
    reason: 'The mappers\' notes and listings objects of every run (read only: a run\'s end reads only the keys its mapper tasks recorded) and the knowledge packs\' version objects (read, and create-only writes of a draft\'s): known only at run time',
    findings: [...notes, ...versions].map(resourceFinding),
  }]);
  const partitions = { 'dynamodb:LeadingKeys': engineeringKeysOf(role, (keys) => keys.repoPartitions) };
  role.addToPrincipalPolicy(new iam.PolicyStatement({
    sid: 'PackDraftRows', actions: ['dynamodb:PutItem'], resources: [engineeringTable.tableArn],
    conditions: {
      'ForAllValues:StringLike': partitions,
      'ForAllValues:StringEquals': { 'dynamodb:Attributes': PACK_DRAFT_ATTRIBUTES },
    },
  }));
  role.addToPrincipalPolicy(new iam.PolicyStatement({
    sid: 'PackDraftUpdates', actions: ['dynamodb:UpdateItem'], resources: [engineeringTable.tableArn],
    conditions: {
      'ForAllValues:StringLike': partitions,
      'ForAllValues:StringEquals': { 'dynamodb:Attributes': PACK_DRAFT_UPDATES },
    },
  }));
}

/**
 * The agents' transcripts (lambda/engineering/runtime/harness/transcript.py, 7.50.00): each session writes its own under
 * its own keys (the agent role's `WriteOwnKeys`, unchanged), and nobody else writes them. Learn reads a failed
 * attempt's (learning/transcripts.py). A run's manifests and the transcripts' index by flow and day
 * (lambda/engineering/runtime/manifest.py) are written here.
 */
function grantTranscripts(role: iam.IRole, workspaceBucket: s3.IBucket): void {
  const transcriptKeys = engineeringKeysOf(role, (keys) => keys.transcripts);
  const transcripts = transcriptKeys.map((pattern) => workspaceBucket.arnForObjects(pattern));
  const written = [(keys: EngineeringKeys) => keys.manifests, (keys: EngineeringKeys) => keys.transcriptsIndex]
    .flatMap((pick) => engineeringObjectArns(role, workspaceBucket, pick));
  role.addToPrincipalPolicy(new iam.PolicyStatement({
    sid: 'LearnReadsTranscripts', actions: ['s3:GetObject'], resources: transcripts,
  }));
  role.addToPrincipalPolicy(new iam.PolicyStatement({
    sid: 'LearnListsTranscripts', actions: ['s3:ListBucket'], resources: [workspaceBucket.bucketArn],
    conditions: { StringLike: { 's3:prefix': transcriptKeys } },
  }));
  role.addToPrincipalPolicy(new iam.PolicyStatement({
    sid: 'WriteRunManifests', actions: ['s3:PutObject'], resources: written,
  }));
  acknowledgeNag(role, [{
    id: 'AwsSolutions-IAM5',
    reason: 'The agents\' transcript objects (read only, one per run, agent, commit and attempt, known only at run time) and each run\'s manifest and index entry (create-only): no other run object',
    findings: [...transcripts, ...written].map(resourceFinding),
  }]);
}

/**
 * `s3:GetObject` on the checkout cache's READY markers only (`engineering/cache/*\/*\/*\/READY`, their manifests): a launch
 * and a continuation take the generation they find (lambda/engineering/runtime/checkout_cache.py). No entry's files,
 * no list (a missing marker answers 403, read as missing).
 */
export function grantCacheReadyReads(role: iam.Role, rawDataBucket: s3.IBucket): void {
  const ready = rawDataBucket.arnForObjects(CACHE_READY_KEYS);
  role.addToPrincipalPolicy(new iam.PolicyStatement({ sid: 'CheckoutCacheReady', actions: ['s3:GetObject'], resources: [ready] }));
  acknowledgeNag(role, [{
    id: 'AwsSolutions-IAM5',
    reason: 'Read-only on the checkout cache\'s READY markers (one per connection, commit and generation, known only at '
      + 'run time): a launch or a continuation takes the generation it finds; no entry\'s files, no list',
    findings: [resourceFinding(ready)],
  }]);
}

/**
 * (7.608.00) A flow's plan check takes its pass arrow only on its reviewer's approval, read in the review itself
 * (lambda/engineering/flow/record.py `plan_rounds`, the runtime's tick): the plan reviewers' reviews only, read only.
 */
export function grantPlanReviewReads(role: iam.Role, workspaceBucket: s3.IBucket): void {
  const planReviews = workspaceBucket.arnForObjects(ENGINEERING_PLAN_REVIEW_KEYS);
  role.addToPrincipalPolicy(new iam.PolicyStatement({
    sid: 'ReadPlanReviews', actions: ['s3:GetObject'], resources: [planReviews],
  }));
  acknowledgeNag(role, [{
    id: 'AwsSolutions-IAM5',
    reason: 'Read-only on the plan reviewers\' review objects of every run: a plan check reads only the keys its reviewers\' tasks recorded',
    findings: [resourceFinding(planReviews)],
  }]);
}

/**
 * (7.607.00) The agents-only models (Fable 5.2) `agentRole`'s execution role is granted: those the deployment prices
 * (as the harness runs only a priced model): (7.614.00) by the runtime's defaults (DEFAULT_PRICED_AGENT_MODEL_IDS,
 * caps.py's), or by `-c engineeringModelPrices`; none for a role `-c engineeringHarness` puts on Kiro, which never
 * runs one (model_choice.native_only). The inference scope's profiles narrow it further (claude-model-grant.ts). The
 * harness still refuses Fable by name until the account's data retention reads aws_review
 * (engineering-fable-retention.ts): the grant is what a session may call, the mode whether it is started.
 */
export function agentModelsOf(scope: Construct, agentRole: string, roles: readonly string[]): string[] {
  if (engineeringHarness(scope, roles).kiroRoles.includes(agentRole)) return [];
  const priced = modelPrices(scope);
  return AGENT_ONLY_MODEL_IDS.filter((id) => DEFAULT_PRICED_AGENT_MODEL_IDS.includes(id) || id in priced);
}
