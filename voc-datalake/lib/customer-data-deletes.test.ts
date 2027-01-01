/**
 * Who may delete customer data, workspace artifacts or audit rows, across the WHOLE app (every stack, real entrypoint).
 *
 * TENETS.md D5 and the wave C owner decisions:
 *   - customer data (raw items, feedback derived from them) is deleted only for a legal obligation, by voc-retention;
 *   - workspace artifacts (projects, personas, documents, boards, lists, conversations, their S3 objects) are really
 *     deleted when their owner deletes them, by the API that serves the owner;
 *   - no role holds a delete it does not use (lib/utils/table-write-grants.ts): a role that deletes operational
 *     rows in a shared table gets the delete pinned by `dynamodb:LeadingKeys` to those rows' partitions.
 *
 * Per-role suites pin least privilege role by role; this one pins the complete inventory, so a NEW delete grant
 * anywhere (a `grantReadWriteData`, a `grantReadWrite`, an explicit DeleteItem / BatchWriteItem / s3:DeleteObject*)
 * fails here even when nobody wrote a per-role case for it. Each entry says why the role deletes.
 */
import { afterAll, describe, expect, it } from 'vitest';
import { z } from 'zod';

import { PROJECTS_API_JOB_PARTITIONS, PROJECTS_API_PROJECT_PARTITIONS } from './stacks/api-projects-tables';
import { IamAnyPolicySchema, TemplateResourcesSchema } from './test-support/iam-statements';
import { synthProcessingTemplate } from './test-support/processing-stack-fixture';
import { cleanupAssemblyDirs, HARD_DELETE_BUILD, synthApp, SYNTH_TIMEOUT_MS } from './test-support/synth-app';
import { byCodeUnit } from './utils/compare';
import { INBOX_CLAIM_PARTITION } from './utils/inbox-claims';

const RETENTION_ROLE = 'VocProcessingStack/RetentionWorkerRetentionRole';
/** voc-retention's reads policy (7.84.00): the boards' and memberships' reads and de-identifying updates, attached to
 *  its role alone; never a delete or a put. */
const RETENTION_READS = 'VocProcessingStack/RetentionWorkerRetentionReadsPolicy';
/** A workspace's hard delete (decision 17, docs/multi-workspace.md "Export and delete"; lib/stacks/workspace-delete-worker.ts):
 * the data controller's own request, with its stated basis, the slug typed as approval, audited, one tombstone per item
 * and memory first. Every key one workspace id's (`ws_` and 26 `?`), BatchWriteItem only on its own partitions. */
const DELETE_ROLE = 'VocProcessingStack/WorkspaceDeleteWorkerDeleteRole';
const ONE_WORKSPACE = `ws_${'?'.repeat(26)}`;
const WORKSPACE_DELETE: Deleter = {
  scope: [`WS#${ONE_WORKSPACE}#*`],
  why: 'a workspace\'s hard delete (decision 17): every partition of one workspace, after its tombstones',
};
/** A trial workspace's end (7.71.00): its pause, never a delete of data. */
const TRIAL_EXPIRY_ROLE = 'VocProcessingStack/TrialExpiryRole';
const PROJECTS_API = 'VocApiStack/ProjectsLambdaRole';
const PERSONA_GENERATOR = 'VocApiStack/PersonaGeneratorRole';
const ENGAGEMENT_API = 'VocApiStack/EngagementLambdaRole';
const SETTINGS_API = 'VocApiStack/SettingsLambdaRole';

/** `WHOLE_TABLE`: no key condition; otherwise the `dynamodb:LeadingKeys` patterns the delete is pinned to. */
const ALL = '<whole table>';
type Scope = readonly string[];
const WHOLE_TABLE: Scope = [ALL];
interface Deleter { readonly scope: Scope; readonly why: string }

/** The breaker's row as the plugin ingestors write and clear it, and as the integrations API resets it
 * (shared/plugin_circuit.py): deployment-wide, and one per workspace for a run in one or a request in one
 * (plugins/_shared/circuit_breaker.py). */
const WORKSPACE_CIRCUIT_ROW: Deleter = {
  scope: ['CIRCUIT#*', 'WS#ws_??????????????????????????#CIRCUIT#*'], why: 'clears its tripped circuit-breaker row (deployment-wide or the run\'s workspace)',
};
/** Every ingestor role the default synth creates (lib/stacks/ingestion-roles.ts). */
const INGESTOR_ROLES = [
  'IngestorRoleS3Import', 'IngestorRoleAppReviewsAndroid', 'IngestorRoleAppReviewsIos', 'IngestorRoleGithubIssues',
  'IngestorRoleSyntheticReviews', 'IngestorRoleWebReviews', 'IngestorRoleWebscraper',
].map((id) => `VocIngestionStack/${id}`);

/** (8.00.00, W7b) An erasure by email's delete of the erased person's own conversations and personal memories: one
 *  statement on both tables (the inline policy's size), so each table's scope lists both tables' partition forms
 *  (lib/stacks/retention-worker.ts; each table holds only its own; the code reaches only the subs the directory
 *  resolves for the address, verified and exact: lambda/jobs/retention/person_own_data.py). */
const PERSON_OWN_ROWS: Deleter = {
  scope: ['USER#*', `WS#${ONE_WORKSPACE}#USER#*`, `WS#${ONE_WORKSPACE}#CONVERSANTS`, 'MEM#user#*',
    `WS#${ONE_WORKSPACE}#MEM#user#*`],
  why: 'an erasure by email deletes the erased person\'s own conversations and personal memories (TENETS.md D5)',
};

