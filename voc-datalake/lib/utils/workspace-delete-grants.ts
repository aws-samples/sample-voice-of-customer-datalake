/**
 * What each sweep of a workspace's hard delete may do (lambda/jobs/workspace_delete/sweeps.py `SWEEPS`, the same
 * names in the same order; lambda/jobs/workspace_delete/test/test_registry.py keeps the two lists equal), and the
 * statements of each grant (lib/stacks/workspace-delete-worker.ts adds the union, each statement once).
 *
 * Every delete and every read of data is held to keys of the shape of ONE workspace id segment (`WS#ws_<26 ?>#…`,
 * `ws/ws_<26 ?>/…`: IAM's `*` also matches `#` and `/`, so the id is `?`s): the code names the workspace from its
 * event and the job row only (shared/ws_repo.py refuses any key of another before a call), and IAM cannot pin it to
 * that one id (decision 1's soft isolation). Call by call (the PutItem, the settings' GetItem, the uploads' list and
 * the project claims' GetItem and DeleteItem, and the voice session rows' DeleteItem, are the ones that reach past
 * such keys, none of them to content):
 *   - BatchWriteItem only on `WS#{id}#*` partitions (voc-feedback's `#SOURCE#*` alone), the table's own key: no
 *     audit row is ever in reach of a batch (the audit-row guard denies it on `AUDIT#*` besides). IAM has no condition
 *     that tells a BatchWriteItem's DeleteRequest from its PutRequest, and limiting `dynamodb:Attributes` to `pk` and
 *     `sk` would still let a put of a key-only item through (and the inventory's puts need it), so it is not set: the
 *     code alone keeps these batches to deletes (shared/ws_repo.py `WorkspaceTable.batch_delete` sends DeleteRequest
 *     entries of keys only), but for the inventory's key-only puts in voc-aggregates (sweeps.py `note`,
 *     `WS#{id}#DELETE#PARTITIONS`, through the layer's checked batch writer);
 *   - PutItem only on the audit partitions it writes, keyed by partition and not by workspace: `AUDIT#tombstone#*`
 *     (one tombstone per deleted item and memory, its sort key `{ws}#{id}`) in voc-aggregates, and
 *     `AUDIT#workspace-deletes` (the completed row) in voc-workspaces;
 *   - the closed counter families' names read from the workspace's own `WS#{id}#SETTINGS#categories` and
 *     `#dimensions` rows (the `aggregates` grant's GetItem on `WS#{id}#*`), never the deployment's settings;
 *   - S3 (`objects`: the raw bucket; `importObjects`: the S3 import's staging bucket, the workspace's staged files
 *     under `ws/{id}/<source>/<file>`; the same statements on each): versions listed only with the `s3:prefix`
 *     `ws/{id}/*`, deleted by version id and uploads aborted under `ws/{id}/*` only, no object read, no KMS call
 *     (none of those calls touches an object's data); ListBucketMultipartUploads is bucket-wide (it takes no
 *     `s3:prefix` condition), so the role could list every open upload's key and upload id in either bucket, other
 *     workspaces' and the deployment's too, but no object's data; the code asks for `ws/{id}/` only. Accepted
 *     (docs/multi-workspace.md, step 4's IAM);
 *   - SSM: the workspace's credentials path listed and its parameters deleted; kms:Decrypt through SSM is denied
 *     outright (lib/stacks/workspace-delete-worker.ts), so no value is ever read;
 *   - `projects`: Query of the registry `WS#{id}#PROJECT_IDS` and of each project's partitions (`WS#{id}#PROJECT#*`,
 *     `WS#{id}#DOCUMENT_VERSIONS#PROJECT#*` and its series' comment partitions `WS#{id}#DCOMMENTS#*` in voc-projects,
 *     `WS#{id}#PROJECT#*` in voc-jobs and voc-participants), BatchWriteItem on those; GetItem and DeleteItem of the
 *     ids' claims, `PROJECT_ID#*`, which name no workspace in their key, so IAM cannot tie a claim to the workspace
 *     being deleted: the code does (shared/ws_repo.py release_project_claim's condition that the claim names this
 *     workspace, and the ids come only from that workspace's own registry); DeleteItem (no read) of its projects' voice
 *     session rows, `VOICE#*`, whose key names no workspace either (the deployment's rows share it): the code deletes
 *     one only while it names this workspace and the project (lambda/shared/voice_sessions.py
 *     release_workspace_session's condition), each from a pointer in that workspace's own project partition;
 *   - `docshares` (before `projects`): in voc-projects, Query and BatchWriteItem of the review link registry
 *     `WS#{id}#DOCSHARE_IDS`, BatchWriteItem alone of the links' own rows `WS#{id}#DOCSHARE#*` (never read);
 *     DeleteItem (no read) of the links' routing rows `DOCSHARE#*`, which
 *     name no workspace in their key (the deployment's own links share it): the code deletes one only while it names
 *     this workspace (shared/ws_repo.py release_share_route's condition), of an id from that workspace's registry;
 *   - `library` (the Documents Library, 7.62.00) uses the `projects` grant: Query and BatchWriteItem of
 *     `WS#{id}#LIBRARY` (its items, slug guards and count) and of the passages' partitions its items name,
 *     `WS#{id}#LIBRARY_CHUNKS#*`, keys only (sweeps.py `KEYS_ONLY`);
 *   - `prototype_pins` uses the `projects` grant too (VBF-4): Query of the registry and of each project's partition
 *     for its `PROTOTYPE#` rows' keys and stored pin form, to find the pins of a form the forms page deleted;
 *   - `participants`: in voc-participants, Query and BatchWriteItem of the workspace's index `WS#{id}#PARTICIPANTS`
 *     and of the partitions it names, `WS#{id}#LIST#*`, `WS#{id}#PERSON#*`, `WS#{id}#EMAIL#*` and (7.454.00)
 *     `WS#{id}#ASK#*`, and of the engagement settings' `WS#{id}#SETTINGS` (7.448.00) only, never the deployment's; every Query for the keys alone (`dynamodb:Attributes` `pk` and `sk`, named, and
 *     `dynamodb:Select` `SPECIFIC_ATTRIBUTES`: no address or name is read; sweeps.py `KEYS_ONLY`);
 *   - `participantTokens` (the `participant_tokens` sweep, 7.480.00, before `participants`): in voc-participants,
 *     DeleteItem (no read) of the token rows `TOKEN#*`, which name no workspace in their key (the deployment's own
 *     tokens share it): the code deletes one only while it names this workspace (shared/participants_asks.py
 *     release_token's condition), of a hash from that workspace's own index;
 *   - `conversations`: in voc-conversations, Query and BatchWriteItem of the owner list `WS#{id}#CONVERSANTS` and of
 *     each owner's `WS#{id}#USER#*` only, never the deployment's `USER#{sub}`; every Query for the keys alone
 *     (`dynamodb:Attributes` `pk` and `sk`, named, and `dynamodb:Select` `SPECIFIC_ATTRIBUTES`: no message, title or
 *     `first_at` is read; sweeps.py `KEYS_ONLY`);
 *   - `agents` (7.80.00): in voc-agents, Query and BatchWriteItem of the workspace's registry `WS#{id}#AGENT_REGISTRY`
 *     and of the partitions it names, `WS#{id}#AGENT#*`, `WS#{id}#WORKFLOW#*`, `WS#{id}#RUN#*` and (3g3-c) the
 *     engineering settings' `WS#{id}#SETTINGS#engineering` and `WS#{id}#SETTINGS#engineering_setup` only, never the
 *     deployment's `AGENT#`, `WORKFLOW#`, `RUN#`, `PLAN#` or engineering rows; every Query for the keys alone
 *     (`dynamodb:Attributes` `pk` and `sk`, named, and `dynamodb:Select` `SPECIFIC_ATTRIBUTES`: no instructions, flow
 *     or history is read; sweeps.py `KEYS_ONLY`);
 *   - `agentsOn` (the `agents_on` sweep, W6, 7.617.00, after `agents`): in voc-agents, DeleteItem (no read) of the
 *     heartbeat's registry rows `AGENTS_ON` (one per workspace with an agent on, keyed `WS#{id}` in its sort key, so
 *     outside every workspace's partitions): the code deletes the workspace's own only while it names this workspace
 *     (lambda/shared/agents_on.py release's condition);
 *   - `plans` (the `plans` sweep, W6b, 7.617.00, before `agents`): in voc-agents, GetItem, Query, UpdateItem and
 *     DeleteItem of `PLAN#*` (each plan the workspace's agents registry lists: its META, steps and journal, keyed
 *     outside every workspace's partitions) and UpdateItem of `PLANCAP#*` (an active plan's cancel gives its approver's
 *     slot back in the same transaction): the code reads or writes a plan's rows only once its META names this
 *     workspace (lambda/shared/plans_store.py `workspace_plan`, the export's check too);
 *   - `engineering` (3g3-c part 3; every workspace since 8.00.00), built with the engineering agents (on by default):
 *     in voc-engineering, a keys-only Scan (`dynamodb:Attributes` `pk` and `sk`, named, and `dynamodb:Select`
 *     `SPECIFIC_ATTRIBUTES`) and BatchWriteItem of `WS#{one id}#*` (`dynamodb:LeadingKeys` binds the BatchWriteItem; a
 *     Scan names no partition, so it does not bind the Scan, which may read every key of the table, the `default`
 *     scope's included: the code's prefix filter on `WS#{ws}#` and its per-key check hold it to the deleted
 *     workspace's keys); in voc-eng-workspace the `objects` statements, under `ws/{one id}/`;
 *   - `engineeringAgents` (3g3-c part 4), built with the same settings: in voc-agents a keys-only Query and DeleteItem
 *     of one id's own engineering partitions, `CONNECTIONS#{one id}`, `CONNECTIONS#{one id}#CI#*`,
 *     `CONNECTIONS#{one id}#SETUP`, `ISSUE_RUN#{one id}` and `ISSUE_TRIAGE#{one id}` (keyed outside `WS#{id}#` by
 *     the engineering module); `ssm:DeleteParameters` on the engineering parameters' two paths, which carry no
 *     workspace segment (`/[<prefix>-]voc/engineering/*`, `/[<prefix>-]voc/engineering-token/*`: the code deletes
 *     only the names the workspace's connection and App rows give, none in M4's discard), never a read.
 *   - `featureRequests`: in voc-feature-requests, Query of the listing index (`gsi1`) on the workspace's two listings
 *     only, `WS#{id}#BOARDS` (a board's key and slug) and `WS#{id}#FRS` (a request's key), held to the attributes
 *     `pk`, `sk`, the index's own keys and `slug`, then GetItem, Query and BatchWriteItem of `WS#{id}#*` partitions (its boards, slug guards,
 *     seed marker and requests; the statement Radar's shares), never the deployment's boards (sweeps.py
 *     `feedback_boards`).
 *   - `mcpTokens` (the `mcp_tokens` sweep, 8.00.00, G111, before `controlRows`): in voc-projects, a Query of the global
 *     MCP credentials' one partition `MCPGTOKEN` (every token's and OAuth grant's row, the deployment's and every
 *     workspace's: keyed by no workspace), held to the attributes `pk`, `sk`, `token_id`, `created_by` and `workspace`
 *     (never a `secret_hash`), filtered by the code to the rows naming the workspace; DeleteItem (no other write) in
 *     that partition: the code deletes a token's creator pointer by the key its row gives, and the row only while it
 *     names this workspace (lambda/jobs/workspace_delete/mcp_tokens.py release_tokens' condition).
 */
