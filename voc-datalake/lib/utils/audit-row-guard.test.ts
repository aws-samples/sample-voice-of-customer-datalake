/**
 * The audit-row guard (lib/utils/audit-row-guard.ts) on the whole app: every role that can write a table holding
 * `AUDIT#*` rows is denied changing or removing them there, and only the audit writers may put one.
 */
import * as cdk from 'aws-cdk-lib';
import { Template } from 'aws-cdk-lib/assertions';
import * as dynamodb from 'aws-cdk-lib/aws-dynamodb';
import * as iam from 'aws-cdk-lib/aws-iam';
import { afterAll, describe, expect, it } from 'vitest';
import { z } from 'zod';

import { globMatches, IamPolicySchema, statementsByRole, type IamStatement } from '../test-support/iam-statements';
import { ENGINEERING_OFF } from '../test-support/engineering-template';
import { cleanupAssemblyDirs, HARD_DELETE_BUILD, synthApp, SYNTH_TIMEOUT_MS } from '../test-support/synth-app';
import {
  AUDIT_DENY_CHANGE_BUT_ID_SID, AUDIT_DENY_CHANGE_SID, AUDIT_DENY_ID_OTHER_ATTRIBUTES_SID, AUDIT_DENY_OTHER_PARTITION_SID,
  AUDIT_DENY_UPDATE_OUTSIDE_ID_SID, AUDIT_DENY_WRITE_SID, AUDIT_ID_REPLACEMENT_ATTRIBUTES, applyAuditRowGuard,
  type NamedAuditWriter,
} from './audit-row-guard';
import { byCodeUnit } from './compare';

const GUARDED_TABLES = ['AggregatesTable', 'ProjectsTable', 'ParticipantsTable', 'FeatureRequestsTable',
  'ConversationsTable', 'WorkspacesTable', 'AgentsTable'] as const;
const WRITES = /^dynamodb:(PutItem|UpdateItem|DeleteItem|BatchWriteItem|\*)$/;
/** A workspace's own audit partitions in the tables it writes rows of (7.106.00: an accept's
 *  `WS#{ws}#AUDIT#product_context`, lambda/shared/product_proposals.py `audit_pk`), one workspace id per pattern. */
const WORKSPACE_AUDIT_PATTERN = `WS#ws_${'?'.repeat(26)}#AUDIT#*`;
/** (8.00.00, the owner's decision #9) The deployment's engineering scope's audit partitions (voc-engineering's
 *  `WS#default#AUDIT#hostwrite#…`, lambda/engineering/connectors/records.py `hostwrite_pk`). */
const ENGINEERING_SCOPE_AUDIT_PATTERN = 'WS#default#AUDIT#*';
const AUDIT_CONDITION = { 'ForAnyValue:StringLike': { 'dynamodb:LeadingKeys': ['AUDIT#*', WORKSPACE_AUDIT_PATTERN] } };
/** On voc-engineering (and a statement naming it among others), the engineering scope's audit partitions too: a role
 *  that writes no such table keeps its policy's size. */
const ENGINEERING_AUDIT_CONDITION = { 'ForAnyValue:StringLike': { 'dynamodb:LeadingKeys': ['AUDIT#*',
  WORKSPACE_AUDIT_PATTERN, ENGINEERING_SCOPE_AUDIT_PATTERN] } };
/** (8.00.00, decision #14 and stream A2) What the Agents API may put in voc-agents: the engineering audit and the
 *  repository connections' audit under it, the deployment's and one workspace id's; and (stream A4) an agent's pause
 *  and resume history. */
const AGENTS_API_AUDIT_PUTS = ['AUDIT#engineering', 'AUDIT#engineering#*', `WS#ws_${'?'.repeat(26)}#AUDIT#engineering`,
  `WS#ws_${'?'.repeat(26)}#AUDIT#engineering#*`, 'AUDIT#agent#*', `WS#ws_${'?'.repeat(26)}#AUDIT#agent#*`];
/** (8.00.00, stream A3) What the Agents API's engineering writes policy may put in voc-engineering: the skills' and the
 *  Registry cards' history, and (stream A4) the connections' knowledge log, under the deployment's engineering scope
 *  and one workspace id's. */
const ENGINEERING_HISTORY_PUTS = ['skill', 'card', 'knowledge', 'memory'].flatMap((kind) => [`WS#default#AUDIT#engineering#${kind}#*`,
  `WS#ws_${'?'.repeat(26)}#AUDIT#engineering#${kind}#*`]);
/** (Stream A5) The runs' history rows' writers, as the default synth's holders are named. */
const RUN_HISTORY_WRITERS = ['VocCoreStack/EngineeringBoardWritesPolicy', 'VocCoreStack/EngineeringStartWritesPolicy',
  'VocCoreStack/EngineeringSupervisorWritesPolicy', 'VocProcessingStack/EngineeringRuntimeEngineeringDeliveryRole',
  'VocProcessingStack/EngineeringRuntimeEngineeringSupervisorRole'];
/** A put Deny's limit on `table`: every audit partition but the `keys` patterns the role writes. */
function heldToPatterns(table: string, keys: string[]) {
  return { tables: [table], condition: { ...AUDIT_CONDITION, 'ForAnyValue:StringNotLike': { 'dynamodb:LeadingKeys': keys } } };
}

describe('the workspace audit partition (7.106.00)', () => {
  it('a workspace accept\'s audit key is an audit key the guard names, and no other workspace row is', () => {
    // lambda/shared/product_proposals.py audit_pk(workspace=WorkspaceScope(ws)), pinned on the Python side too
    // (lambda/shared/test/test_product_proposals.py).
    const key = 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#AUDIT#product_context';
    expect(AUDIT_CONDITION['ForAnyValue:StringLike']['dynamodb:LeadingKeys'].some((p) => globMatches(p, key))).toBe(true);
    // (8.00.00, decision #9) and the engineering scope's host writes' audit, under default's id and a workspace's
    for (const engineering of ['WS#default#AUDIT#hostwrite#WRITES#01JD3R4NZXQ7Y2W8K4M6P9T0AB',
      'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#AUDIT#hostwrite#DOCS#conn-1']) {
      expect(ENGINEERING_AUDIT_CONDITION['ForAnyValue:StringLike']['dynamodb:LeadingKeys']
        .some((p) => globMatches(p, engineering))).toBe(true);
    }
    for (const other of ['WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#PROJECT#p1', 'AUDIX#x',
      'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#SOURCE#web#AUDIT#x', 'WS#default#WRITES#01JD3R4NZXQ7Y2W8K4M6P9T0AB',
      'WS#default#DOCS#conn-1', 'WS#default#RUN#x#AUDIT#y']) {
      expect(ENGINEERING_AUDIT_CONDITION['ForAnyValue:StringLike']['dynamodb:LeadingKeys']
        .some((p) => globMatches(p, other))).toBe(false);
      expect(AUDIT_CONDITION['ForAnyValue:StringLike']['dynamodb:LeadingKeys'].some((p) => globMatches(p, other)))
        .toBe(false);
    }
  });
});

/** Whether the guard names `key` an audit key, and whether the Agents API may put it. */
function guardedAndTheAgentsApis(key: string): { guarded: boolean; agentsApiPuts: boolean } {
  return {
    guarded: AUDIT_CONDITION['ForAnyValue:StringLike']['dynamodb:LeadingKeys'].some((p) => globMatches(p, key)),
    agentsApiPuts: AGENTS_API_AUDIT_PUTS.some((p) => globMatches(p, key)),
  };
}