/** Every DynamoDB table that holds customer data, workspace artifacts or audit rows → who may delete there. */
const TABLE_DELETERS: Readonly<Record<string, Readonly<Record<string, Deleter>>>> = {
  FeedbackTable: {
    [RETENTION_ROLE]: { scope: WHOLE_TABLE, why: 'erasure requests and declared retention limits (docs/source-policies.md)' },
    [DELETE_ROLE]: { scope: [`WS#${ONE_WORKSPACE}#SOURCE#*`], why: WORKSPACE_DELETE.why },
  },
  AggregatesTable: {
    'VocApiStack/IntegrationsLambdaRole': {
      scope: [...WORKSPACE_CIRCUIT_ROW.scope, 'WEB_REVIEWS#METHODS', `WS#${ONE_WORKSPACE}#WEB_REVIEWS#METHODS`],
      why: `${WORKSPACE_CIRCUIT_ROW.why}; and "Re-check methods" clears one review site's learned-methods row (no `
        + 'review, no content; the deployment\'s or the request\'s workspace\'s, DELETE /integrations/web_reviews/methods/{domain})',
    },
    ...Object.fromEntries(INGESTOR_ROLES.map((role) => [role, WORKSPACE_CIRCUIT_ROW])),
    'VocApiStack/LogsLambdaRole': {
      scope: ['LOGS#validation#*', `WS#${ONE_WORKSPACE}#LOGS#validation#*`],
      why: 'DELETE /logs/validation/{source}: the deployment\'s validation trail or one workspace\'s (its admins\')',
    },
    'VocApiStack/FeedbackFormLambdaRole': {
      scope: ['FEEDBACK_FORM', 'WS#ws_??????????????????????????#FEEDBACK_FORM',
        'FEEDBACK_FORM_TEST', 'WS#ws_??????????????????????????#FEEDBACK_FORM_TEST'],
      why: 'DELETE /feedback-forms/{id} (the form\'s rows) and DELETE …/responses?test=true (its test responses), '
        + 'the deployment\'s or one workspace\'s',
    },
    [RETENTION_ROLE]: {
      // Their own partitions only: never a form's definition, revision or funnel row (the forms partitions).
      // 7.170.00: and the prioritization boards', the deployment's and one workspace's (an erased ballot's old key).
      scope: ['BRIEFCITE', 'WS#ws_??????????????????????????#BRIEFCITE',
        'FEEDBACK_FORM_TEST', 'WS#ws_??????????????????????????#FEEDBACK_FORM_TEST',
        'WS#ws_??????????????????????????#EMAIL_SENDER_KEYS', 'WS#ws_??????????????????????????#WATERMARK_KEYS',
        'PRIORITIZATION', 'WS#ws_??????????????????????????#PRIORITIZATION',
        // (8.00.00, G164) the ballots' own partitions; (8.00.00, G64) the remembered accounts' rows; (8.00.00, G69)
        // the erased person's editor rows of other people's flags
        'PRIORITIZATION_BALLOTS', 'WS#ws_??????????????????????????#PRIORITIZATION_BALLOTS', 'IDENTITY#*', 'USERFLAGS#*',
        'ENRICH_PENDING', 'WS#ws_??????????????????????????#ENRICH_PENDING'],
      why: 'erasure requests and the feedback_form retention window reach the forms\' test responses (the '
        + 'deployment\'s or one workspace\'s); an erasure by email deletes the person\'s prioritization ballots '
        + '(lambda/jobs/retention/board_ballots.py) and a workspace\'s directory rows of its email inbox\'s sender '
        + 'rows (lambda/jobs/retention/email_senders.py); and (8.00.00, W7b) an erased review\'s rows of the morning '
        + 'brief\'s citation index (keys and ids, no content: lambda/jobs/retention/briefs.py); and (8.00.00) the '
        + 'erased person\'s editor rows of other people\'s flags (lambda/jobs/retention/flag_editors.py); and '
        + '(8.00.00, G177) a deleted pending review\'s registry row (lambda/jobs/retention/copies.py)',
    },
    // (8.00.00, G177) The re-enrich pass (lambda/jobs/category_reprocess/pending.py): a pending review's registry row
    // (its key, source, date and outage cause, no content) once the review is enriched or gone; the review itself is
    // only ever updated in place.
    'VocProcessingStack/CategoryReprocessRole': {
      scope: ['ENRICH_PENDING', `WS#${ONE_WORKSPACE}#ENRICH_PENDING`],
      why: 'the re-enrich pass deletes a pending review\'s registry row once the review is enriched or gone',
    },
    // (8.00.00, W7b) The brief worker: the citation index rows of the reviews a rebuilt brief no longer cites (keys
    // and review ids, no content; lambda/shared/briefing_citations.py), the deployment's or one workspace's.
    'VocProcessingStack/BriefingWorkerBriefingRole': {
      scope: ['BRIEFCITE', 'WS#ws_??????????????????????????#BRIEFCITE'],
      why: 'a rebuilt brief\'s stale citation index rows (lambda/shared/brief_index_writes.py)',
    },
    [PROJECTS_API]: {
      scope: ['PRIORITIZATION', 'PRIORITIZATION_BALLOTS', 'VOTING_SESSION_ROW', `WS#${ONE_WORKSPACE}#PRIORITIZATION`,
        `WS#${ONE_WORKSPACE}#PRIORITIZATION_BALLOTS`, `WS#${ONE_WORKSPACE}#VOTING_SESSION_ROW`],
      why: 'a deleted Prioritization row with its ballots (since 8.00.00 in their own partition, and in the board\'s '
        + 'until scripts/projects/move_ballots.py moved them), and a closed vote\'s pointer (the deployment\'s or one '
        + 'workspace\'s)',
    },
    // E1: a workspace inbox's claim of its address (routing configuration, not customer data; EMAIL_INBOX#{local} /
    // META, lambda/shared/workspace_routing.py release_inbox, conditional on the row naming the workspace).
    [SETTINGS_API]: {
      scope: ['BRIEFSUB', INBOX_CLAIM_PARTITION],
      why: 'the morning-brief subscriber row when a user turns the brief off; a workspace inbox\'s claim, turned off',
    },
    // (E1: a deleted workspace's inbox claim, EMAIL_INBOX#{slug}, stays as its slug guard does; it routes nowhere.)
    [DELETE_ROLE]: WORKSPACE_DELETE,
  },
  ProjectsTable: {
    // (8.00.00, G148) on its partition families only (lib/stacks/api-projects-tables.ts, audited against the code by
    // lambda/api/test/test_projects_write_families.py), never the table's other rows (a global MCP token's).
    [PROJECTS_API]: {
      scope: [...PROJECTS_API_PROJECT_PARTITIONS].sort(byCodeUnit),
      why: 'workspace deletes: projects, personas, documents, revisions, comments, links, library items',
    },
    [PERSONA_GENERATOR]: { scope: WHOLE_TABLE, why: 'replace mode deletes the personas it replaces' },
    // A workspace's hard delete (7.28.00): its projects' partitions and document versions, its registry, and the
    // ids' claims. PROJECT_ID#* names no workspace in its key, so IAM reaches every claim: the code deletes only a
    // claim naming this workspace (release_project_claim's condition), of an id read from its own registry. Since
    // 7.37.00 also its series' comment partitions, its review links and their registry, and the links' routing rows:
    // DOCSHARE#* names no workspace either (a deployment's own link shares it), and the code deletes only a route
    // naming this workspace (release_share_route's condition), of an id read from its own registry. Since the entry
    // after 7.299.00 also its projects' voice session rows: VOICE#* names no workspace (the deployment's rows share
    // it), and the code deletes only a row naming this workspace and its project (release_workspace_session's
    // condition), named by a pointer in its own project partition. Since 8.00.00 (G111) also the MCP tokens and OAuth
    // grants acting in it: MCPGTOKEN is the deployment's one credentials partition (no workspace in its key), and the
    // code deletes a row only while it names this workspace (mcp_tokens.py release_tokens' condition), and a token's
    // creator pointer by the key that row gives.
    [DELETE_ROLE]: {
      scope: ['DOCSHARE#*', 'MCPGTOKEN', 'PROJECT_ID#*', 'VOICE#*', `WS#${ONE_WORKSPACE}#DCOMMENTS#*`,
        `WS#${ONE_WORKSPACE}#DOCSHARE#*`, `WS#${ONE_WORKSPACE}#DOCSHARE_IDS`,
        `WS#${ONE_WORKSPACE}#DOCUMENT_VERSIONS#PROJECT#*`,
        `WS#${ONE_WORKSPACE}#LIBRARY`, `WS#${ONE_WORKSPACE}#LIBRARY_CHUNKS#*`,
        `WS#${ONE_WORKSPACE}#PROJECT#*`, `WS#${ONE_WORKSPACE}#PROJECT_IDS`],
      why: 'a workspace\'s hard delete (decision 17): its projects, comments and review links, their registries, their '
        + 'id claims and link routes, its projects\' voice session rows, and (7.62.00) its Documents Library and the '
        + 'items\' passages, and (8.00.00) the MCP tokens and grants acting in it',
    },
    // 7.48.00 (3g-d): the review registries' backfill marker reset (lib/stacks/review-registries-marker.ts), on its
    // create and its delete. DOCSHARE_IDS also holds the deployment's link registry; IAM cannot pin the sort key, so
    // the call names the marker's (no customer data: the marker is a row of the backfill's own).
    'VocCoreStack/ReviewRegistriesMarkerResetCustomResourcePolicy': {
      scope: ['DOCSHARE_IDS'],
      why: 'the backfill marker\'s reset when a release that keeps the review registries is installed or removed',
    },
  },
  JobsTable: {
    [PROJECTS_API]: { scope: [...PROJECTS_API_JOB_PARTITIONS].sort(byCodeUnit), why: 'a project delete sweeps its job rows' },
    'VocApiStack/GlobalMcpTokensApiRole': { scope: ['MCPOAUTH#*'], why: 'consumes single-use OAuth relay rows' },
    [DELETE_ROLE]: { scope: [`WS#${ONE_WORKSPACE}#PROJECT#*`], why: 'a workspace\'s hard delete: its projects\' jobs' },
  },
  ParticipantsTable: {
    [ENGAGEMENT_API]: { scope: WHOLE_TABLE, why: 'list / person / project-link deletes and participant erasure' },
    // 7.558.00 (TENETS.md D5): a project's delete removes its links to lists and people (the projects API's own
    // inline policy, lib/stacks/api-projects-participant-links.ts), the deployment's and one workspace id's.
    'VocApiStack/ProjectsLambdaRole': {
      scope: ['PROJECT#*', `WS#${ONE_WORKSPACE}#PROJECT#*`],
      why: 'a project\'s delete: its links to lists and people',
    },
    // A workspace's hard delete: its projects' list links, and (7.31.00) its index of its people and lists and each
    // list, person and address guard it names (lambda/jobs/workspace_delete/sweeps.py `participants`), (7.448.00,
    // working) its engagement settings' one partition, WS#{ws}#SETTINGS (`participant_settings`), and (7.454.00,
    // working) each ask the index names, WS#{ws}#ASK#{id} (its META and recipients).
    // Since 7.480.00 (working) also its tokens' rows: TOKEN#* names no workspace (the deployment's tokens share it),
    // and the code deletes one only while it names this workspace (release_token's condition), of a hash its own
    // index lists.
    [DELETE_ROLE]: {
      scope: ['TOKEN#*', `WS#${ONE_WORKSPACE}#ASK#*`, `WS#${ONE_WORKSPACE}#EMAIL#*`, `WS#${ONE_WORKSPACE}#LIST#*`,
        `WS#${ONE_WORKSPACE}#PARTICIPANTS`, `WS#${ONE_WORKSPACE}#PERSON#*`, `WS#${ONE_WORKSPACE}#PROJECT#*`,
        `WS#${ONE_WORKSPACE}#SETTINGS`],
      why: 'a workspace\'s hard delete: its projects\' list links, its people, lists and asks, its engagement settings '
        + 'and (7.480.00) its tokens\' rows',
    },
    // 7.72.00 (projects 3g2): an erasure by email erases each participant its address names, the deployment's and one
    // workspace id's (lambda/shared/participants_erasure.py `erase_person`): the guard, the person's rows and
    // memberships, its project links and tokens, and a workspace guard's index row. A legal obligation (D5).
    [RETENTION_ROLE]: {
      scope: ['EMAIL#*', 'LIST#*', 'PERSON#*', 'PROJECT#*', 'TOKEN#*', `WS#${ONE_WORKSPACE}#EMAIL#*`,
        `WS#${ONE_WORKSPACE}#LIST#*`, `WS#${ONE_WORKSPACE}#PARTICIPANTS`, `WS#${ONE_WORKSPACE}#PERSON#*`,
        `WS#${ONE_WORKSPACE}#PROJECT#*`],
      why: 'an erasure by email erases the participants its address names, in the deployment and in each workspace',
    },
  },
  FeatureRequestsTable: {
    [ENGAGEMENT_API]: { scope: WHOLE_TABLE, why: 'board, request and +1 deletes' },
    [RETENTION_ROLE]: {
      scope: ['FR#*', `WS#ws_${'?'.repeat(26)}#FR#*`],
      why: 'an erasure by email re-keys the erased +1 (its id derives from the email), the deployment\'s or a workspace\'s',
    },
    // A workspace's hard delete: its feedback boards, slug guards, seed marker and requests, one workspace's
    // partitions only (lambda/jobs/workspace_delete/sweeps.py `feedback_boards`).
    [DELETE_ROLE]: WORKSPACE_DELETE,
  },
  ConversationsTable: {
    'VocApiStack/ChatLambdaRole': { scope: WHOLE_TABLE, why: 'DELETE /chat/conversations/{id} (the caller\'s own)' },
    // A workspace's hard delete: its list of conversation owners and each owner's WS#{one id}#USER#{sub}, never the
    // deployment's USER#{sub} (lambda/jobs/workspace_delete/sweeps.py `conversations`).
    [DELETE_ROLE]: {
      scope: [`WS#${ONE_WORKSPACE}#CONVERSANTS`, `WS#${ONE_WORKSPACE}#USER#*`],
      why: 'a workspace\'s hard delete (decision 17): its members\' conversations there and their owner list',
    },
    // (8.00.00, W7b) An erasure by email: the erased person's own conversations, theirs in every workspace and their
    // row in a workspace's owner list (lambda/jobs/retention/person_own_data.py; the code reaches only the subs the
    // directory resolves for the address, verified and exact).
    [RETENTION_ROLE]: PERSON_OWN_ROWS,
  },
  // Memory forgets by tombstone and agents archive (8.00.00: a workspace's archived one may be deleted for good, below);
  // a workspace's hard delete removes a workspace's memory, and (8.00.00,
  // W7b) an erasure by email the erased person's own personal memories (person_own_data.py).
  MemoryTable: {
    [DELETE_ROLE]: WORKSPACE_DELETE,
    [RETENTION_ROLE]: PERSON_OWN_ROWS,
  },
  // A workspace's hard delete (7.80.00, lambda/jobs/workspace_delete/sweeps.py `agents`): its agents registry and the
  // agents', workflows', runs' and (3g3-c) engineering settings' partitions it names, never the deployment's agents,
  // plans or engineering rows; and (W6, 7.617.00, `agents_on`) the heartbeat's registry row of the workspace in
  // AGENTS_ON, which names no workspace's partition: the code deletes it only while it names this workspace; and (W6b,
  // `plans`) the plans its registry lists, PLAN#*, outside every workspace's partitions: the code deletes a plan's rows
  // only once its META names this workspace (lambda/shared/plans_store.py workspace_plan); and (8.00.00, with the
  // engineering agents, `engineering_agents`) the workspace's own engineering families keyed outside `WS#{id}#`, since
  // W7d with its Kiro key's models listings (KIRO_LISTING#<id>; the deployment's KIRO_LISTING#engineering stays).
  AgentsTable: {
    [DELETE_ROLE]: {
      scope: ['AGENTS_ON', `CONNECTIONS#${ONE_WORKSPACE}`, `CONNECTIONS#${ONE_WORKSPACE}#CI#*`,
        `CONNECTIONS#${ONE_WORKSPACE}#SETUP`, `ISSUE_RUN#${ONE_WORKSPACE}`, `ISSUE_TRIAGE#${ONE_WORKSPACE}`,
        `KIRO_LISTING#${ONE_WORKSPACE}`, 'PLAN#*', `WS#${ONE_WORKSPACE}#AGENT#*`, `WS#${ONE_WORKSPACE}#AGENT_REGISTRY`, `WS#${ONE_WORKSPACE}#PLAN#*`, `WS#${ONE_WORKSPACE}#RUN#*`,
        `WS#${ONE_WORKSPACE}#SETTINGS#engineering`, `WS#${ONE_WORKSPACE}#SETTINGS#engineering_setup`,
        `WS#${ONE_WORKSPACE}#WORKFLOW#*`],
      why: 'a workspace\'s hard delete (decision 17): its agents, their history, workflows and runs, its engineering settings, their registry, (W6) its row of the heartbeat\'s registry, (W6b) the plans approved in it, and (8.00.00) its engineering connections, issue claims and triage, and (W7d) its Kiro key\'s models listings',
    },
    // (8.00.00, G69) an erasure by email: the approver's plan cap row (a count, no content), after its tombstone.
    [RETENTION_ROLE]: { scope: ['PLANCAP#*'], why: 'an erasure by email deletes the person\'s plan cap row (lambda/jobs/retention/plan_approvers.py)' },
    // (8.00.00, G118) DELETE /agents/{id}?permanent=true and DELETE /workflows/{id}?permanent=true: a workspace's
    // archived agent (its run journals and history) or workflow (its revisions), recorded first in the workspace's
    // audit; one workspace id's partitions only, never its registry or the deployment's agents (lambda/shared/
    // agents_delete.py, lib/stacks/api-agents-delete.ts).
    'VocApiStack/AgentsLambdaRole': {
      scope: [`WS#${ONE_WORKSPACE}#AGENT#*`, `WS#${ONE_WORKSPACE}#RUN#*`, `WS#${ONE_WORKSPACE}#WORKFLOW#*`],
      why: 'a workspace admin\'s delete for good of an archived agent or workflow of that workspace, recorded first',
    },
  },
  RadarTable: {
    [RETENTION_ROLE]: { scope: WHOLE_TABLE, why: 'erasure and retention reach Radar reviews and their dedupe markers (docs/radar.md)' },
    // A workspace's hard delete: its Radar rows (settings, scan rows, the partitions its owner list names), one
    // workspace's partitions only.
    [DELETE_ROLE]: WORKSPACE_DELETE,
  },
  // The multi-workspace control plane (docs/multi-workspace.md). Membership rows are access configuration, not
  // customer data (D5 covers feedback and raw items); a removal is audited first (AUDIT#WS#, under the audit-row
  // guard). IAM pins the partition, not the sort key: `WS#*` also reaches META, which only the code keeps out
  // (lambda/shared/workspace_members.py; its tests pin the keys it deletes); SLUG#, WORKSPACES and AUDIT# stay out.
  // Workspace delete was settled by decision 17 (phase 4d-2, its role below). The users API deletes a deleted user's memberships
  // (6.11.00, lambda/shared/workspace_members.py remove_user_memberships), each audited first, in the same scope.
  WorkspacesTable: {
    'VocApiStack/WorkspacesLambdaRole': {
      scope: ['PLUGIN#*', 'WORKSPACES', 'USER#*', 'WS#*'],
      why: 'membership removal (MEMBER# and USER# rows only), a disabled plugin\'s PLUGIN# row and a renamed workspace\'s '
        + 'old listing row (moved to its new sort key, 7.40.00): configuration',
    },
    'VocApiStack/UsersLambdaRole': {
      scope: ['USER#*', 'WS#*'], why: 'a deleted user\'s memberships: their MEMBER# and USER# rows only, before the account goes',
    },
    // A workspace form's lookup row (routing configuration, not customer data; lambda/shared/workspace_routing.py
    // release_lookup, conditional on the row naming the workspace): removed with the form it routes to.
    'VocApiStack/FeedbackFormLambdaRole': { scope: ['FORM#*'], why: 'a deleted workspace form\'s FORM#{id} lookup row' },
    // A workspace's hard delete: its own partition (META last, only while deleting; MEMBER# and the rest), its
    // members' USER# rows, its forms' FORM# rows and the listing row only where they name it, its PLUGIN# rows; its
    // AUDIT#WS# trail and slug guard stay (shared/ws_repo.py WorkspaceControlRows builds each key, tested), but for
    // the `default` slug's guard, which M4's discard of the migration's default releases (the owner, 2026-12-09).
    [DELETE_ROLE]: {
      scope: ['FORM#*', 'PLUGIN#*', 'SLUG#default', 'USER#*', 'WORKSPACES', `WS#${ONE_WORKSPACE}`],
      why: 'a workspace\'s hard delete (decision 17): its control-plane rows, never its audit trail; a discard\'s '
        + 'release of the default slug\'s guard',
    },
    // A trial workspace's end (7.71.00, lib/stacks/trial-expiry.ts): it deletes nothing but this; a plugin's disable IS
    // the delete of its enable row (present = enabled), the key the existing route deletes. Configuration, not data.
    [TRIAL_EXPIRY_ROLE]: { scope: ['PLUGIN#*'], why: 'a paused trial\'s plugins: the existing disable of their PLUGIN# rows' },
  },
};

