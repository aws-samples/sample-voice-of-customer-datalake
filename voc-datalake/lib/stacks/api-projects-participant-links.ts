/**
 * The projects API's reach into voc-participants (7.558.00, TENETS.md D5): a project's delete removes its links to
 * lists and people (lambda/shared/participants_lists.py `delete_project_links`, called by lambda/api/projects.py
 * `delete_project`). Nothing else of the table: no list, person, address, ask or token is read, and no row but a link
 * is deleted.
 *
 * Three statements on the table only (never its index), each held to its partitions, the deployment's and one
 * workspace id's (`WS#{one id}#…`):
 * - Query of a project's partition (`PROJECT#*`), its keys alone: `dynamodb:Attributes` `pk`, `sk` and
 *   `dynamodb:Select` `SPECIFIC_ATTRIBUTES` (a Query naming no attribute would otherwise read whole rows);
 * - DeleteItem there, naming the key alone and asking for nothing back;
 * - UpdateItem of a list's or a person's row (`LIST#*`, `PERSON#*`) naming `project_ids` alone, nothing returned
 *   (IAM cannot tell the delete's `DELETE project_ids` from an `ADD`, nor a list's `META` from a membership's row, nor
 *   require the row to exist: an UpdateItem may put a row of its keys and `project_ids` at any sort key, a
 *   workspace's in a partition its index may not list. Only the code, which names the `META` key under
 *   `attribute_exists(pk)` and removes the one project, holds it there; TENETS.md's IAM gap row says so).
 *
 * The role is the projects API's and its assist twin's (api-assist-workers.ts: one role), so both hold it.
 *
 * The Query and the UpdateItem in a customer-managed policy of the projects role's own
 * (`ProjectsParticipantLinksPolicy`, attached by the role), not its inline policy, which all three would take past
 * its 70% check (api-stack-mcp.test.ts: 7,697 characters); the DeleteItem in the inline policy, as voc-retention
 * keeps its (no table delete lives in a managed policy: customer-data-deletes.test.ts). The policy's one
 * resource was the one the beacons' fold gave back (option (b) of 2026-12-10); since 8.00.00 it is VocCoreStack's
 * (the table's stack), so it costs VocApiStack none (api-engagement-budget.test.ts). The key comes from the role's `kmsKey.grantEncryptDecrypt`: voc-participants is
 * encrypted with the core stack's one key.
 */
import * as cdk from 'aws-cdk-lib';
import type * as dynamodb from 'aws-cdk-lib/aws-dynamodb';
import * as iam from 'aws-cdk-lib/aws-iam';
import { keyScopedWriteStatement } from '../utils/table-write-grants';
import { WORKSPACE_ID_PATTERN } from './core-buckets';

/** The parts each statement may name, the deployment's and inside one workspace id. */
const inScopes = (parts: readonly string[]): string[] =>
  [...parts, ...parts.map((part) => `WS#${WORKSPACE_ID_PATTERN}#${part}`)];

/** A project's links' partition (shared/participants_keys.py `project_link_key`). */
const PROJECT_LINK_PARTITIONS = inScopes(['PROJECT#*']);
/** The lists and people a link names, whose `project_ids` the delete removes the project from. */
const LINKED_ROW_PARTITIONS = inScopes(['LIST#*', 'PERSON#*']);
/** What the Query and the DeleteItem may name: the key alone. */
const LINK_KEY_ATTRIBUTES = ['pk', 'sk'];
/** What the UpdateItem may name: the key (its condition, `attribute_exists(pk)`) and `project_ids`. */
const LINKED_ROW_ATTRIBUTES = ['pk', 'sk', 'project_ids'];
/** The policy's construct id, on the stack. */
const PARTICIPANT_LINKS_POLICY_ID = 'ProjectsParticipantLinksPolicy';

/** `role` may delete a project's participant links, as the module's docstring says; the table's name for its
 *  environment (`PARTICIPANTS_TABLE`, lambda/shared/tables.py `get_participants_table`). */
export function grantProjectParticipantLinks(role: iam.Role, participantsTable: dynamodb.ITable): Record<string, string> {
  // In the table's stack (VocCoreStack, 8.00.00: off VocApiStack's resource budget, api-engagement-budget.test.ts), as
  // api-core-policies.ts's policies: its statements name that table alone.
  const policy = new iam.ManagedPolicy(cdk.Stack.of(participantsTable), PARTICIPANT_LINKS_POLICY_ID, {
    description: 'A deleted project\'s participant links in the participants table (keys-only Query, project_ids)',
  });
  policy.addStatements(new iam.PolicyStatement({
    actions: ['dynamodb:Query'],
    resources: [participantsTable.tableArn],
    conditions: {
      'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': PROJECT_LINK_PARTITIONS },
      'ForAllValues:StringEquals': { 'dynamodb:Attributes': LINK_KEY_ATTRIBUTES },
      StringEquals: { 'dynamodb:Select': 'SPECIFIC_ATTRIBUTES' },
    },
  }));
  // The delete on the role's own policy: no table delete lives in a managed policy (customer-data-deletes.test.ts).
  role.addToPolicy(keyScopedWriteStatement(participantsTable, ['DeleteItem'], PROJECT_LINK_PARTITIONS,
    LINK_KEY_ATTRIBUTES, { noReturnValues: true }));
  policy.addStatements(keyScopedWriteStatement(participantsTable, ['UpdateItem'], LINKED_ROW_PARTITIONS,
    LINKED_ROW_ATTRIBUTES, { noReturnValues: true }));
  // Attached by the role (its ManagedPolicyArns import it), so the functions, which use the role, deploy after it.
  role.addManagedPolicy(policy);
  return { PARTICIPANTS_TABLE: participantsTable.tableName };
}
