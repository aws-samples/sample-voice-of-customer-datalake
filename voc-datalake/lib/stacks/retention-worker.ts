/**
 * The per-source retention / erasure worker, `voc-retention` (VocProcessingStack,
 * docs/source-policies.md). The ONE role in the app that may delete customer data,
 * and only in the two opt-in ways the handler (lambda/jobs/retention/handler.py)
 * implements, each under a stated legal basis (TENETS.md D5):
 *
 *   - `{"mode": "retention"}`, daily: items of sources whose profile sets
 *     `retention_days`, older than the cutoff;
 *   - `{"mode": "erase", "job_id", "value"}`, async invoke by the settings API
 *     (POST /settings/erasure): items matching one field value; with the job's
 *     `field: 'source'`, every item of one source and then everything left under
 *     `raw/<source>/` (the grants below already cover it).
 *
 * Each deleted item gets a tombstone first; its `s3_raw_uri` object goes with it,
 * every version; Radar reviews go the same way, and so do a feedback form's test
 * responses (kept with the form in voc-aggregates); artifacts in voc-projects that
 * cited a deleted item are marked. Least privilege, pinned exactly by
 * processing-stack-retention.test.ts:
 *   - feedback: GetItem / Query / Scan / DeleteItem — no Put, no Update; on the table only in the role's own policy
 *     (7.72.00); since 7.96.00 a Query of gsi1-by-date's and gsi4-by-feedback-id's `WS#{one id}#DATE#*` and
 *     `WS#{one id}#FEEDBACK#*` partitions, returning their keys only (filtered by the erasure's own filter, whose
 *     attributes are allowed too), in `RetentionReadsPolicy` (a workspace's erasure finds its items there, each hit
 *     decided on the row a strongly consistent read of the table returns), with a `META`'s `created_at`;
 *   - (7.72.00) the erasure walks' grants below (voc-projects, the product documents' reads, the participants' reads),
 *     none a delete or a put, are in a customer-managed policy of their own, `RetentionWalksPolicy`: the role's inline
 *     policy keeps every delete and every audit put, and would otherwise pass its size quota; (7.84.00) the boards' and
 *     memberships' reads and updates and the participants' update, none a delete or a put, are in a second one,
 *     `RetentionReadsPolicy` (the walks' is near its own quota), so the inline policy stays whole with the engineering
 *     agents' puts and delete too;
 *   - (8.00.00, G91, G92) raw bucket, the whole-file originals: GetObject (listings policy) and PutObject (inline,
 *     `If-None-Match`) on the whole-file folders of `raw/` and one workspace id's `ws/{id}/raw/` and the deployment's
 *     `raw/s3_import/` (retention-whole-files.ts): an erasure rewrites a file without the erased records, and a
 *     whole-source erasure reads an upload's head to delete one no item points at;
 *   - (8.00.00) raw bucket, the Silver history: GetObject (reads policy, `ReadSilverHistory`) and PutObject (the
 *     role's object writes, `If-None-Match`) on `silver/*` and one workspace id's
 *     `ws/{id}/silver/*`: the
 *     versions kept while an item's `pii_check` was pending, rewritten redacted once it passes
 *     (lambda/jobs/retention/silver_redaction.py), each checked strictly on its own text first: Comprehend
 *     DetectPiiEntities (`"*"`) and, for a `pii_llm` source, InvokeModel on the enrichment surface's pinned Haiku line,
 *     both in their own policy (retention-silver-pii.ts);
 *   - raw bucket: DeleteObject + DeleteObjectVersion on `raw/*`, `silver/*` and each workspace's
 *     `ws/{ws}/raw/*` and `ws/{ws}/silver/*` (an erasure by email or a retention window reaches a workspace's copies; the workspace
 *     segment is one id, `WORKSPACE_ID_PATTERN`), and ListBucketVersions restricted to those prefixes — no other read
 *     there (the reads are the whole files above, a workspace's text product documents and the deployment's extracted
 *     text, below), no other put, no ListBucket. Also each workspace's `ws/{ws}/exports/*` (its export zips and work objects, a derived copy that an
 *     erasure reaching the workspace deletes with every version), with AbortMultipartUpload there and
 *     ListBucketMultipartUploads on the bucket (that action takes no prefix condition: upload keys and ids only, no
 *     data; the code lists one workspace's exports) so its open export upload is aborted too. (8.00.00, G210) The
 *     quarantine, `quarantine/*` and `ws/{one id}/quarantine/*`: its listing, reads and deletes in
 *     retention-quarantine.ts. The
 *     whole-file uploads (`raw/csv_upload/`, `raw/json_upload/`) are under it: a
 *     whole-source erasure deletes the source's own uploaded files (every row of one
 *     is filed under the one source its upload named, shared/retention.py);
 *   - aggregates: GetItem / PutItem / UpdateItem / Query (source profiles, the
 *     erasure job row, the AUDIT#retention rows, the migration lock's row `MIGRATION#lock` / `LOCK` (7.316.00,
 *     lambda/shared/migration_lock.py: no new grant), the daily window's run rows `MIGRATION#job_runs#retention_window` (7.413.00,
 *     lambda/shared/scheduled_runs.py: no new grant), one PutItem per tombstone: no BatchWriteItem, which
 *     would also allow deletes; since 7.98.00, projects 3g-pin, an erasure by email's Queries of the pin forms and the
 *     pins, `FEEDBACK_FORM` and `PINS#*` and one workspace's `WS#{ws}#…` copies, and the UpdateItem of a pin's
 *     `replies`, lambda/jobs/retention/pins.py: no new grant, these actions were the table's already) and BatchGetItem
 *     (the lineage pass's tombstone lookups); DeleteItem in the test
 *     responses' partitions only (`dynamodb:LeadingKeys` `FEEDBACK_FORM_TEST` and one workspace id's
 *     `WS#{ws}#FEEDBACK_FORM_TEST`): the forms' TEST responses (never feedback items) that the feedback_form source's
 *     retention window or an erasure reaches (lambda/jobs/retention/form_tests.py). They have those partitions to
 *     themselves so this delete reaches nothing else: never a form's definition, revision or funnel row (the forms
 *     partitions, `FEEDBACK_FORM` / `WS#{ws}#FEEDBACK_FORM`, which the `_TEST` suffix keeps out of the pattern), a
 *     job, lock, setting or audit row; and (7.170.00) DeleteItem in the prioritization boards' partitions
 *     (`BOARD_PARTITIONS`: `PRIORITIZATION` and one workspace id's `WS#{ws}#PRIORITIZATION`), where an erasure by
 *     email deletes the person's ballots (lambda/jobs/retention/board_ballots.py: one conditioned DeleteItem per
 *     ballot); the job's records are `AUDIT#tombstone#prioritization`;
 *   - radar: Scan / DeleteItem (a review and its dedupe marker) and the cache-version
 *     bump (UpdateItem on `SETTINGS#radar`, and a workspace's `WS#{ws}#SETTINGS#radar`, only), and a workspace
 *     job's Query of one workspace id's `RADAR_OWNED` list and `RADAR#*` partitions (R2, its own reviews) — no Put;
 *     IAM matches any one workspace id there, and only the code (the workspace layer) holds a job to its own
 *     (TENETS.md tenet 6's gap row); and (VBF-2, 7.450.00, `RetentionPeopleFieldsPolicy`) a GetItem of
 *     `SETTINGS#radar`, `RADARSCAN` and one workspace id's two such partitions, and an UpdateItem there touching
 *     `updated_by` / `requested_by` only, no returned values (an erasure by email's REMOVE of who saved or started a
 *     row, lambda/jobs/retention/person_fields.py), the same one-workspace-id pattern;
 *   - projects: no Scan (7.93.00, projects 3g-d2: the deployment's walks require the review registries' backfill
 *     marker, and the Scans that found the same rows until then are the operator's backfill's alone); a Query of
 *     `gsi1-by-type`'s `TYPE#PROJECT` partition for the table's and the index's keys only (`PROJECTS_INDEX_*`) and a
 *     BatchGetItem of `PROJECT_IDS` rows for their key only (`PROJECT_REGISTRY_KEYS`): the `registries` phase's check
 *     that the project registry lists every live project; and UpdateItem in two statements (since
 *     7.43.00): of `LINEAGE_UPDATE_ATTRIBUTES` only (the lineage marks' id lists and `erased_evidence`) on the
 *     deployment's and one workspace id's `PROJECT#*` partitions, and of `PEOPLE_UPDATE_ATTRIBUTES` only (the
 *     addresses and names an erasure by email rewrites) on the deployment's and one workspace id's `PROJECT#*`,
 *     `DCOMMENTS#*` and `DOCSHARE#*` partitions (the deployment's since 7.48.00) — no delete, no put; and Query of one
 *     workspace id's `PROJECT_IDS`, `PROJECT#*`, `DCOMMENTS#*`, `DOCSHARE_IDS` and `DOCSHARE#*` partitions
 *     (`RETENTION_PROJECT_PARTITIONS`, 7.43.00; its `LIBRARY` since 7.62.00) and of the deployment's `PROJECT#*`,
 *     `DCOMMENTS#*`, `DOCSHARE#*`, `PROJECT_IDS`, `DOCSHARE_IDS`, `COMMENT_SERIES_IDS` and (7.62.00) `LIBRARY`
 *     (`RETENTION_DEPLOYMENT_PARTITIONS`, 7.48.00, of
 *     `DEPLOYMENT_QUERY_ATTRIBUTES` only), no other index: the lineage marks and an erasure by email's addresses
 *     (lambda/jobs/retention/lineage.py, project_people.py). IAM holds neither the Query nor the update to one
 *     workspace (the pattern is any one workspace id), only the workspace layer does;
 *   - raw bucket, read: GetObject of a workspace's text product documents only (`WORKSPACE_PRODUCT_DOC_READS`:
 *     `ws/{one id}/projects/*\/product_docs/raw/*.md`, `…/raw/*.txt` and `…/extracted/*`, 7.43.00: an erasure by
 *     email reads a text upload or its extracted text for the address) and of the deployment's extracted text only
 *     (`DEPLOYMENT_PRODUCT_DOC_READS`, `projects/*\/product_docs/extracted/*`, 7.48.00), and the Documents Library's
 *     extracted text (`LIBRARY_TEXT_READS`, 7.62.00: `library/*\/extracted`, `ws/{one id}/library/*\/extracted`, listed
 *     for review when it holds the address). With no ListBucket a missing
 *     key answers 403, which the code takes for "cannot be judged", never a failure;
 *   - feature requests: Scan / GetItem / Query / UpdateItem (an erasure by email de-identifies the person's board
 *     requests: REMOVE their email and name) and PutItem / DeleteItem pinned to `FR#*` and a workspace's
 *     `WS#{ws}#FR#*` (7.491.00's B4a: a workspace's board rows; a +1's id derives from the email, so it is RE-KEYED: put
 *     under a new random id in its own partition, the old row deleted, totals recomputed); their raw copies under
 *     `raw/feature_requests/` go with the raw grant above, and a workspace's under its own
 *     `ws/{ws}/raw/feature_requests/` (7.494.00) with the workspace raw grant (`WORKSPACE_RAW_LAYER_PREFIX`);
 *   - workspaces: Scan (an erasure by email finds the membership rows that hold the email: the table has no email
 *     index; a paged, time-budgeted Scan once per job, never on a request path, lambda/jobs/retention/members.py) and
 *     UpdateItem pinned to `WS#*` and to the attributes `email` and `name` (REMOVEd from a `MEMBER#` row; IAM cannot
 *     pin the sort key, so `META` is in reach of IAM and kept out by the code) — no Delete, no other
 *     attribute, and (8.00.00) a PutItem of one workspace id's own audit partition only (`ONE_WORKSPACE_AUDIT_PARTITION`:
 *     a workspace erasure job's review lists, lambda/jobs/retention/review_lists.py); the audit-row guard denies it
 *     any other write of an `AUDIT#` row there; (7.539.00, in
 *     `RetentionMigrationPolicy`, not the inline policy) GetItem and UpdateItem of a `WS#{ws}` row's keys and `link`
 *     only, every attribute named, no values returned (`savedReviewLinksStatement`: default's saved review link
 *     rows, lambda/jobs/retention/saved_links.py); GetItem of a `META`'s status
 *     only (`workspaceStatusReadStatement`, in `RetentionMigrationPolicy` since the D5 row of 7.447.00's fix: an erasure
 *     creates no export lock for a workspace that is not active); and
 *     (7.43.00) Query of the `WORKSPACES` listing partition only (an erasure by email walks every listed workspace);
 *   - participants (7.72.00, projects 3g2): an erasure by email without a source looks the address up in the
 *     deployment's and each listed workspace's address guard and people index, and erases each person found
 *     (lambda/jobs/retention/participants.py, which runs lambda/shared/participants_erasure.py `erase_person`), so
 *     exactly that erasure's calls, each pinned by `dynamodb:LeadingKeys` to the deployment's and one workspace id's
 *     partitions of its rows (retention-participants.ts `PARTICIPANT_ACCESS`): the guard's and the person's reads, the person's partition by
 *     Query, a put of the participant's tombstone and delete record only, the membership and ask-recipient updates of
 *     their own attributes only, the deletes of the guard, the person, its memberships and (in a workspace) the
 *     guard's index row, the batch deletes of its tokens, project links and own rows (BatchWriteItem also allows
 *     puts in those partitions: IAM cannot tell a batch's deletes from its puts; the code sends deletes only), and (in
 *     a workspace) the guard's condition check that unlists it; and the people index's Query of the `PEOPLE`
 *     partitions only, for the key alone; and (7.327.00) the asks' listing's Query (`ASKS` on the people index, the
 *     keys and the sender's address alone) and an UpdateItem of `ASK#*` naming `created_by_email` alone. No Scan, no
 *     other partition or index. What IAM cannot pin: a DeleteItem on
 *     `WS#{one id}#PARTICIPANTS` reaches every row of that workspace's index, one on `LIST#*` a list's `META` as well
 *     as its members, and the PutItem on the two `AUDIT#` partitions could overwrite a row there: each is held to the
 *     erasure's own rows only by the code's keys and conditions (TENETS.md tenet 6's gaps);
 *   - (7.84.00, projects 3g3-b) with the engineering agents only: the engineering runs' and issue claims' review ids
 *     and the agents' memory, in a customer-managed policy of their own, `RetentionEngineeringPolicy` (each grant at
 *     `grantEngineeringAccess` below); with `-c engineeringAgents=false` voc-engineering and those grants are not
 *     handed over;
 *   - (7.582.00, the engineering bucket's erasure, part A) with the engineering agents only: ListBucketVersions
 *     (in `RetentionListingsPolicy`, a read-only policy of its own that also holds the worker's raw listings) and
 *     DeleteObjectVersion on voc-eng-workspace, each literal walked scope's `runs/` and `reports/` only
 *     (retention-engineering-objects.ts `grantEngineeringObjects`);
 *   - (7.451.00, VBF-2 part b1; 7.452.00; 7.462.00, part b2) voc-agents in every build (`AGENTS_TABLE`), in
 *     `RetentionPeopleFieldsPolicy` (retention-people-fields.ts, which also carries the hard-cap and `ISSUE_TRIAGE#`
 *     Denies every voc-agents writer holds): a Query of its listing index's `AGENTS` / `WORKFLOWS` partitions (and one
 *     workspace id's) for the ids and the index's keys, a Query of `AGENT#*` / `WORKFLOW#*` (and one workspace id's)
 *     for the keys, the people fields, a run's `decision`, a copy's `migration_paused` and an agent's owner and
 *     `enabled` only (`SPECIFIC_ATTRIBUTES` required), and an UpdateItem there touching those and `paused` /
 *     `paused_at` only, no returned values (IAM cannot hold it to clearing the erased person's or turning their agent
 *     off: the code's conditioned writes do, TENETS.md tenet 6);
 *   - watermarks (the fix of TENETS.md D5's row of 7.447.00; partitions in retention-email-senders.ts): DeleteItem
 *     alone, pinned by `dynamodb:LeadingKeys` to the email inbox's sender rows (`EMAIL_SENDER_PARTITIONS`: the
 *     deployment's and one workspace id's), where an erasure by email deletes the address's per-sender counters of the
 *     last days by key (lambda/jobs/retention/email_senders.py), and in voc-aggregates the same DeleteItem statement as
 *     the test responses' and the boards' names one workspace id's `WS#{ws}#WATERMARK_KEYS` (each row's directory row;
 *     the sort key cannot be pinned, the code deletes `email_intake#sender#…` sort keys only; both are tenet 6's
 *     gaps in TENETS.md); no GetItem, Query or Scan of voc-watermarks (the DeleteItem returns the deleted row only to
 *     count it); `EMAIL_SENDERS_TABLE`; (8.00.00, G66, G67) the same DeleteItem on the inbox's content rows and copies
 *     rows, a BatchGetItem of the copies rows (listings policy) and, with the email inbox, the inbound bucket's
 *     `inbound-raw/` listing and deletes (retention-email-copies.ts);
 *   - (7.170.00) the user pool, in every build: AdminGetUser, one account by the erased address, at most two calls (as
 *     typed, then lower-cased; the prioritization ballots' person, and with the engineering agents their memory's), in
 *     the reads policy, and `USER_POOL_ID`;
 *   - lambda:InvokeFunction on its own unqualified name (time-budget hand-over).
 */