describe('the repository connections\' audit partition (8.00.00, stream A2)', () => {
  // lambda/engineering/connectors/connections.py audit_partition, under the deployment's scope and a workspace's
  // (pinned on the Python side by lambda/engineering/connectors/test/test_connections_audit_partition.py).
  const keys = ['AUDIT#engineering#connections', 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#AUDIT#engineering#connections'];

  it('is an audit key the guard names, the Agents API\'s to put, beside the engineering audit', () => {
    for (const key of keys) {
      expect(guardedAndTheAgentsApis(key)).toStrictEqual({ guarded: true, agentsApiPuts: true });
    }
    for (const engineering of ['AUDIT#engineering', 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#AUDIT#engineering']) {
      expect(AGENTS_API_AUDIT_PUTS.some((p) => globMatches(p, engineering))).toBe(true);
    }
  });

  it('is not the connections\' own partition, whose rows change (and the old audit rows with them)', () => {
    // (REVIEW-3 cdk-iam-02) nor a partition that only starts with the engineering audit's name
    for (const other of ['CONNECTIONS#default', 'CONNECTIONS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8',
      'AUDIT#WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8', 'AUDIT#delete', 'AUDIT#engineeringX',
      'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#AUDIT#engineering_other']) {
      expect(AGENTS_API_AUDIT_PUTS.some((p) => globMatches(p, other))).toBe(false);
    }
    expect(AUDIT_CONDITION['ForAnyValue:StringLike']['dynamodb:LeadingKeys']
      .some((p) => globMatches(p, 'CONNECTIONS#default'))).toBe(false);
  });
});

describe('an agent\'s pause and resume history partition (8.00.00, stream A4)', () => {
  // lambda/shared/agents_store.py agent_history_partition, ws_repo.py agent_history_pk (pinned on the Python side by
  // lambda/shared/test/test_agents_store_workspace.py).
  const ws = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8';

  it('is an audit key of voc-agents the Agents API may put; the agent\'s own partition is not', () => {
    for (const key of ['AUDIT#agent#ag_0123456789ab', `WS#${ws}#AUDIT#agent#ag_0123456789ab`]) {
      expect(guardedAndTheAgentsApis(key)).toStrictEqual({ guarded: true, agentsApiPuts: true });
    }
    for (const other of ['AGENT#ag_0123456789ab', `WS#${ws}#AGENT#ag_0123456789ab`,
      `AUDIT#WS#${ws}`, 'AUDIT#delete']) {
      expect(AGENTS_API_AUDIT_PUTS.some((p) => globMatches(p, other))).toBe(false);
    }
  });
});

describe('the engineering settings\', skills\' and cards\' history partitions (8.00.00, stream A3)', () => {
  // lambda/shared/engineering_settings_rows.py history_partition, engineering/skills/store.py and
  // engineering/registry/cards.py _log_pk (pinned on the Python side by shared/test/
  // test_engineering_settings_history_partition.py and engineering/skills/test/test_log_audit_partition.py).
  const ws = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8';
  const settings = ['AUDIT#engineering#settings#engineering', `WS#${ws}#AUDIT#engineering#settings#engineering_setup`];
  const history = ['WS#default#AUDIT#engineering#skill##fixer', `WS#${ws}#AUDIT#engineering#skill#conn-1#fixer`,
    'WS#default#AUDIT#engineering#card#fixer-python', `WS#${ws}#AUDIT#engineering#card#fixer-python`];

  it('the settings\' history is an audit key of voc-agents the Agents API may put, as the engineering audit', () => {
    for (const key of settings) {
      expect(guardedAndTheAgentsApis(key)).toStrictEqual({ guarded: true, agentsApiPuts: true });
    }
    for (const other of ['SETTINGS#engineering', `WS#${ws}#SETTINGS#engineering_setup`]) {
      expect(AGENTS_API_AUDIT_PUTS.some((p) => globMatches(p, other))).toBe(false);
    }
  });

  it('the skills\' and cards\' history are audit keys of voc-engineering the Agents API\'s writes policy may put', () => {
    for (const key of history) {
      expect(ENGINEERING_AUDIT_CONDITION['ForAnyValue:StringLike']['dynamodb:LeadingKeys']
        .some((p) => globMatches(p, key))).toBe(true);
      expect(ENGINEERING_HISTORY_PUTS.some((p) => globMatches(p, key))).toBe(true);
    }
    // (stream A4) a connection's knowledge log (engineering/knowledge/store.py knowledge_log_pk), never its own partition
    // and (stream A4) a repository or role memory's people's decisions (engineering/agent_memory/store.py _log_pk)
    for (const key of ['WS#default#AUDIT#engineering#knowledge#conn-1', `WS#${ws}#AUDIT#engineering#knowledge#conn-1`,
      'WS#default#AUDIT#engineering#memory#REPO#conn-1', `WS#${ws}#AUDIT#engineering#memory#ROLE#conn-1#fixer`]) {
      expect(ENGINEERING_HISTORY_PUTS.some((p) => globMatches(p, key))).toBe(true);
    }
    for (const other of ['WS#default#SKILL##fixer', `WS#${ws}#AGENTCARD#fixer-python`, `WS#${ws}#REPO#conn-1`,
      `WS#${ws}#AMEM#REPO#conn-1`,
      'WS#default#AUDIT#hostwrite#WRITES#x', `WS#${ws}#AUDIT#engineering`]) {
      expect(ENGINEERING_HISTORY_PUTS.some((p) => globMatches(p, other))).toBe(false);
    }
  });
});

/** Table → the roles that may PUT an audit row there (the audit writers; the settings API only `AUDIT#delete`, the
 *  users API only `AUDIT#platform-admins`). */
/** (8.00.00, G139) The APIs whose only audit rows in voc-aggregates are their write audit's, AUDIT#write#* alone
 *  (lambda/shared/write_audit.py; lib/utils/write-audit-grants.ts). */
const WRITE_AUDIT_ONLY = ['VocApiStack/DataExplorerLambdaRole', 'VocApiStack/FeedbackEditLambdaRole',
  'VocApiStack/IntegrationsLambdaRole', 'VocApiStack/ManualImportLambdaRole', 'VocApiStack/MemoryLambdaRole',
  'VocApiStack/RadarLambdaRole', 'VocApiStack/S3ImportLambdaRole',
  'VocApiStack/ScrapersLambdaRole',
  // The Agents API's: in its VocCoreStack policy of its own, its role's inline policy being at its size check.
  'VocCoreStack/AgentsApiWriteAuditPolicy'];

const AUDIT_WRITERS: Record<(typeof GUARDED_TABLES)[number], string[]> = {
  // The logs API since 7.77.00: the deployment's cleared validation trail (AUDIT#delete only).
  AggregatesTable: ['VocApiStack/BallotsLambdaRole', 'VocApiStack/FeedbackFormLambdaRole', 'VocApiStack/LogsLambdaRole',
    'VocApiStack/SettingsLambdaRole',
    'VocApiStack/UsersLambdaRole', 'VocProcessingStack/RetentionWorkerRetentionRole',
    // A workspace's hard delete: its tombstones (AUDIT#tombstone#* only, the one-partition Deny below).
    'VocProcessingStack/WorkspaceDeleteWorkerDeleteRole', ...WRITE_AUDIT_ONLY].sort(byCodeUnit),
  // (8.00.00, G139) and the MCP tokens API's write audit rows (AUDIT#write#* alone).
  ProjectsTable: ['VocApiStack/GlobalMcpTokensApiRole', 'VocApiStack/PersonaGeneratorRole', 'VocApiStack/ProjectsLambdaRole'],
  // voc-retention since 7.72.00 (projects 3g2): a participant's tombstone and delete record, its PutItem pinned to
  // those two partitions (lib/stacks/retention-worker.ts).
  // Since 7.84.00 also its reads policy, which holds the participants' update: named a writer of the same two
  // partitions, so no Deny of it cancels the role's puts. (8.00.00: a policy of the role alone is judged with it,
  // test-support/iam-statements.ts statementsByRole; its Denies are the role's, lib/utils/role-denies.ts.)
  ParticipantsTable: ['VocApiStack/EngagementLambdaRole', 'VocProcessingStack/RetentionWorkerRetentionRole'],
  FeatureRequestsTable: ['VocApiStack/EngagementLambdaRole'],
  ConversationsTable: ['VocApiStack/ChatLambdaRole'],
  // A platform admin's entry, a workspace's creation and its membership changes (AUDIT#WS#<ws>); the users API a
  // deleted user's membership removals (AUDIT#WS#* only); the stack's workspace-resolution policy a platform admin's
  // entry from a domain API (AUDIT#WS#* only, lib/utils/workspace-resolution-grants.ts); the feedback forms a
  // workspace form's form_deleted row (AUDIT#WS#* only, beside their own FORM# writes); every other role writing
  // voc-workspaces gets the forge Deny.
  // The projects API's pin form lookup policy (3h-S7): named a writer of AUDIT#WS#* only so that no forge Deny in it
  // cancels the resolution policy's put the same role holds; it puts FORM#pf_ rows alone.
  // (8.00.00, G18) The chat API and the persona generator: a workspace's delete record's copy in its own audit
  // (AUDIT#WS#* only, lambda/shared/delete_audit.py workspace_twin). The ballots API (8.00.00): a room vote opened or
  // closed (AUDIT#WS#* in voc-workspaces, AUDIT#write#* in voc-aggregates only, lambda/shared/write_audit.py).
  // (8.00.00, G118) The agents API: a workspace's agent or workflow deleted for good (AUDIT#WS#* only).
  WorkspacesTable: ['VocApiStack/AgentsLambdaRole', 'VocApiStack/BallotsLambdaRole', 'VocApiStack/ChatLambdaRole',
    'VocApiStack/FeedbackFormLambdaRole', 'VocApiStack/GlobalMcpTokensApiRole',
    'VocApiStack/PersonaGeneratorRole', 'VocApiStack/UsersLambdaRole',
    'VocApiStack/WorkspaceResolutionPolicy', 'VocApiStack/WorkspacesLambdaRole',
    // The pin form lookup policy is VocCoreStack's since 8.00.00 (the table's stack: VocApiStack's resource budget).
    'VocCoreStack/PinFormLookupPolicy',
    // voc-retention (8.00.00): a workspace erasure job's review lists (AUDIT#WS#<one id> only); its reads and migration
    // policies, which update voc-workspaces, are named writers of the same partition so no Deny of theirs cancels it
    // (judged with the role, theirs alone).
    'VocProcessingStack/RetentionWorkerRetentionRole',
    // A trial's end (7.71.00): its trial_paused and plugin_disabled rows (AUDIT#WS#* only).
    'VocProcessingStack/TrialExpiryRole',
    // A workspace's hard delete: the platform's completed row (AUDIT#workspace-deletes only).
    'VocProcessingStack/WorkspaceDeleteWorkerDeleteRole'],
  // (8.00.00, the owner's decision #14) voc-agents: the agents API alone, its engineering audit (AUDIT#engineering and a
  // workspace's WS#{ws}#AUDIT#engineering, below) and (stream A2) the repository connections' audit under them; every
  // other writer of voc-agents gets the forge Deny.
  AgentsTable: ['VocApiStack/AgentsLambdaRole'],
};

type Statement = IamStatement;

// The hard delete as the tests build it (refused to a deployment until the per-person export exists): its job is one
// of the audit writers when it is built. Without the engineering agents: voc-engineering's writers, which the agents
// (on by default) add, are read by the describe of their own below, on the default synth.
const synthed = synthApp(ENGINEERING_OFF, undefined, HARD_DELETE_BUILD);
afterAll(cleanupAssemblyDirs);

// Roles and customer-managed policies alike (the guard guards both, lib/utils/audit-row-guard.ts).
const byRole = statementsByRole(synthed);

/** The guarded tables a statement names (by logical id, in a GetAtt or an import). */
const tablesOf = (statement: Statement): string[] =>
  GUARDED_TABLES.filter((table) => new RegExp(`${table}[0-9A-F]{8}`).test(JSON.stringify(statement.Resource)));
const actionsOf = (statement: Statement): string[] => [statement.Action].flat();

function writtenBy(statements: Statement[]): string[] {
  return [...new Set(statements
    .filter((s) => (s.Effect ?? 'Allow') === 'Allow' && actionsOf(s).some((a) => WRITES.test(a)))
    .flatMap(tablesOf))].sort(byCodeUnit);
}
/** What {@link denied} answers when the role has no statement with that sid. */
const NO_STATEMENT: Statement = { Action: [], Resource: undefined };
const denied = (statements: Statement[], sid: string): Statement => statements.find((s) => s.Sid === sid) ?? NO_STATEMENT;
/** (8.00.00, G104) A holder's id-replacement Denies of one kind: `sid`, or `sid` numbered (one per replaced table). */
const idDeniesOf = (statements: Statement[], sid: string): Statement[] =>
  statements.filter((s) => s.Sid === sid || new RegExp(`^${sid}\\d+$`).test(s.Sid ?? ''));

/** `role`'s one-partition Deny, held to a Deny of the puts (put and batch-write) in voc-aggregates alone. */
function aggregatesPutDeny(role: string): Statement {
  const deny = denied(byRole.get(role) ?? [], AUDIT_DENY_OTHER_PARTITION_SID);
  expect(deny.Effect).toBe('Deny');
  expect(actionsOf(deny).sort(byCodeUnit)).toStrictEqual(['dynamodb:BatchWriteItem', 'dynamodb:PutItem']);
  expect(tablesOf(deny)).toStrictEqual(['AggregatesTable']);
  return deny;
}
/** `role`'s limits of its audit rows to their own partitions: the guarded tables each names, and its condition. */
const partitionLimits = (role: string) => (byRole.get(role) ?? [])
  .filter((s) => (s.Sid ?? '').startsWith(AUDIT_DENY_OTHER_PARTITION_SID))
  .map((s) => ({ tables: tablesOf(s), condition: s.Condition }))
  .sort((a, b) => byCodeUnit(a.tables.join(), b.tables.join()));

describe('audit rows (AUDIT#*) across every stack', () => {
  const writers = [...byRole].filter(([, statements]) => writtenBy(statements).length > 0);

  it('covers every role that writes a table holding audit rows', () => {
    expect(writers.length).toBeGreaterThan(30);
  });

  it.each(writers)('%s may not change or remove an audit row in any table it writes', (_role, statements) => {
    // Each written table sits in ONE of the two Denies (its ARN written once): the change-Deny for the tables the
    // role writes audit rows in, the write-Deny (change actions + puts) for every other one. Both carry the change
    // actions and the AUDIT# condition, so together they cover every table the role writes. (8.00.00, G104) A table
    // whose audit ids the retention worker replaces sits in a third, without the update, which its own two Denies hold
    // to the id replacement alone (the next case).
    const changeActions = ['dynamodb:BatchWriteItem', 'dynamodb:DeleteItem', 'dynamodb:UpdateItem'];
    const missing = (deny: Statement, actions: string[]) => actions.filter((action) => !actionsOf(deny).includes(action));
    const denies = [AUDIT_DENY_CHANGE_SID, AUDIT_DENY_WRITE_SID]
      .map((sid) => statements.find((statement) => statement.Sid === sid))
      .filter((statement) => statement !== undefined);
    expect(denies.map((deny) => ({ effect: deny.Effect, missing: missing(deny, changeActions), condition: deny.Condition })))
      .toStrictEqual(denies.map(() => ({ effect: 'Deny', missing: [], condition: AUDIT_CONDITION })));
    const replaced = idDeniesOf(statements, AUDIT_DENY_CHANGE_BUT_ID_SID);
    expect(replaced.map((deny) => ({ missing: missing(deny, ['dynamodb:BatchWriteItem', 'dynamodb:DeleteItem']),
      condition: deny.Condition }))).toStrictEqual(replaced.map(() => ({ missing: [], condition: AUDIT_CONDITION })));
    expect([...denies, ...replaced].flatMap(tablesOf).sort(byCodeUnit)).toStrictEqual(writtenBy(statements));
  });

  it('only the retention worker\'s holders replace an audit row\'s id (8.00.00, G104)', () => {
    const replacers = writers.filter(([, statements]) => idDeniesOf(statements, AUDIT_DENY_CHANGE_BUT_ID_SID).length > 0)
      .map(([role]) => role);
    expect(replacers.filter((role) => !/^VocProcessingStack\/RetentionWorker/.test(role))).toStrictEqual([]);
  });

  it.each(writers)('%s may update an audit row only to replace a +1 record\'s id, if at all (8.00.00, G104)', (_role, statements) => {
    const replaced = idDeniesOf(statements, AUDIT_DENY_CHANGE_BUT_ID_SID).flatMap(tablesOf).sort(byCodeUnit);
    const onTable = (sid: string, table: string) => idDeniesOf(statements, sid).filter((s) => tablesOf(s).includes(table));
    expect(replaced.map((table) => {
      const others = onTable(AUDIT_DENY_ID_OTHER_ATTRIBUTES_SID, table);
      return { actions: [...onTable(AUDIT_DENY_UPDATE_OUTSIDE_ID_SID, table), ...others].map(actionsOf),
        attributesHeld: JSON.stringify(others[0]?.Condition).includes('"dynamodb:Attributes"') };
    })).toStrictEqual(replaced.map(() => ({ actions: [['dynamodb:UpdateItem'], ['dynamodb:UpdateItem']],
      attributesHeld: true })));
  });

  it.each(GUARDED_TABLES)('%s: only its audit writers may put (or batch-write) an audit row', (table) => {
    // (8.00.00, G104) a non-writer's put Deny of a table whose ids it replaces is in its change-but-id Deny
    const putDenied = (statements: Statement[]): string[] => [denied(statements, AUDIT_DENY_WRITE_SID),
      ...idDeniesOf(statements, AUDIT_DENY_CHANGE_BUT_ID_SID).filter((s) => actionsOf(s).includes('dynamodb:PutItem'))]
      .flatMap(tablesOf);
    const mayPut = writers
      .filter(([, statements]) => writtenBy(statements).includes(table))
      .filter(([, statements]) => !putDenied(statements).includes(table))
      .map(([role]) => role).sort(byCodeUnit);
    expect(mayPut).toStrictEqual(AUDIT_WRITERS[table]);
  });

  it('a non-writer\'s one deny names every write (put, batch, update, delete), on audit keys only', () => {
    const deny = denied(byRole.get('VocApiStack/ManualImportProcessorRole') ?? [], AUDIT_DENY_WRITE_SID);
    expect(deny.Effect).toBe('Deny');
    expect(actionsOf(deny).sort(byCodeUnit))
      .toStrictEqual(['dynamodb:BatchWriteItem', 'dynamodb:DeleteItem', 'dynamodb:PutItem', 'dynamodb:UpdateItem']);
    expect(deny.Condition).toStrictEqual(AUDIT_CONDITION);
  });

  // (8.00.00, G139) and its write audit's rows, a partition a day.
  it.each([
    ['VocApiStack/UsersLambdaRole', ['AUDIT#platform-admins', 'AUDIT#write#*']],
  ])('%s may put only %s in voc-aggregates (no retention row, no tombstone, no other audit)', (role, partitions) => {
    const deny = aggregatesPutDeny(role);
    expect(deny.Condition).toStrictEqual({ ...AUDIT_CONDITION,
      'ForAnyValue:StringNotLike': { 'dynamodb:LeadingKeys': partitions } });
  });

  // 7.122.00: also the changes of a scope's default PII policy, the deployment's AUDIT#source_default and a
  // workspace's WS#{ws}#AUDIT#source_default (one workspace id per pattern), so a pattern's StringNotLike. 7.618.00: an
  // admin's Check again of the models (AUDIT#model_check). 8.00.00: an erasure's participants resolved
  // (AUDIT#erasure_resolutions); (G136) the deployment's write audit, a partition a day (AUDIT#write#*,
  // lambda/shared/write_audit.py).
  it('the settings API may put only AUDIT#delete, the source default\'s, the model check\'s, the erasure resolutions\' and the write audit rows in voc-aggregates', () => {
    const deny = aggregatesPutDeny('VocApiStack/SettingsLambdaRole');
    expect(deny.Condition).toStrictEqual({ ...AUDIT_CONDITION, 'ForAnyValue:StringNotLike': {
      'dynamodb:LeadingKeys': ['AUDIT#delete', 'AUDIT#source_default', `WS#ws_${'?'.repeat(26)}#AUDIT#source_default`,
        'AUDIT#model_check', 'AUDIT#erasure_resolutions', 'AUDIT#write#*'] } });
  });

  it('the settings API\'s own partitions are the ones its Deny lets through, and no other audit key is', () => {
    const deny = denied(byRole.get('VocApiStack/SettingsLambdaRole') ?? [], AUDIT_DENY_OTHER_PARTITION_SID);
    const own = z.object({ 'ForAnyValue:StringNotLike': z.object({ 'dynamodb:LeadingKeys': z.array(z.string()) }) })
      .parse(deny.Condition)['ForAnyValue:StringNotLike']['dynamodb:LeadingKeys'];
    const deniedPut = (key: string) => AUDIT_CONDITION['ForAnyValue:StringLike']['dynamodb:LeadingKeys']
      .some((pattern) => globMatches(pattern, key)) && !own.some((pattern) => globMatches(pattern, key));
    for (const key of ['AUDIT#delete', 'AUDIT#source_default', 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#AUDIT#source_default',
      'AUDIT#model_check', 'AUDIT#erasure_resolutions', 'AUDIT#write#2026-12-27']) {
      expect(deniedPut(key), key).toBe(false);
    }
    for (const key of ['AUDIT#retention', 'AUDIT#tombstone#web', 'AUDIT#source_defaults', 'AUDIT#model_checks',
      'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#AUDIT#product_context', 'WS#ws_short#AUDIT#source_default',
      'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#SOURCE#x#AUDIT#source_default']) {
      expect(deniedPut(key) || !AUDIT_CONDITION['ForAnyValue:StringLike']['dynamodb:LeadingKeys']
        .some((pattern) => globMatches(pattern, key)), key).toBe(true);
    }
    expect(deniedPut('AUDIT#retention')).toBe(true);
    expect(deniedPut('WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#AUDIT#product_context')).toBe(true);
  });

  it('only the agents, ballots, settings, users, logs, feedback-form and chat APIs, the persona generator, the workspace-resolution and pin form lookup policies, voc-retention, the trial expiry and the workspace delete carry a one-partition deny', () => {
    const holders = [...byRole].filter(([, statements]) => denied(statements, AUDIT_DENY_OTHER_PARTITION_SID) !== NO_STATEMENT);
    expect(holders.map(([role]) => role).sort(byCodeUnit)).toStrictEqual(['VocApiStack/AgentsLambdaRole',
      'VocApiStack/BallotsLambdaRole',
      'VocApiStack/ChatLambdaRole', 'VocApiStack/FeedbackFormLambdaRole', 'VocApiStack/LogsLambdaRole',
      'VocApiStack/PersonaGeneratorRole', 'VocApiStack/SettingsLambdaRole',
      'VocApiStack/UsersLambdaRole', 'VocApiStack/WorkspaceResolutionPolicy', 'VocCoreStack/PinFormLookupPolicy',
      'VocProcessingStack/RetentionWorkerRetentionRole',
      'VocProcessingStack/TrialExpiryRole', 'VocProcessingStack/WorkspaceDeleteWorkerDeleteRole',
      'VocApiStack/GlobalMcpTokensApiRole', ...WRITE_AUDIT_ONLY].sort(byCodeUnit));
  });

  it('the MCP tokens API puts only its write audit rows: AUDIT#write#* in voc-projects, AUDIT#WS#* in voc-workspaces (8.00.00, G139)', () => {
    expect(partitionLimits('VocApiStack/GlobalMcpTokensApiRole')).toStrictEqual([
      heldToPatterns('ProjectsTable', ['AUDIT#write#*']),
      heldToPatterns('WorkspacesTable', ['AUDIT#WS#*']),
    ]);
  });

  it.each(WRITE_AUDIT_ONLY)('%s may put only its write audit rows (AUDIT#write#*) in voc-aggregates (8.00.00, G139)', (role) => {
    expect(aggregatesPutDeny(role).Condition).toStrictEqual({ ...AUDIT_CONDITION,
      'ForAnyValue:StringNotLike': { 'dynamodb:LeadingKeys': ['AUDIT#write#*'] } });
  });

  // (7.72.00; since 7.84.00 its reads policy too, which holds the participants' update: named a writer of the same two;
  // since 8.00.00 both also put a workspace erasure job's review lists in that workspace's own audit, AUDIT#WS#<one id>;
  // the reads policy, the role's alone, judged with it)
  it.each(['VocProcessingStack/RetentionWorkerRetentionRole'])(
    '%s may put only a participant\'s tombstone and delete record in voc-participants and a workspace audit row in voc-workspaces', (holder) => {
      expect(partitionLimits(holder)).toStrictEqual([
        { tables: ['ParticipantsTable'], condition: { ...AUDIT_CONDITION,
          'ForAnyValue:StringNotEquals': { 'dynamodb:LeadingKeys': ['AUDIT#tombstone#participant', 'AUDIT#delete'] } } },
        { tables: ['WorkspacesTable'], condition: { ...AUDIT_CONDITION,
          'ForAnyValue:StringNotLike': { 'dynamodb:LeadingKeys': [`AUDIT#WS#ws_${'?'.repeat(26)}`] } } },
      ]);
    });

  it('the logs API puts only a deployment clear\'s AUDIT#delete and its write audit rows in voc-aggregates (7.77.00, 8.00.00)', () => {
    expect(partitionLimits('VocApiStack/LogsLambdaRole')).toStrictEqual([
      heldToPatterns('AggregatesTable', ['AUDIT#delete', 'AUDIT#write#*']),
    ]);
  });

  it('the feedback forms put only a deployment form\'s AUDIT#delete and the write audit in voc-aggregates and AUDIT#WS#* in voc-workspaces', () => {
    expect(partitionLimits('VocApiStack/FeedbackFormLambdaRole')).toStrictEqual([
      heldToPatterns('AggregatesTable', ['AUDIT#delete', 'AUDIT#write#*']),
      heldToPatterns('WorkspacesTable', ['AUDIT#WS#*']),
    ]);
  });

  it('VocApiStack/AgentsLambdaRole puts no audit row in voc-workspaces but a workspace delete record in AUDIT#WS#* '
    + '(G118), and in voc-agents only the engineering audit (8.00.00, decision #14), the connections\' under it (A2) '
    + 'and an agent\'s pause history (A4)', () => {
    expect(partitionLimits('VocApiStack/AgentsLambdaRole')).toStrictEqual([
      { tables: ['AgentsTable'], condition: { ...AUDIT_CONDITION, 'ForAnyValue:StringNotLike': {
        'dynamodb:LeadingKeys': AGENTS_API_AUDIT_PUTS } } },
      { tables: ['WorkspacesTable'], condition: { ...AUDIT_CONDITION,
        'ForAnyValue:StringNotLike': { 'dynamodb:LeadingKeys': ['AUDIT#WS#*'] } } },
    ]);
  });

  it.each(['VocApiStack/ChatLambdaRole', 'VocApiStack/PersonaGeneratorRole'])(
    '%s puts no audit row in voc-workspaces but a workspace delete record (or its copy) in AUDIT#WS#* (G18, G118)', (role) => {
      expect(partitionLimits(role)).toStrictEqual([
        { tables: ['WorkspacesTable'], condition: { ...AUDIT_CONDITION,
          'ForAnyValue:StringNotLike': { 'dynamodb:LeadingKeys': ['AUDIT#WS#*'] } } },
      ]);
    });

  it('the pin form lookup policy may put no audit row but AUDIT#WS#* in voc-workspaces, and changes none (3h-S7)', () => {
    expect(partitionLimits('VocCoreStack/PinFormLookupPolicy')).toStrictEqual([
      { tables: ['WorkspacesTable'], condition: { ...AUDIT_CONDITION,
        'ForAnyValue:StringNotLike': { 'dynamodb:LeadingKeys': ['AUDIT#WS#*'] } } },
    ]);
    const statements = byRole.get('VocCoreStack/PinFormLookupPolicy') ?? [];
    expect(denied(statements, AUDIT_DENY_CHANGE_SID)).not.toBe(NO_STATEMENT);
    expect(denied(statements, AUDIT_DENY_WRITE_SID)).toBe(NO_STATEMENT);
  });

  it('the workspace delete puts only its tombstones in voc-aggregates and its completed rows in voc-workspaces', () => {
    expect(partitionLimits('VocProcessingStack/WorkspaceDeleteWorkerDeleteRole')).toStrictEqual([
      { tables: ['AggregatesTable'], condition: { ...AUDIT_CONDITION,
        'ForAnyValue:StringNotLike': { 'dynamodb:LeadingKeys': ['AUDIT#tombstone#*'] } } },
      { tables: ['WorkspacesTable'], condition: { ...AUDIT_CONDITION,
        'ForAnyValue:StringNotEquals': { 'dynamodb:LeadingKeys': ['AUDIT#workspace-deletes'] } } },
    ]);
    // Its batch deletes, on WS#{one id}#* only, never reach an audit row: the change-Deny holds them too.
    const statements = byRole.get('VocProcessingStack/WorkspaceDeleteWorkerDeleteRole') ?? [];
    expect(actionsOf(denied(statements, AUDIT_DENY_CHANGE_SID)).sort(byCodeUnit))
      .toStrictEqual(['dynamodb:BatchWriteItem', 'dynamodb:DeleteItem', 'dynamodb:UpdateItem']);
  });

  // The data-path and operator APIs that resolve X-Workspace-Id (7.04.00) put a platform admin's entry row through
  // the stack's one workspace-resolution policy, which carries the voc-workspaces Denies (below); their own policies
  // write nothing there, so they carry no voc-workspaces one-partition Deny of their own.
  it.each(['VocApiStack/MetricsLambdaRole', 'VocApiStack/FeedbackEditLambdaRole', 'VocApiStack/IntegrationsLambdaRole',
    'VocApiStack/ScrapersLambdaRole', 'VocApiStack/ManualImportLambdaRole', 'VocApiStack/S3ImportLambdaRole',
    'VocApiStack/DataExplorerLambdaRole'])(
    '%s carries no voc-workspaces audit Deny of its own (the workspace-resolution policy does)',
    (role) => {
      const other = denied(byRole.get(role) ?? [], AUDIT_DENY_OTHER_PARTITION_SID);
      expect(other === NO_STATEMENT || !tablesOf(other).includes('WorkspacesTable')).toBe(true);
    },
  );

  it('the workspace-resolution policy may put only AUDIT#WS#* rows in voc-workspaces and change or remove none', () => {
    const statements = byRole.get('VocApiStack/WorkspaceResolutionPolicy') ?? [];
    const other = denied(statements, AUDIT_DENY_OTHER_PARTITION_SID);
    expect(tablesOf(other)).toStrictEqual(['WorkspacesTable']);
    expect(other.Condition).toStrictEqual({ ...AUDIT_CONDITION,
      'ForAnyValue:StringNotLike': { 'dynamodb:LeadingKeys': ['AUDIT#WS#*'] } });
    const change = denied(statements, AUDIT_DENY_CHANGE_SID);
    expect(tablesOf(change)).toContain('WorkspacesTable');
    expect(actionsOf(change).sort(byCodeUnit))
      .toStrictEqual(['dynamodb:BatchWriteItem', 'dynamodb:DeleteItem', 'dynamodb:UpdateItem']);
  });

  it('the users API may not change or remove a platform-admin or a workspace audit row', () => {
    const deny = denied(byRole.get('VocApiStack/UsersLambdaRole') ?? [], AUDIT_DENY_CHANGE_SID);
    expect({ effect: deny.Effect, actions: actionsOf(deny).sort(byCodeUnit), tables: tablesOf(deny) }).toStrictEqual({
      effect: 'Deny', actions: ['dynamodb:BatchWriteItem', 'dynamodb:DeleteItem', 'dynamodb:UpdateItem'],
      tables: ['AggregatesTable', 'WorkspacesTable'],
    });
  });

  it('the users API may put only AUDIT#WS#* rows in voc-workspaces (a pattern: StringNotLike)', () => {
    const deny = denied(byRole.get('VocApiStack/UsersLambdaRole') ?? [], `${AUDIT_DENY_OTHER_PARTITION_SID}2`);
    expect(deny.Effect).toBe('Deny');
    expect(actionsOf(deny).sort(byCodeUnit)).toStrictEqual(['dynamodb:BatchWriteItem', 'dynamodb:PutItem']);
    expect(tablesOf(deny)).toStrictEqual(['WorkspacesTable']);
    expect(deny.Condition).toStrictEqual({ ...AUDIT_CONDITION,
      'ForAnyValue:StringNotLike': { 'dynamodb:LeadingKeys': ['AUDIT#WS#*'] } });
  });

  // (8.00.00) Its role puts a workspace erasure job's review lists in AUDIT#WS#<one id> (lambda/jobs/retention/
  // review_lists.py); its reads policy (the members' de-identification) and its migration policy update voc-workspaces,
  // each the role's alone and judged with it (8.00.00).
  const RETENTION_WORKSPACES_HOLDERS = ['VocProcessingStack/RetentionWorkerRetentionRole'];
  it.each(RETENTION_WORKSPACES_HOLDERS)(
    '%s may change or remove no audit row in voc-workspaces but by the id replacement\'s update (8.00.00, G104)', (holder) => {
      const statements = byRole.get(holder) ?? [];
      // voc-workspaces in its change-but-id Deny: every change but the id replacement's update
      const change = denied(statements, AUDIT_DENY_CHANGE_BUT_ID_SID);
      expect(tablesOf(change)).toContain('WorkspacesTable');
      expect(actionsOf(change).sort(byCodeUnit))
        .toStrictEqual(['dynamodb:BatchWriteItem', 'dynamodb:DeleteItem']);
      // (8.00.00: one pair per replaced partition, numbered; voc-workspaces' its own, `AUDIT#WS#<one id>` alone)
      const outside = idDeniesOf(statements, AUDIT_DENY_UPDATE_OUTSIDE_ID_SID)
        .find((deny) => tablesOf(deny).includes('WorkspacesTable')) ?? NO_STATEMENT;
      expect(tablesOf(outside)).toStrictEqual(['WorkspacesTable']);
      expect(outside.Condition).toStrictEqual({ ...AUDIT_CONDITION, 'ForAnyValue:StringNotLike': {
        'dynamodb:LeadingKeys': [`AUDIT#WS#ws_${'?'.repeat(26)}`] } });
    });

  it.each(RETENTION_WORKSPACES_HOLDERS)(
    '%s may put no audit row in voc-workspaces but a workspace\'s own', (holder) => {
      const statements = byRole.get(holder) ?? [];
      expect(tablesOf(denied(statements, AUDIT_DENY_CHANGE_SID))).not.toContain('WorkspacesTable');
      expect(tablesOf(denied(statements, AUDIT_DENY_WRITE_SID))).not.toContain('WorkspacesTable');
      expect(partitionLimits(holder)).toContainEqual({ tables: ['WorkspacesTable'], condition: { ...AUDIT_CONDITION,
        'ForAnyValue:StringNotLike': { 'dynamodb:LeadingKeys': [`AUDIT#WS#ws_${'?'.repeat(26)}`] } } });
    });

  it('voc-retention\'s role writes voc-workspaces (the review lists\' put) since 8.00.00', () => {
    expect(writtenBy(byRole.get('VocProcessingStack/RetentionWorkerRetentionRole') ?? [])).toContain('WorkspacesTable');
  });

  it('the workspaces API may not change or remove an entry audit row in voc-workspaces', () => {
    const statements = byRole.get('VocApiStack/WorkspacesLambdaRole') ?? [];
    const deny = denied(statements, AUDIT_DENY_CHANGE_SID);
    expect({ effect: deny.Effect, actions: actionsOf(deny).sort(byCodeUnit), tables: tablesOf(deny) }).toStrictEqual({
      effect: 'Deny', actions: ['dynamodb:BatchWriteItem', 'dynamodb:DeleteItem', 'dynamodb:UpdateItem'],
      tables: ['WorkspacesTable'],
    });
    expect(deny.Condition).toStrictEqual(AUDIT_CONDITION);
    // Its export routes write their job and lock rows in voc-aggregates, where it writes no audit row: it may
    // forge, change or remove none there (lib/stacks/api-workspace-export.ts).
    expect(tablesOf(denied(statements, AUDIT_DENY_WRITE_SID))).toStrictEqual(['AggregatesTable']);
  });

  it('the export job may not put, change or remove an audit row in voc-aggregates, and writes no other guarded table', () => {
    const statements = byRole.get('VocProcessingStack/WorkspaceExportWorkerExportRole') ?? [];
    expect(writtenBy(statements)).toStrictEqual(['AggregatesTable']);
    expect(tablesOf(denied(statements, AUDIT_DENY_WRITE_SID))).toStrictEqual(['AggregatesTable']);
    expect(denied(statements, AUDIT_DENY_CHANGE_SID)).toBe(NO_STATEMENT);
  });

  it('leaves a read-only role alone', () => {
    // A role that writes none of the audit tables holds no audit Deny at all.
    const readOnly = [...byRole].filter(([, statements]) => writtenBy(statements).length === 0);
    expect(readOnly.length).toBeGreaterThan(0);
    expect(readOnly.filter(([, statements]) => denied(statements, AUDIT_DENY_CHANGE_SID) !== NO_STATEMENT
      || denied(statements, AUDIT_DENY_WRITE_SID) !== NO_STATEMENT).map(([role]) => role)).toStrictEqual([]);
  });
}, SYNTH_TIMEOUT_MS);

describe('applyAuditRowGuard (one stack)', () => {
  const pkTable = { partitionKey: { name: 'pk', type: dynamodb.AttributeType.STRING } };
  /** A new app with one stack `S` and its guarded table `T`. */
  function guardedTableStack(): { app: cdk.App; stack: cdk.Stack; table: dynamodb.Table } {
    const app = new cdk.App();
    const stack = new cdk.Stack(app, 'S');
    return { app, stack, table: new dynamodb.Table(stack, 'T', pkTable) };
  }

  function guarded(grant: (table: dynamodb.Table, role: iam.Role) => void, writerSuffixes: string[] = [],
    partitionKey?: string | string[]): Template {
    const { app, stack, table } = guardedTableStack();
    const other = new dynamodb.Table(stack, 'O', pkTable);
    const role = new iam.Role(stack, 'R', { assumedBy: new iam.ServicePrincipal('lambda.amazonaws.com') });
    grant(table, role);
    other.grantReadWriteData(role);
    const writer: NamedAuditWriter = { table, rolePathSuffixes: writerSuffixes, partitionKey };
    applyAuditRowGuard(app, { tables: [table], writers: [writer] });
    return Template.fromStack(stack);
  }
  const sids = (template: Template): string[] => Object.values(template.findResources('AWS::IAM::Policy'))
    .flatMap((policy) => IamPolicySchema.parse(policy).Properties.PolicyDocument.Statement)
    .flatMap((statement) => statement.Sid ?? []).sort(byCodeUnit);

  it('a putter that deletes nothing is denied puts, changes and removals (one statement per table)', () => {
    expect(sids(guarded((table, role) => table.grant(role, 'dynamodb:PutItem'))))
      .toStrictEqual([AUDIT_DENY_WRITE_SID]);
  });

  it('a delete grant does not make a role the audit writer (only the named writers are)', () => {
    expect(sids(guarded((table, role) => table.grantReadWriteData(role)))).toStrictEqual([AUDIT_DENY_WRITE_SID]);
  });

  it('a named writer keeps its puts, also with a delete grant', () => {
    expect(sids(guarded((table, role) => table.grant(role, 'dynamodb:PutItem'), ['/R']))).toStrictEqual([AUDIT_DENY_CHANGE_SID]);
    expect(sids(guarded((table, role) => table.grantReadWriteData(role), ['/R']))).toStrictEqual([AUDIT_DENY_CHANGE_SID]);
  });

  it('a writer of one audit partition is denied puts on every other one', () => {
    expect(sids(guarded((table, role) => table.grant(role, 'dynamodb:PutItem'), ['/R'], 'AUDIT#delete')))
      .toStrictEqual([AUDIT_DENY_CHANGE_SID, AUDIT_DENY_OTHER_PARTITION_SID]);
  });

  // A pattern is matched with StringNotLike; a few exact partitions (7.72.00) are all listed, with StringNotEquals.
  it.each([
    ['one audit partition pattern', 'AUDIT#WS#*', 'ForAnyValue:StringNotLike', ['AUDIT#WS#*']],
    ['a few exact audit partitions', ['AUDIT#a', 'AUDIT#b'], 'ForAnyValue:StringNotEquals', ['AUDIT#a', 'AUDIT#b']],
    // 7.122.00: a `?` is a pattern too (a workspace id's), so an exact key beside it is compared as a pattern.
    ['an exact partition and a ? pattern', ['AUDIT#a', 'WS#ws_??#AUDIT#a'], 'ForAnyValue:StringNotLike',
      ['AUDIT#a', 'WS#ws_??#AUDIT#a']],
  ])('a writer of %s is denied puts outside it', (_what, partitionKey, operator, keys) => {
    const template = guarded((table, role) => table.grant(role, 'dynamodb:PutItem'), ['/R'], partitionKey);
    const deny = Object.values(template.findResources('AWS::IAM::Policy'))
      .flatMap((policy) => IamPolicySchema.parse(policy).Properties.PolicyDocument.Statement)
      .find((statement) => statement.Sid === AUDIT_DENY_OTHER_PARTITION_SID);
    expect(deny?.Condition).toStrictEqual({ ...AUDIT_CONDITION, [operator]: { 'dynamodb:LeadingKeys': keys } });
  });

  it('a reader of the guarded table gets nothing (the unguarded table it writes does not count)', () => {
    expect(sids(guarded((table, role) => table.grantReadData(role)))).toStrictEqual([]);
  });

  /** The Sids a customer-managed policy that puts in the guarded table ends with, named a writer by `suffixes`. */
  function managedSids(suffixes: string[], partitionKey?: string): string[] {
    const { app, stack, table } = guardedTableStack();
    const policy = new iam.ManagedPolicy(stack, 'M', { statements: [
      new iam.PolicyStatement({ actions: ['dynamodb:PutItem'], resources: [table.tableArn] })] });
    new iam.Role(stack, 'R', { assumedBy: new iam.ServicePrincipal('lambda.amazonaws.com'), managedPolicies: [policy] });
    applyAuditRowGuard(app, { tables: [table], writers: [{ table, rolePathSuffixes: suffixes, partitionKey }] });
    return Object.values(Template.fromStack(stack).findResources('AWS::IAM::ManagedPolicy'))
      .flatMap((resource) => IamPolicySchema.parse(resource).Properties.PolicyDocument.Statement)
      .flatMap((statement) => statement.Sid ?? []).sort(byCodeUnit);
  }

  it('a customer-managed policy that puts is guarded in itself, like a role', () => {
    expect(managedSids([])).toStrictEqual([AUDIT_DENY_WRITE_SID]);
    expect(managedSids(['/M'], 'AUDIT#WS#*')).toStrictEqual([AUDIT_DENY_CHANGE_SID, AUDIT_DENY_OTHER_PARTITION_SID]);
  });

  // (8.00.00, G104) An id replacer (the retention worker's holders): its update of the one partition's named attributes
  // is the only change of an audit row its Denies let through.
  it('an id replacer is denied every change but an update of the replaced partition\'s named attributes', () => {
    const { app, stack, table } = guardedTableStack();
    const role = new iam.Role(stack, 'R', { assumedBy: new iam.ServicePrincipal('lambda.amazonaws.com') });
    table.grantReadWriteData(role);
    applyAuditRowGuard(app, { tables: [table], writers: [],
      idReplacers: [{ table, holderPathPart: '/R', partitionKey: 'AUDIT#delete' }] });
    const statements = Object.values(Template.fromStack(stack).findResources('AWS::IAM::Policy'))
      .flatMap((policy) => IamPolicySchema.parse(policy).Properties.PolicyDocument.Statement);
    expect(statements.flatMap((statement) => statement.Sid ?? []).sort(byCodeUnit)).toStrictEqual([
      AUDIT_DENY_ID_OTHER_ATTRIBUTES_SID, `${AUDIT_DENY_CHANGE_BUT_ID_SID}2`, AUDIT_DENY_UPDATE_OUTSIDE_ID_SID]);
    expect(actionsOf(denied(statements, `${AUDIT_DENY_CHANGE_BUT_ID_SID}2`)).sort(byCodeUnit)).toStrictEqual(
      ['dynamodb:BatchWriteItem', 'dynamodb:DeleteItem', 'dynamodb:PutItem']);
    expect(denied(statements, AUDIT_DENY_UPDATE_OUTSIDE_ID_SID).Condition).toStrictEqual({ ...AUDIT_CONDITION,
      'ForAnyValue:StringNotLike': { 'dynamodb:LeadingKeys': ['AUDIT#delete'] } });
    expect(denied(statements, AUDIT_DENY_ID_OTHER_ATTRIBUTES_SID).Condition).toStrictEqual({
      'ForAnyValue:StringLike': { 'dynamodb:LeadingKeys': ['AUDIT#delete'] },
      'ForAnyValue:StringNotEquals': { 'dynamodb:Attributes': [...AUDIT_ID_REPLACEMENT_ATTRIBUTES] } });
  });

  it('a holder outside the replacer\'s path keeps the whole Deny', () => {
    const { app, stack, table } = guardedTableStack();
    const role = new iam.Role(stack, 'Other', { assumedBy: new iam.ServicePrincipal('lambda.amazonaws.com') });
    table.grantReadWriteData(role);
    applyAuditRowGuard(app, { tables: [table], writers: [],
      idReplacers: [{ table, holderPathPart: '/R/', partitionKey: 'AUDIT#delete' }] });
    expect(sids(Template.fromStack(stack))).toStrictEqual([AUDIT_DENY_WRITE_SID]);
  });
}, SYNTH_TIMEOUT_MS);

// 7.84.00 (projects 3g3-b): with the engineering agents, voc-engineering holds the agents' memory erasure's tombstone
// and delete record (lambda/engineering/agent_memory/erasure.py), so it is guarded too: voc-retention, their one writer,
// puts only those two partitions; every other role or policy that writes voc-engineering may not put, change or remove
// an audit row there.
describe('audit rows in voc-engineering, with the engineering agents (the default synth)', () => {
  const engineering = statementsByRole(synthApp({}));
  const onEngineering = (statement: Statement): boolean =>
    /EngineeringTable[0-9A-F]{8}/.test(JSON.stringify(statement.Resource));
  const writesEngineering = (statements: Statement[]): boolean => statements.some((s) =>
    (s.Effect ?? 'Allow') === 'Allow' && actionsOf(s).some((a) => WRITES.test(a)) && onEngineering(s));
  const holders = [...engineering].filter(([, statements]) => writesEngineering(statements));
  const RETENTION = 'VocProcessingStack/RetentionWorkerRetentionRole';

  it('finds voc-retention and the engineering roles among its writers', () => {
    expect(holders.map(([role]) => role)).toContain(RETENTION);
    expect(holders.length).toBeGreaterThan(5);
  }, SYNTH_TIMEOUT_MS);

  it.each(holders)('%s may not change or remove an audit row in voc-engineering', (_role, statements) => {
    const deny = statements.find((s) => s.Effect === 'Deny' && [AUDIT_DENY_CHANGE_SID, AUDIT_DENY_WRITE_SID]
      .includes(s.Sid ?? '') && onEngineering(s)) ?? NO_STATEMENT;
    expect(deny.Condition).toStrictEqual(ENGINEERING_AUDIT_CONDITION);
    expect(['dynamodb:BatchWriteItem', 'dynamodb:DeleteItem', 'dynamodb:UpdateItem']
      .filter((action) => !actionsOf(deny).includes(action))).toStrictEqual([]);
  });

  it('only voc-retention (its role, with its engineering policy) may put an audit row there, only the erasure\'s two, '
    + 'the settings API only a lift, the broker only a host write\'s, the Agents API\'s engineering writes policy '
    + 'only a skill\'s or card\'s history and the proposal writer only a skill\'s (8.00.00)', () => {
    // Its engineering policy (which since 8.00.00, G70, holds the knowledge packs' updates too) updates voc-engineering:
    // named a writer of the role's two partitions, never a Deny of the role's own puts (a Deny in any policy of the role
    // would cancel them). The role's alone, it is judged with the role (its Denies are the role's).
    const SETTINGS = 'VocApiStack/SettingsLambdaRole';
    const BROKER = 'VocProcessingStack/EngineeringBrokerRole';
    const AGENTS_WRITES = 'VocCoreStack/AgentsApiEngineeringWritesPolicy';
    const PROPOSALS = 'VocProcessingStack/EngineeringRuntimeEngineeringProposalsRole';
    const mayPut = holders.filter(([, statements]) => !statements.some((s) => s.Sid === AUDIT_DENY_WRITE_SID
      && onEngineering(s))).map(([role]) => role).sort(byCodeUnit);
    // (stream A5) and the runs' history rows' writers, each held to those partitions (below)
    expect(mayPut).toStrictEqual([AGENTS_WRITES, BROKER, PROPOSALS, RETENTION, SETTINGS, ...RUN_HISTORY_WRITERS]
      .sort(byCodeUnit));
    const own = (holder: string) => (engineering.get(holder) ?? [])
      .find((s) => (s.Sid ?? '').startsWith(AUDIT_DENY_OTHER_PARTITION_SID) && onEngineering(s));
    for (const holder of [RETENTION]) {
      expect(own(holder)?.Condition, holder).toStrictEqual({ ...ENGINEERING_AUDIT_CONDITION, 'ForAnyValue:StringNotEquals': {
        'dynamodb:LeadingKeys': ['AUDIT#tombstone#agent_memory_person', 'AUDIT#delete'] } });
    }
    expect(own(SETTINGS)?.Condition).toStrictEqual({ ...ENGINEERING_AUDIT_CONDITION, 'ForAnyValue:StringNotEquals': {
      'dynamodb:LeadingKeys': ['AUDIT#tombstone_lift#agent_memory_person'] } });
    // (8.00.00, the owner's decision #9) the broker: its host writes' audit partitions alone, under each scope
    expect(own(BROKER)?.Condition).toStrictEqual({ ...ENGINEERING_AUDIT_CONDITION, 'ForAnyValue:StringNotLike': {
      'dynamodb:LeadingKeys': ['WS#default#AUDIT#hostwrite#*', `WS#ws_${'?'.repeat(26)}#AUDIT#hostwrite#*`] } });
    // (stream A4) the proposal writer: the platform's benchmark record's history row, the skills' partitions alone
    expect(own(PROPOSALS)?.Condition).toStrictEqual({ ...ENGINEERING_AUDIT_CONDITION, 'ForAnyValue:StringNotLike': {
      'dynamodb:LeadingKeys': ENGINEERING_HISTORY_PUTS.filter((key) => key.includes('#skill#')) } });
  });

  it('holds the Agents API\'s engineering writes policy to the skills\' and cards\' history partitions, and its role\'s '
    + 'inline policy writes no voc-engineering row (8.00.00, stream A3)', () => {
    const own = (engineering.get('VocCoreStack/AgentsApiEngineeringWritesPolicy') ?? [])
      .find((s) => (s.Sid ?? '').startsWith(AUDIT_DENY_OTHER_PARTITION_SID) && onEngineering(s));
    expect(own?.Condition).toStrictEqual({ ...ENGINEERING_AUDIT_CONDITION, 'ForAnyValue:StringNotLike': {
      'dynamodb:LeadingKeys': ENGINEERING_HISTORY_PUTS } });
    // (so no Deny there cancels that policy's puts)
    expect(writesEngineering(engineering.get('VocApiStack/AgentsLambdaRole') ?? [])).toBe(false);
  });

  it.each(RUN_HISTORY_WRITERS)('holds %s to the runs\' history partitions (8.00.00, stream A5)', (holder) => {
    const own = (engineering.get(holder) ?? [])
      .find((s) => (s.Sid ?? '').startsWith(AUDIT_DENY_OTHER_PARTITION_SID) && onEngineering(s));
    expect(own?.Condition).toStrictEqual({ ...ENGINEERING_AUDIT_CONDITION, 'ForAnyValue:StringNotLike': {
      'dynamodb:LeadingKeys': ['WS#default#AUDIT#engineering#run#*', `WS#ws_${'?'.repeat(26)}#AUDIT#engineering#run#*`] } });
  });
}, SYNTH_TIMEOUT_MS);
