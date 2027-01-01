/**
 * voc-retention's people fields policy (VBF-2: 7.450.00 Radar, 7.451.00 the agents and workflows, 7.452.00 a
 * migration copy's pauser): an erasure by email takes the person off the rows that record who saved, started,
 * created, paused or archived them (lambda/jobs/retention/person_fields.py). Split out of retention-worker.ts, which
 * builds the worker and calls `peopleFieldsPolicy`. The split left the statements as they were, adding the hard-cap
 * Denies every voc-agents writer carries (lib/stacks/hard-cap-guard.test.ts); 7.462.00 (part b2) then adds an agent's
 * owner to what is read and written, and its on and pause fields to what is written; 7.498.00 a decided run's journal
 * lines, plan mode's approvers (lambda/jobs/retention/person_walks.py) and a persona's copier on voc-projects; 8.00.00
 * a hidden plan's listing and hider (G69), a workspace's plans by its registry and the cap row's key (G68, G69; the
 * cap row's delete is in the role's inline policy, retention-worker.ts); 8.00.00 (G90) a plan's text, read and
 * rewritten without the erased address (lambda/jobs/retention/plan_text.py); 8.00.00 (review retention-04 #2) a step's
 * status and waiting write read with its text (the decline's writes: retention-plan-steps.ts).
 */
import type * as dynamodb from 'aws-cdk-lib/aws-dynamodb';
import * as iam from 'aws-cdk-lib/aws-iam';
import type { Construct } from 'constructs';
import { RADAR_VERSION_PARTITION, WORKSPACE_RADAR_SETTINGS_PARTITION } from '../utils/cache-version-grants';
import { keyScopedWriteStatement } from '../utils/table-write-grants';
import { WORKSPACE_PLAN_PARTITION } from '../utils/workspace-delete-grants';
import { WORKSPACE_ID_PATTERN } from './core-buckets';

/** The Radar partitions whose rows record who saved or started them (lambda/jobs/retention/person_fields.py: the
 *  settings' `config` and `brands`, the scan's `LAST`), the deployment's and one workspace id's. */
const RADAR_PEOPLE_PARTITIONS = [
  RADAR_VERSION_PARTITION, 'RADARSCAN', WORKSPACE_RADAR_SETTINGS_PARTITION, `WS#${WORKSPACE_ID_PATTERN}#RADARSCAN`,
];
/** What an erasure by email removes from those rows, and the key the update names. */
const RADAR_PEOPLE_ATTRIBUTES = ['pk', 'sk', 'updated_by', 'requested_by'];
/** voc-agents' listing index (lambda/shared/indexes.py `AGENTS_LISTING_INDEX`). */
const AGENTS_LISTING_INDEX = 'gsi1-by-agents-listing';
/** Its listing partitions an erasure pages, the deployment's and one workspace id's (lambda/shared/agents_store.py),
 *  and (7.498.00) a plan approver's, the deployment's only (`PLANS#{sub}`, lambda/shared/plans_store.py), and (8.00.00,
 *  G69) the plans they took off their list (`PLANSHIDDEN#{sub}`): the person's plans
 *  (lambda/jobs/retention/plan_approvers.py). */
const AGENT_LISTING_PARTITIONS = ['AGENTS', 'WORKFLOWS', `WS#${WORKSPACE_ID_PATTERN}#AGENTS`,
  `WS#${WORKSPACE_ID_PATTERN}#WORKFLOWS`, 'PLANS#*', 'PLANSHIDDEN#*'];
/** What a listing page reads: an agent's or workflow's id, or a plan's keys (and the index's keys of its next page). */
const AGENT_LISTING_ATTRIBUTES = ['agent_id', 'workflow_id', 'pk', 'sk', 'gsi1pk', 'gsi1sk'];
/** An agent's and a workflow's own partitions (META, LOG#, RUN#; CURRENT, REV#), the deployment's and one
 *  workspace id's: never the `RUN#{run}` event partitions (their journal lines have statements of their own) or a
 *  connection. */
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
/** (7.498.00) A decided run's journal, the deployment's and one workspace id's (`RUN#{run}`,
 *  lambda/jobs/retention/person_fields.py `_journal_page`): its events read for their keys, kind and line, and a
 *  decision line that names the person rewritten (the line alone). IAM cannot pin the sort key: the Query and the
 *  update reach a run's transcript rows beside its events, for these attributes only; the code reads `EVT#` rows. */
