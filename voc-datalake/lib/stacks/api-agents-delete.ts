/**
 * A workspace's agent or workflow deleted for good (8.01.00, G118; lambda/shared/agents_delete.py): the Agents API's
 * `DELETE /agents/{id}?permanent=true` and `DELETE /workflows/{id}?permanent=true`, an archived one of a workspace,
 * recorded first.
 *
 * - voc-agents: DeleteItem and BatchWriteItem pinned by `dynamodb:LeadingKeys` to one workspace id's agent, run
 *   journal and workflow partitions (`WS#<one id>#AGENT#*`, `#RUN#*`, `#WORKFLOW#*`: never the deployment's agents,
 *   which keep their archive, never a workspace's registry, which the delete keeps, nor its settings). IAM cannot pin
 *   the sort key: only the code keeps the registry rows (another partition) and deletes an agent's `META` or a
 *   workflow's `CURRENT` row last, conditionally. BatchWriteItem would also allow a put there: the role already holds
 *   PutItem on the table, and the code sends deletes only (shared/ws_repo.py `batch_delete`).
 * - voc-workspaces: PutItem on `AUDIT#WS#*` alone, the delete's record in the workspace's own audit, written before
 *   anything is deleted (a new row's put only; the audit-row guard names the role that partition's writer,
 *   lib/utils/audit-row-guard.ts).
 *
 * No fixed cost: two statements on an existing role.
 */
import type * as dynamodb from 'aws-cdk-lib/aws-dynamodb';
import type * as iam from 'aws-cdk-lib/aws-iam';
import { grantKeyScopedWrites } from '../utils/table-write-grants';
import { WORKSPACE_ID_PATTERN } from './core-buckets';

/** The partitions a workspace's delete for good removes rows of (one workspace id each, never `ws/*`-wide). */
export const AGENTS_DELETE_PARTITIONS: readonly string[] = ['AGENT', 'RUN', 'WORKFLOW']
  .map((kind) => `WS#${WORKSPACE_ID_PATTERN}#${kind}#*`);
/** The workspace audit partition its record goes in. */
const AGENTS_DELETE_AUDIT_PARTITION = 'AUDIT#WS#*';

/** The delete's grants on the Agents API's role. */
export function grantAgentsDelete(role: iam.IRole, agentsTable: dynamodb.ITable, workspacesTable: dynamodb.ITable): void {
  // (in the order IAM lists them, so a statement reads the same in the template and in its tests)
  grantKeyScopedWrites(agentsTable, role, ['BatchWriteItem', 'DeleteItem'], AGENTS_DELETE_PARTITIONS);
  grantKeyScopedWrites(workspacesTable, role, ['PutItem'], [AGENTS_DELETE_AUDIT_PARTITION]);
}
