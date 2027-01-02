/**
 * Everything the relay reads and writes (docs/voice-personas.md → Data), and nothing else: its execution role allows
 * exactly these calls (lib/stacks/voice-relay.ts pins them).
 *
 * voc-projects, the session's own partition only (`VOICE#<session id>` / `SESSION`; the role's `LeadingKeys` hold it
 * there and its `Attributes` to the names below), UpdateItem alone:
 * - activate: `minted` → `live` once, until the row's `connect_by` (single use: a second connection is refused); a
 *   later first connection is refused, and the projects API ends its row;
 * - usage and parts: `seconds`, `tokens`, `cost_microusd`, `streams`, `citation_usage` (8.00.00: the citation calls'
 *   tokens by model, meter.ts), `usage_final` (8.00.00: the end's last record, after its last part), `transcript_parts`,
 *   only while the row exists
 *   (a deleted project's session row is never made again: the write fails with `SessionGoneError`);
 * - ended: `status`, `ended_at`, `end_reason`, only while `live` (the projects API may have ended it first).
 * voc-aggregates, `VOICEUSE#…` rows only, UpdateItem alone: the month's seconds and cost (`ADD`, the new totals back),
 * and leaving the deployment's live set (`VOICEUSE#LIVE`).
 * The raw bucket, under the session's scratch prefix, which activate's update answers from the row (the deployment's
 * `scratch/voice/<session id>/`, or `ws/<workspace id>/scratch/voice/<session id>/` in a workspace, so its delete
 * reaches it; tagged `voc-scratch=voice`, expired after 2 days): PutObject of `transcript/part-NNNN.json`, write-once
 * (`If-None-Match: *`). No read, no delete, no list, no other key. The session's `evidence.json` is read through the
 * presigned GET the projects API wrote on the row at the mint (`evidence_url`, which the same activating update
 * answers; evidence-link.ts): the role holds no `s3:GetObject` (8.00.00, G27), so IAM holds a relay to its own
 * session's evidence.
 */
import { DynamoDBClient } from '@aws-sdk/client-dynamodb';
import { DynamoDBDocumentClient, UpdateCommand, type UpdateCommandInput } from '@aws-sdk/lib-dynamodb';

import { signedRequest, type SignedRequest } from '../lib/sigv4.js';
import { checkedEvidenceLink } from './evidence-link.js';
import type { VoiceEndReason } from './protocol.js';
import type { CitationUsage } from './meter.js';
import type { TokenTotals } from './sonic-events.js';
import { WORKSPACE_ID } from '../lib/workspace-id.js';

const SESSION_SK = 'SESSION';
const USAGE_SK = 'USAGE';
const LIVE_KEY = { pk: 'VOICEUSE#LIVE', sk: 'LIVE' } as const;
const S3_TIMEOUT_MS = 10_000;

export interface SessionUsage {
  seconds: number;
  tokens: TokenTotals;
  costMicroUsd: number;
  streams: number;
  /** The answered citation calls' tokens by model (meter.ts `citationUsage`): none for a session that made none. */
  citations: CitationUsage[];
  /** (8.00.00) The session's last record, at its end: the row then says so (`usage_final`, when), so the transcript
   *  job, which End may start before it, counts the usage after it (shared/voice_transcripts.py). */
  final?: Date;
}

export interface MonthTotals {
  seconds: number;
  costMicroUsd: number;
}

/** What activate answers of the session row: its scratch prefix and the link to its evidence (empty when the row has
 *  none: a row minted before 8.00.00), which `loadInput` checks before it fetches. */
export interface ActivatedSession {
  prefix: string;
  evidenceUrl: string;
}

export interface VoiceStore {
  /** `minted` → `live` while the row's `connect_by` has not passed; false when it was used, ended or expired. The row
   *  holds the one deadline (7.71.04): the mint's time, the URL's minute and 10 s for the minting Lambda's clock and
   *  the relay's (shared/voice_sessions.py `CONNECT_SKEW_SECONDS`), which the projects API also reads to end a row still
   *  `minted`, so a URL the relay still takes is never ended under it. AgentCore itself took a URL 65.8 s after it was
   *  signed with `X-Amz-Expires=60` (the b- deployment, 2026-11-23): this check is the one that holds. */
  activate(sessionId: string, now: Date): Promise<ActivatedSession | undefined>;
  /** The session's input (session-input.ts), as JSON, through its evidence link (`activate`'s answer), checked at
   *  `now` first (evidence-link.ts: a missing, foreign or expired link is an `EvidenceLinkError`). */
  loadInput(session: ActivatedSession, now: Date): Promise<unknown>;
  /** A transcript part, under the session's scratch prefix, tagged for the voice scratch's expiry. */
  writePart(prefix: string, part: number, body: string): Promise<void>;
  recordParts(sessionId: string, parts: number): Promise<void>;
  recordUsage(sessionId: string, usage: SessionUsage): Promise<void>;
  /** Add to the month's usage; the month's seconds and cost after it. */
  addMonthly(usageKey: string, seconds: number, costMicroUsd: number, now: Date): Promise<MonthTotals>;
  markEnded(sessionId: string, reason: VoiceEndReason, now: Date): Promise<void>;
  leaveLive(sessionId: string): Promise<void>;
}

