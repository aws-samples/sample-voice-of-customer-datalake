/**
 * voc-retention's grants on voc-participants (7.72.00, projects 3g2; the asks' senders since 7.327.00): the
 * participant erasure's calls, each pinned to its partitions. Split out of retention-worker.ts, which builds the
 * worker and calls `grantParticipantsAccess`; the statements are unchanged.
 */
import type * as dynamodb from 'aws-cdk-lib/aws-dynamodb';
import * as iam from 'aws-cdk-lib/aws-iam';
import { grantKeyScopedWrites, keyScopedWriteStatement, type TableWrite } from '../utils/table-write-grants';
import { WORKSPACE_ID_PATTERN } from './core-buckets';

/** One statement of the participant erasure on voc-participants: its actions, and the partitions they may name: the
 * deployment's, and the same parts inside one workspace id (`WS#{one id}#…`). */
interface ParticipantAccess {
  readonly actions: readonly ('GetItem' | 'Query' | 'ConditionCheckItem' | TableWrite)[];
  readonly deployment: readonly string[];
  readonly workspace: readonly string[];
}
/**
 * Every call an erasure by email makes on voc-participants (7.72.00, projects 3g2: lambda/jobs/retention/participants.py
 * and lambda/shared/participants_erasure.py `erase_person`, with the stores it calls): the address guard's read
 * (`EMAIL#`), the person's (`PERSON#` / `META`) and its partition's Query; the participant's tombstone and delete
 * record (`AUDIT#tombstone#participant`, `AUDIT#delete`, a workspace's tombstone in the same partition under its own
 * sort key), put only if new; a person's `list_ids`, a list's `member_count` and an ask recipient's token hash and
 * error (a workspace's ask's too, `WS#{id}#ASK#*`: sent since 7.454.00, granted in 7.480.00); the deletes of the guard, the person's rows and its
 * memberships (`LIST#` / `MEMBER#`), and in a workspace the guard's row in its index (`PARTICIPANTS`), after a
 * condition check of the guard; a workspace person's tokens (`TOKEN#*`, deployment-wide by design: 7.480.00), each a
 * DeleteItem only while it names the workspace (lambda/shared/participants_asks.py `release_token`'s condition); and
 * the batch deletes of the deployment's tokens (`TOKEN#`), its project links (`PROJECT#` / `PERSON#`) and its own rows. The reads share one statement (a Query of a guard's partition, or a
 * condition check of a person's, reaches only what the GetItem already reads), so the role's inline policy stays under
 * its size quota. lambda/jobs/retention/test/test_participant_erasure.py records every call the job sends against this
 * list.
 */
const PARTICIPANT_ACCESS: readonly ParticipantAccess[] = [
  { actions: ['GetItem', 'Query', 'ConditionCheckItem'], deployment: ['EMAIL#*', 'PERSON#*'], workspace: ['EMAIL#*', 'PERSON#*'] },
  { actions: ['PutItem'], deployment: ['AUDIT#tombstone#participant', 'AUDIT#delete'], workspace: [] },
  { actions: ['UpdateItem'], deployment: ['PERSON#*', 'LIST#*', 'ASK#*'], workspace: ['PERSON#*', 'LIST#*', 'ASK#*'] },
  { actions: ['DeleteItem'], deployment: ['EMAIL#*', 'PERSON#*', 'LIST#*', 'TOKEN#*'], workspace: ['EMAIL#*', 'PERSON#*', 'LIST#*', 'PARTICIPANTS'] },
  { actions: ['BatchWriteItem'], deployment: ['TOKEN#*', 'PROJECT#*', 'PERSON#*'], workspace: ['PROJECT#*', 'PERSON#*'] },
];
/** What the participant erasure's UpdateItems name (`dynamodb:Attributes`, the key included): a person's lists, a
 * list's count, an ask recipient's token hash and error code. */
const PARTICIPANT_UPDATE_ATTRIBUTES = ['pk', 'sk', 'list_ids', 'member_count', 'response_token_hash', 'error'];
/** An erasure by email's removal of an ask's sender's address (lambda/jobs/retention/participants.py `_clear_sender`):
 * an update of an ask's rows (`ASK#*`, and since 7.481.00 a workspace's `WS#{one id}#ASK#*`) naming that attribute
 * alone, nothing returned, in a statement of its own, so no person or list row can be given one (IAM cannot tell a
 * REMOVE from a SET). */
