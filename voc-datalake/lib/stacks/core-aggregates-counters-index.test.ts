/**
 * (7.616.00, P3-3) voc-aggregates' workspace counters index: sparse and keys only, so the aggregator's `ws_counter`
 * on each workspace counter row writes the index once per new row and never on an increment, and a workspace's delete
 * lists its every counter through it (lambda/jobs/workspace_delete/sweeps.py, stage `ws`).
 */
import { describe, expect, it } from 'vitest';
import { z } from 'zod';

import { synthCoreTemplate } from '../test-support/core-stack-fixture';

const TablesSchema = z.array(z.looseObject({
  Properties: z.looseObject({
    GlobalSecondaryIndexes: z.array(z.looseObject({ IndexName: z.string() })).optional(),
  }),
}));

describe('voc-aggregates, the workspace counters index (7.616.00)', () => {
  const tables = TablesSchema.parse(Object.values(synthCoreTemplate().findResources('AWS::DynamoDB::Table')));
  const indexes = tables.map((table) => table.Properties.GlobalSecondaryIndexes ?? [])
    .find((found) => found.some((index) => index.IndexName === 'gsi1-by-metric-type')) ?? [];

  it('is keys only, on ws_counter and pk, on the table the metric-type index is on', () => {
    expect(indexes.find((index) => index.IndexName === 'gsi2-by-workspace-counter')).toStrictEqual({
      IndexName: 'gsi2-by-workspace-counter',
      KeySchema: [{ AttributeName: 'ws_counter', KeyType: 'HASH' }, { AttributeName: 'pk', KeyType: 'RANGE' }],
      Projection: { ProjectionType: 'KEYS_ONLY' },
    });
  });
});
