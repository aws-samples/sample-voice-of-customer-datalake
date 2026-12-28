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
import * as iam from 'aws-cdk-lib/aws-iam';

import { keyScopedWriteStatement } from '../utils/table-write-grants';

/** What the walk reads of a scope's connections in voc-agents (`CONNECTIONS#<scope>` / `CONNECTION#<id>`): their keys
 *  alone (engineering_knowledge.py `_LIST_READ`). */
const KNOWLEDGE_CONNECTION_ATTRIBUTES = ['pk', 'sk'];
/** What it reads and writes in a connection's partition of voc-engineering (`WS#<scope>#REPO#<connection>`): the key,
 *  the attributes that name a person (engineering_knowledge.py `REPO_FIELDS`) and a rejection's typed reason, which
 *  loses the erased address (`TEXT_FIELDS`). */
const KNOWLEDGE_PERSON_ATTRIBUTES = ['pk', 'sk', 'author', 'approved_by', 'rejected_by', 'decided_by', 'accepted_by',
  'by', 'rejected_reason', 'reason'];

/** The partitions the walk reaches under every erasure scope (lib/utils/migration-default.ts
 *  `engineeringErasurePartitionsOf`: `default`, then any one workspace id). */
interface KnowledgePartitions { connections: string[]; repos: string[] }

/**
 * The walk's three statements, added to `policy` (the module docstring): a Query of the scopes' connection partitions in voc-agents
 * for their keys only, a Query of the connections' partitions in voc-engineering for the keys and the person
 * attributes only (`SPECIFIC_ATTRIBUTES` both), and an UpdateItem there touching those attributes only, asking for
 * nothing back. IAM cannot pin the sort key or the value (TENETS.md tenet 6's gap): the update may set those attributes
 * on any row of a connection's partition; the code sets only a value that was the person's sub, to the marker.
 */
export function grantKnowledgePacks(policy: iam.ManagedPolicy, engineeringTable: dynamodb.ITable,
  agentsTable: dynamodb.ITable, partitions: KnowledgePartitions): void {
  const query = (sid: string, table: dynamodb.ITable, leading: string[], attributes: string[]) =>
    new iam.PolicyStatement({
      sid,
      actions: ['dynamodb:Query'],
      resources: [table.tableArn],
      conditions: {
        'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': leading },
        'ForAllValues:StringEquals': { 'dynamodb:Attributes': attributes },
        StringEquals: { 'dynamodb:Select': 'SPECIFIC_ATTRIBUTES' },
      },
    });
  policy.addStatements(
    query('QueryKnowledgeConnections', agentsTable, partitions.connections, KNOWLEDGE_CONNECTION_ATTRIBUTES),
    query('QueryKnowledgePackPeople', engineeringTable, partitions.repos, KNOWLEDGE_PERSON_ATTRIBUTES),
    keyScopedWriteStatement(engineeringTable, ['UpdateItem'], partitions.repos, KNOWLEDGE_PERSON_ATTRIBUTES,
      { noReturnValues: true }),
  );
}