const DYNAMO_WRITE = /^dynamodb:(PutItem|UpdateItem|DeleteItem|BatchWriteItem|PartiQL(Insert|Update|Delete)|\*)$/;

/**
 * Who may write voc-workspaces, and where: the workspaces API alone, in the partitions a workspace's creation writes
 * (lambda/shared/platform_workspaces.py: `SLUG#`, `WS#`, `USER#`, the `WORKSPACES` listing, `AUDIT#WS#`), its entry
 * audit rows and a membership's add, role change and removal (lambda/shared/workspace_members.py: `WS#` / `MEMBER#`,
 * `USER#`, `AUDIT#WS#`); its only delete is the removal's (TABLE_DELETERS above). Since 6.11.00 two more: the users
 * API, for a deleted user's memberships (puts their `AUDIT#WS#` rows, deletes their `MEMBER#` and `USER#` rows), and
 * voc-retention, for an erasure by email (updates `email` and `name` only, under `WS#`: lambda/jobs/retention/members.py).
 */
const WORKSPACE_WRITERS: Readonly<Record<string, Scope>> = {
  // Since 4d-2 also a hard delete's request, cancel and resume: its job row (WSDELETE), the platform's audit rows
  // (AUDIT#workspace-deletes), and META's and the listing row's status (lib/stacks/api-workspace-delete.ts: on
  // `WS#{one id}` exactly).
  // (8.00.00, G139) and a platform route's write audit row, the deployment's AUDIT#write#<day> (lambda/shared/write_audit.py).
  'VocApiStack/WorkspacesLambdaRole': ['AUDIT#WS#*', 'AUDIT#workspace-deletes', 'AUDIT#write#*', 'PLUGIN#*', 'SLUG#*',
    'USER#*', 'WORKSPACES', 'WS#*', `WS#${ONE_WORKSPACE}`, 'WSDELETE'],
  // The hard delete itself: its job row, its completed audit row, the slug guard's deleted_at (a discard's release of
  // the default's guard), the control rows.
  [DELETE_ROLE]: ['AUDIT#workspace-deletes', 'FORM#*', 'PLUGIN#*', 'SLUG#*', 'SLUG#default', 'USER#*', 'WORKSPACES',
    `WS#${ONE_WORKSPACE}`, 'WSDELETE'],
  'VocApiStack/UsersLambdaRole': ['AUDIT#WS#*', 'USER#*', 'WS#*'],
  // With the hard delete on, the feedback processor counts the messages it drops for a deleting workspace on that
  // workspace's drop counter, `WS#{one id}` / `WSDELETE_DROPS` (UpdateItem of `dropped` alone, never a job row:
  // lambda/shared/workspace_deletes.py count_dropped).
  'VocProcessingStack/ProcessingLambdaRole': [`WS#${ONE_WORKSPACE}`],
  // A platform admin's entry into a workspace from a domain API: the stack's one workspace-resolution policy, attached
  // to each domain API's role that resolves (lib/utils/workspace-resolution-grants.ts): the settings API, and since
  // 7.04.00 the metrics API, the feedback edits and the integrations and scrapers APIs.
  'VocApiStack/WorkspaceResolutionPolicy': ['AUDIT#WS#*'],
  // voc-retention's de-identification of a membership row (email and name only), in its reads policy since 7.84.00.
  [RETENTION_READS]: ['WS#*'],
  // (8.00.00) and a workspace erasure job's review lists, a new row's put in that one workspace id's own audit
  // partition (lambda/jobs/retention/review_lists.py; lib/stacks/retention-worker.ts ONE_WORKSPACE_AUDIT_PARTITION).
  [RETENTION_ROLE]: [`AUDIT#WS#${ONE_WORKSPACE}`],
  // 7.539.00: and of default's saved review link rows (`link` only, while M3's freeze stands), in its migration policy;
  // (8.00.00, G104) and a +1 delete record's workspace copy, its id replaced (lambda/jobs/retention/support_audit_ids.py).
  'VocProcessingStack/RetentionWorkerRetentionMigrationPolicy': [`AUDIT#WS#${ONE_WORKSPACE}`, `WS#${ONE_WORKSPACE}`],
  // The feedback forms (7.06.00): a workspace form's lookup row (put on create, deleted with the form); its entry and
  // form_deleted audit rows go through the workspace-resolution policy above.
  'VocApiStack/FeedbackFormLambdaRole': ['FORM#*'],
  // A workspace prototype's pin form lookup row (3h-S7, lib/stacks/api-projects-lambda.ts): a conditional put of a new
  // `FORM#pf_<16 hex>` row by the projects API's own policy (VocCoreStack's since 8.00.00, the table's stack, off
  // VocApiStack's resource budget); routing configuration, deleted only by a workspace's hard delete (its DeleteRole's
  // `FORM#*`, above).
  'VocCoreStack/PinFormLookupPolicy': [`FORM#pf_${'?'.repeat(16)}`],
  // The ballots API (8.00.00): a workspace's room vote opened or closed, its one audit row (lambda/shared/write_audit.py).
  'VocApiStack/BallotsLambdaRole': ['AUDIT#WS#*'],
  // A trial's end (7.71.00): its trial_paused and plugin_disabled audit rows, the `trial` map of META and the listing
  // row (attribute-limited), and a paused plugin's PLUGIN# row (its existing disable).
  [TRIAL_EXPIRY_ROLE]: ['AUDIT#WS#*', 'PLUGIN#*', 'WORKSPACES', 'WS#*'],
  // (8.00.00, G18) A workspace's delete record copied into its own audit, a new row's put only
  // (lambda/shared/delete_audit.py workspace_twin): the chat API's (a conversation) and the persona generator's (the
  // personas a replace regeneration removes).
  'VocApiStack/ChatLambdaRole': ['AUDIT#WS#*'],
  'VocApiStack/PersonaGeneratorRole': ['AUDIT#WS#*'],
  // (8.00.00, G139) A signed-in write of the MCP tokens API inside a workspace: its write audit row, a new row's put.
  'VocApiStack/GlobalMcpTokensApiRole': ['AUDIT#WS#*'],
  // (8.00.00, G114) The days of the stream records the aggregator skips for a workspace that is not active, and the
  // daily rebuild after a cancelled delete, which takes those days out and moves the job row's `counters_rebuild`: the
  // delete rows' partition alone, their attributes alone (lambda/shared/stale_counter_days.py,
  // lambda/jobs/aggregates_check/after_cancel.py). Neither deletes anything.
  'VocProcessingStack/AggregatorLambdaRole': ['WSDELETE'],
  'VocProcessingStack/AggregatesRebuildWorkerAggregatesRebuildRole': ['WSDELETE'],
  // (8.00.00, G118) A workspace's agent or workflow deleted for good: its record in the workspace's own audit, a new
  // row's put only, before the delete (lambda/shared/agents_delete.py).
  'VocApiStack/AgentsLambdaRole': ['AUDIT#WS#*'],
};