import * as cdk from 'aws-cdk-lib';
import type * as cognito from 'aws-cdk-lib/aws-cognito';
import * as dynamodb from 'aws-cdk-lib/aws-dynamodb';
import * as events from 'aws-cdk-lib/aws-events';
import * as iam from 'aws-cdk-lib/aws-iam';
import * as kms from 'aws-cdk-lib/aws-kms';
import * as lambda from 'aws-cdk-lib/aws-lambda';
import { AUDIT_ID_REPLACEMENT_ATTRIBUTES, guardDeniesIn, ownPoliciesDenyIn } from '../utils/audit-row-guard';
import { createHoldAlarmSchedules } from './retention-hold-alarm';
import * as s3 from 'aws-cdk-lib/aws-s3';
import type * as sqs from 'aws-cdk-lib/aws-sqs';
import { Construct } from 'constructs';

import {
  cacheVersionBumpStatement, RADAR_VERSION_PARTITION, WORKSPACE_RADAR_SETTINGS_PARTITION,
} from '../utils/cache-version-grants';
import { triageAndListingDenyStatements } from './engineering-runtime-grants';
import { workspaceBoardListingStatement } from './retention-board-grants';
import { engineeringActorStatements } from './retention-engineering-actors';
import { grantAdministratorRows, grantKnowledgePacks } from './retention-engineering-knowledge';
import { grantEngineeringObjects } from './retention-engineering-objects';
import { scheduleEngineeringTranscripts } from './retention-engineering-transcripts';
import { createRetentionFunction } from './retention-function';
import {
  RAW_LAYER_PREFIX, SILVER_HISTORY_PREFIX, WORKSPACE_EXPORTS_PREFIX, WORKSPACE_ID_PATTERN, WORKSPACE_RAW_LAYER_PREFIX,
  WORKSPACE_SILVER_HISTORY_PREFIX,
} from './core-buckets';
import { engineeringErasurePartitionsOf, erasureScopesOf } from '../utils/migration-default';
import { RETENTION_FUNCTION_BASE_NAME, USERS_API_FUNCTION_BASE_NAME } from '../utils/function-names';
import { retentionCode } from './retention-bundle';
import { grantKeyScopedWrites, keyScopedWriteStatement, projectedQuery } from '../utils/table-write-grants';
import { IDENTITY_PARTITIONS } from '../utils/identity-rows';
import { invokeByNameStatement, scheduleWorker, workerRole } from '../utils/worker-lambda';
import { BRIEFCITE_PARTITIONS } from './briefing-worker';
import { ENRICH_PENDING_PARTITIONS } from './processing-roles';
import { grantErasureCopies } from './retention-person-data';
import { grantParticipantsAccess } from './retention-participants';
import { EMAIL_SENDER_PARTITIONS, SENDER_DIRECTORY_PARTITIONS, WATERMARK_DIRECTORY_PARTITIONS } from './retention-email-senders';
import { peopleFieldsPolicy } from './retention-people-fields';
import { EMAIL_COPY_PARTITIONS, grantEmailCopies } from './retention-email-copies';
import { grantQuarantineErasure } from './retention-quarantine';
import { grantLayoutBackfills } from './retention-layout-backfills';
import { grantPlanStepDeclines } from './retention-plan-steps';
import { grantArchiveWrites, writeObjectWritesAfterDefault } from './retention-object-writes';
import { grantWholeFileRewrites } from './retention-whole-files';
import { createImportRewriteRole, REWRITE_ROLE_ENV } from './retention-import-rewrite';
import { grantSilverPiiPass } from './retention-silver-pii';
import { consumeSilverRewrites } from './retention-rewrite-queue';
import { grantVoiceScratchErasure } from './retention-voice-scratch';
import {
  MIGRATION_MARK_PARTITION, MIGRATION_MARK_READ_ATTRIBUTES, migrationHoldReadStatement, savedReviewLinksStatement,
  WORKSPACE_CREATED_AT_ATTRIBUTES, workspaceAttributeReadStatement, workspaceStatusReadStatement, goneReadStatement,
} from '../utils/workspace-resolution-grants';

/** The `default` slug's guard in voc-workspaces and what the worker reads of it, its workspace's id (LOCKSTEP with
 *  lambda/shared/platform_workspaces.py `DEFAULT_GUARD_KEY` and `DEFAULT_GUARD_ATTRIBUTES`): 7.345.00, the migration's
 *  default while it is migrating, and since 7.460.00 once M3's mark names it while the freeze row stands, which an
 *  erasure that stays the deployment's reaches too (`migrating_default`). Since 7.496.00, with no guard naming a
 *  workspace, the worker reads the freeze row and, under it, the mark (`migrating_default`), and the reverse reach reads
 *  the mark strictly (`_as_the_deployment`): the grants below already cover both reads. */
