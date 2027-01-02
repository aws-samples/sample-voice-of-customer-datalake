/**
 * ops: nothing of a hard-deleted workspace is left outside what the delete keeps by design (8.00.00, G109; the
 * registries are the delete's source of truth, and this probe checks that they hold).
 *
 * Given a workspace whose hard delete completed (`E2E_ORPHAN_WORKSPACE=<ws id>`: its job row `WSDELETE` / `<ws id>`
 * in voc-workspaces says `completed`; for example the one tests/workspace-lifecycle.spec.ts deleted, once its fence
 * and sweeps are over) and the operator's ambient AWS credentials (read-only calls only, lib/aws.ts),
 * When every table and bucket the delete worker's environment names (`voc-workspace-delete`'s `*_TABLE` and
 * `*_BUCKET`) is read for the workspace: each table Scanned for the rows whose key is `WS#<ws>` or begins
 * `WS#<ws>#`, or whose `workspace_id` is the workspace, each bucket's versions and delete markers listed under
 * `ws/<ws>/`, and its credentials parameters (`WORKSPACE_PARAMETER_PREFIX/<ws>/`) listed by name,
 * Then none is found, but the partitions the delete keeps (lib/workspaceOrphans.ts `KEPT_PARTITION_PREFIXES`: the audit
 * trails and tombstones, the job row, the slug guard, the inbox claim, the MCP audit trails).
 *
 *   E2E_OPS=1 E2E_ORPHAN_WORKSPACE=ws_… npx playwright test -c playwright.ops.config.ts tests/ops-workspace-orphans.spec.ts
 *
 * Cost: one Scan of every table the delete sweeps (filtered, keys only; a large voc-feedback reads every item once),
 * so it runs only on that opt-in. Skips: without E2E_OPS=1; without E2E_ORPHAN_WORKSPACE (or with an id that is not
 * one); on a deployment without the hard delete (no `voc-workspace-delete`); while the job has not completed. Creates
 * nothing, so there is no ledger entry and no cleanup.
 */
import { expect } from '@playwright/test'
import { aws, physicalName } from '../lib/aws'
import { isRecord } from '../lib/guards'
import { OPS_ENABLED, OPS_SKIP_REASON } from '../lib/ops'
import { test } from '../lib/test'
import {
  JOB_COMPLETED, JOB_PARTITION, WORKSPACE_ID, jobStatus, keyAttributes, objectVersionArgs, objectsLeft, orphanRows,
  orphanScanArgs, parameterArgs, sweptStores,
} from '../lib/workspaceOrphans'

/** The delete worker's base name (voc-datalake/lib/utils/function-names.ts `WORKSPACE_DELETE_FUNCTION_BASE_NAME`). */
const DELETE_FUNCTION = 'voc-workspace-delete'
const WORKSPACE = (process.env['E2E_ORPHAN_WORKSPACE'] ?? '').trim()

/** The delete worker's configuration, or null on a deployment built without the hard delete (the function is not
 *  there); any other failure (credentials, region) fails the test rather than skipping it. */
function workerConfiguration(): unknown {
  try {
    return aws(['lambda', 'get-function-configuration', '--function-name', physicalName(DELETE_FUNCTION)])
  } catch (error) {
    const stderr = isRecord(error) ? String(error['stderr'] ?? '') : ''
    if (stderr.includes('ResourceNotFoundException')) return null
    throw error
  }
}

test.describe('ops: a hard-deleted workspace leaves no orphans (read-only)', () => {
  test.skip(!OPS_ENABLED, OPS_SKIP_REASON)
  test.skip(!WORKSPACE_ID.test(WORKSPACE), 'E2E_ORPHAN_WORKSPACE=<the id of a workspace whose hard delete completed>')

  test('no table, bucket or parameter holds what the delete should have removed', async ({}, testInfo) => {
    test.setTimeout(15 * 60_000)
    const configuration = workerConfiguration()
    test.skip(configuration === null, `no ${DELETE_FUNCTION}: this deployment is built without the hard delete`)
    const stores = sweptStores(configuration)
    expect(stores.workspacesTable, 'the delete worker names no WORKSPACES_TABLE').not.toBe('')
    const job = aws(['dynamodb', 'get-item', '--table-name', stores.workspacesTable, '--consistent-read',
      '--key', JSON.stringify({ pk: { S: JOB_PARTITION }, sk: { S: WORKSPACE } })])
    const status = jobStatus(job)
    test.skip(status !== JOB_COMPLETED, `the workspace's delete job is "${status || 'absent'}", not completed`)

    const left: string[] = []
    for (const table of stores.tables) {
      const keys = keyAttributes(aws(['dynamodb', 'describe-table', '--table-name', table]))
      left.push(...orphanRows(table, keys, aws(orphanScanArgs(table, keys, WORKSPACE))))
    }
    for (const bucket of stores.buckets) {
      left.push(...objectsLeft(bucket, aws(objectVersionArgs(bucket, WORKSPACE))))
    }
    const parameters = stores.parameterPrefix === '' ? [] : aws(parameterArgs(stores.parameterPrefix, WORKSPACE))
    left.push(...(Array.isArray(parameters) ? parameters.map((name) => `ssm: ${String(name)}`) : []))

    testInfo.annotations.push({ type: 'probed', description: `${stores.tables.length} tables, `
      + `${stores.buckets.length} buckets${stores.parameterPrefix === '' ? '' : ', the credentials path'}` })
    await testInfo.attach('workspace-orphans.txt', { body: left.join('\n') || 'none', contentType: 'text/plain' })
    expect(left).toStrictEqual([])
  })
})