/** A sample object key per customer / workspace prefix of the raw bucket, matched against each grant's ARN glob. */
const RAW_BUCKET_PREFIXES: Readonly<Record<string, readonly string[]>> = {
  'raw/': [
    'raw/webscraper/2026/01/01/abc/0123456789abcdef.json', 'raw/csv_upload/2026/01/01/u.json',
    // The boards' opt-in raw copies (lambda/shared/feature_requests_raw.py): an erasure by email reaches them.
    'raw/feature_requests/2026/01/01/fr_0123456789ab/0123456789abcdef.json',
  ],
  // The kept Silver versions of an edited item (lambda/shared/silver_provenance.py): copies of customer data.
  'silver/': ['silver/webscraper/abc/20260101T000000000000Z-0a0b0c0d.json'],
  // A tenant workspace's bronze and Silver history (docs/multi-workspace.md): its copies of customer data.
  // (8.00.00, G91) and its S3 import originals: one file holds many people's rows.
  'ws/*/raw/': ['ws/ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8/raw/webscraper/2026/01/01/abc/0123456789abcdef.json',
    'ws/ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8/raw/s3_import/2026/01/01/surveys/0123456789abcdef.csv'],
  'ws/*/silver/': ['ws/ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8/silver/webscraper/abc/20260101T000000000000Z-0a0b0c0d.json'],
  // A workspace's export (docs/multi-workspace.md "Export and delete"): a derived copy of its feedback and members.
  'ws/*/exports/': ['ws/ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8/exports/ex_01JC3Q8ZK6V7W9X2Y4A5B6C7D8/workspace-export.zip',
    'ws/ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8/exports/ex_01JC3Q8ZK6V7W9X2Y4A5B6C7D8/work/cd-0'],
  'avatars/': ['avatars/persona_1_abc.png'],
  // A workspace's persona avatars (3h-S6).
  'ws/*/avatars/': ['ws/ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8/avatars/persona_1/abc.png'],
  'prototypes/': ['prototypes/proj_1/doc_1.html'],
  'projects/*/product_docs/': ['projects/proj_1/product_docs/raw/doc.pdf', 'projects/proj_1/product_docs/extracted/doc.txt'],
  'company-context/': [
    'company-context/design/icons_abc.svg', 'company-context/design/logo_preview_abc.png', 'company-context/brief.md',
  ],
  'memory-imports/': ['memory-imports/imp_1.json'],
  // The Documents Library (7.62.00): an uploaded original and its extracted text, the deployment's and a workspace's.
  'library/': ['library/lib_20261101000000_0000a001/original', 'library/lib_20261101000000_0000a001/extracted'],
  'ws/*/library/': ['ws/ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8/library/lib_20261101000000_0000a001/original'],
  // A workspace's prototypes (3h-S7, 7.355.00): a version's HTML and a draft's, under ws/{one id}/prototypes/.
  'ws/*/prototypes/': ['ws/ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8/prototypes/proj_1/doc_1.html',
    'ws/ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8/prototypes/proj_1/drafts/job_1.html'],
  // (8.00.00, G210) The quarantine: a redact source's message kept before its drop (lambda/shared/quarantine.py), the
  // deployment's and a workspace's: a copy of a review.
  'quarantine/': ['quarantine/webscraper/2026/01/01/abc/0123456789abcdef.json'],
  'ws/*/quarantine/': ['ws/ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8/quarantine/webscraper/2026/01/01/abc/0123456789abcdef.json'],
};