const DEFAULT_GUARD_PARTITION = 'SLUG#default';
const DEFAULT_GUARD_ATTRIBUTES = ['pk', 'sk', 'workspace_id'] as const;
/** M3's mark in voc-workspaces and what the worker reads of it, where the deployment moved (workspace-resolution-
 * grants.ts `MIGRATION_MARK_PARTITION`, `MIGRATION_MARK_READ_ATTRIBUTES`, LOCKSTEP with lambda/shared/migration_mark.py):
 * 7.460.00, past the mark an erasure that stays the deployment's still reaches default's copies (`migrating_default`),
 * though default is `active` then. */
/** The request partitions of voc-feature-requests (`FR#{id}`: META + its +1s), the deployment's and, since 7.491.00's
 *  B4a, a workspace's (`WS#{ws}#FR#{id}`, a workspace id being `ws_` and 26 characters), the only rows the worker
 *  re-keys (lambda/jobs/retention/boards_rekey.py). */
const FEATURE_REQUEST_PARTITIONS = ['FR#*', `WS#${WORKSPACE_ID_PATTERN}#FR#*`] as const;
/** The workspace partitions of voc-workspaces (`WS#{ws}`: META and the MEMBER# rows), the only rows it updates. */
const WORKSPACE_PARTITIONS = 'WS#*';
/**
 * (8.00.00) A workspace's own audit partition in voc-workspaces, one workspace id per pattern (`AUDIT#WS#{ws}`,
 * lambda/shared/ws_repo.py `control_partition`): a workspace erasure job's review lists go there, one row per run
 * (lambda/jobs/retention/review_lists.py), never to the deployment-wide `AUDIT#retention` row. A PutItem alone, on a
 * new key only (the code's condition): no read, no change, no delete (the audit-row guard denies those).
 */
const ONE_WORKSPACE_AUDIT_PARTITION = `AUDIT#WS#${WORKSPACE_ID_PATTERN}`;
/** What an erasure by email removes from a membership row, and the key the update names. */
const MEMBER_PERSON_ATTRIBUTES = ['email', 'name', 'pk', 'sk'];
/** What a Radar version bump writes (lambda/shared/data_version.py `_bump`), and the key the update names. */
const RADAR_VERSION_ATTRIBUTES = ['pk', 'sk', 'updated_at', 'v'];
/** A workspace's Radar owner list and review partitions (lambda/shared/radar_keys.py, radar_store.py), one id. */
const WORKSPACE_RADAR_REVIEW_PARTITIONS = [`WS#${WORKSPACE_ID_PATTERN}#RADAR_OWNED`, `WS#${WORKSPACE_ID_PATTERN}#RADAR#*`];
/** The test responses' partitions of voc-aggregates (lambda/shared/form_test_responses.py TEST_RESPONSES_PK): the
 *  deployment's and one workspace id's, aggregates rows the worker deletes (form_tests.py). */
const FORM_TEST_RESPONSES_PARTITIONS = ['FEEDBACK_FORM_TEST', `WS#${WORKSPACE_ID_PATTERN}#FEEDBACK_FORM_TEST`];
/**
 * (7.170.00) The prioritization boards' partitions of voc-aggregates (lambda/shared/prioritization_keys.py
 * `PRIORITIZATION_PK`, a workspace's `WS#{ws}#PRIORITIZATION`, one workspace id per pattern): an erasure by email
 * deletes the person's ballots there (lambda/jobs/retention/board_ballots.py: one conditioned DeleteItem of
 * `BALLOT#{row}#user:{sub}`). The delete is the only grant this needs: the Query, the updates (a row's `lineage_ack`,
 * the setup's `updated_by`) and the job's records' puts (`AUDIT#tombstone#prioritization`, the role is
 * voc-aggregates' audit writer) are the table's already.
 * IAM cannot pin the sort key: the delete reaches any row of a board (its rows, its setup, a room vote); the code
 * deletes a ballot of the erased person only (TENETS.md tenet 6's gaps). (8.00.00, G164) The ballots' own partitions
 * (`PRIORITIZATION_BALLOTS`, `WS#{ws}#PRIORITIZATION_BALLOTS`, lambda/shared/prioritization_ballots.py), which hold
 * ballots and the move's marker only, so the delete there reaches no row and no setup; the board's own stay in this
 * release for the ballots scripts/projects/move_ballots.py has not moved yet, and the release after drops them.
 */
const BOARD_PARTITIONS = ['PRIORITIZATION', `WS#${WORKSPACE_ID_PATTERN}#PRIORITIZATION`, 'PRIORITIZATION_BALLOTS',
  `WS#${WORKSPACE_ID_PATTERN}#PRIORITIZATION_BALLOTS`];
/**
 * One workspace's project partitions in voc-projects the worker Queries (7.43.00, projects 3g-b:
 * lambda/jobs/retention/project_people.py and lineage.py): its registry of project ids, each project's own partition
 * (its company persona library's too), its series' comment partitions, its registry of review links and each link's
 * own row, and (8.00.00, Q6) its document versions, whose saved revisions the lineage passes read
 * (lineage.py `_versions_page`; their update is retention-review-copies.ts's). Never a reviewer's `DCRATE#` counters,
 * an index or a deployment-wide row.
 */
const RETENTION_PROJECT_PARTITIONS = [`WS#${WORKSPACE_ID_PATTERN}#PROJECT_IDS`,
  `WS#${WORKSPACE_ID_PATTERN}#PROJECT#*`, `WS#${WORKSPACE_ID_PATTERN}#DCOMMENTS#*`,
  `WS#${WORKSPACE_ID_PATTERN}#DOCSHARE_IDS`, `WS#${WORKSPACE_ID_PATTERN}#DOCSHARE#*`,
  `WS#${WORKSPACE_ID_PATTERN}#LIBRARY`, `WS#${WORKSPACE_ID_PATTERN}#DOCUMENT_VERSIONS#PROJECT#*`];
/**
 * The deployment's own project partitions in voc-projects the worker Queries (7.48.00, projects 3g-d:
 * lambda/jobs/retention/project_people.py and lineage.py): each project's own partition (its persona library's too),
 * each series' comment partition, each link's own row, and the deployment's registries of its projects, of its links
 * and of its commented series (`PROJECT_IDS`, `DOCSHARE_IDS`, which also holds the backfill's marker, and
 * `COMMENT_SERIES_IDS`), and (8.00.00, Q6) each project's document versions (their saved revisions, of
 * `DEPLOYMENT_QUERY_ATTRIBUTES` as every other). Never an index, a `DCRATE#` counter or a workspace's row (the workspace
 * statement above is those).
 */
const RETENTION_DEPLOYMENT_PARTITIONS = ['PROJECT#*', 'DCOMMENTS#*', 'DOCSHARE#*', 'PROJECT_IDS', 'DOCSHARE_IDS',
  'COMMENT_SERIES_IDS', 'LIBRARY', 'DOCUMENT_VERSIONS#PROJECT#*'];
/**
 * What the worker's Queries of those partitions may read (`dynamodb:Attributes`, 7.48.00): the keys, what the erasure
 * by email judges of each kind of row (a thread's authors, replies and resolver; a link's audience, names, revocation
 * and project; a META's owner, members and delete state; a persona's research notes; a product document's upload, type, status,
 * extracted text and filename, and a link's address, where it ended and its title (7.104.00); a product proposal's id, fields
 * (values, notes, quotes), questions and sources (7.104.00) and the sources it left out (7.109.01); the product context's
 * text fields (7.104.00 round 2);
 * a library item's title, source, tags and who made and changed it), a registry row's
 * `deleted_at`, the backfill marker's time, release and counts, and the lineage marks' id lists and mark, and
 * (8.00.00, Q5) a document's text (`content`, `analysis`), whose citations they read. The statement also requires
 * `dynamodb:Select` `SPECIFIC_ATTRIBUTES`, so a Query
 * that names no attribute (which `ForAllValues` alone would let through, reading whole rows) is refused; every
 * deployment Query of the code names its attributes and says so (lambda/shared/project_walk.py `query_page`;
 * lambda/jobs/retention/test/test_deployment_project_erasure.py records each one against this list). The workspace
 * Query statement has no attribute limit: a workspace's walk reads its rows through the workspace layer.
 */
export const DEPLOYMENT_QUERY_ATTRIBUTES = ['pk', 'sk', 'author', 'replies', 'status_by', 'text', 'audience',
  'created_by_name', 'revoked_by', 'revoked', 'project_id', 'owner_email', 'members', 'research_notes', 's3_raw_key',
  'content_type',
  'status', 's3_extracted_key', 'filename', 'url', 'final_url', 'proposal_id', 'fields', 'questions', 'sources',
  // The sources an extract left out, by name (7.109.01).
  'skipped_sources',
  // The text fields of the product context (lambda/shared/product_fields.py STRING_FIELDS; 7.104.00 round 2).
  'product_name', 'one_liner', 'product_summary', 'target_users', 'problem_solved', 'key_features', 'differentiators',
  'known_limitations', 'non_goals', 'success_metrics', 'free_form_notes',
  'deleted_at', 'deletion_started_at', 'completed_at', 'release',
  'links_found', 'series_found', 'projects_found', 'input_feedback_ids', 'evidence_feedback_ids',
  'input_feature_request_ids', 'evidence_updates', 'erased_evidence', 'title', 'source', 'tags', 'created_by', 'updated_by',
  // (8.00.00, G75) a document's derivation, of which the lineage reads its board requests only (lineage.py).
  'derivation',
  // (8.00.00, Q5) a document's text, whose citations the lineage reads and the filter tests (lineage_text.py), and
  // (Q7) a persona's quotes, whose sources it looks up, and a persona revision's persona (lineage_personas.py).
  'content', 'analysis', 'quotes', 'persona',
  // The provenance of a copied persona, of which the people fields walk reads `copied_by` (7.498.00, person_walks.py).
  'copied_from'];
/**
 * The registries check's read of voc-projects' project index (7.93.00, projects 3g-d2; lambda/jobs/retention/
 * registries.py `step`, whose `INDEX_ATTRIBUTES` and index name a test holds to these): the deployment's live projects on
 * `gsi1-by-type` (its `TYPE#PROJECT` partition only, never a workspace's or a project's documents), for the table's
 * and the index's keys only, `dynamodb:Select` `SPECIFIC_ATTRIBUTES` required. Each project found is then looked up in
 * `PROJECT_IDS` (one BatchGetItem a page: `PROJECT_REGISTRY_KEYS`, the key only, `SPECIFIC_ATTRIBUTES` required
 * when the request names one; lambda/jobs/retention/registries.py `step`).
 */
export const PROJECTS_INDEX = 'gsi1-by-type';
/** The deployment's own projects' partition there (lambda/shared/project_keys.py `project_type_pk`). */
export const DEPLOYMENT_PROJECTS_PARTITION = 'TYPE#PROJECT';
const PROJECTS_INDEX_PARTITIONS = [DEPLOYMENT_PROJECTS_PARTITION];
const PROJECTS_INDEX_ATTRIBUTES = ['pk', 'sk', 'gsi1pk', 'gsi1sk'];