const PARTICIPANT_ASK_SENDER_PARTITIONS = ['ASK#*', `WS#${WORKSPACE_ID_PATTERN}#ASK#*`];
const PARTICIPANT_ASK_SENDER_ATTRIBUTES = ['pk', 'sk', 'created_by_email'];
/** (8.00.00, G83) An erasure by email's removal of the address from a scope's board sign-up row (`SETTINGS` /
 * `board_audience`, a workspace's `WS#{one id}#SETTINGS`: the union of its list boards' addresses,
 * lambda/shared/feature_boards_audience.py `write_derived_row`), read then rewritten of `emails` alone, conditioned on
 * the list as read (lambda/jobs/retention/board_audiences.py): its keys and that attribute only, nothing returned, so no
 * other settings row's field (the company domains, the engagement settings) can be read or written. */
const PARTICIPANT_SIGNUP_PARTITIONS = ['SETTINGS', `WS#${WORKSPACE_ID_PATTERN}#SETTINGS`];
const PARTICIPANT_SIGNUP_ATTRIBUTES = ['pk', 'sk', 'emails'];
/** The participants' people index (core-stack.ts `gsi1`, lambda/shared/indexes.py `PARTICIPANTS_LISTING_INDEX`) and its
 * partitions the erasure reads in each scope (`PEOPLE`, `WS#{one id}#PEOPLE`, the lower-cased address the sort key): a
 * person whose erasure was cut after its guard went is still found. `dynamodb:Attributes` names every key attribute of
 * the table and the index (7.610.00: DynamoDB counts them all in a Query on an index, so a list without the table's
 * `sk` refused this Query and failed every erasure by email at its participants phase). */
const PARTICIPANT_PEOPLE_INDEX = 'gsi1';
const PARTICIPANT_PEOPLE_INDEX_PARTITIONS = ['PEOPLE', `WS#${WORKSPACE_ID_PATTERN}#PEOPLE`];
const PARTICIPANT_PEOPLE_INDEX_ATTRIBUTES = ['pk', 'sk', 'gsi1pk', 'gsi1sk'];
/** The asks' listings on the same index (`ASKS`, lambda/shared/participants_asks.py `ASKS_PARTITION`, and since
 * 7.481.00 each workspace's `WS#{one id}#ASKS`): an erasure by email reads each ask's key and its sender's address, and
 * removes an erased sender's (lambda/jobs/retention/participants.py `_scoped_asks_page`); the index's keys too (the
 * listing's last key, its next start). The one-workspace-id pattern matches any workspace id: only the code, which
 * names each listing from its job's scope or the workspaces it listed, holds a workspace job to its own. */
const PARTICIPANT_ASKS_LISTING_PARTITIONS = ['ASKS', `WS#${WORKSPACE_ID_PATTERN}#ASKS`];
const PARTICIPANT_ASKS_LISTING_ATTRIBUTES = ['pk', 'sk', 'gsi1pk', 'gsi1sk', 'created_by_email'];

/**
 * voc-participants for the worker (7.72.00): one statement per entry of `PARTICIPANT_ACCESS`, each on the table only
 * and pinned to its partitions; the UpdateItem also to `PARTICIPANT_UPDATE_ATTRIBUTES`, asking for no returned values;
 * the reads in the walks' policy, every write in the role's own; and the people index's Query, of the deployment's
 * and one workspace id's `PEOPLE` partitions only (`PARTICIPANT_PEOPLE_INDEX_PARTITIONS`), and the participant's
 * tombstone's read, in `keyReads` (the listings policy since Q7, 8.00.00: the walks' policy needed the room), and of
 * the asks' listing (`PARTICIPANT_ASKS_LISTING_PARTITIONS`), in the reads policy: each pinned by
 * processing-stack-retention.test.ts and lib/customer-data-deletes.test.ts, and what the role may do whatever the
 * policy by retention-role-permissions.test.ts.
 */