/** Prefix → who may delete objects there (any S3 delete action, versions included). */
const RAW_BUCKET_DELETERS: Readonly<Record<string, Readonly<Record<string, string>>>> = {
  'raw/': { [RETENTION_ROLE]: 'erasure requests and declared retention limits (never the whole-upload archives)' },
  'silver/': { [RETENTION_ROLE]: 'every kept version of an erased or expired item, and a whole-source sweep; and '
    + '(8.00.00) the old versions of a pending window\'s versions once their redacted copies are kept' },
  // D5: an erasure by email and a retention window are legal obligations that reach every copy, a workspace's
  // included (the deployment's erasure, the deployment's source profiles a workspace's items are processed under; a
  // whole-source erasure never deletes there, in code: lambda/shared/retention.py `reaches_workspaces`).
  'ws/*/raw/': {
    [RETENTION_ROLE]: 'an erasure by email or a retention window reaches every raw version of a workspace\'s matching item',
    // (8.00.00, G91, the owner's answer of 2026-12-28) assumable by voc-retention alone, whose own role may not delete
    // the originals (DenyWorkspaceImportOriginalDeletes): lib/stacks/retention-import-rewrite.ts.
    'VocProcessingStack/RetentionWorkerImportRewriteRole': 'an erasure by a value rewrites a workspace\'s S3 import '
      + 'original without the erased records: the new version put, every old version deleted, after its tombstone',
    [DELETE_ROLE]: 'a workspace\'s hard delete (decision 17): every version under ws/{one id}/, after the items\' tombstones',
  },
  'ws/*/silver/': {
    [RETENTION_ROLE]: 'an erasure by email or a retention window reaches every kept version of a workspace\'s matching '
      + 'item; and (8.00.00) a pending window\'s old versions once their redacted copies are kept',
    [DELETE_ROLE]: 'a workspace\'s hard delete (decision 17): every version under ws/{one id}/',
  },
  // D5: an export is a derived copy. The export job deletes only its own work objects (never a zip), when its row says
  // it may not go on (an erasure marked it erased): the rest expires by its tag.
  'ws/*/exports/': {
    [RETENTION_ROLE]: 'an erasure that reached a workspace deletes every version of its exports',
    'VocProcessingStack/WorkspaceExportWorkerExportRole': 'an export that may not go on deletes the work objects it wrote',
    [DELETE_ROLE]: 'a workspace\'s hard delete (decision 17): its exports go with it',
  },
  'avatars/': {
    [PROJECTS_API]: 'project / persona deletes and superseded avatars',
    [PERSONA_GENERATOR]: 'the avatars of the personas a replace removes',
  },
  'ws/*/avatars/': {
    [PROJECTS_API]: 'a workspace\'s project / persona deletes and superseded avatars (3h-S6)',
    [PERSONA_GENERATOR]: 'the avatars of the personas a replace in a workspace removes (3h-S6)',
    [DELETE_ROLE]: 'a workspace\'s hard delete (decision 17): every version under ws/{one id}/',
  },
  'prototypes/': { [PROJECTS_API]: 'document and project deletes' },
  'projects/*/product_docs/': {
    [PROJECTS_API]: 'product-doc and project deletes',
    // 7.38.00: only `extracted/*` (its own output), only the version it just put, and only when the record was
    // deleted while it was being put (the document's delete had already swept it): never an upload.
    'VocCoreStack/ProductDocExtractorLambdaServiceRole': 'its own extracted text, of a record deleted mid-extraction',
  },
  'company-context/': { [SETTINGS_API]: 'the design-capture previews (icons_*, logo_preview_*) it replaces' },
  'memory-imports/': {},
  'library/': { [PROJECTS_API]: 'a library item\'s delete, by an admin or its uploader: every version of its objects' },
  'ws/*/library/': {
    [PROJECTS_API]: 'a workspace library item\'s delete, by its admin or its uploader: every version of its objects',
    [DELETE_ROLE]: 'a workspace\'s hard delete (decision 17): every version under ws/{one id}/',
  },
  'ws/*/prototypes/': {
    [PROJECTS_API]: 'a workspace prototype\'s and its project\'s deletes (3h-S7): every version of its objects',
    [DELETE_ROLE]: 'a workspace\'s hard delete (decision 17): every version under ws/{one id}/',
  },
  // D5: only voc-retention, for the legal obligations that reach the review it copies (lambda/jobs/retention/quarantine.py).
  'quarantine/': { [RETENTION_ROLE]: 'a retention window or an erasure that reaches a quarantined message' },
  'ws/*/quarantine/': {
    [RETENTION_ROLE]: 'a retention window or an erasure that reaches a workspace\'s quarantined message',
    [DELETE_ROLE]: 'a workspace\'s hard delete (decision 17): every version under ws/{one id}/',
  },
};

const LeadingKeysSchema = z.object({
  'ForAllValues:StringLike': z.object({ 'dynamodb:LeadingKeys': z.array(z.string()) }).optional(),
  // StringEquals may also name the attributes an update may touch (dynamodb:Attributes): not a key scope.
  'ForAllValues:StringEquals': z.object({
    'dynamodb:LeadingKeys': z.array(z.string()).optional(), 'dynamodb:Attributes': z.array(z.string()).optional(),
  }).optional(),
});

interface Grant { role: string; managed: boolean; actions: string[]; resource: string; condition: unknown }

const DYNAMO_DELETE = /^dynamodb:(DeleteItem|BatchWriteItem|PartiQLDelete|\*)$/;
const S3_DELETE = /^s3:(Delete.*|\*)$/;

/** `<Stack>/<RoleId>` for a CDK default policy logical id (`<RoleId>DefaultPolicy<hash>`), one CDK split off it
 *  (`<RoleId>OverflowPolicy<n><hash>`) or (8.00.00) a second inline policy of the role's own
 *  (`<RoleId>ObjectWritesPolicy<hash>`, lib/stacks/retention-object-writes.ts), `<Stack>/<PolicyId>` for a
 *  customer-managed policy's (`<PolicyId><hash>`). */
function roleOf(stack: string, policyId: string): string {
  return `${stack}/${policyId.replace(/(?:DefaultPolicy|OverflowPolicy\d+|ObjectWritesPolicy)?[0-9A-F]{8}$/, '')}`;
}

// With the hard delete on (-c workspaceHardDelete=true, lib/utils/workspace-hard-delete.ts): every role that can
// delete when a deployment turns it on. Off (the default), its job and grants are not built at all
// (workspace-delete-worker.test.ts, api-workspace-delete.test.ts).
const synthed = synthApp({}, undefined, HARD_DELETE_BUILD);
afterAll(cleanupAssemblyDirs);

/** Every Allow statement of one stack's template, by the role (or managed policy) that holds it. */
function templateGrants(stack: string, template: unknown): Grant[] {
  const { Resources } = TemplateResourcesSchema.parse(template);
  return Object.entries(Resources).flatMap(([id, resource]) => {
    const policy = IamAnyPolicySchema.safeParse(resource);
    if (!policy.success) return [];
    // A managed policy is judged under its own id: no table or bucket delete may live in one.
    return policy.data.Properties.PolicyDocument.Statement
      .filter((statement) => (statement.Effect ?? 'Allow') === 'Allow')
      .map((statement) => ({
        role: roleOf(stack, id),
        managed: policy.data.Type === 'AWS::IAM::ManagedPolicy',
        actions: [statement.Action].flat(),
        resource: JSON.stringify(statement.Resource),
        condition: statement.Condition,
      }));
  });
}

