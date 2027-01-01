/**
 * voc-retention's grants for an erasure by email's walk of the engineering runs' actors (7.499.00, TENETS.md D5, the
 * owner's decision of 2026-12-08: lambda/jobs/retention/engineering_actors.py), with the engineering agents only.
 * An ended run's starter (`started_by`), its Stop's asker (`stop_requested_by`), a child run's restarter (`parent.by`,
 * on its META and its runs list row), every status change's and signal's `actor` and its board's people (`posted_by`,
 * `updated_by`, `lease_agent`, a task history's `actor`, a go's, a direction's, a step decision's, a child row's and the
 * reactions' ask's `by`) become the erased marker where they are the person's sub; since 8.00.00 (G70) a reactions
 * read's `asked_by` too, and a conversation message's sender, its summary losing the erased address.
 * Split out of retention-worker.ts (its `grantEngineeringAccess` adds these to `RetentionEngineeringPolicy`), each list
 * held to the Python's by lambda/jobs/retention/test/test_engineering_actor_erasure.py.
 */
import type * as dynamodb from 'aws-cdk-lib/aws-dynamodb';
import * as iam from 'aws-cdk-lib/aws-iam';
import { keyScopedWriteStatement } from '../utils/table-write-grants';

/** What the walk writes (engineering_actors.py's `META_PATHS` and `ROW_FIELDS`): the key and the attributes that name
 *  who acted (`parent` for its nested `by`; since 8.00.00 a reactions read's `asked_by`) and (8.00.00, G70) a
 *  conversation row's `message` (engineering_messages.py: its sender's id and the erased address in its summary),
 *  and (stream A5, `ROW_TEXT`) a person's typed `note` or `reason` (a note row's, or inline on a row of before 8.00.00:
 *  the erased address out of it), never a run's status; an actor row's `actor` (stream R3A) is the same attribute. */
const ENGINEERING_ACTOR_ATTRIBUTES = ['pk', 'sk', 'started_by', 'stop_requested_by', 'parent', 'actor', 'posted_by',
  'updated_by', 'lease_agent', 'by', 'asked_by', 'message', 'note', 'reason'];
/** What it reads: those, META's `status` (a run under way is only read) and (7.589.00) META's `feedback`, its cited
 *  review ids (a run that cites the person's erased reviews is reached: engineering_citations.py). */
const ENGINEERING_ACTOR_READ_ATTRIBUTES = ['pk', 'sk', 'status', 'started_by', 'stop_requested_by', 'parent', 'actor',
  'posted_by', 'updated_by', 'lease_agent', 'by', 'asked_by', 'message', 'note', 'reason', 'feedback'];

/**
 * The walk's two statements on voc-engineering, both on `partitions` (the runs lists' and the runs' partitions of every
 * erasure scope, retention-worker.ts `runReads`; since 8.00.00 a run's history is written in its audit partition, which
 * names nobody, and who made each change on an actor row of the run's own partition, `ACTOR#…`, which these cover: the
 * walk never reads an audit partition, stream R3A): a Query for those attributes only, `SPECIFIC_ATTRIBUTES`; an
 * UpdateItem touching the actor attributes only (a child run's list row's `parent.by` among them), asking for nothing
 * back. IAM cannot pin the sort key or the value (TENETS.md tenet 6's gap): the update may set those attributes on any
 * row of those partitions; the code sets only a value that was the person's sub, to the marker, on an ended run.
 */
export function engineeringActorStatements(engineeringTable: dynamodb.ITable,
  partitions: string[]): iam.PolicyStatement[] {
  return [
    new iam.PolicyStatement({
      sid: 'QueryEngineeringRunActors',
      actions: ['dynamodb:Query'],
      resources: [engineeringTable.tableArn],
      conditions: {
        'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': partitions },
        'ForAllValues:StringEquals': { 'dynamodb:Attributes': ENGINEERING_ACTOR_READ_ATTRIBUTES },
        StringEquals: { 'dynamodb:Select': 'SPECIFIC_ATTRIBUTES' },
      },
    }),
    keyScopedWriteStatement(engineeringTable, ['UpdateItem'], partitions, ENGINEERING_ACTOR_ATTRIBUTES,
      { noReturnValues: true }),
  ];
}