/** The Query of the deployment's live projects' keys on `gsi1-by-type` (above): the worker's, and the review
 *  registries marker seed's one Query (review-registries-marker.ts). A Query that names no attribute is refused. */
export function projectIndexKeysQuery(projectsTable: dynamodb.ITable, sid: string): iam.PolicyStatement {
  return new iam.PolicyStatement({
    sid,
    actions: ['dynamodb:Query'],
    resources: [`${projectsTable.tableArn}/index/${PROJECTS_INDEX}`],
    conditions: {
      'ForAllValues:StringEquals': {
        'dynamodb:LeadingKeys': PROJECTS_INDEX_PARTITIONS, 'dynamodb:Attributes': PROJECTS_INDEX_ATTRIBUTES,
      },
      StringEquals: { 'dynamodb:Select': 'SPECIFIC_ATTRIBUTES' },
    },
  });
}
/**
 * A workspace's erasure reads voc-feedback's indexes for keys alone (7.96.00; lambda/jobs/retention/item_walk.py,
 * whose index names and projections a test holds to these): gsi1-by-date's day partitions (`WS#{one id}#DATE#{day}`,
 * an erasure by author, CSV row or email) and gsi4-by-feedback-id's id partitions (`WS#{one id}#FEEDBACK#{id}`, an
 * erasure by source id), each returning the table's and its own index's keys only, filtered by the erasure's own
 * filter (its attributes allowed too), `dynamodb:Select` `SPECIFIC_ATTRIBUTES` required (both indexes project every
 * attribute, core-stack.ts, so a Query naming none would read whole rows). Every hit is read again from the table,
 * strongly consistent, by the inline GetItem, and decided on that row. Never the deployment's partitions or another
 * index.
 */
const FEEDBACK_DAY_INDEX = 'gsi1-by-date';
const FEEDBACK_ID_INDEX = 'gsi4-by-feedback-id';
const FEEDBACK_DAY_INDEX_KEYS = ['pk', 'sk', 'gsi1pk', 'gsi1sk'];
const FEEDBACK_ID_INDEX_KEYS = ['pk', 'sk', 'gsi4pk'];
/**
 * The top-level attributes the Queries' filter names besides `pk` and `sk` (the erasure's own Scan filter,
 * lambda/shared/retention.py `erase_filter` in a workspace, every field; a Python test holds them equal): allowed in
 * `dynamodb:Attributes` beside the keys, since that key may count a filter's names and the Query must never be refused
 * for them. Nothing is returned but the keys: `SPECIFIC_ATTRIBUTES` stays required, `ALL_ATTRIBUTES` refused.
 */
// (8.00.00, G95) `replaced_person_fields`: an item whose replaced value only a kept Silver version holds
// (lambda/jobs/retention/silver_history.py `candidates`).
const FEEDBACK_ERASE_FILTER_ATTRIBUTES = ['author', 'csv_row_id', 'metadata', 'replaced_person_fields', 'source_id',
  'source_platform'];
const PROJECT_REGISTRY_PARTITIONS = ['PROJECT_IDS'];
const PROJECT_REGISTRY_KEYS = ['pk', 'sk'];
/**
 * The attributes the worker's UpdateItems name on voc-projects, the key included (`dynamodb:Attributes`), as two
 * statements: the lineage marks' three id lists, a persona's `evidence_updates` (7.64.00) and `erased_evidence`, on
 * the deployment's and one workspace id's project partitions only (`LINEAGE_UPDATE_PARTITIONS`; since 7.48.00 neither
 * lineage pass Scans, so no other row is marked); and what an erasure by email rewrites (a META's owner and member addresses; a thread's authors, replies and
 * resolver; a link's audience, creator and revoker names and its revocation; a persona's research notes), on the
 * deployment's and one workspace id's `PROJECT#*`, `DCOMMENTS#*` and `DOCSHARE#*` partitions only (the deployment's
 * since 7.48.00). lambda/jobs/retention/test/test_project_erasure.py holds each list to project_people.py's
 * `LINEAGE_UPDATE_ATTRIBUTES` and `PEOPLE_UPDATE_ATTRIBUTES` and to every update the job sends.
 */
// (8.00.00, Q5) and a document's text, whose citations of an erased review the mark takes out (lineage_text.py), and
// (Q7) a persona's quotes, of which it takes out an erased review's (lineage_personas.py).
const LINEAGE_UPDATE_ATTRIBUTES = ['pk', 'sk', 'input_feedback_ids', 'evidence_feedback_ids',
  'input_feature_request_ids', 'evidence_updates', 'erased_evidence', 'derivation', 'content', 'analysis', 'quotes'];
// (8.00.00, G90) a thread's `text`: the erased address taken out of it (lambda/shared/erasure_redact.py).
const PEOPLE_UPDATE_ATTRIBUTES = ['pk', 'sk', 'author', 'replies', 'status_by', 'text', 'audience', 'created_by_name',
  'revoked_by', 'revoked', 'owner_email', 'members', 'research_notes'];
/** (8.00.00, G99) The product rows' text an erasure by email takes the address out of (a document's record, a proposal,
 * the product context: lambda/jobs/retention/product_text.py ``PRODUCT_TEXT_UPDATE_ATTRIBUTES``, which a test holds equal),
 * on the deployment's and one workspace id's `PROJECT#*` partitions only. */
const PRODUCT_TEXT_UPDATE_ATTRIBUTES = ['pk', 'sk', 'filename', 'url', 'final_url', 'title', 'fields', 'questions',
  'sources', 'skipped_sources', 'product_name', 'one_liner', 'product_summary', 'target_users', 'problem_solved',
  'key_features', 'differentiators', 'known_limitations', 'non_goals', 'success_metrics', 'free_form_notes'];
/** The partitions the lineage marks write: the deployment's and one workspace id's projects (their libraries too). */
const LINEAGE_UPDATE_PARTITIONS = ['PROJECT#*', `WS#${WORKSPACE_ID_PATTERN}#PROJECT#*`];
/** (8.00.00, G69) The plan approvers' cap rows an erasure by email deletes (voc-agents, lambda/shared/plans_store.py). */
const PLAN_CAP_PARTITIONS = ['PLANCAP#*'];
/** (8.00.00, G69) The flag rows' partitions, whose editor rows an erasure by email deletes (lambda/shared/user_flags.py). */
const FLAG_EDITOR_PARTITIONS = ['USERFLAGS#*'];
/** The partitions the de-identification writes: the deployment's and one workspace id's projects, comment threads and
 * review links. */
const PEOPLE_UPDATE_PARTITIONS = ['PROJECT#*', 'DCOMMENTS#*', 'DOCSHARE#*', `WS#${WORKSPACE_ID_PATTERN}#PROJECT#*`,
  `WS#${WORKSPACE_ID_PATTERN}#DCOMMENTS#*`, `WS#${WORKSPACE_ID_PATTERN}#DOCSHARE#*`];
/**
 * The deployment's product documents' extracted text the worker reads (7.48.00): the extractor writes text for every
 * kind there (a PDF's, an image's description), so only that text is read, never an upload.
 */
export const DEPLOYMENT_PRODUCT_DOC_READS = ['projects/*/product_docs/extracted/*'];
/**
 * The Documents Library's extracted text the worker reads (7.62.00, lambda/jobs/retention/project_people.py
 * `_library_item`): the deployment's and one workspace id's, never an original (lambda/shared/library_keys.py).
 */
export const LIBRARY_TEXT_READS = ['library/*/extracted', `ws/${WORKSPACE_ID_PATTERN}/library/*/extracted`];
/**
 * A workspace's product documents the worker reads (7.43.00): its text uploads (`.md`, `.txt`) and the extracted
 * text, under one workspace id, never an image or another upload (lambda/jobs/retention/project_people.py; the keys
 * api/product_context.py builds).
 */
export const WORKSPACE_PRODUCT_DOC_READS = [`ws/${WORKSPACE_ID_PATTERN}/projects/*/product_docs/raw/*.md`,
  `ws/${WORKSPACE_ID_PATTERN}/projects/*/product_docs/raw/*.txt`,
  `ws/${WORKSPACE_ID_PATTERN}/projects/*/product_docs/extracted/*`];

/**
 * With the engineering agents (7.84.00, projects 3g3-b): the engineering rows an erasure reaches, each key and
 * attribute list held to lambda/jobs/retention/engineering_lineage.py and agent_memory.py (and the engineering
 * stores' own keys) by lambda/jobs/retention/test/test_engineering_erasure.py, which also records every call the job
 * sends against them. The engineering agents' fixed scope is `default` (lambda/engineering/connectors/identity.py
 * `WORKSPACE`), never a workspace of the multi-workspace design.
 *
 * - voc-agents: the issues' run claims' one partition, Query of the key, `feedback_id`, the claim's engineering run and
 *   the mark, and UpdateItem of those only (an erased review's id REMOVEd, `erased_evidence` set); never an agent, a run
 *   or a workflow row.
 * - voc-engineering, the lineage: Query of the runs list's month partitions and of each run's partition (its `META`
 *   only, by the key condition; IAM holds the Query to these attributes, so the run's board and conversation rows
 *   answer nothing else), and UpdateItem of a run's `feedback` and the mark only. IAM cannot pin the sort key: that
 *   update reaches any row of a run's partition, for those two attributes; the code updates `META` only.
 * - voc-engineering, the agents' memory (an erasure by email, lambda/engineering/agent_memory/erasure.py): Query of the
 *   memory partitions (the person's own, and each partition their `REF#` rows name, read whole to find the rows that
 *   name them), PutItem of the erasure's tombstone and delete record and of a re-keyed confirmation row (its attributes
 *   only), UpdateItem of the attributes that name a person, and DeleteItem in the memory partitions only (the person's
 *   rows, and a confirmation row re-keyed elsewhere); the delete is pinned by lib/customer-data-deletes.test.ts. IAM
 *   cannot pin the sort key: the put and the delete reach any memory row; the code holds them to the person's rows.
 *   voc-engineering is under the audit-row guard (lib/utils/audit-row-guard.ts): voc-retention puts only those two
 *   audit partitions, and no role changes or removes an `AUDIT#` row there.
 * - the user pool: AdminGetUser, one account by the erased address (the pool's email alias), never a listing (since
 *   7.170.00 in the reads policy of every build, `createRetentionWorker`).
 */
const ISSUE_CLAIM_ATTRIBUTES = ['pk', 'sk', 'feedback_id', 'engineering_run_id', 'erased_evidence'];
const ENGINEERING_RUN_ATTRIBUTES = ['pk', 'sk', 'feedback', 'erased_evidence'];
const AGENT_MEMORY_AUDIT_PARTITIONS = ['AUDIT#tombstone#agent_memory_person', 'AUDIT#delete'];
/** A person's refusals and their lifts (lambda/shared/agent_memory_lifts.py `TOMBSTONE_PK`, `LIFT_PK`), read by key. */
const AGENT_MEMORY_REFUSAL_PARTITIONS = ['AUDIT#tombstone#agent_memory_person',
  'AUDIT#tombstone_lift#agent_memory_person'];
