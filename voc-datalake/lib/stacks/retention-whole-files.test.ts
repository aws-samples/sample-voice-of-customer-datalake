/**
 * @fileoverview 8.00.00 (G91, G92): voc-retention reads and rewrites the whole-file originals an erasure reaches,
 * only in their own folders of the deployment's `raw/` and one workspace id's `ws/{id}/raw/` (and the deployment's
 * S3 import originals), never a workspace's import originals, never another prefix; the read in its listings policy,
 * the put in its inline policy.
 */
import { beforeAll, describe, expect, it } from 'vitest';
import type { Template } from 'aws-cdk-lib/assertions';

import { synthProcessingTemplate } from '../test-support/processing-stack-fixture';
import { roleStatements } from '../test-support/iam-statements';
import { findWorkerFunction } from '../test-support/worker-function';
import { SYNTH_TIMEOUT_MS } from '../test-support/synth-app';

let template: Template;
beforeAll(() => { template = synthProcessingTemplate({ withIndexes: true }); }, SYNTH_TIMEOUT_MS);

const WS = `ws/ws_${'?'.repeat(26)}`;
const PLACES = ['raw/csv_upload/*', 'raw/json_upload/*', 'raw/feedback_form/import/*', 'raw/manual_import/*',
  'raw/s3_import/*', `${WS}/raw/csv_upload/*`, `${WS}/raw/json_upload/*`, `${WS}/raw/feedback_form/import/*`,
  `${WS}/raw/manual_import/*`];

const statements = () => roleStatements(template,
  findWorkerFunction(template, 'voc-retention-').Role['Fn::GetAtt'][0]);
const paths = (resource: string) => [...resource.matchAll(/"\/([^"]*)"/g)].flatMap((match) => match[1] ?? []);

describe('voc-retention and the whole-file originals (8.00.00, G91, G92)', () => {
  it('reads and puts in the whole-file folders only', () => {
    for (const action of ['s3:GetObject', 's3:PutObject']) {
      const found = statements().filter((s) => s.effect === 'Allow' && s.actions.length === 1
        && s.actions[0] === action && s.resource.includes('csv_upload/'));
      expect(found.map((s) => paths(s.resource))).toStrictEqual([PLACES]);
    }
  });

  it('never reaches a workspace\'s S3 import originals, which its Deny keeps', () => {
    const rewrites = statements().filter((s) => s.effect === 'Allow' && s.resource.includes('csv_upload/'));
    expect(rewrites.some((s) => s.resource.includes(`${WS}/raw/s3_import/`))).toBe(false);
  });

  it('puts nothing anywhere else in the raw bucket', () => {
    const puts = statements().filter((s) => s.effect === 'Allow' && s.actions.includes('s3:PutObject'));
    expect(puts).toHaveLength(1);
  });
});
