import { describe, expect, it } from 'vitest';
import { z } from 'zod';
import {
  EMPTY_KEY_PART, NOT_A_WORKSPACE_ID, datePartition, feedbackIdPartition, sourceRunPartition, tokenDayPartition,
} from './workspace-keys.js';

const WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8';
const OTHER = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9';
const casesSchema = z.object({
  cases: z.array(z.object({
    workspace: z.string().nullable(), day: z.string(), feedback_id: z.string(), source: z.string(),
    date_partition: z.string(), feedback_id_partition: z.string(), source_run_partition: z.string(),
  })),
});

describe('workspace keys (LOCKSTEP with lambda/shared/ws_repo.py and its deployment-wide twins)', () => {
  it('builds a workspace\'s partitions as the processor and the routes write them', () => {
    expect(datePartition(WS, '2026-12-01')).toBe(`WS#${WS}#DATE#2026-12-01`);
    expect(feedbackIdPartition(WS, 'abc')).toBe(`WS#${WS}#FEEDBACK#abc`);
    expect(sourceRunPartition(WS, 'web_reviews')).toBe(`WS#${WS}#SOURCE_RUN#web_reviews`);
  });

  it('builds a workspace\'s daily token row (the optional cap, 8.00.00) and refuses anything but a workspace id', () => {
    expect(tokenDayPartition(WS)).toBe(`WS#${WS}#TOKENS`);
    expect(() => tokenDayPartition('DEPLOYMENT')).toThrow(NOT_A_WORKSPACE_ID);
  });

  it('builds the deployment\'s keys, as today, without a workspace', () => {
    expect(datePartition(undefined, '2026-12-01')).toBe('DATE#2026-12-01');
    expect(feedbackIdPartition(undefined, 'abc')).toBe('FEEDBACK#abc');
    expect(sourceRunPartition(undefined, 'web_reviews')).toBe('SOURCE_RUN#web_reviews');
  });

  it('never names another workspace\'s partition', () => {
    for (const key of [datePartition(WS, '2026-12-01'), feedbackIdPartition(WS, 'abc'), sourceRunPartition(WS, 's3_import')]) {
      expect(key.startsWith(`WS#${WS}#`)).toBe(true);
      expect(key).not.toContain(OTHER);
    }
  });

  it('builds every case of schemas/stream-read-keys-cases.json, the one the Python builders are held to', () => {
    // test_stream_read_keys_cases.py holds shared/feedback_partitions.py and run_rows.py to the same cases.
    const [spec] = Object.values(import.meta.glob<string>('../../../../schemas/stream-read-keys-cases.json', { eager: true, query: '?raw', import: 'default' }));
    const cases = casesSchema.parse(JSON.parse(spec ?? '{}')).cases;
    expect(new Set(cases.map((c) => c.workspace === null))).toStrictEqual(new Set([true, false]));
    expect(cases.map((c) => {
      const ws = c.workspace ?? undefined;
      return [datePartition(ws, c.day), feedbackIdPartition(ws, c.feedback_id), sourceRunPartition(ws, c.source)];
    })).toStrictEqual(cases.map((c) => [c.date_partition, c.feedback_id_partition, c.source_run_partition]));
  });

  it('refuses a malformed workspace id or an empty part, as WorkspaceScope.key does', () => {
    expect(() => datePartition('ws_short', '2026-12-01')).toThrow(NOT_A_WORKSPACE_ID);
    expect(() => datePartition(`${WS}#DATE#x`, '2026-12-01')).toThrow(NOT_A_WORKSPACE_ID);
    expect(() => sourceRunPartition(WS, '')).toThrow(EMPTY_KEY_PART);
  });
});
