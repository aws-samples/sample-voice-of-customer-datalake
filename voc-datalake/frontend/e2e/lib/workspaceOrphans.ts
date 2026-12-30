/**
 * The post-delete orphan probe of a workspace (8.00.00, G109; docs/deployment.md, docs/multi-workspace.md "Export and
 * delete"): what is left of a workspace whose hard delete completed, looked for in every table and bucket the delete
 * worker sweeps, by the keys and prefixes that name the workspace, not by the registries the delete itself walks (they
 * are its source of truth, by design; this probe checks it holds). Read-only, through the suite's AWS CLI runner
 * (lib/aws.ts, the operator's own credentials): lambda get-function-configuration, dynamodb get-item, describe-table and
 * scan, s3api list-object-versions, ssm get-parameters-by-path. Nothing is written or deleted.
 *
 * The pure parts (the worker's environment read, the Scan's filter, what the delete keeps by design, a found row's
 * reading) are unit-tested offline (unit/workspace-orphans.spec.ts); tests/ops-workspace-orphans.spec.ts runs it.
 */
import { isRecord } from './guards'

/** A workspace id, as lambda/shared/workspace_ids.py `WORKSPACE_ID_TEXT` writes it. */
export const WORKSPACE_ID = /^ws_[0-7][0-9A-HJKMNP-TV-Z]{25}$/

/** The delete job's row (lambda/shared/workspace_deletes.py `JOB_PARTITION`, the workspace id its sort key). */
export const JOB_PARTITION = 'WSDELETE'
export const JOB_COMPLETED = 'completed'

/**
 * The partitions the delete keeps by design (lambda/jobs/workspace_delete/handler.py `KEPT`): the audit trails and
 * tombstones (`AUDIT#…`), the job row (`WSDELETE`), the slug guard and the inbox claim (kept with it), each deleted MCP
 * token's audit trail. A row found in one of them is not an orphan.
 */
export const KEPT_PARTITION_PREFIXES: readonly string[] = ['AUDIT#', 'SLUG#', 'EMAIL_INBOX#', 'MCPAUDIT#']

/** What the probe reads of the delete worker's environment. */
export interface SweptStores {
  tables: string[]
  buckets: string[]
  /** The workspaces' parameter prefix (`WORKSPACE_PARAMETER_PREFIX`), '' when the worker names none. */
  parameterPrefix: string
  /** voc-workspaces (`WORKSPACES_TABLE`), where the job row is. */
  workspacesTable: string
}

/** The tables (every `*_TABLE`) and buckets (every `*_BUCKET`) the delete worker's environment names, sorted. */
export function sweptStores(configuration: unknown): SweptStores {
  const environment = isRecord(configuration) && isRecord(configuration['Environment'])
    ? configuration['Environment']['Variables'] : undefined
  const variables = isRecord(environment) ? environment : {}
  const named = (suffix: string): string[] => Object.entries(variables)
    .filter(([name, value]) => name.endsWith(suffix) && typeof value === 'string' && value !== '')
    .map(([, value]) => String(value)).sort()
  const text = (name: string): string => (typeof variables[name] === 'string' ? String(variables[name]) : '')
  return { tables: named('_TABLE'), buckets: named('_BUCKET'), parameterPrefix: text('WORKSPACE_PARAMETER_PREFIX'),
    workspacesTable: text('WORKSPACES_TABLE') }
}

/** A table's key attribute names (describe-table's `KeySchema`: the hash key first). */
export function keyAttributes(description: unknown): string[] {
  const table = isRecord(description) ? description['Table'] : undefined
  const schema = isRecord(table) && Array.isArray(table['KeySchema']) ? table['KeySchema'] : []
  const keys = schema.filter(isRecord)
  const ordered = [...keys.filter((key) => key['KeyType'] === 'HASH'), ...keys.filter((key) => key['KeyType'] !== 'HASH')]
  return ordered.map((key) => key['AttributeName']).filter((name): name is string => typeof name === 'string')
}

/**
 * The read-only Scan's argv for one table: its rows whose key names the workspace (`WS#{ws}`, or begins `WS#{ws}#`)
 * or that say it is theirs (`workspace_id`), their keys and `workspace_id` alone.
 */
export function orphanScanArgs(table: string, keys: readonly string[], ws: string): string[] {
  const names: Record<string, string> = { '#w': 'workspace_id' }
  const clauses = ['#w = :id']
  keys.forEach((key, index) => {
    names[`#k${index}`] = key
    clauses.push(`#k${index} = :ws`, `begins_with(#k${index}, :wsp)`)
  })
  const values = { ':id': { S: ws }, ':ws': { S: `WS#${ws}` }, ':wsp': { S: `WS#${ws}#` } }
  return ['dynamodb', 'scan', '--table-name', table, '--page-size', '1000',
    '--filter-expression', clauses.join(' OR '),
    '--projection-expression', Object.keys(names).join(', '),
    '--expression-attribute-names', JSON.stringify(names),
    '--expression-attribute-values', JSON.stringify(values)]
}

/** A string attribute of a DynamoDB JSON item (`{"S": …}`), '' otherwise. */
function stringAttribute(item: Record<string, unknown>, name: string): string {
  const value = item[name]
  return isRecord(value) && typeof value['S'] === 'string' ? value['S'] : ''
}

/** Whether a row (its partition key) is one the delete keeps by design. */
export function keptByDesign(partition: string): boolean {
  return partition === JOB_PARTITION || KEPT_PARTITION_PREFIXES.some((prefix) => partition.startsWith(prefix))
}

/** The rows a Scan answer found that the delete should have removed, as `table: <hash key> / <range key>`. */
export function orphanRows(table: string, keys: readonly string[], answer: unknown): string[] {
  const items = isRecord(answer) && Array.isArray(answer['Items']) ? answer['Items'].filter(isRecord) : []
  const [hash = 'pk', range] = keys
  return items.filter((item) => !keptByDesign(stringAttribute(item, hash)))
    .map((item) => `${table}: ${stringAttribute(item, hash)}${range === undefined ? '' : ` / ${stringAttribute(item, range)}`}`)
}

/** The read-only listing of every version and delete marker left under the workspace's prefix of one bucket. */
export function objectVersionArgs(bucket: string, ws: string): string[] {
  return ['s3api', 'list-object-versions', '--bucket', bucket, '--prefix', `ws/${ws}/`, '--max-items', '20']
}

/** The keys a list-object-versions answer holds (its versions and its delete markers), as `bucket: key`. */
export function objectsLeft(bucket: string, answer: unknown): string[] {
  const listed = (name: string): unknown[] => (isRecord(answer) && Array.isArray(answer[name]) ? answer[name] : [])
  return [...listed('Versions'), ...listed('DeleteMarkers')].filter(isRecord)
    .map((entry) => `${bucket}: ${typeof entry['Key'] === 'string' ? entry['Key'] : '?'}`)
}

/** The read-only listing of the workspace's credentials parameters (their names only). */
export function parameterArgs(prefix: string, ws: string): string[] {
  return ['ssm', 'get-parameters-by-path', '--path', `${prefix}/${ws}/`, '--recursive', '--no-with-decryption',
    '--query', 'Parameters[].Name']
}

/** The delete job's status, as the job row (a get-item answer) holds it; '' when there is none. */
export function jobStatus(answer: unknown): string {
  const item = isRecord(answer) && isRecord(answer['Item']) ? answer['Item'] : {}
  return stringAttribute(item, 'status')
}
