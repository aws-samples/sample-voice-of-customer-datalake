/**
 * The post-delete orphan probe's offline parts (lib/workspaceOrphans.ts; 8.00.00, G109): what it reads of the delete
 * worker's environment, the Scan it sends, which found rows it calls orphans and which the delete keeps by design.
 *   npx playwright test -c playwright.unit.config.ts unit/workspace-orphans.spec.ts
 */
import { expect, test } from '@playwright/test'
import {
  WORKSPACE_ID, jobStatus, keptByDesign, keyAttributes, objectsLeft, orphanRows, orphanScanArgs, parameterArgs,
  sweptStores,
} from '../lib/workspaceOrphans'

const WS = 'ws_01HZY0000000000000000000AB'

test('a workspace id is matched as the platform writes one, nothing else', () => {
  expect([WS, 'ws_81HZY0000000000000000000AB', 'ws_01hzy0000000000000000000ab', `${WS}x`, ''].map(
    (id) => WORKSPACE_ID.test(id))).toStrictEqual([true, false, false, false, false])
})

test('the swept stores are every *_TABLE and *_BUCKET of the worker, and its parameter prefix', () => {
  const stores = sweptStores({ Environment: { Variables: {
    FEEDBACK_TABLE: 'voc-feedback', WORKSPACES_TABLE: 'voc-workspaces', RAW_DATA_BUCKET: 'raw', S3_IMPORT_BUCKET: 'imp',
    WORKSPACE_PARAMETER_PREFIX: '/voc/ws', PLUGIN_IDS: '["webscraper"]', EMPTY_TABLE: '',
  } } })
  expect(stores).toStrictEqual({ tables: ['voc-feedback', 'voc-workspaces'], buckets: ['imp', 'raw'],
    parameterPrefix: '/voc/ws', workspacesTable: 'voc-workspaces' })
  expect(sweptStores(null)).toStrictEqual({ tables: [], buckets: [], parameterPrefix: '', workspacesTable: '' })
})

test('a table\'s keys are read hash key first', () => {
  expect(keyAttributes({ Table: { KeySchema: [{ AttributeName: 'sk', KeyType: 'RANGE' },
    { AttributeName: 'pk', KeyType: 'HASH' }] } })).toStrictEqual(['pk', 'sk'])
  expect(keyAttributes({})).toStrictEqual([])
})

test('the Scan is read-only and asks for the workspace\'s keys on every key attribute', () => {
  const args = orphanScanArgs('voc-feedback', ['pk', 'sk'], WS)
  expect(args.slice(0, 4)).toStrictEqual(['dynamodb', 'scan', '--table-name', 'voc-feedback'])
  const at = (flag: string): string => args[args.indexOf(flag) + 1] ?? ''
  expect(at('--filter-expression')).toBe(
    '#w = :id OR #k0 = :ws OR begins_with(#k0, :wsp) OR #k1 = :ws OR begins_with(#k1, :wsp)')
  expect(at('--projection-expression')).toBe('#w, #k0, #k1')
  expect(JSON.parse(at('--expression-attribute-values'))).toStrictEqual(
    { ':id': { S: WS }, ':ws': { S: `WS#${WS}` }, ':wsp': { S: `WS#${WS}#` } })
})

test('a found row is an orphan unless the delete keeps its partition by design', () => {
  const answer = { Items: [
    { pk: { S: `WS#${WS}#SOURCE#webscraper` }, sk: { S: 'FEEDBACK#a1' } },
    { pk: { S: 'USER#sub-1' }, sk: { S: `WS#${WS}` } },
    { pk: { S: `AUDIT#WS#${WS}` }, sk: { S: '2026-12-01T00:00:00Z#x' } },
    { pk: { S: 'AUDIT#tombstone#webscraper' }, sk: { S: `${WS}#a1` } },
    { pk: { S: 'WSDELETE' }, sk: { S: WS } },
    { pk: { S: 'SLUG#acme' }, sk: { S: 'META' } },
  ] }
  expect(orphanRows('t', ['pk', 'sk'], answer)).toStrictEqual(
    [`t: WS#${WS}#SOURCE#webscraper / FEEDBACK#a1`, `t: USER#sub-1 / WS#${WS}`])
  expect(orphanRows('w', ['source'], { Items: [{ source: { S: `WS#${WS}#webscraper` } }] }))
    .toStrictEqual([`w: WS#${WS}#webscraper`])
  expect(['EMAIL_INBOX#acme', 'MCPAUDIT#t1', `WS#${WS}`].map(keptByDesign)).toStrictEqual([true, true, false])
})

test('every object version and delete marker left is named, and the parameters are listed by name only', () => {
  expect(objectsLeft('raw', { Versions: [{ Key: `ws/${WS}/raw/a.json` }], DeleteMarkers: [{ Key: `ws/${WS}/b` }] }))
    .toStrictEqual([`raw: ws/${WS}/raw/a.json`, `raw: ws/${WS}/b`])
  expect(objectsLeft('raw', null)).toStrictEqual([])
  expect(parameterArgs('/voc/ws', WS)).toContain('--no-with-decryption')
  expect(parameterArgs('/voc/ws', WS)).toContain(`/voc/ws/${WS}/`)
})

test('the job\'s status is read from its row', () => {
  expect(jobStatus({ Item: { status: { S: 'completed' } } })).toBe('completed')
  expect(jobStatus({})).toBe('')
})
