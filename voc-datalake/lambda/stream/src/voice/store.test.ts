import { describe, expect, it, vi } from 'vitest';
import type { UpdateCommandInput } from '@aws-sdk/lib-dynamodb';

import type { SignedRequest } from '../lib/sigv4.js';
import { createVoiceStore, ObjectStoreError, SessionGoneError, type StoreDeps } from './store.js';
import { SESSION_ID } from './voice-fixtures.js';

const NOW = new Date('2026-11-21T12:00:00.000Z');
const CONFIG = { projectsTable: 'voc-projects', aggregatesTable: 'voc-aggregates', bucket: 'voc-raw', region: 'us-west-2' };
const SESSION_KEY = { TableName: 'voc-projects', Key: { pk: `VOICE#${SESSION_ID}`, sk: 'SESSION' } };

function named(name: string): Error {
  return Object.assign(new Error(name), { name });
}

function store(answer: Partial<StoreDeps> = {}) {
  const update = vi.fn<(input: UpdateCommandInput) => Promise<Record<string, unknown> | undefined>>(() => Promise.resolve(undefined));
  const request = vi.fn<(input: SignedRequest) => Promise<Response>>(() => Promise.resolve(new Response('{"version":1}')));
  const fetchLink = vi.fn<(url: string, timeoutMs: number) => Promise<Response>>(() => Promise.resolve(new Response('{"version":1}')));
  const deps = { update: answer.update ?? update, request: answer.request ?? request, fetchLink: answer.fetchLink ?? fetchLink };
  return { update, request, fetchLink, store: createVoiceStore(CONFIG, deps) };
}

/** A presigned GET of `key` in the fixture's bucket, signed at `signed` (SigV4's `X-Amz-Date`) for `expires` seconds. */
function link(key: string, { signed = '20261121T115930Z', expires = '80', host = 'voc-raw.s3.us-west-2.amazonaws.com' } = {}): string {
  return `https://${host}/${key}?X-Amz-Algorithm=AWS4-HMAC-SHA256&X-Amz-Credential=AKIDEXAMPLE%2F20261121%2Fus-west-2%2Fs3%2Faws4_request`
    + `&X-Amz-Date=${signed}&X-Amz-Expires=${expires}&X-Amz-SignedHeaders=host&X-Amz-Security-Token=token&X-Amz-Signature=abc`;
}