const AGENT_MEMORY_UPDATE_ATTRIBUTES = ['pk', 'sk', 'author', 'prov_person', 'approved_by', 'by'];
/** A re-keyed confirmation row (erasure.py `CONFIRMATION_ATTRIBUTES`): the only item the memory partitions' put
 *  writes. IAM cannot pin the sort key: that put, and the delete there, reach any memory row of any memory partition;
 *  the code holds them to the erased person's own rows and the confirmation rows it re-keys (TENETS.md tenet 6). */
const AGENT_MEMORY_CONFIRMATION_ATTRIBUTES = ['pk', 'sk', 'source', 'comment_url', 'at'];
/**
 * The engineering tree's files the bundle carries (7.84.00): the memory's erasure and what it imports, nothing else
 * of it (its runtime, connectors and stores stay out: lambda/jobs/retention/test/test_engineering_erasure.py imports
 * the handler from exactly this bundle).
 */
export const RETENTION_ENGINEERING_FILES = ['engineering/__init__.py', 'engineering/rows.py',
  'engineering/agent_memory/__init__.py', 'engineering/agent_memory/erasure.py'];

/**
 * The prefixes the worker may delete under (and list versions of): the deployment's raw archive and kept Silver
 * versions (lambda/shared/silver_provenance.py), and each workspace's (`ws/{ws}/raw/`, `ws/{ws}/silver/`, one
 * workspace id per pattern: `WORKSPACE_ID_PATTERN`), which an erasure by email and a retention window reach too
 * (TENETS.md D5, legal obligations; lambda/shared/retention.py `reaches_workspaces`). A whole-source erasure, a
 * request about the deployment's own source, deletes there only the migrating default's copies of that source's
 * objects (`ws/{d}/raw/{source}/`, `ws/{d}/silver/{source}/`; shared/retention.py `migration_copy_key`, 3h-M2g1), and no
 * other workspace's (in code).
 */
const DELETE_PREFIXES = [RAW_LAYER_PREFIX, SILVER_HISTORY_PREFIX, WORKSPACE_RAW_LAYER_PREFIX,
  WORKSPACE_SILVER_HISTORY_PREFIX, WORKSPACE_EXPORTS_PREFIX] as const;
/** The Silver history's objects, the deployment's and one workspace id's (`ReadSilverHistory`, and the redacted versions' put). */
function silverHistoryObjects(bucket: s3.IBucket): string[] {
  return [SILVER_HISTORY_PREFIX, WORKSPACE_SILVER_HISTORY_PREFIX].map((prefix) => bucket.arnForObjects(`${prefix}*`));
}
export interface RetentionWorkerProps {
  uniqueName: (baseName: string) => string;
  layer: lambda.ILayerVersion;
  kmsKey: kms.IKey;
  feedbackTable: dynamodb.ITable;
  aggregatesTable: dynamodb.ITable;
  /** voc-radar: other brands' reviews, erased like our own (docs/radar.md). */
  radarTable: dynamodb.ITable;
  /** voc-projects: artifacts whose lineage names an erased item are marked. */
  projectsTable: dynamodb.ITable;
  /** voc-feature-requests: an erasure by email de-identifies the person's board requests and +1s. */
  featureRequestsTable: dynamodb.ITable;
  /** voc-workspaces: an erasure by email removes the email and name from the person's membership rows. */
  workspacesTable: dynamodb.ITable;
  /** voc-participants: an erasure by email erases the participants its address names (7.72.00). */
  participantsTable: dynamodb.ITable;
  /** voc-agents, in every build (VBF-2 part b): an erasure by email takes the person off the agents' and workflows'
   *  rows that record who created, saved, paused, archived or started them (lambda/jobs/retention/person_fields.py). */
  agentsTable: dynamodb.ITable;
  /** voc-watermarks: an erasure by email deletes the email inbox's per-sender counter rows of the address
   *  (lambda/jobs/retention/email_senders.py), by key only (`EMAIL_SENDER_PARTITIONS`). */
  watermarksTable: dynamodb.ITable;
  rawDataBucket: s3.IBucket;
  /** The user pool an erasure by email resolves its address in (AdminGetUser, at most two calls: as typed, then
   *  lower-cased): since 7.170.00 in every build, for
   *  the prioritization ballots (lambda/jobs/retention/board_ballots.py); with the engineering agents, for their memory
   *  too (7.84.00). */
  userPool: cognito.IUserPool;
  /** With the engineering agents only (7.84.00): the engineering tables an erasure reaches. */
  engineering?: RetentionEngineering;
  /** (8.00.00, W7b) voc-conversations and voc-memory: an erasure by email deletes the person's own conversations and
   *  personal memories (lambda/jobs/retention/person_own_data.py), their partitions only. */
  conversationsTable: dynamodb.ITable; memoryTable: dynamodb.ITable;
  /** (8.00.00, G66) The email inbox's bucket, by name, only with `-c inboundEmailDomain`: an erasure deletes the
   *  originals it reaches under `inbound-raw/` (retention-email-copies.ts). */
  inboundEmailBucketName?: string;
  /** (8.00.00, G75) voc-jobs: the lineage passes rewrite a persona job's result citing an erased id
   *  (lambda/jobs/retention/lineage_jobs.py; retention-review-copies.ts holds the grants). */
  jobsTable: dynamodb.ITable;
  /** (8.00.00, M3b) The deployment's primary language: the Silver pass's enrichment texts' (retention-silver-pii.ts). */
  primaryLanguage: string;
  /** (8.00.00, the review's cdk-iam-06) The Silver rewrite queue the worker consumes, the processor's requests
   *  (retention-rewrite-queue.ts). */
  silverRewriteQueue: sqs.IQueue;
}

/** What an erasure reaches of the engineering agents (projects 3g3-b): their runs' and claims' review ids, and the
 *  agents' memory of the erased address's person (resolved in the user pool, `userPool`). */
interface RetentionEngineering {
  engineeringTable: dynamodb.ITable;
  agentsTable: dynamodb.ITable;
  workspaceBucket?: s3.IBucket;   // (7.582.00) a reached run's objects: retention-engineering-objects.ts
}

/**
 * The engineering rows' grants (7.84.00; the constants above), built only with the engineering agents: the reads, the
 * attribute-held updates and the directory's read in a customer-managed policy of their own,
 * `RetentionEngineeringPolicy`, attached to this role alone (the walks' policy is close to its size quota); every put
 * and the delete in the role's own inline policy, as every other delete and audit put of the worker.
 */