export function grantParticipantsAccess(role: iam.Role, policies: {
  walks: iam.ManagedPolicy; reads: iam.ManagedPolicy; keyReads: iam.ManagedPolicy;
}, participantsTable: dynamodb.ITable): void {
  const { walks, reads, keyReads } = policies;
  const writes = new Set<string>(['PutItem', 'UpdateItem', 'DeleteItem', 'BatchWriteItem']);
  keyReads.addStatements(new iam.PolicyStatement({
    sid: 'QueryParticipantPeopleIndex',
    actions: ['dynamodb:Query'],
    resources: [`${participantsTable.tableArn}/index/${PARTICIPANT_PEOPLE_INDEX}`],
    conditions: {
      'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': PARTICIPANT_PEOPLE_INDEX_PARTITIONS },
      // The key it reads and the index's keys it queries by, nothing else of a person (participants.py `_indexed`
      // names them, Select included): a Query naming no attribute would otherwise read whole rows. The table's `sk` is
      // listed only because DynamoDB counts every key of the table and the index in a request's attributes; the
      // Query never projects it (without it IAM refused the Query, and every erasure by email, until 7.610.00).
      'ForAllValues:StringEquals': { 'dynamodb:Attributes': PARTICIPANT_PEOPLE_INDEX_ATTRIBUTES },
      StringEquals: { 'dynamodb:Select': 'SPECIFIC_ATTRIBUTES' },
    },
  }));
  // The asks' listing: each ask's key and its sender's address alone, SPECIFIC_ATTRIBUTES required (participants.py
  // `_asks_page`): never an ask's subject, message or recipients. In the reads policy: the walks' has no room left.
  reads.addStatements(new iam.PolicyStatement({
    sid: 'QueryParticipantAsksListing',
    actions: ['dynamodb:Query'],
    resources: [`${participantsTable.tableArn}/index/${PARTICIPANT_PEOPLE_INDEX}`],
    conditions: {
      'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': PARTICIPANT_ASKS_LISTING_PARTITIONS },
      'ForAllValues:StringEquals': { 'dynamodb:Attributes': PARTICIPANT_ASKS_LISTING_ATTRIBUTES },
      StringEquals: { 'dynamodb:Select': 'SPECIFIC_ATTRIBUTES' },
    },
  }));
  // A workspace person's tombstone is put by the workspace layer (shared/ws_repo.py `put_new_tombstone`), which asks
  // for the row already there when the key is taken (`ReturnValuesOnConditionCheckFailure` `ALL_OLD`): that read of
  // the participant's own tombstone is granted, GetItem of `AUDIT#tombstone#participant` only.
  keyReads.addStatements(new iam.PolicyStatement({
    sid: 'GetParticipantTombstones',
    actions: ['dynamodb:GetItem'],
    resources: [participantsTable.tableArn],
    conditions: { 'ForAllValues:StringEquals': { 'dynamodb:LeadingKeys': ['AUDIT#tombstone#participant'] } },
  }));
  for (const { actions, deployment, workspace } of PARTICIPANT_ACCESS) {
    const partitions = [...deployment, ...workspace.map((part) => `WS#${WORKSPACE_ID_PATTERN}#${part}`)];
    const written = actions.filter((action): action is TableWrite => writes.has(action));
    if (written.length === 0) {
      walks.addStatements(new iam.PolicyStatement({
        actions: actions.map((action) => `dynamodb:${action}`),
        resources: [participantsTable.tableArn],
        conditions: { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': partitions } },
      }));
    } else if (written.includes('UpdateItem')) {
      // An update that deletes and puts nothing: in the reads policy (7.84.00), the role's own policy keeping its size.
      reads.addStatements(keyScopedWriteStatement(participantsTable, written, partitions, PARTICIPANT_UPDATE_ATTRIBUTES,
        { noReturnValues: true }));
    } else {
      grantKeyScopedWrites(participantsTable, role, written, partitions);
    }
  }
  reads.addStatements(keyScopedWriteStatement(participantsTable, ['UpdateItem'], PARTICIPANT_ASK_SENDER_PARTITIONS,
    PARTICIPANT_ASK_SENDER_ATTRIBUTES, { noReturnValues: true }));
  reads.addStatements(new iam.PolicyStatement({
    sid: 'EraseBoardSignupAddresses',
    actions: ['dynamodb:GetItem', 'dynamodb:UpdateItem'],
    resources: [participantsTable.tableArn],
    conditions: {
      'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': PARTICIPANT_SIGNUP_PARTITIONS },
      'ForAllValues:StringEquals': { 'dynamodb:Attributes': PARTICIPANT_SIGNUP_ATTRIBUTES },
      StringEqualsIfExists: { 'dynamodb:Select': 'SPECIFIC_ATTRIBUTES', 'dynamodb:ReturnValues': ['NONE'] },
      Null: { 'dynamodb:Attributes': 'false' },
    },
  }));
}