import { WORKSPACE_ID_PATTERN } from '../stacks/core-buckets';

export type DeleteGrant =
  | 'aggregates' | 'metricTypeIndex' | 'workspaceCounterIndex' | 'tombstones' | 'exportJobs' | 'feedback'
  | 'watermarks' | 'memory' | 'objects' | 'importObjects' | 'credentials' | 'controlRows' | 'radar' | 'projects'
  | 'docshares' | 'participants' | 'participantTokens' | 'conversations' | 'agents' | 'agentsOn' | 'plans'
  | 'engineering'
  | 'engineeringAgents'
  | 'featureRequests'
  | 'mcpTokens';

/** (W6, 7.617.00) The `agentsOn` grant's one partition, the heartbeat's registry of workspaces with an agent on
 *  (lambda/shared/agents_on.py): DeleteItem alone there, the code's condition keeping it to the workspace's own row. */
export const AGENTS_ON_PARTITIONS: readonly string[] = ['AGENTS_ON'];

/** (8.00.00, G111) The `mcpTokens` grant's one partition, the global MCP credentials' (lambda/shared/mcp_global_tokens.py
 *  GLOBAL_TOKEN_PK), and the only attributes its Query reads (lambda/jobs/workspace_delete/mcp_tokens.py TOKEN_FIELDS). */
