import { describe, expect, it } from 'vitest';
import { GetCommand, QueryCommand } from '@aws-sdk/lib-dynamodb';
import { readSourceRun } from './source-runs.js';

describe('readSourceRun', () => {
  function client(answer: Record<string, unknown>) {
    const sent: unknown[] = [];
    return { sent, docClient: { send: (command: unknown) => { sent.push(command); return Promise.resolve(answer); } } };
  }

  it('gets one execution by its key', async () => {
    const { docClient, sent } = client({ Item: { sk: 'run_1', status: 'running' } });
    expect(await readSourceRun(docClient, 'aggregates', 'app_reviews_ios', 'run_1')).toStrictEqual({ sk: 'run_1', status: 'running' });
    expect(sent[0]).toBeInstanceOf(GetCommand);
    expect(sent[0]).toMatchObject({ input: { TableName: 'aggregates', Key: { pk: 'SOURCE_RUN#app_reviews_ios', sk: 'run_1' } } });
  });

  it('reads a verified member\'s workspace runs, never the deployment\'s or another workspace\'s (B slice 1)', async () => {
    const ws = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8';
    const one = client({ Item: { sk: 'run_1' } });
    await readSourceRun(one.docClient, 'aggregates', 's3_import', 'run_1', ws);
    expect(one.sent[0]).toMatchObject({ input: { Key: { pk: `WS#${ws}#SOURCE_RUN#s3_import`, sk: 'run_1' } } });
    const newest = client({ Items: [] });
    await readSourceRun(newest.docClient, 'aggregates', 's3_import', undefined, ws);
    expect(newest.sent[0]).toMatchObject({ input: { ExpressionAttributeValues: { ':pk': `WS#${ws}#SOURCE_RUN#s3_import` } } });
  });

  it('queries the newest run when no execution is named, and answers nothing for an empty partition', async () => {
    const { docClient, sent } = client({ Items: [] });
    expect(await readSourceRun(docClient, 'aggregates', 's3_import')).toBeUndefined();
    expect(sent[0]).toBeInstanceOf(QueryCommand);
    expect(sent[0]).toMatchObject({ input: { ScanIndexForward: false, Limit: 1 } });
  });
});
