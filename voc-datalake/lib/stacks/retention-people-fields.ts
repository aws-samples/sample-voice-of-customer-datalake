/**
 * voc-retention's people fields policy (VBF-2: 7.450.00 Radar, 7.451.00 the agents and workflows, 7.452.00 a
 * migration copy's pauser): an erasure by email takes the person off the rows that record who saved, started,
 * created, paused or archived them (lambda/jobs/retention/person_fields.py). Split out of retention-worker.ts, which
 * builds the worker and calls `peopleFieldsPolicy`. The split left the statements as they were, adding the hard-cap
 * Denies every voc-agents writer carries (lib/stacks/hard-cap-guard.test.ts); 7.462.00 (part b2) then adds an agent's
 * owner to what is read and written, and its on and pause fields to what is written.
 */
import type * as dynamodb from 'aws-cdk-lib/aws-dynamodb';
import * as iam from 'aws-cdk-lib/aws-iam';
import type { Construct } from 'constructs';
import { RADAR_VERSION_PARTITION, WORKSPACE_RADAR_SETTINGS_PARTITION } from '../utils/cache-version-grants';
import { keyScopedWriteStatement } from '../utils/table-write-grants';
import { WORKSPACE_ID_PATTERN } from './core-buckets';
import { hardCapDenyStatement, issueTriageDenyStatement } from './engineering-runtime-grants';

/** The Radar partitions whose rows record who saved or started them (lambda/jobs/retention/person_fields.py: the
 *  settings' `config` and `brands`, the scan's `LAST`), the deployment's and one workspace id's. */
const RADAR_PEOPLE_PARTITIONS = [
  RADAR_VERSION_PARTITION, 'RADARSCAN', WORKSPACE_RADAR_SETTINGS_PARTITION, `WS#${WORKSPACE_ID_PATTERN}#RADARSCAN`,
];
/** What an erasure by email removes from those rows, and the key the update names. */
const RADAR_PEOPLE_ATTRIBUTES = ['pk', 'sk', 'updated_by', 'requested_by'];
/** voc-agents' listing index (lambda/shared/indexes.py `AGENTS_LISTING_INDEX`). */
const AGENTS_LISTING_INDEX = 'gsi1-by-agents-listing';
/** Its listing partitions an erasure pages, the deployment's and one workspace id's (lambda/shared/agents_store.py). */
const AGENT_LISTING_PARTITIONS = ['AGENTS', 'WORKFLOWS', `WS#${WORKSPACE_ID_PATTERN}#AGENTS`,
  `WS#${WORKSPACE_ID_PATTERN}#WORKFLOWS`];
/** What a listing page reads: an agent's or workflow's id (and the index's keys of its next page). */
const AGENT_LISTING_ATTRIBUTES = ['agent_id', 'workflow_id', 'pk', 'sk', 'gsi1pk', 'gsi1sk'];
/** An agent's and a workflow's own partitions (META, LOG#, RUN#; CURRENT, REV#), the deployment's and one
 *  workspace id's: never the `RUN#{run}` event partitions or a connection. */
const AGENT_PEOPLE_PARTITIONS = ['AGENT#*', 'WORKFLOW#*', `WS#${WORKSPACE_ID_PATTERN}#AGENT#*`,
  `WS#${WORKSPACE_ID_PATTERN}#WORKFLOW#*`];
/** The people fields there (lambda/jobs/retention/person_fields.py `_AGENT_FIELDS`, and `_NESTED`'s maps: a run's
 *  `decision`, of which it reads `by_sub` / `by_username` only, and since 7.452.00 a migration copy's
 *  `migration_paused`, its `by` only), and the keys: it REMOVEs an id and sets a shown name to "Team member". Since
 *  7.462.00 (part b2) an agent's owner too, `owner_sub` / `owner_username`, and whether it is on (`enabled`): what
 *  the partition Query reads. */
