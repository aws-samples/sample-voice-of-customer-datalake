/**
 * voc-retention's grants for an erasure by email's walk of the engineering agents' knowledge packs (8.00.00, G70;
 * TENETS.md D5; lambda/jobs/retention/engineering_knowledge.py), with the engineering agents only. A knowledge pack's
 * version row keeps its author, approver and rejecter (`author`, `approved_by`, `rejected_by`), its log rows who
 * approved or rejected it (`by`), and the tenets' and the agent docs' rows beside them in the connection's partition who
 * decided, accepted or approved them (`decided_by`, `accepted_by`, `approved_by`, `by`), each as the person's Cognito
 * sub: each that is one of the erased person's subs becomes the erased marker in place; a rejection's typed reason
 * (`rejected_reason`, a log row's `reason`) loses the erased address. No new version is published and
 * no object in voc-eng-workspace is written (the pack's JSON keeps the sub of a person's edited claim: docs/
 * source-policies.md).
 *
 * In the role's engineering policy (`RetentionEngineeringPolicy`, attached to the retention role alone; 8.00.00: a
 * policy of its own until the guards' Denies left the engineering policy for the role's Denies policy, which gave it
 * room, so the role keeps to IAM's ten managed policies with the Silver pass's own). It updates voc-engineering, so the
 * audit-row guard names the engineering policy a writer of the role's two audit partitions
 * (lib/utils/audit-row-guard.ts): no Deny cancels the role's own puts.
 * (8.00.00, stream R3D) The notes walk's statements on the administrators' rows of voc-agents (`grantAdministratorRows`)
 * go in the Silver pass's policy instead (retention-silver-pii.ts), the only one of the role's policies with room.
 * Each list held to the Python's by lambda/jobs/retention/test/test_engineering_knowledge_erasure.py and
 * test_engineering_notes_erasure.py.
 */
import type * as dynamodb from 'aws-cdk-lib/aws-dynamodb';
import type * as iam from 'aws-cdk-lib/aws-iam';

import { keyScopedWriteStatement, projectedQuery } from '../utils/table-write-grants';
import { AGENT_ROLES } from './engineering-runtime';
import { hardCapDenyStatementsButNames } from './engineering-runtime-grants';

/** What the walk reads of a scope's connections in voc-agents (`CONNECTIONS#<scope>` / `CONNECTION#<id>`): their keys
 *  alone (engineering_knowledge.py `_LIST_READ`). */
const KNOWLEDGE_CONNECTION_ATTRIBUTES = ['pk', 'sk'];
/** What it reads and writes in a connection's partition of voc-engineering (`WS#<scope>#REPO#<connection>`): the key,
 *  the attributes that name a person (engineering_knowledge.py `REPO_FIELDS`) and a rejection's typed reason, which
 *  loses the erased address (`TEXT_FIELDS`). */
const KNOWLEDGE_PERSON_ATTRIBUTES = ['pk', 'sk', 'author', 'approved_by', 'rejected_by', 'decided_by', 'accepted_by',
  'by', 'rejected_reason', 'reason'];
/** (8.00.00, stream R3D) What the notes walk reads and writes in a scope's skill partitions of voc-engineering
 *  (`WS#<scope>#SKILL#<connection>#<role>`): a decision's note row's `note`, and a log row of before 8.00.00's
 *  `comment` and `by` (engineering_notes.py `SKILL_FIELDS`). */
const SKILL_NOTE_ATTRIBUTES = ['pk', 'sk', 'note', 'comment', 'by'];
/**
 * What it reads and writes of the administrators' rows in voc-agents (engineering_notes.py `ADMIN_FIELDS`, with the
 * key): each scope's setup guide, engineering settings (the hard cap, the roles' models, the Fable switch, the Kiro
 * key) and repository connections (each connection, its `LOG#` rows of before 8.00.00, the note rows of a change's
 * typed reason, its GitHub Apps and its CI attestations' versions). Who made a change, by name or sub (`by`, `by_name`,
 * `created_by`, `updated_by`, `removed_by`, `stored_by`, a fork's `owner_name`, a fine-grained token's
 * `token_owner_name`, and each role's model's `by:<role>`), and what they typed (`reason`, `note`). None of them decides
 * anything (engineering-runtime-grants.ts `hardCapDenyStatementsButNames`, the Deny's exception for them).
 */