describe('voice store: the session row', () => {
  it('activates a minted session once, until its row\'s connect_by with no skew of its own, in its own partition', async () => {
    const evidence = link(`scratch/voice/${SESSION_ID}/evidence.json`);
    const run = store({ update: () => Promise.resolve({ evidence_prefix: `scratch/voice/${SESSION_ID}/`, evidence_url: evidence }) });
    await expect(run.store.activate(SESSION_ID, NOW)).resolves.toStrictEqual({ prefix: `scratch/voice/${SESSION_ID}/`, evidenceUrl: evidence });
  });

  // G27 (8.00.00): the evidence link the projects API wrote at the mint comes back with the same update; a row minted
  // before it has none, and its session is refused when it loads (below), never read some other way.
  it('answers an empty link for a row the projects API wrote none on', async () => {
    const run = store({ update: () => Promise.resolve({ evidence_prefix: `scratch/voice/${SESSION_ID}/`, evidence_url: '' }) });
    await expect(run.store.activate(SESSION_ID, NOW)).resolves.toStrictEqual({ prefix: `scratch/voice/${SESSION_ID}/`, evidenceUrl: '' });
  });

  // The owner's "Fix it first" (12-13): the session's scratch place is the row's, written by the projects API (its one
  // key builder), and comes back with the same update that activates it: no read of its own.
  it('asks the activating update for the row\'s scratch prefix, today\'s place for a row written before it named one', async () => {
    const run = store();
    run.update.mockResolvedValueOnce({ evidence_prefix: `scratch/voice/${SESSION_ID}/` });
    await run.store.activate(SESSION_ID, NOW);
    // F5 (7.71.04): the projects API wrote the deadline (the URL's minute and 10 s for the clocks); now's second is compared.
    expect(run.update).toHaveBeenCalledExactlyOnceWith({
      ...SESSION_KEY,
      UpdateExpression: 'SET #status = :live, connected_at = :now, evidence_prefix = if_not_exists(evidence_prefix, :legacy), '
        + 'evidence_url = if_not_exists(evidence_url, :nolink)',
      ConditionExpression: '#status = :minted AND connect_by >= :epoch',
      ExpressionAttributeNames: { '#status': 'status' },
      ExpressionAttributeValues: {
        ':live': 'live', ':minted': 'minted', ':now': '2026-11-21T12:00:00.000Z', ':epoch': 1_795_262_400,
        ':legacy': `scratch/voice/${SESSION_ID}/`, ':nolink': '',
      },
      ReturnValues: 'UPDATED_NEW',
    });
  });

  it('answers a workspace session\'s own prefix', async () => {
    const prefix = `ws/ws_01JCACME0000000000000000A1/scratch/voice/${SESSION_ID}/`;
    const run = store({ update: () => Promise.resolve({ evidence_prefix: prefix }) });
    await expect(run.store.activate(SESSION_ID, NOW)).resolves.toStrictEqual({ prefix, evidenceUrl: '' });
  });

  it.each([
    ['no prefix', {}],
    ['another session\'s', { evidence_prefix: 'scratch/voice/vs_another/' }],
    ['a prefix outside the voice scratch', { evidence_prefix: `exports/${SESSION_ID}/` }],
    ['a workspace prefix of another shape', { evidence_prefix: `ws/a/b/scratch/voice/${SESSION_ID}/` }],
  ])('refuses a row answering %s', async (_case, answer) => {
    const run = store({ update: () => Promise.resolve(answer) });
    await expect(run.store.activate(SESSION_ID, NOW)).resolves.toBeUndefined();
  });

  it('answers nothing for a used, ended or expired session, writing nothing more, and lets any other failure through', async () => {
    const refused = store();
    refused.update.mockRejectedValueOnce(named('ConditionalCheckFailedException'));
    await expect(refused.store.activate(SESSION_ID, NOW)).resolves.toBeUndefined();
    // F3 (7.71.03): a row still minted past its `connect_by` is left to the projects API, which ends it (`disconnected`).
    expect(refused.update).toHaveBeenCalledExactlyOnceWith(expect.objectContaining({ ConditionExpression: '#status = :minted AND connect_by >= :epoch' }));
    const failing = store({ update: () => Promise.reject(named('AccessDeniedException')) });
    await expect(failing.store.activate(SESSION_ID, NOW)).rejects.toThrow('AccessDeniedException');
  });

  it('records usage and parts with SET only, only on a row that exists', async () => {
    const run = store();
    await run.store.recordUsage(SESSION_ID, { seconds: 61, tokens: { speech_in: 1, speech_out: 2, text_in: 3, text_out: 4 }, costMicroUsd: 99, streams: 2, citations: [] });
    await run.store.recordParts(SESSION_ID, 3);
    expect(run.update.mock.calls.map(([input]) => input.UpdateExpression)).toStrictEqual([
      'SET seconds = :seconds, tokens = :tokens, cost_microusd = :cost, streams = :streams, citation_usage = :citations',
      'SET transcript_parts = :parts',
    ]);
    expect(run.update.mock.calls.map(([input]) => [input.Key, input.ConditionExpression])).toStrictEqual([
      [SESSION_KEY.Key, 'attribute_exists(pk)'], [SESSION_KEY.Key, 'attribute_exists(pk)']]);
  });

  it('marks the end\'s last usage record as the final one', async () => {
    const run = store();
    await run.store.recordUsage(SESSION_ID, { seconds: 61, tokens: { speech_in: 1, speech_out: 2, text_in: 3, text_out: 4 },
      costMicroUsd: 99, streams: 2, citations: [], final: NOW });
    const [input] = run.update.mock.calls.map(([call]) => call);
    expect([input?.UpdateExpression, input?.ExpressionAttributeValues?.[':final']]).toStrictEqual([
      'SET seconds = :seconds, tokens = :tokens, cost_microusd = :cost, streams = :streams, citation_usage = :citations, '
        + 'usage_final = :final', NOW.toISOString()]);
  });

  it('says the row is gone when its condition fails (a deleted project), and lets any other failure through', async () => {
    const gone = store({ update: () => Promise.reject(named('ConditionalCheckFailedException')) });
    const failing = store({ update: () => Promise.reject(named('ProvisionedThroughputExceededException')) });
    await expect(gone.store.recordParts(SESSION_ID, 1)).rejects.toThrow(new SessionGoneError());
    await expect(failing.store.recordUsage(SESSION_ID, { seconds: 1, tokens: { speech_in: 0, speech_out: 0, text_in: 0, text_out: 0 }, costMicroUsd: 0, streams: 1, citations: [] }))
      .rejects.toThrow('ProvisionedThroughputExceededException');
  });

  it('marks it ended only while live, keeping a reason the API wrote first', async () => {
    const run = store();
    await run.store.markEnded(SESSION_ID, 'budget', NOW);
    const ended = store({ update: () => Promise.reject(named('ConditionalCheckFailedException')) });
    await expect(ended.store.markEnded(SESSION_ID, 'budget', NOW)).resolves.toBeUndefined();
    expect(run.update).toHaveBeenCalledWith(expect.objectContaining({
      UpdateExpression: 'SET #status = :ended, ended_at = if_not_exists(ended_at, :now), end_reason = if_not_exists(end_reason, :reason)',
      ConditionExpression: '#status = :live',
    }));
  });
});