function grantEngineeringAccess(worker: Construct, role: iam.Role, engineering: RetentionEngineering): iam.ManagedPolicy {
  const { engineeringTable, agentsTable } = engineering;
  const walks = new iam.ManagedPolicy(worker, 'RetentionEngineeringPolicy', {
    description: 'The retention worker\'s erasure of the engineering agents\' review ids and memory',
    roles: [role],
  });
  const partitions = engineeringErasurePartitionsOf();
  walks.addStatements(projectedQuery('QueryIssueRunClaims', agentsTable.tableArn, partitions.issueClaims,
    ISSUE_CLAIM_ATTRIBUTES));
  walks.addStatements(keyScopedWriteStatement(agentsTable, ['UpdateItem'], partitions.issueClaims,
    ISSUE_CLAIM_ATTRIBUTES, { noReturnValues: true }));
  walks.addStatements(projectedQuery('QueryEngineeringRuns', engineeringTable.tableArn, partitions.runReads,
    ENGINEERING_RUN_ATTRIBUTES));
  walks.addStatements(keyScopedWriteStatement(engineeringTable, ['UpdateItem'], partitions.runUpdates,
    ENGINEERING_RUN_ATTRIBUTES, { noReturnValues: true }));
  // (7.499.00, TENETS.md D5) An erasure by email's marker on an ended run's actors: retention-engineering-actors.ts.
  walks.addStatements(...engineeringActorStatements(engineeringTable, partitions.runReads));
  // (8.00.00, G70) The knowledge packs' people, in place: retention-engineering-knowledge.ts.
  grantKnowledgePacks(walks, engineeringTable, agentsTable, partitions);
  walks.addStatements(new iam.PolicyStatement({
    sid: 'QueryAgentMemory',
    actions: ['dynamodb:Query'],
    resources: [engineeringTable.tableArn],
    conditions: { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': partitions.agentMemory } },
  }));
  walks.addStatements(keyScopedWriteStatement(engineeringTable, ['UpdateItem'], partitions.agentMemory,
    AGENT_MEMORY_UPDATE_ATTRIBUTES, { noReturnValues: true }));
  // (8.00.00) The tombstone's key in its chain: the person's tombstones and their lifts, read by key
  // (lambda/shared/agent_memory_lifts.py `next_tombstone_sk`), so an erasure after an admin's lift refuses them again.
  walks.addStatements(new iam.PolicyStatement({
    sid: 'GetAgentMemoryRefusals',
    actions: ['dynamodb:GetItem'],
    resources: [engineeringTable.tableArn],
    conditions: { 'ForAllValues:StringEquals': { 'dynamodb:LeadingKeys': AGENT_MEMORY_REFUSAL_PARTITIONS } },
  }));
  // (The directory's AdminGetUser is in the reads policy since 7.170.00, in every build: createRetentionWorker.)
  // The role's own policy: the erasure's tombstone and delete record, a re-keyed confirmation row (its attributes
  // only) and the person's rows' deletes, one statement (8.00.00 per workspace: the inline policy's size, with every
  // workspace's partitions). A delete names no attribute, so the attributes' condition holds it to no more than before
  // (ForAllValues over none), and refuses one that would read or condition on any other.
  grantKeyScopedWrites(engineeringTable, role, ['PutItem'], AGENT_MEMORY_AUDIT_PARTITIONS);
  grantKeyScopedWrites(engineeringTable, role, ['PutItem', 'DeleteItem'], partitions.agentMemory,
    AGENT_MEMORY_CONFIRMATION_ATTRIBUTES);
  // (8.00.00) As every other writer of voc-agents: no write of the hard cap's, the connections' or an issue's trusted
  // triage rows (their writers are the Agents API and the engineering runtime): the role's Denies, once, in its
  // migration policy (createRetentionWorker).
  return walks;
}

/**
 * voc-projects for the worker: the two UpdateItem statements, the Queries of a workspace's and the deployment's
 * project partitions and the gap check's Query of the project index (each pinned by processing-stack-retention.test.ts
 * and evaluated by retention-policy-evaluation.test.ts), in the erasure walks' own customer-managed policy (`walk`,
 * 7.72.00): none of them deletes anything, and the role's inline policy, which keeps every delete and every audit put,
 * would otherwise pass its size quota. No Scan (7.93.00, projects 3g-d2: the Scan the deployment's walks fell back to
 * until the review registries' backfill had run is gone with that fallback; voc-datalake/scripts/projects/
 * backfill_review_registries.py Scans with the operator's own credentials).
 */
function grantProjectsAccess(walk: iam.ManagedPolicy, projectsTable: dynamodb.ITable): void {
  // 7.93.00 (3g-d2): the deployment's live projects on gsi1-by-type, for the keys only, so the walks can check that
  // PROJECT_IDS lists each one (a gap fails the job by name): the deployment's TYPE#PROJECT partition only, and a
  // Query that names no attribute (whole rows) refused.
  walk.addStatements(projectIndexKeysQuery(projectsTable, 'QueryDeploymentProjectIndexKeys'));
  // 7.93.00 (review round 2): each index page's projects looked up in PROJECT_IDS by one BatchGetItem, strongly
  // consistent. IAM holds it to PROJECT_IDS, and to pk and sk when the request names attributes; it cannot refuse a
  // batch that names none (BatchGetItem sends no dynamodb:Select, so the IfExists condition passes, and ForAllValues
  // passes an empty set): the code keeps it to the keys (lambda/jobs/retention/registries.py `_all_listed`, whose
  // projection a test records). A registry row names a project, never a person.
  walk.addStatements(new iam.PolicyStatement({
    sid: 'BatchGetDeploymentProjectRegistryKeys',
    actions: ['dynamodb:BatchGetItem'],
    resources: [projectsTable.tableArn],
    conditions: {
      'ForAllValues:StringEquals': {
        'dynamodb:LeadingKeys': PROJECT_REGISTRY_PARTITIONS, 'dynamodb:Attributes': PROJECT_REGISTRY_KEYS,
      },
      StringEqualsIfExists: { 'dynamodb:Select': 'SPECIFIC_ATTRIBUTES' },
    },
  }));
  // UpdateItem in two statements (7.43.00; jobs/retention/project_people.py, which a test holds to both; a third since
  // 8.00.00, product_text.py): the
  // lineage marks and the de-identification, each on the deployment's and one workspace id's partitions of its rows
  // only (7.48.00); no other attribute of a project row can be rewritten.
  // Neither asks for returned values (`dynamodb:ReturnValues` `NONE`), so neither reads a row back beyond its attributes.
  // The table key's actions are the role's own (kmsKey.grantEncryptDecrypt).
  walk.addStatements(keyScopedWriteStatement(projectsTable, ['UpdateItem'], LINEAGE_UPDATE_PARTITIONS,
    LINEAGE_UPDATE_ATTRIBUTES, { noReturnValues: true }));
  walk.addStatements(keyScopedWriteStatement(projectsTable, ['UpdateItem'], PEOPLE_UPDATE_PARTITIONS,
    PEOPLE_UPDATE_ATTRIBUTES, { noReturnValues: true }));
  // (8.00.00, G99) and the product rows' text, a third statement on the projects' partitions alone.
  walk.addStatements(keyScopedWriteStatement(projectsTable, ['UpdateItem'], LINEAGE_UPDATE_PARTITIONS,
    PRODUCT_TEXT_UPDATE_ATTRIBUTES, { noReturnValues: true }));
  // 7.43.00 (projects 3g-b): a workspace's projects are read by Query only, of that workspace's partitions on the
  // table (no index, no Scan): the lineage marks of its erased items and an erasure by email's addresses; the code
  // writes a workspace's rows through the workspace layer only.
  walk.addStatements(new iam.PolicyStatement({
    sid: 'QueryWorkspaceProjects',
    actions: ['dynamodb:Query'],
    resources: [projectsTable.tableArn],
    conditions: { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': RETENTION_PROJECT_PARTITIONS } },
  }));
  // 7.48.00 (projects 3g-d): the deployment's own projects by Query too, on the table (a deleted project's META is off
  // gsi1-by-type, so its registry, PROJECT_IDS, lists the projects; the index above only checks the registry), each
  // project's, series' and link's own partition and the deployment's project, link and series registries, of
  // DEPLOYMENT_QUERY_ATTRIBUTES only.
  walk.addStatements(new iam.PolicyStatement({
    sid: 'QueryDeploymentProjects',
    actions: ['dynamodb:Query'],
    resources: [projectsTable.tableArn],
    conditions: {
      'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': RETENTION_DEPLOYMENT_PARTITIONS },
      'ForAllValues:StringEquals': { 'dynamodb:Attributes': DEPLOYMENT_QUERY_ATTRIBUTES },
      // Without it a Query that names no attribute would pass the ForAllValues test above and read whole rows.
      StringEquals: { 'dynamodb:Select': 'SPECIFIC_ATTRIBUTES' },
    },
  }));
}

/**
 * A workspace's erasure finds its items by index, no Scan except its two fallbacks (7.96.00): the two filtered
 * keys-only Queries above (each its index, one workspace id's partitions of it, its keys and the filter's attributes,
 * a projection required) and the workspace `META`'s
 * `created_at`, where its day walk starts (the category reprocess's read, lib/utils/workspace-resolution-grants.ts
 * `WORKSPACE_CREATED_AT_ATTRIBUTES`), in the reads policy: none deletes or puts, the role's inline policy (every delete
 * and audit put) grows by none of them, and the walks' policy has no room left for them (5,503 of its 6,144).
 */
function grantFeedbackIndexReads(reads: iam.ManagedPolicy, feedbackTable: dynamodb.ITable,
  workspacesTable: dynamodb.ITable): void {
  for (const [sid, index, partition, keys] of [['QueryWorkspaceFeedbackDays', FEEDBACK_DAY_INDEX, 'DATE',
    FEEDBACK_DAY_INDEX_KEYS], ['QueryWorkspaceFeedbackIds', FEEDBACK_ID_INDEX, 'FEEDBACK', FEEDBACK_ID_INDEX_KEYS]] as const) {
    reads.addStatements(new iam.PolicyStatement({
      sid, actions: ['dynamodb:Query'], resources: [`${feedbackTable.tableArn}/index/${index}`], conditions: {
        'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': [`WS#${WORKSPACE_ID_PATTERN}#${partition}#*`] },
        'ForAllValues:StringEquals': { 'dynamodb:Attributes': [...keys, ...FEEDBACK_ERASE_FILTER_ATTRIBUTES] },
        StringEquals: { 'dynamodb:Select': 'SPECIFIC_ATTRIBUTES' },
      } }));
  }
  reads.addStatements(workspaceAttributeReadStatement(workspacesTable, WORKSPACE_CREATED_AT_ATTRIBUTES));
}