/** The one failure the relay reads: an update whose condition did not hold. */
function conditionFailed(error: unknown): boolean {
  return error instanceof Error && error.name === 'ConditionalCheckFailedException';
}

/** The session row is gone (its project was deleted): the session ends. */
export class SessionGoneError extends Error {
  constructor() {
    super('The voice session row is gone');
    this.name = 'SessionGoneError';
  }
}

const countOf = (value: unknown): number => (typeof value === 'number' ? value : 0);

/** Where the store's AWS calls go (the real clients by default; a spec passes its fakes). */
export interface StoreDeps {
  update(input: UpdateCommandInput): Promise<Record<string, unknown> | undefined>;
  request(request: SignedRequest): Promise<Response>;
  /** An unsigned GET of a presigned URL (the evidence link carries its own signature). */
  fetchLink(url: string, timeoutMs: number): Promise<Response>;
}

export interface StoreConfig {
  projectsTable: string;
  aggregatesTable: string;
  bucket: string;
  region: string;
}

/** A failed S3 call, by its HTTP status only (never the body, which could quote the object). */
export class ObjectStoreError extends Error {
  constructor(operation: string, status: number) {
    super(`${operation} answered ${status}`);
    this.name = 'ObjectStoreError';
  }
}

export function awsStoreDeps(region: string): StoreDeps {
  const client = DynamoDBDocumentClient.from(new DynamoDBClient({ region }));
  return {
    async update(input) {
      const output = await client.send(new UpdateCommand(input));
      return output.Attributes;
    },
    request: signedRequest,
    fetchLink: (url, timeoutMs) => fetch(url, { method: 'GET', signal: AbortSignal.timeout(timeoutMs) }),
  };
}

/** The voice scratch tag (shared/voice_sessions.py `SCRATCH_TAGGING`): the raw bucket's voice-scratch expiry rule
 *  filters on it, and the relay's grant requires it on every write. */
const SCRATCH_TAGGING = 'voc-scratch=voice';

/** Where a session's files were before its row named a place (shared/voice_sessions.py `scratch_prefix` without a
 *  workspace): a row written before the owner's "Fix it first" (12-13) has its files there. */
const legacyPrefix = (sessionId: string): string => `scratch/voice/${sessionId}/`;

/** Whether `prefix` is one of the two places a session's scratch may be, its own session's: the deployment's
 *  `scratch/voice/<session>/` or a workspace's `ws/<workspace id>/scratch/voice/<session>/`. The projects API is the
 *  one builder (shared/ws_repo.py `s3_key`); the relay only checks. */
function isScratchPrefix(prefix: unknown, sessionId: string): prefix is string {
  if (typeof prefix !== 'string') return false;
  if (prefix === legacyPrefix(sessionId)) return true;
  const [ws, workspace, ...rest] = prefix.split('/');
  return ws === 'ws' && workspace !== undefined && WORKSPACE_ID.test(workspace) && rest.join('/') === legacyPrefix(sessionId);
}

