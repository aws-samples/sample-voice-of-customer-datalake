/**
 * A source's recent runs (7.247.00, the Mac's live finding: asked when each source last ran, the assistant asked for
 * an execution id): `readRecentSourceRuns` reads a source's newest runs, in a verified member's workspace its own.
 */
import { describe, expect, it, vi } from 'vitest';
import { QueryCommand } from '@aws-sdk/lib-dynamodb';
import { readRecentSourceRuns } from './source-runs.js';

/** A document client that answers every command with `answer`, keeping what it was sent. */
function answering(answer: Record<string, unknown>) {
  const send = vi.fn((_command: unknown) => Promise.resolve(answer));
  return { send, firstSent: (): unknown => send.mock.calls[0]?.[0] };
}

describe('readRecentSourceRuns', () => {
  it('queries the newest runs of the source, newest first, up to the limit', async () => {
    const db = answering({ Items: [{ sk: 'run_2', status: 'running' }, { sk: 'run_1', status: 'completed' }, 'junk'] });
    expect(await readRecentSourceRuns(db, 'aggregates', 'app_reviews_ios', 5))
      .toStrictEqual([{ sk: 'run_2', status: 'running' }, { sk: 'run_1', status: 'completed' }]);
    expect(db.firstSent()).toBeInstanceOf(QueryCommand);
    expect(db.firstSent()).toMatchObject({ input: {
      TableName: 'aggregates', ExpressionAttributeValues: { ':pk': 'SOURCE_RUN#app_reviews_ios' }, ScanIndexForward: false, Limit: 5,
    } });
  });

  it('reads a workspace\'s own partition, and nothing for a source that never ran', async () => {
    const ws = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8';
    const db = answering({});
    expect(await readRecentSourceRuns(db, 'aggregates', 's3_import', 1, ws)).toStrictEqual([]);
    expect(db.firstSent()).toMatchObject({ input: { ExpressionAttributeValues: { ':pk': `WS#${ws}#SOURCE_RUN#s3_import` } } });
  });
});
