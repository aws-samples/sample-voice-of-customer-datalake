/**
 * The S3 import API's reprocess grants (issue #144, api-s3-import-lambda.ts, docs/data-lake-structure.md).
 *
 * `POST /s3-import/reprocess` invokes exactly the s3_import ingestor, by name, and
 * writes only its `SOURCE_RUN#s3_import` run rows, or one workspace's `WS#{ws}#SOURCE_RUN#s3_import`. The
 * deployment's partition is read from the Python that writes it, so a rename on either side fails here. Every route
 * resolves X-Workspace-Id (the stack's workspace-resolution policy and its environment).
 */
import { beforeAll, describe, expect, it } from 'vitest';

import {
  actionsWithPrefix, apiTemplate, apiTemplateAllPlugins, policyStatementsOf, readRepoFile, serviceEnvironment,
} from '../test-support/api-stack-template';
import { SYNTH_TIMEOUT_MS } from '../test-support/synth-app';
import { S3_IMPORT_RUN_PARTITION, S3_IMPORT_WORKSPACE_RUN_PARTITION } from './api-s3-import-lambda';
import { WORKSPACE_ID_PATTERN } from './core-buckets';

const ROLE = 'S3ImportLambdaRole';
/** (8.00.00, G139) The write audit's put on voc-aggregates, on either path. */
const WRITE_AUDIT_PUT = {
  actions: ['dynamodb:PutItem'], resource: expect.stringContaining('Aggregates'),
  condition: { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': ['AUDIT#write#*'] } },
};
const SERVICE = 'voc-s3-import-api';

function pythonRunPartition(): string {
  const value = /^SOURCE_RUN_PK = '([^']+)'/m.exec(readRepoFile('lambda', 'shared', 's3_import_runs.py'))?.[1];
  expect(value, 'could not read SOURCE_RUN_PK from lambda/shared/s3_import_runs.py').toBeDefined();
  return value ?? '';
}

beforeAll(() => {
  apiTemplate();
  apiTemplateAllPlugins();
}, SYNTH_TIMEOUT_MS);

describe('with the s3_import plugin enabled', () => {
  const statements = () => policyStatementsOf(apiTemplateAllPlugins(), ROLE);

  it('may invoke exactly the s3_import ingestor', () => {
    const invokes = statements().filter((s) => s.actions.includes('lambda:InvokeFunction'));
    expect(invokes).toHaveLength(1);
    expect(invokes[0]?.actions).toStrictEqual(['lambda:InvokeFunction']);
    expect(invokes[0]?.resource).toContain(':function:voc-ingestor-s3_import-');
    expect(invokes[0]?.resource).not.toContain('*');
  });

  it('reads and writes the aggregates table only in the run partition the handler uses', () => {
    expect(S3_IMPORT_RUN_PARTITION).toBe(pythonRunPartition());
    // (the workspaces table's PLUGIN# key read is api-stack-lambda-iam.test.ts's)
    const dynamo = statements().filter((s) => s.actions.some((a) => a.startsWith('dynamodb:'))
      && !JSON.stringify(s.resource).includes('Workspaces'));
    // Query is the duplicate-run check (409); the LeadingKeys condition still pins it to the run partition. And
    // (8.00.00, G139) a write's audit row, the put alone, on AUDIT#write#* alone (lib/utils/write-audit-grants.ts).
    expect(dynamo).toStrictEqual([{
      actions: ['dynamodb:PutItem', 'dynamodb:GetItem', 'dynamodb:UpdateItem', 'dynamodb:Query'],
      resource: expect.stringContaining('Aggregates'),
      condition: {
        'ForAllValues:StringLike': {
          'dynamodb:LeadingKeys': ['SOURCE_RUN#s3_import', `WS#${WORKSPACE_ID_PATTERN}#SOURCE_RUN#s3_import`],
        },
      },
    }, WRITE_AUDIT_PUT]);
  });

  it('pins the workspace run partition to exactly one workspace id', () => {
    expect(S3_IMPORT_WORKSPACE_RUN_PARTITION).toBe(`WS#ws_${'?'.repeat(26)}#SOURCE_RUN#s3_import`);
    expect(S3_IMPORT_WORKSPACE_RUN_PARTITION).not.toContain('*');
  });

  it('hands the handler the ingestor name and the aggregates table', () => {
    const env = serviceEnvironment(apiTemplateAllPlugins(), SERVICE);
    expect(JSON.stringify(env['S3_IMPORT_INGESTOR_FUNCTION'])).toContain('voc-ingestor-s3_import-');
    expect(env['AGGREGATES_TABLE']).toBeDefined();
  });
});

describe('on either path (X-Workspace-Id)', () => {
  it('resolves the workspace through the stack resolution policy and the live platform-admin check', () => {
    for (const template of [apiTemplate(), apiTemplateAllPlugins()]) {
      const env = serviceEnvironment(template, SERVICE);
      expect(env['WORKSPACES_TABLE']).toBeDefined();
      expect(env['USER_POOL_ID']).toBeDefined();
      expect(actionsWithPrefix(policyStatementsOf(template, ROLE), 'cognito-idp:'))
        .toStrictEqual(['cognito-idp:AdminGetUser', 'cognito-idp:AdminListGroupsForUser']);
    }
  });
});

describe('with the s3_import plugin disabled', () => {
  it('grants no invoke and no aggregates access but its write audit put, and sets no ingestor name', () => {
    const statements = policyStatementsOf(apiTemplate(), ROLE);
    expect(statements.filter((s) => s.actions.includes('lambda:InvokeFunction'))).toStrictEqual([]);
    expect(statements.filter((s) => s.actions.some((a) => a.startsWith('dynamodb:'))
      && !JSON.stringify(s.resource).includes('Workspaces'))).toStrictEqual([WRITE_AUDIT_PUT]);
    expect(serviceEnvironment(apiTemplate(), SERVICE)['S3_IMPORT_INGESTOR_FUNCTION']).toBeUndefined();
  });
});
