/**
 * @fileoverview 8.00.00 (G66): with the email inbox, voc-retention reaches its originals under `inbound-raw/` (the
 * inbound bucket, by its deterministic name): it lists their versions there only and deletes them there only, never
 * SES's `inbound/`, and never reads one; without the inbox it is handed no inbound bucket at all.
 */
import { describe, expect, it } from 'vitest';
import type { Template } from 'aws-cdk-lib/assertions';

import { synthProcessingTemplate } from '../test-support/processing-stack-fixture';
import { roleStatements } from '../test-support/iam-statements';
import { findWorkerFunction } from '../test-support/worker-function';
import { SYNTH_TIMEOUT_MS } from '../test-support/synth-app';
import { byCodeUnit } from '../utils/compare';
import { INBOUND_BUCKET_ENV, INBOUND_RAW_PREFIX } from './retention-email-copies';

/** The processing stack with and without the email inbox (the fixture caches each template). */
const withInbox = (): Template => synthProcessingTemplate({ withIndexes: true, context: { inboundEmailDomain: 'voc.example.com' } });
const withoutInbox = (): Template => synthProcessingTemplate({ withIndexes: true });

/** The worker's statements on the inbound bucket (its name holds the bucket's base name). */
function inboundStatements(template: Template) {
  const worker = findWorkerFunction(template, 'voc-retention-');
  return roleStatements(template, worker.Role['Fn::GetAtt'][0])
    .filter((s) => s.resource.includes('voc-inbound-email'));
}

describe('voc-retention and the email inbox\'s originals (8.00.00, G66)', () => {
  it('is handed the inbound bucket by name with the inbox', () => {
    const worker = findWorkerFunction(withInbox(), 'voc-retention-');
    expect(JSON.stringify(worker.Environment.Variables[INBOUND_BUCKET_ENV])).toMatch(/voc-inbound-email/);
  }, SYNTH_TIMEOUT_MS);

  it('lists versions under inbound-raw/ only and deletes there only, with no read', () => {
    const found = inboundStatements(withInbox());
    expect(found.map((s) => s.actions).sort((a, b) => byCodeUnit(a.join(), b.join()))).toStrictEqual([
      ['s3:DeleteObject', 's3:DeleteObjectVersion'], ['s3:ListBucketVersions']]);
    const deletes = found.find((s) => s.actions.includes('s3:DeleteObject'));
    expect(deletes?.resource).toContain(`/${INBOUND_RAW_PREFIX}*`);
    expect(found.some((s) => s.resource.includes('inbound/'))).toBe(false);
    expect(found.flatMap((s) => s.actions).some((a) => a.startsWith('s3:Get'))).toBe(false);
  }, SYNTH_TIMEOUT_MS);

  it('holds the listing to the originals\' prefix', () => {
    const json = JSON.stringify(withInbox().toJSON());
    expect(json).toContain(JSON.stringify({ StringLike: { 's3:prefix': [`${INBOUND_RAW_PREFIX}*`] } }));
  }, SYNTH_TIMEOUT_MS);

  it('is handed no inbound bucket and no grant on it without the inbox', () => {
    const template = withoutInbox();
    const worker = findWorkerFunction(template, 'voc-retention-');
    expect(worker.Environment.Variables[INBOUND_BUCKET_ENV]).toBeUndefined();
    expect(inboundStatements(template)).toStrictEqual([]);
  }, SYNTH_TIMEOUT_MS);
});