describe('voice store: the month and the live set', () => {
  it('adds the month\'s seconds and cost and answers its new totals', async () => {
    const run = store();
    run.update.mockResolvedValueOnce({ seconds: 4200, cost_microusd: 10 });
    await expect(run.store.addMonthly('VOICEUSE#DEPLOYMENT#2026-11', 60, 900, NOW)).resolves.toStrictEqual({ seconds: 4200, costMicroUsd: 10 });
    expect(run.update).toHaveBeenCalledWith({
      TableName: 'voc-aggregates', Key: { pk: 'VOICEUSE#DEPLOYMENT#2026-11', sk: 'USAGE' },
      UpdateExpression: 'ADD seconds :seconds, cost_microusd :cost SET updated_at = :now',
      ExpressionAttributeValues: { ':seconds': 60, ':cost': 900, ':now': '2026-11-21T12:00:00.000Z' }, ReturnValues: 'UPDATED_NEW',
    });
    await expect(run.store.addMonthly('VOICEUSE#DEPLOYMENT#2026-11', 0, 0, NOW)).resolves.toStrictEqual({ seconds: 0, costMicroUsd: 0 });
  });

  it('leaves the deployment\'s live set', async () => {
    const run = store();
    await run.store.leaveLive(SESSION_ID);
    expect(run.update).toHaveBeenCalledWith({
      TableName: 'voc-aggregates', Key: { pk: 'VOICEUSE#LIVE', sk: 'LIVE' },
      UpdateExpression: 'REMOVE live.#session', ExpressionAttributeNames: { '#session': SESSION_ID },
    });
  });
});

describe('voice store: the scratch objects', () => {
  const WORKSPACE_PREFIX = `ws/ws_01JCACME0000000000000000A1/scratch/voice/${SESSION_ID}/`;

  // G27 (8.00.00): the relay's role holds no s3:GetObject; it reads its evidence through the link the API signed.
  it('reads the session\'s evidence.json through its link as signed, never with a request of its own', async () => {
    const run = store();
    const evidence = link(`${WORKSPACE_PREFIX}evidence.json`);
    await expect(run.store.loadInput({ prefix: WORKSPACE_PREFIX, evidenceUrl: evidence }, NOW)).resolves.toStrictEqual({ version: 1 });
    expect(run.fetchLink).toHaveBeenCalledExactlyOnceWith(evidence, 10_000);
    expect(run.request).not.toHaveBeenCalled();
  });

  it.each([
    ['missing', '', 'EvidenceLinkMissing'],
    ['expired', link(`${WORKSPACE_PREFIX}evidence.json`, { signed: '20261121T115830Z' }), 'EvidenceLinkExpired'],
    ['another session\'s', link(`ws/ws_01JCACME0000000000000000A1/scratch/voice/vs_another/evidence.json`), 'EvidenceLinkForeign'],
    ['another bucket\'s', link(`${WORKSPACE_PREFIX}evidence.json`, { host: 'elsewhere.s3.us-west-2.amazonaws.com' }), 'EvidenceLinkForeign'],
  ])('refuses a %s link before any request', async (_case, evidenceUrl, name) => {
    const run = store();
    await expect(run.store.loadInput({ prefix: WORKSPACE_PREFIX, evidenceUrl }, NOW)).rejects.toHaveProperty('name', name);
    expect(run.fetchLink).not.toHaveBeenCalled();
  });

  it('fails a refused evidence fetch with the status only', async () => {
    const run = store({ fetchLink: () => Promise.resolve(new Response('<Error>secret</Error>', { status: 403 })) });
    await expect(run.store.loadInput({ prefix: WORKSPACE_PREFIX, evidenceUrl: link(`${WORKSPACE_PREFIX}evidence.json`) }, NOW))
      .rejects.toThrow(new ObjectStoreError('GetObject', 403));
  });

  it('writes a transcript part once (If-None-Match) under its prefix, numbered in four digits, tagged for the scratch expiry', async () => {
    const run = store();
    await run.store.writePart(WORKSPACE_PREFIX, 7, '{}');
    expect(run.request).toHaveBeenCalledWith(expect.objectContaining({
      method: 'PUT', url: `https://voc-raw.s3.us-west-2.amazonaws.com/${WORKSPACE_PREFIX}transcript/part-0007.json`,
      body: '{}', headers: { 'content-type': 'application/json', 'if-none-match': '*', 'x-amz-tagging': 'voc-scratch=voice' },
    }));
  });

  it('fails with the status only when S3 refuses', async () => {
    const run = store({ request: () => Promise.resolve(new Response('<Error>secret</Error>', { status: 412 })) });
    await expect(run.store.writePart(WORKSPACE_PREFIX, 1, '{}')).rejects.toThrow(new ObjectStoreError('PutObject', 412));
  });
});
