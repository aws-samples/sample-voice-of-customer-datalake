/**
 * The workspaces API's export routes (lib/stacks/api-workspace-export.ts, docs/multi-workspace.md "Export and
 * delete"): what its role gains, and where it finds the job. The job itself is VocProcessingStack's
 * (workspace-export-worker.test.ts); the bucket's lifecycle rule and Denies are pinned in core-buckets.test.ts.
 */
import { beforeAll, describe, expect, it } from 'vitest';

import { apiTemplate, rolePermissionsOf, serviceEnvironment } from '../test-support/api-stack-template';
import { ONE_WORKSPACE, leadingKeysLike } from '../test-support/iam-conditions';
import { SYNTH_TIMEOUT_MS } from '../test-support/synth-app';
import { byCodeUnit } from '../utils/compare';
import { EXPORT_JOB_PARTITION } from './workspace-export-worker';

beforeAll(() => {
  apiTemplate();
}, SYNTH_TIMEOUT_MS);

const keys = leadingKeysLike;
/** The workspaces API role's statements, its VocCoreStack policy's included (8.00.00). */
const routeStatements = () => rolePermissionsOf(apiTemplate(), 'WorkspacesLambdaRole');

describe('the workspaces API\'s export routes', () => {
  it('put, update and query only the export jobs partition of voc-aggregates', () => {
    expect(EXPORT_JOB_PARTITION).toBe(`WS#${ONE_WORKSPACE}#JOB#export`);
    const onAggregates = routeStatements()
      .filter((s) => s.actions.some((action) => action.startsWith('dynamodb:')))
      // (the table's ARN imported inline, its own Fn::GetAtt in VocCoreStack's policy)
      .filter((s) => /Aggregates[0-9A-F]{8}/.test(s.resource))
      // The delete routes' erasure-lock grants are pinned in api-workspace-delete.test.ts.
      .filter((s) => !JSON.stringify(s.condition).includes('JOB#erasure'))
      // GET /platform/costs' Query of the cost rows is pinned in api-workspaces-lambda.test.ts.
      .filter((s) => !JSON.stringify(s.condition).includes('#COST'))
      // A trial's resume of its paused forms (7.71.00) is pinned there too.
      .filter((s) => !JSON.stringify(s.condition).includes('#FEEDBACK_FORM'))
      .map((s) => ({ actions: [...s.actions].sort(byCodeUnit), condition: s.condition }))
      .sort((a, b) => byCodeUnit(a.actions.join(), b.actions.join()));
    expect(onAggregates).toStrictEqual([
      { actions: ['dynamodb:PutItem', 'dynamodb:UpdateItem'], condition: keys([EXPORT_JOB_PARTITION]) },
      { actions: ['dynamodb:Query'], condition: keys([EXPORT_JOB_PARTITION]) },
    ]);
  });

  it('read (to sign a download) only under one workspace\'s exports, and invoke only the export job, by name', () => {
    const s3 = routeStatements().filter((s) => s.actions.some((action) => action.startsWith('s3:')));
    expect(s3.map((s) => s.actions)).toStrictEqual([['s3:GetObject']]);
    expect(s3[0]?.resource).toContain(`/ws/${ONE_WORKSPACE}/exports/*`);
    const invokes = routeStatements().filter((s) => s.actions.includes('lambda:InvokeFunction')
      && s.resource.includes('voc-workspace-export'));
    expect(invokes).toHaveLength(1);
    expect(invokes[0]?.resource).toContain('function:voc-workspace-export-');
  });

  it('are told the aggregates table, the bucket and the job; the job is not in this stack', () => {
    const env = serviceEnvironment(apiTemplate(), 'voc-workspaces-api');
    expect(JSON.stringify(env.AGGREGATES_TABLE)).toMatch(/Aggregates/);
    expect(JSON.stringify(env.RAW_DATA_BUCKET)).toMatch(/RawData/);
    expect(JSON.stringify(env.EXPORT_FUNCTION)).toMatch(/voc-workspace-export-/);
    expect(JSON.stringify(apiTemplate().findResources('AWS::Lambda::Function'))).not.toContain('workspace_export');
  });
});
