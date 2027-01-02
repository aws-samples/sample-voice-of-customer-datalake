/**
 * Source run status rows (`SOURCE_RUN#{source}` / `{execution_id}` in the
 * aggregates table; in a workspace its `WS#{ws}#SOURCE_RUN#{source}`), written by
 * `POST /sources/{source}/run` and the plugin ingestors (lambda/shared/run_rows.py
 * `source_run_partition`). Read directly: the stream role reads the aggregates
 * table, and the plan runtime's waits read the same rows. The workspace given is
 * one the caller is a verified member of (assistant/tools/read-scope.ts).
 */
import { GetCommand, QueryCommand, type DynamoDBDocumentClient } from '@aws-sdk/lib-dynamodb';
import { z } from 'zod';
import { sourceRunPartition } from '../lib/workspace-keys.js';

const rowSchema = z.record(z.string(), z.unknown());

function asRow(item: unknown): Record<string, unknown> | undefined {
  const row = rowSchema.safeParse(item);
  return row.success ? row.data : undefined;
}

/** The source's newest `limit` runs, newest first (one Query; empty when it never ran). */
export async function readRecentSourceRuns(
  docClient: Pick<DynamoDBDocumentClient, 'send'>,
  tableName: string,
  source: string,
  limit: number,
  workspace?: string,
): Promise<Record<string, unknown>[]> {
  const result = await docClient.send(new QueryCommand({
    TableName: tableName,
    KeyConditionExpression: 'pk = :pk',
    ExpressionAttributeValues: { ':pk': sourceRunPartition(workspace, source) },
    ScanIndexForward: false,
    Limit: limit,
  }));
  return (result.Items ?? []).flatMap((item) => {
    const row = asRow(item);
    return row === undefined ? [] : [row];
  });
}

/** One run (by execution id), or the newest run of the source; undefined when there is none. */
export async function readSourceRun(
  docClient: Pick<DynamoDBDocumentClient, 'send'>,
  tableName: string,
  source: string,
  executionId?: string,
  workspace?: string,
): Promise<Record<string, unknown> | undefined> {
  const pk = sourceRunPartition(workspace, source);
  if (executionId !== undefined) {
    const result = await docClient.send(new GetCommand({ TableName: tableName, Key: { pk, sk: executionId } }));
    return asRow(result.Item);
  }
  const result = await docClient.send(new QueryCommand({
    TableName: tableName,
    KeyConditionExpression: 'pk = :pk',
    ExpressionAttributeValues: { ':pk': pk },
    ScanIndexForward: false,
    Limit: 1,
  }));
  return asRow(result.Items?.[0]);
}