export const MCP_TOKEN_PARTITIONS: readonly string[] = ['MCPGTOKEN'];
export const MCP_TOKEN_ATTRIBUTES: readonly string[] = ['pk', 'sk', 'workspace', 'token_id', 'created_by'];

/** (W6b, 7.617.00) The `plans` grant's partitions: every plan's (its META, steps and journal) and every approver's
 *  slot counter (lambda/shared/plans_store.py), the code's META check keeping them to the workspace's own plans. Since
 *  8.00.00 (review cdk-08 #2) a workspace's plans are keyed in its layer, `WS#{one id}#PLAN#*`; `PLAN#*` stays for
 *  the plans a workspace approved before (their META names it). */
export const WORKSPACE_PLAN_PARTITION = `WS#${WORKSPACE_ID_PATTERN}#PLAN#*`;
export const PLAN_PARTITIONS: readonly string[] = ['PLAN#*', WORKSPACE_PLAN_PARTITION];
export const PLAN_SLOT_PARTITIONS: readonly string[] = ['PLANCAP#*'];
/** The `plans` grant's statements, each its actions and its partitions: read a plan, cancel it and delete its rows,
 *  and give its approver's slot back. */
export const PLAN_GRANTS: readonly (readonly [readonly string[], readonly string[]])[] = [
  [['dynamodb:GetItem', 'dynamodb:Query', 'dynamodb:UpdateItem', 'dynamodb:DeleteItem'], PLAN_PARTITIONS],
  [['dynamodb:UpdateItem'], PLAN_SLOT_PARTITIONS],
];