const RUN_JOURNAL_PARTITIONS = ['RUN#*', `WS#${WORKSPACE_ID_PATTERN}#RUN#*`];
const RUN_JOURNAL_ATTRIBUTES = ['pk', 'sk', 'kind', 'summary'];
const RUN_JOURNAL_WRITE_ATTRIBUTES = ['pk', 'sk', 'summary'];
/** (7.498.00) A plan the person approved (`PLAN#{plan}` / `META`; person_walks.py): its approver and listing key
 *  REMOVEd. IAM cannot pin the sort key or the values (TENETS.md tenet 6's gap): the code removes them from a plan's
 *  META only, while it still names the person. Since 8.00.00 (review cdk-08 #2) a workspace's plans are keyed in its
 *  layer (any one workspace id's `WS#{id}#PLAN#*`, reached by that workspace's registry walk, its META checked
 *  first); `PLAN#*` keeps the deployment's and those a workspace approved before. */
const PLAN_APPROVER_PARTITIONS = ['PLAN#*', WORKSPACE_PLAN_PARTITION];
/** (8.00.00, G69) and who took a hidden plan off its list (`hidden_by`), REMOVEd while it names the person. */
const PLAN_APPROVER_ATTRIBUTES = ['pk', 'sk', 'approver_sub', 'approver_username', 'gsi1pk', 'hidden_by'];
/** (8.00.00, G90) A plan's text (lambda/jobs/retention/plan_text.py `TEXT_FIELDS`): its partition's rows read for
 *  their keys and these fields, and each field that holds the erased address SET without it, while it is the value
 *  read. IAM cannot pin the sort key: the code rewrites a META's, a step's and a journal event's own fields only. */
const PLAN_TEXT_FIELDS = ['error', 'goal', 'outputs', 'plan_json', 'summary', 'title'];
/** (8.00.00, review retention-04 #2) A step waiting on a write that names the erased address is declined
 *  (lambda/jobs/retention/plan_steps.py): its status and waiting write are read beside the text. The decline's and its
 *  journal event's writes are in the role's inline policy (retention-plan-steps.ts: this policy is at its quota). */
const PLAN_STEP_READ_FIELDS = ['status', 'pending_json'];
const PLAN_TEXT_ATTRIBUTES = ['pk', 'sk', ...PLAN_TEXT_FIELDS, ...PLAN_STEP_READ_FIELDS];
const PLAN_WRITE_ATTRIBUTES = [...PLAN_APPROVER_ATTRIBUTES, ...PLAN_TEXT_FIELDS];
/** (8.00.00, G68) A workspace's own erasure: its agents registry (`WS#{ws}#AGENT_REGISTRY`, its `PLAN#` rows' keys),
 *  then each listed plan's META, read whole (lambda/shared/plans_store.py `workspace_plan`: only once it names that
 *  workspace is anything of it used); and (G69) the approver's cap row's key, read before the inline policy's delete. */
const PLAN_REGISTRY_PARTITIONS = [`WS#${WORKSPACE_ID_PATTERN}#AGENT_REGISTRY`];
const PLAN_CAP_PARTITIONS = ['PLANCAP#*'];
/** (7.498.00) A copied persona's copier (`copied_from.copied_by`, voc-projects; person_walks.py), the deployment's and
 *  one workspace id's project partitions (the persona libraries too): REMOVEd. IAM cannot pin the sort key: the update
 *  reaches `copied_from` of any row there; the code writes a `PERSONA#` row's only. The rows are read by the walks'
 *  Queries (retention-worker.ts: `copied_from` among `DEPLOYMENT_QUERY_ATTRIBUTES`; a workspace's, the layer's). */
const PERSONA_COPIER_PARTITIONS = ['PROJECT#*', `WS#${WORKSPACE_ID_PATTERN}#PROJECT#*`];
const PERSONA_COPIER_ATTRIBUTES = ['pk', 'sk', 'copied_from'];

