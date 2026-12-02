/**
 * (B) slice 1: in a workspace the date scan and the by-id lookup read that workspace's own partitions, the ones the
 * processor writes (`WS#{ws}#DATE#…`, `WS#{ws}#FEEDBACK#…`: lambda/shared/feedback_partitions.py); without one, the
 * deployment's, as before. The workspace given is one the caller was verified a member of (the tool's caller).
 */
import { describe, expect, it } from 'vitest';
import { fetchCandidatesByDate, queryFeedbackById } from './feedback-scan.js';
import { executeSearchFeedback } from './search-feedback.js';
import { ALL_CATEGORIES, fakeDocClient, freezeClock, type FakeDocClient } from './feedback-test-fixtures.js';

const TABLE = 'test-feedback-table';
const WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8';
const OTHER = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9';

/** Every partition value the client was asked for, in order. */
function askedPartitions(client: FakeDocClient): string[] {
  return client.send.mock.calls.map(([command]) => {
    const values: unknown = command.input.ExpressionAttributeValues;
    const asked = typeof values === 'object' && values !== null ? Object.values(values)[0] : undefined;
    return typeof asked === 'string' ? asked : '';
  });
}

describe('the date scan in a workspace', () => {
  freezeClock();

  it('reads the workspace\'s own day partitions, newest first', async () => {
    const client = fakeDocClient(() => Promise.resolve({ Items: [] }));
    await fetchCandidatesByDate(client, TABLE, 2, 100, 0, WS);
    const asked = askedPartitions(client);
    expect(asked).toHaveLength(2);
    expect(asked.every((pk) => /^WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#DATE#\d{4}-\d{2}-\d{2}$/.test(pk))).toBe(true);
  });

  it('reads the deployment\'s day partitions without a workspace, as before', async () => {
    const client = fakeDocClient(() => Promise.resolve({ Items: [] }));
    await fetchCandidatesByDate(client, TABLE, 2, 100);
    expect(askedPartitions(client).every((pk) => /^DATE#\d{4}-\d{2}-\d{2}$/.test(pk))).toBe(true);
  });

  it('never reads another workspace\'s partitions', async () => {
    // Two workspaces' scans, one after the other: each reads its own partitions only, never the other's or the
    // deployment's.
    const ours = fakeDocClient(() => Promise.resolve({ Items: [] }));
    const theirs = fakeDocClient(() => Promise.resolve({ Items: [] }));
    await fetchCandidatesByDate(ours, TABLE, 3, 100, 0, WS);
    await fetchCandidatesByDate(theirs, TABLE, 3, 100, 0, OTHER);
    expect(askedPartitions(ours).some((pk) => pk.includes(OTHER) || pk.startsWith('DATE#'))).toBe(false);
    expect(askedPartitions(theirs).some((pk) => pk.includes(WS) || pk.startsWith('DATE#'))).toBe(false);
  });
});

describe('executeSearchFeedback in a workspace', () => {
  freezeClock();

  it('passes the workspace to the id lookup and to the date scan', async () => {
    const client = fakeDocClient(() => Promise.resolve({ Items: [] }));
    await executeSearchFeedback(client, TABLE, { query: 'a'.repeat(32), days: 2 }, { scope: ALL_CATEGORIES, workspace: WS });
    const asked = askedPartitions(client);
    expect(asked[0]).toBe(`WS#${WS}#FEEDBACK#${'a'.repeat(32)}`);
    expect(asked.slice(1).every((pk) => pk.startsWith(`WS#${WS}#DATE#`))).toBe(true);
    expect(asked.length).toBeGreaterThan(1);
  });
});

describe('the by-id lookup in a workspace', () => {
  it('reads the workspace\'s own gsi4pk partition for the normalised id', async () => {
    const client = fakeDocClient(() => Promise.resolve({ Items: [] }));
    await queryFeedbackById(client, TABLE, '  AbC123  ', WS);
    expect(askedPartitions(client)).toStrictEqual([`WS#${WS}#FEEDBACK#abc123`]);
  });

  it('reads the deployment\'s partition without a workspace, as before', async () => {
    const client = fakeDocClient(() => Promise.resolve({ Items: [] }));
    await queryFeedbackById(client, TABLE, 'abc');
    expect(askedPartitions(client)).toStrictEqual(['FEEDBACK#abc']);
  });
});