function allowGrants(): Grant[] {
  return synthed.stackNames.flatMap((stack) => templateGrants(stack, synthed.template(stack)));
}

// Parsed once: every case filters the same statements.
const grants = allowGrants();

/** The LeadingKeys patterns a statement is pinned to; `WHOLE_TABLE` when it has no condition. */
function scopeOf(grant: Grant): Scope {
  if (grant.condition === undefined) return WHOLE_TABLE;
  const parsed = LeadingKeysSchema.parse(grant.condition);
  const keys = parsed['ForAllValues:StringLike']?.['dynamodb:LeadingKeys']
    ?? parsed['ForAllValues:StringEquals']?.['dynamodb:LeadingKeys'];
  if (keys === undefined) throw new Error(`${grant.role}: a delete with a condition that is not LeadingKeys`);
  return [...keys].sort(byCodeUnit);
}

/** Matches the table itself (`<table>` / `<table>/index/...`) by its logical id in a GetAtt or an import. */
const onTable = (table: string) => (grant: Grant) => new RegExp(`${table}[0-9A-F]{8}`).test(grant.resource);

/** Two scopes of one role together: the whole table wins over any key list. */
const unionOf = (a: Scope, b: Scope): Scope => (a.includes(ALL) || b.includes(ALL)
  ? WHOLE_TABLE : [...new Set([...a, ...b])].sort(byCodeUnit));

function tableDeleters(table: string): Record<string, Scope> {
  const out: Record<string, Scope> = {};
  for (const grant of grants.filter(onTable(table)).filter((g) => g.actions.some((a) => DYNAMO_DELETE.test(a)))) {
    out[grant.role] = unionOf(out[grant.role] ?? [], scopeOf(grant));
  }
  return out;
}

/** The object-key globs a raw-bucket statement names (`/*` = the whole bucket). */
function rawBucketGlobs(grant: Grant): string[] {
  if (!grant.resource.includes('RawDataBucket')) return [];
  return [...grant.resource.matchAll(/"\/([^"]*)"/g)].flatMap((match) => match[1] ?? []);
}

/** IAM's ARN globbing: `*` any run of characters (`/` included), `?` exactly one (the workspace id patterns). */
const globMatches = (glob: string, key: string): boolean =>
  new RegExp(`^${[...glob].map((char) => {
    if (char === '*') return '.*';
    if (char === '?') return '.';
    return char.replace(/[.+^${}()|[\]\\]/g, '\\$&');
  }).join('')}$`).test(key);

function prefixDeleters(prefix: string): string[] {
  const samples = RAW_BUCKET_PREFIXES[prefix] ?? [];
  return [...new Set(grants
    .filter((grant) => grant.actions.some((action) => S3_DELETE.test(action)))
    .filter((grant) => rawBucketGlobs(grant).some((glob) => samples.some((key) => globMatches(glob, key))))
    .map((grant) => grant.role))].sort(byCodeUnit);
}

describe('customer-data, workspace and audit deletes across every stack', () => {
  it('names every table and prefix it guards', () => {
    expect(Object.keys(TABLE_DELETERS).sort(byCodeUnit)).toStrictEqual([
      'AgentsTable', 'AggregatesTable', 'ConversationsTable', 'FeatureRequestsTable', 'FeedbackTable', 'JobsTable',
      'MemoryTable', 'ParticipantsTable', 'ProjectsTable', 'RadarTable', 'WorkspacesTable',
    ]);
    expect(Object.keys(RAW_BUCKET_DELETERS)).toStrictEqual(Object.keys(RAW_BUCKET_PREFIXES));
  });

  it.each(Object.entries(TABLE_DELETERS))('%s: exactly the allowlisted roles delete, each in its scope', (table, allowed) => {
    const expected = Object.fromEntries(Object.entries(allowed).map(([role, deleter]) =>
      [role, [...deleter.scope].sort(byCodeUnit)]));
    expect(tableDeleters(table)).toStrictEqual(expected);
  });

  // The order docs/multi-workspace.md (Control plane) asked for, held by a test rather than prose: no role could write
  // a workspace (META) or a membership (MEMBER#, USER#) before the users-API safeguards for platform-admins (6.08.00)
  // and the live platform-admin check on entering a workspace (6.09.00, lambda/shared/workspace.py). Both landed; the
  // change that creates workspaces (6.09.00) is the one that widened WORKSPACE_WRITERS; the members routes (6.10.00)
  // write within the same partitions (role updates and removals in `USER#*` and `WS#*`); 6.11.00 adds the users API (a
  // deleted user's memberships) and voc-retention (an erasure by email's de-identification); the workspace-resolution
  // policy of the domain APIs that act in a workspace (the settings API first), the entry audit row of a platform admin
  // (`AUDIT#WS#*`, a new row only). A new writer or partition is a decision recorded here.
  it('voc-workspaces: only the workspaces and users APIs, the domain APIs\' resolution and voc-retention write, each in its partitions', () => {
    const writers: Record<string, Scope> = {};
    for (const grant of grants.filter(onTable('WorkspacesTable')).filter((g) => g.actions.some((a) => DYNAMO_WRITE.test(a)))) {
      writers[grant.role] = unionOf(writers[grant.role] ?? [], scopeOf(grant));
    }
    expect(writers).toStrictEqual(WORKSPACE_WRITERS);
  });

  // A workspace's category reprocess walks voc-feedback's gsi1-by-date day partitions instead of a Scan (7.94.00,
  // lambda/shared/reprocess_slices.py `walk_days` / `read_day_page`). It finds every review only because a review's
  // gsi1pk day is the day it was processed, stamped by the processor's first put alone and never rewritten after
  // (the Python half: lambda/shared/test/test_feedback_day_index_writers.py). Any role that could put a whole item
  // could file a review under another day, or before the workspace existed, and the walk would miss it. So the
  // processor's role is the only one that may put an item there; BatchWriteItem (which can put) only where it deletes
  // (TABLE_DELETERS above: the workspace delete's own partitions, after its tombstones; its code sends no PutRequest).
  it('voc-feedback: only the processor puts an item (the reprocess day walk rests on it)', () => {
    const FEEDBACK_PUT = /^dynamodb:(PutItem|BatchWriteItem|PartiQLInsert|\*)$/;
    const putters: Record<string, string[]> = {};
    for (const grant of grants.filter(onTable('FeedbackTable'))) {
      for (const action of grant.actions.filter((a) => FEEDBACK_PUT.test(a))) {
        putters[grant.role] = [...new Set([...(putters[grant.role] ?? []), action])].sort(byCodeUnit);
      }
    }
    expect(putters, 'a new put on voc-feedback can file a review under a day the reprocess walk '
      + '(lambda/shared/reprocess_slices.py walk_days) never reads: keep gsi1pk the processing day, or the walk Scans')
      .toStrictEqual({
        'VocProcessingStack/ProcessingLambdaRole': ['dynamodb:PutItem'],
        [DELETE_ROLE]: ['dynamodb:BatchWriteItem'],
      });
  });

  it.each(Object.entries(RAW_BUCKET_DELETERS))('raw bucket %s: exactly the allowlisted roles delete', (prefix, allowed) => {
    expect(prefixDeleters(prefix)).toStrictEqual(Object.keys(allowed).sort(byCodeUnit));
  });

  it('voc-retention deletes only under raw/ and silver/, each workspace\'s raw/, silver/ and exports/, the quarantine (8.00.00) and (with the voice personas, on by default) the voice scratch, never bucket-wide', () => {
    const rawDeletes = grants.filter((g) => g.role === RETENTION_ROLE && g.actions.some((a) => S3_DELETE.test(a)));
    // One workspace id per pattern (`ws_` + 26 `?`): `ws/*/raw/*` would also reach `ws/{ws}/silver/raw/…`.
    const ws = `ws/ws_${'?'.repeat(26)}`;
    // A voice session's transient files, the deployment's and a workspace's (retention-voice-scratch.ts: an erasure
    // deletes every version of a session whose evidence cites what it erased; the bucket expires them after 2 days).
    expect(rawDeletes.flatMap(rawBucketGlobs).sort(byCodeUnit)).toStrictEqual(
      ['raw/*', 'silver/*', `${ws}/raw/*`, `${ws}/silver/*`, `${ws}/exports/*`, 'scratch/voice/*',
        `${ws}/scratch/voice/*`, 'quarantine/*', `${ws}/quarantine/*`].sort(byCodeUnit));
  });

  it('voc-retention reaches the feedback boards to de-identify and re-key (reads, UpdateItem, Put/Delete under FR#*)', () => {
    const onBoards = grants.filter((g) => g.role === RETENTION_ROLE || g.role === RETENTION_READS)
      .filter(onTable('FeatureRequestsTable'));
    expect([...new Set(onBoards.flatMap((g) => g.actions))].sort(byCodeUnit)).toStrictEqual([
      'dynamodb:DeleteItem', 'dynamodb:GetItem', 'dynamodb:PutItem', 'dynamodb:Query', 'dynamodb:Scan',
      'dynamodb:UpdateItem',
    ]);
  });

  it('voc-retention reaches voc-workspaces to de-identify only (Scan, UpdateItem of email and name under WS#*), and to put a workspace job\'s review lists', () => {
    // (8.00.00: the listing's Query in its listings policy, beside the walk by id)
    const listings = 'VocProcessingStack/RetentionWorkerRetentionListingsPolicy';
    const onWorkspaces = grants.filter((g) => g.role === RETENTION_ROLE || g.role === RETENTION_READS || g.role === listings)
      .filter(onTable('WorkspacesTable'));
    // GetItem: a META's status only (grantWorkspaceStatusRead), before an erasure takes a workspace's export lock.
    // Query: the WORKSPACES listing only (7.43.00: an erasure by email walks every listed workspace's projects).
    // PutItem (8.00.00): a workspace erasure job's review lists, in that one workspace id's own audit partition only.
    expect([...new Set(onWorkspaces.flatMap((g) => g.actions))].sort(byCodeUnit))
      .toStrictEqual(['dynamodb:GetItem', 'dynamodb:PutItem', 'dynamodb:Query', 'dynamodb:Scan', 'dynamodb:UpdateItem']);
    expect(onWorkspaces.filter((g) => g.actions.includes('dynamodb:PutItem')).map(scopeOf))
      .toStrictEqual([[`AUDIT#WS#${ONE_WORKSPACE}`]]);
    const update = onWorkspaces.find((g) => g.actions.includes('dynamodb:UpdateItem'));
    expect(update?.condition).toStrictEqual({
      'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': ['WS#*'] },
      'ForAllValues:StringEquals': { 'dynamodb:Attributes': ['email', 'name', 'pk', 'sk'] },
      // 7.48.00: it asks for no returned values, so it cannot read a membership row back.
      StringEqualsIfExists: { 'dynamodb:ReturnValues': ['NONE'] },
    });
  });

  it('voc-retention reaches voc-participants only through the participant erasure\'s calls, each on its partitions', () => {
    const walks = 'VocProcessingStack/RetentionWorkerRetentionWalksPolicy';
    const onParticipants = grants.filter((g) => g.role === RETENTION_ROLE || g.role === walks || g.role === RETENTION_READS)
      .filter(onTable('ParticipantsTable'));
    // 7.72.00 (projects 3g2): no Scan, every statement pinned by LeadingKeys (lib/stacks/retention-worker.ts); the
    // index reads are the people index's Query, in the walks' policy, which holds no write, and the asks' listing's, in
    // the reads policy.
    expect([...new Set(onParticipants.flatMap((g) => g.actions))].sort(byCodeUnit)).toStrictEqual([
      'dynamodb:BatchWriteItem', 'dynamodb:ConditionCheckItem', 'dynamodb:DeleteItem', 'dynamodb:GetItem',
      'dynamodb:PutItem', 'dynamodb:Query', 'dynamodb:UpdateItem',
    ]);
    expect(onParticipants.filter((g) => g.condition === undefined)).toStrictEqual([]);
    // Its only puts: the participant's tombstone and delete record (it is their audit writer there).
    expect(onParticipants.filter((g) => g.actions.includes('dynamodb:PutItem')).map(scopeOf))
      .toStrictEqual([['AUDIT#delete', 'AUDIT#tombstone#participant']]);
  });

  it('voc-retention\'s walks and listings policies read voc-participants only, their one index read the people index\'s Query', () => {
    // (Q7, 8.00.00: the people index's Query and the participant tombstone's read moved to the listings policy)
    const policies = ['VocProcessingStack/RetentionWorkerRetentionWalksPolicy',
      'VocProcessingStack/RetentionWorkerRetentionListingsPolicy'];
    const onParticipants = grants.filter((g) => policies.includes(g.role)).filter(onTable('ParticipantsTable'));
    expect(onParticipants.filter((g) => g.resource.includes('/index/')).map((g) => [g.role, g.actions]))
      .toStrictEqual([[policies[1], ['dynamodb:Query']]]);
    expect(onParticipants.flatMap((g) => g.actions).filter((a) => DYNAMO_WRITE.test(a))).toStrictEqual([]);
  });

  it('no role deletes bucket-wide in the raw bucket', () => {
    const bucketWide = grants.filter((g) => g.actions.some((a) => S3_DELETE.test(a)) && rawBucketGlobs(g).includes('*'));
    expect(bucketWide.map((g) => g.role)).toStrictEqual([]);
  });

  it('no managed policy carries a table or raw-bucket delete', () => {
    const inManaged = grants.filter((g) => g.managed)
      .filter((g) => g.actions.some((a) => DYNAMO_DELETE.test(a) || S3_DELETE.test(a)))
      .filter((g) => g.resource.includes('Table') || g.resource.includes('RawDataBucket'));
    expect(inManaged.map((g) => g.role)).toStrictEqual([]);
  });
});