/** Each sweep (SWEEPS' names, in order) and the grants it needs. Since 8.00.00 (G109) every owner-list entry and the
 *  projects entry also list what they reach in the inventory (voc-aggregates' `WS#{id}#DELETE#PARTITIONS`, the
 *  `aggregates` grant), so the verify pass checks each of those partitions is empty. */
export const WORKSPACE_DELETE_GRANTS: Readonly<Record<string, readonly DeleteGrant[]>> = {
  credentials: ['credentials', 'aggregates'],
  feedback: ['feedback', 'aggregates', 'tombstones'],
  // (8.00.00, G113) plans: the counters backfill's mark, read in the plans' key space (shared/plans_store.py).
  counters: ['aggregates', 'metricTypeIndex', 'workspaceCounterIndex', 'plans'],
  source_runs: ['aggregates'],
  failures: ['aggregates'],
  circuits: ['aggregates'],
  logs: ['aggregates'],
  scraper_runs: ['aggregates'],
  plugin_configs: ['aggregates'],
  prototype_pins: ['aggregates', 'projects'],
  feedback_forms: ['aggregates'],
  import_runs: ['aggregates'],
  manual_import_jobs: ['aggregates'],
  erasure_jobs: ['aggregates'],
  reprocess_jobs: ['aggregates'],
  enrichment_pending: ['aggregates'],
  web_review_methods: ['aggregates'],
  // The board's partitions: its room votes, its rows and (until moved) older ballots, and (8.00.00, G164) its ballots'
  // own `WS#{id}#PRIORITIZATION_BALLOTS`, all under the `aggregates` grant's `WS#{id}#*` (no new statement).
  board: ['aggregates'],
  watermarks: ['aggregates', 'watermarks'],
  memory: ['memory', 'tombstones'],
  exports: ['aggregates', 'exportJobs', 'objects'],
  objects: ['objects'],
  import_objects: ['importObjects'],
  radar: ['radar', 'aggregates'],
  feedback_boards: ['featureRequests', 'aggregates'],
  settings: ['aggregates'],
  category_access: ['aggregates'],
  user_contexts: ['aggregates'],
  docshares: ['docshares'],
  projects: ['projects', 'aggregates'],
  participant_tokens: ['participants', 'participantTokens'],
  participants: ['participants', 'aggregates'],
  participant_settings: ['participants', 'aggregates'],
  library: ['projects', 'aggregates'],
  plans: ['agents', 'aggregates', 'plans'],
  agents: ['agents', 'aggregates'],
  agents_on: ['agents', 'agentsOn'],
  engineering: ['engineering'],
  engineering_agents: ['engineeringAgents', 'aggregates'],
  conversations: ['conversations', 'aggregates'],
  mcp_tokens: ['mcpTokens'],
  control_rows: ['controlRows', 'aggregates'],
};