/**
 * The worker's people fields policy, attached to `role` alone. On voc-radar, a GetItem of each scope's settings and
 * scan rows, and an UpdateItem that touches only `updated_by` or `requested_by` there, asking for no returned values,
 * so the worker cannot rewrite a brand list, the scan settings or a scan's outcome. On voc-agents, in every build: a
 * Query of the listing index's agents and workflows partitions for their ids, a Query of each one's own partition for
 * its keys and people fields only (`Select` SPECIFIC_ATTRIBUTES required: a Query naming no attribute would read whole
 * rows), and an UpdateItem there touching those fields only, no returned values: never an instruction, a prompt, a
 * run's context or its events' other fields. As every voc-agents writer, the role carries the hard-cap Denies (no write
 * on `SETTINGS#engineering` or the connections' partitions, nor on `ISSUE_TRIAGE#`; 8.00.00: once, in its migration
 * policy, retention-worker.ts, where there is room). 7.498.00: a decided run's journal
 * lines (`RUN_JOURNAL_*`), a plan's approver (`PLANS#*` on the listing index, `PLAN_APPROVER_*`) and, on
 * voc-projects, a persona's copier (`PERSONA_COPIER_*`), each an attribute-limited Query
 * or UpdateItem asking for nothing back.
 */
export function peopleFieldsPolicy(scope: Construct, role: iam.IRole, radarTable: dynamodb.ITable,
  agentsTable: dynamodb.ITable, projectsTable: dynamodb.ITable): iam.ManagedPolicy {
  return new iam.ManagedPolicy(scope, 'RetentionPeopleFieldsPolicy', {
    description: 'The retention worker\'s erasure of who saved or started a row: Radar\'s settings and latest scan, '
      + 'the agents\', workflows\' and plans\' rows, run journals\' decision lines and personas\' copiers, their '
      + 'person fields only',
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
      new iam.PolicyStatement({
        sid: 'QueryRunJournalLines', actions: ['dynamodb:Query'], resources: [agentsTable.tableArn],
        conditions: {
          'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': RUN_JOURNAL_PARTITIONS },
          'ForAllValues:StringEquals': { 'dynamodb:Attributes': RUN_JOURNAL_ATTRIBUTES },
          StringEquals: { 'dynamodb:Select': 'SPECIFIC_ATTRIBUTES' },
        },
      }),
      keyScopedWriteStatement(agentsTable, ['UpdateItem'], RUN_JOURNAL_PARTITIONS, RUN_JOURNAL_WRITE_ATTRIBUTES,
        { noReturnValues: true }),
      keyScopedWriteStatement(agentsTable, ['UpdateItem'], PLAN_APPROVER_PARTITIONS, PLAN_WRITE_ATTRIBUTES,
        { noReturnValues: true }),
      new iam.PolicyStatement({
        sid: 'QueryPlanText', actions: ['dynamodb:Query'], resources: [agentsTable.tableArn],
        conditions: {
          'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': PLAN_APPROVER_PARTITIONS },
          'ForAllValues:StringEquals': { 'dynamodb:Attributes': PLAN_TEXT_ATTRIBUTES },
          StringEquals: { 'dynamodb:Select': 'SPECIFIC_ATTRIBUTES' },
        },
      }),
      new iam.PolicyStatement({
        sid: 'QueryWorkspacePlanRegistry', actions: ['dynamodb:Query'], resources: [agentsTable.tableArn],
        conditions: {
          'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': PLAN_REGISTRY_PARTITIONS },
          'ForAllValues:StringEquals': { 'dynamodb:Attributes': ['pk', 'sk'] },
          StringEquals: { 'dynamodb:Select': 'SPECIFIC_ATTRIBUTES' },
        },
      }),
      new iam.PolicyStatement({
        sid: 'ReadWorkspacePlans', actions: ['dynamodb:GetItem'], resources: [agentsTable.tableArn],
        conditions: { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': PLAN_APPROVER_PARTITIONS } },
      }),
      new iam.PolicyStatement({
        sid: 'ReadPlanCapKeys', actions: ['dynamodb:GetItem'], resources: [agentsTable.tableArn],
        conditions: {
          'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': PLAN_CAP_PARTITIONS },
          'ForAllValues:StringEquals': { 'dynamodb:Attributes': ['pk', 'sk'] },
          // (8.00.00 review, cdk-iam-07) its key alone: never a GetItem without a projection (the whole row)
          Null: { 'dynamodb:Attributes': 'false' },
        },
      }),
      keyScopedWriteStatement(projectsTable, ['UpdateItem'], PERSONA_COPIER_PARTITIONS, PERSONA_COPIER_ATTRIBUTES,
        { noReturnValues: true }),
    ],
  });
}