export const ADMIN_ROW_ATTRIBUTES = ['pk', 'sk', 'by', 'by_name', 'created_by', 'updated_by',
  'removed_by', 'stored_by', 'owner_name', 'token_owner_name', 'reason', 'note',
  ...AGENT_ROLES.map((role) => `by:${role}`)];

/** The partitions the walk reaches under every erasure scope (lib/utils/migration-default.ts
 *  `engineeringErasurePartitionsOf`: `default`, then any one workspace id). */
interface KnowledgePartitions { connections: string[]; repos: string[]; skills: string[]; adminRows: string[] }

/**
 * The walk's three statements, added to `policy` (the module docstring): a Query of the scopes' connection partitions in voc-agents
 * for their keys only, a Query of the connections' partitions in voc-engineering for the keys and the person
 * attributes only (`SPECIFIC_ATTRIBUTES` both), and an UpdateItem there touching those attributes only, asking for
 * nothing back. IAM cannot pin the sort key or the value (TENETS.md tenet 6's gap): the update may set those attributes
 * on any row of a connection's partition; the code sets only a value that was the person's sub, to the marker.
 * (8.00.00, stream R3D) The same two statements of voc-engineering hold the notes walk's skill partitions and
 * `SKILL_NOTE_ATTRIBUTES` (lambda/jobs/retention/engineering_notes.py): one statement each, not two more, for the
 * engineering policy's size quota; so either walk's update may name the other's attributes, on either's partitions.
 */
export function grantKnowledgePacks(policy: iam.ManagedPolicy, engineeringTable: dynamodb.ITable,
  agentsTable: dynamodb.ITable, partitions: KnowledgePartitions): void {
  const repos = [...partitions.repos, ...partitions.skills];
  const attributes = [...new Set([...KNOWLEDGE_PERSON_ATTRIBUTES, ...SKILL_NOTE_ATTRIBUTES])];
  policy.addStatements(
    projectedQuery('QueryKnowledgeConnections', agentsTable.tableArn, partitions.connections,
      KNOWLEDGE_CONNECTION_ATTRIBUTES),
    projectedQuery('QueryKnowledgePackPeople', engineeringTable.tableArn, repos, attributes),
    keyScopedWriteStatement(engineeringTable, ['UpdateItem'], repos, attributes, { noReturnValues: true }),
  );
}

/**
 * (8.00.00, stream R3D; TENETS.md D1, D5) The notes walk's statements on the administrators' rows in voc-agents
 * (lambda/jobs/retention/engineering_notes.py), added to `policy`: a Query and an UpdateItem of the scopes'
 * `adminRows` partitions for `ADMIN_ROW_ATTRIBUTES` only (`SPECIFIC_ATTRIBUTES`, nothing asked back), and the role's
 * copy of the hard cap's Deny with its one exception, those attributes' update (engineering-runtime-grants.ts
 * `hardCapDenyStatementsButNames`; the role holds no other copy of it). IAM cannot pin the sort key or the value: the
 * code sets only a name it read that is the person's, to the marker, and an address out of a text it read. An update
 * of a key with no row would create one with those attributes alone: a settings row reads as none (the hard cap off,
 * no model, no Fable, no key), a connection row as one with no repository and no credential, which no run can use
 * (the broker reads its parameter, which only the Agents API writes). The code never sends one: each update is
 * conditioned on the value it read.
 */
export function grantAdministratorRows(policy: iam.ManagedPolicy, agentsTable: dynamodb.ITable,
  partitions: Pick<KnowledgePartitions, 'adminRows'> | undefined): void {
  // (the Deny in every build: the role writes voc-agents elsewhere in each; the reads and updates with the engineering
  // agents only, `partitions`, where the rows exist)
  policy.addStatements(...hardCapDenyStatementsButNames(agentsTable, ADMIN_ROW_ATTRIBUTES));
  if (partitions === undefined) return;
  policy.addStatements(
    projectedQuery('QueryAdministratorRows', agentsTable.tableArn, partitions.adminRows, [...ADMIN_ROW_ATTRIBUTES]),
    keyScopedWriteStatement(agentsTable, ['UpdateItem'], partitions.adminRows, ADMIN_ROW_ATTRIBUTES,
      { noReturnValues: true }),
  );
}