const AGENT_PEOPLE_ATTRIBUTES = ['pk', 'sk', 'created_by', 'updated_by', 'paused_by', 'by', 'username', 'requested_by',
  'updated_by_username', 'archived_by', 'saved_by', 'saved_by_username', 'decision', 'migration_paused', 'owner_sub',
  'owner_username', 'enabled'];
/** What the UpdateItem may name there: those, and (part b2) `paused` / `paused_at`: an agent its owner's erasure
 *  reaches is turned off (`enabled`, `paused` false, `paused_at` removed) and left ownerless, never an instruction.
 *  IAM cannot hold the values: only the code's conditioned writes keep the role from turning an agent on or naming
 *  another owner (TENETS.md tenet 6's gap). */
const AGENT_PEOPLE_WRITE_ATTRIBUTES = [...AGENT_PEOPLE_ATTRIBUTES, 'paused', 'paused_at'];

/**
 * The worker's people fields policy, attached to `role` alone. On voc-radar, a GetItem of each scope's settings and
 * scan rows, and an UpdateItem that touches only `updated_by` or `requested_by` there, asking for no returned values,
 * so the worker cannot rewrite a brand list, the scan settings or a scan's outcome. On voc-agents, in every build: a
 * Query of the listing index's agents and workflows partitions for their ids, a Query of each one's own partition for
 * its keys and people fields only (`Select` SPECIFIC_ATTRIBUTES required: a Query naming no attribute would read whole
 * rows), and an UpdateItem there touching those fields only, no returned values: never an instruction, a prompt, a
 * run's context or events. As every voc-agents writer, it carries the hard-cap Denies (no write on
 * `SETTINGS#engineering` or the connections' partitions, nor on `ISSUE_TRIAGE#`).
 */
export function peopleFieldsPolicy(scope: Construct, role: iam.IRole, radarTable: dynamodb.ITable,
  agentsTable: dynamodb.ITable): iam.ManagedPolicy {
  return new iam.ManagedPolicy(scope, 'RetentionPeopleFieldsPolicy', {
    description: 'The retention worker\'s erasure of who saved or started a row: Radar\'s settings and latest scan, '
      + 'the agents\' and workflows\' rows, their person fields only',
    roles: [role],
    statements: [
      new iam.PolicyStatement({
        sid: 'ReadRadarPeopleRows', actions: ['dynamodb:GetItem'], resources: [radarTable.tableArn],
        conditions: { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': RADAR_PEOPLE_PARTITIONS } },
      }),
      keyScopedWriteStatement(radarTable, ['UpdateItem'], RADAR_PEOPLE_PARTITIONS, RADAR_PEOPLE_ATTRIBUTES,
        { noReturnValues: true }),
      new iam.PolicyStatement({
        sid: 'QueryAgentListings', actions: ['dynamodb:Query'],
        resources: [`${agentsTable.tableArn}/index/${AGENTS_LISTING_INDEX}`],
        conditions: {
          'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': AGENT_LISTING_PARTITIONS },
          'ForAllValues:StringEquals': { 'dynamodb:Attributes': AGENT_LISTING_ATTRIBUTES },
          StringEquals: { 'dynamodb:Select': 'SPECIFIC_ATTRIBUTES' },
        },
      }),
      new iam.PolicyStatement({
        sid: 'QueryAgentPeopleRows', actions: ['dynamodb:Query'], resources: [agentsTable.tableArn],
        conditions: {
          'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': AGENT_PEOPLE_PARTITIONS },
          'ForAllValues:StringEquals': { 'dynamodb:Attributes': AGENT_PEOPLE_ATTRIBUTES },
          StringEquals: { 'dynamodb:Select': 'SPECIFIC_ATTRIBUTES' },
        },
      }),
      keyScopedWriteStatement(agentsTable, ['UpdateItem'], AGENT_PEOPLE_PARTITIONS, AGENT_PEOPLE_WRITE_ATTRIBUTES,
        { noReturnValues: true }),
      hardCapDenyStatement(agentsTable),
      issueTriageDenyStatement(agentsTable),
    ],
  });
}