/**
 * Every sweep docs/multi-workspace.md ("Export and delete", step 4) says a delete runs, in its order: a build of the
 * job fails while the registry lacks any (`requireDeleteSweeps`), so it is never built without, say, its
 * conversations entry. lambda/jobs/workspace_delete/test/test_registry.py parses this list and holds the Python
 * registry's `SWEEPS` names to it.
 */
export const REQUIRED_DELETE_SWEEPS: readonly string[] = [
  'credentials', 'feedback', 'counters', 'source_runs', 'failures', 'circuits', 'logs', 'scraper_runs', 'plugin_configs',
  'prototype_pins', 'feedback_forms', 'import_runs', 'manual_import_jobs', 'erasure_jobs', 'reprocess_jobs',
  'enrichment_pending', 'web_review_methods', 'board',
  'watermarks', 'memory', 'exports', 'objects', 'import_objects', 'radar', 'feedback_boards', 'settings',
  'category_access', 'user_contexts', 'docshares', 'projects', 'participant_tokens', 'participants',
  'participant_settings', 'library', 'plans', 'agents', 'agents_on', 'engineering', 'engineering_agents', 'conversations',
  'mcp_tokens', 'control_rows',
];

/** Throws, naming them, when `registry` lacks any of `REQUIRED_DELETE_SWEEPS`. */
export function requireDeleteSweeps(registry: Readonly<Record<string, readonly DeleteGrant[]>>): void {
  const missing = REQUIRED_DELETE_SWEEPS.filter((name) => !(name in registry));
  if (missing.length > 0) {
    throw new Error(`the hard delete needs the delete sweeps ${missing.join(', ')} (lib/utils/workspace-delete-grants.ts)`);
  }
}

/** The grants the sweeps need together, each once, in a stable order. */
export function deleteGrants(): DeleteGrant[] {
  requireDeleteSweeps(WORKSPACE_DELETE_GRANTS);
  return [...new Set(Object.values(WORKSPACE_DELETE_GRANTS).flat())];
}
