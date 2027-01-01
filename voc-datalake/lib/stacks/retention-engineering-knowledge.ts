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
 * Each list held to the Python's by lambda/jobs/retention/test/test_engineering_knowledge_erasure.py.
 */
import type * as dynamodb from 'aws-cdk-lib/aws-dynamodb';
import type * as iam from 'aws-cdk-lib/aws-iam';

import { keyScopedWriteStatement, projectedQuery } from '../utils/table-write-grants';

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
/** What it reads and writes in the setup guide's partition of voc-agents: its row's `updated_by`, a history row of
 *  before 8.00.00's `by` (`SETUP_FIELDS`). */
const SETUP_GUIDE_ATTRIBUTES = ['pk', 'sk', 'by', 'updated_by'];

/** The partitions the walk reaches under every erasure scope (lib/utils/migration-default.ts
 *  `engineeringErasurePartitionsOf`: `default`, then any one workspace id). */
interface KnowledgePartitions { connections: string[]; repos: string[]; skills: string[]; setupGuide: string[] }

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
 * (8.00.00, stream R3D; TENETS.md D1, D5) The notes walk's setup guide statements (lambda/jobs/retention/
 * engineering_notes.py), added to `policy` (the erasure walks' policy: voc-agents alone, so the audit-row guard's Denies
 * for it name no engineering scope): a Query and an UpdateItem of the scopes' setup guide partitions in voc-agents for
 * `SETUP_GUIDE_ATTRIBUTES` only (`SPECIFIC_ATTRIBUTES`, nothing asked back). Those partitions are none of the hard cap's
 * Deny (engineering-runtime-grants.ts `denyHardCapWrites`: exactly `SETTINGS#engineering` and a workspace's), which
 * keeps the connections' notes and the hard cap's history out of every erasure's reach until the owner decides. IAM
 * cannot pin the sort key or the value: the code sets only a name it read that is the person's, to the marker.
 */
export function grantSetupGuideNames(policy: iam.ManagedPolicy, agentsTable: dynamodb.ITable,
  partitions: Pick<KnowledgePartitions, 'setupGuide'>): void {
  policy.addStatements(
    projectedQuery('QuerySetupGuideNames', agentsTable.tableArn, partitions.setupGuide, SETUP_GUIDE_ATTRIBUTES),
    keyScopedWriteStatement(agentsTable, ['UpdateItem'], partitions.setupGuide, SETUP_GUIDE_ATTRIBUTES,
      { noReturnValues: true }),
  );
}
