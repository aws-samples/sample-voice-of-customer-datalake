/**
 * The projects API's DynamoDB grants (8.00.00, G148), its role's, which its assist twin shares (api-assist-workers.ts).
 *
 * Reads: exactly the reads its code makes on each table, in a customer-managed policy of VocCoreStack
 * (api-core-policies.ts): they name VocCoreStack's tables only and write nothing, so they cost VocApiStack no resource
 * and the role's inline policy no room (its 70% size check, api-stack-mcp.test.ts).
 *
 * Writes: inline (a table the audit-row guard covers, lib/utils/audit-row-guard.ts), on voc-projects and voc-jobs pinned
 * by `dynamodb:LeadingKeys` to the partition families the code writes, the deployment's and one workspace id's, instead
 * of the whole table: so it can no longer write or delete another role's rows there, a global MCP token's (`MCPGTOKEN`)
 * among them. IAM pins the partition, not the sort key: the deployment's `DOCSHARE_IDS` also holds the review
 * registries' marker row (`MIGRATION#review-registries`, review-registries-marker.ts), which only the code keeps out,
 * as before. The families
 * are audited by lambda/api/test/test_projects_write_families.py: every partition the projects API's modules build is
 * classified there, by table, and each one on voc-projects or voc-jobs must be in these lists (a new family fails it
 * until it is), and each family here must be built by the code (a stale one fails it too).
 */
import * as iam from 'aws-cdk-lib/aws-iam';
import { exactReadStatement, grantKeyScopedWrites, grantWrites, type TableWrite } from '../utils/table-write-grants';
import type { ApiStackContext } from './api-context';
import { corePolicyFor } from './api-core-policies';
import { WORKSPACE_ID_PATTERN } from './core-buckets';

/** The VocCoreStack policy that holds the projects API's table reads. */
export const PROJECTS_API_TABLE_READS_POLICY_ID = 'ProjectsApiTableReadsPolicy';

/** voc-feedback's feedback-id index (lambda/shared/indexes.py FEEDBACK_BY_ID_INDEX, VocCoreStack's gsi4): the one the
 *  persona and research wizards' live estimate samples by Scan (lambda/shared/persona_feedback_preview.py). */
export const FEEDBACK_ID_INDEX = 'gsi4-by-feedback-id';

/**
 * The voc-projects partition families the projects API writes, the deployment's: a project's partition (its META,
 * personas, documents, research, prototypes, product sources and proposals, voice pointers; the company persona
 * library, `PROJECT#company_personas`), its document versions, a series' comments, a review link's rate rows, a review
 * link (and a workspace link's routing row, which names no workspace), the registries of links, projects and commented
 * series, a workspace project's id claim (it names no workspace), a voice session, the Documents Library and its
 * passages, and the delete records and product accepts' audit rows (the role is their audit writer).
 */
export const PROJECTS_API_PROJECT_FAMILIES = [
  'PROJECT#*', 'DOCUMENT_VERSIONS#PROJECT#*', 'DCOMMENTS#*', 'DCRATE#*', 'DOCSHARE#*', 'DOCSHARE_IDS', 'PROJECT_IDS',
  'COMMENT_SERIES_IDS', 'PROJECT_ID#*', 'VOICE#*', 'LIBRARY', 'LIBRARY_CHUNKS#*', 'AUDIT#delete',
  'AUDIT#product_context',
] as const;

/** The same families inside one workspace (`WS#{one id}#…`, written through the workspace layer only: shared/ws_repo.py). */
export const PROJECTS_API_WORKSPACE_PROJECT_FAMILIES = [
  'PROJECT#*', 'DOCUMENT_VERSIONS#PROJECT#*', 'DCOMMENTS#*', 'DCRATE#*', 'DOCSHARE#*', 'DOCSHARE_IDS', 'PROJECT_IDS',
  'LIBRARY', 'LIBRARY_CHUNKS#*', 'AUDIT#product_context',
] as const;

/** voc-jobs: a project's job rows (shared/jobs.py, shared/assist_jobs.py, a project delete's sweep), the deployment's
 *  and a workspace's; never another API's owned assists (`ASSIST#{sub}`). */