// With the engineering agents (7.84.00, projects 3g3-b): an erasure by email erases a person from the engineering
// agents' memory (lambda/engineering/agent_memory/erasure.py), a legal obligation (D5). The default synth above builds
// no engineering table, so this case synthesizes the processing stack with the flag on and pins voc-retention's
// deletes there: DeleteItem in the memory's partitions only (`WS#default#AMEM#*` and, since 8.00.00 per workspace, any
// one workspace id's: the person's own rows and a confirmation row re-keyed elsewhere, the re-keyed row's put in the
// same statement), in the retention role's own inline policy; none in voc-agents (the issue claims are updated, never
// deleted) and none on an audit row.
describe('voc-retention\'s deletes with the engineering agents (7.84.00)', () => {
  const template = synthProcessingTemplate({ withIndexes: true, context: { engineeringAgents: true } }).toJSON();
  const retentionGrants = templateGrants('TestProcessing', template)
    .filter((grant) => grant.role.startsWith('TestProcessing/RetentionWorker'));
  const deletesOn = (table: string) => retentionGrants.filter(onTable(table))
    .filter((grant) => grant.actions.some((action) => DYNAMO_DELETE.test(action)));

  it('deletes in voc-engineering only the agents\' memory rows, in the role\'s own inline policy', () => {
    expect(deletesOn('Engineering').map((grant) => [grant.role, grant.managed, grant.actions, scopeOf(grant)]))
      .toStrictEqual([['TestProcessing/RetentionWorkerRetentionRole', false, ['dynamodb:PutItem', 'dynamodb:DeleteItem'],
        ['WS#default#AMEM#*', `WS#${ONE_WORKSPACE}#AMEM#*`]]]);
  });

  it('deletes in voc-agents only the erased approver\'s plan cap row, in the role\'s own inline policy (8.00.00, G69)', () => {
    expect(deletesOn('Agents').map((grant) => [grant.role, grant.managed, grant.actions, scopeOf(grant)]))
      .toStrictEqual([['TestProcessing/RetentionWorkerRetentionRole', false, ['dynamodb:DeleteItem'], ['PLANCAP#*']]]);
  });

  it('no managed policy of voc-retention carries a table or raw-bucket delete with the engineering agents either', () => {
    const inManaged = retentionGrants.filter((g) => g.managed)
      .filter((g) => g.actions.some((a) => DYNAMO_DELETE.test(a) || S3_DELETE.test(a)))
      .filter((g) => g.resource.includes('Table') || g.resource.includes('RawData'));
    expect(inManaged.map((g) => g.role)).toStrictEqual([]);
  });
});