/** The worker; the caller wires its erasure-end notices (lib/utils/realtime.ts). */
export function createRetentionWorker(scope: Construct, id: string, props: RetentionWorkerProps): lambda.Function {
  // A plain construct with the same id keeps every logical id the class form had.
  const worker = new Construct(scope, id);
  const {
    uniqueName, kmsKey, feedbackTable, aggregatesTable, radarTable, projectsTable, featureRequestsTable, workspacesTable,
    participantsTable, rawDataBucket,
  } = props;
  const functionName = uniqueName(RETENTION_FUNCTION_BASE_NAME);

  const role = workerRole(worker, 'RetentionRole');
  // (8.00.00) The role's Denies, in a policy of their own attached to this role alone: the inline policy keeps every
  // delete and put, and with the guards' Denies beside them (the audit rows', the one-writer rows') it would pass the
  // size at which CDK splits it. The guards write theirs here (lib/utils/audit-row-guard.ts `guardDeniesIn`); a Deny
  // binds wherever it is attached. A workspace's S3 import originals (one file holds many people's rows): no path of
  // this role deletes one, so IAM refuses it too; (8.00.00, G91, the owner's answer of 2026-12-28) the Deny is narrowed
  // to everyone but the rewrite path, which reaches them through a role of its own (retention-import-rewrite.ts).
  // (A child of the role, `<role>DeniesPolicy`: the role's own, as CDK's `<role>OverflowPolicy<n>` would be.) The
  // plugin config history guard's Deny goes here too (lib/utils/history-row-guard.ts), not in a policy of its own:
  // with the engineering agents the role attaches 10 managed policies (its nine and VocCoreStack's `jobs` publish
  // policy), IAM's default quota per role.
  const denies = new iam.ManagedPolicy(role, 'DeniesPolicy', {
    description: 'The retention worker\'s Denies: a workspace\'s S3 import originals, and the audit and one-writer rows '
      + 'of the tables it writes',
    roles: [role],
    statements: [new iam.PolicyStatement({
      sid: 'DenyWorkspaceImportOriginalDeletes',
      effect: iam.Effect.DENY,
      actions: ['s3:DeleteObject', 's3:DeleteObjectVersion'],
      // A workspace's S3 import originals (plugins/_shared/raw_original.py `S3_IMPORT_SOURCE`).
      resources: [rawDataBucket.arnForObjects(`${WORKSPACE_RAW_LAYER_PREFIX}s3_import/*`)],
    })],
  });
  guardDeniesIn(role, denies);
  // The table itself, never its indexes, in the role's own policy (7.72.00, for two reasons: least privilege, no index
  // read, and the inline quota, which the index ARNs the grant named weighed on). Since 7.96.00 a workspace's erasure
  // reads two of the indexes, from the reads policy only (grantFeedbackIndexReads): a workspace's partitions, filtered,
  // keys only, every hit read again from the table by the GetItem here and decided on that row (least privilege),
  // and nothing added here (the quota).
  role.addToPrincipalPolicy(new iam.PolicyStatement({
    actions: ['dynamodb:GetItem', 'dynamodb:Query', 'dynamodb:Scan', 'dynamodb:DeleteItem'],
    resources: [feedbackTable.tableArn],
  }));
  aggregatesTable.grant(role, 'dynamodb:GetItem', 'dynamodb:PutItem', 'dynamodb:UpdateItem', 'dynamodb:Query',
    'dynamodb:BatchGetItem');
  // (8.00.00, W7b) The morning briefs (lambda/jobs/retention/briefs.py): for each review it deletes, an erasure puts its
  // mark and Queries the citation index (PutItem, Query above), redacts each brief row named (UpdateItem; a brief row
  // is never deleted: retention-policy-evaluation.test.ts) and deletes that review's index rows (the DeleteItem below,
  // `BRIEFCITE_PARTITIONS` only). The backfill's Scan, once per deployment, reads the keys alone
  // (`briefKeysScanStatement`, in `RetentionListingsPolicy` below: brief_backfill.py; each brief row it finds is then
  // read by key, the GetItem above).
  // The forms' test responses are not feedback items (voc-aggregates, FEEDBACK_FORM_TEST / WS#{ws}#FEEDBACK_FORM_TEST,
  // {form_id}#…), and retention and erasure reach them too: the delete is pinned to their own partitions, which hold
  // nothing else (IAM pins a partition, never a sort-key prefix: in the forms partition it would reach every form's
  // definition). The Query above reads them.
  // 7.170.00: and the prioritization boards' partitions, where an erasure by email deletes the person's ballots
  // (`BOARD_PARTITIONS`), in the same statement (the inline policy's size); and (the D5 row of 7.447.00's fix) a
  // workspace's watermark directory, where an erasure by email deletes each of its sender rows' directory rows
  // (`WATERMARK_DIRECTORY_PARTITIONS`: IAM cannot pin the sort key, the code deletes `email_intake#sender#…` only);
  // since 8.00.00 (G164) the senders' own listing (`SENDER_DIRECTORY_PARTITIONS`), the watermarks' one kept for the
  // rows of before the upgrade until they expire.
  // (8.00.00, G69) and the erased person's editor rows of other people's flags (`USERFLAGS#{sub}` / `EDITED#…`,
  // lambda/jobs/retention/flag_editors.py): IAM cannot pin the sort key, the code deletes `EDITED#` rows only, never a
  // flag row (the person's way of working stays: tenet 3). (8.00.00, G177) And a deleted pending review's registry row
  // (`ENRICH_PENDING_PARTITIONS`: its key, source, date and outage cause; lambda/jobs/retention/copies.py).
  grantKeyScopedWrites(aggregatesTable, role, ['DeleteItem'], [...BRIEFCITE_PARTITIONS, ...FORM_TEST_RESPONSES_PARTITIONS,
    ...SENDER_DIRECTORY_PARTITIONS, ...WATERMARK_DIRECTORY_PARTITIONS, ...BOARD_PARTITIONS, ...IDENTITY_PARTITIONS,
    ...FLAG_EDITOR_PARTITIONS, ...ENRICH_PENDING_PARTITIONS]);
  // (8.00.00) A workspace erasure job's review lists, in the workspace's own audit (`ONE_WORKSPACE_AUDIT_PARTITION`): an
  // audit put, so in this inline policy with every other (the managed ones read and update only). The role holds the
  // table key's actions already (kmsKey above is the tables' key), so the bare statement, with no key grant of its own.
  role.addToPrincipalPolicy(keyScopedWriteStatement(workspacesTable, ['PutItem'], [ONE_WORKSPACE_AUDIT_PARTITION]));
  // The email inbox's sender rows themselves (voc-watermarks): DeleteItem alone, by key, on their partitions only
  // (lib/stacks/retention-email-senders.ts). Every delete stays in this inline policy.
  // (8.00.00, G66, G67) and the content rows and copies rows an erasure reaches (retention-email-copies.ts)
  grantKeyScopedWrites(props.watermarksTable, role, ['DeleteItem'],
    [...EMAIL_SENDER_PARTITIONS, ...EMAIL_COPY_PARTITIONS]);
  // (8.00.00, G69) An erasure by email deletes the approver's plan cap row (voc-agents `PLANCAP#{sub}` / `META`, a count
  // of their active plans, after its tombstone: lambda/jobs/retention/plan_approvers.py), by key, on those partitions
  // only (shared/plans_store.py takes and gives back a slot on no row safely).
  grantKeyScopedWrites(props.agentsTable, role, ['DeleteItem'], PLAN_CAP_PARTITIONS);
  // voc-radar: its DeleteItem here, with every delete; its Scan (8.00.00, W7b) in the listings policy below, the inline
  // policy's margin under CDK's split.
  role.addToPolicy(new iam.PolicyStatement({ actions: ['dynamodb:DeleteItem'], resources: [radarTable.tableArn] }));
  // The erasure walks' reads and updates (voc-projects, the product documents, the participants' reads), none a delete
  // or a put, in a policy of their own (7.72.00): with the participants' grants the role's inline policy, which keeps
  // every delete and audit put, would pass its size quota (CDK would then move its last statements, the raw bucket's
  // deletes among them, to an overflow policy of its own choosing).
  const walks = new iam.ManagedPolicy(worker, 'RetentionWalksPolicy', {
    description: 'The retention worker\'s erasure walks: reads, and updates that delete nothing',
    roles: [role],
  });
  grantProjectsAccess(walks, projectsTable);
  // (8.00.00, W7b) the Radar version bump (an update that deletes nothing), here rather than in the inline policy, which
  // keeps every delete and its margin under CDK's split with the erased person's own rows' delete
  walks.addStatements(cacheVersionBumpStatement(radarTable, RADAR_VERSION_PARTITION));
  // Boards: read + de-identify a request; RE-KEY an erased +1 (one transaction: Put the de-identified row under a new
  // random id, Delete the email-derived one), so Put/Delete are pinned to the request partitions (FR#*, and a
  // workspace's WS#{ws}#FR#*), never boards.
  // 7.84.00: the boards' and the memberships' reads and updates, none a delete or a put, in a customer-managed policy
  // of their own, `RetentionReadsPolicy`, built in every build and attached to this role alone: the role's inline
  // policy keeps every delete and audit put, and with the engineering agents' puts and delete it would otherwise pass
  // the size at which CDK splits it (the walks' policy is near its own quota). 7.96.00: and a workspace erasure's
  // keys-only reads of voc-feedback's day and id indexes and of a workspace's created_at (grantFeedbackIndexReads).
  const reads = new iam.ManagedPolicy(worker, 'RetentionReadsPolicy', {
    description: 'The retention worker\'s board and membership reads and de-identifying updates, and a workspace '
      + 'erasure\'s keys-only feedback index reads: no delete, no put',
    roles: [role],
  });
  grantFeedbackIndexReads(reads, feedbackTable, workspacesTable);
  // Radar's brand claims, R2: a workspace's own Radar version after the run erased one of its Radar reviews (an update
  // on its `WS#{ws}#SETTINGS#radar` partition only, the API's and the processor's grant: lib/utils/cache-version-grants.ts),
  // and only the version row's attributes (lambda/shared/data_version.py `_bump`: `ADD v`, `SET updated_at`), so the
  // worker cannot rewrite the workspace's brand list or scan settings beside it, asking for no returned values.
  reads.addStatements(keyScopedWriteStatement(radarTable, ['UpdateItem'], [WORKSPACE_RADAR_SETTINGS_PARTITION],
    RADAR_VERSION_ATTRIBUTES, { noReturnValues: true }));
  reads.addStatements(new iam.PolicyStatement({
    sid: 'ReadAndDeidentifyBoards',
    actions: ['dynamodb:Scan', 'dynamodb:GetItem', 'dynamodb:Query', 'dynamodb:UpdateItem'],
    // (the table; a workspace erasure's keys-only Query of the listing index is retention-board-grants.ts's, in
    // RetentionMigrationPolicy)
    resources: [featureRequestsTable.tableArn],
  }));
  grantKeyScopedWrites(featureRequestsTable, role, ['PutItem', 'DeleteItem'], [...FEATURE_REQUEST_PARTITIONS]);
  // Workspace memberships (lambda/jobs/retention/members.py): find the rows that hold the erased email (Scan: no
  // email index), then REMOVE email and name, on `WS#*` and those two attributes only, asking for no returned values.
  reads.addStatements(new iam.PolicyStatement({
    sid: 'ScanWorkspaceMemberships', actions: ['dynamodb:Scan'], resources: [workspacesTable.tableArn],
  }));
  reads.addStatements(keyScopedWriteStatement(workspacesTable, ['UpdateItem'], [WORKSPACE_PARTITIONS],
    MEMBER_PERSON_ATTRIBUTES, { noReturnValues: true }));

  // 7.345.00: an erasure by name or of a whole source also reaches the migration's default while it is migrating
  // (lambda/jobs/retention/form_tests.py): the `default` slug's guard names it, then the status read below says
  // `migrating`. One key, its workspace id only, in a policy of its own, attached to this role alone: the role's
  // inline policy keeps its margin under CDK's split, and the walks' and reads' policies are at their quota with the
  // engineering agents. The migration's later reaches (default's copies of other families) join it.
  // The status read itself (a workspace's META status, before its export lock is taken, lambda/jobs/retention/
  // exports.py: no lock row for a workspace that is deleting or deleted; and the default's `migrating` above) is a
  // read only, held here since the D5 row of 7.447.00's fix, whose delete on voc-watermarks took the inline policy
  // past its size margin (the reads policy is at its quota).
  const migration = new iam.ManagedPolicy(worker, 'RetentionMigrationPolicy', {
    description: 'The retention worker\'s reads of the migration into default: the default slug\'s guard, its '
      + 'workspace id only, and M3\'s mark, where the deployment moved only, and the freeze row, its keys and M3\'s '
      + 'hold only; '
      + 'and of a workspace\'s status',
    roles: [role],
    statements: [
      workspaceAttributeReadStatement(workspacesTable, DEFAULT_GUARD_ATTRIBUTES, [DEFAULT_GUARD_PARTITION]),
      // 7.460.00: and past the mark, once M3's mark names that workspace (one key, three attributes), only while the
      // freeze row stands (its keys, and M3's hold below): from the mark to the opening of writes.
      workspaceAttributeReadStatement(workspacesTable, MIGRATION_MARK_READ_ATTRIBUTES, [MIGRATION_MARK_PARTITION]),
      // 7.533.00: and M3's hold on that row (its holder, held_at, hold_until): a run of the deployment's scope
      // waits while it stands (lambda/jobs/retention/migration_hold.py, TENETS.md D5).
      migrationHoldReadStatement(workspacesTable),
      savedReviewLinksStatement(workspacesTable, `WS#${WORKSPACE_ID_PATTERN}`),   // 7.539.00
      workspaceStatusReadStatement(workspacesTable),
      goneReadStatement(workspacesTable, `WS#${WORKSPACE_ID_PATTERN}`),   // 7.611.00: erase_gone_copies' records
      // 7.506.00: and a workspace's own erasure's Query of its board listing, keys alone (retention-board-grants.ts).
      workspaceBoardListingStatement(featureRequestsTable),
      // (8.00.00, G104) A +1 delete record's workspace copy (`AUDIT#WS#{one id}`) has its email-derived id replaced,
      // the copy's own update (lambda/jobs/retention/support_audit_ids.py): those attributes only, no returned values.
      // The deployment's record is updated by `ReadAndDeidentifyBoards` (the reads policy); the audit-row guard denies
      // every other change of an audit row (lib/utils/audit-row-guard.ts AUDIT_ID_REPLACERS).
      keyScopedWriteStatement(workspacesTable, ['UpdateItem'], [ONE_WORKSPACE_AUDIT_PARTITION],
        AUDIT_ID_REPLACEMENT_ATTRIBUTES, { noReturnValues: true }),
    ],
  });
  // VBF-2: an erasure by email takes the person off the rows that record who saved or started them, in a policy of
  // its own (the walks' and reads' policies are at their quota): lib/stacks/retention-people-fields.ts.
  const peopleFields = peopleFieldsPolicy(worker, role, radarTable, props.agentsTable, projectsTable);
  // (8.00.00, G113) The layout backfills' plans step: its Scan in the migration policy, its put inline.
  grantLayoutBackfills(role, migration, props.agentsTable);
  // (8.00.00, review retention-04 #2) A waiting plan step whose write names the erased address, declined, inline.
  grantPlanStepDeclines(role, props.agentsTable);
  // (8.00.00) As every other writer of voc-agents (the people fields' updates in every build, the engineering policy's
  // with the agents): no write of an issue's trusted triage rows or a Kiro key's listings, their writer being the
  // engineering runtime (lib/stacks/hard-cap-guard.test.ts). Once for the role, here, where there is room (each of its
  // policies is its alone; a Deny binds wherever it is attached). The hard cap's and the connections' Deny is the
  // role's own copy, with its one exception (8.00.00, stream R3D): in the Silver pass's policy, below.
  migration.addStatements(...triageAndListingDenyStatements(props.agentsTable));
  // (7.582.00) The worker's S3 listings, reads only, in a policy of their own, attached to this role alone: its inline
  // policy, which keeps every delete, keeps its margin under CDK's split with the engineering runs' objects' delete.
  const listings = new iam.ManagedPolicy(worker, 'RetentionListingsPolicy', {
    description: 'The retention worker\'s S3 listings: the raw archive\'s versions, a workspace export\'s open uploads '
      + 'and, with the engineering agents, a reached engineering run\'s objects\' versions',
    roles: [role],
  });
  // 7.72.00 (projects 3g2): an erasure by email erases the participants its address names (participants.py).
  grantParticipantsAccess(role, { walks, reads, keyReads: listings }, participantsTable);
  // (Q7) The participants' key reads moved from the walks' policy to the listings one: CloudFormation updates the
  // listings policy first, so no deploy step holds the role without them (retention-role-permissions.test.ts pins
  // that the move changed nothing the role may do).
  walks.node.addDependency(listings);
  // 7.170.00: an erasure by email resolves its address to one account of the user pool (the prioritization ballots'
  // person, board_ballots.py; with the engineering agents, their memory's too, agent_memory.py): AdminGetUser by the
  // address as its username (the pool resolves an email alias there), at most two calls (as typed, then lower-cased),
  // never a listing. In every build since
  // 7.170.00 (before it, only with the engineering agents, in their policy), in the reads policy.
  reads.addStatements(new iam.PolicyStatement({ sid: 'GetUserForErasure', actions: ['cognito-idp:AdminGetUser'],
    resources: [props.userPool.userPoolArn] }));
  // 7.84.00 (projects 3g3-b), with the engineering agents only: the engineering runs' and claims' review ids and the
  // agents' memory (grantEngineeringAccess).
  const engineeringPolicy = props.engineering ? grantEngineeringAccess(worker, role, props.engineering) : undefined;
  kmsKey.grantEncryptDecrypt(role);
  // 7.43.00: an erasure by email reads a workspace's product documents (a text upload, its extracted text) to list
  // for review those that hold the address (lambda/jobs/retention/project_people.py); read only, nothing written.
  // 7.48.00: and the deployment's product documents' extracted text (every kind has one there), never an upload.
  // In the erasure walks' policy (7.72.00); since 8.00.00 in the reads policy, the walks' being at its quota.
  // (8.00.00, G95) An erasure by author, email or CSV row reads the kept Silver versions of the items whose such value
  // a correction replaced, to delete those that hold the erased value (lambda/jobs/retention/silver_history.py); read
  // only, of the Silver history's prefixes: the listing and the deletes are the raw deletes' grants.
  reads.addStatements(new iam.PolicyStatement({
    sid: 'ReadSilverHistory',
    actions: ['s3:GetObject'],
    resources: silverHistoryObjects(rawDataBucket),
  }));
  reads.addStatements(new iam.PolicyStatement({
    sid: 'ReadWorkspaceProductDocuments',
    actions: ['s3:GetObject'],
    resources: [...WORKSPACE_PRODUCT_DOC_READS, ...DEPLOYMENT_PRODUCT_DOC_READS, ...LIBRARY_TEXT_READS]
      .map((key) => rawDataBucket.arnForObjects(key)),
  }));
  // (8.00.00, W7b) voc-radar's Scan (the inline policy keeps its delete); the walk of every workspace by id, the
  // briefs' citation backfill's keys-only Scan, the person's own rows and the conversations and memories citing an
  // erased review (retention-person-data.ts `grantErasureCopies`).
  const reviewCopies = grantErasureCopies(worker, role, { listings, personMemoryReads: migration }, props);
  // 7.43.00: an erasure by email walks every listed workspace's projects, read from the platform's listing (one paged
  // Query of `WORKSPACES`, and at its end a filtered one of the rows renamed or created meanwhile: the same partition,
  // no attribute condition, so no other grant; lambda/jobs/retention/workspaces.py; Q7: the table's and the by-id
  // index's in one statement, grantErasureCopies'). And a job that names a workspace reads that workspace's Radar
  // reviews by its owner list, never a Scan (lambda/jobs/retention/radar_walk.py): a Query of one workspace id's
  // `RADAR_OWNED` list and `RADAR#*` partitions. (8.00.00) Here, a keys-only read beside the walk by id and the Radar
  // Scan, rather than in the reads policy, which is at its size quota.
  listings.addStatements(
    new iam.PolicyStatement({
      sid: 'QueryWorkspaceRadarReviews', actions: ['dynamodb:Query'], resources: [radarTable.tableArn],
      conditions: { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': WORKSPACE_RADAR_REVIEW_PARTITIONS } },
    }));
  listings.addStatements(new iam.PolicyStatement({
    sid: 'ListRawArchiveVersions',
    actions: ['s3:ListBucketVersions'],
    resources: [rawDataBucket.bucketArn],
    conditions: { StringLike: { 's3:prefix': DELETE_PREFIXES.map((prefix) => `${prefix}*`) } },
  }));
  // The raw archive's and the Silver history's deletes, a workspace export's open uploads aborted and the redacted
  // Silver versions' put, with the role's other object writes (retention-object-writes.ts `grantArchiveWrites`).
  grantArchiveWrites(role, rawDataBucket, { deletePrefixes: DELETE_PREFIXES, exportsPrefix: WORKSPACE_EXPORTS_PREFIX,
    silverObjects: silverHistoryObjects(rawDataBucket) });
  // ListBucketMultipartUploads takes no `s3:prefix` condition (the Service Authorization Reference lists that key for
  // ListBucket and ListBucketVersions only), so it is granted on the bucket unconditioned: it reaches the keys and
  // upload ids of the bucket's open uploads, no object data. The code lists one workspace's exports prefix only
  // (lambda/shared/ws_repo.py `ExportObjects.open_uploads`), and the abort is held to `ws/{one id}/exports/*` above.
  listings.addStatements(new iam.PolicyStatement({
    sid: 'ListWorkspaceExportUploads',
    actions: ['s3:ListBucketMultipartUploads'],
    resources: [rawDataBucket.bucketArn],
  }));
  grantEngineeringObjects(role, listings, props.engineering?.workspaceBucket, erasureScopesOf());   // (7.582.00)
  grantVoiceScratchErasure(worker, role, listings, rawDataBucket);   // (the owner's "Fix it first", 12-13)
  grantQuarantineErasure(role, listings, rawDataBucket);   // (8.00.00, G210: retention-quarantine.ts)
  grantWholeFileRewrites(role, listings, rawDataBucket);   // (8.00.00, G91, G92: retention-whole-files.ts)
  // (8.00.00, G91) a workspace's S3 import originals, rewritten through a role of their own (the Deny above)
  const importRewriteRole = createImportRewriteRole(worker, role, rawDataBucket, kmsKey);
  // (8.00.00, M3b) A passed pii_check recheck's window rewrites each kept Silver version (its put above) once it is
  // checked strictly on its own text: Comprehend and, for a `pii_llm` source, the enrichment surface's pinned model, in
  // a policy of their own (retention-silver-pii.ts).
  const silverPass = grantSilverPiiPass(worker, role, props.primaryLanguage);
  // (8.00.00, stream R3D; TENETS.md D1, D5) The administrators' names and typed reasons on the engineering settings',
  // the setup guide's and the repository connections' rows, which an erasure by email rewrites in place, and the
  // role's copy of the hard cap's Deny with that one exception (retention-engineering-knowledge.ts
  // `grantAdministratorRows`). In the Silver pass's policy, the one of the role's with room: the role is at IAM's ten
  // managed policies with the engineering agents, and a policy's description or id is never changed (a replaced
  // policy would be the eleventh while both exist). Without the engineering agents no such row exists, and the role
  // keeps the Deny alone, as every writer of voc-agents does (hard-cap-guard.test.ts).
  grantAdministratorRows(silverPass.policy, props.agentsTable,
    props.engineering ? engineeringErasurePartitionsOf() : undefined);
  // (8.00.00, G66) the email inbox's copies rows and originals (retention-email-copies.ts)
  const emailCopiesEnvironment = grantEmailCopies(role, listings, props.watermarksTable, props.inboundEmailBucketName);
  // Self hand-over before the 15-minute ceiling, by name (a GetAtt on the function from its own role's policy would
  // be a CloudFormation cycle); (8.00.00, W7b) in the listings policy, the inline one's margin under CDK's split.
  listings.addStatements(invokeByNameStatement(cdk.Stack.of(worker), [functionName], 'SelfInvoke'));
  // (8.00.00, G120 and G79) The erased person's accounts are deleted by the users API (VocApiStack), invoked by name, one
  // synchronous call per erasure by email (lambda/jobs/retention/accounts.py): the worker holds no Cognito delete.
  const usersFunctionName = uniqueName(USERS_API_FUNCTION_BASE_NAME);
  listings.addStatements(invokeByNameStatement(cdk.Stack.of(worker), [usersFunctionName], 'InvokeUsersForAccounts'));

  const fn = createRetentionFunction(worker, props, { functionName, usersFunctionName, role, migration,
    code: retentionCode(RETENTION_ENGINEERING_FILES), emailCopiesEnvironment, silverPiiEnvironment: silverPass.environment });
  fn.addEnvironment(REWRITE_ROLE_ENV, importRewriteRole.roleArn);
  // The function waits for its managed policies as it waits for the role's own (an invocation before one is attached
  // would fail its first read: the walks' Query, the migration's guard GetItem).
  fn.node.addDependency(walks, reads, migration, peopleFields, listings, denies, silverPass.policy, reviewCopies);
  if (engineeringPolicy) fn.node.addDependency(engineeringPolicy);
  writeObjectWritesAfterDefault(role);   // (2026-12-29: a deploy that moves statements between them fits at each step)
  // (8.00.00, the review's cdk-iam-06) the processor's Silver rewrite requests, its consume grant in the migration
  // policy, which has room (retention-rewrite-queue.ts)
  consumeSilverRewrites(worker, fn, props.silverRewriteQueue, migration);

  // (8.00.00) Every other managed policy of the worker is this role's alone: their guards' Denies go to `denies` too,
  // joined where they repeat (lib/utils/role-denies.ts), so each keeps its quota for its grants.
  ownPoliciesDenyIn(role, worker.node.findAll()
    .filter((construct): construct is iam.ManagedPolicy => construct instanceof iam.ManagedPolicy && construct !== denies));
  createHoldAlarmSchedules(worker, uniqueName, functionName);   // 7.534.00: the alarm at M3's hold's end
  scheduleWorker(worker, 'RetentionSchedule', fn, uniqueName('voc-retention-schedule'),
    // 04:15 UTC — after the memory retention run (03:15), off the quarter-hour ticks.
    events.Schedule.cron({ hour: '4', minute: '15' }),
    events.RuleTargetInput.fromObject({ mode: 'retention' }));
  // (8.00.00, G124) the engineering transcripts' daily expiry, its deletes recorded first (no fixed cost).
  scheduleEngineeringTranscripts(worker, fn, uniqueName, props.engineering?.workspaceBucket);
  return fn;
}