export const PROJECTS_API_JOB_FAMILIES = ['PROJECT#*'] as const;
export const PROJECTS_API_WORKSPACE_JOB_FAMILIES = ['PROJECT#*'] as const;

/** `families` inside one workspace id (`WORKSPACE_ID_PATTERN`, never `WS#*`: IAM's `*` also matches `#`). */
const inOneWorkspace = (families: readonly string[]): string[] =>
  families.map((family) => `WS#${WORKSPACE_ID_PATTERN}#${family}`);

/** The `dynamodb:LeadingKeys` the projects API's voc-projects writes are pinned to. */
export const PROJECTS_API_PROJECT_PARTITIONS: readonly string[] = [
  ...PROJECTS_API_PROJECT_FAMILIES, ...inOneWorkspace(PROJECTS_API_WORKSPACE_PROJECT_FAMILIES)];
/** The `dynamodb:LeadingKeys` its voc-jobs writes are pinned to. */
export const PROJECTS_API_JOB_PARTITIONS: readonly string[] = [
  ...PROJECTS_API_JOB_FAMILIES, ...inOneWorkspace(PROJECTS_API_WORKSPACE_JOB_FAMILIES)];

/** Its writes on both tables: every write, batches included (a project delete sweeps its rows and its jobs with
 *  batch_writer, lambda/api/projects.py delete_project; the Library's passages are put by batch). */
const PROJECT_TABLE_WRITES: readonly TableWrite[] = ['PutItem', 'UpdateItem', 'DeleteItem', 'BatchWriteItem'];

/**
 * The projects role's table grants. The reads (VocCoreStack's policy): voc-feedback GetItem, Query and BatchGetItem (a
 * window, a sample's hydration, a prototype's validation answers), its DescribeTable (the feedback-id index's count) and
 * a Scan of that index alone (the wizards' estimate, shared/persona_feedback_preview.py); voc-aggregates GetItem and
 * Query (settings rows, prioritization rows, counters; no batch read reaches it); voc-projects GetItem, Query,
 * BatchGetItem (the META gate of a list, projects_handler.py; GET /projects?ids=) and ConditionCheckItem (the
 * project-writable check of its transactions, shared/project_writes.py); voc-jobs GetItem and Query (a job, a project's
 * jobs). No Scan of a table, no stream read. The writes: voc-aggregates Put + Update (its scoped deletes are
 * api-projects-lambda.ts'), voc-projects and voc-jobs every write on the families above.
 */
export function grantProjectsApiTables(ctx: ApiStackContext, role: iam.Role): void {
  const { feedbackTable, aggregatesTable, projectsTable, jobsTable } = ctx.props;
  const reads = corePolicyFor(ctx, role, PROJECTS_API_TABLE_READS_POLICY_ID,
    'The projects API\'s table reads: exactly the reads its code makes on each table, no write');
  reads.addStatements(
    exactReadStatement(feedbackTable, ['GetItem', 'Query', 'BatchGetItem']),
    new iam.PolicyStatement({ actions: ['dynamodb:DescribeTable'], resources: [feedbackTable.tableArn] }),
    new iam.PolicyStatement({
      actions: ['dynamodb:Scan'], resources: [`${feedbackTable.tableArn}/index/${FEEDBACK_ID_INDEX}`],
    }),
    exactReadStatement(aggregatesTable, ['GetItem', 'Query']),
    exactReadStatement(projectsTable, ['GetItem', 'Query', 'BatchGetItem', 'ConditionCheckItem']),
    exactReadStatement(jobsTable, ['GetItem', 'Query']),
  );
  grantWrites(aggregatesTable, role, ['PutItem', 'UpdateItem']);
  grantKeyScopedWrites(projectsTable, role, PROJECT_TABLE_WRITES, PROJECTS_API_PROJECT_PARTITIONS);
  grantKeyScopedWrites(jobsTable, role, PROJECT_TABLE_WRITES, PROJECTS_API_JOB_PARTITIONS);
}