// 3g3-c part 3, 8.00.00: with the engineering agents and the hard delete, the workspace delete's `engineering` sweep
// empties a deleted workspace of its voc-engineering rows and voc-eng-workspace objects (decision 17; every workspace
// has its own engineering agents; its `engineering_agents` sweep adds DeleteItem of the workspace's voc-agents
// families, pinned the same way): its BatchWriteItem is pinned by LeadingKeys to one workspace id's exact shape, its
// object deletes to that folder, and every delete stays in the role's inline policy, with or without
// -c engineeringWorkspace (the deployment's own scope, which no delete reaches). With -c engineeringWorkspace,
// voc-retention's erasure of the agents' memory deletes in both scopes' memory partitions (D5: M2 leaves the originals
// under `default`).
describe('the engineering scope\'s deletes (3g3-c part 3)', () => {
  const ENGINEERING_SCOPE_ID = 'ws_01JD8X6V3KQ0Z5R7T9W2M4N6PA';
  const deleteGrantsOf = (context: Record<string, unknown>) => templateGrants('TestProcessing',
    synthProcessingTemplate({ withIndexes: true, context }).toJSON())
    .filter((grant) => grant.role.startsWith('TestProcessing/WorkspaceDeleteWorker'));
  const deleteGrants = deleteGrantsOf({ engineeringAgents: true, workspaceHardDelete: true,
    engineeringWorkspace: ENGINEERING_SCOPE_ID });
  const s3DeletesOn = (bucket: string) => deleteGrants.filter((grant) => grant.resource.includes(bucket))
    .filter((grant) => grant.actions.some((action) => S3_DELETE.test(action)));

  it('the workspace delete deletes in voc-engineering only one workspace id\'s partitions, inline', () => {
    expect(deleteGrants.filter(onTable('Engineering'))
      .filter((grant) => grant.actions.some((action) => DYNAMO_DELETE.test(action)))
      .map((grant) => [grant.role, grant.managed, grant.actions, scopeOf(grant)]))
      .toStrictEqual([['TestProcessing/WorkspaceDeleteWorkerDeleteRole', false, ['dynamodb:BatchWriteItem'],
        [`WS#${ONE_WORKSPACE}#*`]],
      // (8.00.00) its runs' routing rows (engineering_routing.py: each only while it names the deleted workspace)
      ['TestProcessing/WorkspaceDeleteWorkerDeleteRole', false, ['dynamodb:DeleteItem'], ['RUN_SCOPE#*', 'RUN_SCOPES']]]);
  });

  it('the workspace delete deletes objects in voc-eng-workspace only under one workspace id\'s folder, inline', () => {
    const grants = s3DeletesOn('EngineeringWorkspace');
    expect(grants.map((grant) => [grant.managed, [...grant.resource.matchAll(/"\/([^"]*)"/g)].map((match) => match[1])]))
      .toStrictEqual([[false, [`ws/${ONE_WORKSPACE}/*`]]]);
  });

  it('(3g3-c part 4) the workspace delete deletes in voc-agents only one workspace id\'s families, inline', () => {
    const families = [`CONNECTIONS#${ONE_WORKSPACE}`, `CONNECTIONS#${ONE_WORKSPACE}#CI#*`,
      `CONNECTIONS#${ONE_WORKSPACE}#SETUP`, `ISSUE_RUN#${ONE_WORKSPACE}`, `ISSUE_TRIAGE#${ONE_WORKSPACE}`,
      `KIRO_LISTING#${ONE_WORKSPACE}`];
    // (with, since W6, the heartbeat's registry row of the workspace, AGENTS_ON, and since W6b the plans, PLAN#*,
    // which every build holds)
    expect(deleteGrants.filter(onTable('Agents'))
      .filter((grant) => grant.actions.includes('dynamodb:DeleteItem'))
      .map((grant) => [grant.managed, grant.actions, [...scopeOf(grant)].sort(byCodeUnit)]))
      .toStrictEqual([
        [false, ['dynamodb:GetItem', 'dynamodb:Query', 'dynamodb:UpdateItem', 'dynamodb:DeleteItem'],
          ['PLAN#*', `WS#${ONE_WORKSPACE}#PLAN#*`]],
        [false, ['dynamodb:DeleteItem'], ['AGENTS_ON']],
        [false, ['dynamodb:DeleteItem'], [...families].sort(byCodeUnit)]]);
  });

  it('(3g3-c part 4) with the engineering grants, no delete of the workspace delete is in a managed policy', () => {
    // The role's deletes are added first (workspace-delete-worker.ts `deletesFirst`), so what overflows the inline
    // policy is never a delete of any table, bucket, parameter, secret or key. This file's own patterns, not the
    // code's, so one gap cannot hide in both.
    const OTHER_DELETE = /^(s3:Abort|(ssm|secretsmanager):Delete|kms:ScheduleKeyDeletion)/;
    const deletes = (action: string) => DYNAMO_DELETE.test(action) || S3_DELETE.test(action)
      || OTHER_DELETE.test(action);
    const managed = deleteGrants.filter((grant) => grant.managed);
    // CDK's own overflow (`<RoleId>OverflowPolicy<n>`, judged under the role), not the reads policy every build makes
    // (`WorkspaceDeleteReads`): there is an overflow, so the order is what is tested.
    const overflow = managed.filter((grant) => grant.role === 'TestProcessing/WorkspaceDeleteWorkerDeleteRole');
    expect(overflow.length).toBeGreaterThan(0);
    expect(managed.filter((grant) => grant.actions.some(deletes)).map((grant) => [grant.role, grant.actions]))
      .toStrictEqual([]);
  });

  it('without -c engineeringWorkspace the workspace delete\'s engineering grants are the same', () => {
    const engineering = (grants: typeof deleteGrants) => grants.filter((grant) => /Engineering/.test(grant.resource))
      .map((grant) => JSON.stringify([grant.actions, grant.resource, grant.condition ?? null])).sort(byCodeUnit);
    const unflagged = engineering(deleteGrantsOf({ engineeringAgents: true, workspaceHardDelete: true }));
    expect(unflagged.length).toBeGreaterThan(0);
    expect(unflagged).toStrictEqual(engineering(deleteGrants));
  }, SYNTH_TIMEOUT_MS);

  it('with -c engineeringWorkspace, voc-retention deletes in default\'s and any one workspace\'s memory partitions only', () => {
    const template = synthProcessingTemplate({ withIndexes: true,
      context: { engineeringAgents: true, engineeringWorkspace: ENGINEERING_SCOPE_ID } }).toJSON();
    const deletes = templateGrants('TestProcessing', template)
      .filter((grant) => grant.role.startsWith('TestProcessing/RetentionWorker')).filter(onTable('Engineering'))
      .filter((grant) => grant.actions.some((action) => DYNAMO_DELETE.test(action)));
    // (8.00.00 per workspace: the id among the ids the pattern matches; `default` keeps M2's originals.)
    expect(deletes.map((grant) => [grant.role, grant.managed, grant.actions, scopeOf(grant)]))
      .toStrictEqual([['TestProcessing/RetentionWorkerRetentionRole', false, ['dynamodb:PutItem', 'dynamodb:DeleteItem'],
        ['WS#default#AMEM#*', `WS#${ONE_WORKSPACE}#AMEM#*`]]]);
  }, SYNTH_TIMEOUT_MS);
});

describe('the Documents Library is reached by the projects API alone (7.62.00, docs/documents-library.md)', () => {
  const ITEM = 'lib_20261101000000_0000a001';
  const keys = (folder: string) => [`${folder}${ITEM}/original`, `${folder}${ITEM}/extracted`];
  const S3_ANY = /^s3:/;
  /** Every role holding any S3 action on a key of `samples`, by role. */
  const reachers = (samples: readonly string[]) => [...new Set(grants
    .filter((grant) => grant.actions.some((action) => S3_ANY.test(action)))
    .filter((grant) => rawBucketGlobs(grant).some((glob) => samples.some((key) => globMatches(glob, key))))
    .map((grant) => grant.role))].sort(byCodeUnit);

  // The admin data explorer's S3 grant is bucket-wide (IAM's `*` matches `/`, so no resource pattern keeps the root's
  // keys from a workspace's); since 7.90.00 api/data_explorer_handler.py keeps a request in its resolved workspace's
  // ws/{ws}/ and refuses ws/ without the header.
  const DATA_EXPLORER = 'VocApiStack/DataExplorerLambdaRole';
  // voc-retention's text read is in its reads managed policy, attached to its role (7.72.00: its walks' policy, until
  // 8.00.00 filled it).
  const RETENTION_TEXT_READ = 'VocProcessingStack/RetentionWorkerRetentionReadsPolicy';

  it("the deployment's library: the projects API (and its assist twin, the same role), voc-retention's text read", () => {
    expect(reachers(keys('library/'))).toStrictEqual([DATA_EXPLORER, PROJECTS_API, RETENTION_TEXT_READ].sort(byCodeUnit));
    // voc-retention reads the extracted text only, never an original (an erasure lists a match for review).
    expect(reachers([`library/${ITEM}/original`])).toStrictEqual([DATA_EXPLORER, PROJECTS_API].sort(byCodeUnit));
  });

  it("a workspace's library: the projects API, and the roles that hold the whole of one workspace's objects", () => {
    expect(reachers(keys('ws/ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8/library/'))).toStrictEqual([
      DATA_EXPLORER, PROJECTS_API, RETENTION_TEXT_READ, 'VocProcessingStack/WorkspaceExportWorkerExportRole', DELETE_ROLE,
    ].sort(byCodeUnit));
  });

  it('no feedback role, metrics API or forms Lambda reaches it: a library item is never feedback (tenet 1)', () => {
    const everyone = reachers([...keys('library/'), ...keys('ws/ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8/library/')]);
    for (const role of everyone) {
      expect(role, role).not.toMatch(/Processor|Aggregator|Ingest|Metrics|FeedbackForm|Scraper|Plugin/i);
    }
  });
});