export function createVoiceStore(config: StoreConfig, deps: StoreDeps): VoiceStore {
  const session = (sessionId: string) => ({ TableName: config.projectsTable, Key: { pk: `VOICE#${sessionId}`, sk: SESSION_SK } });
  const objectUrl = (key: string) => `https://${config.bucket}.s3.${config.region}.amazonaws.com/${key}`;
  const s3 = async (operation: string, init: Omit<SignedRequest, 'service' | 'region' | 'timeoutMs' | 'uriEscapePath'>) => {
    const response = await deps.request({ ...init, service: 's3', region: config.region, timeoutMs: S3_TIMEOUT_MS, uriEscapePath: false });
    if (!response.ok) throw new ObjectStoreError(operation, response.status);
    return response;
  };
  /** A conditional update of the session row: false when its condition did not hold. */
  const conditional = async (input: UpdateCommandInput): Promise<boolean> => {
    try {
      await deps.update(input);
      return true;
    } catch (error) {
      if (conditionFailed(error)) return false;
      throw error;
    }
  };
  /** A conditional update of the session row that answers its returned attributes: null when its condition did not
   *  hold. */
  const answeredOrNull = async (input: UpdateCommandInput): Promise<Record<string, unknown> | null> => {
    try {
      return await deps.update(input) ?? {};
    } catch (error) {
      if (conditionFailed(error)) return null;
      throw error;
    }
  };
  /** An update of the session row that never makes it again: on a row that is gone, `SessionGoneError`. */
  const existing = async (input: UpdateCommandInput): Promise<void> => {
    try {
      await deps.update({ ...input, ConditionExpression: 'attribute_exists(pk)' });
    } catch (error) {
      if (conditionFailed(error)) throw new SessionGoneError();
      throw error;
    }
  };
  return {
    async activate(sessionId, now) {
      // The row's own deadline, as written: the relay adds no skew of its own. The same update answers the row's
      // scratch prefix and its evidence link (self-keeping `if_not_exists`, so `UPDATED_NEW` returns them), with
      // today's place for a row written before it named one and an empty link for a row minted before 8.00.00
      // (refused by `loadInput`): no read of its own.
      const attributes = await answeredOrNull({
        ...session(sessionId),
        UpdateExpression: 'SET #status = :live, connected_at = :now, evidence_prefix = if_not_exists(evidence_prefix, :legacy), '
          + 'evidence_url = if_not_exists(evidence_url, :nolink)',
        ConditionExpression: '#status = :minted AND connect_by >= :epoch',
        ExpressionAttributeNames: { '#status': 'status' },
        ExpressionAttributeValues: {
          ':live': 'live', ':minted': 'minted', ':now': now.toISOString(), ':epoch': Math.floor(now.getTime() / 1000),
          ':legacy': legacyPrefix(sessionId), ':nolink': '',
        },
        ReturnValues: 'UPDATED_NEW',
      });
      const prefix = attributes?.evidence_prefix;
      if (!isScratchPrefix(prefix, sessionId)) return undefined;
      const link = attributes?.evidence_url;
      return { prefix, evidenceUrl: typeof link === 'string' ? link : '' };
    },
    async loadInput({ prefix, evidenceUrl }, now) {
      const link = checkedEvidenceLink(evidenceUrl, { bucket: config.bucket, region: config.region, prefix }, now);
      const response = await deps.fetchLink(link, S3_TIMEOUT_MS);
      if (!response.ok) throw new ObjectStoreError('GetObject', response.status);
      const parsed: unknown = JSON.parse(await response.text());
      return parsed;
    },
    async writePart(prefix, part, body) {
      const key = `${prefix}transcript/part-${String(part).padStart(4, '0')}.json`;
      await s3('PutObject', {
        method: 'PUT', url: objectUrl(key), body,
        headers: { 'content-type': 'application/json', 'if-none-match': '*', 'x-amz-tagging': SCRATCH_TAGGING },
      });
    },
    recordParts: (sessionId, parts) => existing({
      ...session(sessionId), UpdateExpression: 'SET transcript_parts = :parts', ExpressionAttributeValues: { ':parts': parts },
    }),
    recordUsage: (sessionId, usage) => existing({
      ...session(sessionId),
      UpdateExpression: 'SET seconds = :seconds, tokens = :tokens, cost_microusd = :cost, streams = :streams, '
        + `citation_usage = :citations${usage.final === undefined ? '' : ', usage_final = :final'}`,
      ExpressionAttributeValues: {
        ':seconds': usage.seconds, ':tokens': usage.tokens, ':cost': usage.costMicroUsd, ':streams': usage.streams,
        ':citations': usage.citations, ...(usage.final === undefined ? {} : { ':final': usage.final.toISOString() }),
      },
    }),
    async addMonthly(usageKey, seconds, costMicroUsd, now) {
      const attributes = await deps.update({
        TableName: config.aggregatesTable, Key: { pk: usageKey, sk: USAGE_SK },
        UpdateExpression: 'ADD seconds :seconds, cost_microusd :cost SET updated_at = :now',
        ExpressionAttributeValues: { ':seconds': seconds, ':cost': costMicroUsd, ':now': now.toISOString() },
        ReturnValues: 'UPDATED_NEW',
      });
      return { seconds: countOf(attributes?.seconds), costMicroUsd: countOf(attributes?.cost_microusd) };
    },
    async markEnded(sessionId, reason, now) {
      // Only while live: the projects API may have ended it first (End, or its budget stop), and its reason stands.
      await conditional({
        ...session(sessionId),
        UpdateExpression: 'SET #status = :ended, ended_at = if_not_exists(ended_at, :now), end_reason = if_not_exists(end_reason, :reason)',
        ConditionExpression: '#status = :live',
        ExpressionAttributeNames: { '#status': 'status' },
        ExpressionAttributeValues: { ':ended': 'ended', ':live': 'live', ':now': now.toISOString(), ':reason': reason },
      });
    },
    async leaveLive(sessionId) {
      await deps.update({
        TableName: config.aggregatesTable, Key: LIVE_KEY,
        UpdateExpression: 'REMOVE live.#session', ExpressionAttributeNames: { '#session': sessionId },
      });
    },
  };
}
